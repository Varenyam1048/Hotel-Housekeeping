from datetime import UTC, datetime

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.errors import AppError
from app.models import Note, Room, RoomStatus, Task, TaskKind, TaskSource, TaskStatus

CLEANERS = ["Asha", "Diego", "Mei", "Samira"]


def checkout_room(session: Session, room_number: str) -> Room:
    with session.begin():
        room = get_room_or_raise(session, room_number)
        if room.status != RoomStatus.OCCUPIED:
            raise AppError(409, "room_not_occupied", f"Room {room_number} is not occupied.")

        existing_cleaning = find_open_cleaning_task(session, room_number)
        if existing_cleaning is not None:
            raise AppError(
                409,
                "cleaning_task_exists",
                f"Room {room_number} already has an open cleaning task.",
            )
        apply_checkout_changes(session, room, datetime.now(UTC))

    return room


def assign_cleaner(session: Session, room_number: str, cleaner: str) -> Task:
    with session.begin():
        get_room_or_raise(session, room_number)
        if cleaner not in CLEANERS:
            raise AppError(422, "unknown_cleaner", f"{cleaner} is not an available cleaner.")

        task = find_open_cleaning_task(session, room_number)
        if task is None:
            raise AppError(
                409,
                "no_open_cleaning_task",
                f"Room {room_number} has no open cleaning task to assign.",
            )
        task.assignee = cleaner

    return task


def complete_task(session: Session, task_id: int) -> Task:
    with session.begin():
        task = session.get(Task, task_id)
        if task is None:
            raise AppError(404, "task_not_found", f"Task {task_id} was not found.")
        return complete_open_task(session, task)


def mark_room_cleaned(session: Session, room_number: str) -> Task:
    with session.begin():
        get_room_or_raise(session, room_number)
        task = find_open_cleaning_task(session, room_number)
        if task is None:
            raise AppError(
                409,
                "no_open_cleaning_task",
                f"Room {room_number} has no open cleaning task to complete.",
            )
        return complete_open_task(session, task)


def complete_open_task(session: Session, task: Task) -> Task:
    if task.status != TaskStatus.OPEN:
        raise AppError(409, "task_not_open", f"Task {task.id} is not open.")

    task.status = TaskStatus.DONE
    task.completed_at = datetime.now(UTC)

    if task.kind == TaskKind.CLEANING:
        room = get_room_or_raise(session, task.room_number)
        if room.status != RoomStatus.DIRTY:
            raise AppError(
                409,
                "room_not_dirty",
                f"Room {room.number} is not dirty, so its cleaning task cannot be completed.",
            )
        room.status = RoomStatus.READY

    return task


def get_room_or_raise(session: Session, room_number: str) -> Room:
    room = session.get(Room, room_number)
    if room is None:
        raise AppError(404, "room_not_found", f"Room {room_number} was not found.")
    return room


def find_open_cleaning_task(session: Session, room_number: str) -> Task | None:
    return session.scalar(
        select(Task).where(
            Task.room_number == room_number,
            Task.kind == TaskKind.CLEANING,
            Task.status == TaskStatus.OPEN,
        )
    )


def apply_checkout_changes(session: Session, room: Room, booking_at: datetime) -> None:
    """Apply checkout cleanup inside the caller's transaction."""
    room.status = RoomStatus.DIRTY
    room.guest_name = None
    if room.last_booking_at is None or room.last_booking_at < booking_at:
        room.last_booking_at = booking_at

    for note in session.scalars(
        select(Note).where(Note.room_number == room.number, Note.active.is_(True))
    ):
        note.active = False

    for task in session.scalars(
        select(Task).where(
            Task.room_number == room.number,
            Task.kind == TaskKind.REQUEST,
            Task.status == TaskStatus.OPEN,
        )
    ):
        task.status = TaskStatus.CANCELLED
        task.cancel_reason = "guest checked out"

    if find_open_cleaning_task(session, room.number) is None:
        session.add(
            Task(
                room_number=room.number,
                kind=TaskKind.CLEANING,
                title=f"Clean room {room.number}",
                detail="Prepare the room for the next guest.",
                status=TaskStatus.OPEN,
                source=TaskSource.SYSTEM,
            )
        )


def cancel_open_cleaning_tasks(session: Session, room_number: str, reason: str) -> None:
    for task in session.scalars(
        select(Task).where(
            Task.room_number == room_number,
            Task.kind == TaskKind.CLEANING,
            Task.status == TaskStatus.OPEN,
        )
    ):
        task.status = TaskStatus.CANCELLED
        task.cancel_reason = reason
