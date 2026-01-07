"""Database initialization and session management."""

import os
from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager
from pathlib import Path

from sqlalchemy import event
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.pool import StaticPool

from ..models import Base

# Default data directory (visible folder in home directory)
DEFAULT_DATA_DIR = Path.home() / "HotSeatAI"


def get_data_dir() -> Path:
    """Get the data directory from environment or default."""
    data_dir = os.getenv("HOTSEAT_DATA_DIR")
    if data_dir:
        return Path(data_dir)
    return DEFAULT_DATA_DIR


def get_database_url() -> str:
    """Get the database URL for SQLite."""
    data_dir = get_data_dir()
    data_dir.mkdir(parents=True, exist_ok=True)
    db_path = data_dir / "hotseat.db"
    return f"sqlite+aiosqlite:///{db_path}"


# Create async engine
engine = create_async_engine(
    get_database_url(),
    echo=os.getenv("HOTSEAT_DB_ECHO", "false").lower() == "true",
    connect_args={"check_same_thread": False},
    poolclass=StaticPool,
)


# Enable SQLite foreign key support
@event.listens_for(engine.sync_engine, "connect")
def set_sqlite_pragma(dbapi_connection, connection_record):
    """Enable foreign key constraints for SQLite."""
    cursor = dbapi_connection.cursor()
    cursor.execute("PRAGMA foreign_keys=ON")
    cursor.close()


# Create async session factory
async_session_factory = async_sessionmaker(
    engine,
    class_=AsyncSession,
    expire_on_commit=False,
    autocommit=False,
    autoflush=False,
)


async def init_db() -> None:
    """Initialize the database and create all tables."""
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)


async def drop_db() -> None:
    """Drop all database tables (for testing)."""
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)


@asynccontextmanager
async def get_session() -> AsyncGenerator[AsyncSession, None]:
    """Get an async database session."""
    async with async_session_factory() as session:
        try:
            yield session
            await session.commit()
        except Exception:
            await session.rollback()
            raise
        finally:
            await session.close()


async def get_db() -> AsyncGenerator[AsyncSession, None]:
    """Dependency for FastAPI to get database session."""
    async with get_session() as session:
        yield session


class Database:
    """Database manager class for application lifecycle."""

    def __init__(self):
        self._engine = engine
        self._session_factory = async_session_factory
        self._initialized = False

    async def connect(self) -> None:
        """Connect to the database and initialize tables."""
        if not self._initialized:
            await init_db()
            self._initialized = True

    async def disconnect(self) -> None:
        """Close database connections."""
        await self._engine.dispose()
        self._initialized = False

    @asynccontextmanager
    async def session(self) -> AsyncGenerator[AsyncSession, None]:
        """Get a database session."""
        async with get_session() as session:
            yield session

    @property
    def is_connected(self) -> bool:
        """Check if database is initialized."""
        return self._initialized


# Global database instance
database = Database()
