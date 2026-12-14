import uuid
from datetime import datetime

from sqlalchemy import ForeignKey
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base, created, uuid_pk


class Invitation(Base):
    __tablename__ = "invitations"
    id: Mapped[uuid.UUID] = uuid_pk()
    membership_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("memberships.id"))
    email: Mapped[str]
    token_hash: Mapped[str]
    code_hash: Mapped[str]
    expires_at: Mapped[datetime]
    max_uses: Mapped[int] = mapped_column(default=1)
    use_count: Mapped[int] = mapped_column(default=0)
    used_at: Mapped[datetime | None]
    used_by: Mapped[uuid.UUID | None]
    revoked_at: Mapped[datetime | None]
    revoked_by: Mapped[uuid.UUID | None]
    delivery_status: Mapped[str] = mapped_column(default="not_sent")
    delivery_error: Mapped[str | None]
    sent_at: Mapped[datetime | None]
    created_by: Mapped[uuid.UUID | None]
    created_at: Mapped[datetime] = created()


class InvitationLog(Base):
    __tablename__ = "invitation_logs"
    id: Mapped[int] = mapped_column(primary_key=True)
    invitation_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("invitations.id"))
    event: Mapped[str]
    actor_id: Mapped[uuid.UUID | None]
    created_at: Mapped[datetime] = created()
