from datetime import datetime
from typing import Annotated
from zoneinfo import ZoneInfo

from fastapi import APIRouter, Depends
from sqlalchemy import case, func, select
from sqlalchemy.orm import Session, selectinload

from app.config import get_settings
from app.db import get_db
from app.errors import AppError
from app.models import Note, Room, Task, TaskKind, TaskStatus
from app.schemas import AssignRequest, RoomDetailResponse, RoomSummaryResponse, TaskResponse
from app.services.housekeeping import assign_cleaner, checkout_room, mark_room_cleaned

router = APIRouter(prefix="/rooms", tags=["rooms"])
DatabaseSession = Annotated[Session, Depends(get_db)]


@router.get("", response_model=list[RoomSummaryResponse])
def list_rooms(session: DatabaseSession) -> list[RoomSummaryResponse]:
    hotel_today = datetime.now(ZoneInfo(get_settings().hotel_timezone)).date()
    open_task_count = func.count(func.distinct(Task.id)).filter(Task.status == TaskStatus.OPEN)
    note_count = func.count(func.distinct(Note.id)).filter(Note.active.is_(True))
    assignee = func.max(
        case(
            (
                (Task.kind == TaskKind.CLEANING) & (Task.status == TaskStatus.OPEN),
                Task.assignee,
            )
        )
    )
    rows = session.execute(
        select(Room, open_task_count, assignee, note_count)
        .outerjoin(Task, Task.room_number == Room.number)
        .outerjoin(Note, Note.room_number == Room.number)
        .group_by(Room.number)
        .order_by(Room.number)
    ).all()

    return [
        RoomSummaryResponse(
            number=room.number,
            status=room.status,
            guest_name=room.guest_name,
            arrival_date=room.arrival_date,
            last_booking_at=room.last_booking_at,
            open_task_count=open_tasks,
            assignee=cleaner,
            note_count=active_notes,
            arriving_today=room.arrival_date == hotel_today,
        )
        for room, open_tasks, cleaner, active_notes in rows
    ]


@router.get("/{room_number}", response_model=RoomDetailResponse)
def get_room(room_number: str, session: DatabaseSession) -> RoomDetailResponse:
    room = session.scalar(
        select(Room)
        .where(Room.number == room_number)
        .options(selectinload(Room.tasks), selectinload(Room.notes))
    )
    if room is None:
        raise AppError(404, "room_not_found", f"Room {room_number} was not found.")

    return RoomDetailResponse(
        number=room.number,
        status=room.status,
        guest_name=room.guest_name,
        arrival_date=room.arrival_date,
        last_booking_at=room.last_booking_at,
        tasks=sorted(room.tasks, key=lambda task: task.created_at, reverse=True),
        notes=sorted(
            (note for note in room.notes if note.active),
            key=lambda note: note.created_at,
            reverse=True,
        ),
    )


@router.post("/{room_number}/checkout", response_model=RoomDetailResponse)
def checkout(room_number: str, session: DatabaseSession) -> RoomDetailResponse:
    checkout_room(session, room_number)
    return get_room(room_number, session)


@router.post("/{room_number}/assign", response_model=TaskResponse)
def assign(room_number: str, body: AssignRequest, session: DatabaseSession) -> TaskResponse:
    return TaskResponse.model_validate(assign_cleaner(session, room_number, body.cleaner))


@router.post("/{room_number}/mark-cleaned", response_model=TaskResponse)
def mark_cleaned(room_number: str, session: DatabaseSession) -> TaskResponse:
    return TaskResponse.model_validate(mark_room_cleaned(session, room_number))
