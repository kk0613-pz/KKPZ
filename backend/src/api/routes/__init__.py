"""路由包。汇出探测、学习者、目标/资料、知识条目与学习计划。"""

from src.api.routes.internal import router as internal_router
from src.api.routes.knowledge_items import router as knowledge_items_router
from src.api.routes.learners import router as learners_router
from src.api.routes.learning_goals import router as learning_goals_router
from src.api.routes.materials import router as materials_router
from src.api.routes.plan_days import router as plan_days_router
from src.api.routes.study_plans import router as study_plans_router

__all__ = [
    "internal_router",
    "knowledge_items_router",
    "learners_router",
    "learning_goals_router",
    "materials_router",
    "plan_days_router",
    "study_plans_router",
]
