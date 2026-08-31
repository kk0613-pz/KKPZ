# 测试报告：T-004 知识要点确认前端 Mock

**测试时间**：2026-08-31 03:20 (UTC+8)
**Tester Agent ID**：tester

## 结果：PASS

## 验收标准逐条验证

| # | 标准 | 结果 | 说明 |
|---|------|------|------|
| 1 | [AC-F004-01] 用户在知识确认页剔除部分条目后点击「确认纳入，去拆计划」，页面跳转到计划确认（Mock） | PASS | `onToggle` 经 Mock PATCH 将条目置 `excluded`/`pending`；`keptItems` 为空时确认禁用并提示「请至少保留一条后再确认」；至少保留一条时 `confirmKnowledgeItems` 成功后 `router.push('/plan')`（`AuthPlaceholderPage` 占位，属 T-005，不判 FAIL） |
| 2 | [AC-F004-02] 用户在书名通道点击索取原文时，弹窗提示「不提供全书原文」，只展示摘要类条目 | PASS | 书名列展示角标「公开知识摘要，非原文」与摘要文案；「查看全书」打开遮罩，标题「不提供全书原文」，正文与原型一致；无全书/大段原文内容，未调用真实 LLM |
| 3 | [AC-F004-03] Mock 行业通道失败时，页面横幅告知行业通道未成功，文档与书名列仍可确认纳入 | PASS | `/knowledge?industry=1` → `industry_failed`；横幅「行业知识未获取成功，仍可用左侧内容确认。」；行业列「本列无来源条目，故不展示。」；文档/书名条目仍可剔除并确认（`confirmDisabled` 仅看保留条数与失败态） |
| 4 | [AC-F004-04] Mock 全部整理失败时，「确认纳入」禁用，展示「重试」按钮，不提示「已整理完成」 | PASS | `/knowledge?fail=1` → `all_failed`；横幅「整理失败，请重试。尚未完成知识整理。」；三列「暂无条目」；`#confirm-k` disabled；展示「重试」+「请先重试，不能拆计划」；页面无「已整理完成」文案 |
| 5 | [视觉] 三列布局、配色与全部中文文案与 `docs/prototypes/index.html` 知识确认视图一致 | PASS | 对照 `pageKnowledge` / `pageKnowledgeFail` / `pageKnowledgeIndustry`：标题「确认知识要点」、三列标题、条目文案、角标、按钮、横幅、弹窗、空态文案逐字一致；`grid-3`、无顶栏（同 `showBar(false)`）；主色 `#0F766E`、圆角 8px；无擅自添加的 `[Mock]` 标识 |

## 技术检查逐条验证

| # | 检查项 | 结果 | 说明 |
|---|--------|------|------|
| 1 | Typecheck passes | PASS | 独立执行 `npm run type-check`（`vue-tsc --noEmit -p tsconfig.app.json`）退出码 0 |
| 2 | Lint passes | PASS | 独立执行 `npm run lint`（`eslint .`）退出码 0 |
| 3 | 样式取值与 `docs/prototypes/design-tokens.md` 逐项一致 | PASS | `app.css` 色值/Outfit+Inter/字号/圆角 8px/间距 8·16·24·32/内容宽 1120 与取值表及原型 CSS 一致；失败底 `#FEF2F2`、警告底 `#FEF3C7` 来自原型 CSS（非自造近似值） |
| 4 | Mock 数据格式与 `docs/api-contracts.md` API-F004 系列一致 | PASS | API-F004-01～05：成功信封 `code:200/message:ok`；Organize 含 `status/industry_channel_ok/message/materials/items`；List 不含 materials；PATCH/Confirm DTO 字段为契约子集；显式 `toKnowledgeItemRead` map，未泄漏内部 `learner_id`；无来源 industry 不进入列表；错误码文案与契约一致 |
| 5 | 不调用真实 LLM；不发起真实后端 HTTP 请求 | PASS | `VITE_USE_MOCK=true`；`services/knowledgeItems.ts` Mock 分支仅调用 `frontend/src/mocks/knowledgeItems.ts`，不走 axios；无真实 Key/LLM SDK |

## 产物存在性抽检

Developer 声明产出路径均存在：`KnowledgeConfirmPage.vue`、`types/knowledgeItem.ts`、`mocks/knowledgeItems.ts`、`services/knowledgeItems.ts`、`mocks/index.ts`、`mocks/setup.ts`（含 `ensureMockGoalForOrganize` 等）、`router/index.ts`（`/knowledge`→知识页、`/plan`→占位）、`styles/app.css`、`.sdd/experience.md`（T-004 经验已追加）。

无硬编码真实 Key；报告未写入明文凭证；未宣称真实 LLM 联调。

## 规范对照（rules_files）

- Vue3 + TS + Pinia + Router + Axios 单一实例：符合
- Mock 集中于 `frontend/src/mocks/`，响应显式 DTO map：符合
- 知识确认中文文案跟原型，不擅自加 `[Mock]`：符合 experience / 原型优先约定
- `frontendIntegration.required=false`：未要求真实后端/真实 LLM

## 超出范围发现（不影响当前任务判定）

| # | 问题 | 所属模块 | 建议处理方式 |
|---|------|---------|------------|
| 1 | `/plan` 仅为 `AuthPlaceholderPage` 空壳 | T-005 | 由 T-005 按原型实现完整计划确认页 |
| 2 | `TodayPage` 仍含 `[Mock]` 占位提示 | T-006 | 属今日任务任务范围，本任务不判定 |
