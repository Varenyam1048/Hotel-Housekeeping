from typing import Annotated

from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.db import get_db
from app.guest_request_ai import GuestRequestInterpreter, get_guest_request_interpreter
from app.schemas import GuestRequestAccepted, GuestRequestCreate
from app.services.guest_requests import submit_guest_request

router = APIRouter(tags=["guest requests"])
DatabaseSession = Annotated[Session, Depends(get_db)]
Interpreter = Annotated[GuestRequestInterpreter, Depends(get_guest_request_interpreter)]


@router.post(
    "/guest-requests",
    response_model=GuestRequestAccepted,
    status_code=status.HTTP_202_ACCEPTED,
)
def create_guest_request(
    body: GuestRequestCreate,
    session: DatabaseSession,
    interpreter: Interpreter,
) -> GuestRequestAccepted:
    guest_request = submit_guest_request(
        session,
        room_number=body.room_number,
        message=body.message,
        interpreter=interpreter,
    )
    return GuestRequestAccepted(
        request_id=guest_request.id,
        message="Thanks. Your request was received and hotel staff will take care of it.",
    )
