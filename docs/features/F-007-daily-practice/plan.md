# F-007 完成当日练习实施计划

## 1. 追踪信息

- Feature：F-007
- Spec：docs/features/F-007-daily-practice/spec.md
- Spec 版本：1
- 依赖 Feature：F-006
- Data Model：practice_sessions、practice_answers、questions
- API：API-F007-01～API-F007-04
- 原型：docs/prototypes/index.html 今日练习

## 2. 实现策略

- 前端实现路径：`PracticePage.vue` 逐题提交后展示解析
- 后端实现路径：practice_sessions.py；本地比对 correct_answer
- 状态管理：practice store
- 数据持久化：session + answers
- 外部服务：无
- 权限与安全：拒绝非今日 plan_day；考试入口由 today 状态机锁定

## 3. 影响范围

| 层级 | 预计模块/目录 | 变更目的 | 禁止影响 |
|---|---|---|---|
| 前端 | PracticePage | 解析反馈 | 无日历换日 |
| 后端 | practice_sessions | 完成才解锁考试 | 不写打卡记录 |

## 4. 内部 Task 候选

| Task 候选 | 类型 | 产出 | 依赖 | 覆盖 AC |
|---|---|---|---|---|
| 后端练习 | backend | 四 API | 题目就绪 | AC-F007-01/02/03 |
| 前端练习页 | frontend | 提交解析 | Mock | AC-F007-01 |
| 前端真实联调 | frontend/integration | 练完考试可用 | 后端 | AC-F007-01/02 |
| Feature 测试 | test | pytest | 后端 | auto |

## 5. 开发规范引用

- 规范集：harness-core/specification/default/
- 前端任务：specification/default/frontend/ + shared/
- 后端任务：specification/default/backend/ + shared/

## 6. AC → 测试映射

| AC | 验证类型 | 测试层级 | 计划测试路径 | 确定性命令 | CI 门禁 |
|---|---|---|---|---|---|
| AC-F007-01 | auto | API | backend/tests/features/f007/test_practice.py | python3 -m pytest backend/tests/features/f007 --timeout=120 | required |
| AC-F007-02 | auto | API | 同上 | 同上 | required |
| AC-F007-03 | auto | API | 同上 | 同上 | required |

## 7. 外部服务与测试权限

| 服务 | 配置字段 | Tester 权限 | 缺失时策略 | 可否宣称完整通过 |
|---|---|---|---|---|
| 无 | — | — | — | 是（题目已由 F-006 备好） |

## 8. 风险、迁移与回滚

- 风险：中途退出进度丢失
- 数据迁移：practice_sessions、practice_answers
- 回滚：删除当日 session

## 9. Definition of Done

- [ ] Spec 中全部 AC 有验证路径
- [ ] 物理数据与 API 契约已引用
- [ ] 内部 Task 候选覆盖完整纵向闭环
- [ ] 自动化测试路径和 CI 门禁明确
- [ ] 手工 / Agent / 外部服务验收没有伪装成自动通过
- [ ] 没有复制 harness-core 开发规范
