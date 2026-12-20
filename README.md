# ToDo API • многопользовательский планировщик

Латыпов Владислав Витальевич. Практика № 16.

## Установка

В Python 3.12 создайте окружение и установите зависимости.

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
Copy-Item .env.example .env
```

Укажите в локальном .env строку PostgreSQL из Supabase Connect (Session pooler, порт 5432).
Сгенерируйте ключ командой `python -c "import secrets;print(secrets.token_hex(32))"`
и сохраните его в SECRET_KEY в том же .env. Не публикуйте этот файл.
При наличии старой таблицы без deadline_at примените migrate_deadline.sql в SQL Editor.
Для пустой базы таблицы создаются при запуске. Тестовые записи необязательны.

```powershell
python test_connection.py
python -m unittest -v
python -m uvicorn main:app
```

Swagger UI доступен по http://127.0.0.1:8000/docs. Проверка связи — GET /health.

## Пользователи и права

1. Создайте две учётные записи через POST /api/v2/auth/register.
   Передайте nickname, email и password (8–128 символов).
2. В Swagger нажмите Authorize, введите email в поле username и пароль.
   Вход выполняется через POST /api/v2/auth/login. GET /api/v2/auth/me показывает профиль.
3. Для назначения администратора в SQL Editor замените адрес на адрес второй записи
   и проверьте, что обновляется ровно один пользователь.

```sql
UPDATE public.users SET role = 'ADMIN' WHERE email = 'admin@example.com' RETURNING id;
```

4. Старые задачи без владельца доступны для чтения администратору.
   Для привязки укажите проверенные ID задач и существующий email вместо примеров.

```sql
UPDATE public.tasks t SET user_id = u.id FROM public.users u
WHERE t.user_id IS NULL AND u.email = 'student@example.com' AND t.id IN (1,2);
```

5. USER видит только свои данные. ADMIN читает все задачи и статистику,
   а также GET /api/v2/admin/users со счётчиками. Обе роли пишут только свои задачи.
6. PATCH /api/v2/auth/change-password принимает old_password и new_password.
   После смены пароля нужен новый вход. Срок действия JWT составляет 30 минут.

## Задачи и статистика

Префикс маршрутов — /api/v2. GET и POST /tasks читают и добавляют задачи.
Пример тела POST — `{"title":"Подготовить доклад","is_important":true,"deadline_at":"2027-01-20"}`.
Поле deadline_at можно опустить или очистить через PUT с null.
GET, PUT и DELETE /tasks/{id} работают с одной записью. PATCH /tasks/{id}/complete завершает её.
GET /tasks/search?q=доклад, /tasks/status/pending и /tasks/quadrant/Q1 фильтруют список.
GET /tasks/today возвращает задачи на текущую московскую дату.
GET /stats даёт сводку по квадрантам и статусам, /stats/deadlines — сроки открытых задач,
а /stats/timing — четыре группы по соблюдению срока. Задачи без срока в timing не входят.

Срочность наступает за три дня включительно. API вычисляет значения при чтении.
Планировщик ежедневно в 09:00 МСК обновляет сохранённые поля незавершённых задач.
Запускайте один процесс Uvicorn. Для проверки интервала выставьте SCHEDULER_TEST=1
в .env и перезапустите приложение. После проверки верните 0 и перезапустите сервис.
