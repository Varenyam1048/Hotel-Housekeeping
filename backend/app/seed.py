import argparse
from datetime import date, datetime
from zoneinfo import ZoneInfo

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.config import get_settings
from app.db import Base, SessionLocal, create_tables, engine
from app.models import Room, RoomStatus, Task, TaskKind, TaskSource, TaskStatus


def seed_if_empty(session: Session) -> bool:
    if session.scalar(select(func.count()).select_from(Room)):
        return False

    hotel_today = today_in_hotel_timezone()
    rooms = [
        Room(number="101", status=RoomStatus.OCCUPIED, guest_name="Maya Patel"),
        Room(number="102", status=RoomStatus.READY, arrival_date=hotel_today),
        Room(number="103", status=RoomStatus.DIRTY),
        Room(number="104", status=RoomStatus.READY),
        Room(number="105", status=RoomStatus.OCCUPIED, guest_name="Noah Williams"),
        Room(number="201", status=RoomStatus.DIRTY, arrival_date=hotel_today),
        Room(number="202", status=RoomStatus.READY, arrival_date=hotel_today),
        Room(number="203", status=RoomStatus.OCCUPIED, guest_name="Elena Garcia"),
        Room(number="204", status=RoomStatus.DIRTY),
        Room(number="205", status=RoomStatus.READY),
    ]
    session.add_all(rooms)

    for room in rooms:
        if room.status == RoomStatus.DIRTY:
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

    session.commit()
    return True


def today_in_hotel_timezone() -> date:
    return datetime.now(ZoneInfo(get_settings().hotel_timezone)).date()


def reset_database() -> None:
    Base.metadata.drop_all(engine)
    create_tables()
    with SessionLocal() as session:
        seed_if_empty(session)


def main() -> None:
    parser = argparse.ArgumentParser(description="Seed the housekeeping database.")
    parser.add_argument("--reset", action="store_true", help="Wipe all data before seeding.")
    args = parser.parse_args()

    if args.reset:
        reset_database()
        print("Database reset and seeded with 10 rooms.")
        return

    create_tables()
    with SessionLocal() as session:
        seeded = seed_if_empty(session)
    print("Database seeded with 10 rooms." if seeded else "Database already contains rooms.")


if __name__ == "__main__":
    main()
