from datetime import timedelta

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import func, select
from sqlalchemy.orm import Session, sessionmaker

from app.guest_request_ai import (
    GuestRequestInterpreter,
    InterpreterFailure,
    ModelItem,
    ModelResult,
    get_guest_request_interpreter,
)
from app.main import app
from app.models import (
    GuestRequest,
    GuestRequestStatus,
    Note,
    Room,
    RoomStatus,
    Task,
    TaskSource,
    utc_now,
)


class FakeInterpreter:
    def __init__(self, outcomes: list[ModelResult | InterpreterFailure]) -> None:
        self.outcomes = outcomes
        self.calls = 0

    def interpret(self, message: str) -> ModelResult:
        outcome = self.outcomes[min(self.calls, len(self.outcomes) - 1)]
        self.calls += 1
        if isinstance(outcome, InterpreterFailure):
            raise outcome
        return outcome


def use_interpreter(interpreter: GuestRequestInterpreter) -> None:
    app.dependency_overrides[get_guest_request_interpreter] = lambda: interpreter


def successful_result() -> ModelResult:
    return ModelResult(
        needs_review=False,
        review_reason=None,
        items=[
            ModelItem(
                kind="task",
                title="Bring extra towels",
                detail="Bring extra towels to the room.",
                source_quote="extra towels",
            ),
            ModelItem(
                kind="note",
                title="Skip cleaning",
                detail="Skip cleaning today.",
                source_quote="skip cleaning today",
            ),
        ],
    )


class CommitCheckingInterpreter:
    def __init__(self, session_factory: sessionmaker[Session]) -> None:
        self.session_factory = session_factory
        self.saw_committed_pending_request = False

    def interpret(self, message: str) -> ModelResult:
        with self.session_factory() as session:
            guest_request = session.scalar(
                select(GuestRequest).order_by(GuestRequest.id.desc()).limit(1)
            )
            self.saw_committed_pending_request = (
                guest_request is not None
                and guest_request.status == GuestRequestStatus.PENDING
                and guest_request.message == message
            )
        return successful_result()


def test_pending_request_is_committed_before_model_call(
    client: TestClient, session_factory: sessionmaker[Session]
) -> None:
    interpreter = CommitCheckingInterpreter(session_factory)
    use_interpreter(interpreter)

    response = client.post(
        "/api/guest-requests",
        json={
            "room_number": "101",
            "message": "Extra towels and skip cleaning today, please.",
        },
    )

    assert response.status_code == 202
    assert interpreter.saw_committed_pending_request is True


def test_success_creates_all_items_and_keeps_room_status(
    client: TestClient, session_factory: sessionmaker[Session]
) -> None:
    interpreter = FakeInterpreter([successful_result()])
    use_interpreter(interpreter)

    response = client.post(
        "/api/guest-requests",
        json={
            "room_number": "101",
            "message": "  Can I have EXTRA   towels, and please skip cleaning today?  ",
        },
    )

    assert response.status_code == 202
    assert set(response.json()) == {"request_id", "message"}
    request_id = response.json()["request_id"]
    with session_factory() as session:
        guest_request = session.get(GuestRequest, request_id)
        room = session.get(Room, "101")
        tasks = list(session.scalars(select(Task).where(Task.request_id == request_id)))
        notes = list(session.scalars(select(Note).where(Note.request_id == request_id)))
        assert guest_request is not None
        assert guest_request.status == GuestRequestStatus.PROCESSED
        assert guest_request.message.startswith("Can I")
        assert room is not None and room.status == RoomStatus.OCCUPIED
        assert len(tasks) == 1
        assert tasks[0].source == TaskSource.GUEST
        assert len(notes) == 1
    assert interpreter.calls == 1


@pytest.mark.parametrize(
    ("category", "transient", "expected_calls"),
    [
        ("missing_api_key", False, 1),
        ("timeout", True, 2),
        ("network_error", True, 2),
        ("rate_limit", False, 1),
        ("server_error", True, 2),
        ("blocked_or_empty", False, 1),
        ("bad_json", False, 1),
        ("schema_mismatch", False, 1),
        ("zero_items", False, 1),
    ],
)
def test_ai_failures_create_nothing_and_enter_review(
    client: TestClient,
    session_factory: sessionmaker[Session],
    category: str,
    transient: bool,
    expected_calls: int,
) -> None:
    failure = InterpreterFailure(
        category,
        f"Readable reason for {category}.",
        transient=transient,
    )
    interpreter = FakeInterpreter([failure])
    use_interpreter(interpreter)

    response = client.post(
        "/api/guest-requests",
        json={"room_number": "101", "message": "Please bring a towel."},
    )

    assert response.status_code == 202
    request_id = response.json()["request_id"]
    with session_factory() as session:
        guest_request = session.get(GuestRequest, request_id)
        task_count = session.scalar(
            select(func.count()).select_from(Task).where(Task.request_id == request_id)
        )
        note_count = session.scalar(
            select(func.count()).select_from(Note).where(Note.request_id == request_id)
        )
        assert guest_request is not None
        assert guest_request.status == GuestRequestStatus.NEEDS_REVIEW
        assert guest_request.review_reason == f"Readable reason for {category}."
        assert task_count + note_count == 0
    assert interpreter.calls == expected_calls


