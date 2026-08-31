# 测试报告：T-002 登录页前端 Mock

**测试时间**：2026-08-31 03:00 (UTC+8)
**Tester Agent ID**：tester

## 结果：PASS

## 验收标准逐条验证

| # | 标准 | 结果 | 说明 |
|---|------|------|------|
| 1 | [AC-F002-01] 用户在登录页输入 Mock 正确账号密码并点击「登录」，页面跳转到今日任务（Mock 状态） | PASS | `mockLoginLearner` 凭证匹配后返回 `access_token`/`learner`；`LoginPage.onLogin` 调用 `auth.applySession` 后 `router.push('/today')`；`TodayPage` 仅为占位，无计划/知识点/连续天数 |
| 2 | [AC-F002-02] 用户在登录页输入错误凭证，表单上方提示「账号或密码不正确」，停留在登录页 | PASS | Mock 401/`UNAUTHORIZED` 文案与契约一致；`LoginPage` 捕获后写入 `#login-err`，无成功路径跳转 |
| 3 | [AC-F002-03] 用户未登录访问受保护路由时，被重定向到登录页并提示「请先登录后查看学习数据」，页面不展示任何学习计划数据 | PASS | `router.beforeEach` 对 `requiresAuth` 且无 `localStorage.token` 重定向 `/login?guard=1`；`LoginPage` 同步展示守卫文案；受保护路由组件在无 token 时不渲染学习计划数据 |
| 4 | [视觉] 页面布局、配色与全部中文文案与 `docs/prototypes/index.html` 登录视图一致 | PASS | 对照 `pageLogin`/`pageLoginGuard`：单栏 `.card.auth`、标题「学习打卡」、账号/密码/「登录」/「没有账号，去注册」、错误与守卫文案逐字一致；主色 `#0F766E`、圆角 8px |

## 技术检查逐条验证

| # | 检查项 | 结果 | 说明 |
|---|--------|------|------|
| 1 | Typecheck passes | PASS | 独立执行 `npm run type-check`（`vue-tsc --noEmit -p tsconfig.app.json`）退出码 0 |
| 2 | Lint passes | PASS | 独立执行 `npm run lint`（`eslint .`）退出码 0 |
| 3 | 样式取值与 `docs/prototypes/design-tokens.md` 逐项一致 | PASS | `app.css` 色值/字号/圆角/间距（8/16/24/32、顶栏 56px、内容最大宽 1120）与取值表及原型 CSS 一致；Outfit/Inter 已在 `frontend/index.html` 引入 |
| 4 | Mock 响应与 `docs/api-contracts.md` API-F002-01 一致 | PASS | 成功信封含 `access_token`/`token_type:bearer`/`expires_in:604800`/`learner`（id/username/display_name/created_at）；失败 401/`UNAUTHORIZED`/「账号或密码不正确」；经显式 DTO 构造，未直接返回内部实体 |
| 5 | 不发起真实后端 HTTP 请求；不使用真实 JWT 后端校验 | PASS | `VITE_USE_MOCK=true`；`loginLearner`/`getCurrentLearner` 在 Mock 分支仅调 `frontend/src/mocks/`；Token 为 `mock-token-<id>` 形态，非真实 JWT 签发 |
| 6 | Mock Token 仅存于前端 localStorage，用于路由守卫演示 | PASS | `auth.applySession` 写入 `localStorage.token`；守卫读同一 key；无后端校验路径 |

## 产物存在性抽检

Developer 声明产出路径均存在：`types/learner.ts`、`mocks/learners.ts`、`mocks/index.ts`、`services/api.ts`、`services/learners.ts`、`stores/auth.ts`、`AppHeader.vue`、`LoginPage.vue`、`TodayPage.vue`、`AuthPlaceholderPage.vue`、`router/index.ts`、`styles/app.css`、`.sdd/experience.md`。

## 规范对照（rules_files）

- Vue3 + TS + Pinia + Router + Axios 单一实例：符合
- Mock 集中于 `frontend/src/mocks/`，登录响应用 DTO 显式 map：符合
- 登录页中文文案跟原型，不擅自加 `[Mock]`；`/today` 占位可标 `[Mock]`：符合 experience 约定
- 无硬编码真实 API Key / 报告未写入明文凭证：符合
- `frontendIntegration.required=false`：未要求真实后端或真实 JWT

## 超出范围发现（不影响当前任务判定）

| # | 问题 | 所属模块 | 建议处理方式 |
|---|------|---------|------------|
| 1 | `/today` 仅为占位，未实现完整今日任务态 | T-006 | 由 T-006 按原型多态实现 |
| 2 | `/setup` 等受保护页为 `AuthPlaceholderPage` 空壳 | T-003 及后续 | 各 Feature 任务补全页面 |
