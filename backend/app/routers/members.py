import csv
import io
import uuid
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, Query, Response, UploadFile
from sqlalchemy.orm import Session

from app.database import get_db
from app.dependencies.auth import CurrentUser, require, require_active_member
from app.models import Career, Education, Invitation
from app.schemas.common import Category, Status
from app.schemas.members import MemberCreate, MemberUpdate
from app.services import audit, members, privacy
from app.services.storage import PRIVATE_BUCKET, storage
from app.utils.errors import forbidden
from app.utils.files import MAX_IMAGE_BYTES, process_image
from app.utils.query import paginate, safe_cell
from sqlalchemy import select

router = APIRouter(prefix="/members", tags=["members"])


def filters(q: str | None = None, category: Category | None = None, status: Status | None = None,
            university: str | None = None, department: str | None = None, batch: str | None = None,
            profession: str | None = None, archived: bool = False, sort: str = "name"):
    return dict(q=q, category=category, status=status, university=university, department=department,
                batch=batch, profession=profession, archived=archived, sort=sort)


@router.get("")
def list_members(f: dict = Depends(filters), page: int = Query(1, ge=1), size: int = Query(20, ge=1, le=100),
                 db: Session = Depends(get_db), user: CurrentUser = Depends(require("members.read"))):
    result = paginate(db, members.search_stmt(**f), page, size)
    result["items"] = [members.admin_dict(m, False) for m in result["items"]]
    return result


@router.get("/directory")
def directory(q: str | None = None, category: Category | None = None, university: str | None = None,
              department: str | None = None, batch: str | None = None, profession: str | None = None,
              organization: str | None = None, page: int = Query(1, ge=1), size: int = Query(12, ge=1, le=48),
              db: Session = Depends(get_db), user: CurrentUser = Depends(require_active_member)):
    """Member directory: only contact fields each person shares with members."""
    from app.models import Membership
    from app.utils.query import like
    stmt = members.search_stmt(q=None, category=category, university=university, department=department,
                               batch=batch, profession=profession).where(Membership.status == "active")
    if q:
        stmt = stmt.where(like(Membership.full_name, q))
    if organization:
        stmt = stmt.where(like(Membership.organization, organization),
                          Membership.organization_visibility != "private")
    result = paginate(db, stmt, page, size)
    level = privacy.MEMBER
    cards = privacy.directory_cards(result["items"], level)
    for card, m in zip(cards, result["items"]):
        card["category"] = m.category
        card["contact"] = privacy.contact_for(m, level)
    result["items"] = cards
    return result


@router.get("/export.csv")
def export(f: dict = Depends(filters), db: Session = Depends(get_db),
           user: CurrentUser = Depends(require("members.contact.read"))):
    out = io.StringIO()
    w = csv.writer(out)
    cols = ["member_code", "full_name", "email", "phone", "district", "category", "status", "batch", "university",
            "department", "graduation_year", "profession", "organization", "address"]
    w.writerow(cols)
    rows = db.scalars(members.search_stmt(**f)).all()
    for m in rows:
        d = members.admin_dict(m, True)
        w.writerow([safe_cell(d.get(c) if d.get(c) is not None else "") for c in cols])
    audit.record(db, user.id, "members.exported", "membership", count=len(rows))
    db.commit()
    return Response("﻿" + out.getvalue(), media_type="text/csv",
                    headers={"Content-Disposition": "attachment; filename=rdwsa-members.csv"})


@router.post("", status_code=201)
def create(body: MemberCreate, db: Session = Depends(get_db), user: CurrentUser = Depends(require("members.write"))):
    data = body.model_dump(exclude={"allow_duplicate"})
    if data["status"] != "pending_verification" and "members.status" not in user.permissions:
        raise forbidden("You cannot set the membership status")
    m = members.create(db, data, user.id, body.allow_duplicate)
    audit.record(db, user.id, "member.created", "membership", m.id)
    db.commit()
    return members.admin_dict(m, True)


@router.get("/{member_id}")
def detail(member_id: uuid.UUID, db: Session = Depends(get_db),
           user: CurrentUser = Depends(require("members.read"))):
    m = members.get(db, member_id)
    can_contact = "members.contact.read" in user.permissions
    out = members.admin_dict(m, can_contact)
    out["bio"] = m.bio
    out["education"] = [{"institution": e.institution, "degree": e.degree, "field": e.field,
                         "start_year": e.start_year, "end_year": e.end_year}
                        for e in db.scalars(select(Education).where(Education.membership_id == m.id))]
    out["career"] = [{"title": c.title, "organization": c.organization, "start_year": c.start_year,
                      "end_year": c.end_year}
                     for c in db.scalars(select(Career).where(Career.membership_id == m.id))]
    if m.photo_path:
        out["photo_url"] = storage.signed_urls([m.photo_path]).get(m.photo_path)
    if can_contact:
        audit.record(db, user.id, "member.contact_viewed", "membership", m.id)
        db.commit()
    return out


@router.patch("/{member_id}")
def update(member_id: uuid.UUID, body: MemberUpdate, db: Session = Depends(get_db),
           user: CurrentUser = Depends(require("members.write"))):
    m = members.get(db, member_id)
    data = body.model_dump(exclude_unset=True)
    status_change = "status" in data and data["status"] != m.status
    if status_change and "members.status" not in user.permissions:
        raise forbidden("You cannot change the membership status")
    old_status, old_category = m.status, m.category
    members.update(db, m, data, user.id)
    if status_change:
        audit.record(db, user.id, "member.status_changed", "membership", m.id, old=old_status, new=m.status)
    if m.category != old_category:
        audit.record(db, user.id, "member.category_changed", "membership", m.id, old=old_category, new=m.category)
    db.commit()
    return members.admin_dict(m, True)


@router.post("/{member_id}/archive")
def archive(member_id: uuid.UUID, restore: bool = False, db: Session = Depends(get_db),
            user: CurrentUser = Depends(require("members.write"))):
    m = members.get(db, member_id)
    if m.profile_id == user.id:
        raise forbidden("You cannot archive your own record")
    now = datetime.now(timezone.utc)
    m.archived_at = None if restore else now
    if not restore:
        for inv in db.scalars(select(Invitation).where(Invitation.membership_id == m.id,
                              Invitation.used_at.is_(None), Invitation.revoked_at.is_(None))):
            inv.revoked_at, inv.revoked_by = now, user.id
    audit.record(db, user.id, "member.restored" if restore else "member.archived", "membership", m.id)
    db.commit()
    return {"message": "Member restored" if restore else "Member archived"}


@router.post("/{member_id}/photo")
def photo(member_id: uuid.UUID, file: UploadFile, db: Session = Depends(get_db),
          user: CurrentUser = Depends(require("members.write"))):
    m = members.get(db, member_id)
    name, data = process_image(file.file.read(MAX_IMAGE_BYTES + 1), file.filename or "")
    path = f"{m.id}/{name}"
    storage.upload(PRIVATE_BUCKET, path, data)
    old, m.photo_path = m.photo_path, path
    audit.record(db, user.id, "member.photo_updated", "membership", m.id)
    db.commit()
    if old:
        storage.remove(PRIVATE_BUCKET, old)
    return {"message": "Photo updated"}
