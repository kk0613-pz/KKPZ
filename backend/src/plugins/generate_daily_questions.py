"""generate_daily_questions Plugin。Router → PluginRegistry → Plugin → QuestionGenerateService。"""

from __future__ import annotations

from typing import Any

from pycore.core import get_logger
from pycore.plugins import BasePlugin, PluginResult
from src.services.question_generate import (
    QuestionConflictError,
    QuestionGenerateService,
    QuestionNotFoundError,
)

logger = get_logger()


class GenerateDailyQuestionsPlugin(BasePlugin):
    name: str = "generate_daily_questions"
    description: str = "为计划日生成知识点、练习题与考试题（客观题，含参考答案与解释）"
    parameters: dict[str, Any] = {
        "type": "object",
        "properties": {
            "learner_id": {"type": "integer"},
            "is_retry": {"type": "boolean"},
        },
        "required": ["learner_id"],
    }

    async def execute(self, **kwargs: Any) -> PluginResult:
        service = kwargs.get("service")
        learner_id = kwargs.get("learner_id")
        is_retry = bool(kwargs.get("is_retry", False))
        if not isinstance(service, QuestionGenerateService):
            return self.fail("generate_daily_questions 缺少 Service")
        if not isinstance(learner_id, int):
            return self.fail("generate_daily_questions 参数无效", error_code="VALIDATION_ERROR")
        try:
            result = await service.generate_today(learner_id, is_retry=is_retry)
            logger.info(
                "generate_daily_questions 执行完成",
                status=result.status,
                practice_ready_count=result.practice_ready_count,
            )
            return self.success(result.model_dump(mode="json"))
        except QuestionConflictError as exc:
            return self.fail(str(exc), error_code="CONFLICT")
        except QuestionNotFoundError as exc:
            return self.fail(str(exc), error_code="NOT_FOUND")
