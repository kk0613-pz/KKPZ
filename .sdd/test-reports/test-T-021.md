# 测试报告：T-021 生成每日题目功能闭环

**测试时间**：2026-09-01 01:20 (UTC+8)
**Tester Agent ID**：tester (Cursor subagent)

## 结果：PASS

## 外部服务降级声明（强制）

- **阿里云百炼**：`LLM_API_KEY` 状态为 **Key 缺失 / 空**。本轮验收为 **Mock/fallback only**。
- 出题在 Key 为空时走本地 fallback 占位题目（`QuestionGenerateService._run_fallback`），pytest 中 monkeypatch 禁止空 Key 时创建 httpx 客户端。
- **不得宣称**真实百炼出题联调通过；真实外部服务未验收。
- SQLite：pytest 使用 `tmp_path` 独立测试库 + `dependency_overrides[get_db]`；短时联调使用运行时库（冷门端口 `18121`，因 `8099` 被旧进程占用）。测试未清空业务库核心表。

## 验收标准逐条验证

| # | 标准 | 结果 | 说明 |
|---|------|------|------|
| 1 | [AC-F006-01] 用户在今日任务页看到题目就绪后，可以开始当日练习 | PASS | pytest `test_fallback_generate_ready_and_today_can_practice`：`POST generate` → `status=ready`（练习 8 / 考试 5），`GET /today` `can_start_practice=true`。前端 `TodayPage` ready 态主按钮「开始今日练习」跳转 `/today/practice`（练习作答属 T-022，不验）。端口 `18121` 短时联调 `LIVE_F006_SMOKE_PASS` 复现。 |
| 2 | [AC-F006-02] 系统不向用户出示没有参考答案的题目；不足题量时该日仍未就绪 | PASS | `test_no_answer_questions_not_shown_day_not_ready`：fallback `no_answer` → 库内 0 题、`status=failed`、`can_start_practice=false`。`test_insufficient_questions_keep_day_unready`：不足题量 → `failed` 且 `practice_ready_count < required`。`_persist_qualified` 过滤无参考答案题。 |
| 3 | [AC-F006-03] 出题失败时用户在今日任务页看到可重试提示，不能开始练习 | PASS | `test_generate_failed_retry_then_ready`：failed 时 `can_start_practice=false`、`can_retry_questions=true`；`POST retry` 后 ready。前端 genfail 文案「题目还没准备好，请重试。今日尚未打卡。」按钮「重试出题」。 |
| 4 | [视觉] 今日任务页布局、配色与全部中文文案与 docs/prototypes/index.html 今日任务视图一致 | PASS | 对照 `pageToday`：empty/ready/loading/genfail 等标题与按钮文案逐字一致；考试入口仅 ready/examoff（及 draft）展示且禁用；`app.css` 色值/字号/圆角/间距与 `design-tokens.md` 一致；页面无 `[Mock]`。 |

## technicalChecks

| # | 检查项 | 结果 | 说明 |
|---|--------|------|------|
| 1 | `python3 -m pytest backend/tests --timeout=120` 通过 | PASS | 独立重跑：`76 passed`（`--timeout=120`），不信任 Developer「76 passed」声明。 |
| 2 | 前端 `/today` 在 `VITE_USE_MOCK=false` 时请求命中真实 API-F006 | PASS | `api.ts` `REAL_API_READY` 含 `todayStatus` / `generateQuestions` / `retryQuestions`；`planDays.ts` 非 Mock 时打 `/plan_days/today`、`/plan_days/today/generate_questions`、`/retry`；`VITE_API_BASE_URL=/api` + Vite `proxy['/api']`。 |
| 3 | LLM fallback 标记，不得宣称真实百炼 | PASS | 本报告明确 **Mock/fallback only**；Key 缺失；真实百炼未验收。 |
| 4 | 页面不展示 `[Mock]` | PASS | `TodayPage.vue` 无 `[Mock]`。 |
| 5 | API 契约符合 api-contracts.md | PASS | API-F006-01～03 路径/字段/错误文案对齐；出题走 PluginRegistry → `generate_daily_questions`。 |
| 6 | 样式取值与 design-tokens.md 一致 | PASS | `frontend/src/styles/app.css`：`#0F766E` / `#F4F4F5` / `#18181B` / `#E4E4E7` / 圆角 8px / 最大宽 1120px / Outfit+Inter。 |

## frontendIntegration

- `required=true`：`/today` + `planDays.ts`；三端点 `GET /api/plan_days/today`、`POST .../generate_questions`、`POST .../retry` 已在当前代码进程（**端口 18121**，因 8099 被旧进程占用）短时联调通过（fallback ready）。
- mockExitCriteria：`VITE_USE_MOCK=false` 时 F006 feature 不走 Mock；页面无 `[Mock]`。

## 环境与隔离证据

- pytest 使用临时库 `t021-questions.db`，未对运行时 `engine` / `async_session_maker` 执行 `drop_all`。
- 业务库 `backend/data/study-punch-agent.db` 验收后核心表仍在（learners / plan_days / questions / knowledge_points / study_plans 等）。
- `llm_client` 使用 `httpx.AsyncClient(trust_env=False)`。
- 未写入/打印真实 Key。

## 边界说明

- 不要求练习作答 API（T-022）。「开始今日练习」仅验证可跳转 `/today/practice`。
- 真实百炼 HTTP 出题路径未验收（Key 缺失，强制降级）。
