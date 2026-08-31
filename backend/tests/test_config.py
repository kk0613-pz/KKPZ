"""T-013 配置加载单元测试。不读取、不打印真实密钥值。"""

from __future__ import annotations

from collections.abc import Iterator
from pathlib import Path

import pytest
from pydantic import ValidationError

from pycore.core import ConfigManager
from src.core.config import AppSettings, init_config

TECH_SPEC_CONFIG_KEYS = (
    "DATABASE_PATH",
    "UPLOAD_DIR",
    "HOST",
    "PORT",
    "DEBUG",
    "CORS_ORIGINS",
    "SECRET_KEY",
    "JWT_EXPIRE_SECONDS",
    "JWT_ALGORITHM",
    "PASSWORD_MIN_LENGTH",
    "USERNAME_MIN_LENGTH",
    "USERNAME_MAX_LENGTH",
    "JOB_TITLE_MAX_LENGTH",
    "DESIRED_OUTCOME_MAX_LENGTH",
    "BOOK_TITLE_MAX_LENGTH",
    "MAX_DOCUMENTS_PER_GOAL",
    "MAX_BOOK_TITLES_PER_GOAL",
    "DOC_MAX_SIZE_MB",
    "DOC_ALLOWED_EXTENSIONS",
    "EXTRACTED_TEXT_MAX_CHARS",
    "PLAN_DAYS_MIN",
    "PLAN_DAYS_MAX",
    "PLAN_DAYS_DEFAULT",
    "PRACTICE_QUESTIONS_MIN",
    "PRACTICE_QUESTIONS_MAX",
    "PRACTICE_QUESTIONS_DEFAULT",
    "EXAM_QUESTIONS_MIN",
    "EXAM_QUESTIONS_MAX",
    "EXAM_QUESTIONS_DEFAULT",
    "KNOWLEDGE_ITEMS_MIN_CONFIRM",
    "ORGANIZE_MAX_RETRIES",
    "QUESTION_GENERATION_MAX_RETRIES",
    "REPORT_GENERATION_MAX_RETRIES",
    "LLM_BASE_URL",
    "LLM_API_KEY",
    "LLM_MODEL",
    "LLM_TIMEOUT_SECONDS",
    "LLM_MAX_TOKENS",
    "LLM_TEMPERATURE",
    "HTTP_CLIENT_TIMEOUT_SECONDS",
    "SEARCH_TOP_K",
    "LLM_ENABLE_SEARCH",
    "APP_TIMEZONE",
    "BCRYPT_ROUNDS",
    "VITE_API_BASE_URL",
    "VITE_BACKEND_PROXY_TARGET",
    "FRONTEND_PORT_AGENT",
    "FRONTEND_PORT_ACCEPTANCE",
    "BACKEND_PORT_ACCEPTANCE",
)

_BACKEND_DIR = Path(__file__).resolve().parents[1]
_ENV_EXAMPLE = _BACKEND_DIR / ".env.example"
_TEST_SECRET_PLACEHOLDER = "test-only-placeholder-not-a-real-secret"


def _parse_env_keys(path: Path) -> set[str]:
    keys: set[str] = set()
    for raw_line in path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        if line.startswith("export "):
            line = line[len("export ") :].strip()
        key = line.split("=", 1)[0].strip()
        keys.add(key)
    return keys


@pytest.fixture
def restore_runtime_config() -> Iterator[None]:
    yield
    ConfigManager.reset()
    init_config()


def test_env_example_lists_all_tech_spec_keys() -> None:
    assert _ENV_EXAMPLE.is_file()
    example_keys = _parse_env_keys(_ENV_EXAMPLE)
    missing = set(TECH_SPEC_CONFIG_KEYS) - example_keys
    extra_secret_like = {
        key for key in example_keys if key not in TECH_SPEC_CONFIG_KEYS
    }
    assert missing == set()
    assert extra_secret_like == set()
    example_text = _ENV_EXAMPLE.read_text(encoding="utf-8")
    assert "SECRET_KEY" in example_text
    assert "可空/降级" in example_text
    assert "LLM_API_KEY" in example_text


