# Практика 4 — Supabase PostgreSQL

## Что сделано
- database.py: асинхронный SQLAlchemy engine, AsyncSession, get_db, init_db, dispose.
- models/task.py: модель ORM Task, таблица public.tasks.
- schema_and_seed.sql: создание таблицы и 8 задач (4 исходные, 4 новые).
- test_connection.py: SELECT 1, проверка таблицы и количества задач.
- .env.example: шаблон без действительных секретов.
- memory_store.py: прежнее временное хранилище, чтобы CRUD части 3 оставался рабочим.

В этой практике выполняется именно подключение и проверка PostgreSQL.
Переведение CRUD-эндпоинтов на ORM будет отдельным этапом: они пока читают
memory_store.py, а облачное соединение проверяется test_connection.py.
Поэтому API показывает 4 исходные задачи, а облачная таблица после SQL-скрипта — 8.

## Supabase
1. Откройте https://supabase.com/dashboard, создайте учебный проект.
2. SQL Editor -> New query. Откройте schema_and_seed.sql, вставьте содержимое
   и нажмите Run. Проверьте Table Editor -> tasks: 8 строк.
3. Dashboard -> Connect -> Session pooler -> URI. Копируйте точный хост,
   логин, порт 5432 и имя БД. Вместо [YOUR-PASSWORD] подставьте пароль базы
   данных (не API key и не пароль аккаунта). Если пароль содержит @:#%,
   используйте percent encoding либо отдельную DATABASE_PASSWORD в .env.
4. Для шифрованного соединения используется DB_SSL_MODE=require.
   Для проверки подлинности сервера рекомендуется verify-full с корневым
   сертификатом Supabase, сохраненным локально (DB_SSL_ROOT_CERT).

## Локальный запуск (PowerShell)
```powershell
python -m venv venv
.\venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
Copy-Item .env.example .env
```

Заполните .env. Не показывайте пароль на скриншотах. Затем:
```powershell
python test_connection.py
```

Ожидается SELECT 1 = 1, 8 строк, по 2 на Q1–Q4.
Это ожидаемый результат, а не подтверждение фактического запуска.

## Ошибки
- getaddrinfo / connection timeout: точный Session pooler, интернет, порт 5432.
- password authentication failed: проверьте пароль базы, полный логин,
  URL-encoding либо DATABASE_PASSWORD.
- Tenant or user not found: скопируйте точный регион/хост/имя из Dashboard.
- Ошибка SSL: проверьте действующий сертификат и правильный режим.
- prepared statement: предпочтителен Session pooler вместо Transaction pooler.
- SQLAlchemy или asyncpg не найдены: активируйте venv и установите requirements.
- 0 или 4 задачи в облаке: выполните schema_and_seed.sql и проверьте проект.

Гит-публикация в этой части не обязательна. .env никогда не загружать в Git.


# ToDo API — Матрица Эйзенхауэра (часть 3)

Учебный REST API, автор Латыпов Владислав Витальевич, студент 4 курса ИТ.
В третьей практике реализованы CRUD, Pydantic, версия API, общая база в памяти
и независимый роутер статистики.

## Запуск

```powershell
python -m venv venv
.\venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python -m uvicorn main:app --reload
```

Swagger: http://127.0.0.1:8000/docs
ReDoc: http://127.0.0.1:8000/redoc

## Структура проекта

- main.py — создание FastAPI и prefix=/api/v1.
- memory_store.py — общее хранилище tasks_db и вычисление квадранта.
- routers/tasks.py — CRUD, поиск и фильтрация.
- routers/stats.py — отдельный роутер /stats.
- schemas.py — TaskBase, TaskCreate, TaskUpdate, TaskResponse и обертки ответов.
- test_main.py — автоматические тесты.
- ToDo_Part3.postman_collection.json — 50 запросов с тестами HTTP-кодов и данных.
- requests.http — примеры ожидаемых запросов и ответов.

## Методы

| Method | Path | Успех | Ошибки |
|---|---|---|---|
| GET | / | 200 | 405 неверный метод |
| GET | /api/v1/tasks | 200 | 405 неверный метод |
| GET | /api/v1/tasks/quadrant/{quadrant} | 200 | 400 |
| GET | /api/v1/tasks/status/{status} | 200 | 404 |
| GET | /api/v1/tasks/search?q=проект | 200 | 404, 422 |
| GET | /api/v1/tasks/{task_id} | 200 | 404, 422 |
| POST | /api/v1/tasks | 201 | 422 |
| PUT | /api/v1/tasks/{task_id} | 200 | 404, 422 |
| PATCH | /api/v1/tasks/{task_id}/complete | 200 | 404, 422 |
| DELETE | /api/v1/tasks/{task_id} | 204 без тела | 404, 422 |
| GET | /api/v1/stats | 200 | 405 неверный метод |

## Валидация

Название: 3–100 символов после удаления внешних пробелов, описание:
до 500 символов, необязательное. is_important и is_urgent обязательны;
Pydantic преобразует строки "True"/"False" согласно методичке.
Действительно неверное значение (например, "not-a-boolean") и лишние
поля отклоняются с HTTP 422. completed, created_at и quadrant
формируются сервером. PUT частично обновляет поля (exclude_unset=True),
как в методичке. Дата completed_at фиксируется на переходе в completed,
сбрасывается при возвращении в pending. Повторное завершение не изменяет дату.
После перезапуска приложения восстанавливаются четыре исходные учебные записи.

Пример POST: {"title":"Сделать практическую 2","description":"Реализовать CRUD","is_important":"True","is_urgent":"False"}.

## Постман

1. Запустите Uvicorn. Начните с чистого состояния (4 задачи).
2. Откройте локальный Postman, Import → выберите ToDo_Part3.postman_collection.json.
3. Запустите коллекцию в Runner один раз, строго в исходном порядке.
   Переменные primary_id, secondary_id, third_id заполняются автоматически.
4. Проверьте Test Results каждого запроса; ожидаемые 400, 404, 422
   и 405 считаются успешно проверенными отрицательными сценариями.
5. Сделайте скриншоты запросов, URL, response и общего результата Runner.
6. Для повторного прохода перезапустите Uvicorn.

## Автотесты

```powershell
python -m unittest -v
```

