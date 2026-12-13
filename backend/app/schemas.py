from datetime import date, datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.models import (
    BookingEventOutcome,
    BookingEventType,
    GuestRequestStatus,
    RoomStatus,
    TaskKind,
    TaskSource,
    TaskStatus,
)


class HealthResponse(BaseModel):
    status: Literal["ok"]


class AssignRequest(BaseModel):
    cleaner: str = Field(min_length=1, max_length=100)


class TaskResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    room_number: str
    kind: TaskKind
    title: str
    detail: str
    status: TaskStatus
    assignee: str | None
    source: TaskSource
    request_id: int | None
    created_at: datetime
    completed_at: datetime | None
    cancel_reason: str | None


class NoteResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    room_number: str
    text: str
    active: bool
    request_id: int | None
    created_at: datetime


class RoomSummaryResponse(BaseModel):
    number: str
    status: RoomStatus
    guest_name: str | None
    arrival_date: date | None
    last_booking_at: datetime | None
    open_task_count: int
    assignee: str | None
    note_count: int
    arriving_today: bool


class RoomDetailResponse(BaseModel):
    number: str
    status: RoomStatus
    guest_name: str | None
    arrival_date: date | None
    last_booking_at: datetime | None
    tasks: list[TaskResponse]
    notes: list[NoteResponse]


class CleanersResponse(BaseModel):
    cleaners: list[str]


class GuestRequestCreate(BaseModel):
    room_number: str = Field(min_length=1, max_length=10)
    message: str = Field(min_length=1, max_length=500)

    @field_validator("room_number", "message", mode="before")
    @classmethod
    def trim_text(cls, value: object) -> object:
        return value.strip() if isinstance(value, str) else value


class GuestRequestAccepted(BaseModel):
    request_id: int
    message: str


class ReviewRequestResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    room_number: str
    message: str
    status: GuestRequestStatus
    review_reason: str | None
    created_at: datetime
    updated_at: datetime


class StaffItemRequest(BaseModel):
    kind: Literal["task", "note"]
    title: str = Field(min_length=1, max_length=200)
    detail: str = Field(min_length=1, max_length=1000)

    @field_validator("title", "detail", mode="before")
    @classmethod
    def trim_text(cls, value: object) -> object:
        return value.strip() if isinstance(value, str) else value


class ResolveRequest(BaseModel):
    items: list[StaffItemRequest] = Field(min_length=1, max_length=20)


class DismissRequest(BaseModel):
    reason: str = Field(min_length=1, max_length=1000)

    @field_validator("reason", mode="before")
    @classmethod
    def trim_reason(cls, value: object) -> object:
        return value.strip() if isinstance(value, str) else value


class BookingEventRequest(BaseModel):
    event_id: str = Field(min_length=1, max_length=100)
    type: BookingEventType
    room: str = Field(min_length=1, max_length=10)
    occurred_at: datetime

    @field_validator("event_id", "room", mode="before")
    @classmethod
    def trim_text(cls, value: object) -> object:
        return value.strip() if isinstance(value, str) else value

    @field_validator("occurred_at")
    @classmethod
    def require_timezone(cls, value: datetime) -> datetime:
        if value.tzinfo is None or value.utcoffset() is None:
            raise ValueError("must include a timezone")
        return value


class BookingEventResponse(BaseModel):
    event_id: str
    type: BookingEventType
    room: str
    occurred_at: datetime
    received_at: datetime
    outcome: BookingEventOutcome | Literal["duplicate"]
