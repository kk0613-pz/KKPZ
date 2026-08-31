# F-008 完成当日考试并打卡实施计划

## 1. 追踪信息

- Feature：F-008
- Spec：docs/features/F-008-daily-exam-checkin/spec.md
- Spec 版本：1
- 依赖 Feature：F-007
- Data Model：exams、exam_answers、checkin_reports、checkin_records、plan_days、study_plans
- API：API-F008-01～API-F008-05
- 原型：docs/prototypes/index.html 今日考试、打卡报告

## 2. 实现策略

- 前端实现路径：`ExamPage.vue` 无解析；`ReportPage.vue` 只读
- 后端实现路径：exams.py、checkin_reports.py；客观题本地评分；Plugin `generate_checkin_report` 只写文案
- 状态管理：exam / report store
- 数据持久化：报告成功才写 checkin_records 并将 plan_day checked_in
- 外部服务：百炼生成薄弱点与明日预告
- 权限与安全：考试 DTO 不含答案；同日不重复打卡

## 3. 影响范围

| 层级 | 预计模块/目录 | 变更目的 | 禁止影响 |
|---|---|---|---|
| 后端 | exams + reports | 打卡闭环 | 报告失败不得标已打卡 |
| 前端 | 考试/报告 | 无二次打卡按钮 | 不分享 |

## 4. 内部 Task 候选

| Task 候选 | 类型 | 产出 | 依赖 | 覆盖 AC |
|---|---|---|---|---|
| 后端考试与打卡 | backend | 五 API + Plugin | 练习完成 | AC-F008-01/02/03/04 |
| 前端考试报告 | frontend | 无解析、报告页 | Mock | AC-F008-01/02/03 |
| 前端真实联调 | frontend/integration | 交卷出报告 | LLM | AC-F008-01 |
| Feature 测试 | test | pytest Mock 报告失败 | 后端 | auto |

## 5. 开发规范引用

- 规范集：harness-core/specification/default/
- 前端任务：specification/default/frontend/ + shared/
- 后端任务：specification/default/backend/（含 plugin.md）+ shared/

## 6. AC → 测试映射

| AC | 验证类型 | 测试层级 | 计划测试路径 | 确定性命令 | CI 门禁 |
|---|---|---|---|---|---|
| AC-F008-01 | agent | 联调 | 交卷出报告并打卡 | 无完整 auto | 不伪装 auto |
| AC-F008-02 | auto | API | backend/tests/features/f008/test_exam.py | python3 -m pytest backend/tests/features/f008 --timeout=120 | required |
| AC-F008-03 | auto | API | 同上 | 同上 | required |
| AC-F008-04 | auto | API | 同上 | 同上 | required |

## 7. 外部服务与测试权限

| 服务 | 配置字段 | Tester 权限 | 缺失时策略 | 可否宣称完整通过 |
|---|---|---|---|---|
| 百炼 | LLM_API_KEY | 可用 Key | 报告失败不打卡 | agent 项否 |

## 8. 风险、迁移与回滚

- 风险：报告失败劝退
- 数据迁移：exams、checkin_* 
- 回滚：不得删除已打卡记录；失败态可重试报告

## 9. Definition of Done

- [ ] Spec 中全部 AC 有验证路径
- [ ] 物理数据与 API 契约已引用
- [ ] 内部 Task 候选覆盖完整纵向闭环
- [ ] 自动化测试路径和 CI 门禁明确
- [ ] 手工 / Agent / 外部服务验收没有伪装成自动通过
- [ ] 没有复制 harness-core 开发规范
