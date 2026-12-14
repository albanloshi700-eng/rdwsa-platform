from datetime import date
from decimal import Decimal
from uuid import UUID

from pydantic import AwareDatetime, EmailStr, Field, model_validator

from app.schemas.common import Input, Long, Name, Short, Title


class NewsIn(Input):
    title: Title
    body: Long = Field(min_length=1)
    published: bool = False


class EventIn(Input):
    title: Title
    description: Long = Field(min_length=1)
    location: Title
    starts_at: AwareDatetime
    ends_at: AwareDatetime | None = None
    capacity: int | None = Field(None, ge=1)
    published: bool = False

    @model_validator(mode="after")
    def order(self):
        if self.ends_at and self.ends_at < self.starts_at:
            raise ValueError("The event cannot end before it starts")
        return self


class CommitteeIn(Input):
    name: Title
    term: Name
    is_current: bool = False


class CommitteeMemberIn(Input):
    name: Name | None = None
    member_code: Short | None = None
    designation: Name
    note: Short | None = None
    sort_order: int = Field(100, ge=0, le=10000)


class ContactIn(Input):
    name: Name
    email: EmailStr
    subject: Title
    message: Long = Field(min_length=10, max_length=3000)
    website: Short | None = None  # honeypot


class SiteContentIn(Input):
    values: dict[str, str]


class Announcement(Input):
    title: Title
    body: Long = Field(min_length=1, max_length=3000)
    send_email: bool = False


class DonationIn(Input):
    donor_name: Name
    member_code: Short | None = None
    amount: Decimal = Field(gt=0, max_digits=12, decimal_places=2)
    method: Short | None = None
    note: Short | None = None
    occurred_on: date


class ExpenseIn(Input):
    title: Title
    category: Short | None = None
    amount: Decimal = Field(gt=0, max_digits=12, decimal_places=2)
    note: Short | None = None
    occurred_on: date


class RoleChange(Input):
    role: str


class AccountStatus(Input):
    account_status: str = Field(pattern="^(active|disabled)$")


class Ref(Input):
    id: UUID
