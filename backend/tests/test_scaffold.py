"""T-012 后端脚手架冒烟测试。"""

from src.core.config import AppSettings, init_config
from src.main import app, server


def test_app_comes_from_apiserver() -> None:
    assert app is server.app
    assert app.title == "学习打卡 Agent"


def test_settings_load_from_env_file() -> None:
    settings = init_config()
    assert isinstance(settings, AppSettings)
    assert len(settings.secret_key) > 0
    assert settings.host
    assert settings.port > 0
    assert settings.cors_origins
