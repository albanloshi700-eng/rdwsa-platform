import logging
import uuid

from fastapi import APIRouter, BackgroundTasks, Depends, Query
from sqlalchemy import func, select, update
from sqlalchemy.orm import Session

from app.database import get_db, get_sessionmaker
from app.dependencies.auth import CurrentUser, current_user, require
from app.models import Membership, Notification, Profile
from app.schemas.content import Announcement
from app.services import audit, email
from app.utils.errors import AppError, not_found
from app.utils.query import paginate

router = APIRouter(prefix="/notifications", tags=["notifications"])
log = logging.getLogger("rdwsa.notifications")


@router.get("")
def mine(page: int = Query(1, ge=1), size: int = Query(20, ge=1, le=100), db: Session = Depends(get_db),
         user: CurrentUser = Depends(current_user)):
    stmt = select(Notification).where(Notification.user_id == user.id).order_by(Notification.created_at.desc())
    result = paginate(db, stmt, page, size)
    result["items"] = [{"id": n.id, "title": n.title, "body": n.body, "created_at": n.created_at,
                        "read": n.read_at is not None} for n in result["items"]]
    result["unread"] = db.scalar(select(func.count()).select_from(Notification).where(
        Notification.user_id == user.id, Notification.read_at.is_(None)))
    return result


@router.post("/read-all")
def read_all(db: Session = Depends(get_db), user: CurrentUser = Depends(current_user)):
    db.execute(update(Notification).where(Notification.user_id == user.id, Notification.read_at.is_(None))
               .values(read_at=func.now()))
    db.commit()
    return {"message": "All marked as read"}


@router.post("/{item_id}/read")
def read_one(item_id: uuid.UUID, db: Session = Depends(get_db), user: CurrentUser = Depends(current_user)):
    row = db.get(Notification, item_id)
    if not row or row.user_id != user.id:
        raise not_found("Notification")
    row.read_at = row.read_at or func.now()
    db.commit()
    return {"message": "Marked as read"}


def email_everyone(recipients: list[str], title: str, body: str) -> None:
    for start in range(0, len(recipients), 50):
        with get_sessionmaker()() as db:
            for address in recipients[start:start + 50]:
                email.send_and_log(db, address, "announcement", title, body)
            db.commit()
        log.info("announcement batch %s processed", start // 50 + 1)


@router.post("/announce", status_code=201)
def announce(body: Announcement, tasks: BackgroundTasks, db: Session = Depends(get_db),
             user: CurrentUser = Depends(require("content.manage"))):
    if body.send_email and not email.is_configured():
        raise AppError("Email is not configured. Send it as an in-app notice only.", 503, "email_not_configured")
    people = db.execute(select(Profile.id, Profile.email).join(Membership, Membership.profile_id == Profile.id)
                        .where(Membership.status == "active", Membership.archived_at.is_(None),
                               Profile.account_status == "active")).all()
    db.add_all([Notification(user_id=p.id, title=body.title, body=body.body) for p in people])
    audit.record(db, user.id, "announcement.sent", "notification", recipients=len(people))
    db.commit()
    if body.send_email:
        tasks.add_task(email_everyone, [p.email for p in people], body.title, body.body)
    return {"recipients": len(people), "emails_queued": len(people) if body.send_email else 0}
