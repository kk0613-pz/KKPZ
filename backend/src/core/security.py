"""密码哈希与 JWT。密码用 bcrypt（禁止 passlib）；JWT 用标准库 hmac/hashlib/json/base64。"""

from __future__ import annotations

import base64
import hashlib
import hmac
import json
import time
from collections.abc import Mapping
from typing import Any

import bcrypt


class JwtError(Exception):
    """令牌无效、算法不受支持或已过期。"""


def hash_password(plain: str, rounds: int) -> str:
    """用 bcrypt 哈希明文密码。rounds 来自配置 BCRYPT_ROUNDS。"""
    hashed = bcrypt.hashpw(plain.encode("utf-8"), bcrypt.gensalt(rounds=rounds))
    return hashed.decode("utf-8")


def verify_password(plain: str, hashed: str) -> bool:
    """校验明文是否匹配 bcrypt 哈希。"""
    return bcrypt.checkpw(plain.encode("utf-8"), hashed.encode("utf-8"))


def _b64url_encode(raw: bytes) -> str:
    return base64.urlsafe_b64encode(raw).rstrip(b"=").decode("ascii")


def _b64url_decode(value: str) -> bytes:
    padding = "=" * (-len(value) % 4)
    try:
        return base64.urlsafe_b64decode(value + padding)
    except (ValueError, OSError) as exc:
        raise JwtError("invalid token") from exc


def _signing_digest(algorithm: str) -> Any:
    if algorithm == "HS256":
        return hashlib.sha256
    raise JwtError("unsupported algorithm")


def encode_jwt(payload: Mapping[str, object], secret: str, algorithm: str) -> str:
    """用 HMAC 签发 JWT。algorithm 必须与配置 JWT_ALGORITHM 一致。"""
    digest = _signing_digest(algorithm)
    header = {"alg": algorithm, "typ": "JWT"}
    header_segment = _b64url_encode(
        json.dumps(header, separators=(",", ":"), ensure_ascii=True).encode("utf-8")
    )
    payload_segment = _b64url_encode(
        json.dumps(dict(payload), separators=(",", ":"), ensure_ascii=True).encode("utf-8")
    )
    signing_input = f"{header_segment}.{payload_segment}".encode("ascii")
    signature = hmac.new(secret.encode("utf-8"), signing_input, digest).digest()
    return f"{header_segment}.{payload_segment}.{_b64url_encode(signature)}"


def decode_jwt(token: str, secret: str, algorithm: str) -> dict[str, object]:
    """校验签名与 exp，返回 payload。失败抛出 JwtError。"""
    digest = _signing_digest(algorithm)
    parts = token.split(".")
    if len(parts) != 3:
        raise JwtError("invalid token")
    header_segment, payload_segment, signature_segment = parts
    signing_input = f"{header_segment}.{payload_segment}".encode("ascii")
    expected = hmac.new(secret.encode("utf-8"), signing_input, digest).digest()
    actual = _b64url_decode(signature_segment)
    if len(actual) != len(expected) or not hmac.compare_digest(actual, expected):
        raise JwtError("invalid signature")
    try:
        header_obj: object = json.loads(_b64url_decode(header_segment).decode("utf-8"))
        payload_obj: object = json.loads(_b64url_decode(payload_segment).decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise JwtError("invalid token") from exc
    if not isinstance(header_obj, dict) or not isinstance(payload_obj, dict):
        raise JwtError("invalid token")
    if header_obj.get("alg") != algorithm:
        raise JwtError("invalid algorithm")
    exp = payload_obj.get("exp")
    if not isinstance(exp, (int, float)):
        raise JwtError("missing exp")
    if float(exp) < time.time():
        raise JwtError("expired")
    return {str(key): value for key, value in payload_obj.items()}
