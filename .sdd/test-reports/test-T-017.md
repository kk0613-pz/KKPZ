# 测试报告：T-017 学习者登录功能闭环

**测试时间**：2026-08-31 22:10
**Tester Agent ID**：tester（SDD V7_2）

## 结果：PASS

## 验收标准逐条验证

| # | 标准 | 结果 | 说明 |
|---|------|------|------|
| 1 | [AC-F002-01] 用户在登录页输入正确凭证，页面进入本人学习空间（有进行中计划落地今日任务，无计划落地向导或今日空态） | PASS | 真实 `POST /api/learners/login` 返回 200 + bearer 会话；`LoginPage` 调用 `applySession` 后 `resolvePostLoginPath`：有进行中计划→`/today`，否则→`/setup`（失败兜底 `/today`）。独立 httpx 联调成功登录与 `/me` 本人身份通过。 |
| 2 | [AC-F002-02] 用户在登录页输入错误凭证，页面提示账号或密码不正确，不进入学习空间 | PASS | 后端错误凭证 HTTP 401、`code=UNAUTHORIZED`、文案「账号或密码不正确」；前端 `CREDENTIALS_MESSAGE` / `getErrorMessage` 展示同文案，失败路径不 `applySession`、不跳转。 |
| 3 | [AC-F002-03] 用户未登录访问 /setup 及之后路由，被重定向到登录页，看不到任何学习数据 | PASS | `router.beforeEach`：`requiresAuth` 且无 token → `/login?guard=1`；`LoginPage` 展示「请先登录后查看学习数据」。`GET /api/learners/me` 无令牌/无效令牌均 401 同文案。 |
| 4 | [视觉] 登录页布局、配色与全部中文文案与 docs/prototypes/index.html 登录视图一致 | PASS | 对照 `pageLogin` / `pageLoginGuard`：标题「学习打卡」、标签「账号/密码」、按钮「登录」、链接「没有账号，去注册」、错误「账号或密码不正确」、守卫「请先登录后查看学习数据」；布局 `.card.auth` + 全局 `app.css` 与原型一致，无擅自增删元素。 |

## technicalChecks

| # | 检查项 | 结果 | 说明 |
|---|--------|------|------|
| 1 | `pytest backend/tests --timeout=120` | PASS | 独立重跑：`39 passed`（含 f002 login/me 用例） |
| 2 | `VITE_USE_MOCK=false` 时登录命中真实 POST `/api/learners/login` | PASS | `api.ts` 中 `REAL_API_READY` 含 `login`/`me`；Vite 注入 `VITE_USE_MOCK:"false"`；`learners.ts` 走 `api.post('/learners/login')`。5201 代理联调 login/me 均 200。 |
| 3 | 刷新后登录态保持（真实 JWT 校验） | PASS | token 存 `localStorage`；守卫无 learner 时 `restoreSession`→真实 `GET /learners/me`；无效令牌清会话并回登录守卫。联调有效令牌 `/me` 成功、无效令牌 401。 |
| 4 | 页面不展示 [Mock] | PASS | `LoginPage.vue` 与登录相关 service/store/router 无 `[Mock]`；`/login` HTML 无 Mock 标识。 |
| 5 | API 契约 API-F002-01 / API-F002-03 | PASS | 成功信封 `{code:200,message:ok,data}`；login 含 `access_token`/`token_type=bearer`/`expires_in`/`learner`；失败 401 文案与契约一致。 |
| 6 | design-tokens 色值/字号/圆角/间距 | PASS | `frontend/src/styles/app.css` 与取值表/原型：`--ink #18181B`、`--primary #0F766E`、`--radius 8px`、标题 20px、正文 14px、间距 8/16/24/32、内容最大宽 1120px 等一致。 |

## frontendIntegration

| 项 | 结果 | 说明 |
|----|------|------|
| required=true 真实联调 | PASS | 后端 8099 短时启动；login/me 直连与 Vite 代理（localhost:5199 / 5201）均通 |
| Mock 退出 | PASS | `VITE_USE_MOCK=false` 时 login/me 不走 `mocks/learners`；其余未闭环页仍 Mock（T-018 范围外可接受） |
| Vite 代理 | PASS | `vite.config.ts` 含 `/api` 与 `/ws`；`VITE_API_BASE_URL=/api` 相对路径 |
| CORS | PASS | 配置含 5199/5175（localhost 与 127.0.0.1）；pytest CORS 用例在全量 39 内通过 |
| 测试库隔离 | PASS | f002 用 `tmp_path` + `dependency_overrides[get_db]`；无对运行时 engine `drop_all`；pytest 与联调后业务库核心表仍在（learners 计数未清空） |

## 抽检质量门禁

- ruff（T-017 相关文件）：通过
- mypy（T-017 相关文件）：通过
- 前端 `npm run type-check`：退出码 0
- 前端 `npm run lint`：退出码 0

## 密钥与敏感信息

- 报告未写入 SECRET / JWT 原文。
- `.sdd/**` 抽检未见密钥泄露。

## 超出范围发现（不影响当前任务判定）

| # | 问题 | 所属模块 | 建议处理方式 |
|---|------|---------|------------|
| 1 | `VITE_USE_MOCK=false` 时 `getActiveStudyPlan` 仍走 Mock（`isMockEnabled()` 对未闭环 feature 恒真） | T-018 / study_plans | 按计划在 T-018 切真实 API；当前登录落地依赖 Mock 计划探测，符合 T-017 边界 |
