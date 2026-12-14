"""Everything a signed-in member can see or change about their own record."""
import uuid

import segno
from fastapi import APIRouter, Depends, Response, UploadFile
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.config import get_settings
from app.database import get_db
from app.dependencies.auth import CurrentUser, require_member
from app.models import Career, ContactInformation, Education
from app.schemas.members import CareerIn, EducationIn, Graduate, PrivacyUpdate, ProfileUpdate
from app.services import audit
from app.services.storage import PRIVATE_BUCKET, storage
from app.utils.errors import conflict, not_found
from app.utils.files import MAX_IMAGE_BYTES, process_image

router = APIRouter(prefix="/profiles/me", tags=["profiles"])
HISTORY = {"education": (Education, EducationIn), "career": (Career, CareerIn)}
PRIVACY_FIELDS = ("organization_visibility", "photo_visibility", "listed_publicly")


def serialise(row, fields) -> dict:
    return {f: getattr(row, f) for f in ("id", *fields)}


def view(db: Session, user: CurrentUser) -> dict:
    m = user.membership
    c = m.contact or ContactInformation(email=m.email, email_visibility="private",
                                        phone_visibility="private", address_visibility="private")
    education = [serialise(r, EducationIn.model_fields) for r in db.scalars(
        select(Education).where(Education.membership_id == m.id).order_by(Education.start_year.desc()))]
    career = [serialise(r, CareerIn.model_fields) for r in db.scalars(
        select(Career).where(Career.membership_id == m.id).order_by(Career.start_year.desc()))]
    checks = {"photo": m.photo_path, "phone": c.phone, "address": c.address, "district": m.district,
              "university": m.university, "department": m.department, "batch": m.batch,
              "profession or bio": m.profession or m.bio, "education history": education}
    missing = [k for k, v in checks.items() if not v]
    out = {f: getattr(m, f) for f in ("id", "member_code", "full_name", "email", "category", "status", "district",
                                      "batch", "university", "department", "graduation_year", "profession",
                                      "organization", "bio")}
    out.update(contact_email=c.email, phone=c.phone, address=c.address,
               privacy={**{f: getattr(c, f) for f in ("email_visibility", "phone_visibility", "address_visibility")},
                        **{f: getattr(m, f) for f in PRIVACY_FIELDS}},
               education=education, career=career, missing=missing,
               completion=round(100 * (len(checks) - len(missing)) / len(checks)),
               photo_url=storage.signed_urls([m.photo_path]).get(m.photo_path) if m.photo_path else None)
    return out


def own_contact(user: CurrentUser) -> ContactInformation:
    if user.membership.contact is None:
        user.membership.contact = ContactInformation(email=user.membership.email)
    return user.membership.contact


@router.get("")
def read(db: Session = Depends(get_db), user: CurrentUser = Depends(require_member)):
    return view(db, user)


@router.patch("")
def update(body: ProfileUpdate, db: Session = Depends(get_db), user: CurrentUser = Depends(require_member)):
    data = body.model_dump(exclude_unset=True)
    contact = own_contact(user)
    for source, target in (("contact_email", "email"), ("phone", "phone"), ("address", "address")):
        if source in data:
            setattr(contact, target, data.pop(source))
    for key, value in data.items():
        setattr(user.membership, key, value)
    db.commit()
    return view(db, user)


@router.put("/privacy")
def privacy(body: PrivacyUpdate, db: Session = Depends(get_db), user: CurrentUser = Depends(require_member)):
    contact = own_contact(user)
    for key, value in body.model_dump().items():
        setattr(user.membership if key in PRIVACY_FIELDS else contact, key, value)
    db.commit()
    return view(db, user)


@router.post("/graduate")
def graduate(body: Graduate, db: Session = Depends(get_db), user: CurrentUser = Depends(require_member)):
    m = user.membership
    if m.category == "alumni":
        raise conflict("You are already listed as alumni")
    m.category, m.graduation_year = "alumni", body.graduation_year
    audit.record(db, user.id, "member.category_changed", "membership", m.id, old="student", new="alumni")
    db.commit()
    return view(db, user)


@router.post("/photo")
def photo(file: UploadFile, db: Session = Depends(get_db), user: CurrentUser = Depends(require_member)):
    m = user.membership
    name, data = process_image(file.file.read(MAX_IMAGE_BYTES + 1), file.filename or "")
    path = f"{m.id}/{name}"
    storage.upload(PRIVATE_BUCKET, path, data)
    old, m.photo_path = m.photo_path, path
    db.commit()
    if old:
        storage.remove(PRIVATE_BUCKET, old)
    return view(db, user)


@router.get("/card")
def card(user: CurrentUser = Depends(require_member)):
    m = user.membership
    url = f"{get_settings().frontend_url.rstrip('/')}/verify.html#t={m.card_token}"
    qr = segno.make(url, error="m").svg_data_uri(scale=4, border=2, dark="#1d3557", light="#ffffff")
    return {"full_name": m.full_name, "member_code": m.member_code, "category": m.category, "status": m.status,
            "university": m.university, "verify_url": url, "qr": qr,
            "photo_url": storage.signed_urls([m.photo_path]).get(m.photo_path) if m.photo_path else None}


def _history(kind: str):
    model, schema = HISTORY[kind]

    def add(body: schema, db: Session = Depends(get_db), user: CurrentUser = Depends(require_member)):
        row = model(membership_id=user.membership.id, **body.model_dump())
        db.add(row)
        db.commit()
        return serialise(row, schema.model_fields)

    def remove(item_id: uuid.UUID, db: Session = Depends(get_db), user: CurrentUser = Depends(require_member)):
        row = db.get(model, item_id)
        if not row or row.membership_id != user.membership.id:
            raise not_found("Entry")
        db.delete(row)
        db.commit()
        return Response(status_code=204)

    router.add_api_route(f"/{kind}", add, methods=["POST"], status_code=201, name=f"add_{kind}")
    router.add_api_route(f"/{kind}/{{item_id}}", remove, methods=["DELETE"], status_code=204, name=f"delete_{kind}")


for _kind in HISTORY:
    _history(_kind)
