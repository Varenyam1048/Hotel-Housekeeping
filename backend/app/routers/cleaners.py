from fastapi import APIRouter

from app.schemas import CleanersResponse
from app.services.housekeeping import CLEANERS

router = APIRouter(tags=["cleaners"])


@router.get("/cleaners", response_model=CleanersResponse)
def list_cleaners() -> CleanersResponse:
    return CleanersResponse(cleaners=CLEANERS)
