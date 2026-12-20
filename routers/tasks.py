from datetime import datetime, timedelta, timezone
from typing import Annotated

from fastapi import APIRouter, HTTPException, Query, status
from sqlalchemy import and_, or_

from dependencies import Current, DB, visible
from deadlines import QUADRANTS, deadline_values, moscow_today
from models import Task
from schemas import TaskCreate, TaskUpdate, TaskResponse, DeleteResponse

router = APIRouter(prefix="/tasks", tags=["Задачи"])



async def find_task(db: DB, user: Current, task_id: int, *, write=False) -> Task:
    result = await db.execute(visible(user, write=write).where(Task.id == task_id))
    task = result.scalar_one_or_none()
    if task is None:
        raise HTTPException(status_code=404, detail="Задача не найдена")
    return task


def set_completion(task: Task, completed: bool):
    if completed:
        if not task.completed or task.completed_at is None:
            task.completed_at = datetime.now(timezone.utc)
    else:
        task.completed_at = None
    task.completed = completed


@router.get("", response_model=list[TaskResponse])
async def get_all_tasks(db: DB, user: Current):
    today = moscow_today()
    result = await db.execute(visible(user).order_by(Task.id))
    return [task.to_response(today) for task in result.scalars().all()]


@router.get("/quadrant/{quadrant}", response_model=list[TaskResponse])
async def get_tasks_by_quadrant(quadrant: str, db: DB, user: Current):
    if quadrant not in QUADRANTS:
        raise HTTPException(status_code=400, detail="Неверный квадрант. Используйте Q1–Q4")
    today = moscow_today()
    cutoff = today + timedelta(days=3)

    important = quadrant in ("Q1", "Q2")
    urgent = quadrant in ("Q1", "Q3")
    by_urgency = (
        and_(Task.deadline_at.is_not(None), Task.deadline_at <= cutoff)
        if urgent
        else or_(Task.deadline_at.is_(None), Task.deadline_at > cutoff)
    )
    result = await db.execute(
        visible(user).where(Task.is_important == important, by_urgency).order_by(Task.id)
    )
    return [task.to_response(today) for task in result.scalars().all()]


@router.get("/search", response_model=list[TaskResponse])
async def search_tasks(db: DB, user: Current, q: Annotated[str, Query(min_length=2, max_length=120)]):
    keyword = q.strip()
    if len(keyword) < 2:
        raise HTTPException(status_code=422, detail="Введите минимум 2 символа")
    # LIKE-метасимволы экранируются для поиска буквального подстрочного значения.
    pattern = "%" + keyword.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_") + "%"
    result = await db.execute(
        visible(user).where(or_(
            Task.title.ilike(pattern, escape="\\"),
            Task.description.ilike(pattern, escape="\\")
        )).order_by(Task.id)
    )
    tasks = result.scalars().all()
    if not tasks:
        raise HTTPException(status_code=404, detail="По данному запросу ничего не найдено")
    today = moscow_today()
    return [task.to_response(today) for task in tasks]


@router.get("/status/{status}", response_model=list[TaskResponse])
async def get_tasks_by_status(status: str, db: DB, user: Current):
    if status not in ("completed", "pending"):
        raise HTTPException(status_code=404, detail="Недопустимый статус. Используйте completed или pending")
    result = await db.execute(
        visible(user).where(Task.completed == (status == "completed")).order_by(Task.id)
    )
    today = moscow_today()
    return [task.to_response(today) for task in result.scalars().all()]


@router.post("", response_model=TaskResponse, status_code=status.HTTP_201_CREATED)
async def create_task(task: TaskCreate, db: DB, user: Current):
    today = moscow_today()
    _, urgent, quadrant = deadline_values(task.deadline_at, task.is_important, today)
    new_task = Task(
        user_id=user.id,
        title=task.title,
        description=task.description,
        is_important=task.is_important,
        deadline_at=task.deadline_at,
        is_urgent=urgent,
        quadrant_at_write=quadrant,
        completed=False,
    )
    db.add(new_task)
    await db.commit()
    await db.refresh(new_task)
    return new_task.to_response(today)


@router.get("/today", response_model=list[TaskResponse])
async def due_today(db: DB, user: Current):
    today = moscow_today()
    result = await db.execute(visible(user).where(Task.deadline_at == today).order_by(Task.id))
    return [task.to_response(today) for task in result.scalars()]


# Динамический маршрут находится после /search и /status.
@router.get("/{task_id}", response_model=TaskResponse)
async def get_task_by_id(task_id: int, db: DB, user: Current):
    task = await find_task(db, user, task_id)
    return task.to_response()


@router.put("/{task_id}", response_model=TaskResponse)
async def update_task(task_id: int, task_update: TaskUpdate, db: DB, user: Current):
    task = await find_task(db, user, task_id, write=True)
    changes = task_update.model_dump(exclude_unset=True)
    if "completed" in changes:
        set_completion(task, changes.pop("completed"))
    for field, value in changes.items():
        setattr(task, field, value)
    today = moscow_today()
    _, task.is_urgent, task.quadrant_at_write = deadline_values(task.deadline_at, task.is_important, today)
    await db.commit()
    await db.refresh(task)
    return task.to_response(today)


@router.patch("/{task_id}/complete", response_model=TaskResponse)
async def complete_task(task_id: int, db: DB, user: Current):
    task = await find_task(db, user, task_id, write=True)
    set_completion(task, True)
    await db.commit()
    await db.refresh(task)
    return task.to_response()


@router.delete("/{task_id}", response_model=DeleteResponse, status_code=status.HTTP_200_OK)
async def delete_task(task_id: int, db: DB, user: Current):
    task = await find_task(db, user, task_id, write=True)
    result = {"message": "Задача успешно удалена", **task.to_response()}
    await db.delete(task)
    await db.commit()
    return result
