import logging
from dataclasses import dataclass
from datetime import datetime, timedelta
from typing import Literal

from sqlalchemy import and_, or_, select, update
from sqlalchemy.orm import Session

from app.errors import AppError
from app.guest_request_ai import (
    GuestRequestInterpreter,
    InterpreterFailure,
    ModelItem,
    ModelResult,
)
from app.models import (
    GuestRequest,
    GuestRequestStatus,
    Note,
    Room,
    RoomStatus,
    Task,
    TaskKind,
    TaskSource,
    TaskStatus,
    utc_now,
)

logger = logging.getLogger(__name__)
REVIEW_AGE = timedelta(minutes=1)


@dataclass(frozen=True)
class RequestClaim:
    request_id: int
    room_number: str
    message: str
    claimed_at: datetime


@dataclass(frozen=True)
class StaffItem:
    kind: Literal["task", "note"]
    title: str
    detail: str


def submit_guest_request(
    session: Session,
    room_number: str,
    message: str,
    interpreter: GuestRequestInterpreter,
) -> GuestRequest:
    clean_room_number = room_number.strip()
    clean_message = message.strip()
    if not 1 <= len(clean_message) <= 500:
        raise AppError(422, "invalid_message", "Message must be between 1 and 500 characters.")

    with session.begin():
        room = session.get(Room, clean_room_number)
        if room is None:
            raise AppError(404, "room_not_found", f"Room {clean_room_number} was not found.")
        guest_request = GuestRequest(
            room_number=clean_room_number,
            message=clean_message,
            status=GuestRequestStatus.PENDING,
        )
        session.add(guest_request)
        session.flush()

    process_guest_request(
        session,
        guest_request.id,
        interpreter,
        allow_fresh_pending=True,
    )
    session.refresh(guest_request)
    return guest_request


def process_guest_request(
    session: Session,
    request_id: int,
    interpreter: GuestRequestInterpreter,
    *,
    allow_fresh_pending: bool = False,
) -> GuestRequest:
    claim = claim_request(session, request_id, allow_fresh_pending=allow_fresh_pending)

    with session.begin():
        room_status = session.scalar(select(Room.status).where(Room.number == claim.room_number))
    if room_status != RoomStatus.OCCUPIED:
        mark_needs_review(
            session,
            claim,
            "The room is not occupied, so staff must review this request.",
        )
        return get_request_or_raise(session, request_id)

    try:
        result = interpret_with_one_retry(interpreter, claim.message, request_id)
        validate_source_quotes(result, claim.message)
    except InterpreterFailure as failure:
        logger.warning(
            "Guest request %s sent to review after AI failure category=%s",
            request_id,
            failure.category,
        )
        mark_needs_review(session, claim, failure.review_reason)
        return get_request_or_raise(session, request_id)

    if result.needs_review:
        mark_needs_review(session, claim, result.review_reason or "The request was unclear.")
        return get_request_or_raise(session, request_id)

    save_model_items(session, claim, result.items)
    return get_request_or_raise(session, request_id)


def interpret_with_one_retry(
    interpreter: GuestRequestInterpreter, message: str, request_id: int
) -> ModelResult:
    try:
        return interpreter.interpret(message)
    except InterpreterFailure as failure:
        if not failure.transient or failure.category == "rate_limit":
            raise
        logger.warning(
            "Retrying AI once for guest request %s after category=%s",
            request_id,
            failure.category,
        )
        return interpreter.interpret(message)


def validate_source_quotes(result: ModelResult, message: str) -> None:
    normalized_message = normalize_spaces(message)
    for item in result.items:
        if normalize_spaces(item.source_quote) not in normalized_message:
            raise InterpreterFailure(
                "invented_source_quote",
                "AI returned information not found in the guest message, "
                "so staff review is required.",
            )


def normalize_spaces(value: str) -> str:
    return " ".join(value.casefold().split())


def claim_request(
    session: Session, request_id: int, *, allow_fresh_pending: bool
) -> RequestClaim:
    with session.begin():
        guest_request = session.get(GuestRequest, request_id)
        if guest_request is None:
            raise AppError(404, "guest_request_not_found", f"Request {request_id} was not found.")

        stale_before = utc_now() - REVIEW_AGE
        can_claim = guest_request.status == GuestRequestStatus.NEEDS_REVIEW or (
            guest_request.status == GuestRequestStatus.PENDING
            and (allow_fresh_pending or guest_request.updated_at <= stale_before)
        )
        if not can_claim:
            raise AppError(
                409,
                "request_already_handled",
                "This guest request is already being handled or has been completed.",
            )

        previous_status = guest_request.status
        previous_updated_at = guest_request.updated_at
        claimed_at = utc_now()
        result = session.execute(
            update(GuestRequest)
            .where(
                GuestRequest.id == request_id,
                GuestRequest.status == previous_status,
                GuestRequest.updated_at == previous_updated_at,
            )
            .values(
                status=GuestRequestStatus.PENDING,
                review_reason=None,
                updated_at=claimed_at,
            )
            .execution_options(synchronize_session=False)
        )
        if result.rowcount != 1:
            raise AppError(
                409,
                "request_already_handled",
                "Another staff member is already handling this request.",
            )

    return RequestClaim(request_id, guest_request.room_number, guest_request.message, claimed_at)


