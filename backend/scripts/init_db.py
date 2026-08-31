"""按 docs/data-model.md 创建全部业务表。

真实运行（必须）：

    cd backend && PYTHONPATH=.. python scripts/init_db.py

PYTHONPATH=.. 只把项目根加入 path（pycore），本脚本再把 backend/ 插入
sys.path，以便 `from src.*` 导入。数据和 .env 相对 backend/ 解析。
"""

from __future__ import annotations

import asyncio
import sys
from pathlib import Path

_BACKEND_DIR = Path(__file__).resolve().parents[1]
_PROJECT_ROOT = _BACKEND_DIR.parent

if str(_BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(_BACKEND_DIR))
if str(_PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(_PROJECT_ROOT))

from src.core.config import get_settings, init_config  # noqa: E402
from src.db.session import init_db, resolve_database_path  # noqa: E402


async def main() -> None:
    init_config()
    settings = get_settings()
    db_path = resolve_database_path(settings.database_path)
    await init_db()
    print(f"数据库已初始化: {db_path}")  # noqa: T201


if __name__ == "__main__":
    asyncio.run(main())
