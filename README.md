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
- database.py — общее хранилище tasks_db и вычисление квадранта.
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

