# F-006 生成每日题目实施计划

## 1. 追踪信息

- Feature：F-006
- Spec：docs/features/F-006-generate-questions/spec.md
- Spec 版本：1
- 依赖 Feature：F-005
- Data Model：plan_days、knowledge_points、questions
- API：API-F006-01、API-F006-02、API-F006-03
- 原型：docs/prototypes/index.html 今日任务出题态

## 2. 实现策略

- 前端实现路径：TodayPage 根据 TodayPlanDayStatus 展示就绪/失败/重试
- 后端实现路径：plan_days.py；Plugin `generate_daily_questions`；过滤空答案题
- 状态管理：today store
- 数据持久化：questions.correct_answer_json 必填才 ready
- 外部服务：百炼出题
- 权限与安全：已打卡日禁止重生

## 3. 影响范围

| 层级 | 预计模块/目录 | 变更目的 | 禁止影响 |
|---|---|---|---|
| 后端 | questions 生成 | 题库就绪 | 不改已打卡日题目 |
| 前端 | 今日任务主按钮 | 可练习/重试 | 不显示无答案题 |

## 4. 内部 Task 候选

| Task 候选 | 类型 | 产出 | 依赖 | 覆盖 AC |
|---|---|---|---|---|
| 后端出题 | backend | 三 API + Plugin | active 计划 | AC-F006-01/02/03 |
| 前端今日态 | frontend | 出题中/失败/就绪 | Mock | AC-F006-01/03 |
| 前端真实联调 | frontend/integration | 真实出题 | LLM | AC-F006-01 |
| Feature 测试 | test | pytest Mock LLM | 后端 | auto |

## 5. 开发规范引用

- 规范集：harness-core/specification/default/
- 前端任务：specification/default/frontend/ + shared/
- 后端任务：specification/default/backend/（含 plugin.md）+ shared/

## 6. AC → 测试映射

| AC | 验证类型 | 测试层级 | 计划测试路径 | 确定性命令 | CI 门禁 |
|---|---|---|---|---|---|
| AC-F006-01 | agent | 联调 | 就绪后可练习 | 无完整 auto | 不伪装 auto |
| AC-F006-02 | auto | API | backend/tests/features/f006/test_questions.py | python3 -m pytest backend/tests/features/f006 --timeout=120 | required |
| AC-F006-03 | auto | API | 同上 | 同上 | required |

## 7. 外部服务与测试权限

| 服务 | 配置字段 | Tester 权限 | 缺失时策略 | 可否宣称完整通过 |
|---|---|---|---|---|
| 百炼 | LLM_API_KEY | 可用 Key | 失败停在重试 | agent 项否 |

## 8. 风险、迁移与回滚

- 风险：错题/错答案
- 数据迁移：knowledge_points、questions
- 回滚：清空该 plan_day 题目并 failed

## 9. Definition of Done

- [ ] Spec 中全部 AC 有验证路径
- [ ] 物理数据与 API 契约已引用
- [ ] 内部 Task 候选覆盖完整纵向闭环
- [ ] 自动化测试路径和 CI 门禁明确
- [ ] 手工 / Agent / 外部服务验收没有伪装成自动通过
- [ ] 没有复制 harness-core 开发规范
