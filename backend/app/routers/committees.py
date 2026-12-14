import uuid

from fastapi import APIRouter, Depends, Response
from sqlalchemy import select, update
from sqlalchemy.orm import Session

from app.database import get_db
from app.dependencies.auth import CurrentUser, require
from app.models import Committee, CommitteeMember, Membership
from app.routers.content_common import fetch
from app.schemas.content import CommitteeIn, CommitteeMemberIn
from app.services import audit, privacy
from app.services.storage import storage
from app.utils.errors import AppError

router = APIRouter(prefix="/committees", tags=["committees"])
manage = require("content.manage")


def committee_view(db: Session, committee: Committee) -> dict:
    """Public shape: only the name, post and a publicly approved photo."""
    rows = db.execute(select(CommitteeMember, Membership).outerjoin(
        Membership, Membership.id == CommitteeMember.membership_id)
        .where(CommitteeMember.committee_id == committee.id)
        .order_by(CommitteeMember.sort_order, CommitteeMember.name)).all()
    show = {m.photo_path for _, m in rows if m and m.photo_path and not m.archived_at
            and privacy.allowed(m.photo_visibility, privacy.PUBLIC)}
    photos = storage.signed_urls(sorted(show))
    return {"id": committee.id, "name": committee.name, "term": committee.term, "is_current": committee.is_current,
            "members": [{"id": c.id, "name": c.name, "designation": c.designation, "note": c.note,
                         "sort_order": c.sort_order,
                         "photo_url": photos.get(m.photo_path) if m and m.photo_path in show else None}
                        for c, m in rows]}


def all_committees(db: Session) -> list[dict]:
    rows = db.scalars(select(Committee).order_by(Committee.is_current.desc(), Committee.created_at.desc()))
    return [committee_view(db, c) for c in rows.all()]


@router.get("")
def list_all(db: Session = Depends(get_db), user: CurrentUser = Depends(manage)):
    return all_committees(db)


def _save(db, user, row, body: CommitteeIn):
    if body.is_current:
        stmt = update(Committee).values(is_current=False)
        if row.id:
            stmt = stmt.where(Committee.id != row.id)
        db.execute(stmt)
    row.name, row.term, row.is_current = body.name, body.term, body.is_current
    db.add(row)
    db.flush()
    audit.record(db, user.id, "committee.saved", "committee", row.id)
    db.commit()
    return committee_view(db, row)


@router.post("", status_code=201)
def create(body: CommitteeIn, db: Session = Depends(get_db), user: CurrentUser = Depends(manage)):
    return _save(db, user, Committee(), body)


@router.put("/{item_id}")
def edit(item_id: uuid.UUID, body: CommitteeIn, db: Session = Depends(get_db), user: CurrentUser = Depends(manage)):
    return _save(db, user, fetch(db, Committee, item_id, "Committee"), body)


@router.delete("/{item_id}", status_code=204)
def remove(item_id: uuid.UUID, db: Session = Depends(get_db), user: CurrentUser = Depends(manage)):
    db.delete(fetch(db, Committee, item_id, "Committee"))
    audit.record(db, user.id, "committee.deleted", "committee", item_id)
    db.commit()
    return Response(status_code=204)


@router.post("/{item_id}/members", status_code=201)
def add_member(item_id: uuid.UUID, body: CommitteeMemberIn, db: Session = Depends(get_db),
               user: CurrentUser = Depends(manage)):
    committee = fetch(db, Committee, item_id, "Committee")
    member = None
    if body.member_code:
        member = db.scalar(select(Membership).where(Membership.member_code == body.member_code.upper()))
        if not member:
            raise AppError("No member has that member code", 404, "not_found")
    name = body.name or (member.full_name if member else None)
    if not name:
        raise AppError("Enter a name or a member code", 422, "validation_error")
    db.add(CommitteeMember(committee_id=committee.id, membership_id=member.id if member else None, name=name,
                           designation=body.designation, note=body.note, sort_order=body.sort_order))
    audit.record(db, user.id, "committee.member_added", "committee", committee.id)
    db.commit()
    return committee_view(db, committee)


@router.delete("/members/{entry_id}", status_code=204)
def remove_member(entry_id: uuid.UUID, db: Session = Depends(get_db), user: CurrentUser = Depends(manage)):
    db.delete(fetch(db, CommitteeMember, entry_id, "Committee member"))
    audit.record(db, user.id, "committee.member_removed", "committee_member", entry_id)
    db.commit()
    return Response(status_code=204)
