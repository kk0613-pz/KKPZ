"""学习打卡 Agent 后端入口。基于 pycore.api.APIServer，禁止自行创建 FastAPI()。"""

from pycore.api import APIConfig, APIServer
from pycore.core import Logger, LoggerConfig, LogLevel, get_logger
from src.core.config import get_settings, init_config

Logger.configure(
    LoggerConfig(level=LogLevel.INFO, app_name="study-punch-agent", json_format=False)
)
logger = get_logger()

init_config()
settings = get_settings()

from src.api.deps import register_auth_exception_handlers  # noqa: E402
from src.api.envelope import register_envelope_exception_handlers  # noqa: E402
from src.api.routes import (  # noqa: E402
    internal_router,
    knowledge_items_router,
    learners_router,
    learning_goals_router,
    materials_router,
    plan_days_router,
    study_plans_router,
)
from src.db.session import close_db, init_db  # noqa: E402
from src.plugins import get_plugin_registry  # noqa: E402

server = APIServer(
    APIConfig(
        title="学习打卡 Agent",
        version="1.0.0",
        host=settings.host,
        port=settings.port,
        debug=settings.debug,
        cors_origins=settings.cors_origins,
    )
)
server.on_startup(init_db)
server.on_shutdown(close_db)
server.include_router(internal_router)
server.include_router(learners_router)
server.include_router(learning_goals_router)
server.include_router(materials_router)
server.include_router(study_plans_router)
server.include_router(knowledge_items_router)
server.include_router(plan_days_router)

get_plugin_registry()
logger.info("API 服务已创建", host=settings.host, port=settings.port)

app = server.app
register_auth_exception_handlers(app)
register_envelope_exception_handlers(app)

