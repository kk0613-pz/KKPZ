"""内部探测路由。仅用于认证依赖验收，不实现 learners 登录/注册业务 API。"""

from __future__ import annotations

from fastapi import Depends

from pycore.api import APIRouter
from src.api.deps import get_current_learner
from src.db.models import Learner

router = APIRouter(prefix="/api/_internal", tags=["internal"])


@router.get("/auth_probe")
async def auth_probe(
    learner: Learner = Depends(get_current_learner),  # noqa: B008
) -> dict[str, object]:
    return {"code": 200, "message": "ok", "data": {"id": learner.id}}
