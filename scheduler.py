import os
from apscheduler.schedulers.asyncio import AsyncIOScheduler
from sqlalchemy import select

import database
from models import Task
from deadlines import deadline_values, moscow_today, MOSCOW


async def update_task_urgency(factory=None):
    factory = factory or database.AsyncSessionLocal
    today = moscow_today()
    changed = 0
    async with factory.begin() as db:
        query = select(Task).where(Task.completed.is_(False)).with_for_update()
        for task in (await db.scalars(query)).all():
            _, urgent, quadrant = deadline_values(task.deadline_at, task.is_important, today)
            if (task.is_urgent, task.quadrant_at_write) != (urgent, quadrant):
                task.is_urgent, task.quadrant_at_write = urgent, quadrant
                changed += 1
    print(f"Обновлено задач: {changed}", flush=True)
    return changed


def start_scheduler():
    scheduler = AsyncIOScheduler(timezone=MOSCOW)
    trigger = dict(trigger="cron", hour=9, minute=0)
    if os.getenv("SCHEDULER_TEST") == "1":
        trigger = dict(trigger="interval", minutes=5)
    scheduler.add_job(update_task_urgency, **trigger, id="urgency",
                      max_instances=1, coalesce=True, replace_existing=True)
    scheduler.start()
    return scheduler
