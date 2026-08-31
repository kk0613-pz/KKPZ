"""学习者注册与登录服务。"""

from __future__ import annotations

import time

from pycore.core import get_logger
from src.core.config import get_settings
from src.core.security import encode_jwt, hash_password, verify_password
from src.db.models import Learner
from src.repositories.learner import LearnerRepository

logger = get_logger()

REGISTER_VALIDATION_MESSAGE = "请填写账号和密码"
REGISTER_CONFLICT_MESSAGE = "该账号已注册，请直接登录"
LOGIN_INVALID_MESSAGE = "账号或密码不正确"


class LearnerValidationError(ValueError):
    """注册参数不合格。"""


class LearnerConflictError(ValueError):
    """账号已存在。"""


class LearnerInvalidCredentialsError(Exception):
    """账号或密码不正确。"""


class LearnerService:
    def __init__(self, repo: LearnerRepository) -> None:
        self.repo = repo

    async def register(self, username: str, password: str) -> Learner:
        settings = get_settings()
        cleaned = username.strip()
        if (
            not cleaned
            or not password
            or len(cleaned) < settings.username_min_length
            or len(cleaned) > settings.username_max_length
            or len(password) < settings.password_min_length
        ):
            raise LearnerValidationError(REGISTER_VALIDATION_MESSAGE)

        existing = await self.repo.get_by_username(cleaned)
        if existing is not None:
            raise LearnerConflictError(REGISTER_CONFLICT_MESSAGE)

        password_hash = hash_password(password, settings.bcrypt_rounds)
        try:
            learner = await self.repo.create(cleaned, password_hash)
        except ValueError as exc:
            raise LearnerConflictError(REGISTER_CONFLICT_MESSAGE) from exc

        logger.info("学习者注册成功", learner_id=learner.id)
        return learner

    async def login(self, username: str, password: str) -> tuple[Learner, str, int]:
        settings = get_settings()
        cleaned = username.strip()
        if not cleaned or not password:
            raise LearnerInvalidCredentialsError(LOGIN_INVALID_MESSAGE)

        learner = await self.repo.get_by_username(cleaned)
        password_ok = False
        if learner is not None:
            try:
                password_ok = verify_password(password, learner.password_hash)
            except (ValueError, TypeError):
                password_ok = False
        if learner is None or not password_ok:
            logger.warning("学习者登录失败，凭证不正确")
            raise LearnerInvalidCredentialsError(LOGIN_INVALID_MESSAGE)

        expires_in = settings.jwt_expire_seconds
        now = int(time.time())
        access_token = encode_jwt(
            {"sub": str(learner.id), "exp": now + expires_in},
            settings.secret_key,
            settings.jwt_algorithm,
        )
        logger.info("学习者登录成功", learner_id=learner.id)
        return learner, access_token, expires_in
