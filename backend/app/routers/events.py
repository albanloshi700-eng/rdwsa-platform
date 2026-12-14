import uuid
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, Query, Response, UploadFile
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.database import get_db
from app.dependencies.auth import CurrentUser, require, require_active_member
from app.models import Event, EventRegistration, Membership, Profile
from app.routers.content_common import event_dict, fetch, set_image, stamp
from app.schemas.content import EventIn
from app.services import audit
from app.services.storage import storage
from app.utils.errors import conflict, not_found
from app.utils.query import paginate

router = APIRouter(prefix="/events", tags=["events"])
manage = require("content.manage")


def count(db: Session, event_id) -> int:
    return db.scalar(select(func.count()).select_from(EventRegistration).where(EventRegistration.event_id == event_id))


@router.get("")
def list_all(page: int = Query(1, ge=1), size: int = Query(20, ge=1, le=100), db: Session = Depends(get_db),
             user: CurrentUser = Depends(manage)):
    result = paginate(db, select(Event).order_by(Event.starts_at.desc()), page, size)
    result["items"] = [{**event_dict(e), "registrations": count(db, e.id)} for e in result["items"]]
    return result


def _save(db, user, row, body: EventIn):
    was = bool(row.published)
    for key, value in body.model_dump(exclude={"published"}).items():
        setattr(row, key, value)
    stamp(row, body.published)
    db.add(row)
    db.flush()
    action = "saved" if was == body.published else ("published" if body.published else "unpublished")
    audit.record(db, user.id, f"event.{action}", "event", row.id)
    db.commit()
    return event_dict(row)


@router.post("", status_code=201)
def create(body: EventIn, db: Session = Depends(get_db), user: CurrentUser = Depends(manage)):
    return _save(db, user, Event(created_by=user.id, published=False), body)


@router.put("/{item_id}")
def edit(item_id: uuid.UUID, body: EventIn, db: Session = Depends(get_db), user: CurrentUser = Depends(manage)):
    return _save(db, user, fetch(db, Event, item_id, "Event"), body)


@router.post("/{item_id}/image")
def image(item_id: uuid.UUID, file: UploadFile, db: Session = Depends(get_db), user: CurrentUser = Depends(manage)):
    return {"image_url": set_image(db, fetch(db, Event, item_id, "Event"), "event-images", file)}


@router.delete("/{item_id}", status_code=204)
def remove(item_id: uuid.UUID, db: Session = Depends(get_db), user: CurrentUser = Depends(manage)):
    row = fetch(db, Event, item_id, "Event")
    path = row.image_path
    db.delete(row)
    audit.record(db, user.id, "event.deleted", "event", item_id)
    db.commit()
    if path:
        storage.remove("event-images", path)
    return Response(status_code=204)


@router.get("/mine/registrations")
def mine(db: Session = Depends(get_db), user: CurrentUser = Depends(require_active_member)):
    return db.scalars(select(EventRegistration.event_id).where(EventRegistration.user_id == user.id)).all()


@router.get("/{item_id}/registrations")
def registrations(item_id: uuid.UUID, db: Session = Depends(get_db), user: CurrentUser = Depends(manage)):
    rows = db.execute(select(Profile.full_name, Membership.member_code, EventRegistration.created_at)
                      .join(Profile, Profile.id == EventRegistration.user_id)
                      .outerjoin(Membership, Membership.profile_id == Profile.id)
                      .where(EventRegistration.event_id == item_id).order_by(EventRegistration.created_at))
    return [{"full_name": n, "member_code": c, "registered_at": t} for n, c, t in rows]


@router.post("/{item_id}/register", status_code=201)
def register(item_id: uuid.UUID, db: Session = Depends(get_db), user: CurrentUser = Depends(require_active_member)):
    event = db.get(Event, item_id, with_for_update=True)  # lock so capacity cannot be oversold
    if not event or not event.published:
        raise not_found("Event")
    if event.starts_at <= datetime.now(timezone.utc):
        raise conflict("Registration has closed for this event")
    if db.get(EventRegistration, (item_id, user.id)):
        raise conflict("You are already registered")
    if event.capacity and count(db, item_id) >= event.capacity:
        raise conflict("This event is full")
    db.add(EventRegistration(event_id=item_id, user_id=user.id))
    db.commit()
    return {"message": "You are registered"}


@router.delete("/{item_id}/register", status_code=204)
def cancel(item_id: uuid.UUID, db: Session = Depends(get_db), user: CurrentUser = Depends(require_active_member)):
    row = db.get(EventRegistration, (item_id, user.id))
    if row:
        db.delete(row)
        db.commit()
    return Response(status_code=204)
