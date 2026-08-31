"""计划日 API 模型。字段对齐 docs/api-contracts.md API-F006-01。"""

from __future__ import annotations

from datetime import date
from typing import Literal

from pydantic import BaseModel, field_serializer

PlanDayPlanStatus = Literal[
    "no_plan",
    "not_started",
    "checkinable",
    "checked_in",
    "missed",
    "closed",
]
QuestionStatus = Literal["pending", "generating", "ready", "failed"]
PracticeStatus = Literal["not_started", "in_progress", "completed"]
ExamStatus = Literal["locked", "available", "in_progress", "submitted"]
CheckinStatus = Literal["not_checked_in", "checked_in", "report_failed"]


QuestionGenerationState = Literal["generating", "ready", "failed"]


class QuestionGenerationStatus(BaseModel):
    """出题结果。对齐 API-F006-02 / API-F006-03。"""

    status: QuestionGenerationState
    practice_ready_count: int
    exam_ready_count: int
    required_practice_count: int
    required_exam_count: int


class TodayPlanDayStatus(BaseModel):
    """今日计划日状态。对齐 API-F006-01。"""

    plan_day_id: int | None
    calendar_date: date
    plan_status: PlanDayPlanStatus | None
    question_status: QuestionStatus | None
    practice_status: PracticeStatus | None
    exam_status: ExamStatus | None
    checkin_status: CheckinStatus | None
    streak_days: int
    knowledge_points: list[str]
    job_title: str | None
    can_start_practice: bool
    can_start_exam: bool
    can_view_report: bool
    can_retry_questions: bool
    can_retry_report: bool

    @field_serializer("calendar_date")
    def serialize_calendar_date(self, value: date) -> str:
        return value.isoformat()
