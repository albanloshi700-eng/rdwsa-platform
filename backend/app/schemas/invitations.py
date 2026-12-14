from uuid import UUID

from pydantic import BaseModel, EmailStr, Field

from app.schemas.common import Input


class Generate(Input):
    member_ids: list[UUID] = Field(min_length=1, max_length=500)
    send_email: bool = False
    expires_in_days: int | None = Field(None, ge=1, le=60)


class Check(Input):
    secret: str = Field(min_length=8, max_length=200)
    email: EmailStr


class Register(Check):
    password: str = Field(min_length=10, max_length=72)


class Generated(BaseModel):
    invitation_id: UUID
    member_id: UUID
    full_name: str
    email: str
    link: str
    code: str
    expires_at: str
