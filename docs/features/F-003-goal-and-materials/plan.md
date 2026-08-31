# F-003 建立学习目标与资料实施计划

## 1. 追踪信息

- Feature：F-003
- Spec：docs/features/F-003-goal-and-materials/spec.md
- Spec 版本：1
- 依赖 Feature：F-002
- Data Model：learning_goals、materials、study_plans
- API：API-F003-01、API-F003-02、API-F003-03、API-F003-04、API-F003-05
- 原型：docs/prototypes/index.html 目标与资料向导

## 2. 实现策略

- 前端实现路径：`SetupPage.vue`，文件上传走 multipart
- 后端实现路径：learning_goals.py、materials.py、study_plans.py（active 查询）
- 状态管理：setup store 保存当前 goal_id
- 数据持久化：UPLOAD_DIR 落盘文档；书名只存标题
- 外部服务：无（解析在 F-004）
- 权限与安全：仅本人；文档不跨人

## 3. 影响范围

| 层级 | 预计模块/目录 | 变更目的 | 禁止影响 |
|---|---|---|---|
| 前端 | pages/SetupPage.vue | 向导 | 不发明放弃流程 |
| 后端 | materials 上传 | 资料入库 | 不解析全书 |

## 4. 内部 Task 候选

| Task 候选 | 类型 | 产出 | 依赖 | 覆盖 AC |
|---|---|---|---|---|
| 后端目标与资料 | backend | 五个 API | 鉴权 | AC-F003-01/02/03 |
| 前端向导 | frontend | 表单与禁用态 | Mock | 全部 |
| 前端真实联调 | frontend/integration | 上传真实文件 | 后端 | AC-F003-01/02 |
| Feature 测试 | test | pytest | 后端 | auto |

## 5. 开发规范引用

- 规范集：harness-core/specification/default/
- 前端任务：specification/default/frontend/ + shared/
- 后端任务：specification/default/backend/ + shared/

## 6. AC → 测试映射

| AC | 验证类型 | 测试层级 | 计划测试路径 | 确定性命令 | CI 门禁 |
|---|---|---|---|---|---|
| AC-F003-01 | auto | API | backend/tests/features/f003/test_setup.py | python3 -m pytest backend/tests/features/f003 --timeout=120 | required |
| AC-F003-02 | auto | API | 同上 | 同上 | required |
| AC-F003-03 | auto | API | 同上 | 同上 | required |

## 7. 外部服务与测试权限

| 服务 | 配置字段 | Tester 权限 | 缺失时策略 | 可否宣称完整通过 |
|---|---|---|---|---|
| 无 | UPLOAD_DIR | 可写 data/uploads | 上传失败则本 Feature FAIL | 否（上传不通不能过） |

## 8. 风险、迁移与回滚

- 风险：内部文档泄露
- 数据迁移：建表 + uploads 目录
- 回滚：删除该 learner 的 goals/materials

## 9. Definition of Done

- [ ] Spec 中全部 AC 有验证路径
- [ ] 物理数据与 API 契约已引用
- [ ] 内部 Task 候选覆盖完整纵向闭环
- [ ] 自动化测试路径和 CI 门禁明确
- [ ] 手工 / Agent / 外部服务验收没有伪装成自动通过
- [ ] 没有复制 harness-core 开发规范
