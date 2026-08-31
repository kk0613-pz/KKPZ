# F-001 学习者注册实施计划

## 1. 追踪信息

- Feature：F-001
- Spec：docs/features/F-001-learner-register/spec.md
- Spec 版本：1
- 依赖 Feature：无
- Data Model：docs/data-model.md `learners`
- API：API-F001-01
- 原型：docs/prototypes/index.html 注册视图

## 2. 实现策略

- 前端实现路径：`frontend/src/pages/RegisterPage.vue` + `services/learners.ts`
- 后端实现路径：`backend/src/api/routes/learners.py` + 注册 Service
- 状态管理：无（成功后跳转登录）
- 数据持久化：`learners` 表，bcrypt 哈希
- 外部服务：无
- 权限与安全：无令牌；禁止明文存密码

## 3. 影响范围

| 层级 | 预计模块/目录 | 变更目的 | 禁止影响 |
|---|---|---|---|
| 前端 | pages、services、router | 注册页 | 不改打卡页 |
| 后端 | api/routes/learners.py、repositories | 创建账号 | 不引入 dashscope SDK |

## 4. 内部 Task 候选

| Task 候选 | 类型 | 产出 | 依赖 | 覆盖 AC |
|---|---|---|---|---|
| 后端注册 | backend | API、单测 | 库表 learners | AC-F001-01/02/03 |
| 前端注册页 | frontend | 页面与校验 | Mock 契约 | AC-F001-01/02/03 |
| 前端真实联调 | frontend/integration | VITE_USE_MOCK=false | 后端注册 | AC-F001-01/02/03 |
| Feature 测试 | test | pytest | 后端 | 全部 auto |

## 5. 开发规范引用

- 规范集：harness-core/specification/default/
- 前端任务：specification/default/frontend/（tech-stack / api-client / mock / style）+ shared/
- 后端任务：specification/default/backend/（tech-stack / layers / api-design / error-handling）+ shared/

## 6. AC → 测试映射

| AC | 验证类型 | 测试层级 | 计划测试路径 | 确定性命令 | CI 门禁 |
|---|---|---|---|---|---|
| AC-F001-01 | auto | API | backend/tests/features/f001/test_register.py | python3 -m pytest backend/tests/features/f001 --timeout=120 | required |
| AC-F001-02 | auto | API | 同上 | 同上 | required |
| AC-F001-03 | auto | API | 同上 | 同上 | required |

## 7. 外部服务与测试权限

| 服务 | 配置字段 | Tester 权限 | 缺失时策略 | 可否宣称完整通过 |
|---|---|---|---|---|
| 无 | — | — | — | 是（本 Feature 无外部服务） |

## 8. 风险、迁移与回滚

- 风险：用户名枚举
- 数据迁移：init_db 建 learners
- 向后兼容：无存量
- 回滚边界：删测试账号即可

## 9. Definition of Done

- [ ] Spec 中全部 AC 有验证路径
- [ ] 物理数据与 API 契约已引用
- [ ] 内部 Task 候选覆盖完整纵向闭环
- [ ] 自动化测试路径和 CI 门禁明确
- [ ] 手工 / Agent / 外部服务验收没有伪装成自动通过
- [ ] 没有复制 harness-core 开发规范
