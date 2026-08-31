"""
数据库会话。基于 pycore/integrations/db/session.py 模板扩展。

运行时使用本模块，禁止从 pycore.integrations.db.session 导入默认 DB。
DATABASE_PATH 相对路径相对 backend/ 解析为绝对路径后再生成 SQLite URL。
"""

from __future__ import annotations

from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Any

from sqlalchemy import event
from sqlalchemy.engine import URL
from sqlalchemy.ext.asyncio import (
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)

from pycore.core.exceptions import ConfigurationError
from pycore.core.logger import get_logger
from src.core.config import get_settings, init_config

logger = get_logger()

_BACKEND_DIR = Path(__file__).resolve().parents[2]


def _loaded_settings() -> Any:
    """已加载则返回设置，否则从 backend/.env 初始化。"""
    try:
        return get_settings()
    except ConfigurationError:
        return init_config()


def resolve_database_path(database_path: str) -> Path:
    """将 DATABASE_PATH 解析为绝对路径，并创建父目录。"""
    path = Path(database_path)
    if not path.is_absolute():
        path = _BACKEND_DIR / path
    resolved = path.resolve()
    resolved.parent.mkdir(parents=True, exist_ok=True)
    return resolved


def build_sqlite_url(database_path: str, *, async_driver: bool = True) -> URL:
    """生成 SQLite URL（绝对路径）。"""
    resolved = resolve_database_path(database_path)
    driver = "sqlite+aiosqlite" if async_driver else "sqlite"
    return URL.create(drivername=driver, database=resolved.as_posix())


_settings = _loaded_settings()
DATABASE_PATH: Path = resolve_database_path(_settings.database_path)
DATABASE_URL: URL = build_sqlite_url(_settings.database_path)

engine = create_async_engine(
    DATABASE_URL,
    echo=False,
    future=True,
)

async_session_maker = async_sessionmaker(
    engine,
    class_=AsyncSession,
    expire_on_commit=False,
    autoflush=False,
)


def _enable_sqlite_foreign_keys(dbapi_connection: Any, _connection_record: Any) -> None:
    cursor = dbapi_connection.cursor()
    cursor.execute("PRAGMA foreign_keys=ON")
    cursor.close()


event.listen(engine.sync_engine, "connect", _enable_sqlite_foreign_keys)


async def get_db() -> AsyncGenerator[AsyncSession, None]:
    """获取数据库会话（用于 FastAPI Depends）。"""
    async with async_session_maker() as session:
        try:
            yield session
            await session.commit()
        except Exception:
            await session.rollback()
            raise


@asynccontextmanager
async def get_db_context() -> AsyncGenerator[AsyncSession, None]:
    """上下文管理器形式的数据库会话。"""
    async with async_session_maker() as session:
        try:
            yield session
            await session.commit()
        except Exception:
            await session.rollback()
            raise
        finally:
            await session.close()


async def init_db() -> None:
    """初始化数据库（创建表）。"""
    from src.db.models import Base

    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    logger.info("数据库已初始化", db_path=str(DATABASE_PATH))


async def close_db() -> None:
    """关闭数据库连接。"""
    await engine.dispose()
    logger.info("数据库连接已关闭")
