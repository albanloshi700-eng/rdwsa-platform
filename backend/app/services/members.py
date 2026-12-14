import uuid
from datetime import datetime, timezone

from sqlalchemy import func, or_, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.models import ContactInformation, Invitation, Membership, Profile
from app.services import audit
from app.utils.errors import AppError, conflict, not_found
from app.utils.query import like

CONTACT_FIELDS = ("phone", "address")


def get(db: Session, member_id: uuid.UUID) -> Membership:
    m = db.get(Membership, member_id)
    if not m:
        raise not_found("Member")
    return m


def email_taken(db: Session, email: str, exclude: uuid.UUID | None = None) -> bool:
    stmt = select(Membership.id).where(func.lower(Membership.email) == email.lower())
    if exclude:
        stmt = stmt.where(Membership.id != exclude)
    return db.scalar(stmt) is not None


def find_probable_duplicate(db: Session, data: dict) -> str | None:
    """Same person under a different email: same phone, or same name, university, department and batch."""
    conditions = []
    if data.get("phone"):
        hit = db.scalar(select(ContactInformation.membership_id).where(ContactInformation.phone == data["phone"]))
        if hit:
            return "A member with this phone number already exists"
    if all(data.get(k) for k in ("university", "department", "batch")):
        conditions = [func.lower(getattr(Membership, k)) == data[k].lower()
                      for k in ("full_name", "university", "department", "batch")]
        if db.scalar(select(Membership.id).where(*conditions).limit(1)):
            return "A member with the same name, university, department and batch already exists"
    return None


def create(db: Session, data: dict, actor_id, allow_duplicate: bool = False) -> Membership:
    data = dict(data)
    data["email"] = data["email"].strip().lower()
    if email_taken(db, data["email"]):
        raise conflict("A member with this email already exists")
    if not allow_duplicate and (reason := find_probable_duplicate(db, data)):
        raise AppError(reason, 409, "probable_duplicate")
    contact = {k: data.pop(k, None) for k in CONTACT_FIELDS}
    m = Membership(created_by=actor_id, **data)
    m.contact = ContactInformation(email=m.email, **contact)
    db.add(m)
    try:
        db.flush()
    except IntegrityError:
        raise conflict("A member with this email already exists")
    db.refresh(m)
    return m


def update(db: Session, m: Membership, data: dict, actor_id) -> Membership:
    data = dict(data)
    if "email" in data:
        data["email"] = data["email"].strip().lower()
        if data["email"] != m.email.lower():
            if m.profile_id:
                raise conflict("This member has an account, so the sign-in email cannot be changed here")
            if email_taken(db, data["email"], m.id):
                raise conflict("A member with this email already exists")
            for inv in db.scalars(select(Invitation).where(
                    Invitation.membership_id == m.id, Invitation.used_at.is_(None), Invitation.revoked_at.is_(None))):
                inv.revoked_at, inv.revoked_by = datetime.now(timezone.utc), actor_id
    contact = {k: data.pop(k) for k in CONTACT_FIELDS if k in data}
    changed = sorted(k for k, v in data.items() if getattr(m, k) != v)
    for k, v in data.items():
        setattr(m, k, v)
    if contact:
        if m.contact is None:
            m.contact = ContactInformation(email=m.email)
        for k, v in contact.items():
            if getattr(m.contact, k) != v:
                setattr(m.contact, k, v)
                changed.append(k)
    if changed:
        audit.record(db, actor_id, "member.updated", "membership", m.id, fields=changed)
    return m


def search_stmt(q=None, category=None, status=None, university=None, department=None, batch=None,
                profession=None, archived=False, sort="name"):
    stmt = select(Membership).where(Membership.archived_at.isnot(None) if archived else Membership.archived_at.is_(None))
    if q:
        stmt = stmt.where(or_(like(Membership.full_name, q), like(Membership.email, q), like(Membership.member_code, q)))
    if category:
        stmt = stmt.where(Membership.category == category)
    if status:
        stmt = stmt.where(Membership.status == status)
    for column, value in ((Membership.university, university), (Membership.department, department),
                          (Membership.batch, batch), (Membership.profession, profession)):
        if value:
            stmt = stmt.where(like(column, value))
    order = {"name": func.lower(Membership.full_name), "newest": Membership.created_at.desc(),
             "batch": Membership.batch}.get(sort, func.lower(Membership.full_name))
    return stmt.order_by(order, Membership.id)


def admin_dict(m: Membership, include_contact: bool) -> dict:
    fields = ("id", "member_code", "profile_id", "full_name", "email", "district", "category", "status", "batch",
              "university", "department", "graduation_year", "profession", "organization", "archived_at", "created_at")
    out = {f: getattr(m, f) for f in fields}
    out["registered"] = m.profile_id is not None
    if include_contact and m.contact:
        out["phone"], out["address"] = m.contact.phone, m.contact.address
    return out


def profile_email(db: Session, user_id) -> str | None:
    p = db.get(Profile, user_id)
    return p.email if p else None
