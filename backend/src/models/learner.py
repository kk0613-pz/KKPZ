"""学习者 API 模型。字段对齐 docs/api-contracts.md API-F001-01、API-F002-01。"""

from __future__ import annotations

from datetime import UTC, datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, field_serializer


class LearnerCreate(BaseModel):
    """注册请求。长度约束在 Service 层按 config 校验，禁止在此硬编码。"""

    username: str
    password: str


class LearnerLogin(BaseModel):
    """登录请求。错误凭证由 Service 转为 401，不在此硬编码长度。"""

    username: str
    password: str


class LearnerPublic(BaseModel):
    """注册成功返回的公开学习者，不含密码。"""

    model_config = ConfigDict(from_attributes=True)

    id: int
    username: str
    display_name: str | None = None
    created_at: datetime

    @field_serializer("created_at")
    def serialize_created_at(self, value: datetime) -> str:
        aware = value.replace(tzinfo=UTC) if value.tzinfo is None else value.astimezone(UTC)
        return aware.replace(microsecond=0).isoformat().replace("+00:00", "Z")


class LearnerSession(BaseModel):
    """登录成功会话。不含密码；expires_in 来自 JWT_EXPIRE_SECONDS。"""

    access_token: str
    token_type: Literal["bearer"] = "bearer"
    expires_in: int
    learner: LearnerPublic
