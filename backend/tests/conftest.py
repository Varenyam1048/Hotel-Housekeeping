from collections.abc import Generator
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session, sessionmaker

from app.db import Base, create_database_engine, get_db
from app.main import app
from app.models import Note, Room, RoomStatus, Task, TaskKind, TaskSource, TaskStatus


@pytest.fixture
def session_factory(tmp_path: Path) -> Generator[sessionmaker[Session], None, None]:
    database_path = tmp_path / "test.db"
    engine = create_database_engine(f"sqlite:///{database_path}")
    Base.metadata.create_all(engine)
    factory = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)

    with factory() as session:
        session.add_all(
            [
                Room(number="101", status=RoomStatus.OCCUPIED, guest_name="Test Guest"),
                Room(number="102", status=RoomStatus.READY),
                Room(number="103", status=RoomStatus.DIRTY),
            ]
        )
        session.add_all(
            [
                Note(room_number="101", text="Guest prefers extra towels", active=True),
                Task(
                    room_number="101",
                    kind=TaskKind.REQUEST,
                    title="Bring towels",
                    detail="Two extra towels",
                    status=TaskStatus.OPEN,
                    source=TaskSource.GUEST,
                ),
                Task(
                    room_number="103",
                    kind=TaskKind.CLEANING,
                    title="Clean room 103",
                    detail="Prepare the room",
                    status=TaskStatus.OPEN,
                    source=TaskSource.SYSTEM,
                ),
            ]
        )
        session.commit()

    yield factory
    engine.dispose()


@pytest.fixture
def client(session_factory: sessionmaker[Session]) -> Generator[TestClient, None, None]:
    def override_get_db() -> Generator[Session, None, None]:
        with session_factory() as session:
            yield session

    app.dependency_overrides[get_db] = override_get_db
    test_client = TestClient(app)
    yield test_client
    test_client.close()
    app.dependency_overrides.clear()
