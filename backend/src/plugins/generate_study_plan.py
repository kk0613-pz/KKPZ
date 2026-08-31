"""generate_study_plan Plugin。Router → PluginRegistry → Plugin → StudyPlanService。"""

from __future__ import annotations

from typing import Any

from pycore.core import get_logger
from pycore.plugins import BasePlugin, PluginResult
from src.services.study_plan import (
    StudyPlanConflictError,
    StudyPlanNotFoundError,
    StudyPlanService,
    StudyPlanValidationError,
)

logger = get_logger()


class GenerateStudyPlanPlugin(BasePlugin):
    name: str = "generate_study_plan"
    description: str = "将已纳入知识条目按学习目标拆成按日计划草案"
    parameters: dict[str, Any] = {
        "type": "object",
        "properties": {
            "learning_goal_id": {"type": "integer"},
            "learner_id": {"type": "integer"},
        },
        "required": ["learning_goal_id", "learner_id"],
    }

    async def execute(self, **kwargs: Any) -> PluginResult:
        service = kwargs.get("service")
        learner_id = kwargs.get("learner_id")
        learning_goal_id = kwargs.get("learning_goal_id")
        if not isinstance(service, StudyPlanService):
            return self.fail("generate_study_plan 缺少 Service")
        if not isinstance(learner_id, int) or not isinstance(learning_goal_id, int):
            return self.fail("generate_study_plan 参数无效", error_code="VALIDATION_ERROR")
        try:
            result = await service.create_draft(
                learner_id=learner_id,
                learning_goal_id=learning_goal_id,
            )
            logger.info("generate_study_plan 执行完成", plan_id=result.id)
            return self.success(result.model_dump(mode="json"))
        except StudyPlanValidationError as exc:
            return self.fail(str(exc), error_code="VALIDATION_ERROR")
        except StudyPlanConflictError as exc:
            return self.fail(str(exc), error_code="CONFLICT")
        except StudyPlanNotFoundError as exc:
            return self.fail(str(exc), error_code="NOT_FOUND")
