# ToDo API — Матрица Эйзенхауэра (часть 2)

Учебный REST API. Автор: Латыпов Владислав Витальевич, студент 4 курса ИТ.

Практика 2: модульная маршрутизация APIRouter, Swagger UI,
валидация тела POST-запроса с Pydantic и проверка всех маршрутов.

## Структура

- main.py — экземпляр FastAPI, метаданные, подключение маршрутизаторов.
- routers/tasks.py — единое временное хранилище, GET/POST задач.
- routers/stats.py — статистика того же хранилища.
- schemas.py — модели TaskCreate и Task.
- test_main.py — тесты FastAPI TestClient, каждый с независимым списком.
- requests.http — все запросы таблицы и проверки POST.
- requirements.txt — зависимости.

## Запуск в Windows

```powershell
python -m venv venv
.\venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python -m uvicorn main:app --reload
```

Swagger: http://127.0.0.1:8000/docs
ReDoc: http://127.0.0.1:8000/redoc

## Маршруты и проверки

| Метод | URL | Ожидаемый код |
|---|---|---|
| GET | / | 200 |
| GET | /tasks | 200, count=4 до POST |
| GET | /tasks/quadrant/Q1..Q4 | 200 |
| GET | /tasks/quadrant/Q7 | 400 |
| GET | /tasks/1..4 | 200 |
| GET | /tasks/999 | 404 |
| GET | /tasks/stats | 200 |
| GET | /tasks/status/completed | 200 |
| GET | /tasks/status/pending | 200 |
| GET | /tasks/status/unknown | 404 |
| GET | /tasks/search?q=проект | 200, count=1 |
| GET | /tasks/search?q=сериал | 200, count=1 |
| GET | /tasks/search?q=лекция | 200, count=1 |
| GET | /tasks/search?q=a | 422 |
| POST | /tasks | 201 либо 422 |

Валидное тело POST /tasks:

```json
{
  "title": "Новая задача",
  "description": "Подготовить доклад",
  "is_important": true,
  "is_urgent": false,
  "is_completed": false
}
```

Ожидаемый результат 201:

```json
{
  "id": 5,
  "title": "Новая задача",
  "description": "Подготовить доклад",
  "quadrant": "Q2",
  "status": "pending"
}
```

Невалидное тело из методички: {"title":"","is_important":"yes","wrong_field":123}.
Ожидаемый код 422. Строгие bool, обязательные поля, ограничения длины
и extra="forbid" предотвращают запись некорректных задач.

Статистика пересчитывается по общему хранилищу после POST.
Данные хранятся в памяти, поэтому при перезапуске процесса снова будет 4 задачи.
Сначала протестируйте все GET из таблицы, только затем POST.

## Автоматические тесты

```powershell
python -m unittest -v
```

