from fastapi import FastAPI
from routers import stats, tasks

app = FastAPI(
    title="ToDo API — Матрица Эйзенхауэра",
    description="CRUD API для управления задачами и просмотра статистики.",
    version="1.2.0",
    contact={"name": "Латыпов Владислав Витальевич"},
)

# Единый версионированный префикс API.
app.include_router(tasks.router, prefix="/api/v1")
app.include_router(stats.router, prefix="/api/v1")


@app.get("/", tags=["Информация"], summary="Информация об API")
async def read_root() -> dict:
    return {
        "message": "Привет, студент!",
        "title": app.title,
        "description": app.description,
        "version": app.version,
        "contact": app.contact,
    }
