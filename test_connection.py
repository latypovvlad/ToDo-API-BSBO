import asyncio
import socket
import ssl
import sys

from sqlalchemy import text

from database import get_engine, init_db, close_db
from deadlines import QUADRANTS, deadline_values, moscow_today


def explain_error(error: Exception) -> str:
    # Не выводим полный URL, traceback или пароль.
    original = getattr(error, "orig", error)
    name = type(original).__name__
    message = str(original).lower()

    if isinstance(error, ValueError):
        return "Проверьте DATABASE_URL, DATABASE_PASSWORD и DB_SSL_MODE в .env."
    if isinstance(original, socket.gaierror) or "getaddrinfo" in message:
        return "Проверьте хост, DNS и выберите Session pooler для IPv4."
    if "password authentication" in message or "invalidpassword" in name.lower():
        return "Проверьте пароль базы данных и полный логин postgres.PROJECT_REF."
    if "tenant or user not found" in message:
        return "Проверьте точный хост pooler и логин из Dashboard Connect."
    if isinstance(original, ssl.SSLError) or "certificate" in message or "ssl" in message:
        return "Проверьте SSL-параметры и корневой сертификат Supabase."
    if "preparedstatement" in name.lower() or "prepared statement" in message:
        return "Используйте Session pooler (порт 5432) вместо Transaction pooler."
    if isinstance(original, (TimeoutError, OSError)):
        return "Проверьте интернет, состояние проекта, хост и порт 5432."
    return "Проверьте настройки Supabase, доступность БД и выполнение migrate_deadline.sql."


async def test_connection() -> int:
    print("Проверка подключения к PostgreSQL по протоколу TLS...")
    try:
        db_engine = get_engine()
        async with db_engine.connect() as conn:
            result = (await conn.execute(text("SELECT 1"))).scalar_one()
            if result != 1:
                raise RuntimeError("Неожиданный ответ SELECT 1")
            print("Подключение успешно!")
            print(f"Результат тестового запроса: {result}")

        print("Проверка / создание таблиц...")
        await init_db()
        print("Таблица tasks доступна.")

        async with db_engine.connect() as conn:
            count = (await conn.execute(text("SELECT COUNT(*) FROM public.tasks"))).scalar_one()
            print(f"Количество задач в PostgreSQL: {count}")
            if count != 8:
                print("Примечание: количество записей может меняться после CRUD.")
            rows = (await conn.execute(text("SELECT deadline_at, is_important FROM public.tasks"))).all()
            today = moscow_today()
            totals = {q: 0 for q in QUADRANTS}
            for deadline, important in rows:
                totals[deadline_values(deadline, important, today)[2]] += 1
            for quadrant, total in totals.items():
                print(f"{quadrant}: {total}")
        print("ВСЕ ПРОВЕРКИ СОЕДИНЕНИЯ ПРОЙДЕНЫ!")
        return 0
    except Exception as error:
        print(f"ОШИБКА ПОДКЛЮЧЕНИЯ / ПРОВЕРКИ: {type(error).__name__}")
        print(explain_error(error))
        return 1
    finally:
        await close_db()
        print("Соединения закрыты.")


if __name__ == "__main__":
    sys.exit(asyncio.run(test_connection()))
