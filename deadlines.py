from datetime import date, datetime
from zoneinfo import ZoneInfo

MOSCOW = ZoneInfo("Europe/Moscow")
QUADRANTS = ("Q1", "Q2", "Q3", "Q4")


def moscow_today() -> date:
    return datetime.now(MOSCOW).date()


def deadline_values(deadline: date | None, is_important: bool, today: date):
    days = (deadline - today).days if deadline is not None else None
    urgent = days is not None and days <= 3
    quadrant = {
        (True, True): "Q1",
        (True, False): "Q2",
        (False, True): "Q3",
        (False, False): "Q4",
    }[(is_important, urgent)]
    return days, urgent, quadrant
