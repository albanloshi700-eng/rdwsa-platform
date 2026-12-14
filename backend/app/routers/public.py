"""No sign-in required. Nothing private may ever be added to these responses."""
import uuid

from fastapi import APIRouter, Depends, Query
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import Committee, ContactMessage, Event, Membership, News, SiteContent
from app.routers.committees import all_committees, committee_view
from app.routers.content_common import event_dict, fetch, news_dict
from app.schemas.content import ContactIn
from app.services import privacy
from app.utils.errors import not_found
from app.utils.query import like, paginate
from app.utils.ratelimit import limit

router = APIRouter(prefix="/public", tags=["public"])
VISIBLE = (Membership.category == "alumni", Membership.status == "active", Membership.archived_at.is_(None),
           Membership.listed_publicly)


@router.get("/site")
def site(db: Session = Depends(get_db)):
    return {r.key: r.value for r in db.scalars(select(SiteContent))}


@router.get("/stats")
def stats(db: Session = Depends(get_db)):
    def n(*where):
        return db.scalar(select(func.count()).select_from(Membership).where(*where))
    live = (Membership.status == "active", Membership.archived_at.is_(None))
    return {"members": n(*live), "alumni": n(*live, Membership.category == "alumni"),
            "students": n(*live, Membership.category == "student"),
            "universities": db.scalar(select(func.count(func.distinct(func.lower(Membership.university))))
                                      .where(*live))}


@router.get("/alumni")
def alumni(q: str | None = None, university: str | None = None, department: str | None = None,
           batch: str | None = None, profession: str | None = None, organization: str | None = None,
           page: int = Query(1, ge=1), size: int = Query(12, ge=1, le=48), db: Session = Depends(get_db)):
    stmt = select(Membership).where(*VISIBLE).order_by(func.lower(Membership.full_name), Membership.id)
    for column, value in ((Membership.full_name, q), (Membership.university, university),
                          (Membership.department, department), (Membership.batch, batch),
                          (Membership.profession, profession)):
        if value:
            stmt = stmt.where(like(column, value))
    if organization:  # only search organisations their owners made public
        stmt = stmt.where(Membership.organization_visibility == "public", like(Membership.organization, organization))
    result = paginate(db, stmt, page, size)
    rows = result["items"]
    cards = privacy.directory_cards(rows, privacy.PUBLIC)
    for card, m in zip(cards, rows):
        contact = privacy.contact_for(m, privacy.PUBLIC)
        if contact:
            card["contact"] = contact
    result["items"] = cards
    return result


@router.get("/committees")
def committees(db: Session = Depends(get_db)):
    return all_committees(db)


@router.get("/committees/current")
def current_committee(db: Session = Depends(get_db)):
    row = db.scalar(select(Committee).where(Committee.is_current))
    return committee_view(db, row) if row else None


@router.get("/news")
def news(page: int = Query(1, ge=1), size: int = Query(9, ge=1, le=48), db: Session = Depends(get_db)):
    result = paginate(db, select(News).where(News.published).order_by(News.published_at.desc()), page, size)
    result["items"] = [news_dict(n) for n in result["items"]]
    return result


@router.get("/news/{item_id}")
def news_item(item_id: uuid.UUID, db: Session = Depends(get_db)):
    row = fetch(db, News, item_id, "News item")
    if not row.published:
        raise not_found("News item")
    return news_dict(row)


@router.get("/events")
def events(upcoming: bool = True, page: int = Query(1, ge=1), size: int = Query(9, ge=1, le=48),
           db: Session = Depends(get_db)):
    ends = func.coalesce(Event.ends_at, Event.starts_at)
    stmt = select(Event).where(Event.published, ends >= func.now() if upcoming else ends < func.now())
    stmt = stmt.order_by(Event.starts_at.asc() if upcoming else Event.starts_at.desc())
    result = paginate(db, stmt, page, size)
    result["items"] = [event_dict(e) for e in result["items"]]
    return result


@router.get("/events/{item_id}")
def event_item(item_id: uuid.UUID, db: Session = Depends(get_db)):
    row = fetch(db, Event, item_id, "Event")
    if not row.published:
        raise not_found("Event")
    return event_dict(row)


@router.get("/verify/{card_token}", dependencies=[Depends(limit("verify", 30, 60))])
def verify(card_token: str, db: Session = Depends(get_db)):
    m = db.scalar(select(Membership).where(Membership.card_token == card_token))
    if not m:
        raise not_found("Membership card")
    return {"full_name": m.full_name, "member_code": m.member_code, "category": m.category,
            "status": "inactive" if m.archived_at else m.status}


@router.post("/contact", status_code=201, dependencies=[Depends(limit("contact", 5, 3600))])
def contact(body: ContactIn, db: Session = Depends(get_db)):
    if not body.website:  # bots fill the hidden field; pretend success and store nothing
        db.add(ContactMessage(**body.model_dump(exclude={"website"})))
        db.commit()
    return {"message": "Thank you. Your message has reached the association."}
