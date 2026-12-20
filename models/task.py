from sqlalchemy import ForeignKey
from sqlalchemy.orm import relationship
from datetime import date, datetime

from sqlalchemy import Boolean, CheckConstraint, Date, DateTime, Integer, String, Text, func, text
from sqlalchemy.orm import Mapped, mapped_column

from .base import Base
from deadlines import deadline_values, moscow_today, status_message


class Task(Base):
    __tablename__ = "tasks"
    __table_args__ = (
        CheckConstraint("quadrant IN ('Q1', 'Q2', 'Q3', 'Q4')", name="ck_tasks_quadrant"),
        {"schema": "public"},
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    user_id: Mapped[int | None] = mapped_column(
        ForeignKey("public.users.id"), index=True, nullable=True)
    owner = relationship("User", back_populates="tasks")
    title: Mapped[str] = mapped_column(String(256), nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    is_important: Mapped[bool] = mapped_column(Boolean, nullable=False, server_default=text("false"))
    is_urgent: Mapped[bool] = mapped_column(Boolean, nullable=False, server_default=text("false"))
    # Старый столбец quadrant сохраняется для совместимости схемы.
    # Значение в API вычисляется заново при каждом чтении.
    quadrant_at_write: Mapped[str] = mapped_column("quadrant", String(2), nullable=False)
    completed: Mapped[bool] = mapped_column(Boolean, nullable=False, server_default=text("false"))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=func.now())
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    deadline_at: Mapped[date | None] = mapped_column(Date, nullable=True)

    def to_response(self, today: date | None = None) -> dict:
        now = today or moscow_today()
        days, urgent, quadrant = deadline_values(self.deadline_at, self.is_important, now)
        return {
            "id": self.id,
            "user_id": self.user_id,
            "title": self.title,
            "description": self.description,
            "is_important": self.is_important,
            "deadline_at": self.deadline_at,
            "is_urgent": urgent,
            "days_until_deadline": days,
            "status_message": status_message(days, self.completed),
            "quadrant": quadrant,
            "completed": self.completed,
            "created_at": self.created_at,
            "completed_at": self.completed_at,
        }
