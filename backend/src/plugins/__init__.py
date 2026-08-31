"""PluginRegistry 单例。注册 organize_knowledge、generate_study_plan、generate_daily_questions。"""

from __future__ import annotations

from pycore.plugins import PluginRegistry
from src.plugins.generate_daily_questions import GenerateDailyQuestionsPlugin
from src.plugins.generate_study_plan import GenerateStudyPlanPlugin
from src.plugins.organize_knowledge import OrganizeKnowledgePlugin

_registry: PluginRegistry | None = None


def get_plugin_registry() -> PluginRegistry:
    global _registry
    if _registry is None:
        registry = PluginRegistry()
        registry.register(OrganizeKnowledgePlugin())
        registry.register(GenerateStudyPlanPlugin())
        registry.register(GenerateDailyQuestionsPlugin())
        _registry = registry
        return _registry
    if not _registry.has("generate_daily_questions"):
        _registry.register(GenerateDailyQuestionsPlugin())
    return _registry
