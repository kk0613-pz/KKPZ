"""学习计划服务。API-F005-01～04；GET 今日状态供 AC-F005-03。LLM_API_KEY 为空时 fallback。"""

from __future__ import annotations

import json
from datetime import UTC, date, datetime, timedelta
from typing import Any, Literal, cast

from pycore.core import get_logger
from src.core.clock import today_in_app_timezone
from src.core.config import get_settings
from src.db.models import PlanDay, StudyPlan
from src.models.plan_day import TodayPlanDayStatus
from src.models.study_plan import (
    PlanDayPreview,
    StudyPlanActive,
    StudyPlanActiveRead,
    StudyPlanDraftRead,
)
from src.repositories.knowledge_item import KnowledgeItemRepository
from src.repositories.knowledge_point import KnowledgePointRepository
from src.repositories.learning_goal import LearningGoalRepository
from src.repositories.plan_day import PlanDayRepository
from src.repositories.study_plan import StudyPlanRepository
from src.services.llm_client import LlmCallError, LlmUnavailableError, chat_completions

logger = get_logger()

PlanStatus = Literal["draft", "active", "completed", "abandoned"]

NO_INCLUDED_ITEMS = "没有可拆计划的知识条目"
ACTIVE_CONFLICT = "请先放弃当前计划"
QUANTITY_OUT_OF_RANGE = "题量超出允许范围，不能确认"
GOAL_NOT_FOUND = "学习目标不存在"
PLAN_NOT_FOUND = "学习计划不存在"
DRAFT_FAILED = "草案生成失败，请重试"
NO_DRAFT = "学习计划不存在"

FALLBACK_DAY_SCOPES: list[list[str]] = [
    ["贷前调查三要素", "信用风险定义"],
    ["担保与押品", "集中度监管"],
]


class StudyPlanValidationError(ValueError):
    """无已纳入条目、题量或天数越界。"""


class StudyPlanConflictError(ValueError):
    """已有进行中计划、草案生成失败。"""


class StudyPlanNotFoundError(Exception):
    """目标或草案不存在。"""


def _loads_scope(raw: str) -> list[str]:
    try:
        parsed: Any = json.loads(raw)
    except json.JSONDecodeError:
        return [raw] if raw else []
    if isinstance(parsed, list):
        return [str(item) for item in parsed if str(item).strip()]
    return [raw] if raw else []


def _fallback_scopes(titles: list[str], total_days: int) -> list[list[str]]:
    pool: list[str] = []
    for title in titles:
        cleaned = title.strip()
        if cleaned and cleaned not in pool:
            pool.append(cleaned)
    for template in FALLBACK_DAY_SCOPES:
        for item in template:
            if item not in pool:
                pool.append(item)
    if not pool:
        pool = list(FALLBACK_DAY_SCOPES[0])
    scopes: list[list[str]] = []
    for index in range(total_days):
        first = pool[(index * 2) % len(pool)]
        second = pool[(index * 2 + 1) % len(pool)]
        scopes.append([first] if first == second else [first, second])
    return scopes


def _parse_llm_scopes(content: str, total_days: int, titles: list[str]) -> list[list[str]]:
    text = content.strip()
    if text.startswith("```"):
        lines = text.splitlines()
        if lines and lines[0].startswith("```"):
            lines = lines[1:]
        if lines and lines[-1].strip() == "```":
            lines = lines[:-1]
        text = "\n".join(lines)
    try:
        parsed: Any = json.loads(text)
    except json.JSONDecodeError as exc:
        raise LlmCallError("解析百炼响应失败") from exc
    days_raw: Any = parsed.get("days") or parsed.get("plan_days") if isinstance(parsed, dict) else parsed
    if not isinstance(days_raw, list) or not days_raw:
        raise LlmCallError("解析百炼响应失败")
    scopes: list[list[str]] = []
    for item in days_raw:
        if not isinstance(item, dict):
            continue
        raw_scope = item.get("knowledge_scope")
        if isinstance(raw_scope, list):
            scope = [str(part).strip() for part in raw_scope if str(part).strip()]
        elif isinstance(raw_scope, str) and raw_scope.strip():
            scope = [raw_scope.strip()]
        else:
            continue
        if scope:
            scopes.append(scope)
    if not scopes:
        raise LlmCallError("解析百炼响应失败")
    if len(scopes) < total_days:
        scopes.extend(_fallback_scopes(titles, total_days)[len(scopes) :])
    return scopes[:total_days]


