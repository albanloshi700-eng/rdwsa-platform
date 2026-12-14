import uuid

from fastapi import APIRouter, BackgroundTasks, Depends, Query
from sqlalchemy.orm import Session

from app.database import get_db
from app.dependencies.auth import CurrentUser, require
from app.models import Invitation
from app.schemas.invitations import Generate
from app.services import audit, email, invitations, members
from app.utils.errors import AppError, conflict, not_found
from app.utils.query import paginate

router = APIRouter(prefix="/invitations", tags=["invitations"])
manage = require("invitations.manage")


def need_email() -> None:
    if not email.is_configured():
        raise AppError("Email is not configured, so nothing can be sent. Export the links instead.",
                       503, "email_not_configured")


@router.get("")
def list_all(status: str | None = None, q: str | None = None, page: int = Query(1, ge=1),
             size: int = Query(20, ge=1, le=100), db: Session = Depends(get_db), user: CurrentUser = Depends(manage)):
    result = paginate(db, invitations.list_stmt(status, q), page, size)
    result["items"] = [{"id": i.id, "member_id": i.membership_id, "full_name": name, "member_code": code,
                        "email": i.email, "state": invitations.state(i), "delivery_status": i.delivery_status,
                        "delivery_error": i.delivery_error, "expires_at": i.expires_at, "used_at": i.used_at,
                        "created_at": i.created_at} for i, name, code in result["items"]]
    result["email_configured"] = email.is_configured()
    return result


@router.post("", status_code=201)
def generate(body: Generate, tasks: BackgroundTasks, db: Session = Depends(get_db),
             user: CurrentUser = Depends(manage)):
    """Plaintext links and codes appear in this response only. They cannot be retrieved later."""
    if body.send_email:
        need_email()
    created, skipped, jobs = [], [], []
    for member_id in dict.fromkeys(body.member_ids):
        try:
            with db.begin_nested():
                m = members.get(db, member_id)
                inv, token, code = invitations.generate(db, m, user.id, body.expires_in_days)
                if body.send_email:
                    inv.delivery_status = "queued"
        except AppError as exc:
            skipped.append({"member_id": member_id, "reason": exc.message})
            continue
        created.append({"invitation_id": inv.id, "member_id": m.id, "full_name": m.full_name, "email": inv.email,
                        "link": invitations.link_for(token), "code": code, "expires_at": inv.expires_at})
        if body.send_email:
            jobs.append((inv.id, token, code))
    db.commit()
    if jobs:
        tasks.add_task(invitations.deliver, jobs)
    return {"created": created, "skipped": skipped, "queued": len(jobs)}


def _get(db: Session, invitation_id: uuid.UUID) -> Invitation:
    inv = db.get(Invitation, invitation_id, with_for_update=True)
    if not inv:
        raise not_found("Invitation")
    return inv


@router.post("/{invitation_id}/revoke")
def revoke(invitation_id: uuid.UUID, db: Session = Depends(get_db), user: CurrentUser = Depends(manage)):
    inv = _get(db, invitation_id)
    if inv.used_at or inv.revoked_at:
        raise conflict("Only an unused invitation can be revoked")
    inv.revoked_at, inv.revoked_by = invitations.now(), user.id
    invitations.log_event(db, inv.id, "revoked", user.id)
    audit.record(db, user.id, "invitation.revoked", "invitation", inv.id)
    db.commit()
    return {"message": "Invitation revoked"}


@router.post("/{invitation_id}/resend", status_code=202)
def resend(invitation_id: uuid.UUID, tasks: BackgroundTasks, db: Session = Depends(get_db),
           user: CurrentUser = Depends(manage)):
    """Retry delivery. Secrets are not stored, so a fresh one is issued and the old one stops working."""
    need_email()
    old = _get(db, invitation_id)
    if old.used_at:
        raise conflict("This invitation has already been used")
    inv, token, code = invitations.generate(db, members.get(db, old.membership_id), user.id)
    inv.delivery_status = "queued"
    db.commit()
    tasks.add_task(invitations.deliver, [(inv.id, token, code)])
    return {"message": "A new invitation is queued for sending"}
