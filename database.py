import os
import ssl
from pathlib import Path
from typing import AsyncGenerator

from dotenv import load_dotenv
from sqlalchemy import text
from sqlalchemy.engine import make_url
from sqlalchemy.ext.asyncio import (
    AsyncEngine, AsyncSession, async_sessionmaker, create_async_engine
)
from models import Base, Task

ROOT = Path(__file__).resolve().parent
load_dotenv(ROOT / ".env")

engine: AsyncEngine | None = None
AsyncSessionLocal: async_sessionmaker[AsyncSession] | None = None


def get_engine() -> AsyncEngine:
    global engine, AsyncSessionLocal
    if engine is not None:
        return engine

    raw_url = os.getenv("DATABASE_URL", "").strip()
    if not raw_url or "PROJECT_REF" in raw_url or "POOLER_HOST" in raw_url:
        raise ValueError("Укажите действительную DATABASE_URL в .env.")

    # dashboard выдаёт postgresql://; asyncpg требует +asyncpg.
    if raw_url.startswith("postgres://"):
        raw_url = "postgresql://" + raw_url[len("postgres://"):]

    url = make_url(raw_url)
    if url.get_backend_name() != "postgresql":
        raise ValueError("DATABASE_URL должна указывать на PostgreSQL.")
    url = url.set(drivername="postgresql+asyncpg")

    # Альтернативный способ передать пароль с @, # и другими символами:
    # отдельная переменная позволяет SQLAlchemy экранировать его.
    password = os.getenv("DATABASE_PASSWORD", "")
    if password:
        url = url.set(password=password)
    if not url.password or url.password == "YOUR_ENCODED_PASSWORD":
        raise ValueError("Укажите пароль БД в DATABASE_URL или DATABASE_PASSWORD.")

    # sslmode из URI заменяем настройкой SSL драйвера asyncpg.
    query = {key: value for key, value in url.query.items()
             if key not in ("sslmode", "sslrootcert")}
    url = url.set(query=query)

    ssl_mode = os.getenv("DB_SSL_MODE", "require").strip().lower()
    if ssl_mode == "verify-full":
        cert = os.getenv("DB_SSL_ROOT_CERT", "").strip()
        ssl_config = ssl.create_default_context(cafile=cert or None)
    elif ssl_mode == "require":
        ssl_config = "require"
    else:
        raise ValueError("DB_SSL_MODE должна быть require или verify-full.")

    # Используем Session pooler: поддерживает IPv4 и prepared statements.
    engine = create_async_engine(
        url,
        echo=os.getenv("SQL_ECHO", "0") == "1",
        hide_parameters=True,
        pool_pre_ping=True,
        connect_args={
            "ssl": ssl_config,
            "timeout": 15,
            "statement_cache_size": 0,
            "prepared_statement_cache_size": 0,
        },
    )
    AsyncSessionLocal = async_sessionmaker(
        bind=engine, class_=AsyncSession, expire_on_commit=False, autoflush=False,
    )
    return engine


async def get_async_session() -> AsyncGenerator[AsyncSession, None]:
    """Фабрика сессии для каждого HTTP-запроса."""
    get_engine()
    assert AsyncSessionLocal is not None
    async with AsyncSessionLocal() as session:
        try:
            yield session
        except Exception:
            await session.rollback()
            raise


async def init_db() -> None:
    # Task импортирован из models, Base.metadata едина.
    async with get_engine().begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
        await conn.execute(text("ALTER TABLE public.tasks ENABLE ROW LEVEL SECURITY"))
        await conn.execute(text("ALTER TABLE public.tasks ADD COLUMN IF NOT EXISTS is_urgent BOOLEAN NOT NULL DEFAULT FALSE"))
        await conn.execute(text("ALTER TABLE public.users ENABLE ROW LEVEL SECURITY"))
        await conn.execute(text(
            "ALTER TABLE public.tasks ADD COLUMN IF NOT EXISTS user_id INTEGER REFERENCES public.users(id)"
        ))
        await conn.execute(text(
            "CREATE INDEX IF NOT EXISTS ix_public_tasks_user_id ON public.tasks(user_id)"
        ))
        # create_all не изменяет существующую таблицу; дедлайн добавляется миграцией.
        await conn.execute(text("SELECT deadline_at FROM public.tasks LIMIT 0"))


async def close_db() -> None:
    global engine, AsyncSessionLocal
    if engine is not None:
        await engine.dispose()
        engine = None
        AsyncSessionLocal = None
