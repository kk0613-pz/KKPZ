"""资料 API 模型。字段对齐 docs/api-contracts.md API-F003-02、API-F003-03、API-F003-05。"""

from __future__ import annotations

from datetime import UTC, datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, field_serializer


class BookMaterialCreate(BaseModel):
    """添加书名资料请求。长度约束在 Service 层按 config 校验。"""

    learning_goal_id: int
    book_title: str


class DocumentMaterialRead(BaseModel):
    """文档上传响应。不含 book_title。"""

    model_config = ConfigDict(from_attributes=True)

    id: int
    learning_goal_id: int
    material_type: Literal["document"] = "document"
    filename: str
    status: Literal["submitted", "organizing", "organized", "failed"]
    created_at: datetime

    @field_serializer("created_at")
    def serialize_created_at(self, value: datetime) -> str:
        aware = value.replace(tzinfo=UTC) if value.tzinfo is None else value.astimezone(UTC)
        return aware.replace(microsecond=0).isoformat().replace("+00:00", "Z")


class BookMaterialRead(BaseModel):
    """书名资料响应。filename 恒为 null，含 book_title。"""

    id: int
    learning_goal_id: int
    material_type: Literal["book"] = "book"
    filename: None = None
    book_title: str
    status: Literal["submitted", "organizing", "organized", "failed"]
    created_at: datetime

    @field_serializer("created_at")
    def serialize_created_at(self, value: datetime) -> str:
        aware = value.replace(tzinfo=UTC) if value.tzinfo is None else value.astimezone(UTC)
        return aware.replace(microsecond=0).isoformat().replace("+00:00", "Z")


class MaterialListItem(BaseModel):
    """当前目标资料列表项。文档与书名共用，filename / book_title 可空。"""

    id: int
    learning_goal_id: int
    material_type: Literal["document", "book"]
    filename: str | None
    book_title: str | None
    status: Literal["submitted", "organizing", "organized", "failed"]
    created_at: datetime

    @field_serializer("created_at")
    def serialize_created_at(self, value: datetime) -> str:
        aware = value.replace(tzinfo=UTC) if value.tzinfo is None else value.astimezone(UTC)
        return aware.replace(microsecond=0).isoformat().replace("+00:00", "Z")
