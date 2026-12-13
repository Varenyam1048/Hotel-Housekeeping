from datetime import UTC, date, datetime
from enum import StrEnum

from sqlalchemy import Boolean, Date, DateTime, ForeignKey, String, Text
from sqlalchemy import Enum as SAEnum
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.types import TypeDecorator

from app.db import Base


class RoomStatus(StrEnum):
    OCCUPIED = "occupied"
    DIRTY = "dirty"
    READY = "ready"


class TaskKind(StrEnum):
    CLEANING = "cleaning"
    REQUEST = "request"


class TaskStatus(StrEnum):
    OPEN = "open"
    DONE = "done"
    CANCELLED = "cancelled"


class TaskSource(StrEnum):
    SYSTEM = "system"
    GUEST = "guest"
    STAFF = "staff"


class GuestRequestStatus(StrEnum):
    PENDING = "pending"
    PROCESSED = "processed"
    NEEDS_REVIEW = "needs_review"
    RESOLVED = "resolved"
    DISMISSED = "dismissed"


class BookingEventType(StrEnum):
    CHECKOUT = "checkout"
    CHECKIN = "checkin"


class BookingEventOutcome(StrEnum):
    APPLIED = "applied"
    STALE = "stale"


class UTCDateTime(TypeDecorator[datetime]):
    """Store UTC and restore tzinfo when a database returns a naive datetime."""

    impl = DateTime(timezone=True)
    cache_ok = True

    def process_bind_param(self, value: datetime | None, dialect: object) -> datetime | None:
        if value is None:
            return None
        if value.tzinfo is None:
            raise ValueError("datetime values must include timezone information")
        return value.astimezone(UTC)

    def process_result_value(self, value: datetime | None, dialect: object) -> datetime | None:
        if value is None:
            return None
        if value.tzinfo is None:
            return value.replace(tzinfo=UTC)
        return value.astimezone(UTC)


def utc_now() -> datetime:
    return datetime.now(UTC)


class Room(Base):
    __tablename__ = "rooms"

    number: Mapped[str] = mapped_column(String(10), primary_key=True)
    status: Mapped[RoomStatus] = mapped_column(
        SAEnum(
            RoomStatus,
            values_callable=lambda choices: [choice.value for choice in choices],
            native_enum=False,
            create_constraint=True,
        ),
        default=RoomStatus.READY,
    )
    guest_name: Mapped[str | None] = mapped_column(String(100))
    arrival_date: Mapped[date | None] = mapped_column(Date)
    last_booking_at: Mapped[datetime | None] = mapped_column(UTCDateTime())

    tasks: Mapped[list["Task"]] = relationship(back_populates="room", cascade="all, delete-orphan")
    notes: Mapped[list["Note"]] = relationship(back_populates="room", cascade="all, delete-orphan")
    guest_requests: Mapped[list["GuestRequest"]] = relationship(
        back_populates="room", cascade="all, delete-orphan"
    )


class BookingEvent(Base):
    __tablename__ = "booking_events"

    event_id: Mapped[str] = mapped_column(String(100), primary_key=True)
    type: Mapped[BookingEventType] = mapped_column(
        SAEnum(
            BookingEventType,
            values_callable=lambda choices: [choice.value for choice in choices],
            native_enum=False,
            create_constraint=True,
        )
    )
    room: Mapped[str] = mapped_column(ForeignKey("rooms.number", ondelete="CASCADE"))
    occurred_at: Mapped[datetime] = mapped_column(UTCDateTime())
    received_at: Mapped[datetime] = mapped_column(UTCDateTime(), default=utc_now)
    outcome: Mapped[BookingEventOutcome] = mapped_column(
        SAEnum(
            BookingEventOutcome,
            values_callable=lambda choices: [choice.value for choice in choices],
            native_enum=False,
            create_constraint=True,
        )
    )


class Task(Base):
    __tablename__ = "tasks"

    id: Mapped[int] = mapped_column(primary_key=True)
    room_number: Mapped[str] = mapped_column(ForeignKey("rooms.number", ondelete="CASCADE"))
    kind: Mapped[TaskKind] = mapped_column(
        SAEnum(
            TaskKind,
            values_callable=lambda choices: [choice.value for choice in choices],
            native_enum=False,
            create_constraint=True,
        )
    )
    title: Mapped[str] = mapped_column(String(200))
    detail: Mapped[str] = mapped_column(Text, default="")
    status: Mapped[TaskStatus] = mapped_column(
        SAEnum(
            TaskStatus,
            values_callable=lambda choices: [choice.value for choice in choices],
            native_enum=False,
            create_constraint=True,
        ),
        default=TaskStatus.OPEN,
    )
    assignee: Mapped[str | None] = mapped_column(String(100))
    source: Mapped[TaskSource] = mapped_column(
        SAEnum(
            TaskSource,
            values_callable=lambda choices: [choice.value for choice in choices],
            native_enum=False,
            create_constraint=True,
        )
    )
    request_id: Mapped[int | None] = mapped_column(ForeignKey("guest_requests.id"))
    created_at: Mapped[datetime] = mapped_column(UTCDateTime(), default=utc_now)
    completed_at: Mapped[datetime | None] = mapped_column(UTCDateTime())
    cancel_reason: Mapped[str | None] = mapped_column(String(200))

    room: Mapped[Room] = relationship(back_populates="tasks")


class Note(Base):
    __tablename__ = "notes"

    id: Mapped[int] = mapped_column(primary_key=True)
    room_number: Mapped[str] = mapped_column(ForeignKey("rooms.number", ondelete="CASCADE"))
    text: Mapped[str] = mapped_column(Text)
    active: Mapped[bool] = mapped_column(Boolean, default=True)
    request_id: Mapped[int | None] = mapped_column(ForeignKey("guest_requests.id"))
    created_at: Mapped[datetime] = mapped_column(UTCDateTime(), default=utc_now)

    room: Mapped[Room] = relationship(back_populates="notes")


class GuestRequest(Base):
    __tablename__ = "guest_requests"

    id: Mapped[int] = mapped_column(primary_key=True)
    room_number: Mapped[str] = mapped_column(ForeignKey("rooms.number", ondelete="CASCADE"))
    message: Mapped[str] = mapped_column(Text)
    status: Mapped[GuestRequestStatus] = mapped_column(
        SAEnum(
            GuestRequestStatus,
            values_callable=lambda choices: [choice.value for choice in choices],
            native_enum=False,
            create_constraint=True,
        ),
        default=GuestRequestStatus.PENDING,
    )
    review_reason: Mapped[str | None] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(UTCDateTime(), default=utc_now)
    updated_at: Mapped[datetime] = mapped_column(UTCDateTime(), default=utc_now, onupdate=utc_now)

    room: Mapped[Room] = relationship(back_populates="guest_requests")
