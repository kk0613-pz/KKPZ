"""知识整理与确认服务。API-F004-01～API-F004-05。LLM_API_KEY 为空时走 fallback 占位。"""

from __future__ import annotations

import json
import re
from typing import Any, Literal, cast

from pycore.core import get_logger
from src.core.config import get_settings
from src.db.models import KnowledgeItem, LearningGoal, Material
from src.models.knowledge_item import (
    KnowledgeConfirmResult,
    KnowledgeItemList,
    KnowledgeItemRead,
    KnowledgeItemStatus,
    KnowledgeOrganizeResult,
    KnowledgeOrganizeStatus,
    KnowledgeSourceType,
)
from src.models.material import MaterialListItem
from src.repositories.knowledge_item import KnowledgeItemRepository
from src.repositories.learning_goal import LearningGoalRepository
from src.repositories.material import MaterialRepository
from src.services.document_extract import extract_document_text
from src.services.llm_client import LlmCallError, LlmUnavailableError, chat_completions

logger = get_logger()

NO_MATERIALS_MESSAGE = "请填写岗位目标并上传文档或填写书名"
ORGANIZING_MESSAGE = "正在整理，请稍候"
RETRY_EXHAUSTED_MESSAGE = "重试次数已用尽"
GOAL_NOT_FOUND_MESSAGE = "学习目标不存在"
ITEM_NOT_FOUND_MESSAGE = "知识条目不存在"
ITEM_FORBIDDEN_MESSAGE = "不能操作他人的知识条目"
KEEP_ONE_MESSAGE = "请至少保留一条后再确认"
NO_SOURCE_INDUSTRY_MESSAGE = "无来源的行业知识不能纳入"
NOT_READY_MESSAGE = "请先重试，不能拆计划"
ALL_FAILED_MESSAGE = "整理失败，请重试。尚未完成知识整理。"
BOOK_SOURCE_NOTE = "公开知识摘要，非原文"
INDUSTRY_SOURCE_NOTE = "监管政策检索摘要"
FALLBACK_DOC_TITLE = "贷前调查要覆盖借款人、担保和用途三方面"
FALLBACK_BOOK_SUMMARY = "这本书讲了什么：信用、市场、操作三类风险及管控框架。"
FALLBACK_INDUSTRY_TITLE = "2026 年对公房地产贷款集中度监管仍在收紧"
FALLBACK_INDUSTRY_SUMMARY = "监管政策检索摘要。"

_FALLBACK_SCENARIO: Literal["ready", "all_failed", "industry_failed"] = "ready"


def set_fallback_scenario(scenario: str | None) -> None:
    """测试开关：无 LLM_API_KEY 时的占位场景。不读取进程环境。"""
    global _FALLBACK_SCENARIO
    if scenario is None or scenario == "ready":
        _FALLBACK_SCENARIO = "ready"
        return
    if scenario in {"all_failed", "industry_failed"}:
        _FALLBACK_SCENARIO = cast(Literal["all_failed", "industry_failed"], scenario)
        return
    _FALLBACK_SCENARIO = "ready"


def get_fallback_scenario() -> Literal["ready", "all_failed", "industry_failed"]:
    return _FALLBACK_SCENARIO


class KnowledgeValidationError(ValueError):
    """确认条数不足、无资料、无来源行业条目。"""


class KnowledgeConflictError(ValueError):
    """正在整理、整理未完成、重试次数用尽。"""


class KnowledgeNotFoundError(Exception):
    """目标或条目不存在。"""


class KnowledgeForbiddenError(Exception):
    """非本人知识条目。"""


