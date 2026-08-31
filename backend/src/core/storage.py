"""上传目录解析。相对路径相对 backend/ 解析为绝对路径并创建目录。"""

from __future__ import annotations

from pathlib import Path

from src.core.config import get_settings

_BACKEND_DIR = Path(__file__).resolve().parents[2]


def resolve_upload_dir(upload_dir: str | None = None) -> Path:
    """将 UPLOAD_DIR 解析为绝对路径，并确保目录存在。"""
    raw = upload_dir if upload_dir is not None else get_settings().upload_dir
    path = Path(raw)
    if not path.is_absolute():
        path = _BACKEND_DIR / path
    resolved = path.resolve()
    resolved.mkdir(parents=True, exist_ok=True)
    return resolved
