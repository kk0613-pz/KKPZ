# 测试报告：T-001 注册页前端 Mock

**测试时间**：2026-08-31 01:30 (UTC+8)
**Tester Agent ID**：tester

## 结果：PASS

## 验收标准逐条验证

| # | 标准 | 结果 | 说明 |
|---|------|------|------|
| 1 | [AC-F001-01] 用户在注册页填写合格账号和密码并点击「注册」，页面提示「注册成功，请登录」 | PASS | `RegisterPage.vue` 成功路径设 `successVisible`，文案为「注册成功，请登录」；`mockRegisterLearner` 对新账号返回 200 信封，不跳转 |
| 2 | [AC-F001-02] 用户在注册页用已存在账号（Mock 如 wangli）提交，页面提示「该账号已注册，请直接登录」，不跳转 | PASS | Mock 预置 `wangli`，409/CONFLICT 文案与契约一致；页面 `duplicateVisible` 展示同文案，无 `router.push` |
| 3 | [AC-F001-03] 用户在注册页未填写账号或密码时，「注册」按钮为禁用，旁侧提示「请填写账号和密码」 | PASS | `canSubmit` 要求账号 trim 非空且密码非空；按钮 `:disabled="!canSubmit"`；旁侧 `#reg-hint` 在不可提交时显示同文案 |
| 4 | [视觉] 页面布局、主色 #0F766E、圆角 8px 与全部中文文案与 `docs/prototypes/index.html` 注册视图一致 | PASS | 单栏居中 `.card.auth`；文案逐字对齐 `pageRegister`；`--primary:#0F766E`、`--radius:8px` 与原型/`design-tokens.md` 一致 |

## 技术检查逐条验证

| # | 检查项 | 结果 | 说明 |
|---|--------|------|------|
| 1 | Typecheck passes | PASS | 独立执行 `npm run type-check`（`vue-tsc --noEmit -p tsconfig.app.json`）退出码 0 |
| 2 | Lint passes | PASS | 独立执行 `npm run lint`（`eslint .`）退出码 0 |
| 3 | 样式取值与 `docs/prototypes/design-tokens.md` 逐项一致 | PASS | `app.css` 色值/字号/圆角/间距（8/16/24/32、顶栏无关、内容最大宽 1120）与取值表一致；Outfit/Inter 已在 `index.html` 引入 |
| 4 | Mock 响应信封与字段结构与 `docs/api-contracts.md` API-F001-01 一致 | PASS | 成功 `{code:200,message:"ok",data:{id,username,display_name,created_at}}`；失败 VALIDATION_ERROR / CONFLICT 文案与契约一致；经 `toLearnerPublic` 显式 map |
| 5 | 不发起真实后端 HTTP 请求 | PASS | `frontend/.env` 键 `VITE_USE_MOCK=true`；`registerLearner` 在 `isMockEnabled()` 时仅调 `mockRegisterLearner`，不走 axios `/learners` |
| 6 | 响应式布局在 1440px 与 1280px 下可用 | PASS | 静态分析：`.wrap` max 1120 + `.auth` max 420 居中，两宽度下单栏卡片可容纳，无破坏性布局依赖 |

## 产物存在性抽检

Developer 声明的全部产出路径均存在（含脚手架、Mock、`RegisterPage.vue`）。`LoginPage.vue` 仅为登录路由占位，属 T-002，不计入本任务判定。

## 规范对照（rules_files）

- 技术栈 Vue3+TS+Pinia+Router+Axios 单一实例：符合
- Mock 集中于 `frontend/src/mocks/`：符合
- `VITE_API_BASE_URL=/api` + Vite `/api`/`/ws` 代理：符合
- 无硬编码密钥 / 报告未写入真实 Key：符合
- 降级：本任务无 LLM / 无真实外部服务联调宣称

## 超出范围发现（不影响当前任务判定）

| # | 问题 | 所属模块 | 建议处理方式 |
|---|------|---------|------------|
| 1 | `LoginPage.vue` 仅空占位 | T-002 | 由 T-002 实现登录 Mock |
| 2 | `docs/ui-design-spec.md` 注册示例写「合格提交：wangli 成功」，与原型/AC「wangli=已存在」冲突 | 设计文档 | 后续对齐文档；实现以原型与 AC 为准（本轮已按 AC 验收） |
