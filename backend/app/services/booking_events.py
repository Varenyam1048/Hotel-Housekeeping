from datetime import UTC, datetime
from typing import Literal

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.errors import AppError
from app.models import (
    BookingEvent,
    BookingEventOutcome,
    BookingEventType,
    Room,
    RoomStatus,
)
from app.services.housekeeping import apply_checkout_changes, cancel_open_cleaning_tasks

EventResult = tuple[BookingEvent, BookingEventOutcome | Literal["duplicate"]]


def process_booking_event(
    session: Session,
    *,
    event_id: str,
    event_type: BookingEventType,
    room_number: str,
    occurred_at: datetime,
) -> EventResult:
    occurred_at = occurred_at.astimezone(UTC)
    try:
        with session.begin():
            existing = session.get(BookingEvent, event_id)
            if existing is not None:
                return duplicate_result_or_raise(
                    existing,
                    event_type=event_type,
                    room_number=room_number,
                    occurred_at=occurred_at,
                )

            room = session.scalar(
                select(Room).where(Room.number == room_number).with_for_update()
            )
            if room is None:
                raise AppError(404, "room_not_found", f"Room {room_number} was not found.")

            outcome = BookingEventOutcome.APPLIED
            if room.last_booking_at is not None and occurred_at <= room.last_booking_at:
                outcome = BookingEventOutcome.STALE

            event = BookingEvent(
                event_id=event_id,
                type=event_type,
                room=room_number,
                occurred_at=occurred_at,
                outcome=outcome,
            )
            session.add(event)

            if outcome == BookingEventOutcome.APPLIED:
                apply_event_to_room(session, room, event_type, occurred_at)

            session.flush()
        return event, outcome
    except IntegrityError:
        session.rollback()
        with session.begin():
            existing = session.get(BookingEvent, event_id)
            if existing is None:
                raise
            return duplicate_result_or_raise(
                existing,
                event_type=event_type,
                room_number=room_number,
                occurred_at=occurred_at,
            )


def apply_event_to_room(
    session: Session,
    room: Room,
    event_type: BookingEventType,
    occurred_at: datetime,
) -> None:
    if event_type == BookingEventType.CHECKOUT:
        apply_checkout_changes(session, room, occurred_at)
        return

    room.status = RoomStatus.OCCUPIED
    room.arrival_date = None
    room.last_booking_at = occurred_at
    cancel_open_cleaning_tasks(session, room.number, "guest checked in")


def duplicate_result_or_raise(
    existing: BookingEvent,
    *,
    event_type: BookingEventType,
    room_number: str,
    occurred_at: datetime,
) -> EventResult:
    same_content = (
        existing.type == event_type
        and existing.room == room_number
        and existing.occurred_at == occurred_at
    )
    if not same_content:
        raise AppError(
            409,
            "event_id_conflict",
            f"Event {existing.event_id} already exists with different content.",
        )
    return existing, "duplicate"
