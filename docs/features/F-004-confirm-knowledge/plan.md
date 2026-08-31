# F-004 整理并确认知识要点实施计划

## 1. 追踪信息

- Feature：F-004
- Spec：docs/features/F-004-confirm-knowledge/spec.md
- Spec 版本：1
- 依赖 Feature：F-003
- Data Model：knowledge_items、materials、learning_goals
- API：API-F004-01～API-F004-05
- 原型：docs/prototypes/index.html 知识要点确认

## 2. 实现策略

- 前端实现路径：`KnowledgeConfirmPage.vue` 三列
- 后端实现路径：knowledge_items.py；Plugin `organize_knowledge`
- 状态管理：knowledge store
- 数据持久化：knowledge_items；extracted_text 截断
- 外部服务：百炼 LLM；行业检索 enable_search
- 权限与安全：httpx trust_env=False；禁止全书原文

## 3. 影响范围

| 层级 | 预计模块/目录 | 变更目的 | 禁止影响 |
|---|---|---|---|
| 后端 | plugins/organize_knowledge | 整理 | 不引入 dashscope SDK |
| 前端 | 三列确认 | 剔除纳入 | 不增加研究工作台 |

## 4. 内部 Task 候选

| Task 候选 | 类型 | 产出 | 依赖 | 覆盖 AC |
|---|---|---|---|---|
| 文档提取与 Plugin | backend | 整理 API | LLM Key | AC-F004-01/02/03/04 |
| 前端确认页 | frontend | 三列与重试 | Mock | 全部 |
| 前端真实联调 | frontend/integration | 真实整理 | 后端+LLM | agent AC |
| Feature 测试 | test | pytest（Mock LLM） | 后端 | auto；external 另标 |

## 5. 开发规范引用

- 规范集：harness-core/specification/default/
- 前端任务：specification/default/frontend/ + shared/
- 后端任务：specification/default/backend/（含 plugin.md）+ shared/

## 6. AC → 测试映射

| AC | 验证类型 | 测试层级 | 计划测试路径 | 确定性命令 | CI 门禁 |
|---|---|---|---|---|---|
| AC-F004-01 | agent | 联调 | 手工/Agent 走确认页 | 无确定性自动全过 | 不伪装 auto |
| AC-F004-02 | agent | 联调 | 检查书名摘要与拒原文 | 无 | 不伪装 auto |
| AC-F004-03 | agent | 联调 | 无来源条目过滤 | 无 | 不伪装 auto |
| AC-F004-04 | auto | API | backend/tests/features/f004/test_organize.py | python3 -m pytest backend/tests/features/f004 --timeout=120 | required（Mock LLM 失败态） |

## 7. 外部服务与测试权限

| 服务 | 配置字段 | Tester 权限 | 缺失时策略 | 可否宣称完整通过 |
|---|---|---|---|---|
| 百炼 | LLM_API_KEY、LLM_BASE_URL、LLM_MODEL | 可用 Key | Mock/fallback；报告须写明未真实检索 | 否 |

## 8. 风险、迁移与回滚

- 风险：幻觉、版权擦边、检索失败
- 数据迁移：knowledge_items
- 回滚：删除该 goal 的条目，保留资料

## 9. Definition of Done

- [ ] Spec 中全部 AC 有验证路径
- [ ] 物理数据与 API 契约已引用
- [ ] 内部 Task 候选覆盖完整纵向闭环
- [ ] 自动化测试路径和 CI 门禁明确
- [ ] 手工 / Agent / 外部服务验收没有伪装成自动通过
- [ ] 没有复制 harness-core 开发规范
