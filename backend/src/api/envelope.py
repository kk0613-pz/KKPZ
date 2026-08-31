"""把 pycore 响映射到契约信封 {code, message, data}。"""

from __future__ import annotations

from typing import Any

from fastapi import FastAPI, Request, status
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse

from pycore.api.responses import error_response, success_response
from src.services.knowledge_item import (
    KnowledgeConflictError,
    KnowledgeForbiddenError,
    KnowledgeNotFoundError,
    KnowledgeValidationError,
)
from src.services.learner import (
    LOGIN_INVALID_MESSAGE,
    LearnerConflictError,
    LearnerInvalidCredentialsError,
    LearnerValidationError,
)
from src.services.learning_goal import GoalConflictError, GoalValidationError
from src.services.material import (
    MaterialConflictError,
    MaterialNotFoundError,
    MaterialValidationError,
)
from src.services.question_generate import QuestionConflictError, QuestionNotFoundError
from src.services.study_plan import (
    StudyPlanConflictError,
    StudyPlanNotFoundError,
    StudyPlanValidationError,
)

VALIDATION_REGISTER_MESSAGE = "请填写账号和密码"
VALIDATION_DEFAULT_MESSAGE = "参数验证失败"
VALIDATION_GOAL_MESSAGE = "请填写岗位目标"
VALIDATION_BOOK_MESSAGE = "请填写书名"
VALIDATION_DOCUMENT_MESSAGE = "该文件不能用于整理"
LOGIN_PATH = "/api/learners/login"
LEARNING_GOALS_PATH = "/api/learning_goals"
MATERIALS_DOCUMENTS_PATH = "/api/materials/documents"
MATERIALS_BOOKS_PATH = "/api/materials/books"


def success_envelope(data: Any, message: str = "ok") -> dict[str, Any]:
    wrapped = success_response(data=data, message=message)
    return {"code": 200, "message": wrapped.message or "ok", "data": wrapped.data}


def error_envelope(message: str, error_code: str, status_code: int) -> JSONResponse:
    wrapped, http_status = error_response(
        error=message,
        error_code=error_code,
        status_code=status_code,
    )
    return JSONResponse(
        status_code=http_status,
        content={"code": wrapped.error_code, "message": wrapped.error, "data": None},
    )


