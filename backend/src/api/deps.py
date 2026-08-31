"""
FastAPI 依赖注入。基于 pycore/api/deps.py 模板扩展。

数据库会话来自项目 src.db.session，禁止从 pycore.integrations.db.session
导入运行时 DB。认证为路由级 Depends，不注册全局 AuthMiddleware。
"""

from __future__ import annotations

from typing import NoReturn

from fastapi import Depends, FastAPI, Request, status
from fastapi.responses import JSONResponse
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from pycore.core import get_logger
from src.core.config import get_settings
from src.core.security import JwtError, decode_jwt
from src.db.models import Learner
from src.db.session import get_db

logger = get_logger()

security = HTTPBearer(auto_error=False)

UNAUTHORIZED_MESSAGE = "请先登录后查看学习数据"


class LearnerUnauthorizedError(Exception):
    """路由级认证失败，转换为 401 统一错误信封。"""


def register_auth_exception_handlers(app: FastAPI) -> None:
    """注册 401 统一信封。不是全局认证中间件。"""

    @app.exception_handler(LearnerUnauthorizedError)
    async def handle_learner_unauthorized(
        _request: Request, _exc: LearnerUnauthorizedError
    ) -> JSONResponse:
        return JSONResponse(
            status_code=status.HTTP_401_UNAUTHORIZED,
            content={
                "code": "UNAUTHORIZED",
                "message": UNAUTHORIZED_MESSAGE,
                "data": None,
            },
            headers={"WWW-Authenticate": "Bearer"},
        )


def _raise_unauthorized() -> NoReturn:
    logger.warning("认证失败，拒绝访问")
    raise LearnerUnauthorizedError


async def get_current_learner(
    credentials: HTTPAuthorizationCredentials | None = Depends(security),  # noqa: B008
    db: AsyncSession = Depends(get_db),  # noqa: B008
) -> Learner:
    """路由级当前学习者依赖。无凭证或令牌无效时返回 401。"""
    if credentials is None or not credentials.credentials:
        _raise_unauthorized()
    settings = get_settings()
    try:
        payload = decode_jwt(
            credentials.credentials,
            settings.secret_key,
            settings.jwt_algorithm,
        )
    except JwtError:
        _raise_unauthorized()
    raw_sub = payload.get("sub")
    if isinstance(raw_sub, bool) or not isinstance(raw_sub, (int, str)):
        _raise_unauthorized()
    try:
        learner_id = int(raw_sub)
    except (TypeError, ValueError):
        _raise_unauthorized()
    if learner_id < 1:
        _raise_unauthorized()
    result = await db.execute(select(Learner).where(Learner.id == learner_id))
    learner = result.scalar_one_or_none()
    if learner is None:
        _raise_unauthorized()
    return learner