def test_app_settings_exposes_all_tech_spec_keys() -> None:
    field_keys = {name.upper() for name in AppSettings.model_fields}
    assert set(TECH_SPEC_CONFIG_KEYS) == field_keys


def test_secret_key_has_no_default() -> None:
    with pytest.raises(ValidationError):
        AppSettings.model_validate({})


def test_llm_api_key_allows_empty_degraded() -> None:
    field = AppSettings.model_fields["llm_api_key"]
    assert field.default == ""


def test_load_all_keys_from_temp_env(
    tmp_path: Path, restore_runtime_config: None
) -> None:
    env_path = tmp_path / ".env"
    env_path.write_text(
        "\n".join(
            [
                f"SECRET_KEY={_TEST_SECRET_PLACEHOLDER}",
                "DATABASE_PATH=data/study-punch-agent.db",
                "LLM_API_KEY=",
                "LLM_ENABLE_SEARCH=true",
                'DOC_ALLOWED_EXTENSIONS=[".pdf",".docx",".txt"]',
            ]
        )
        + "\n",
        encoding="utf-8",
    )
    ConfigManager.reset()
    settings = init_config(env_path)
    assert isinstance(settings, AppSettings)
    assert settings.secret_key == _TEST_SECRET_PLACEHOLDER
    assert settings.database_path == "data/study-punch-agent.db"
    assert settings.upload_dir == "data/uploads"
    assert settings.host == "127.0.0.1"
    assert settings.port == 8099
    assert settings.debug is True
    assert "http://localhost:5199" in settings.cors_origins
    assert "http://127.0.0.1:5175" in settings.cors_origins
    assert settings.jwt_expire_seconds == 604800
    assert settings.jwt_algorithm == "HS256"
    assert settings.password_min_length == 6
    assert settings.username_min_length == 2
    assert settings.username_max_length == 32
    assert settings.job_title_max_length == 100
    assert settings.desired_outcome_max_length == 500
    assert settings.book_title_max_length == 200
    assert settings.max_documents_per_goal == 5
    assert settings.max_book_titles_per_goal == 5
    assert settings.doc_max_size_mb == 20
    assert settings.doc_allowed_extensions == [".pdf", ".docx", ".txt"]
    assert settings.extracted_text_max_chars == 50000
    assert settings.plan_days_min == 1
    assert settings.plan_days_max == 90
    assert settings.plan_days_default == 14
    assert settings.practice_questions_min == 5
    assert settings.practice_questions_max == 20
    assert settings.practice_questions_default == 8
    assert settings.exam_questions_min == 3
    assert settings.exam_questions_max == 10
    assert settings.exam_questions_default == 5
    assert settings.knowledge_items_min_confirm == 1
    assert settings.organize_max_retries == 3
    assert settings.question_generation_max_retries == 3
    assert settings.report_generation_max_retries == 3
    assert settings.llm_base_url == "https://dashscope.aliyuncs.com/compatible-mode/v1"
    assert settings.llm_api_key == ""
    assert settings.llm_model == "qwen-plus"
    assert settings.llm_timeout_seconds == 120
    assert settings.llm_max_tokens == 4096
    assert settings.llm_temperature == 0.3
    assert settings.http_client_timeout_seconds == 30
    assert settings.search_top_k == 5
    assert settings.llm_enable_search is True
    assert settings.app_timezone == "Asia/Shanghai"
    assert settings.bcrypt_rounds == 12
    assert settings.vite_api_base_url == "/api"
    assert settings.vite_backend_proxy_target == "http://127.0.0.1:8099"
    assert settings.frontend_port_agent == 5199
    assert settings.frontend_port_acceptance == 5175
    assert settings.backend_port_acceptance == 8003


def test_runtime_env_loads_required_fields() -> None:
    settings = init_config()
    assert len(settings.secret_key) > 0
    assert settings.database_path == "data/study-punch-agent.db"
    assert isinstance(settings.llm_api_key, str)
    assert settings.jwt_algorithm == "HS256"
