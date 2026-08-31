# 测试报告：T-003 目标与资料向导前端 Mock

**测试时间**：2026-08-31 03:15 (UTC+8)
**Tester Agent ID**：tester

## 结果：PASS

## 验收标准逐条验证

| # | 标准 | 结果 | 说明 |
|---|------|------|------|
| 1 | [AC-F003-01] 用户在向导页选择意向、填写岗位与期望结果，并上传文档或填写书名至少一种后，「开始整理」可用，点击后进入知识确认（Mock 跳转） | PASS | `canStart` 与原型 `syncWizard` 一致（岗位+期望+(有效文档或书名)）；默认示例含 PDF 与书名时按钮可用；`onStart` 依次 Mock 创建目标/上传文档/添加书名后 `router.push('/knowledge')`；`/knowledge` 为占位路由（属 T-004），满足本任务 Mock 跳转要求 |
| 2 | [AC-F003-02] 用户只填岗位目标、不提交任何资料时，「开始整理」禁用，旁注提示需补全资料 | PASS | 清空书名并将文档切为「扫描件照片.jpg」（`hasValidDoc=false`）后 `canStart` 为 false，`#start` disabled，`#need` 展示「请填写岗位目标并上传文档或填写书名」 |
| 3 | [AC-F003-03] Mock 进行中计划场景下，页面展示「已有进行中的学习计划」横幅，「开始整理」禁用 | PASS | `/setup?blocked=1` 经 `getActiveStudyPlan` → `setMockSetupBlocked(true)`；Mock `GET active` 返回进行中计划；页面展示警告横幅全文，禁用「开始整理」，提供「返回今日」 |
| 4 | [视觉] 页面布局、配色 #0F766E、圆角 8px 与全部中文文案与 `docs/prototypes/index.html` 向导视图一致 | PASS | 对照 `pageWizard` / `pageWizardBlocked`：无顶栏、步骤条、意向双选、岗位/期望/导入资料/选择文档/书名/开始整理与 blocked 横幅+旁注+返回今日文案逐字一致；主色 `#0F766E`、圆角 8px；警告底 `#FEF3C7` 与原型一致 |

## 技术检查逐条验证

| # | 检查项 | 结果 | 说明 |
|---|--------|------|------|
| 1 | Typecheck passes | PASS | 独立执行 `npm run type-check`（`vue-tsc --noEmit -p tsconfig.app.json`）退出码 0 |
| 2 | Lint passes | PASS | 独立执行 `npm run lint`（`eslint .`）退出码 0 |
| 3 | 样式取值与 `docs/prototypes/design-tokens.md` 逐项一致 | PASS | `app.css` 色值/Outfit+Inter/字号/圆角 8px/间距 8·16·24·32/顶栏 56/内容宽 1120 与取值表及原型 CSS 一致；向导页无顶栏与原型 `showBar(false)` 一致 |
| 4 | Mock 数据格式与 `docs/api-contracts.md` API-F003 系列一致 | PASS | API-F003-01～05：成功信封 `code:200/message:ok`；目标/文档/书名/current/active 字段为契约子集；文档响应不含 `book_title`，书名响应含 `book_title` 且 `filename:null`；无计划 `data:null`；冲突 409/`CONFLICT`/「请先放弃当前计划」；非法文件 400/「该文件不能用于整理」；经显式 DTO map |
| 5 | 不发起真实后端 HTTP 请求 | PASS | `VITE_USE_MOCK=true`；`learningGoals`/`materials`/`studyPlans` 在 Mock 分支仅调用 `frontend/src/mocks/setup.ts`，不走 axios 真实请求 |

## 产物存在性抽检

Developer 声明产出路径均存在：`SetupPage.vue`、`router/index.ts`、`styles/app.css`、`services/api.ts`、`services/learningGoals.ts`、`services/materials.ts`、`services/studyPlans.ts`、`stores/setup.ts`、`types/learningGoal.ts`、`types/material.ts`、`types/studyPlan.ts`、`mocks/index.ts`、`mocks/setup.ts`、`mocks/learners.ts`、`.sdd/experience.md`。

无硬编码真实 Key；报告未写入明文凭证。

## 规范对照（rules_files）

- Vue3 + TS + Pinia + Router + Axios 单一实例：符合
- Mock 集中于 `frontend/src/mocks/`，响应显式 DTO map：符合
- 向导中文文案跟原型，不擅自加 `[Mock]`：符合 experience 约定
- `frontendIntegration.required=false`：未要求真实后端

## 超出范围发现（不影响当前任务判定）

| # | 问题 | 所属模块 | 建议处理方式 |
|---|------|---------|------------|
| 1 | `/knowledge` 仅为 `AuthPlaceholderPage` 空壳，未实现知识确认三列态 | T-004 | 由 T-004 按原型实现完整知识页 |
| 2 | 向导提交后未调用整理 API（organize） | T-004 | 属知识整理 Feature，本任务仅 Mock 跳转路由即可 |
