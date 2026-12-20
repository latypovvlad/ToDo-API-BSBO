# ToDo API 2.0.0 — PostgreSQL и дедлайны

Практические работы № 13–14. Автор: Латыпов Владислав Витальевич.

## Подготовка Supabase

1. Разбудите прежний проект Supabase, если он был приостановлен.
2. Если это новая БД, выполните schema_and_seed.sql (восемь учебных задач).
   Для существующего проекта этот скрипт повторно не требуется.
3. В SQL Editor выполните migrate_deadline.sql: добавляется deadline_at DATE,
   существующие строки и данные не удаляются. Старые сроки NULL.
4. Скопируйте Session pooler URI из Dashboard Connect в .env.
   .env.example содержит только шаблон. Пароли не публикуйте.
5. Установите зависимости:

```powershell
python -m venv venv
.\venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
Copy-Item .env.example .env
```

Если .env уже есть, НЕ перезаписывайте его. Обновите параметры только при необходимости.
Изменение .env: DATABASE_URL, DATABASE_PASSWORD, DB_SSL_MODE (require или verify-full).
В случае verify-full укажите путь к корневому сертификату в DB_SSL_ROOT_CERT.
Используется единый Base в models/base.py, SQLAlchemy 2.0, get_async_session.

```powershell
python test_connection.py
python -m uvicorn main:app --reload
```

Swagger: http://127.0.0.1:8000/docs. Health: http://127.0.0.1:8000/health.

## API

| Метод | Путь | Успех |
|---|---|---|
| GET | / | 200 |
| GET | /health | 200 / 503 при сбое |
| GET | /api/v2/tasks | 200, массив |
| GET | /api/v2/tasks/quadrant/{quadrant} | 200 |
| GET | /api/v2/tasks/status/{status} | 200 |
| GET | /api/v2/tasks/search?q=проект | 200 |
| GET | /api/v2/tasks/{id} | 200 |
| POST | /api/v2/tasks | 201 |
| PUT | /api/v2/tasks/{id} | 200 |
| PATCH | /api/v2/tasks/{id}/complete | 200 |
| DELETE | /api/v2/tasks/{id} | 200, id/title/message |
| GET | /api/v2/stats | 200 |
| GET | /api/v2/stats/deadlines | 200, массив pending-задач |

POST требует title, is_important и deadline_at (YYYY-MM-DD).
is_urgent не принимается от клиента: лишнее поле вызывает 422.
Дни = (deadline_at − текущая дата Europe/Moscow).days.
Отрицательный остаток — просрочено; <=3 — срочно, >3 — не срочно.
Legacy NULL → дни null, не срочно. Не заполняем неизвестные сроки.
В ORM нет mapped-колонки is_urgent; старый столбец БД сохраняется для
обратной совместимости. Старый NOT NULL quadrant хранит снимок на момент записи.
Ответы, фильтрация и статистика вычисляют актуальный квадрант, даже после полуночи.
Удаление возвращает 200 по новой методичке, GET списков — массивы.
При ошибке СУБД заявка откатывается, детали подключения не возвращаются клиенту.

## Тестирование
- ToDo_Part5.postman_collection.json: 42 последовательных запроса, динамические
  дедлайны в московском часовом поясе, ID тестовых задач сохраняются в переменные.
  Коллекция создаёт временные задачи и удаляет их в конце.
- python -m unittest -v: изолированные тесты с SQLite, НЕ подключаются к облаку.
- Фактическую проверку облачной БД выполнить через test_connection и Swagger/Postman.
- Посмотреть Table Editor -> tasks и Observatory/Reports в Supabase с учётом доступности тарифа.

