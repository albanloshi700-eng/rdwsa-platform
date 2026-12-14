import uuid

from fastapi import APIRouter, Depends, Query
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.database import get_db
from app.dependencies.auth import CurrentUser, require, require_admin
from app.models import AuditLog, ContactMessage, Event, Invitation, Membership, Profile, SiteContent
from app.schemas.content import SiteContentIn
from app.services import audit
from app.utils.errors import AppError, not_found
from app.utils.query import paginate

router = APIRouter(prefix="/admin", tags=["admin"])


@router.get("/stats")
def stats(db: Session = Depends(get_db), user: CurrentUser = Depends(require_admin)):
    def n(model, *where):
        return db.scalar(select(func.count()).select_from(model).where(*where))
    live = Membership.archived_at.is_(None)
    out = {"total_members": n(Membership, live),
           "active_members": n(Membership, live, Membership.status == "active"),
           "students": n(Membership, live, Membership.category == "student"),
           "alumni": n(Membership, live, Membership.category == "alumni"),
           "pending_invitations": n(Invitation, Invitation.used_at.is_(None), Invitation.revoked_at.is_(None),
                                    Invitation.expires_at > func.now()),
           "registered_users": n(Profile),
           "upcoming_events": n(Event, Event.published, Event.starts_at > func.now())}
    out["recent_registrations"] = []
    if "members.read" in user.permissions:
        out["recent_registrations"] = [
            {"full_name": p.full_name, "created_at": p.created_at}
            for p in db.scalars(select(Profile).order_by(Profile.created_at.desc()).limit(5))]
    return out


@router.get("/audit-logs")
def audit_logs(action: str | None = None, page: int = Query(1, ge=1), size: int = Query(25, ge=1, le=100),
               db: Session = Depends(get_db), user: CurrentUser = Depends(require("audit.read"))):
    stmt = select(AuditLog, Profile.full_name).outerjoin(Profile, Profile.id == AuditLog.actor_id).order_by(
        AuditLog.id.desc())
    if action:
        stmt = stmt.where(AuditLog.action.startswith(action, autoescape=True))
    result = paginate(db, stmt, page, size)
    result["items"] = [{"id": a.id, "actor": name or "System", "action": a.action, "target_type": a.target_type,
                        "target_id": a.target_id, "metadata": a.meta, "created_at": a.created_at}
                       for a, name in result["items"]]
    return result


@router.get("/messages")
def messages(page: int = Query(1, ge=1), size: int = Query(20, ge=1, le=100), db: Session = Depends(get_db),
             user: CurrentUser = Depends(require("messages.read"))):
    result = paginate(db, select(ContactMessage).order_by(ContactMessage.handled, ContactMessage.created_at.desc()),
                      page, size)
    result["items"] = [{f: getattr(m, f) for f in ("id", "name", "email", "subject", "message", "handled",
                                                   "created_at")} for m in result["items"]]
    return result


@router.post("/messages/{item_id}/handled")
def handled(item_id: uuid.UUID, db: Session = Depends(get_db), user: CurrentUser = Depends(require("messages.read"))):
    row = db.get(ContactMessage, item_id)
    if not row:
        raise not_found("Message")
    row.handled = True
    db.commit()
    return {"message": "Marked as handled"}


@router.put("/site-content")
def site_content(body: SiteContentIn, db: Session = Depends(get_db),
                 user: CurrentUser = Depends(require("content.manage"))):
    for key, value in body.values.items():
        row = db.get(SiteContent, key)
        if not row or len(value) > 10000:
            raise AppError(f"'{key}' cannot be saved", 422, "validation_error")
        value = value.strip()
        if key.endswith("_url") and value and not value.startswith("https://"):
            raise AppError("Links must start with https://", 422, "validation_error")
        row.value = value
    audit.record(db, user.id, "content.site_updated", "site_content", fields=sorted(body.values))
    db.commit()
    return {"message": "Website content saved"}
