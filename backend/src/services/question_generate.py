"""每日出题服务。API-F006-02 / API-F006-03。LLM_API_KEY 为空时 fallback 占位题目。"""

from __future__ import annotations

import json
from typing import Any, Literal, cast

from pycore.core import get_logger
from src.core.clock import today_in_app_timezone
from src.core.config import get_settings
from src.db.models import KnowledgePoint, PlanDay, Question
from src.models.plan_day import QuestionGenerationStatus
from src.repositories.knowledge_item import KnowledgeItemRepository
from src.repositories.knowledge_point import KnowledgePointRepository
from src.repositories.plan_day import PlanDayRepository
from src.repositories.question import QuestionRepository
from src.repositories.study_plan import StudyPlanRepository
from src.services.llm_client import LlmCallError, LlmUnavailableError, chat_completions

logger = get_logger()

NO_TODAY_PLAN_DAY = "今日没有可出题的计划日"
CHECKED_IN_CONFLICT = "已打卡日不能重新出题"
RETRY_EXHAUSTED = "出题重试次数已用尽"

FallbackScenario = Literal["ready", "no_answer", "insufficient", "failed"]
_FALLBACK_SCENARIO: FallbackScenario = "ready"

_PRACTICE_BANK: list[dict[str, Any]] = [
    {
        "question_type": "single_choice",
        "stem": "对公贷前调查通常需要覆盖哪些方面？",
        "options": [
            {"key": "A", "text": "借款人资信、担保与押品、贷款用途"},
            {"key": "B", "text": "仅利率水平"},
            {"key": "C", "text": "仅客户经理个人判断"},
        ],
        "correct_answer": ["A"],
        "explanation": "贷前调查覆盖借款人、担保和用途，不能只看利率。",
    },
    {
        "question_type": "single_choice",
        "stem": "信用风险与市场风险的主要差别是什么？",
        "options": [
            {"key": "A", "text": "信用风险来自对手方履约，市场风险来自价格波动"},
            {"key": "B", "text": "两者含义相同"},
            {"key": "C", "text": "市场风险只存在于零售业务"},
        ],
        "correct_answer": ["A"],
        "explanation": "信用风险是履约失败，市场风险是市场价格变动。",
    },
    {
        "question_type": "single_choice",
        "stem": "贷款用途调查的目的是？",
        "options": [
            {"key": "A", "text": "确认资金用于约定经营用途"},
            {"key": "B", "text": "提高利息收入"},
            {"key": "C", "text": "缩短审批时间"},
        ],
        "correct_answer": ["A"],
        "explanation": "用途调查是为了确认资金按约定使用。",
    },
    {
        "question_type": "single_choice",
        "stem": "信用风险主要指什么？",
        "options": [
            {"key": "A", "text": "借款人不能按时履约造成损失的风险"},
            {"key": "B", "text": "利率波动风险"},
            {"key": "C", "text": "操作人员舞弊风险"},
        ],
        "correct_answer": ["A"],
        "explanation": "信用风险来自对手方不能履约。",
    },
    {
        "question_type": "true_false",
        "stem": "担保与押品可以缓释信用风险。",
        "options": [
            {"key": "A", "text": "正确"},
            {"key": "B", "text": "错误"},
        ],
        "correct_answer": ["A"],
        "explanation": "担保与押品用于缓释信用风险。",
    },
]

_EXAM_BANK: list[dict[str, Any]] = [
    {
        "question_type": "single_choice",
        "stem": "信用风险主要指什么？",
        "options": [
            {"key": "A", "text": "借款人不能按时履约造成损失的风险"},
            {"key": "B", "text": "利率波动风险"},
            {"key": "C", "text": "操作人员舞弊风险"},
        ],
        "correct_answer": ["A"],
        "explanation": "信用风险来自对手方不能履约。",
    },
    {
        "question_type": "single_choice",
        "stem": "贷款用途调查的目的是？",
        "options": [
            {"key": "A", "text": "确认资金用于约定经营用途"},
            {"key": "B", "text": "提高利息收入"},
            {"key": "C", "text": "缩短审批时间"},
        ],
        "correct_answer": ["A"],
        "explanation": "用途调查是为了确认资金按约定使用。",
    },
    {
        "question_type": "single_choice",
        "stem": "对公贷前调查通常需要覆盖哪些方面？",
        "options": [
            {"key": "A", "text": "借款人资信、担保与押品、贷款用途"},
            {"key": "B", "text": "仅利率水平"},
            {"key": "C", "text": "仅客户经理个人判断"},
        ],
        "correct_answer": ["A"],
        "explanation": "贷前调查覆盖借款人、担保和用途，不能只看利率。",
    },
]


