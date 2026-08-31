# F-010 放弃进行中的计划实施计划

## 1. 追踪信息

- Feature：F-010
- Spec：docs/features/F-010-abandon-plan/spec.md
- Spec 版本：1
- 依赖 Feature：F-005
- Data Model：study_plans、plan_days、checkin_reports
- API：API-F010-01、API-F010-02
- 原型：docs/prototypes/index.html 放弃计划确认层
- 纯前端 AC：AC-F010-03 取消不请求后端

## 2. 实现策略

- 前端实现路径：对话框；取消只关层；确认才 POST abandon
- 后端实现路径：study_plans abandon-preview 与 abandon
- 状态管理：关闭后清 today store，跳转向导
- 数据持久化：active → abandoned；未完成日 closed；报告保留
- 外部服务：无
- 权限与安全：confirmed 必须 true；仅本人

## 3. 影响范围

| 层级 | 预计模块/目录 | 变更目的 | 禁止影响 |
|---|---|---|---|
| 前端 | 对话框 | 二次确认 | 取消不得调 abandon |
| 后端 | abandon | 关闭未完成日 | 不删历史报告 |

## 4. 内部 Task 候选

| Task 候选 | 类型 | 产出 | 依赖 | 覆盖 AC |
|---|---|---|---|---|
| 后端放弃 | backend | 两 API | active 计划 | AC-F010-01/02 |
| 前端对话框 | frontend | 取消/确认 | Mock | AC-F010-01/03 |
| 前端真实联调 | frontend/integration | 放弃后可新建 | 后端 | AC-F010-01/02 |
| Feature 测试 | test | pytest | 后端 | auto |

## 5. 开发规范引用

- 规范集：harness-core/specification/default/
- 前端任务：specification/default/frontend/ + shared/
- 后端任务：specification/default/backend/ + shared/

## 6. AC → 测试映射

| AC | 验证类型 | 测试层级 | 计划测试路径 | 确定性命令 | CI 门禁 |
|---|---|---|---|---|---|
| AC-F010-01 | auto | API | backend/tests/features/f010/test_abandon.py | python3 -m pytest backend/tests/features/f010 --timeout=120 | required |
| AC-F010-02 | auto | API | 同上 | 同上 | required |
| AC-F010-03 | auto | 前端/Agent | 取消不发请求 | Agent 点取消 | 不标 pytest 全过代替 |

## 7. 外部服务与测试权限

| 服务 | 配置字段 | Tester 权限 | 缺失时策略 | 可否宣称完整通过 |
|---|---|---|---|---|
| 无 | — | — | — | auto 项是；AC-F010-03 需界面确认 |

## 8. 风险、迁移与回滚

- 风险：误放弃
- 数据迁移：无新表
- 回滚：放弃不可逆（Spec）

## 9. Definition of Done

- [ ] Spec 中全部 AC 有验证路径
- [ ] 物理数据与 API 契约已引用
- [ ] 内部 Task 候选覆盖完整纵向闭环
- [ ] 自动化测试路径和 CI 门禁明确
- [ ] 手工 / Agent / 外部服务验收没有伪装成自动通过
- [ ] 没有复制 harness-core 开发规范
