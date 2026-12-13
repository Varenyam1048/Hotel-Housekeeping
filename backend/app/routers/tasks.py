from typing import Annotated

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.db import get_db
from app.schemas import TaskResponse
from app.services.housekeeping import complete_task

router = APIRouter(prefix="/tasks", tags=["tasks"])
DatabaseSession = Annotated[Session, Depends(get_db)]


@router.post("/{task_id}/complete", response_model=TaskResponse)
def complete(task_id: int, session: DatabaseSession) -> TaskResponse:
    return TaskResponse.model_validate(complete_task(session, task_id))
