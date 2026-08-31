# 测试报告：T-006 今日任务前端 Mock

**测试时间**：2026-08-31 03:55 (UTC+8)
**Tester Agent ID**：tester

## 结果：PASS

## 验收标准逐条验证

| # | 标准 | 结果 | 说明 |
|---|------|------|------|
| 1 | [AC-F006-01] Mock 题目就绪态下，用户在今日任务页看到「开始今日练习」可用 | PASS | 默认/`ready`：`can_start_practice=true`；`TodayPage` `mode=ready`，主按钮文案「开始今日练习」且 `mainDisabled=false`；点击跳转 `/today/practice` 占位（属 T-007，不因此 FAIL） |
| 2 | [AC-F006-03] Mock 出题失败态下，页面提示可重试，「开始今日练习」不可用 | PASS | `?fail=1`→`genfail`：标题「出题失败」、错误文案「题目还没准备好，请重试。今日尚未打卡。」；主按钮改为「重试出题」（非练习入口）；`can_start_practice=false`；调用 `retryTodayQuestions` Mock |
| 3 | [AC-F007-02] Mock 练习未完成态下，「开始今日考试」禁用，旁注「请先完成今日练习」 | PASS | `?examoff=1`：`practice_status=in_progress`，`showExamEntry` 为真；`#exam-btn` 硬编码 `disabled`，旁注「请先完成今日练习」；主按钮为「继续练习」 |
| 4 | [AC-F008-03] Mock 已打卡态下，页面展示「查看今日报告」主操作 | PASS | `?done=1`：标题「今日已打卡」，主按钮「查看今日报告」可用；指标去掉 `.warn`；跳转 `/today/report` 占位（属 T-009） |
| 5 | [AC-F008-04] Mock 报告失败态下，页面提示报告未生成、今日尚未打卡，展示重试入口 | PASS | `?reportfail=1`：标题「报告未生成」、错误「报告未生成，今日尚未打卡。」；主按钮「重试生成报告」；`checkin_status=report_failed`、`can_retry_report=true`、非 `checked_in` |
| 6 | [AC-F003-03] Mock 无计划空态下，页面提示「还没有学习计划」并提供「设定学习目标」入口 | PASS | `?empty=1` 或无计划：单卡空态标题「还没有学习计划」、hint「设定岗位目标并导入资料后，才能开始每日打卡。」、按钮「设定学习目标」→`/setup` |
| 7 | [AC-F005-03]（T-005 推迟）Mock 待确认计划场景下，今日任务页「开始今日练习」不可用 | PASS | `?draft=1` 或 `mock-plan-status=draft` / `isMockPlanPendingConfirm()`→`draft`：`can_start_practice=false`，主按钮「开始今日练习」且 `mainDisabled`（`mode==='draft'`）；考试按钮亦禁用 |
| 8 | [视觉] 双栏布局、连续天数指标、配色与全部中文文案与 `docs/prototypes/index.html` 今日任务视图一致 | PASS | 对照 `pageToday` 各态（ready/loading/genfail/examoff/exam/done/reportfail/empty）：文案逐字一致；`grid-2` 双栏、`.metric`/`.metric.warn`、顶栏「学习打卡 / 今日 / 进度」、「放弃当前计划」入口；无擅自添加的 `[Mock]`；练习/考试/报告完整页与放弃对话框属后续任务，跳占位不 FAIL |

## 技术检查逐条验证

| # | 检查项 | 结果 | 说明 |
|---|--------|------|------|
| 1 | Typecheck passes | PASS | 独立执行 `npm run type-check`（`vue-tsc --noEmit -p tsconfig.app.json`）退出码 0 |
| 2 | Lint passes | PASS | 独立执行 `npm run lint`（`eslint .`）退出码 0 |
| 3 | 样式取值与 `docs/prototypes/design-tokens.md` 逐项一致 | PASS | `app.css`：Off-Black `#18181B`、Primary `#0F766E`、focus-on `#B45309`、危险 `#B91C1C`、圆角 8px、内容宽 1120、指标 28px Outfit、间距 8/16/24/32、顶栏 56px；与取值表及原型 CSS 一致 |
| 4 | Mock 数据格式与 `docs/api-contracts.md` API-F006-01 一致 | PASS | `TodayPlanDayStatus` 字段为契约示例子集；就绪/失败/报告失败标志位与契约说明一致；成功信封 `code:200/message:ok`；显式 DTO map；重试错误文案与 API-F006-02/03 一致 |
| 5 | 不发起真实后端 HTTP 请求 | PASS | `VITE_USE_MOCK=true`；`services/planDays.ts` Mock 分支仅调 `frontend/src/mocks/planDays.ts`；无真实 Key/LLM；报告未写入明文凭证 |

## 产物存在性抽检

Developer 声明产出路径均存在：`types/planDay.ts`、`mocks/planDays.ts`、`mocks/index.ts`、`services/planDays.ts`、`pages/TodayPage.vue`、`router/index.ts`（`/today` 及 practice/exam/report/abandon 占位）、`styles/app.css`、`.sdd/experience.md`（T-006 经验已追加）。

无硬编码真实 Key；未宣称真实 LLM 联调。

## 规范对照（rules_files）

- Vue3 + TS + Pinia + Router + Axios 单一实例：符合
- Mock 集中于 `frontend/src/mocks/`，响应显式 DTO map：符合
- 今日任务中文文案跟原型，不擅自加 `[Mock]`：符合
- `frontendIntegration.required=false`：未要求真实后端/真实 LLM
- 场景开关 `?fail=1` / `?loading=1` / `?examoff=1` / `?exam=1` / `?done=1` / `?reportfail=1` / `?empty=1` / `?draft=1`：可接受

## 超出范围发现（不影响当前任务判定）

| # | 问题 | 所属模块 | 建议处理方式 |
|---|------|---------|------------|
| 1 | 任务 AC 标注 `[AC-F003-03]` 文案描述的是无计划空态，与 F-003 Spec 中 AC-F003-03（进行中计划不能新建）语义不同 | Planner / tasks.json | 后续可校正 AC 编号；本轮按 tasks.json 字面验收空态 |
| 2 | `/today/practice`、`/today/exam`、`/today/report`、`/today/abandon` 仍为占位页 | T-007 / T-008 / T-009 / T-010 | 后续任务实现；本任务允许跳占位 |
