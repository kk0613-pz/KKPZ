# 测试报告：T-005 学习计划确认前端 Mock

**测试时间**：2026-08-31 03:40 (UTC+8)
**Tester Agent ID**：tester

## 结果：PASS

## 验收标准逐条验证

| # | 标准 | 结果 | 说明 |
|---|------|------|------|
| 1 | [AC-F005-01] 用户在计划确认页查看按日草案，在允许范围内调整天数与题量后点击「确认开始学习」，页面跳转到今日任务（Mock） | PASS | `PlanConfirmPage` 加载/创建草案后展示按日预览；范围内调整经 `adjustStudyPlanDraft`；`confirmStudyPlan` 成功后 `router.push('/today')`。Mock 将计划置 `active`、写入 `mock-plan-status=active`、目标 `confirmed`。`/today` 为占位页（完整页属 T-006），符合本任务边界 |
| 2 | [AC-F005-02] 用户将每日练习题量调到小于 5 或大于 20，或考试题量调到小于 3 或大于 10 时，「确认开始学习」禁用并提示「题量超出允许范围，不能确认」 | PASS | `quantityOutOfRange` 与原型 `sync()` 一致；`#go-plan` `:disabled="confirmDisabled"`；`#plan-err` 文案固定为「题量超出允许范围，不能确认」。Mock PATCH/确认亦对越界返回 `VALIDATION_ERROR` 同文案 |
| 3 | [AC-F005-03] Mock 待确认计划场景下，今日任务页「开始今日练习」不可用（由 T-006 联动 Mock 态验证） | 推迟到 T-006 | 任务原文与编排说明明确由 T-006 验证；本任务已提供 `isMockPlanPendingConfirm` / `mock-plan-status=draft`，不因今日页未实现该按钮禁用而 FAIL |
| 4 | [视觉] 双栏布局、配色与全部中文文案与 `docs/prototypes/index.html` 计划确认视图一致 | PASS | 对照 `pagePlan`：标题「确认学习计划」、左栏「按日安排」、标签「计划天数 / 每日练习题量（5～20）/ 每日考试题量（3～10）」、按钮「确认开始学习」、错误文案、日期格式「8 月 31 日」、知识点「、」连接；`grid-2`、无顶栏（同 `showBar(false)`）；主色 `#0F766E`、圆角 8px；无擅自添加的 `[Mock]` |

## 技术检查逐条验证

| # | 检查项 | 结果 | 说明 |
|---|--------|------|------|
| 1 | Typecheck passes | PASS | 独立执行 `npm run type-check`（`vue-tsc --noEmit -p tsconfig.app.json`）退出码 0 |
| 2 | Lint passes | PASS | 独立执行 `npm run lint`（`eslint .`）退出码 0 |
| 3 | 样式取值与 `docs/prototypes/design-tokens.md` 逐项一致 | PASS | `app.css` 色值/Outfit+Inter/字号/圆角 8px/间距 8·16·24·32/内容宽 1120 与取值表一致；页面内 `margin-bottom:12px` 来自原型 `pagePlan`，非自造近似值 |
| 4 | Mock 数据格式与 `docs/api-contracts.md` API-F005 系列一致 | PASS | API-F005-01～04：成功信封 `code:200/message:ok`；草案含 `plan_days`（默认 14 天预览 2 日，字段为契约子集）；确认响应含 `started_at` 不含 `job_title`；active 摘要含 `job_title`；错误码/文案与契约一致；显式 DTO map，未泄漏 `learner_id` |
| 5 | 不调用真实 LLM；不发起真实后端 HTTP 请求 | PASS | `VITE_USE_MOCK=true`；`services/studyPlans.ts` Mock 分支仅调 `frontend/src/mocks/studyPlans.ts`，不走 axios；无真实 Key/LLM SDK；报告未写入明文凭证 |

## 产物存在性抽检

Developer 声明产出路径均存在：`PlanConfirmPage.vue`、`router/index.ts`（`/plan`→计划页）、`types/studyPlan.ts`、`services/studyPlans.ts`、`mocks/studyPlans.ts`、`mocks/index.ts`、`mocks/setup.ts`、`mocks/knowledgeItems.ts`（`ensureIncludedKnowledgeItems`）、`.sdd/experience.md`（T-005 经验已追加）。

无硬编码真实 Key；未宣称真实 LLM 联调。

## 规范对照（rules_files）

- Vue3 + TS + Pinia + Router + Axios 单一实例：符合
- Mock 集中于 `frontend/src/mocks/`，响应显式 DTO map：符合
- 计划确认中文文案跟原型，不擅自加 `[Mock]`：符合
- `frontendIntegration.required=false`：未要求真实后端/真实 LLM

## 超出范围发现（不影响当前任务判定）

| # | 问题 | 所属模块 | 建议处理方式 |
|---|------|---------|------------|
| 1 | `TodayPage` 仍为占位，未实现「开始今日练习」及待确认禁用态 | T-006 | 由 T-006 按原型与 AC-F005-03 联动验证 |
| 2 | `isMockPlanPendingConfirm` 已导出，今日页尚未消费 | T-006 | 今日任务实现时读取 draft 态禁用练习入口 |
