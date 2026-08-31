"""organize_knowledge Plugin。Router → PluginRegistry → Plugin → KnowledgeOrganizeService。"""

from __future__ import annotations

from typing import Any

from pycore.core import get_logger
from pycore.plugins import BasePlugin, PluginResult
from src.services.knowledge_item import (
    KnowledgeConflictError,
    KnowledgeNotFoundError,
    KnowledgeOrganizeService,
    KnowledgeValidationError,
)

logger = get_logger()


class OrganizeKnowledgePlugin(BasePlugin):
    name: str = "organize_knowledge"
    description: str = "从已提取文档与书名生成待确认知识条目，并按岗位补充行业知识"
    parameters: dict[str, Any] = {
        "type": "object",
        "properties": {
            "learning_goal_id": {"type": "integer"},
            "learner_id": {"type": "integer"},
            "is_retry": {"type": "boolean"},
        },
        "required": ["learning_goal_id", "learner_id"],
    }

    async def execute(self, **kwargs: Any) -> PluginResult:
        service = kwargs.get("service")
        learner_id = kwargs.get("learner_id")
        learning_goal_id = kwargs.get("learning_goal_id")
        is_retry = bool(kwargs.get("is_retry", False))
        if not isinstance(service, KnowledgeOrganizeService):
            return self.fail("organize_knowledge 缺少 Service")
        if not isinstance(learner_id, int) or not isinstance(learning_goal_id, int):
            return self.fail("organize_knowledge 参数无效", error_code="VALIDATION_ERROR")
        try:
            result = await service.organize(
                learner_id=learner_id,
                learning_goal_id=learning_goal_id,
                is_retry=is_retry,
            )
            logger.info("organize_knowledge 执行完成", status=result.status)
            return self.success(result.model_dump(mode="json"))
        except KnowledgeValidationError as exc:
            return self.fail(str(exc), error_code="VALIDATION_ERROR")
        except KnowledgeConflictError as exc:
            return self.fail(str(exc), error_code="CONFLICT")
        except KnowledgeNotFoundError as exc:
            return self.fail(str(exc), error_code="NOT_FOUND")
