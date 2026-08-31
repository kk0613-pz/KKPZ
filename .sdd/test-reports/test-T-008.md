# 测试报告：T-008 今日考试前端 Mock

**测试时间**：2026-08-31 04:27 (UTC+8)
**Tester Agent ID**：tester

## 结果：PASS

## 验收标准逐条验证

| # | 标准 | 结果 | 说明 |
|---|------|------|------|
| 1 | [AC-F008-01] 用户在考试页答完全部题目并提交整卷，页面跳转到打卡报告（Mock） | PASS | `ExamPage`：全部选题后「提交试卷」调 `submitExam`；`report_status=ready` 且 `checkin_status=checked_in` 时 `router.push('/today/report')`。报告完整页属 T-009，当前为 `AuthPlaceholderPage` 占位，按任务边界不因此 FAIL |
| 2 | [AC-F008-02] 用户在考试进行中查看题目时，不展示参考答案、对错或解释 | PASS | `ExamQuestionRead` / `toQuestionRead` 不含 `correct_answer`/`explanation`/`is_correct`；模板仅渲染题干与选项选中态，无解析区；提示文案为原型「考试 · 提交前看不到对错与解释」 |
| 3 | [AC-F008-03] Mock 已打卡场景下再次提交，页面仍展示已有报告、不新增打卡提示 | PASS | `?done=1` 或已 `checked_in` 会话下再提交：`mockSubmitExam` 早退返回同一 `checkin_report_id`，不新增打卡；页面无「新增打卡」类提示，跳转 `/today/report` 占位回看（报告内容属 T-009） |
| 4 | [视觉] 考试题布局、配色与全部中文文案与 `docs/prototypes/index.html` 考试视图一致 | PASS | 对照 `pageExam`/`pageExamFail`：卡片 `max-width:720px`；提示「考试 · 提交前看不到对错与解释」；题干 `第 N 题　`（全角空格）；按钮「提交试卷」；旁注「请答完所有题目」；失败横幅「报告未生成，今日尚未打卡。」+ 正文与「重试生成报告」一致；选项仅 `text` 无 A/B/C 前缀；无擅自添加的 `[Mock]`；`--danger-soft #FEF2F2` 跟原型 |

## 技术检查逐条验证

| # | 检查项 | 结果 | 说明 |
|---|--------|------|------|
| 1 | Typecheck passes | PASS | 独立执行 `npm run type-check`（`vue-tsc --noEmit -p tsconfig.app.json`）退出码 0 |
| 2 | Lint passes | PASS | 独立执行 `npm run lint`（`eslint .`）退出码 0 |
| 3 | 样式取值与 `docs/prototypes/design-tokens.md` 逐项一致 | PASS | `app.css`：Off-Black `#18181B`、Primary `#0F766E`、危险 `#B91C1C`、圆角 8px、内容宽 1120、间距 8/16/24/32、顶栏 56px、Outfit/Inter；失败横幅 `#FEF2F2` 跟原型（不在取值表内，与既有页一致） |
| 4 | Mock 数据格式与 `docs/api-contracts.md` API-F008-01～API-F008-03 一致 | PASS | `ExamRead`/`ExamSubmitResult` 字段为契约子集；题目响应不含答案/解释；信封 `code:200/message:ok`；未答完 400「请答完所有题目」；练习未完成 409「请先完成今日练习」；报告失败 `failed`+`not_checked_in`+`null`；已打卡再提交仍 `checked_in` |
| 5 | 不发起真实后端 HTTP 请求；不调用真实 LLM | PASS | `VITE_USE_MOCK=true`；`services/exams.ts` Mock 分支仅调 `frontend/src/mocks/exams.ts`；无真实 Key；未宣称真实后端/LLM |

## 产物存在性抽检

Developer 声明产出路径均存在：`pages/ExamPage.vue`、`types/exam.ts`、`mocks/exams.ts`、`services/exams.ts`、`mocks/index.ts`（已导出考试 Mock）、`mocks/planDays.ts`（`mock-checkin-status` 联动）、`router/index.ts`（`/today/exam` + `/today/report` 占位）、`.sdd/experience.md`（T-008 经验已追加）。

无硬编码真实 Key；未宣称真实后端/LLM 联调。未实现 API-F008-04/05（属 T-009，正确）。

## 规范对照（rules_files）

- Vue3 + TS + Router + Axios 单一实例：符合
- Mock 集中于 `frontend/src/mocks/`，响应显式 DTO map：符合
- 考试页中文文案跟 `pageExam`/`pageExamFail`，不擅自加 `[Mock]`：符合
- `frontendIntegration.required=false`：未要求真实后端/真实 LLM
- 交卷成功跳转报告占位：符合任务边界（完整报告页属 T-009）
