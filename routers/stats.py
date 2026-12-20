from fastapi import APIRouter
from . import tasks

router = APIRouter(prefix="/tasks", tags=["Статистика"])


@router.get("/stats", summary="Статистика задач")
async def get_tasks_stats() -> dict:
    by_quadrant = {q: 0 for q in tasks.QUADRANTS}
    by_status = {s: 0 for s in tasks.STATUSES}

    # Используется то же хранилище, что и в tasks.py.
    for task in tasks.tasks_db:
        by_quadrant[task["quadrant"]] += 1
        by_status[task["status"]] += 1

    return {
        "total_tasks": len(tasks.tasks_db),
        "by_quadrant": by_quadrant,
        "by_status": by_status,
    }