def test_invented_source_quote_creates_nothing(
    client: TestClient, session_factory: sessionmaker[Session]
) -> None:
    result = ModelResult(
        needs_review=False,
        review_reason=None,
        items=[
            ModelItem(
                kind="task",
                title="Bring water",
                detail="Bring three bottles of water.",
                source_quote="three bottles",
            )
        ],
    )
    use_interpreter(FakeInterpreter([result]))

    response = client.post(
        "/api/guest-requests",
        json={"room_number": "101", "message": "Please bring water."},
    )

    request_id = response.json()["request_id"]
    with session_factory() as session:
        guest_request = session.get(GuestRequest, request_id)
        assert guest_request is not None
        assert guest_request.status == GuestRequestStatus.NEEDS_REVIEW
        assert "not found" in guest_request.review_reason
        assert session.scalar(
            select(func.count()).select_from(Task).where(Task.request_id == request_id)
        ) == 0


def test_non_occupied_room_skips_ai_and_enters_review(
    client: TestClient, session_factory: sessionmaker[Session]
) -> None:
    interpreter = FakeInterpreter([successful_result()])
    use_interpreter(interpreter)

    response = client.post(
        "/api/guest-requests",
        json={"room_number": "102", "message": "Please bring extra towels."},
    )

    assert response.status_code == 202
    assert interpreter.calls == 0
    with session_factory() as session:
        guest_request = session.get(GuestRequest, response.json()["request_id"])
        room = session.get(Room, "102")
        assert guest_request is not None
        assert guest_request.status == GuestRequestStatus.NEEDS_REVIEW
        assert room is not None and room.status == RoomStatus.READY


def test_double_resolve_creates_items_only_once(
    client: TestClient, session_factory: sessionmaker[Session]
) -> None:
    unclear = ModelResult(needs_review=True, review_reason="The request is vague.", items=[])
    use_interpreter(FakeInterpreter([unclear]))
    submitted = client.post(
        "/api/guest-requests",
        json={"room_number": "101", "message": "Can you sort it out?"},
    )
    request_id = submitted.json()["request_id"]
    resolution = {
        "items": [{"kind": "task", "title": "Call guest", "detail": "Ask what is needed."}]
    }

    first = client.post(f"/api/review-queue/{request_id}/resolve", json=resolution)
    second = client.post(f"/api/review-queue/{request_id}/resolve", json=resolution)

    assert first.status_code == 200
    assert first.json()["status"] == "resolved"
    assert second.status_code == 409
    with session_factory() as session:
        tasks = list(session.scalars(select(Task).where(Task.request_id == request_id)))
        assert len(tasks) == 1
        assert tasks[0].source == TaskSource.STAFF


def test_retry_can_process_a_review_request(client: TestClient) -> None:
    initial_failure = InterpreterFailure(
        "invalid_response",
        "AI returned an invalid response, so staff review is required.",
    )
    use_interpreter(FakeInterpreter([initial_failure]))
    submitted = client.post(
        "/api/guest-requests",
        json={
            "room_number": "101",
            "message": "Extra towels and skip cleaning today, please.",
        },
    )
    request_id = submitted.json()["request_id"]

    retry_interpreter = FakeInterpreter([successful_result()])
    use_interpreter(retry_interpreter)
    retried = client.post(f"/api/review-queue/{request_id}/retry")

    assert retried.status_code == 200
    assert retried.json()["status"] == "processed"
    assert retry_interpreter.calls == 1


def test_dismiss_requires_reason_and_cannot_be_repeated(client: TestClient) -> None:
    unclear = ModelResult(needs_review=True, review_reason="The request is vague.", items=[])
    use_interpreter(FakeInterpreter([unclear]))
    submitted = client.post(
        "/api/guest-requests",
        json={"room_number": "101", "message": "Can you sort it out?"},
    )
    request_id = submitted.json()["request_id"]

    missing_reason = client.post(f"/api/review-queue/{request_id}/dismiss", json={"reason": " "})
    dismissed = client.post(
        f"/api/review-queue/{request_id}/dismiss",
        json={"reason": "Guest withdrew the request."},
    )
    repeated = client.post(
        f"/api/review-queue/{request_id}/dismiss",
        json={"reason": "Another reason"},
    )

    assert missing_reason.status_code == 422
    assert dismissed.status_code == 200
    assert dismissed.json()["status"] == "dismissed"
    assert repeated.status_code == 409


def test_review_queue_includes_stale_pending_oldest_first(
    client: TestClient, session_factory: sessionmaker[Session]
) -> None:
    old_time = utc_now() - timedelta(minutes=2)
    with session_factory() as session:
        session.add(
            GuestRequest(
                room_number="101",
                message="Request left by a crash",
                status=GuestRequestStatus.PENDING,
                created_at=old_time,
                updated_at=old_time,
            )
        )
        session.commit()

    response = client.get("/api/review-queue")

    assert response.status_code == 200
    assert response.json()[0]["message"] == "Request left by a crash"


def test_unknown_room_and_message_validation_do_not_call_ai(client: TestClient) -> None:
    interpreter = FakeInterpreter([successful_result()])
    use_interpreter(interpreter)

    unknown = client.post(
        "/api/guest-requests",
        json={"room_number": "999", "message": "Please bring towels."},
    )
    empty = client.post(
        "/api/guest-requests",
        json={"room_number": "101", "message": "   "},
    )

    assert unknown.status_code == 404
    assert empty.status_code == 422
    assert interpreter.calls == 0
