"""应用配置。基于 pycore.core.ConfigManager 扩展，从 backend/.env 读取。"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from pydantic import Field

from pycore.core import BaseSettings, ConfigLoader, ConfigManager
from pycore.core.exceptions import ConfigurationError

_BACKEND_DIR = Path(__file__).resolve().parents[2]
_ENV_PATH = _BACKEND_DIR / ".env"


class DotEnvConfigLoader(ConfigLoader):
    """读取 .env 文件；不写入、不读取进程环境变量。"""

    def supports(self, path: Path) -> bool:
        return path.name == ".env" or path.suffix.lower() == ".env"

    def load(self, path: Path) -> dict[str, Any]:
        if not path.is_file():
            raise ConfigurationError(
                f"配置文件不存在: {path}",
                config_path=str(path),
            )
        result: dict[str, Any] = {}
        try:
            text = path.read_text(encoding="utf-8")
        except OSError as exc:
            raise ConfigurationError(
                f"无法读取配置文件: {exc}",
                config_path=str(path),
            ) from exc
        for raw_line in text.splitlines():
            line = raw_line.strip()
            if not line or line.startswith("#"):
                continue
            if line.startswith("export "):
                line = line[len("export ") :].strip()
            if "=" not in line:
                continue
            key, value = line.split("=", 1)
            key = key.strip()
            value = value.strip()
            if len(value) >= 2 and value[0] == value[-1] and value[0] in {"'", '"'}:
                value = value[1:-1]
            result[key.lower()] = _coerce_value(value)
        return result


def _coerce_value(raw: str) -> Any:
    if raw == "":
        return raw
    try:
        return json.loads(raw)
    except json.JSONDecodeError:
        return raw


class AppSettings(BaseSettings):
    """应用设置。键名对齐 tech-spec §4；SECRET_KEY 无默认，必须从 backend/.env 读取。"""

    database_path: str = "data/study-punch-agent.db"
    upload_dir: str = "data/uploads"
    host: str = "127.0.0.1"
    port: int = 8099
    debug: bool = True
    cors_origins: list[str] = Field(
        default_factory=lambda: [
            "http://localhost:5199",
            "http://127.0.0.1:5199",
            "http://localhost:5175",
            "http://127.0.0.1:5175",
        ]
    )
    secret_key: str
    jwt_expire_seconds: int = 604800
    jwt_algorithm: str = "HS256"
    password_min_length: int = 6
    username_min_length: int = 2
    username_max_length: int = 32
    job_title_max_length: int = 100
    desired_outcome_max_length: int = 500
    book_title_max_length: int = 200
    max_documents_per_goal: int = 5
    max_book_titles_per_goal: int = 5
    doc_max_size_mb: int = 20
    doc_allowed_extensions: list[str] = Field(
        default_factory=lambda: [".pdf", ".docx", ".txt"]
    )
    extracted_text_max_chars: int = 50000
    plan_days_min: int = 1
    plan_days_max: int = 90
    plan_days_default: int = 14
    practice_questions_min: int = 5
    practice_questions_max: int = 20
    practice_questions_default: int = 8
    exam_questions_min: int = 3
    exam_questions_max: int = 10
    exam_questions_default: int = 5
    knowledge_items_min_confirm: int = 1
    organize_max_retries: int = 3
    question_generation_max_retries: int = 3
    report_generation_max_retries: int = 3
    llm_base_url: str = "https://dashscope.aliyuncs.com/compatible-mode/v1"
    llm_api_key: str = ""
    llm_model: str = "qwen-plus"
    llm_timeout_seconds: int = 120
    llm_max_tokens: int = 4096
    llm_temperature: float = 0.3
    http_client_timeout_seconds: int = 30
    search_top_k: int = 5
    llm_enable_search: bool = True
    app_timezone: str = "Asia/Shanghai"
    bcrypt_rounds: int = 12
    vite_api_base_url: str = "/api"
    vite_backend_proxy_target: str = "http://127.0.0.1:8099"
    frontend_port_agent: int = 5199
    frontend_port_acceptance: int = 5175
    backend_port_acceptance: int = 8003


def _ensure_dotenv_loader(manager: ConfigManager[AppSettings]) -> None:
    loaders = getattr(manager, "_loaders", [])
    if not any(isinstance(item, DotEnvConfigLoader) for item in loaders):
        manager.register_loader(DotEnvConfigLoader())


def init_config(config_path: str | Path | None = None) -> AppSettings:
    """从 backend/.env 加载配置。禁止用进程环境覆盖文件。"""
    env_path = Path(config_path) if config_path is not None else _ENV_PATH
    if not env_path.is_file():
        raise ConfigurationError(
            f"配置文件不存在: {env_path}",
            config_path=str(env_path),
        )
    manager: ConfigManager[AppSettings] = ConfigManager()
    _ensure_dotenv_loader(manager)
    manager.load(AppSettings, env_path, use_env=False)
    return manager.settings


def get_settings() -> AppSettings:
    """返回已加载的应用设置。"""
    return ConfigManager[AppSettings]().settings
