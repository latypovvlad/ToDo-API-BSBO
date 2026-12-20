# ToDo API • планирование задач

Латыпов Владислав Витальевич. Практика № 15.

## Установка

В Python 3.12 создайте окружение и установите зависимости.

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
Copy-Item .env.example .env
```

Укажите в локальном .env строку PostgreSQL из Supabase Connect (Session pooler, порт 5432).
При наличии старой таблицы без deadline_at примените migrate_deadline.sql в SQL Editor.
Для пустой базы таблицы создаются при запуске. Тестовые записи необязательны.

```powershell
python test_connection.py
python -m unittest -v
python -m uvicorn main:app
```

Swagger UI доступен по http://127.0.0.1:8000/docs. Проверка связи — GET /health.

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