def set_fallback_scenario(scenario: str | None) -> None:
    """测试开关：无 LLM_API_KEY 时的占位场景。不读取进程环境。"""
    global _FALLBACK_SCENARIO
    if scenario in {"ready", "no_answer", "insufficient", "failed"}:
        _FALLBACK_SCENARIO = cast(FallbackScenario, scenario)
        return
    _FALLBACK_SCENARIO = "ready"


def get_fallback_scenario() -> FallbackScenario:
    return _FALLBACK_SCENARIO


class QuestionConflictError(ValueError):
    """已打卡日、重试次数用尽。"""


class QuestionNotFoundError(Exception):
    """今日没有可出题的计划日。"""


def _loads_scope(raw: str) -> list[str]:
    try:
        parsed: Any = json.loads(raw)
    except json.JSONDecodeError:
        return [raw] if raw else []
    if isinstance(parsed, list):
        return [str(item) for item in parsed if str(item).strip()]
    return [raw] if raw else []


def _has_reference_answer(correct_answer_json: str) -> bool:
    try:
        parsed: Any = json.loads(correct_answer_json)
    except json.JSONDecodeError:
        return False
    if not isinstance(parsed, list) or not parsed:
        return False
    return all(isinstance(item, str) and item.strip() for item in parsed)


def _strip_code_fence(content: str) -> str:
    text = content.strip()
    if not text.startswith("```"):
        return text
    lines = text.splitlines()
    if lines and lines[0].startswith("```"):
        lines = lines[1:]
    if lines and lines[-1].strip() == "```":
        lines = lines[:-1]
    return "\n".join(lines)