def register_envelope_exception_handlers(app: FastAPI) -> None:
    """校验与业务冲突 → 契约信封。不是全局认证中间件。"""

    @app.exception_handler(RequestValidationError)
    async def handle_request_validation(
        request: Request, _exc: RequestValidationError
    ) -> JSONResponse:
        path = request.url.path.rstrip("/") or "/"
        if request.method == "POST" and path == LOGIN_PATH:
            return error_envelope(
                LOGIN_INVALID_MESSAGE,
                "UNAUTHORIZED",
                status.HTTP_401_UNAUTHORIZED,
            )
        if request.method == "POST" and path == "/api/learners":
            message = VALIDATION_REGISTER_MESSAGE
        elif request.method == "POST" and path == LEARNING_GOALS_PATH:
            message = VALIDATION_GOAL_MESSAGE
        elif request.method == "POST" and path == MATERIALS_BOOKS_PATH:
            message = VALIDATION_BOOK_MESSAGE
        elif request.method == "POST" and path == MATERIALS_DOCUMENTS_PATH:
            message = VALIDATION_DOCUMENT_MESSAGE
        else:
            message = VALIDATION_DEFAULT_MESSAGE
        return error_envelope(message, "VALIDATION_ERROR", status.HTTP_400_BAD_REQUEST)

    @app.exception_handler(LearnerValidationError)
    async def handle_learner_validation(
        _request: Request, exc: LearnerValidationError
    ) -> JSONResponse:
        return error_envelope(str(exc), "VALIDATION_ERROR", status.HTTP_400_BAD_REQUEST)

    @app.exception_handler(LearnerConflictError)
    async def handle_learner_conflict(
        _request: Request, exc: LearnerConflictError
    ) -> JSONResponse:
        return error_envelope(str(exc), "CONFLICT", status.HTTP_409_CONFLICT)

    @app.exception_handler(LearnerInvalidCredentialsError)
    async def handle_learner_invalid_credentials(
        _request: Request, exc: LearnerInvalidCredentialsError
    ) -> JSONResponse:
        return error_envelope(str(exc), "UNAUTHORIZED", status.HTTP_401_UNAUTHORIZED)

    @app.exception_handler(GoalValidationError)
    async def handle_goal_validation(
        _request: Request, exc: GoalValidationError
    ) -> JSONResponse:
        return error_envelope(str(exc), "VALIDATION_ERROR", status.HTTP_400_BAD_REQUEST)

    @app.exception_handler(GoalConflictError)
    async def handle_goal_conflict(
        _request: Request, exc: GoalConflictError
    ) -> JSONResponse:
        return error_envelope(str(exc), "CONFLICT", status.HTTP_409_CONFLICT)

    @app.exception_handler(MaterialValidationError)
    async def handle_material_validation(
        _request: Request, exc: MaterialValidationError
    ) -> JSONResponse:
        return error_envelope(str(exc), "VALIDATION_ERROR", status.HTTP_400_BAD_REQUEST)

    @app.exception_handler(MaterialConflictError)
    async def handle_material_conflict(
        _request: Request, exc: MaterialConflictError
    ) -> JSONResponse:
        return error_envelope(str(exc), "CONFLICT", status.HTTP_409_CONFLICT)

    @app.exception_handler(MaterialNotFoundError)
    async def handle_material_not_found(
        _request: Request, exc: MaterialNotFoundError
    ) -> JSONResponse:
        return error_envelope(str(exc), "NOT_FOUND", status.HTTP_404_NOT_FOUND)

    @app.exception_handler(KnowledgeValidationError)
    async def handle_knowledge_validation(
        _request: Request, exc: KnowledgeValidationError
    ) -> JSONResponse:
        return error_envelope(str(exc), "VALIDATION_ERROR", status.HTTP_400_BAD_REQUEST)

    @app.exception_handler(KnowledgeConflictError)
    async def handle_knowledge_conflict(
        _request: Request, exc: KnowledgeConflictError
    ) -> JSONResponse:
        return error_envelope(str(exc), "CONFLICT", status.HTTP_409_CONFLICT)

    @app.exception_handler(KnowledgeNotFoundError)
    async def handle_knowledge_not_found(
        _request: Request, exc: KnowledgeNotFoundError
    ) -> JSONResponse:
        return error_envelope(str(exc), "NOT_FOUND", status.HTTP_404_NOT_FOUND)

    @app.exception_handler(KnowledgeForbiddenError)
    async def handle_knowledge_forbidden(
        _request: Request, exc: KnowledgeForbiddenError
    ) -> JSONResponse:
        return error_envelope(str(exc), "FORBIDDEN", status.HTTP_403_FORBIDDEN)

    @app.exception_handler(StudyPlanValidationError)
    async def handle_study_plan_validation(
        _request: Request, exc: StudyPlanValidationError
    ) -> JSONResponse:
        return error_envelope(str(exc), "VALIDATION_ERROR", status.HTTP_400_BAD_REQUEST)

    @app.exception_handler(StudyPlanConflictError)
    async def handle_study_plan_conflict(
        _request: Request, exc: StudyPlanConflictError
    ) -> JSONResponse:
        return error_envelope(str(exc), "CONFLICT", status.HTTP_409_CONFLICT)

    @app.exception_handler(StudyPlanNotFoundError)
    async def handle_study_plan_not_found(
        _request: Request, exc: StudyPlanNotFoundError
    ) -> JSONResponse:
        return error_envelope(str(exc), "NOT_FOUND", status.HTTP_404_NOT_FOUND)

    @app.exception_handler(QuestionConflictError)
    async def handle_question_conflict(
        _request: Request, exc: QuestionConflictError
    ) -> JSONResponse:
        return error_envelope(str(exc), "CONFLICT", status.HTTP_409_CONFLICT)

    @app.exception_handler(QuestionNotFoundError)
    async def handle_question_not_found(
        _request: Request, exc: QuestionNotFoundError
    ) -> JSONResponse:
        return error_envelope(str(exc), "NOT_FOUND", status.HTTP_404_NOT_FOUND)
