# 测试报告：T-012 后端脚手架与 pycore 集成

**测试时间**：2026-08-31 08:43
**Tester Agent ID**：tester（Cursor subagent）

## 结果：PASS

## 验收标准逐条验证

| # | 标准 | 结果 | 说明 |
|---|------|------|------|
| 1 | `backend/src/main.py` 使用 `pycore.api.APIServer`，未自行重写 FastAPI 实例 | PASS | `main.py` 通过 `APIServer(APIConfig(...))` 创建服务，`app = server.app`；源码无 `FastAPI()` 实例化（仅 docstring 提及禁止） |
| 2 | `backend/src/core/config.py` 基于 `pycore.core.ConfigManager`，敏感配置从 `backend/.env` 读取，无硬编码密钥 | PASS | 使用 `ConfigManager` + `DotEnvConfigLoader`，`load(..., use_env=False)`；`secret_key` 无默认值；代码与 `.sdd` 可读文件未发现硬编码密钥；`backend/.env` 字段存在性确认（SECRET_KEY/HOST/PORT 为 True），值未写入本报告 |
| 3 | `backend/src/api/deps.py` 基于 pycore 模板扩展 | PASS | 对照 `pycore/api/deps.py`：保留 `HTTPBearer` + `get_current_user` 骨架；脚手架阶段正确未导入 `pycore.integrations.db.session.get_db`（DB 属后续任务） |
| 4 | 项目根 `pyproject.toml` 已配置 ruff、mypy、pytest；`pycore/` 未被纳入业务代码质量门禁范围 | PASS | 含 `[tool.ruff]` / `[tool.mypy]` / `[tool.pytest.ini_options]`；`extend-exclude`/`exclude` 含 `pycore`；门禁命令仅覆盖 `backend/src` 与 `backend/tests` |

## technicalChecks 验证

| # | 检查 | 结果 | 说明 |
|---|------|------|------|
| 1 | `python3 -m ruff check backend/src backend/tests` | PASS | 项目 `.venv` 执行，exit 0，All checks passed |
| 2 | `python3 -m mypy backend/src backend/tests` | PASS | Success: no issues found in 9 source files |
| 3 | `cd backend && PYTHONPATH=.. python3 -m uvicorn src.main:app --host 127.0.0.1 --port 8099` 短时启动 | PASS | 启动成功；`GET /health` → 200（pycore APIServer 内置）；验证后已关闭进程 |
| 4 | 不硬编码 SECRET_KEY 或 LLM_API_KEY | PASS | `backend/src` / `backend/tests` / `.sdd` 可读产物未发现硬编码；密钥仅存在于 `backend/.env` |
| 5 | pytest（补充） | PASS | `python -m pytest backend/tests --timeout=120`：2 passed；`pytest-timeout` 已就绪 |

## Developer 产物存在性

全部存在：`pyproject.toml`、`.gitignore`、`backend/requirements.txt`、`backend/.env`、`backend/src/**`、`backend/tests/**`、`.sdd/experience.md`、`.venv/`。

## 边界与降级说明

- `type=backend`，`frontendIntegration.required=false`：未做前端联调。
- 未要求业务 API、DB 表（T-014）、全量 config 键（T-013）、`get_current_learner`（T-015）。
- 本任务不涉及百炼；未宣称真实 LLM 联调。
- 质量门禁未纳入 `pycore/`；pycore 内 Pydantic deprecation warnings 记为框架侧现象，不影响本任务判定。

## 如果 FAIL，详情如下

无。
