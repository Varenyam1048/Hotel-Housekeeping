from pathlib import Path

from sqlalchemy import func, select
from sqlalchemy.orm import sessionmaker

from app.db import Base, create_database_engine
from app.models import Room, RoomStatus, Task, TaskKind, TaskStatus
from app.seed import seed_if_empty, today_in_hotel_timezone


def test_seed_creates_ten_rooms_and_cleaning_tasks(tmp_path: Path) -> None:
    database_path = tmp_path / "seed.db"
    engine = create_database_engine(f"sqlite:///{database_path}")
    Base.metadata.create_all(engine)
    factory = sessionmaker(bind=engine)

    with factory() as session:
        assert seed_if_empty(session) is True
        assert seed_if_empty(session) is False
        assert session.scalar(select(func.count()).select_from(Room)) == 10
        assert session.get(Room, "101").status == RoomStatus.OCCUPIED  # type: ignore[union-attr]
        assert session.get(Room, "102").status == RoomStatus.READY  # type: ignore[union-attr]
        assert session.get(Room, "103").status == RoomStatus.DIRTY  # type: ignore[union-attr]

        dirty_count = session.scalar(
            select(func.count()).select_from(Room).where(Room.status == RoomStatus.DIRTY)
        )
        cleaning_count = session.scalar(
            select(func.count())
            .select_from(Task)
            .where(Task.kind == TaskKind.CLEANING, Task.status == TaskStatus.OPEN)
        )
        assert cleaning_count == dirty_count

        arrivals_today = session.scalar(
            select(func.count())
            .select_from(Room)
            .where(
                Room.status != RoomStatus.OCCUPIED,
                Room.arrival_date == today_in_hotel_timezone(),
            )
        )
        assert arrivals_today == 3

    engine.dispose()
