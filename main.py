from fastapi import FastAPI
from routers import stats, tasks

app = FastAPI(
    title="ToDo API — Матрица Эйзенхауэра",
    description="API для получения, создания и анализа учебных задач.",
    version="1.1.0",
    contact={"name": "Латыпов Владислав Витальевич"},
)

# Точный путь /tasks/stats подключается раньше /tasks/{task_id}.
app.include_router(stats.router)
app.include_router(tasks.router)


@app.get("/", tags=["Информация"], summary="Информация об API")
async def read_root() -> dict:
    return {
        "message": "Привет, студент!",
        "title": app.title,
        "description": app.description,
        "version": app.version,
        "contact": app.contact,
    }
