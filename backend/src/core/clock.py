"""业务自然日。按 APP_TIMEZONE 切分，默认 Asia/Shanghai。"""

from __future__ import annotations

from datetime import date, datetime, timedelta, timezone
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from src.core.config import get_settings


def app_zoneinfo() -> ZoneInfo | timezone:
    settings = get_settings()
    try:
        return ZoneInfo(settings.app_timezone)
    except ZoneInfoNotFoundError:
        return timezone(timedelta(hours=8))


def today_in_app_timezone() -> date:
    return datetime.now(app_zoneinfo()).date()
