import uuid
from datetime import date, datetime
from decimal import Decimal

from sqlalchemy import ForeignKey, Numeric
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base, created, uuid_pk


class Donation(Base):
    __tablename__ = "donations"
    id: Mapped[uuid.UUID] = uuid_pk()
    donor_name: Mapped[str]
    membership_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("memberships.id"))
    amount: Mapped[Decimal] = mapped_column(Numeric(12, 2))
    method: Mapped[str | None]
    note: Mapped[str | None]
    occurred_on: Mapped[date]
    recorded_by: Mapped[uuid.UUID | None]
    created_at: Mapped[datetime] = created()


class Expense(Base):
    __tablename__ = "expenses"
    id: Mapped[uuid.UUID] = uuid_pk()
    title: Mapped[str]
    category: Mapped[str | None]
    amount: Mapped[Decimal] = mapped_column(Numeric(12, 2))
    note: Mapped[str | None]
    occurred_on: Mapped[date]
    recorded_by: Mapped[uuid.UUID | None]
    created_at: Mapped[datetime] = created()


class Transaction(Base):
    __tablename__ = "transactions"
    id: Mapped[int] = mapped_column(primary_key=True)
    kind: Mapped[str]
    amount: Mapped[Decimal] = mapped_column(Numeric(12, 2))
    description: Mapped[str]
    donation_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("donations.id"))
    expense_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("expenses.id"))
    occurred_on: Mapped[date]
    recorded_by: Mapped[uuid.UUID | None]
    created_at: Mapped[datetime] = created()
