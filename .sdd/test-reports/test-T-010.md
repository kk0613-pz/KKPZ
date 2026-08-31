# 测试报告：T-010 进度日历与放弃确认前端 Mock

**测试时间**：2026-08-31 05:05 (UTC+8)
**Tester Agent ID**：tester

## 结果：PASS

## 验收标准逐条验证

| # | 标准 | 结果 | 说明 |
|---|------|------|------|
| 1 | [AC-F009-01] 用户在进度页看到月历各日状态（未开始/可打卡/已打卡/已漏打/已关闭）与连续打卡天数 | PASS | `ProgressPage` 经 `getProgressCalendar`（Mock API-F009-01）渲染 `.grid-4` 月历；默认态含未开始/已打卡/已漏打/可打卡，`/progress?closed=1` 或 `plan_status=abandoned` 时 31 日为已关闭；连续打卡指标「连续打卡 / 1 天 / 因 8 月 29 日漏打中断」与原型 `pageProgress` 一致；放弃后指标「计划状态 / 已放弃 / 历史报告仍可打开」与 `pageProgressClosed` 一致 |
| 2 | [AC-F009-03] 用户点击已漏打日，页面提示不能补记，无「补打卡」或「补做练习」按钮 | PASS | 选中 `display_status=missed` 仅展示「…未打卡，不能补记。没有打卡报告，也没有补打卡或补做练习。」；无补记/补做按钮；漏打日 `has_report=false`；未调用补记接口 |
| 3 | [AC-F010-01] 用户在放弃确认对话框点击「确认放弃」后，页面进入可新建目标状态（Mock 跳转向导） | PASS | `AbandonPlanDialog` 确认调用 `abandonStudyPlan(planId,{confirmed:true})`（Mock API-F010-01），成功后 `@abandoned` → `router.push('/setup')`（向导）；Mock 将 `mock-plan-status` 置 `abandoned` 并解除 setup blocked |
| 4 | [AC-F010-03] 用户在放弃确认对话框点击「取消」，对话框关闭，计划仍为进行中 | PASS | 「取消」仅 `emit('cancel')` 关闭对话框，不调用 API-F010-01；遮罩点击无关闭/放弃逻辑（与原型一致）；计划状态不变 |
| 5 | [视觉] 月历网格、连续天数指标、配色与全部中文文案与 `docs/prototypes/index.html` 进度视图一致 | PASS | 对照 `pageProgress` / `pageProgressClosed` / `openAbandon()`：标题「八月进度」、默认详情句、日态点击文案、按钮「打开该日报告/前往今日」、链接「放弃当前计划」、对话框标题「放弃当前计划？」、正文与 hint、按钮「取消/确认放弃」；无 `[Mock]`；「补打卡」仅出现在否定说明句中，无动作按钮 |

## 技术检查逐条验证

| # | 检查项 | 结果 | 说明 |
|---|--------|------|------|
| 1 | Typecheck passes | PASS | 独立执行 `npm run type-check`（`vue-tsc --noEmit -p tsconfig.app.json`）退出码 0 |
| 2 | Lint passes | PASS | 独立执行 `npm run lint`（`eslint .`）退出码 0 |
| 3 | 样式取值与 `docs/prototypes/design-tokens.md` 逐项一致（色值/字号/圆角/间距） | PASS | `app.css`：Primary `#0F766E`、危险 `#B91C1C`、漏打 `#71717A`、可打卡描边 `#B45309`、圆角 8px、指标 28px Outfit、网格 gap 8px、内容宽 1120；`.day.today` 底色 `#FEF3C7` 来自原型 CSS（与 tokens 表外补充一致，非自造近似） |
| 4 | Mock 数据格式与 `docs/api-contracts.md` API-F009-01、API-F010 系列一致 | PASS | `ProgressCalendarRead`/`ProgressDayRead` 字段为 API-F009-01 子集；`StudyPlanAbandonPreview`/`AbandonRequest`/`AbandonResponse` 对齐 API-F010-02/01；Mock 显式 map，未塞内部实体；`confirmed!==true` 返回 409「未确认，计划未放弃」 |
| 5 | 不发起真实后端 HTTP 请求 | PASS | `VITE_USE_MOCK=true` 时 `services/checkinRecords.ts` / `studyPlans.ts` 放弃相关路径仅走 `frontend/src/mocks/*`；`frontendIntegration.required=false`；无真实 Key |

## 产物存在性抽检

Developer 声明产出均存在或符合声明：`ProgressPage.vue`、`AbandonPlanDialog.vue`、`types/checkinRecord.ts`、`types/studyPlan.ts`（放弃 DTO）、`mocks/checkinRecords.ts`、`mocks/studyPlans.ts`（abandon）、`mocks/index.ts` 已导出、`services/checkinRecords.ts`、`services/studyPlans.ts`、`TodayPage.vue` 接入同一对话框、`router/index.ts` 注册 `/progress`、`app.css` 含 `.day`/`.mask`/`.metric`；`AuthPlaceholderPage.vue` 已删除（`Test-Path` = False）；`.sdd/experience.md` 已追加 T-010。

## 规范对照（rules_files）

- Vue3 + TS + Router + Mock 分支：符合
- Mock 集中于 `frontend/src/mocks/`，响应显式 DTO：符合
- 进度/放弃中文文案跟原型，不擅自加 `[Mock]`、不提供补打卡动作：符合
- `frontendIntegration.required=false`：未要求真实后端；AC-F010-03 纯前端取消：符合

## 超出范围发现（不影响当前任务判定）

无。
