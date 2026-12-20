from typing import Annotated

from fastapi import APIRouter, HTTPException, Query, Response, status as http_status
import memory_store as database
from schemas import (
    TaskCreate, TaskUpdate, TaskResponse, TaskListResponse,
    QuadrantResponse, StatusResponse, SearchResponse,
)

router = APIRouter(prefix="/tasks", tags=["Задачи"])


def find_task(task_id: int) -> dict:
    task = next((t for t in database.tasks_db if t["id"] == task_id), None)
    if task is None:
        raise HTTPException(status_code=404, detail="Задача не найдена")
    return task


def set_completion(task: dict, completed: bool) -> None:
    # Фиксируем момент перехода из pending в completed.
    if completed:
        if not task["completed"] or task["completed_at"] is None:
            task["completed_at"] = database.utc_now()
    else:
        task["completed_at"] = None
    task["completed"] = completed


@router.get("", response_model=TaskListResponse, summary="Все задачи")
async def get_all_tasks() -> dict:
    return {"count": len(database.tasks_db), "tasks": database.tasks_db}


@router.get("/quadrant/{quadrant}", response_model=QuadrantResponse)
async def get_tasks_by_quadrant(quadrant: str) -> dict:
    if quadrant not in database.QUADRANTS:
        raise HTTPException(status_code=400, detail="Неверный квадрант. Используйте Q1–Q4")
    filtered = [t for t in database.tasks_db if t["quadrant"] == quadrant]
    return {"quadrant": quadrant, "count": len(filtered), "tasks": filtered}


@router.get("/status/{status}", response_model=StatusResponse)
async def get_tasks_by_status(status: str) -> dict:
    if status not in database.STATUSES:
        raise HTTPException(status_code=404, detail="Статус не найден")
    completed = status == "completed"
    filtered = [t for t in database.tasks_db if t["completed"] == completed]
    if not filtered:
        raise HTTPException(status_code=404, detail="Задачи с указанным статусом не найдены")
    return {"status": status, "count": len(filtered), "tasks": filtered}


@router.get("/search", response_model=SearchResponse)
async def search_tasks(q: Annotated[str, Query(min_length=2, max_length=120)]) -> dict:
    query = q.strip()
    if len(query) < 2:
        raise HTTPException(status_code=422, detail="Введите минимум 2 символа")
    keyword = query.casefold()
    filtered = [
        t for t in database.tasks_db
        if keyword in t["title"].casefold()
        or keyword in (t["description"] or "").casefold()
    ]
    if not filtered:
        raise HTTPException(status_code=404, detail="Задачи не найдены")
    return {"query": query, "count": len(filtered), "tasks": filtered}


@router.post("", response_model=TaskResponse, status_code=http_status.HTTP_201_CREATED)
async def create_task(task: TaskCreate) -> dict:
    new_task = {
        "id": max((t["id"] for t in database.tasks_db), default=0) + 1,
        "title": task.title,
        "description": task.description,
        "is_important": task.is_important,
        "is_urgent": task.is_urgent,
        "quadrant": database.calculate_quadrant(task.is_important, task.is_urgent),
        "completed": False,
        "created_at": database.utc_now(),
        "completed_at": None,
    }
    database.tasks_db.append(new_task)
    return new_task


@router.get("/{task_id}", response_model=TaskResponse)
async def get_task_by_id(task_id: int) -> dict:
    return find_task(task_id)


@router.put("/{task_id}", response_model=TaskResponse)
async def update_task(task_id: int, task_update: TaskUpdate) -> dict:
    task = find_task(task_id)

    # По методичке PUT обновляет только явно переданные поля.
    changes = task_update.model_dump(exclude_unset=True)
    if "completed" in changes:
        set_completion(task, changes.pop("completed"))
    task.update(changes)
    if "is_important" in changes or "is_urgent" in changes:
        task["quadrant"] = database.calculate_quadrant(task["is_important"], task["is_urgent"])
    return task


@router.patch("/{task_id}/complete", response_model=TaskResponse)
async def complete_task(task_id: int) -> dict:
    task = find_task(task_id)
    set_completion(task, True)
    return task


@router.delete("/{task_id}", status_code=http_status.HTTP_204_NO_CONTENT,
               response_class=Response)
async def delete_task(task_id: int) -> Response:
    task = find_task(task_id)
    database.tasks_db.remove(task)
    # HTTP 204 не содержит тела ответа.
    return Response(status_code=http_status.HTTP_204_NO_CONTENT)
