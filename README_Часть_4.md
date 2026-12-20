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