def save_model_items(session: Session, claim: RequestClaim, items: list[ModelItem]) -> None:
    with session.begin():
        if not finish_request_conditionally(
            session,
            claim,
            status=GuestRequestStatus.PROCESSED,
            review_reason=None,
        ):
            raise AppError(
                409,
                "request_already_handled",
                "Another staff member already handled this request.",
            )
        for item in items:
            add_item(
                session,
                room_number=claim.room_number,
                request_id=claim.request_id,
                kind=item.kind,
                title=item.title.strip(),
                detail=item.detail.strip(),
                source=TaskSource.GUEST,
            )


def mark_needs_review(session: Session, claim: RequestClaim, reason: str) -> None:
    with session.begin():
        if not finish_request_conditionally(
            session,
            claim,
            status=GuestRequestStatus.NEEDS_REVIEW,
            review_reason=reason,
        ):
            raise AppError(
                409,
                "request_already_handled",
                "Another staff member already handled this request.",
            )


def finish_request_conditionally(
    session: Session,
    claim: RequestClaim,
    *,
    status: GuestRequestStatus,
    review_reason: str | None,
) -> bool:
    result = session.execute(
        update(GuestRequest)
        .where(
            GuestRequest.id == claim.request_id,
            GuestRequest.status == GuestRequestStatus.PENDING,
            GuestRequest.updated_at == claim.claimed_at,
        )
        .values(status=status, review_reason=review_reason, updated_at=utc_now())
        .execution_options(synchronize_session=False)
    )
    return result.rowcount == 1


def list_review_queue(session: Session) -> list[GuestRequest]:
    stale_before = utc_now() - REVIEW_AGE
    return list(
        session.scalars(
            select(GuestRequest)
            .where(
                or_(
                    GuestRequest.status == GuestRequestStatus.NEEDS_REVIEW,
                    and_(
                        GuestRequest.status == GuestRequestStatus.PENDING,
                        GuestRequest.updated_at <= stale_before,
                    ),
                )
            )
            .order_by(GuestRequest.created_at, GuestRequest.id)
        )
    )


def resolve_request(session: Session, request_id: int, items: list[StaffItem]) -> GuestRequest:
    with session.begin():
        guest_request = get_request_or_raise(session, request_id)
        ensure_review_action_allowed(guest_request)
        previous_status = guest_request.status
        previous_updated_at = guest_request.updated_at
        result = session.execute(
            update(GuestRequest)
            .where(
                GuestRequest.id == request_id,
                GuestRequest.status == previous_status,
                GuestRequest.updated_at == previous_updated_at,
            )
            .values(
                status=GuestRequestStatus.RESOLVED,
                review_reason=None,
                updated_at=utc_now(),
            )
            .execution_options(synchronize_session=False)
        )
        if result.rowcount != 1:
            raise AppError(
                409,
                "request_already_handled",
                "Another staff member handled this request.",
            )

        for item in items:
            add_item(
                session,
                room_number=guest_request.room_number,
                request_id=request_id,
                kind=item.kind,
                title=item.title,
                detail=item.detail,
                source=TaskSource.STAFF,
            )

    session.expire(guest_request)
    return guest_request


def dismiss_request(session: Session, request_id: int, reason: str) -> GuestRequest:
    with session.begin():
        guest_request = get_request_or_raise(session, request_id)
        ensure_review_action_allowed(guest_request)
        previous_status = guest_request.status
        previous_updated_at = guest_request.updated_at
        result = session.execute(
            update(GuestRequest)
            .where(
                GuestRequest.id == request_id,
                GuestRequest.status == previous_status,
                GuestRequest.updated_at == previous_updated_at,
            )
            .values(
                status=GuestRequestStatus.DISMISSED,
                review_reason=reason.strip(),
                updated_at=utc_now(),
            )
            .execution_options(synchronize_session=False)
        )
        if result.rowcount != 1:
            raise AppError(
                409,
                "request_already_handled",
                "Another staff member handled this request.",
            )

    session.expire(guest_request)
    return guest_request


def ensure_review_action_allowed(guest_request: GuestRequest) -> None:
    stale_before = utc_now() - REVIEW_AGE
    allowed = guest_request.status == GuestRequestStatus.NEEDS_REVIEW or (
        guest_request.status == GuestRequestStatus.PENDING
        and guest_request.updated_at <= stale_before
    )
    if not allowed:
        raise AppError(
            409,
            "request_already_handled",
            "This guest request is already being handled or has been completed.",
        )


def add_item(
    session: Session,
    *,
    room_number: str,
    request_id: int,
    kind: Literal["task", "note"],
    title: str,
    detail: str,
    source: TaskSource,
) -> None:
    if kind == "task":
        session.add(
            Task(
                room_number=room_number,
                kind=TaskKind.REQUEST,
                title=title,
                detail=detail,
                status=TaskStatus.OPEN,
                source=source,
                request_id=request_id,
            )
        )
    else:
        session.add(
            Note(
                room_number=room_number,
                text=detail,
                active=True,
                request_id=request_id,
            )
        )


def get_request_or_raise(session: Session, request_id: int) -> GuestRequest:
    guest_request = session.get(GuestRequest, request_id, populate_existing=True)
    if guest_request is None:
        raise AppError(404, "guest_request_not_found", f"Request {request_id} was not found.")
    return guest_request
