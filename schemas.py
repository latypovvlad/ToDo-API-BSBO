from datetime import date, datetime
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, StringConstraints, field_validator

Title = Annotated[str, StringConstraints(strip_whitespace=True, min_length=3, max_length=100)]
Description = Annotated[str, StringConstraints(max_length=500)]


class TaskBase(BaseModel):
    model_config = ConfigDict(extra="forbid")
    title: Title
    description: Description | None = None
    is_important: bool


class TaskCreate(TaskBase):
    deadline_at: date | None = None


class TaskUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")
    title: Title | None = None
    description: Description | None = None
    is_important: bool | None = None
    deadline_at: date | None = None
    completed: bool | None = None

    @field_validator("title", "is_important", "completed")
    @classmethod
    def reject_null(cls, value):
        if value is None:
            raise ValueError("Поле не может иметь значение null")
        return value


class TaskResponse(TaskBase):
    user_id: int | None
    id: int
    deadline_at: date | None
    is_urgent: bool
    days_until_deadline: int | None
    status_message: str
    quadrant: Literal["Q1", "Q2", "Q3", "Q4"]
    completed: bool
    created_at: datetime
    completed_at: datetime | None


class StatsResponse(BaseModel):
    total_tasks: int
    by_quadrant: dict[str, int]
    by_status: dict[str, int]


class DeadlineStatsItem(BaseModel):
    title: str
    description: str | None
    created_at: datetime
    deadline_at: date | None
    days_until_deadline: int | None


class DeleteResponse(TaskResponse):
    message: str
    id: int
    title: str
