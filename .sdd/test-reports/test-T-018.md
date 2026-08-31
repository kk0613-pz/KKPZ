# 测试报告：T-018 建立学习目标与资料功能闭环

**测试时间**：2026-08-31 23:10 (UTC+8)
**Tester Agent ID**：tester (Cursor Grok 4.5)

## 结果：PASS

## 验收标准逐条验证

| # | 标准 | 结果 | 说明 |
|---|------|------|------|
| 1 | [AC-F003-01] 用户在向导页填写完整岗位目标并提交文档或书名至少一种后，可以进入知识整理 | PASS | pytest `test_create_goal_with_document_and_book_can_start_organize`：创建目标+上传文档+书名后 `can_start_organize=true`。SetupPage 提交成功后 `router.push('/knowledge')`。实机 httpx：资料齐备后 `GET /api/learning_goals/current` 返回 `can_start_organize=true`。 |
| 2 | [AC-F003-02] 用户只填岗位目标、不提交任何资料时，不能开始整理 | PASS | pytest `test_goal_without_materials_cannot_start_organize`：仅目标时 `materials=[]` 且 `can_start_organize=false`。前端 `canStart` 要求文档或书名至少一种，否则「开始整理」禁用并显示原型提示文案。 |
| 3 | [AC-F003-03] 用户已有进行中计划时尝试新建，页面提示需先放弃当前计划，现有计划不变 | PASS | pytest `test_active_plan_blocks_new_goal_and_keeps_existing_plan`：POST goal → 409/`请先放弃当前计划`，计划仍 active。实机 httpx 插入 active 计划后同样 409，计划条数不变。SetupPage 捕获该文案后切换 blocked 视图。 |
| 4 | [视觉] 向导页布局、配色与全部中文文案与 docs/prototypes/index.html 向导视图一致 | PASS | SetupPage.vue 与 `pageWizard`/`pageWizardBlocked` 可见中文文案逐字一致（含默认岗位/结果/书名/文档名与冲突横幅）。布局 class（steps/card/choice/field/banner.warn 等）与原型同构；样式取值来自 `frontend/src/styles/app.css`，与 design-tokens 一致。页面无 `[Mock]`。 |

## technicalChecks

| # | 检查 | 结果 | 说明 |
|---|------|------|------|
| 1 | `python3 -m pytest backend/tests --timeout=120` 通过 | PASS | 项目 `.venv` 独立重跑：`51 passed`（21.86s）。 |
| 2 | 前端 `/setup` 在 `VITE_USE_MOCK=false` 时请求命中真实 API-F003 端点 | PASS | `api.ts` 的 `REAL_API_READY` 含 `createGoal`/`currentGoal`/`uploadDocument`/`addBook`/`activePlan`；`VITE_USE_MOCK=false` 时 `shouldUseMock` 为 false，services 走 `api.post/get` 真实路径。`VITE_API_BASE_URL=/api`，`vite.config.ts` 含 `/api`→8099 与 `/ws` 代理。 |
| 3 | 上传文件真实落盘 UPLOAD_DIR | PASS | pytest 校验 `storage_path` 文件存在且内容一致、落在测试 upload_dir。实机 uvicorn：文件写入 `backend/data/uploads/<learner>/<goal>/<uuid>.txt`，相对 `UPLOAD_DIR`（`data/uploads`）解析后的绝对目录。 |
| 4 | 页面不展示 [Mock] 标识 | PASS | SetupPage 模板/默认可见文案无 `[Mock]`。 |
| 5 | API 契约符合 api-contracts.md | PASS | API-F003-01～05 路由、信封、错误码/文案与字段（含文档响应不含 `book_title`、书名含 `book_title`、active 计划摘要）与契约及前端 types 一致。 |
| 6 | 样式取值与 design-tokens.md 逐项一致 | PASS | `app.css`：`--ink #18181B`、`--primary #0F766E`、`--radius 8px`、字号 20/16/14/12、间距 8/16/24/32、顶栏 56、内容宽 1120 等与取值表一致。 |

## frontendIntegration

- required=true，页面 `/setup`，services：learningGoals / materials / studyPlans。
- 实机后端 `127.0.0.1:8099` 短时验证：注册/登录、创建目标、上传、书名、current、active、冲突拦截均通过；验证后已关闭进程。
- Mock 退出：`VITE_USE_MOCK=false` 时 F003 feature key 不走 mocks；organize_knowledge 不在本任务范围（T-019）。

## 质量抽检

- ruff（T-018 相关 src/tests）：通过
- mypy（T-018 相关 src）：通过
- 前端 `npm run type-check` / `npm run lint`：通过
- 测试隔离：f003 用例用临时 SQLite + `dependency_overrides[get_db]`，未对运行时 engine `drop_all`；pytest 后业务库 `backend/data/study-punch-agent.db` 表仍在（含 learners 等）
- 密钥：报告与 `.sdd/experience.md` 未发现密钥泄露
- 本任务不要求百炼；未宣称外部 LLM 联调

## 超出范围发现（不影响当前任务判定）

| # | 问题 | 所属模块 | 建议处理方式 |
|---|------|---------|------------|
| 1 | SetupPage「选择文档」仍按原型切换默认文件名，未打开系统文件选择器；隐藏 `#doc-file` 未绑定到按钮（默认可合成 File 上传） | `/setup` UX | 后续增强可绑真实 file input；不影响 AC 与原型对齐 |
