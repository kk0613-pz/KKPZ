"""学习者资源路由。注册、登录与当前身份，无独立 login 资源。"""

from __future__ import annotations

from typing import Any

from fastapi import Depends
from sqlalchemy.ext.asyncio import AsyncSession

from pycore.api import APIRouter
from src.api.deps import get_current_learner
from src.api.envelope import success_envelope
from src.db.models import Learner
from src.db.session import get_db
from src.models.learner import LearnerCreate, LearnerLogin, LearnerPublic, LearnerSession
from src.repositories.learner import LearnerRepository
from src.services.learner import LearnerService

router = APIRouter(prefix="/api/learners", tags=["learners"])


@router.post("")
async def create_learner(
    payload: LearnerCreate,
    db: AsyncSession = Depends(get_db),  # noqa: B008
) -> dict[str, Any]:
    service = LearnerService(LearnerRepository(db))
    learner = await service.register(payload.username, payload.password)
    public = LearnerPublic.model_validate(learner)
    return success_envelope(public.model_dump(mode="json"))


@router.post("/login")
async def login_learner(
    payload: LearnerLogin,
    db: AsyncSession = Depends(get_db),  # noqa: B008
) -> dict[str, Any]:
    service = LearnerService(LearnerRepository(db))
    learner, access_token, expires_in = await service.login(payload.username, payload.password)
    session = LearnerSession(
        access_token=access_token,
        expires_in=expires_in,
        learner=LearnerPublic.model_validate(learner),
    )
    return success_envelope(session.model_dump(mode="json"))


@router.get("/me")
async def read_current_learner(
    learner: Learner = Depends(get_current_learner),  # noqa: B008
) -> dict[str, Any]:
    public = LearnerPublic.model_validate(learner)
    return success_envelope(public.model_dump(mode="json"))
