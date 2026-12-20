from datetime import datetime, timezone

QUADRANTS = ("Q1", "Q2", "Q3", "Q4")
STATUSES = ("completed", "pending")


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


def calculate_quadrant(is_important: bool, is_urgent: bool) -> str:
    return {
        (True, True): "Q1",
        (True, False): "Q2",
        (False, True): "Q3",
        (False, False): "Q4",
    }[(is_important, is_urgent)]


def make_initial_tasks() -> list[dict]:
    now = utc_now()
    rows = [
        (1, "Завершить проект по FastAPI",
         "Подготовить API к сдаче практической работы", True, True, False),
        (2, "Спланировать учебный проект",
         "Составить план работы на неделю: лекция и подготовка материалов", True, False, False),
        (3, "Ответить на электронные письма",
         "Разобрать входящие сообщения", False, True, True),
        (4, "Посмотреть развлекательный сериал",
         "Отдых после занятий", False, False, False),
    ]
    return [
        {
            "id": task_id,
            "title": title,
            "description": description,
            "is_important": important,
            "is_urgent": urgent,
            "quadrant": calculate_quadrant(important, urgent),
            "completed": completed,
            "created_at": now,
            "completed_at": now if completed else None,
        }
        for task_id, title, description, important, urgent, completed in rows
    ]


# Единое временное хранилище для routers/tasks.py и routers/stats.py.
# При перезапуске сервера оно возвращается к четырём исходным записям.
tasks_db = make_initial_tasks()
