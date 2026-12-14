import uuid
from datetime import datetime

from sqlalchemy import ForeignKey
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base, created, db_default, updated, uuid_pk


class Membership(Base):
    __tablename__ = "memberships"
    id: Mapped[uuid.UUID] = uuid_pk()
    member_code: Mapped[str] = db_default()
    profile_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("profiles.id"))
    full_name: Mapped[str]
    email: Mapped[str]
    district: Mapped[str | None]
    category: Mapped[str] = mapped_column(default="student")
    status: Mapped[str] = mapped_column(default="pending_verification")
    batch: Mapped[str | None]
    university: Mapped[str | None]
    department: Mapped[str | None]
    graduation_year: Mapped[int | None]
    profession: Mapped[str | None]
    organization: Mapped[str | None]
    bio: Mapped[str | None]
    photo_path: Mapped[str | None]
    listed_publicly: Mapped[bool] = mapped_column(default=True)
    organization_visibility: Mapped[str] = mapped_column(default="members")
    photo_visibility: Mapped[str] = mapped_column(default="members")
    card_token: Mapped[str] = db_default()
    archived_at: Mapped[datetime | None]
    created_by: Mapped[uuid.UUID | None]
    created_at: Mapped[datetime] = created()
    updated_at: Mapped[datetime] = updated()

    contact: Mapped["ContactInformation | None"] = relationship(cascade="all, delete-orphan", lazy="selectin")


class ContactInformation(Base):
    __tablename__ = "contact_information"
    membership_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("memberships.id"), primary_key=True)
    email: Mapped[str | None]
    phone: Mapped[str | None]
    address: Mapped[str | None]
    email_visibility: Mapped[str] = mapped_column(default="private")
    phone_visibility: Mapped[str] = mapped_column(default="private")
    address_visibility: Mapped[str] = mapped_column(default="private")
    updated_at: Mapped[datetime] = updated()


class Education(Base):
    __tablename__ = "education"
    id: Mapped[uuid.UUID] = uuid_pk()
    membership_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("memberships.id"))
    institution: Mapped[str]
    degree: Mapped[str]
    field: Mapped[str | None]
    start_year: Mapped[int | None]
    end_year: Mapped[int | None]


class Career(Base):
    __tablename__ = "career"
    id: Mapped[uuid.UUID] = uuid_pk()
    membership_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("memberships.id"))
    title: Mapped[str]
    organization: Mapped[str]
    start_year: Mapped[int | None]
    end_year: Mapped[int | None]
