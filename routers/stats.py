from fastapi import APIRouter
import memory_store as database
from schemas import StatsResponse

router = APIRouter(prefix="/stats", tags=["Статистика"])


@router.get("", response_model=StatsResponse, summary="Статистика задач")
async def get_tasks_stats() -> dict:
    by_quadrant = {q: 0 for q in database.QUADRANTS}
    by_status = {s: 0 for s in database.STATUSES}

    for task in database.tasks_db:
        by_quadrant[task["quadrant"]] += 1
        by_status["completed" if task["completed"] else "pending"] += 1

    return {
        "total_tasks": len(database.tasks_db),
        "by_quadrant": by_quadrant,
        "by_status": by_status,
    }
