from typing import Annotated

from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from database import get_async_session
from deadlines import MOSCOW, QUADRANTS, deadline_values, moscow_today
from models import Task
from schemas import StatsResponse, DeadlineStatsItem

router = APIRouter(prefix="/stats", tags=["Статистика"])
DB = Annotated[AsyncSession, Depends(get_async_session)]


@router.get("", response_model=StatsResponse)
async def get_tasks_stats(db: DB):
    today = moscow_today()
    result = await db.execute(select(Task))
    tasks = result.scalars().all()
    by_quadrant = {q: 0 for q in QUADRANTS}
    by_status = {"completed": 0, "pending": 0}
    for task in tasks:
        _, _, quadrant = deadline_values(task.deadline_at, task.is_important, today)
        by_quadrant[quadrant] += 1
        by_status["completed" if task.completed else "pending"] += 1
    return {"total_tasks": len(tasks), "by_quadrant": by_quadrant, "by_status": by_status}


@router.get("/deadlines", response_model=list[DeadlineStatsItem])
async def get_deadline_stats(db: DB):
    today = moscow_today()
    result = await db.execute(
        select(Task).where(Task.completed.is_(False)).order_by(
            Task.deadline_at.asc().nulls_last(), Task.id
        )
    )
    return [
        {"title": t.title, "description": t.description, "created_at": t.created_at,
         "deadline_at": t.deadline_at,
         "days_until_deadline": deadline_values(t.deadline_at, t.is_important, today)[0]}
        for t in result.scalars().all()
    ]


@router.get("/timing")
async def timing(db: DB):
    today = moscow_today()
    result = await db.execute(select(Task).where(Task.deadline_at.is_not(None)))
    counts = dict(completed_on_time=0, completed_late=0,
                  on_plan_pending=0, overdue_pending=0)
    for task in result.scalars():
        if task.completed:
            if task.completed_at is None:
                continue
            when = task.completed_at
            if when.tzinfo is None:
                from datetime import timezone
                when = when.replace(tzinfo=timezone.utc)
            on_time = when.astimezone(MOSCOW).date() <= task.deadline_at
            key = "completed_on_time" if on_time else "completed_late"
        else:
            key = "overdue_pending" if task.deadline_at < today else "on_plan_pending"
        counts[key] += 1
    return counts
