# F-005 确认学习计划实施计划

## 1. 追踪信息

- Feature：F-005
- Spec：docs/features/F-005-confirm-study-plan/spec.md
- Spec 版本：1
- 依赖 Feature：F-004
- Data Model：study_plans、plan_days、learning_goals
- API：API-F005-01～API-F005-04
- 原型：docs/prototypes/index.html 学习计划确认

## 2. 实现策略

- 前端实现路径：`PlanConfirmPage.vue` 题量校验
- 后端实现路径：study_plans.py；Plugin `generate_study_plan`
- 状态管理：plan store
- 数据持久化：draft → active
- 外部服务：百炼拆计划
- 权限与安全：BR-002 单 active

## 3. 影响范围

| 层级 | 预计模块/目录 | 变更目的 | 禁止影响 |
|---|---|---|---|
| 后端 | study_plans | 生效计划 | 不改已打卡日 |
| 前端 | 数值调节 | 越界禁用确认 | 不做出题 |

## 4. 内部 Task 候选

| Task 候选 | 类型 | 产出 | 依赖 | 覆盖 AC |
|---|---|---|---|---|
| 后端草案与确认 | backend | 四 API | F-004 已纳入条目 | AC-F005-01/02/03 |
| 前端计划页 | frontend | 越界提示 | Mock | 全部 |
| 前端真实联调 | frontend/integration | 确认后进今日 | 后端 | AC-F005-01 |
| Feature 测试 | test | pytest | 后端 | auto |

## 5. 开发规范引用

- 规范集：harness-core/specification/default/
- 前端任务：specification/default/frontend/ + shared/
- 后端任务：specification/default/backend/（含 plugin.md）+ shared/

## 6. AC → 测试映射

| AC | 验证类型 | 测试层级 | 计划测试路径 | 确定性命令 | CI 门禁 |
|---|---|---|---|---|---|
| AC-F005-01 | agent | 联调 | 确认后计划 active | 无完整 auto | 不伪装 auto |
| AC-F005-02 | auto | API | backend/tests/features/f005/test_plan.py | python3 -m pytest backend/tests/features/f005 --timeout=120 | required |
| AC-F005-03 | auto | API | 同上 | 同上 | required |

## 7. 外部服务与测试权限

| 服务 | 配置字段 | Tester 权限 | 缺失时策略 | 可否宣称完整通过 |
|---|---|---|---|---|
| 百炼 | LLM_API_KEY | 可用 Key | 草案失败可重试；Mock 仅测越界 | agent 项否 |

## 8. 风险、迁移与回滚

- 风险：拆日质量差
- 数据迁移：study_plans、plan_days
- 回滚：放弃计划（F-010）

## 9. Definition of Done

- [ ] Spec 中全部 AC 有验证路径
- [ ] 物理数据与 API 契约已引用
- [ ] 内部 Task 候选覆盖完整纵向闭环
- [ ] 自动化测试路径和 CI 门禁明确
- [ ] 手工 / Agent / 外部服务验收没有伪装成自动通过
- [ ] 没有复制 harness-core 开发规范
