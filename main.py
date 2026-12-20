from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError

from database import init_db, close_db, get_engine
from routers import tasks, stats, auth, admin
from auth_utils import key
from scheduler import start_scheduler


@asynccontextmanager
async def lifespan(app: FastAPI):
    print("Запуск приложения...")
    key()
    timer = None
    try:
        await init_db()
        timer = start_scheduler()
        print("PostgreSQL подключена, приложение готово!")
        yield
    except SQLAlchemyError:
        print("Ошибка БД. Проверьте .env, доступность Supabase и migrate_deadline.sql.")
        raise RuntimeError("Не удалось выполнить операции PostgreSQL.") from None
    finally:
        if timer is not None:
            timer.shutdown(wait=False)
        await close_db()
        print("Остановка приложения; соединения закрыты.")


app = FastAPI(
    title="ToDo лист API",
    description="Управление задачами по матрице Эйзенхауэра и дедлайнам",
    version="2.2.0",
    contact={"name": "Латыпов Владислав Витальевич"},
    lifespan=lifespan,
)

app.include_router(auth.router, prefix="/api/v2")
app.include_router(admin.router, prefix="/api/v2")
app.include_router(tasks.router, prefix="/api/v2")
app.include_router(stats.router, prefix="/api/v2")


@app.get("/", tags=["Информация"])
async def read_root() -> dict:
    return {
        "message": "Task Manager API — Управление задачами по матрице Эйзенхауэра",
        "version": app.version,
        "contact": app.contact,
        "database": "PostgreSQL",
        "docs": "/docs",
        "redoc": "/redoc",
    }


@app.get("/health", tags=["Информация"])
async def health_check():
    try:
        async with get_engine().connect() as conn:
            result = (await conn.execute(text("SELECT 1"))).scalar_one()
            if result != 1:
                raise RuntimeError("Unexpected SELECT 1")
    except Exception:
        return JSONResponse(status_code=503, content={
            "status": "unhealthy", "database": "disconnected"
        })
    return {"status": "healthy", "database": "connected"}


@app.exception_handler(SQLAlchemyError)
async def handle_database_error(request, exc):
    return JSONResponse(status_code=503, content={
        "detail": "Ошибка базы данных. Проверьте подключение и повторите запрос."
    })


# При ошибках проверки входных данных пароль не должен попадать в ответ.


@app.exception_handler(RequestValidationError)
async def input_error(request, exc):
    errors = [{k: e[k] for k in ("type", "loc", "msg")} for e in exc.errors()]
    return JSONResponse(status_code=422, content={"detail": errors})