class KnowledgeOrganizeService:
    def __init__(
        self,
        item_repo: KnowledgeItemRepository,
        material_repo: MaterialRepository,
        goal_repo: LearningGoalRepository,
    ) -> None:
        self.item_repo = item_repo
        self.material_repo = material_repo
        self.goal_repo = goal_repo

    async def organize(
        self, *, learner_id: int, learning_goal_id: int, is_retry: bool = False
    ) -> KnowledgeOrganizeResult:
        goal = await self._require_own_goal(learner_id, learning_goal_id)
        materials = await self.material_repo.list_by_goal(goal.id)
        if not materials:
            raise KnowledgeValidationError(NO_MATERIALS_MESSAGE)
        if any(row.status == "organizing" for row in materials):
            raise KnowledgeConflictError(ORGANIZING_MESSAGE)

        settings = get_settings()
        if is_retry:
            if goal.organize_retry_count >= settings.organize_max_retries:
                raise KnowledgeConflictError(RETRY_EXHAUSTED_MESSAGE)
            await self.goal_repo.increment_organize_retry(goal)

        already_done = all(row.status in {"organized", "failed"} for row in materials)
        if already_done and not is_retry:
            return await self._snapshot(goal.id, include_materials=True)

        await self.item_repo.delete_non_included_for_goal(goal.id)
        for row in materials:
            await self.material_repo.set_status(row, "organizing")

        use_fallback = not bool(settings.llm_api_key)
        try:
            if use_fallback:
                logger.info("知识整理走 fallback 占位，未调用 LLM")
                await self._run_fallback(goal, materials)
            else:
                await self._run_llm(goal, materials)
        except Exception:
            for row in materials:
                if row.status == "organizing":
                    await self.material_repo.set_status(row, "failed")
            logger.warning("知识整理过程异常，资料已标失败")
            raise

        return await self._snapshot(goal.id, include_materials=True)

    async def list_items(self, *, learner_id: int, learning_goal_id: int) -> KnowledgeItemList:
        await self._require_own_goal(learner_id, learning_goal_id)
        snapshot = await self._snapshot(learning_goal_id, include_materials=False)
        return KnowledgeItemList(
            status=snapshot.status,
            industry_channel_ok=snapshot.industry_channel_ok,
            items=snapshot.items,
        )

    async def patch_item(
        self, *, learner_id: int, item_id: int, status: Literal["pending", "excluded"]
    ) -> KnowledgeItemRead:
        item = await self.item_repo.get_by_id(item_id)
        if item is None:
            raise KnowledgeNotFoundError(ITEM_NOT_FOUND_MESSAGE)
        if item.learner_id != learner_id:
            raise KnowledgeForbiddenError(ITEM_FORBIDDEN_MESSAGE)
        item.status = status
        await self.item_repo.db.flush()
        await self.item_repo.db.refresh(item)
        return _to_item_read(item)

    async def confirm(
        self, *, learner_id: int, learning_goal_id: int, included_item_ids: list[int]
    ) -> KnowledgeConfirmResult:
        goal = await self._require_own_goal(learner_id, learning_goal_id)
        snapshot = await self._snapshot(goal.id, include_materials=True)
        if snapshot.status == "all_failed" or not snapshot.items:
            raise KnowledgeConflictError(NOT_READY_MESSAGE)

        settings = get_settings()
        unique_ids = list(dict.fromkeys(included_item_ids))
        if len(unique_ids) < settings.knowledge_items_min_confirm:
            raise KnowledgeValidationError(KEEP_ONE_MESSAGE)

        owned = await self.item_repo.list_by_goal(goal.id)
        by_id = {row.id: row for row in owned}
        for item_id in unique_ids:
            row = by_id.get(item_id)
            if row is None:
                raise KnowledgeNotFoundError(ITEM_NOT_FOUND_MESSAGE)
            if row.learner_id != learner_id:
                raise KnowledgeForbiddenError(ITEM_FORBIDDEN_MESSAGE)
            if row.source_type == "industry" and not row.source_note:
                raise KnowledgeValidationError(NO_SOURCE_INDUSTRY_MESSAGE)

        included = set(unique_ids)
        for row in owned:
            row.status = "included" if row.id in included else "excluded"
        await self.item_repo.db.flush()
        await self.goal_repo.set_status(goal, "confirmed")
        logger.info("知识条目已确认纳入", included_count=len(unique_ids), goal_id=goal.id)
        return KnowledgeConfirmResult(
            included_count=len(unique_ids),
            learning_goal_status="confirmed",
            can_generate_plan=True,
        )

    async def _require_own_goal(self, learner_id: int, learning_goal_id: int) -> LearningGoal:
        goal = await self.goal_repo.get_by_id(learning_goal_id)
        if goal is None or goal.learner_id != learner_id:
            raise KnowledgeNotFoundError(GOAL_NOT_FOUND_MESSAGE)
        return goal

    async def _run_fallback(self, goal: LearningGoal, materials: list[Material]) -> None:
        scenario = get_fallback_scenario()
        if scenario == "all_failed":
            for row in materials:
                await self.material_repo.set_status(row, "failed")
            return

        any_material_ok = False
        for row in materials:
            ok = await self._finalize_material_fallback(row)
            any_material_ok = any_material_ok or ok

        if not any_material_ok:
            return

        if scenario == "industry_failed":
            return

        await self.item_repo.create(
            learner_id=goal.learner_id,
            learning_goal_id=goal.id,
            material_id=None,
            source_type="industry",
            title=FALLBACK_INDUSTRY_TITLE,
            summary=FALLBACK_INDUSTRY_SUMMARY,
            source_note=INDUSTRY_SOURCE_NOTE,
        )

    async def _finalize_material_fallback(self, material: Material) -> bool:
        if material.material_type == "document":
            text = extract_document_text(material.storage_path, material.filename)
            if text is None:
                await self.material_repo.set_status(material, "failed")
                return False
            await self.material_repo.set_extracted_text(material, text)
            filename = material.filename or "文档"
            await self.item_repo.create(
                learner_id=material.learner_id,
                learning_goal_id=material.learning_goal_id,
                material_id=material.id,
                source_type="document",
                title=FALLBACK_DOC_TITLE,
                summary=f"来自{filename}",
                source_note=None,
            )
            await self.material_repo.set_status(material, "organized")
            return True

        book_title = (material.book_title or "").strip() or "未命名书籍"
        await self.item_repo.create(
            learner_id=material.learner_id,
            learning_goal_id=material.learning_goal_id,
            material_id=material.id,
            source_type="book",
            title=f"《{book_title}》指出信用风险是对公业务的核心风险",
            summary=FALLBACK_BOOK_SUMMARY,
            source_note=BOOK_SOURCE_NOTE,
        )
        await self.material_repo.set_status(material, "organized")
        return True

    async def _run_llm(self, goal: LearningGoal, materials: list[Material]) -> None:
        any_material_ok = False
        for row in materials:
            ok = await self._organize_material_with_llm(goal, row)
            any_material_ok = any_material_ok or ok
        if not any_material_ok:
            return
        industry_ok = await self._organize_industry_with_llm(goal)
        if not industry_ok:
            logger.info("行业通道未成功，仍可用文档与书名确认")

    async def _organize_material_with_llm(self, goal: LearningGoal, material: Material) -> bool:
        if material.material_type == "document":
            text = extract_document_text(material.storage_path, material.filename)
            if text is None:
                await self.material_repo.set_status(material, "failed")
                return False
            await self.material_repo.set_extracted_text(material, text)
            points = await self._llm_points(
                system_prompt="你从学习者本人上传的文档中提取知识要点。只输出 JSON 数组。",
                user_prompt=f"岗位：{goal.job_title}\n文档要点：\n{text}",
                source_type="document",
            )
            if not points:
                await self.material_repo.set_status(material, "failed")
                return False
            for point in points:
                await self.item_repo.create(
                    learner_id=goal.learner_id,
                    learning_goal_id=goal.id,
                    material_id=material.id,
                    source_type="document",
                    title=point["title"],
                    summary=point["summary"],
                    source_note=None,
                )
            await self.material_repo.set_status(material, "organized")
            return True

        book_title = (material.book_title or "").strip()
        points = await self._llm_points(
            system_prompt=(
                "按书名整理公开知识摘要与核心观点，标明非原文，禁止输出全书或大段原文。"
                "只输出 JSON 数组。"
            ),
            user_prompt=f"书名：{book_title}\n岗位：{goal.job_title}",
            source_type="book",
        )
        if not points:
            await self.material_repo.set_status(material, "failed")
            return False
        for point in points:
            await self.item_repo.create(
                learner_id=goal.learner_id,
                learning_goal_id=goal.id,
                material_id=material.id,
                source_type="book",
                title=point["title"],
                summary=point["summary"],
                source_note=BOOK_SOURCE_NOTE,
            )
        await self.material_repo.set_status(material, "organized")
        return True

    async def _organize_industry_with_llm(self, goal: LearningGoal) -> bool:
        settings = get_settings()
        points = await self._llm_points(
            system_prompt=(
                "按岗位检索行业知识。每条必须带来源说明 source_note。"
                "只输出 JSON 数组。"
            ),
            user_prompt=f"岗位：{goal.job_title}\n期望：{goal.desired_outcome}",
            source_type="industry",
            enable_search=True,
        )
        kept = [item for item in points if item.get("source_note")][: settings.search_top_k]
        for point in kept:
            await self.item_repo.create(
                learner_id=goal.learner_id,
                learning_goal_id=goal.id,
                material_id=None,
                source_type="industry",
                title=point["title"],
                summary=point["summary"],
                source_note=str(point["source_note"]),
            )
        return len(kept) > 0

    async def _llm_points(
        self,
        *,
        system_prompt: str,
        user_prompt: str,
        source_type: str,
        enable_search: bool = False,
    ) -> list[dict[str, str]]:
        try:
            content = await chat_completions(
                [
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt},
                ],
                enable_search=enable_search,
            )
        except (LlmCallError, LlmUnavailableError) as exc:
            logger.warning("知识整理 LLM 通道失败", source_type=source_type, error_msg=str(exc))
            return []
        parsed = _parse_points(content)
        result: list[dict[str, str]] = []
        for item in parsed:
            title = str(item.get("title") or "").strip()
            summary = str(item.get("summary") or "").strip()
            if not title or not summary:
                continue
            entry = {"title": title, "summary": summary}
            note = item.get("source_note")
            if isinstance(note, str) and note.strip():
                entry["source_note"] = note.strip()
            result.append(entry)
        return result

    async def _snapshot(self, learning_goal_id: int, *, include_materials: bool) -> KnowledgeOrganizeResult:
        materials = await self.material_repo.list_by_goal(learning_goal_id)
        rows = await self.item_repo.list_by_goal(learning_goal_id)
        items = [_to_item_read(row) for row in rows if _visible_item(row)]
        industry_items = [item for item in items if item.source_type == "industry"]
        failed = [row for row in materials if row.status == "failed"]
        organized = [row for row in materials if row.status == "organized"]
        submitted = [row for row in materials if row.status == "submitted"]
        organizing = [row for row in materials if row.status == "organizing"]

        industry_ok = len(industry_items) > 0
        if not items:
            status: KnowledgeOrganizeStatus = "all_failed"
            industry_ok = False
        elif organizing or submitted:
            status = "organizing"
        elif not industry_ok:
            status = "industry_failed"
        elif failed and organized:
            status = "partial_failed"
        elif failed and not organized:
            status = "all_failed"
            industry_ok = False
        else:
            status = "ready"

        message = ALL_FAILED_MESSAGE if status == "all_failed" else None
        material_dtos = [_to_material_item(row) for row in materials] if include_materials else []
        return KnowledgeOrganizeResult(
            status=status,
            materials=material_dtos,
            items=items,
            industry_channel_ok=industry_ok,
            message=message,
        )


