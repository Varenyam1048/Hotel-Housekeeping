from typing import Annotated

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.db import get_db
from app.schemas import BookingEventRequest, BookingEventResponse
from app.services.booking_events import process_booking_event

router = APIRouter(tags=["booking events"])
DatabaseSession = Annotated[Session, Depends(get_db)]


@router.post("/booking-events", response_model=BookingEventResponse)
def receive_booking_event(
    body: BookingEventRequest,
    session: DatabaseSession,
) -> BookingEventResponse:
    event, outcome = process_booking_event(
        session,
        event_id=body.event_id,
        event_type=body.type,
        room_number=body.room,
        occurred_at=body.occurred_at,
    )
    return BookingEventResponse(
        event_id=event.event_id,
        type=event.type,
        room=event.room,
        occurred_at=event.occurred_at,
        received_at=event.received_at,
        outcome=outcome,
    )
