# F-009 回顾进度与历史报告实施计划

## 1. 追踪信息

- Feature：F-009
- Spec：docs/features/F-009-review-progress/spec.md
- Spec 版本：1
- 依赖 Feature：F-005
- Data Model：plan_days、checkin_records、checkin_reports、study_plans
- API：API-F009-01、API-F009-02、API-F009-03
- 原型：docs/prototypes/index.html 进度日历

## 2. 实现策略

- 前端实现路径：`ProgressPage.vue` 月历网格；漏打详情无补打卡按钮
- 后端实现路径：checkin_records.py、plan_days 按日详情；missed 为派生
- 状态管理：progress store
- 数据持久化：只读
- 外部服务：无
- 权限与安全：仅本人日历

## 3. 影响范围

| 层级 | 预计模块/目录 | 变更目的 | 禁止影响 |
|---|---|---|---|
| 前端 | ProgressPage | 日历与报告回看 | 无补打卡 |
| 后端 | progress 查询 | 派生漏打 | 不改写打卡记录 |

## 4. 内部 Task 候选

| Task 候选 | 类型 | 产出 | 依赖 | 覆盖 AC |
|---|---|---|---|---|
| 后端日历 | backend | 三 API | 计划日 | AC-F009-01/02/03 |
| 前端进度页 | frontend | 月历交互 | Mock | 全部 |
| 前端真实联调 | frontend/integration | 打开历史报告 | 后端 | AC-F009-02 |
| Feature 测试 | test | pytest | 后端 | auto |

## 5. 开发规范引用

- 规范集：harness-core/specification/default/
- 前端任务：specification/default/frontend/ + shared/
- 后端任务：specification/default/backend/ + shared/

## 6. AC → 测试映射

| AC | 验证类型 | 测试层级 | 计划测试路径 | 确定性命令 | CI 门禁 |
|---|---|---|---|---|---|
| AC-F009-01 | auto | API | backend/tests/features/f009/test_progress.py | python3 -m pytest backend/tests/features/f009 --timeout=120 | required |
| AC-F009-02 | auto | API | 同上 | 同上 | required |
| AC-F009-03 | auto | API | 同上 | 同上 | required |

## 7. 外部服务与测试权限

| 服务 | 配置字段 | Tester 权限 | 缺失时策略 | 可否宣称完整通过 |
|---|---|---|---|---|
| 无 | — | — | — | 是 |

## 8. 风险、迁移与回滚

- 风险：时区切日错误
- 数据迁移：无新写表
- 回滚：无

## 9. Definition of Done

- [ ] Spec 中全部 AC 有验证路径
- [ ] 物理数据与 API 契约已引用
- [ ] 内部 Task 候选覆盖完整纵向闭环
- [ ] 自动化测试路径和 CI 门禁明确
- [ ] 手工 / Agent / 外部服务验收没有伪装成自动通过
- [ ] 没有复制 harness-core 开发规范
