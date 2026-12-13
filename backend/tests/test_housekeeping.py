from datetime import UTC

from fastapi.testclient import TestClient
from sqlalchemy import func, select
from sqlalchemy.orm import Session, sessionmaker

from app.models import Room, RoomStatus, Task, TaskKind


def test_occupied_to_dirty_to_ready_flow(
    client: TestClient, session_factory: sessionmaker[Session]
) -> None:
    checkout = client.post("/api/rooms/101/checkout")

    assert checkout.status_code == 200
    checked_out_room = checkout.json()
    assert checked_out_room["status"] == "dirty"
    assert checked_out_room["guest_name"] is None
    assert checked_out_room["last_booking_at"] is not None
    assert checked_out_room["notes"] == []
    request_task = next(task for task in checked_out_room["tasks"] if task["kind"] == "request")
    assert request_task["status"] == "cancelled"
    assert request_task["cancel_reason"] == "guest checked out"

    assignment = client.post("/api/rooms/101/assign", json={"cleaner": "Asha"})
    assert assignment.status_code == 200
    assert assignment.json()["assignee"] == "Asha"

    completion = client.post("/api/rooms/101/mark-cleaned")
    assert completion.status_code == 200
    assert completion.json()["status"] == "done"
    assert completion.json()["completed_at"] is not None

    room = client.get("/api/rooms/101")
    assert room.json()["status"] == "ready"

    with session_factory() as session:
        saved_room = session.get(Room, "101")
        assert saved_room is not None
        assert saved_room.last_booking_at is not None
        assert saved_room.last_booking_at.tzinfo == UTC


def test_double_checkout_does_not_create_another_cleaning_task(
    client: TestClient, session_factory: sessionmaker[Session]
) -> None:
    assert client.post("/api/rooms/101/checkout").status_code == 200

    second_checkout = client.post("/api/rooms/101/checkout")

    assert second_checkout.status_code == 409
    assert second_checkout.json()["error"]["code"] == "room_not_occupied"
    with session_factory() as session:
        cleaning_count = session.scalar(
            select(func.count())
            .select_from(Task)
            .where(Task.room_number == "101", Task.kind == TaskKind.CLEANING)
        )
        assert cleaning_count == 1


def test_assigning_room_with_no_cleaning_task_returns_conflict(client: TestClient) -> None:
    response = client.post("/api/rooms/102/assign", json={"cleaner": "Asha"})

    assert response.status_code == 409
    assert response.json() == {
        "error": {
            "code": "no_open_cleaning_task",
            "message": "Room 102 has no open cleaning task to assign.",
        }
    }


def test_completing_request_task_does_not_change_room_status(
    client: TestClient, session_factory: sessionmaker[Session]
) -> None:
    with session_factory() as session:
        request_task_id = session.scalar(
            select(Task.id).where(Task.room_number == "101", Task.kind == TaskKind.REQUEST)
        )
    assert request_task_id is not None

    response = client.post(f"/api/tasks/{request_task_id}/complete")

    assert response.status_code == 200
    assert response.json()["status"] == "done"
    with session_factory() as session:
        room = session.get(Room, "101")
        assert room is not None
        assert room.status == RoomStatus.OCCUPIED


def test_completing_task_twice_returns_conflict(client: TestClient) -> None:
    room = client.get("/api/rooms/103").json()
    cleaning_task = next(task for task in room["tasks"] if task["kind"] == "cleaning")
    assert client.post(f"/api/tasks/{cleaning_task['id']}/complete").status_code == 200

    repeated = client.post(f"/api/tasks/{cleaning_task['id']}/complete")

    assert repeated.status_code == 409
    assert repeated.json()["error"]["code"] == "task_not_open"


def test_assign_rejects_name_outside_fixed_cleaner_list(client: TestClient) -> None:
    cleaners = client.get("/api/cleaners")
    assert cleaners.status_code == 200
    assert cleaners.json() == {"cleaners": ["Asha", "Diego", "Mei", "Samira"]}

    response = client.post("/api/rooms/103/assign", json={"cleaner": "Unknown Person"})

    assert response.status_code == 422
    assert response.json()["error"]["code"] == "unknown_cleaner"


def test_unknown_room_uses_standard_error_shape(client: TestClient) -> None:
    response = client.get("/api/rooms/999")

    assert response.status_code == 404
    assert response.json() == {
        "error": {"code": "room_not_found", "message": "Room 999 was not found."}
    }


def test_validation_error_uses_standard_error_shape(client: TestClient) -> None:
    response = client.post("/api/rooms/103/assign", json={})

    assert response.status_code == 422
    assert set(response.json()) == {"error"}
    assert response.json()["error"]["code"] == "validation_error"
    assert isinstance(response.json()["error"]["message"], str)


def test_room_list_contains_counts_and_cleaning_assignee(client: TestClient) -> None:
    assert client.post("/api/rooms/103/assign", json={"cleaner": "Mei"}).status_code == 200

    rooms = client.get("/api/rooms").json()
    room_101 = next(room for room in rooms if room["number"] == "101")
    room_103 = next(room for room in rooms if room["number"] == "103")

    assert room_101["open_task_count"] == 1
    assert room_101["note_count"] == 1
    assert room_103["assignee"] == "Mei"
