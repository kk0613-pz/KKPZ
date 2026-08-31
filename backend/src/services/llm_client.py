"""百炼 OpenAI 兼容 Chat。无 LLM_API_KEY 时不得发起请求。禁止 dashscope SDK。"""

from __future__ import annotations

from typing import Any

import httpx

from pycore.core import get_logger
from src.core.config import get_settings

logger = get_logger()


class LlmUnavailableError(RuntimeError):
    """LLM_API_KEY 未配置，走 fallback，不得调用百炼。"""


class LlmCallError(RuntimeError):
    """百炼 HTTP 调用或解析失败。"""


async def chat_completions(
    messages: list[dict[str, str]],
    *,
    enable_search: bool = False,
) -> str:
    """POST {LLM_BASE_URL}/chat/completions。httpx 必须 trust_env=False。"""
    settings = get_settings()
    if not settings.llm_api_key:
        raise LlmUnavailableError("LLM_API_KEY 未配置")

    url = f"{settings.llm_base_url.rstrip('/')}/chat/completions"
    payload: dict[str, Any] = {
        "model": settings.llm_model,
        "messages": messages,
        "temperature": settings.llm_temperature,
        "max_tokens": settings.llm_max_tokens,
    }
    if enable_search:
        payload["enable_search"] = settings.llm_enable_search

    request_headers = {
        "Authorization": f"Bearer {settings.llm_api_key}",
        "Content-Type": "application/json",
    }
    timeout = float(settings.llm_timeout_seconds)
    try:
        async with httpx.AsyncClient(trust_env=False, timeout=timeout) as client:
            response = await client.post(url, json=payload, headers=request_headers)
    except httpx.HTTPError as exc:
        logger.warning("调用百炼接口失败", error_msg=str(exc))
        raise LlmCallError("调用百炼接口失败") from exc

    if response.status_code >= 400:
        logger.warning("调用百炼接口返回错误状态", status_code=response.status_code)
        raise LlmCallError("调用百炼接口失败")

    try:
        body = response.json()
        content = body["choices"][0]["message"]["content"]
    except (ValueError, KeyError, IndexError, TypeError) as exc:
        logger.warning("解析百炼响应失败", error_msg=str(exc))
        raise LlmCallError("解析百炼响应失败") from exc

    if not isinstance(content, str) or not content.strip():
        raise LlmCallError("解析百炼响应失败")
    logger.info("调用百炼接口成功，返回含 choices 字段")
    return content
