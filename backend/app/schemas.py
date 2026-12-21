import re
from datetime import date, datetime
from typing import Annotated, Literal
from uuid import UUID

from pydantic import AnyHttpUrl, AwareDatetime, BaseModel, ConfigDict, Field, SecretStr, field_validator, model_validator

Name = Annotated[str, Field(min_length=2, max_length=100)]
Price = Annotated[int, Field(ge=0, le=100_000_000)]


class Input(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)


class Login(Input):
    email: Annotated[str, Field(max_length=254, pattern=r"^[^\s@]+@[^\s@]+\.[^\s@]+$")]
    password: SecretStr = Field(min_length=1, max_length=256)


class Contact(Input):
    name: Name
    phone: str = Field(min_length=7, max_length=24)

    @field_validator("phone")
    @classmethod
    def normalize_phone(cls, phone):
        normalized = re.sub(r"[ ().-]", "", phone)
        if normalized.startswith("00"):
            normalized = "+" + normalized[2:]
        elif re.fullmatch(r"0[0-9]{9}", normalized):
            normalized = "+994" + normalized[1:]
        if not re.fullmatch(r"\+[1-9][0-9]{7,14}", normalized):
            raise ValueError("Use an international phone number")
        return normalized


class BookingTime(Input):
    employee_id: UUID
    starts_at: AwareDatetime


class BookingIn(Contact, BookingTime):
    service_id: UUID


class TicketIn(Contact):
    service_id: UUID


class Track(Input):
    token: str = Field(pattern=r"^[a-zA-Z0-9_-]{43}$")


class TrackAvailability(Track):
    employee_id: UUID
    day: date


class TrackReschedule(Track, BookingTime):
    pass


class EmployeeIn(Input):
    name: Name
    title: str = Field(default="", max_length=100)
    title_az: str = Field(default="", max_length=100)
    active: bool = True
    bio_en: str = Field(default="", max_length=650)
    bio_az: str = Field(default="", max_length=650)
    service_ids: list[UUID] = Field(default_factory=list, max_length=250)


class ServiceIn(Input):
    name_en: Name
    name_az: Name
    duration: int = Field(ge=5, le=480)
    price: Price
    active: bool = True
    category_id: UUID | None = None
    description_en: str = Field(default="", max_length=900)
    description_az: str = Field(default="", max_length=900)


class CategoryIn(Input):
    name_en: Name
    name_az: Name


class ShiftIn(Input):
    weekday: int = Field(ge=0, le=6)
    starts: int = Field(ge=0, le=1439)
    ends: int = Field(ge=1, le=1440)

    @model_validator(mode="after")
    def validate_range(self):
        if self.starts >= self.ends:
            raise ValueError("End must follow start")
        return self


class ScheduleIn(Input):
    shifts: list[ShiftIn] = Field(max_length=42)


class BlockIn(Input):
    employee_id: UUID
    starts_at: AwareDatetime
    ends_at: AwareDatetime
    reason: str = Field(default="", max_length=160)

    @model_validator(mode="after")
    def validate_range(self):
        if self.ends_at <= self.starts_at or (self.ends_at - self.starts_at).days > 92:
            raise ValueError("Choose a block between zero and 93 days")
        return self


class BookingStatus(Input):
    status: Literal["confirmed", "completed", "cancelled", "no_show"]


class TicketStatus(Input):
    status: Literal["serving", "completed", "cancelled", "skipped"]


class Dispatch(Input):
    employee_id: UUID
    mode: Literal["call", "start"] = "start"


class PaymentIn(Input):
    amount: int = Field(gt=0, le=100_000_000)
    method: Literal["cash", "card", "other"]


class CustomerIn(Contact):
    notes: str = Field(default="", max_length=1000)


class BusinessProfileIn(Input):
    name: Name
    address: str = Field(default="", max_length=240)
    phone: str = Field(default="", pattern=r"^(\+[1-9][0-9]{7,14})?$")
    website: AnyHttpUrl | None = None
    social_url: AnyHttpUrl | None = None
    description_en: str = Field(default="", max_length=1200)
    description_az: str = Field(default="", max_length=1200)
    opening_hours: list[ShiftIn] = Field(default_factory=list, max_length=42)

    @model_validator(mode="after")
    def opening_hours_do_not_overlap(self):
        shifts = sorted(self.opening_hours, key=lambda item: (item.weekday, item.starts))
        if any(left.weekday == right.weekday and left.ends > right.starts
               for left, right in zip(shifts, shifts[1:])):
            raise ValueError("Opening hours overlap")
        return self


class ExpenseCategoryIn(Input):
    name: Name


class ExpenseIn(Input):
    category_id: UUID
    day: date
    amount: int = Field(gt=0, le=100_000_000)
    description: str = Field(min_length=2, max_length=250)

    @field_validator("day")
    @classmethod
    def valid_expense_date(cls, value):
        if not 1970 <= value.year <= 2100:
            raise ValueError("Choose a date between 1970 and 2100")
        return value


class NotificationsIn(Input):
    notify_bookings: bool
    notify_queue: bool


class StaffAccountIn(Input):
    email: str = Field(max_length=254, pattern=r"^[^\s@]+@[^\s@]+\.[^\s@]+$")
    password: SecretStr = Field(min_length=12, max_length=256)


class StaffAccountEdit(Input):
    email: str = Field(max_length=254, pattern=r"^[^\s@]+@[^\s@]+\.[^\s@]+$")
    active: bool
    password: SecretStr | None = Field(default=None, min_length=12, max_length=256)
