# F-002 学习者登录实施计划

## 1. 追踪信息

- Feature：F-002
- Spec：docs/features/F-002-learner-login/spec.md
- Spec 版本：1
- 依赖 Feature：F-001
- Data Model：docs/data-model.md `learners`
- API：API-F002-01、API-F002-03
- 原型：docs/prototypes/index.html 登录视图

## 2. 实现策略

- 前端实现路径：`LoginPage.vue`、Pinia `auth` store、路由守卫
- 后端实现路径：`POST /api/learners/login`、`GET /api/learners/me`、`deps.get_current_learner`
- 状态管理：Pinia 保存 token（内存 + 本地约定，不写真实密钥进 docs）
- 数据持久化：只读 learners
- 外部服务：无
- 权限与安全：JWT HMAC；受保护路由 Depends

## 3. 影响范围

| 层级 | 预计模块/目录 | 变更目的 | 禁止影响 |
|---|---|---|---|
| 前端 | router 守卫、stores/auth | 进入本人空间 | 不展示他人数据 |
| 后端 | deps.py、learners.py | 鉴权 | 不用全局 AuthMiddleware |

## 4. 内部 Task 候选

| Task 候选 | 类型 | 产出 | 依赖 | 覆盖 AC |
|---|---|---|---|---|
| 后端登录与 me | backend | API、JWT | F-001 | AC-F002-01/02/03 |
| 前端登录与守卫 | frontend | 页面、拦截 | Mock | AC-F002-01/02/03 |
| 前端真实联调 | frontend/integration | 带令牌请求 | 后端 | 全部 |
| Feature 测试 | test | pytest | 后端 | auto AC |

## 5. 开发规范引用

- 规范集：harness-core/specification/default/
- 前端任务：specification/default/frontend/ + shared/
- 后端任务：specification/default/backend/ + shared/

## 6. AC → 测试映射

| AC | 验证类型 | 测试层级 | 计划测试路径 | 确定性命令 | CI 门禁 |
|---|---|---|---|---|---|
| AC-F002-01 | auto | API | backend/tests/features/f002/test_login.py | python3 -m pytest backend/tests/features/f002 --timeout=120 | required |
| AC-F002-02 | auto | API | 同上 | 同上 | required |
| AC-F002-03 | auto | API | 同上 | 同上 | required |

## 7. 外部服务与测试权限

| 服务 | 配置字段 | Tester 权限 | 缺失时策略 | 可否宣称完整通过 |
|---|---|---|---|---|
| 无 | SECRET_KEY | 本地 .env | 无法签发令牌则 BLOCKED | 否（缺密钥不能宣称登录完成） |

## 8. 风险、迁移与回滚

- 风险：令牌泄露
- 数据迁移：无新表
- 回滚：使 SECRET_KEY 轮换失效旧令牌

## 9. Definition of Done

- [ ] Spec 中全部 AC 有验证路径
- [ ] 物理数据与 API 契约已引用
- [ ] 内部 Task 候选覆盖完整纵向闭环
- [ ] 自动化测试路径和 CI 门禁明确
- [ ] 手工 / Agent / 外部服务验收没有伪装成自动通过
- [ ] 没有复制 harness-core 开发规范
