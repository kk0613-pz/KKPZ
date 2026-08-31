# 测试报告：T-015 健康检查、CORS 与认证依赖

**测试时间**：2026-08-31 09:36
**Tester Agent ID**：tester-T-015

## 结果：PASS

## 验收标准逐条验证

| # | 标准 | 结果 | 说明 |
|---|------|------|------|
| 1 | `GET /health` 返回 200 | PASS | 短时 uvicorn（127.0.0.1:8099）实测 HTTP 200，body `{"status":"healthy","version":"1.0.0"}`；pytest `test_health_returns_200` 同步通过 |
| 2 | CORS 中间件已注册，允许 tech-spec §4 中的前端源 | PASS | `APIConfig(cors_origins=settings.cors_origins)` 含 5199/5175 的 localhost 与 127.0.0.1 共 4 项；`app.user_middleware` 含 `CORSMiddleware`；预检与带 Origin 的 GET `/health` 返回 `Access-Control-Allow-Origin` 匹配 |
| 3 | `get_current_learner` 作为路由级 `Depends(...)` 依赖实现，受保护路由无凭证返回 401 | PASS | `deps.py` 中 `Depends(security)` + `Depends(get_db)`；探测路由 `GET /api/_internal/auth_probe` 使用 `Depends(get_current_learner)`；无凭证/无效令牌均 HTTP 401，信封 `{"code":"UNAUTHORIZED","message":"请先登录后查看学习数据","data":null}` 对齐 api-contracts |
| 4 | 认证/权限不要求出现在 `app.user_middleware` | PASS | 仅注册异常处理器 `register_auth_exception_handlers`；中间件名扫描无 Auth；pytest `test_auth_not_in_user_middleware` 通过 |

## 技术检查

| # | 检查项 | 结果 | 说明 |
|---|--------|------|------|
| 1 | pytest backend/tests --timeout=120 | PASS | 项目 `.venv` 独立重跑：26 passed（`--timeout=120`，pytest-timeout 在位） |
| 2 | uvicorn 短时启动 | PASS | `cd backend && PYTHONPATH=..` 启动 `src.main:app` @ 8099，Application startup complete |
| 3 | GET /health 返回 200 | PASS | 见验收标准 #1 |
| 4 | ruff check backend/src backend/tests | PASS | All checks passed |
| 5 | mypy backend/src backend/tests | PASS | Success: no issues found in 17 source files |

## 规范与契约对照

| # | 检查 | 结果 | 说明 |
|---|------|------|------|
| 1 | tech-spec §4 `CORS_ORIGINS` | PASS | 四源齐全：`localhost/127.0.0.1` × `5199/5175` |
| 2 | api-contracts 401 信封 | PASS | `code=UNAUTHORIZED` + 文案「请先登录后查看学习数据」+ `data=null` |
| 3 | 路由级 Depends，非全局 AuthMiddleware | PASS | `get_db` 来自 `src.db.session`；`HTTPBearer(auto_error=False)` 保证缺凭证走 401 而非默认 403 |
| 4 | 标准库 JWT（非 PyJWT） | PASS | `security.py` 使用 hmac/hashlib/json/base64；过期/篡改令牌拒识 |

## 测试隔离

| # | 检查 | 结果 | 说明 |
|---|------|------|------|
| 1 | 测试禁止 drop 运行时库 | PASS | `test_auth.py` 无 `drop_all` / 无导入运行时 `engine` 清表 |
| 2 | pytest 后业务库仍在 | PASS | `backend/data/study-punch-agent.db` 仍含 14 张核心表（含 `learners`） |

## 代码抽检

| 文件 | 结果 |
|------|------|
| `backend/src/core/security.py` | PASS：无硬编码真实密钥；占位密钥仅在测试 |
| `backend/src/api/deps.py` | PASS：路由级依赖 + 统一 401 信封 |
| `backend/src/api/routes/internal.py` | PASS：内部探测路由可接受，未实现 learners/login |
| `backend/src/main.py` | PASS：CORS 经 APIServer；认证仅 exception handler |
| `.sdd/experience.md` | PASS：未泄露真实 Key |

## 边界说明

- 不要求 `POST /api/learners` / login（属 T-016/T-017）；内部 `/api/_internal/auth_probe` 用于 401 验收可接受。