class StudyPlanService:
    def __init__(
        self,
        plan_repo: StudyPlanRepository,
        goal_repo: LearningGoalRepository,
        plan_day_repo: PlanDayRepository | None = None,
        item_repo: KnowledgeItemRepository | None = None,
        point_repo: KnowledgePointRepository | None = None,
    ) -> None:
        self.plan_repo = plan_repo
        self.goal_repo = goal_repo
        self.plan_day_repo = plan_day_repo or PlanDayRepository(plan_repo.db)
        self.item_repo = item_repo or KnowledgeItemRepository(plan_repo.db)
        self.point_repo = point_repo or KnowledgePointRepository(plan_repo.db)

    async def get_active(self, learner_id: int) -> StudyPlanActive | None:
        plan = await self.plan_repo.get_active_for_learner(learner_id)
        if plan is None:
            return None
        goal = await self.goal_repo.get_by_id(plan.learning_goal_id)
        job_title = goal.job_title if goal is not None else ""
        status: PlanStatus = (
            cast(PlanStatus, plan.status)
            if plan.status in {"draft", "active", "completed", "abandoned"}
            else "active"
        )
        return StudyPlanActive(
            id=plan.id,
            status=status,
            job_title=job_title,
            started_at=plan.started_at,
        )

    async def get_draft(self, learner_id: int) -> StudyPlanDraftRead | None:
        plan = await self.plan_repo.get_draft_for_learner(learner_id)
        if plan is None:
            return None
        days = await self.plan_day_repo.list_for_plan(plan.id)
        return self._to_draft_read(plan, days)

    async def create_draft(self, learner_id: int, learning_goal_id: int) -> StudyPlanDraftRead:
        if await self.plan_repo.get_active_for_learner(learner_id) is not None:
            raise StudyPlanConflictError(ACTIVE_CONFLICT)
        goal = await self.goal_repo.get_by_id(learning_goal_id)
        if goal is None or goal.learner_id != learner_id:
            raise StudyPlanNotFoundError(GOAL_NOT_FOUND)
        existing = await self.plan_repo.get_draft_for_learner(learner_id)
        if existing is not None:
            days = await self.plan_day_repo.list_for_plan(existing.id)
            return self._to_draft_read(existing, days)
        included = await self.item_repo.list_included_for_goal(learner_id, learning_goal_id)
        if not included:
            raise StudyPlanValidationError(NO_INCLUDED_ITEMS)
        settings = get_settings()
        titles = [item.title for item in included]
        scopes = await self._generate_day_scopes(
            titles=titles,
            total_days=settings.plan_days_default,
            job_title=goal.job_title,
            desired_outcome=goal.desired_outcome,
        )
        plan = await self.plan_repo.create(
            learner_id=learner_id,
            learning_goal_id=learning_goal_id,
            total_days=settings.plan_days_default,
            daily_practice_count=settings.practice_questions_default,
            daily_exam_count=settings.exam_questions_default,
        )
        await self._write_plan_days(plan, scopes)
        days = await self.plan_day_repo.list_for_plan(plan.id)
        logger.info("已生成学习计划草案", plan_id=plan.id, total_days=plan.total_days)
        return self._to_draft_read(plan, days)

    async def update_draft(
        self,
        learner_id: int,
        *,
        total_days: int | None,
        daily_practice_count: int | None,
        daily_exam_count: int | None,
    ) -> StudyPlanDraftRead:
        plan = await self.plan_repo.get_draft_for_learner(learner_id)
        if plan is None:
            raise StudyPlanNotFoundError(NO_DRAFT)
        next_days = plan.total_days if total_days is None else total_days
        next_practice = (
            plan.daily_practice_count if daily_practice_count is None else daily_practice_count
        )
        next_exam = plan.daily_exam_count if daily_exam_count is None else daily_exam_count
        self._assert_quantity_in_range(next_practice, next_exam)
        self._assert_days_in_range(next_days)
        days_changed = next_days != plan.total_days
        await self.plan_repo.update_draft_counts(
            plan,
            total_days=next_days,
            daily_practice_count=next_practice,
            daily_exam_count=next_exam,
        )
        if days_changed:
            existing_days = await self.plan_day_repo.list_for_plan(plan.id)
            titles = [title for day in existing_days for title in _loads_scope(day.knowledge_scope)]
            included = await self.item_repo.list_included_for_goal(learner_id, plan.learning_goal_id)
            titles.extend(item.title for item in included)
            scopes = _fallback_scopes(titles, next_days)
            await self._write_plan_days(plan, scopes)
        days = await self.plan_day_repo.list_for_plan(plan.id)
        return self._to_draft_read(plan, days)

    async def confirm(self, learner_id: int, study_plan_id: int) -> StudyPlanActiveRead:
        if await self.plan_repo.get_active_for_learner(learner_id) is not None:
            raise StudyPlanConflictError(ACTIVE_CONFLICT)
        plan = await self.plan_repo.get_by_id(study_plan_id)
        if plan is None or plan.learner_id != learner_id or plan.status != "draft":
            raise StudyPlanNotFoundError(PLAN_NOT_FOUND)
        self._assert_quantity_in_range(plan.daily_practice_count, plan.daily_exam_count)
        started_at = datetime.now(UTC).replace(microsecond=0)
        await self.plan_repo.confirm_active(plan, started_at)
        goal = await self.goal_repo.get_by_id(plan.learning_goal_id)
        if goal is not None and goal.learner_id == learner_id:
            await self.goal_repo.set_status(goal, "confirmed")
        logger.info("学习计划已确认生效", plan_id=plan.id)
        return StudyPlanActiveRead(
            id=plan.id,
            status="active",
            total_days=plan.total_days,
            daily_practice_count=plan.daily_practice_count,
            daily_exam_count=plan.daily_exam_count,
            started_at=plan.started_at or started_at,
        )

    async def get_today_status(self, learner_id: int) -> TodayPlanDayStatus:
        today = today_in_app_timezone()
        active = await self.plan_repo.get_active_for_learner(learner_id)
        if active is not None:
            return await self._status_for_plan(active, today, can_start_if_ready=True)
        draft = await self.plan_repo.get_draft_for_learner(learner_id)
        if draft is not None:
            return await self._status_for_plan(draft, today, can_start_if_ready=False)
        return TodayPlanDayStatus(
            plan_day_id=None,
            calendar_date=today,
            plan_status="no_plan",
            question_status=None,
            practice_status=None,
            exam_status=None,
            checkin_status=None,
            streak_days=0,
            knowledge_points=[],
            job_title=None,
            can_start_practice=False,
            can_start_exam=False,
            can_view_report=False,
            can_retry_questions=False,
            can_retry_report=False,
        )

    async def _status_for_plan(
        self,
        plan: StudyPlan,
        today: date,
        *,
        can_start_if_ready: bool,
    ) -> TodayPlanDayStatus:
        days = await self.plan_day_repo.list_for_plan(plan.id)
        matching = next((day for day in days if day.calendar_date == today), None)
        preview = matching or (days[0] if days else None)
        goal = await self.goal_repo.get_by_id(plan.learning_goal_id)
        questions_ready = preview is not None and preview.question_status == "ready"
        checked_in = preview is not None and preview.status == "checked_in"
        can_start_practice = bool(can_start_if_ready and questions_ready and not checked_in)
        settings = get_settings()
        can_retry_questions = bool(
            can_start_if_ready
            and preview is not None
            and preview.question_status == "failed"
            and preview.question_retry_count < settings.question_generation_max_retries
            and not checked_in
        )
        plan_status: Literal[
            "no_plan", "not_started", "checkinable", "checked_in", "missed", "closed"
        ]
        if plan.status == "draft" or preview is None:
            plan_status = "not_started"
        elif preview.status == "checked_in":
            plan_status = "checked_in"
        elif preview.status == "closed":
            plan_status = "closed"
        elif preview.calendar_date < today:
            plan_status = "missed"
        elif preview.calendar_date == today:
            plan_status = "checkinable"
        elif preview.status in {"not_started", "checkinable"}:
            plan_status = cast(Literal["not_started", "checkinable"], preview.status)
        else:
            plan_status = "not_started"
        question_status = None
        if preview is not None and preview.question_status in {
            "pending",
            "generating",
            "ready",
            "failed",
        }:
            question_status = cast(
                Literal["pending", "generating", "ready", "failed"],
                preview.question_status,
            )
        knowledge_points = _loads_scope(preview.knowledge_scope) if preview is not None else []
        if preview is not None:
            generated = await self.point_repo.list_for_plan_day(preview.id)
            if generated:
                knowledge_points = [point.title for point in generated]
        return TodayPlanDayStatus(
            plan_day_id=preview.id if preview is not None else None,
            calendar_date=today,
            plan_status=plan_status,
            question_status=question_status,
            practice_status="not_started" if preview is not None else None,
            exam_status="locked" if preview is not None else None,
            checkin_status="not_checked_in" if preview is not None else None,
            streak_days=0,
            knowledge_points=knowledge_points,
            job_title=goal.job_title if goal is not None else None,
            can_start_practice=can_start_practice,
            can_start_exam=False,
            can_view_report=False,
            can_retry_questions=can_retry_questions,
            can_retry_report=False,
        )

    async def _generate_day_scopes(
        self,
        *,
        titles: list[str],
        total_days: int,
        job_title: str,
        desired_outcome: str,
    ) -> list[list[str]]:
        settings = get_settings()
        if not settings.llm_api_key:
            logger.info("LLM_API_KEY 为空，使用 fallback 占位草案")
            return _fallback_scopes(titles, total_days)
        try:
            content = await chat_completions(
                [
                    {
                        "role": "system",
                        "content": (
                            "你把已纳入的知识条目拆成按日学习计划。"
                            "只返回 JSON：{\"days\":[{\"day_index\":1,\"knowledge_scope\":[\"...\"]}]}"
                            f"，days 长度必须为 {total_days}。"
                        ),
                    },
                    {
                        "role": "user",
                        "content": (
                            f"岗位：{job_title}\n目标：{desired_outcome}\n"
                            f"条目：{json.dumps(titles, ensure_ascii=False)}"
                        ),
                    },
                ]
            )
            logger.info("调用百炼拆计划成功，返回含 choices 字段")
            return _parse_llm_scopes(content, total_days, titles)
        except (LlmUnavailableError, LlmCallError) as exc:
            logger.warning("百炼拆计划失败，不进入进行中", error_msg=str(exc))
            raise StudyPlanConflictError(DRAFT_FAILED) from exc

    async def _write_plan_days(self, plan: StudyPlan, scopes: list[list[str]]) -> None:
        await self.plan_day_repo.delete_for_plan(plan.id)
        start = today_in_app_timezone()
        for index, scope in enumerate(scopes):
            await self.plan_day_repo.create(
                study_plan_id=plan.id,
                learner_id=plan.learner_id,
                day_index=index + 1,
                calendar_date=start + timedelta(days=index),
                knowledge_scope=json.dumps(scope, ensure_ascii=False),
            )

    def _to_draft_read(self, plan: StudyPlan, days: list[PlanDay]) -> StudyPlanDraftRead:
        return StudyPlanDraftRead(
            id=plan.id,
            status="draft",
            total_days=plan.total_days,
            daily_practice_count=plan.daily_practice_count,
            daily_exam_count=plan.daily_exam_count,
            plan_days=[
                PlanDayPreview(
                    day_index=day.day_index,
                    calendar_date=day.calendar_date,
                    knowledge_scope=_loads_scope(day.knowledge_scope),
                )
                for day in days
            ],
        )

    def _assert_quantity_in_range(self, practice: int, exam: int) -> None:
        settings = get_settings()
        if (
            practice < settings.practice_questions_min
            or practice > settings.practice_questions_max
            or exam < settings.exam_questions_min
            or exam > settings.exam_questions_max
        ):
            raise StudyPlanValidationError(QUANTITY_OUT_OF_RANGE)

    def _assert_days_in_range(self, total_days: int) -> None:
        settings = get_settings()
        if total_days < settings.plan_days_min or total_days > settings.plan_days_max:
            raise StudyPlanValidationError(QUANTITY_OUT_OF_RANGE)
