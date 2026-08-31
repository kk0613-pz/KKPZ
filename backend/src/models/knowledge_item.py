"""知识条目 API 模型。字段对齐 docs/api-contracts.md API-F004-01～API-F004-05。"""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel

from src.models.material import MaterialListItem

KnowledgeSourceType = Literal["document", "book", "industry"]
KnowledgeItemStatus = Literal["pending", "included", "excluded"]
KnowledgeOrganizeStatus = Literal[
    "organizing",
    "partial_failed",
    "industry_failed",
    "all_failed",
    "ready",
]


class KnowledgeOrganizeRequest(BaseModel):
    """开始或重试整理请求。"""

    learning_goal_id: int


class KnowledgeItemRead(BaseModel):
    """知识条目响应。"""

    id: int
    source_type: KnowledgeSourceType
    title: str
    summary: str
    source_note: str | None
    status: KnowledgeItemStatus
    material_id: int | None


class KnowledgeOrganizeResult(BaseModel):
    """整理结果，含资料状态。"""

    status: KnowledgeOrganizeStatus
    materials: list[MaterialListItem]
    items: list[KnowledgeItemRead]
    industry_channel_ok: bool
    message: str | None


class KnowledgeItemList(BaseModel):
    """待确认列表，不含 materials。"""

    status: KnowledgeOrganizeStatus
    industry_channel_ok: bool
    items: list[KnowledgeItemRead]


class KnowledgeItemUpdate(BaseModel):
    """剔除或恢复。"""

    status: Literal["pending", "excluded"]


class KnowledgeConfirmRequest(BaseModel):
    """确认纳入请求。条数下限在 Service 按 config 校验。"""

    learning_goal_id: int
    included_item_ids: list[int]


class KnowledgeConfirmResult(BaseModel):
    """确认纳入结果。"""

    included_count: int
    learning_goal_status: Literal["confirmed"]
    can_generate_plan: bool
