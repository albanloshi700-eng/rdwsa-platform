from uuid import UUID

from pydantic import BaseModel, EmailStr, Field, model_validator

from app.schemas.common import Category, Input, Long, Name, Phone, Short, Status, Visibility

Year = int | None


class MemberCreate(Input):
    full_name: Name
    email: EmailStr
    category: Category = "student"
    status: Status = "pending_verification"
    phone: Phone | None = None
    district: Short | None = None
    batch: Short | None = None
    university: Short | None = None
    department: Short | None = None
    graduation_year: Year = Field(None, ge=1950, le=2100)
    profession: Short | None = None
    organization: Short | None = None
    address: Long | None = None
    allow_duplicate: bool = False


class MemberUpdate(Input):
    full_name: Name | None = None
    email: EmailStr | None = None
    category: Category | None = None
    status: Status | None = None
    phone: Phone | None = None
    district: Short | None = None
    batch: Short | None = None
    university: Short | None = None
    department: Short | None = None
    graduation_year: Year = Field(None, ge=1950, le=2100)
    profession: Short | None = None
    organization: Short | None = None
    address: Long | None = None

    @model_validator(mode="after")
    def required_stay_set(self):
        for f in ("full_name", "email", "category", "status"):
            if f in self.model_fields_set and getattr(self, f) is None:
                raise ValueError(f"{f} cannot be empty")
        return self


class ProfileUpdate(Input):
    """What a member may change about themselves. Official fields are deliberately absent."""
    district: Short | None = None
    batch: Short | None = None
    university: Short | None = None
    department: Short | None = None
    graduation_year: Year = Field(None, ge=1950, le=2100)
    profession: Short | None = None
    organization: Short | None = None
    bio: Long | None = None
    contact_email: EmailStr | None = None
    phone: Phone | None = None
    address: Long | None = None


class PrivacyUpdate(Input):
    email_visibility: Visibility
    phone_visibility: Visibility
    address_visibility: Visibility
    organization_visibility: Visibility
    photo_visibility: Visibility
    listed_publicly: bool


class Graduate(Input):
    graduation_year: int = Field(ge=1950, le=2100)


class EducationIn(Input):
    institution: Name
    degree: Name
    field: Short | None = None
    start_year: Year = Field(None, ge=1950, le=2100)
    end_year: Year = Field(None, ge=1950, le=2100)

    @model_validator(mode="after")
    def years(self):
        if self.start_year and self.end_year and self.end_year < self.start_year:
            raise ValueError("End year cannot be before start year")
        return self


class CareerIn(Input):
    title: Name
    organization: Name
    start_year: Year = Field(None, ge=1950, le=2100)
    end_year: Year = Field(None, ge=1950, le=2100)

    @model_validator(mode="after")
    def years(self):
        if self.start_year and self.end_year and self.end_year < self.start_year:
            raise ValueError("End year cannot be before start year")
        return self


class Ids(BaseModel):
    ids: list[UUID] = Field(min_length=1, max_length=500)
