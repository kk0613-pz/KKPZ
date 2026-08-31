"""学习计划 API 模型。字段对齐 docs/api-contracts.md API-F003-04、API-F005-01～API-F005-04。"""

from __future__ import annotations

from datetime import UTC, date, datetime
from typing import Literal

from pydantic import BaseModel, field_serializer


class StudyPlanActive(BaseModel):
    """进行中计划摘要。无计划时接口 data 为 null，不使用本模型。"""

    id: int
    status: Literal["draft", "active", "completed", "abandoned"]
    job_title: str
    started_at: datetime | None

    @field_serializer("started_at")
    def serialize_started_at(self, value: datetime | None) -> str | None:
        if value is None:
            return None
        aware = value.replace(tzinfo=UTC) if value.tzinfo is None else value.astimezone(UTC)
        return aware.replace(microsecond=0).isoformat().replace("+00:00", "Z")


class StudyPlanDraftCreate(BaseModel):
    """生成草案请求。"""

    learning_goal_id: int


class PlanDayPreview(BaseModel):
    """草案按日预览。"""

    day_index: int
    calendar_date: date
    knowledge_scope: list[str]

    @field_serializer("calendar_date")
    def serialize_calendar_date(self, value: date) -> str:
        return value.isoformat()


class StudyPlanDraftRead(BaseModel):
    """待确认计划草案。"""

    id: int
    status: Literal["draft"]
    total_days: int
    daily_practice_count: int
    daily_exam_count: int
    plan_days: list[PlanDayPreview]


class StudyPlanDraftUpdate(BaseModel):
    """调整草案。未传字段保持原值。"""

    total_days: int | None = None
    daily_practice_count: int | None = None
    daily_exam_count: int | None = None


class StudyPlanConfirmRequest(BaseModel):
    """确认开始请求。"""

    study_plan_id: int


class StudyPlanActiveRead(BaseModel):
    """确认后的进行中计划。不含 job_title。"""

    id: int
    status: Literal["active"]
    total_days: int
    daily_practice_count: int
    daily_exam_count: int
    started_at: datetime

    @field_serializer("started_at")
    def serialize_started_at(self, value: datetime) -> str:
        aware = value.replace(tzinfo=UTC) if value.tzinfo is None else value.astimezone(UTC)
        return aware.replace(microsecond=0).isoformat().replace("+00:00", "Z")
