from datetime import datetime
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, StrictBool, StringConstraints


class TaskCreate(BaseModel):
    """Модель тела запроса POST /tasks."""

    model_config = ConfigDict(extra="forbid", strict=True)

    title: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=120)]
    description: Annotated[str, StringConstraints(max_length=1000)] = ""
    is_important: StrictBool
    is_urgent: StrictBool
    is_completed: StrictBool = False


class Task(BaseModel):
    """Модель ответа при успешном создании задачи."""

    id: int
    is_important: bool
    is_urgent: bool
    completed: bool
    created_at: datetime
    title: str
    description: str
    quadrant: Literal["Q1", "Q2", "Q3", "Q4"]
    status: Literal["completed", "pending"]