class QuestionGenerateService:
    def __init__(
        self,
        plan_repo: StudyPlanRepository,
        plan_day_repo: PlanDayRepository,
        point_repo: KnowledgePointRepository,
        question_repo: QuestionRepository,
        item_repo: KnowledgeItemRepository | None = None,
    ) -> None:
        self.plan_repo = plan_repo
        self.plan_day_repo = plan_day_repo
        self.point_repo = point_repo
        self.question_repo = question_repo
        self.item_repo = item_repo or KnowledgeItemRepository(plan_repo.db)

    async def generate_today(
        self, learner_id: int, *, is_retry: bool = False
    ) -> QuestionGenerationStatus:
        day = await self._require_today_day(learner_id)
        if day.status == "checked_in":
            raise QuestionConflictError(CHECKED_IN_CONFLICT)
        settings = get_settings()
        if is_retry:
            if day.question_retry_count >= settings.question_generation_max_retries:
                raise QuestionConflictError(RETRY_EXHAUSTED)
            await self.plan_day_repo.increment_question_retry(day)
        if day.question_status == "ready" and not is_retry:
            return await self._to_status(day)
        await self.plan_day_repo.set_question_status(day, "generating")
        await self.question_repo.delete_for_plan_day(day.id)
        await self.point_repo.delete_for_plan_day(day.id)
        try:
            if not settings.llm_api_key:
                logger.info("LLM_API_KEY 为空，使用 fallback 占位题目")
                await self._run_fallback(day)
            else:
                await self._run_llm(day)
        except (LlmUnavailableError, LlmCallError) as exc:
            logger.warning("百炼出题失败，今日仍未就绪", error_msg=str(exc))
            await self.plan_day_repo.set_question_status(day, "failed")
            return await self._to_status(day)
        except Exception:
            await self.plan_day_repo.set_question_status(day, "failed")
            logger.warning("出题过程异常，计划日已标失败")
            raise
        return await self._finalize(day)

    async def _require_today_day(self, learner_id: int) -> PlanDay:
        today = today_in_app_timezone()
        day = await self.plan_day_repo.get_active_today(learner_id, today)
        if day is None:
            raise QuestionNotFoundError(NO_TODAY_PLAN_DAY)
        return day

    async def _run_fallback(self, day: PlanDay) -> None:
        scenario = get_fallback_scenario()
        if scenario == "failed":
            logger.info("fallback 场景为失败，不写入合格题目")
            return
        titles = _loads_scope(day.knowledge_scope)
        if not titles:
            titles = ["贷前调查三要素", "信用风险与市场风险的区别"]
        points = await self._write_points(day, titles)
        plan = await self.plan_repo.get_by_id(day.study_plan_id)
        practice_required = plan.daily_practice_count if plan is not None else 0
        exam_required = plan.daily_exam_count if plan is not None else 0
        if scenario == "insufficient":
            practice_required = 1
            exam_required = 0
        include_answers = scenario != "no_answer"
        practice_items = self._build_bank_questions(
            _PRACTICE_BANK, points, practice_required, include_answers
        )
        exam_items = self._build_bank_questions(
            _EXAM_BANK, points, exam_required, include_answers, stem_prefix="考试"
        )
        await self._persist_qualified(day, points, "practice", practice_items)
        await self._persist_qualified(day, points, "exam", exam_items)

    async def _run_llm(self, day: PlanDay) -> None:
        plan = await self.plan_repo.get_by_id(day.study_plan_id)
        if plan is None:
            raise QuestionNotFoundError(NO_TODAY_PLAN_DAY)
        titles = _loads_scope(day.knowledge_scope)
        included = await self.item_repo.list_included_for_goal(
            day.learner_id, plan.learning_goal_id
        )
        item_titles = [item.title for item in included]
        content = await chat_completions(
            [
                {
                    "role": "system",
                    "content": (
                        "你为学习计划日生成知识点和客观题。"
                        "只返回 JSON："
                        '{"knowledge_points":[{"title":"..."}],'
                        '"questions":[{"usage":"practice|exam","question_type":'
                        '"single_choice|multiple_choice|true_false","stem":"...",'
                        '"options":[{"key":"A","text":"..."}],'
                        '"correct_answer":["A"],"explanation":"...",'
                        '"knowledge_point_title":"..."}]}'
                    ),
                },
                {
                    "role": "user",
                    "content": (
                        f"练习题量：{plan.daily_practice_count}\n"
                        f"考试题量：{plan.daily_exam_count}\n"
                        f"当日知识范围：{json.dumps(titles, ensure_ascii=False)}\n"
                        f"已纳入条目：{json.dumps(item_titles, ensure_ascii=False)}"
                    ),
                },
            ]
        )
        logger.info("调用百炼出题成功，返回含 choices 字段")
        parsed = self._parse_llm_payload(content)
        point_titles = parsed["titles"] or titles or ["贷前调查三要素"]
        points = await self._write_points(day, point_titles)
        await self._persist_qualified(day, points, "practice", parsed["practice"])
        await self._persist_qualified(day, points, "exam", parsed["exam"])

    def _parse_llm_payload(self, content: str) -> dict[str, Any]:
        try:
            parsed: Any = json.loads(_strip_code_fence(content))
        except json.JSONDecodeError as exc:
            raise LlmCallError("解析百炼响应失败") from exc
        if not isinstance(parsed, dict):
            raise LlmCallError("解析百炼响应失败")
        titles: list[str] = []
        raw_points = parsed.get("knowledge_points")
        if isinstance(raw_points, list):
            for item in raw_points:
                if isinstance(item, dict):
                    title = str(item.get("title") or "").strip()
                    if title:
                        titles.append(title)
                elif isinstance(item, str) and item.strip():
                    titles.append(item.strip())
        practice: list[dict[str, Any]] = []
        exam: list[dict[str, Any]] = []
        raw_questions = parsed.get("questions")
        if isinstance(raw_questions, list):
            for item in raw_questions:
                if not isinstance(item, dict):
                    continue
                usage = str(item.get("usage") or "").strip()
                if usage == "practice":
                    practice.append(item)
                elif usage == "exam":
                    exam.append(item)
        return {"titles": titles, "practice": practice, "exam": exam}

    async def _write_points(self, day: PlanDay, titles: list[str]) -> list[KnowledgePoint]:
        unique: list[str] = []
        for title in titles:
            cleaned = title.strip()
            if cleaned and cleaned not in unique:
                unique.append(cleaned)
        if not unique:
            unique = ["贷前调查三要素"]
        points: list[KnowledgePoint] = []
        for title in unique:
            points.append(
                await self.point_repo.create(
                    plan_day_id=day.id,
                    title=title[:200],
                    status="examinable",
                )
            )
        return points

    def _build_bank_questions(
        self,
        bank: list[dict[str, Any]],
        points: list[KnowledgePoint],
        count: int,
        include_answers: bool,
        *,
        stem_prefix: str = "",
    ) -> list[dict[str, Any]]:
        items: list[dict[str, Any]] = []
        if count <= 0 or not bank or not points:
            return items
        for index in range(count):
            template = bank[index % len(bank)]
            point = points[index % len(points)]
            stem = str(template["stem"])
            if index >= len(bank) or stem_prefix:
                prefix = stem_prefix or point.title
                stem = f"关于「{point.title}」：{stem}" if not stem_prefix else f"{prefix}·{stem}"
                if index >= len(bank):
                    stem = f"{stem}（{index + 1}）"
            answers = list(template["correct_answer"]) if include_answers else []
            items.append(
                {
                    "knowledge_point_title": point.title,
                    "question_type": template["question_type"],
                    "stem": stem,
                    "options": template["options"],
                    "correct_answer": answers,
                    "explanation": template["explanation"],
                }
            )
        return items

    async def _persist_qualified(
        self,
        day: PlanDay,
        points: list[KnowledgePoint],
        usage: str,
        items: list[dict[str, Any]],
    ) -> None:
        by_title = {point.title: point for point in points}
        order_index = 0
        for item in items:
            options = item.get("options")
            answers = item.get("correct_answer")
            stem = str(item.get("stem") or "").strip()
            explanation = str(item.get("explanation") or "").strip()
            question_type = str(item.get("question_type") or "single_choice")
            if question_type not in {"single_choice", "multiple_choice", "true_false"}:
                question_type = "single_choice"
            if not stem or not explanation or not isinstance(options, list) or not options:
                continue
            options_json = json.dumps(options, ensure_ascii=False)
            correct_json = json.dumps(answers if isinstance(answers, list) else [], ensure_ascii=False)
            if not _has_reference_answer(correct_json):
                logger.info("过滤无参考答案题目，不得出示")
                continue
            title = str(item.get("knowledge_point_title") or "").strip()
            point = by_title.get(title) if title else None
            if point is None:
                point = points[order_index % len(points)] if points else None
            if point is None:
                continue
            order_index += 1
            await self.question_repo.create(
                plan_day_id=day.id,
                knowledge_point_id=point.id,
                usage=usage,
                order_index=order_index,
                question_type=question_type,
                stem=stem,
                options_json=options_json,
                correct_answer_json=correct_json,
                explanation=explanation,
            )

    async def _finalize(self, day: PlanDay) -> QuestionGenerationStatus:
        snapshot = await self._count_ready(day)
        next_status = "ready" if snapshot["ready"] else "failed"
        await self.plan_day_repo.set_question_status(day, next_status)
        if next_status == "ready":
            logger.info(
                "今日题目已就绪",
                plan_day_id=day.id,
                practice_ready_count=snapshot["practice_ready"],
                exam_ready_count=snapshot["exam_ready"],
            )
        else:
            logger.info(
                "今日题目不足或失败，仍未就绪",
                plan_day_id=day.id,
                practice_ready_count=snapshot["practice_ready"],
                exam_ready_count=snapshot["exam_ready"],
            )
        return await self._to_status(day)

    async def _count_ready(self, day: PlanDay) -> dict[str, Any]:
        plan = await self.plan_repo.get_by_id(day.study_plan_id)
        required_practice = plan.daily_practice_count if plan is not None else 0
        required_exam = plan.daily_exam_count if plan is not None else 0
        questions = await self.question_repo.list_for_plan_day(day.id)
        practice_ready = 0
        exam_ready = 0
        for question in questions:
            if not _is_qualified(question):
                continue
            if question.usage == "practice":
                practice_ready += 1
            elif question.usage == "exam":
                exam_ready += 1
        ready = practice_ready >= required_practice and exam_ready >= required_exam
        return {
            "required_practice": required_practice,
            "required_exam": required_exam,
            "practice_ready": practice_ready,
            "exam_ready": exam_ready,
            "ready": ready,
        }

    async def _to_status(self, day: PlanDay) -> QuestionGenerationStatus:
        snapshot = await self._count_ready(day)
        status: Literal["generating", "ready", "failed"] = (
            "ready" if snapshot["ready"] else "failed"
        )
        return QuestionGenerationStatus(
            status=status,
            practice_ready_count=int(snapshot["practice_ready"]),
            exam_ready_count=int(snapshot["exam_ready"]),
            required_practice_count=int(snapshot["required_practice"]),
            required_exam_count=int(snapshot["required_exam"]),
        )


def _is_qualified(question: Question) -> bool:
    return _has_reference_answer(question.correct_answer_json)
