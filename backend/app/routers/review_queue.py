from typing import Annotated

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.db import get_db
from app.guest_request_ai import GuestRequestInterpreter, get_guest_request_interpreter
from app.schemas import DismissRequest, ResolveRequest, ReviewRequestResponse
from app.services.guest_requests import (
    StaffItem,
    dismiss_request,
    list_review_queue,
    process_guest_request,
    resolve_request,
)

router = APIRouter(prefix="/review-queue", tags=["review queue"])
DatabaseSession = Annotated[Session, Depends(get_db)]
Interpreter = Annotated[GuestRequestInterpreter, Depends(get_guest_request_interpreter)]


@router.get("", response_model=list[ReviewRequestResponse])
def get_review_queue(session: DatabaseSession) -> list[ReviewRequestResponse]:
    return [
        ReviewRequestResponse.model_validate(guest_request)
        for guest_request in list_review_queue(session)
    ]


@router.post("/{request_id}/retry", response_model=ReviewRequestResponse)
def retry_request(
    request_id: int,
    session: DatabaseSession,
    interpreter: Interpreter,
) -> ReviewRequestResponse:
    guest_request = process_guest_request(session, request_id, interpreter)
    return ReviewRequestResponse.model_validate(guest_request)


@router.post("/{request_id}/resolve", response_model=ReviewRequestResponse)
def resolve_review_request(
    request_id: int,
    body: ResolveRequest,
    session: DatabaseSession,
) -> ReviewRequestResponse:
    items = [StaffItem(item.kind, item.title, item.detail) for item in body.items]
    guest_request = resolve_request(session, request_id, items)
    return ReviewRequestResponse.model_validate(guest_request)


@router.post("/{request_id}/dismiss", response_model=ReviewRequestResponse)
def dismiss_review_request(
    request_id: int,
    body: DismissRequest,
    session: DatabaseSession,
) -> ReviewRequestResponse:
    guest_request = dismiss_request(session, request_id, body.reason)
    return ReviewRequestResponse.model_validate(guest_request)
