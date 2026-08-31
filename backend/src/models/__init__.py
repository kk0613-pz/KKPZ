"""API / 领域 Pydantic 模型。"""

from src.models.knowledge_item import (
    KnowledgeConfirmRequest,
    KnowledgeConfirmResult,
    KnowledgeItemList,
    KnowledgeItemRead,
    KnowledgeItemUpdate,
    KnowledgeOrganizeRequest,
    KnowledgeOrganizeResult,
)
from src.models.learner import LearnerCreate, LearnerLogin, LearnerPublic, LearnerSession
from src.models.learning_goal import LearningGoalCreate, LearningGoalRead, LearningGoalWithMaterials
from src.models.material import (
    BookMaterialCreate,
    BookMaterialRead,
    DocumentMaterialRead,
    MaterialListItem,
)
from src.models.plan_day import QuestionGenerationStatus, TodayPlanDayStatus
from src.models.study_plan import (
    PlanDayPreview,
    StudyPlanActive,
    StudyPlanActiveRead,
    StudyPlanConfirmRequest,
    StudyPlanDraftCreate,
    StudyPlanDraftRead,
    StudyPlanDraftUpdate,
)

__all__ = [
    "BookMaterialCreate",
    "BookMaterialRead",
    "DocumentMaterialRead",
    "KnowledgeConfirmRequest",
    "KnowledgeConfirmResult",
    "KnowledgeItemList",
    "KnowledgeItemRead",
    "KnowledgeItemUpdate",
    "KnowledgeOrganizeRequest",
    "KnowledgeOrganizeResult",
    "LearnerCreate",
    "LearnerLogin",
    "LearnerPublic",
    "LearnerSession",
    "LearningGoalCreate",
    "LearningGoalRead",
    "LearningGoalWithMaterials",
    "MaterialListItem",
    "PlanDayPreview",
    "QuestionGenerationStatus",
    "StudyPlanActive",
    "StudyPlanActiveRead",
    "StudyPlanConfirmRequest",
    "StudyPlanDraftCreate",
    "StudyPlanDraftRead",
    "StudyPlanDraftUpdate",
    "TodayPlanDayStatus",
]
