import uuid
from datetime import datetime

from sqlalchemy import ForeignKey
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base, created, updated, uuid_pk


class News(Base):
    __tablename__ = "news"
    id: Mapped[uuid.UUID] = uuid_pk()
    title: Mapped[str]
    body: Mapped[str]
    image_path: Mapped[str | None]
    published: Mapped[bool] = mapped_column(default=False)
    published_at: Mapped[datetime | None]
    created_by: Mapped[uuid.UUID | None]
    created_at: Mapped[datetime] = created()
    updated_at: Mapped[datetime] = updated()


class Event(Base):
    __tablename__ = "events"
    id: Mapped[uuid.UUID] = uuid_pk()
    title: Mapped[str]
    description: Mapped[str]
    location: Mapped[str]
    starts_at: Mapped[datetime]
    ends_at: Mapped[datetime | None]
    capacity: Mapped[int | None]
    image_path: Mapped[str | None]
    published: Mapped[bool] = mapped_column(default=False)
    published_at: Mapped[datetime | None]
    created_by: Mapped[uuid.UUID | None]
    created_at: Mapped[datetime] = created()
    updated_at: Mapped[datetime] = updated()


class EventRegistration(Base):
    __tablename__ = "event_registrations"
    event_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("events.id"), primary_key=True)
    user_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("profiles.id"), primary_key=True)
    created_at: Mapped[datetime] = created()


class Committee(Base):
    __tablename__ = "committees"
    id: Mapped[uuid.UUID] = uuid_pk()
    name: Mapped[str]
    term: Mapped[str]
    is_current: Mapped[bool] = mapped_column(default=False)
    created_at: Mapped[datetime] = created()


class CommitteeMember(Base):
    __tablename__ = "committee_members"
    id: Mapped[uuid.UUID] = uuid_pk()
    committee_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("committees.id"))
    membership_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("memberships.id"))
    name: Mapped[str]
    designation: Mapped[str]
    note: Mapped[str | None]
    sort_order: Mapped[int] = mapped_column(default=100)


class Notification(Base):
    __tablename__ = "notifications"
    id: Mapped[uuid.UUID] = uuid_pk()
    user_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("profiles.id"))
    title: Mapped[str]
    body: Mapped[str]
    read_at: Mapped[datetime | None]
    created_at: Mapped[datetime] = created()


class ContactMessage(Base):
    __tablename__ = "contact_messages"
    id: Mapped[uuid.UUID] = uuid_pk()
    name: Mapped[str]
    email: Mapped[str]
    subject: Mapped[str]
    message: Mapped[str]
    handled: Mapped[bool] = mapped_column(default=False)
    created_at: Mapped[datetime] = created()


class SiteContent(Base):
    __tablename__ = "site_content"
    key: Mapped[str] = mapped_column(primary_key=True)
    value: Mapped[str] = mapped_column(default="")
    updated_at: Mapped[datetime] = updated()
