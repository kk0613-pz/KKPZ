"""T-015 健康检查、CORS 与路由级认证依赖。不清空运行时业务库。"""

from __future__ import annotations

import time

from fastapi.testclient import TestClient
from starlette.middleware.cors import CORSMiddleware

from src.api.deps import UNAUTHORIZED_MESSAGE, get_current_learner
from src.core.config import get_settings
from src.core.security import JwtError, decode_jwt, encode_jwt
from src.main import app, server

EXPECTED_CORS_ORIGINS = {
    "http://localhost:5199",
    "http://127.0.0.1:5199",
    "http://localhost:5175",
    "http://127.0.0.1:5175",
}

_PROBE_PATH = "/api/_internal/auth_probe"
_TEST_SECRET = "test-only-placeholder-not-a-real-secret"


def _unauthorized_body(payload: object) -> None:
    assert payload == {
        "code": "UNAUTHORIZED",
        "message": UNAUTHORIZED_MESSAGE,
        "data": None,
    }


def test_app_comes_from_apiserver() -> None:
    assert app is server.app


def test_health_returns_200() -> None:
    with TestClient(app) as client:
        response = client.get("/health")
    assert response.status_code == 200


def test_cors_middleware_allows_tech_spec_origins() -> None:
    cors_entries = [item for item in app.user_middleware if item.cls is CORSMiddleware]
    assert len(cors_entries) == 1
    raw_origins = cors_entries[0].kwargs["allow_origins"]
    assert isinstance(raw_origins, list)
    origins = {str(origin) for origin in raw_origins}
    assert origins >= EXPECTED_CORS_ORIGINS
    settings = get_settings()
    assert set(settings.cors_origins) >= EXPECTED_CORS_ORIGINS


def test_auth_not_in_user_middleware() -> None:
    names: list[str] = []
    for item in app.user_middleware:
        cls = item.cls
        name = getattr(cls, "__name__", "")
        names.append(name if isinstance(name, str) else type(cls).__name__)
    assert not any("auth" in name.lower() for name in names)


def test_cors_preflight_allows_frontend_origins() -> None:
    with TestClient(app) as client:
        for origin in sorted(EXPECTED_CORS_ORIGINS):
            response = client.options(
                "/health",
                headers={
                    "Origin": origin,
                    "Access-Control-Request-Method": "GET",
                },
            )
            assert response.status_code in {200, 204}
            assert response.headers.get("access-control-allow-origin") == origin


def _iter_api_routes() -> list[object]:
    found: list[object] = []
    pending: list[object] = list(app.routes)
    while pending:
        item = pending.pop()
        if getattr(item, "path", None):
            found.append(item)
        nested = getattr(item, "original_router", None)
        nested_routes = getattr(nested, "routes", None) if nested is not None else None
        if nested_routes is not None:
            pending.extend(list(nested_routes))
    return found


def test_probe_route_uses_get_current_learner() -> None:
    route = next(item for item in _iter_api_routes() if getattr(item, "path", "") == _PROBE_PATH)
    dependant = getattr(route, "dependant", None)
    assert dependant is not None
    calls = [
        dep.call.__name__
        for dep in dependant.dependencies
        if getattr(dep, "call", None) is not None
    ]
    assert "get_current_learner" in calls
    assert get_current_learner.__name__ == "get_current_learner"


def test_protected_route_without_credentials_returns_401() -> None:
    with TestClient(app) as client:
        response = client.get(_PROBE_PATH)
    assert response.status_code == 401
    _unauthorized_body(response.json())


def test_protected_route_invalid_token_returns_401() -> None:
    with TestClient(app) as client:
        response = client.get(
            _PROBE_PATH,
            headers={"Authorization": "Bearer not-a-valid-token"},
        )
    assert response.status_code == 401
    _unauthorized_body(response.json())


def test_protected_route_expired_token_returns_401() -> None:
    settings = get_settings()
    token = encode_jwt(
        {"sub": "1", "exp": int(time.time()) - 30},
        settings.secret_key,
        settings.jwt_algorithm,
    )
    with TestClient(app) as client:
        response = client.get(
            _PROBE_PATH,
            headers={"Authorization": f"Bearer {token}"},
        )
    assert response.status_code == 401
    _unauthorized_body(response.json())


def test_jwt_roundtrip_with_placeholder_secret() -> None:
    token = encode_jwt(
        {"sub": "42", "exp": int(time.time()) + 60},
        _TEST_SECRET,
        "HS256",
    )
    payload = decode_jwt(token, _TEST_SECRET, "HS256")
    assert payload["sub"] == "42"


def test_jwt_rejects_tampered_payload() -> None:
    token = encode_jwt(
        {"sub": "42", "exp": int(time.time()) + 60},
        _TEST_SECRET,
        "HS256",
    )
    header, _payload, signature = token.split(".")
    tampered = encode_jwt(
        {"sub": "99", "exp": int(time.time()) + 60},
        "other-placeholder-not-a-real-secret",
        "HS256",
    )
    _, other_payload, _ = tampered.split(".")
    with_bad_sig = f"{header}.{other_payload}.{signature}"
    try:
        decode_jwt(with_bad_sig, _TEST_SECRET, "HS256")
        raised = False
    except JwtError:
        raised = True
    assert raised
