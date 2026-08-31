"""学习目标 API 模型。字段对齐 docs/api-contracts.md API-F003-01、API-F003-05。"""

from __future__ import annotations

from datetime import UTC, datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, field_serializer

from src.models.material import MaterialListItem


class LearningGoalCreate(BaseModel):
    """创建学习目标请求。长度约束在 Service 层按 config 校验。"""

    intent: Literal["on_job", "career_switch"]
    job_title: str
    desired_outcome: str


class LearningGoalRead(BaseModel):
    """学习目标响应，不含内部字段。"""

    model_config = ConfigDict(from_attributes=True)

    id: int
    intent: Literal["on_job", "career_switch"]
    job_title: str
    desired_outcome: str
    status: Literal["draft", "confirmed"]
    created_at: datetime

    @field_serializer("created_at")
    def serialize_created_at(self, value: datetime) -> str:
        aware = value.replace(tzinfo=UTC) if value.tzinfo is None else value.astimezone(UTC)
        return aware.replace(microsecond=0).isoformat().replace("+00:00", "Z")


class LearningGoalWithMaterials(BaseModel):
    """当前目标与资料。无目标时 goal 为 null。"""

    goal: LearningGoalRead | None
    materials: list[MaterialListItem]
    can_start_organize: bool
