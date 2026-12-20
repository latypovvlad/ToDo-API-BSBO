from datetime import datetime
from typing import Annotated

from fastapi import APIRouter, HTTPException, Query, status as http_status
from schemas import Task, TaskCreate

router = APIRouter(prefix="/tasks", tags=["Задачи"])

QUADRANTS = ("Q1", "Q2", "Q3", "Q4")
STATUSES = ("completed", "pending")

# Временное хранилище из первой практики.
tasks_db = [
    {
        "id": 1,
        "title": "Сдать проект по FastAPI",
        "description": "Завершить разработку API и написать документацию",
        "is_important": True,
        "is_urgent": True,
        "quadrant": "Q1",
        "completed": False,
        "status": "pending",
        "created_at": datetime.now()
    },
    {
        "id": 2,
        "title": "Изучить SQLAlchemy",
        "description": "Прочитать документацию и попробовать примеры",
        "is_important": True,
        "is_urgent": False,
        "quadrant": "Q2",
        "completed": False,
        "status": "pending",
        "created_at": datetime.now()
    },
    {
        "id": 3,
        "title": "Сходить на лекцию",
        "description": "Лекция по интеграции приложений",
        "is_important": False,
        "is_urgent": True,
        "quadrant": "Q3",
        "completed": False,
        "status": "pending",
        "created_at": datetime.now()
    },
    {
        "id": 4,
        "title": "Посмотреть сериал",
        "description": "Новый сезон любимого сериала",
        "is_important": False,
        "is_urgent": False,
        "quadrant": "Q4",
        "completed": True,
        "status": "completed",
        "created_at": datetime.now()
    },
]


@router.get("", summary="Все задачи")
async def get_all_tasks() -> dict:
    return {"count": len(tasks_db), "tasks": tasks_db}


@router.get("/quadrant/{quadrant}", summary="Задачи по квадранту")
async def get_tasks_by_quadrant(quadrant: str) -> dict:
    if quadrant not in QUADRANTS:
        raise HTTPException(
            status_code=400,
            detail="Неверный квадрант. Используйте: Q1, Q2, Q3, Q4",
        )
    filtered_tasks = [task for task in tasks_db if task["quadrant"] == quadrant]
    return {"quadrant": quadrant, "count": len(filtered_tasks), "tasks": filtered_tasks}


@router.get("/status/{status}", summary="Задачи по статусу")
async def get_tasks_by_status(status: str) -> dict:
    if status not in STATUSES:
        raise HTTPException(
            status_code=404,
            detail="Статус не найден. Используйте: completed, pending",
        )
    filtered_tasks = [task for task in tasks_db if task["status"] == status]
    if not filtered_tasks:
        raise HTTPException(status_code=404, detail="Задачи с указанным статусом не найдены")
    return {"status": status, "count": len(filtered_tasks), "tasks": filtered_tasks}


# min_length=2 автоматически возвращает HTTP 422 при q=a.
@router.get("/search", summary="Поиск по ключевому слову")
async def search_tasks(q: Annotated[str, Query(min_length=2, max_length=120)]) -> dict:
    query = q.strip()
    if len(query) < 2:
        raise HTTPException(status_code=422, detail="Введите минимум 2 символа для поиска")

    keyword = query.casefold()
    filtered_tasks = [
        task for task in tasks_db
        if keyword in task["title"].casefold()
        or keyword in (task["description"] or "").casefold()
    ]
    if not filtered_tasks:
        raise HTTPException(status_code=404, detail="Задачи не найдены")

    return {"query": query, "count": len(filtered_tasks), "tasks": filtered_tasks}


def calculate_quadrant(is_important: bool, is_urgent: bool) -> str:
    return {
        (True, True): "Q1",
        (True, False): "Q2",
        (False, True): "Q3",
        (False, False): "Q4",
    }[(is_important, is_urgent)]


# Pydantic проверяет тело запроса до выполнения этой функции.
@router.post("", response_model=Task, status_code=http_status.HTTP_201_CREATED,
             summary="Создать задачу")
async def create_task(task: TaskCreate) -> dict:
    new_task = {
        "id": max((item["id"] for item in tasks_db), default=0) + 1,
        "title": task.title,
        "is_important": task.is_important,
        "is_urgent": task.is_urgent,
        "completed": task.is_completed,
        "created_at": datetime.now(),
        "description": task.description,
        "quadrant": calculate_quadrant(task.is_important, task.is_urgent),
        "status": "completed" if task.is_completed else "pending",
    }
    tasks_db.append(new_task)
    return new_task


# Динамический маршрут объявляется после статических.
@router.get("/{task_id}", summary="Задача по ID")
async def get_task_by_id(task_id: int) -> dict:
    for task in tasks_db:
        if task["id"] == task_id:
            return task
    raise HTTPException(status_code=404, detail="Задача не найдена")
