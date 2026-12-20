from datetime import datetime
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, StringConstraints, field_validator

Title = Annotated[str, StringConstraints(strip_whitespace=True, min_length=3, max_length=100)]
Description = Annotated[str, StringConstraints(max_length=500)]


class TaskBase(BaseModel):
    model_config = ConfigDict(extra="forbid")

    title: Title = Field(description="Название задачи")
    description: Description | None = Field(default=None, description="Описание задачи")
    is_important: bool = Field(description="Важность задачи")
    is_urgent: bool = Field(description="Срочность задачи")


class TaskCreate(TaskBase):
    """Входные данные создания задачи."""


class TaskUpdate(BaseModel):
    """Опциональные поля для обновления существующей задачи."""

    model_config = ConfigDict(extra="forbid")
    title: Title | None = None
    description: Description | None = None
    is_important: bool | None = None
    is_urgent: bool | None = None
    completed: bool | None = None

    @field_validator("title", "is_important", "is_urgent", "completed")
    @classmethod
    def reject_explicit_null(cls, value):
        # Пропущенное поле не обновляется; явный null запрещен
        # для обязательных полей уже существующей задачи.
        if value is None:
            raise ValueError("Поле не может иметь значение null")
        return value


class TaskResponse(TaskBase):
    model_config = ConfigDict(extra="forbid", from_attributes=True)

    id: int = Field(description="Уникальный идентификатор")
    quadrant: Literal["Q1", "Q2", "Q3", "Q4"]
    completed: bool = False
    created_at: datetime
    completed_at: datetime | None = None


class TaskListResponse(BaseModel):
    count: int
    tasks: list[TaskResponse]


class QuadrantResponse(TaskListResponse):
    quadrant: Literal["Q1", "Q2", "Q3", "Q4"]


class StatusResponse(TaskListResponse):
    status: Literal["completed", "pending"]


class SearchResponse(TaskListResponse):
    query: str


class StatsResponse(BaseModel):
    total_tasks: int
    by_quadrant: dict[str, int]
    by_status: dict[str, int]
