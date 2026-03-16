import os
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession, async_sessionmaker
from sqlalchemy.orm import DeclarativeBase

DRY_RUN = os.getenv("DRY_RUN", "false").lower() == "true"

if DRY_RUN:
    DATABASE_URL = os.getenv("DRY_RUN_DATABASE_URL", "sqlite+aiosqlite:///./dry_run.db")
else:
    DATABASE_URL = os.getenv("DATABASE_URL", "postgresql+asyncpg://postgres:postgres@db:5432/threads_publisher")

engine = create_async_engine(DATABASE_URL, echo=False)
AsyncSessionLocal = async_sessionmaker(engine, expire_on_commit=False)


class Base(DeclarativeBase):
    pass


async def get_db():
    async with AsyncSessionLocal() as session:
        yield session


async def init_db():
    async with engine.begin() as conn:
        from threadspub import models  # noqa: F401
        await conn.run_sync(Base.metadata.create_all)
