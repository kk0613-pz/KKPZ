# 测试报告：T-020 确认学习计划功能闭环

**测试时间**：2026-09-01 00:45 (UTC+8)
**Tester Agent ID**：tester (Cursor subagent)

## 结果：PASS

## 外部服务降级声明（强制）

- **阿里云百炼**：`LLM_API_KEY` 状态为 **Key 缺失 / 空**。本轮验收为 **Mock/fallback only**。
- 草案生成在 Key 为空时走本地 fallback 占位按日 scope，**未**发起真实百炼 HTTP 调用。
- **不得宣称**真实百炼拆计划联调通过；真实外部服务未验收。
- SQLite：使用项目运行时库短时联调（端口 `18099`）+ pytest 独立临时库；测试未清空业务库核心表。

## 验收标准逐条验证

| # | 标准 | 结果 | 说明 |
|---|------|------|------|
| 1 | [AC-F005-01] 用户在计划确认页查看按日草案、在允许范围内调整后确认开始，计划生效并可进入出题 | PASS | pytest `test_fallback_draft_adjust_confirm_and_today_gate`：PATCH 合法题量后 `POST /api/study_plans/confirm` → `status=active`，`plan_days` 14 条 `not_started`，`learning_goals.status=confirmed`，`GET /api/study_plans/active` 可读。确认后跳转 `/today` 作为出题入口；`question_status=pending` 且练习不可用属 T-021 范围，不判本 AC FAIL。端口 `18099` 短时联调 `LIVE_SMOKE_OK` 复现。 |
| 2 | [AC-F005-02] 用户将题量调到越界范围并尝试确认时，确认失败，计划仍为待确认 | PASS | 练习 5–20 / 考试 3–10：前端越界禁用并提示「题量超出允许范围，不能确认」；`PATCH` `daily_practice_count=4` → HTTP 400 `VALIDATION_ERROR`；直接 DB 写入越界后 `POST /confirm` → 400，计划仍 `draft`。 |
| 3 | [AC-F005-03] 计划仍为待确认时，用户不能开始当日练习或考试 | PASS | 待确认草案时 `GET /api/plan_days/today`：`plan_status=not_started`，`can_start_practice=false`，`can_start_exam=false`；库内无 `practice_sessions` / `exams` / `checkin_records`。验的是待确认草案，不是已确认未出题。 |
| 4 | [视觉] 计划确认页布局、配色与全部中文文案与 docs/prototypes/index.html 计划确认视图一致 | PASS | 对照 `pagePlan()`：标题「确认学习计划」、左「按日安排」、右「计划天数 / 每日练习题量（5～20）/ 每日考试题量（3～10）」、错误「题量超出允许范围，不能确认」、按钮「确认开始学习」；`grid-2`+双 `card`；全局 `app.css` 色值/字号/圆角/间距与 `design-tokens.md` 一致；页面无 `[Mock]`。 |

## technicalChecks

| # | 检查项 | 结果 | 说明 |
|---|--------|------|------|
| 1 | `python3 -m pytest backend/tests --timeout=120` 通过 | PASS | 独立重跑：`67 passed`（`--timeout=120`），不信任 Developer「67 passed」声明。 |
| 2 | 前端 `/plan` 在 `VITE_USE_MOCK=false` 时请求命中真实 API-F005 | PASS | `api.ts` `REAL_API_READY` 含 `createPlanDraft/getPlanDraft/adjustPlanDraft/confirmPlan/todayStatus`；`studyPlans.ts` / `planDays.ts` 非 Mock 时打 `/study_plans/draft|confirm`、`/plan_days/today`；`VITE_API_BASE_URL=/api` + Vite `proxy['/api']`。 |
| 3 | LLM fallback 标记，不得宣称真实百炼 | PASS | 本报告明确 **Mock/fallback only**；Key 缺失；测试 monkeypatch 禁止空 Key 时创建 httpx。 |
| 4 | 页面不展示 `[Mock]` | PASS | `PlanConfirmPage.vue` / `TodayPage.vue` 无 `[Mock]`。 |
| 5 | API 契约符合 api-contracts.md | PASS | API-F005-01～04 路径/字段/错误文案对齐；草案生成走 PluginRegistry → `generate_study_plan`。 |
| 6 | 样式取值与 design-tokens.md 一致 | PASS | `frontend/src/styles/app.css`：`#0F766E` / `#F4F4F5` / `#18181B` / `#E4E4E7` / 圆角 8px / 最大宽 1120px / Outfit+Inter。 |

## frontendIntegration

- `required=true`：`/plan` + `studyPlans.ts`；四端点 `POST/GET/PATCH /api/study_plans/draft`、`POST /api/study_plans/confirm` 已在当前代码进程（**端口 18099**，因 8099 被旧进程占用）短时联调通过。
- mockExitCriteria：`VITE_USE_MOCK=false` 时 F005 feature 不走 Mock；页面无 `[Mock]`。

## 环境与隔离证据

- pytest 使用 `tmp_path` + `app.dependency_overrides[get_db]`，无对运行时 `engine` 的 `drop_all`。
- 验收后运行时库 `backend/data/study-punch-agent.db` 仍含 14 张业务表（含 `study_plans` / `plan_days`）。
- `vue-tsc --noEmit` exit 0。
- CORS 允许 5199 / 5175。

## 超出范围发现（不影响当前任务判定）

| # | 问题 | 所属模块 | 建议处理方式 |
|---|------|---------|------------|
| 1 | 本机 `127.0.0.1:8099` 已被旧 uvicorn 占用，当前代码绑口失败；联调改用 `18099` | 环境 | 用户门禁前结束旧进程或改端口；不作为本任务 FAIL |
| 2 | 确认后今日练习因未出题不可用 | T-021 | 属 `generate_daily_questions`，不污染 AC-F005-01 |
