from datetime import timedelta

from fastapi.testclient import TestClient
from sqlalchemy.orm import Session, sessionmaker

from app.models import Room
from app.seed import today_in_hotel_timezone


def test_rooms_report_arriving_today(
    client: TestClient, session_factory: sessionmaker[Session]
) -> None:
    today = today_in_hotel_timezone()
    with session_factory() as session:
        room_102 = session.get(Room, "102")
        room_103 = session.get(Room, "103")
        assert room_102 is not None
        assert room_103 is not None
        room_102.arrival_date = today
        room_103.arrival_date = today + timedelta(days=1)
        session.commit()

    rooms = client.get("/api/rooms").json()
    room_102_response = next(room for room in rooms if room["number"] == "102")
    room_103_response = next(room for room in rooms if room["number"] == "103")

    assert room_102_response["arriving_today"] is True
    assert room_103_response["arriving_today"] is False