def _visible_item(row: KnowledgeItem) -> bool:
    return not (row.source_type == "industry" and not row.source_note)


def _to_item_read(row: KnowledgeItem) -> KnowledgeItemRead:
    source_type: KnowledgeSourceType = (
        "book"
        if row.source_type == "book"
        else "industry"
        if row.source_type == "industry"
        else "document"
    )
    allowed = {"pending", "included", "excluded"}
    status = cast(
        KnowledgeItemStatus,
        row.status if row.status in allowed else "pending",
    )
    return KnowledgeItemRead(
        id=row.id,
        source_type=source_type,
        title=row.title,
        summary=row.summary,
        source_note=row.source_note,
        status=status,
        material_id=row.material_id,
    )


def _to_material_item(row: Material) -> MaterialListItem:
    material_type: Literal["document", "book"] = (
        "book" if row.material_type == "book" else "document"
    )
    allowed_status = {"submitted", "organizing", "organized", "failed"}
    status = cast(
        Literal["submitted", "organizing", "organized", "failed"],
        row.status if row.status in allowed_status else "submitted",
    )
    return MaterialListItem(
        id=row.id,
        learning_goal_id=row.learning_goal_id,
        material_type=material_type,
        filename=row.filename,
        book_title=row.book_title,
        status=status,
        created_at=row.created_at,
    )


def _parse_points(content: str) -> list[dict[str, Any]]:
    stripped = content.strip()
    fenced = re.search(r"```(?:json)?\s*([\s\S]*?)```", stripped)
    if fenced:
        stripped = fenced.group(1).strip()
    try:
        parsed: Any = json.loads(stripped)
    except json.JSONDecodeError:
        return []
    if isinstance(parsed, dict) and isinstance(parsed.get("items"), list):
        parsed = parsed["items"]
    if not isinstance(parsed, list):
        return []
    return [item for item in parsed if isinstance(item, dict)]
