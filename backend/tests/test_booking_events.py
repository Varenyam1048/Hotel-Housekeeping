from datetime import UTC, datetime

from fastapi.testclient import TestClient
from sqlalchemy import func, select
from sqlalchemy.orm import Session, sessionmaker

from app.models import (
    BookingEvent,
    BookingEventOutcome,
    Note,
    Room,
    RoomStatus,
    Task,
    TaskKind,
    TaskStatus,
)

EVENTS = [
    {
        "event_id": "e1",
        "type": "checkout",
        "room": "101",
        "occurred_at": "2027-01-10T10:00:00Z",
    },
    {
        "event_id": "e1",
        "type": "checkout",
        "room": "101",
        "occurred_at": "2027-01-10T10:00:00Z",
    },
    {
        "event_id": "e2",
        "type": "checkin",
        "room": "102",
        "occurred_at": "2027-01-10T14:00:00Z",
    },
    {
        "event_id": "e3",
        "type": "checkout",
        "room": "102",
        "occurred_at": "2027-01-10T09:00:00Z",
    },
]


def test_sample_events_are_idempotent_and_ignore_stale_event(
    client: TestClient, session_factory: sessionmaker[Session]
) -> None:
    responses = [client.post("/api/booking-events", json=event) for event in EVENTS]

    assert [response.status_code for response in responses] == [200, 200, 200, 200]
    assert [response.json()["outcome"] for response in responses] == [
        "applied",
        "duplicate",
        "applied",
        "stale",
    ]

    with session_factory() as session:
        room_101 = session.get(Room, "101")
        room_102 = session.get(Room, "102")
        assert room_101 is not None
        assert room_102 is not None
        assert room_101.status == RoomStatus.DIRTY
        assert room_101.guest_name is None
        assert room_101.last_booking_at == datetime(2027, 1, 10, 10, tzinfo=UTC)
        assert room_102.status == RoomStatus.OCCUPIED
        assert room_102.arrival_date is None
        assert room_102.last_booking_at == datetime(2027, 1, 10, 14, tzinfo=UTC)
        assert open_cleaning_count(session, "101") == 1
        assert open_cleaning_count(session, "102") == 0
        assert session.scalar(select(func.count()).select_from(BookingEvent)) == 3
        stale_event = session.get(BookingEvent, "e3")
        assert stale_event is not None
        assert stale_event.outcome == BookingEventOutcome.STALE

        note = session.scalar(select(Note).where(Note.room_number == "101"))
        request_task = session.scalar(
            select(Task).where(Task.room_number == "101", Task.kind == TaskKind.REQUEST)
        )
        assert note is not None and note.active is False
        assert request_task is not None
        assert request_task.status == TaskStatus.CANCELLED
        assert request_task.cancel_reason == "guest checked out"


def test_checkin_and_checkout_in_opposite_order_use_event_time(
    client: TestClient, session_factory: sessionmaker[Session]
) -> None:
    checkout_first = client.post("/api/booking-events", json=EVENTS[3])
    checkin_second = client.post("/api/booking-events", json=EVENTS[2])

    assert checkout_first.json()["outcome"] == "applied"
    assert checkin_second.json()["outcome"] == "applied"
    with session_factory() as session:
        room = session.get(Room, "102")
        assert room is not None
        assert room.status == RoomStatus.OCCUPIED
        assert room.last_booking_at == datetime(2027, 1, 10, 14, tzinfo=UTC)
        assert open_cleaning_count(session, "102") == 0
        cleaning_task = session.scalar(
            select(Task).where(Task.room_number == "102", Task.kind == TaskKind.CLEANING)
        )
        assert cleaning_task is not None
        assert cleaning_task.status == TaskStatus.CANCELLED
        assert cleaning_task.cancel_reason == "guest checked in"


def test_same_event_id_with_different_content_returns_conflict(client: TestClient) -> None:
    assert client.post("/api/booking-events", json=EVENTS[0]).status_code == 200
    changed = {**EVENTS[0], "room": "102"}

    response = client.post("/api/booking-events", json=changed)

    assert response.status_code == 409
    assert response.json()["error"]["code"] == "event_id_conflict"


def open_cleaning_count(session: Session, room_number: str) -> int:
    return session.scalar(
        select(func.count())
        .select_from(Task)
        .where(
            Task.room_number == room_number,
            Task.kind == TaskKind.CLEANING,
            Task.status == TaskStatus.OPEN,
        )
    )
