# 测试报告：T-007 今日练习前端 Mock

**测试时间**：2026-08-31 04:15 (UTC+8)
**Tester Agent ID**：tester

## 结果：PASS

## 验收标准逐条验证

| # | 标准 | 结果 | 说明 |
|---|------|------|------|
| 1 | [AC-F007-01] 用户在练习页逐题选择答案并提交，每题提交后立即看到对错与解释；全部答完后可进入考试入口（Mock 跳转） | PASS | `PracticePage`：选选项→「提交本题」调 `submitPracticeAnswer`；反馈文案「正确。」/「错误。」紧接 `explanation`（`.ok`/`.err`）；末题「完成练习」调 `completePracticeSession` 后 `router.push('/today')`。`planDays` 在 `mock-practice-status=completed` 时派生 `exam`（`can_start_exam=true`），今日页主按钮「开始今日考试」可点并跳转 `/today/exam` 占位（考试完整页属 T-008，不因此 FAIL） |
| 2 | [AC-F007-02] Mock 练习未完成时，返回今日任务页「开始今日考试」仍为禁用 | PASS | 开练/作答中写入 `mock-practice-status=in_progress`→`resolveScene`=`examoff`：`can_start_exam=false`；`TodayPage` `showExamEntry` 为真，`#exam-btn` 硬编码 `disabled`，旁注「请先完成今日练习」 |
| 3 | [AC-F007-03] 页面仅展示今日练习题，不提供补做其他日期练习的入口 | PASS | 练习页无日期选择/补做入口；`startPracticeSession` 仅用今日 `plan_day_id`；Mock 非今日 id → 403「只能完成今天的练习」 |
| 4 | [视觉] 题目卡片布局、正确/错误色值与全部中文文案与 `docs/prototypes/index.html` 练习视图一致 | PASS | 对照 `pagePractice`：卡片 `max-width:720px`；进度「第 N 题 / 共 2 题 · 练习（提交后可见解析）」；按钮「提交本题 / 下一题 / 完成练习」；题干与选项文案跟原型 `practiceItems`；正确色 Primary `#0F766E`（`.ok`）、错误色 `#B91C1C`（`.err`）；无擅自添加的 `[Mock]` |

## 技术检查逐条验证

| # | 检查项 | 结果 | 说明 |
|---|--------|------|------|
| 1 | Typecheck passes | PASS | 独立执行 `npm run type-check`（`vue-tsc --noEmit -p tsconfig.app.json`）退出码 0 |
| 2 | Lint passes | PASS | 独立执行 `npm run lint`（`eslint .`）退出码 0 |
| 3 | 样式取值与 `docs/prototypes/design-tokens.md` 逐项一致 | PASS | `app.css`：Off-Black `#18181B`、Primary `#0F766E`、危险 `#B91C1C`、圆角 8px、内容宽 1120、间距 8/16/24/32、顶栏 56px、Outfit/Inter；与取值表及原型 CSS 一致；`.ok` 13px 跟原型 |
| 4 | Mock 数据格式与 `docs/api-contracts.md` API-F007 系列一致 | PASS | `PracticeSessionRead` / `PracticeAnswerResult` 字段为契约子集；响应不含 `correct_answer`；未作答 `explanation`/`user_answer`/`is_correct` 为 null；信封 `code:200/message:ok`；错误文案「只能完成今天的练习」「该题已提交」「请先完成今日练习」与契约一致 |
| 5 | 不发起真实后端 HTTP 请求 | PASS | `VITE_USE_MOCK=true`；`services/practiceSessions.ts` Mock 分支仅调 `frontend/src/mocks/practiceSessions.ts`；无真实 Key；报告未写入明文凭证 |

## 产物存在性抽检

Developer 声明产出路径均存在：`pages/PracticePage.vue`、`types/practiceSession.ts`、`mocks/practiceSessions.ts`、`services/practiceSessions.ts`、`mocks/index.ts`（已导出练习 Mock）、`mocks/planDays.ts`（练习进度联动）、`router/index.ts`（`/today/practice`）、`styles/app.css`（`.opt`）、`components/AppHeader.vue`（`/today/*` 高亮）、`.sdd/experience.md`（T-007 经验已追加）。

无硬编码真实 Key；未宣称真实后端/LLM 联调。

## 规范对照（rules_files）

- Vue3 + TS + Router + Axios 单一实例：符合
- Mock 集中于 `frontend/src/mocks/`，响应显式 DTO map：符合
- 练习页中文文案跟 `pagePractice`，不擅自加 `[Mock]`：符合
- `frontendIntegration.required=false`：未要求真实后端
- 完成练习回今日可考试态再跳考试占位：符合任务边界（考试完整页属 T-008）
