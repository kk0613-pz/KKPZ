# 测试报告：T-019 整理并确认知识要点功能闭环

**测试时间**：2026-08-31 23:58 (UTC+8)
**Tester Agent ID**：tester-T-019

## 结果：PASS

> **外部服务状态：Mock/fallback 验收，真实外部服务未验收。**  
> 阿里云百炼 `LLM_API_KEY` 未提供（`external_services.status=fallback`）。本轮允许并以 fallback 占位响应验收；**不得宣称真实百炼联调通过**。无 Key 时未创建 `httpx.AsyncClient`（pytest 断言）。

## 验收标准逐条验证

| # | 标准 | 结果 | 说明 |
|---|------|------|------|
| 1 | [AC-F004-01] 剔除部分条目后确认纳入至少一条，可进入拆计划；未确认前不能拆计划 | PASS | pytest `test_fallback_ready_three_columns_and_confirm` / `test_confirm_empty_and_all_failed`；live smoke：PATCH excluded → confirm `can_generate_plan=true`；页面确认后 `router.push('/plan')`；未整理确认返回 409「请先重试，不能拆计划」 |
| 2 | [AC-F004-02] 书名通道只见摘要与核心观点（标明非原文），索取全书被拒 | PASS | fallback `source_note=公开知识摘要，非原文`；摘要无「全书」；`KnowledgeConfirmPage`「查看全书」弹窗文案与原型一致 |
| 3 | [AC-F004-03] 行业检索失败时告知行业通道未成功，仍可用文档与书名确认 | PASS | pytest `test_industry_failed_can_confirm_document_and_book`；页面横幅「行业知识未获取成功，仍可用左侧内容确认。」；无 `source_note` 行业条目不入列表 |
| 4 | [AC-F004-04] 全部失败时提供重试，不提示「已整理完成」 | PASS | pytest `test_confirm_empty_and_all_failed` / `test_retry_after_all_failed_then_exhaust`；消息 `整理失败，请重试。尚未完成知识整理。`；页面有「重试」且不含「已整理完成」 |
| 5 | [视觉] 三列布局、配色与全部中文文案与原型知识确认视图一致 | PASS | 对照 `pageKnowledge`/`knowledgeBody` 与 `KnowledgeConfirmPage.vue` 文案全匹配；`app.css` Primary `#0F766E`、圆角 8px、`grid-3` 与 design-tokens 一致；无 `[Mock]` |

## technicalChecks

| # | 检查 | 结果 | 说明 |
|---|------|------|------|
| 1 | pytest `--timeout=120` | PASS | 独立重跑：`62 passed`（47.36s） |
| 2 | `VITE_USE_MOCK=false` 命中真实 API-F004 | PASS | `api.ts` `REAL_API_READY` 含 organize/list/patch/confirm/retry；`knowledgeItems.ts` 走 `/knowledge_items/*` |
| 3 | LLM fallback 标记 | PASS | 本报告明确 Mock/fallback；真实百炼未验收 |
| 4 | Key 未硬编码 | PASS | 源码/文档/测试扫描未见密钥泄露 |
| 5 | 页面无 `[Mock]` | PASS | `KnowledgeConfirmPage.vue` 无 `[Mock]` |
| 6 | API 契约 | PASS | 五端点路径/信封/错误码与 `api-contracts.md` API-F004-01～05 一致；整理经 PluginRegistry |
| 7 | design-tokens | PASS | CSS 变量与取值表一致（含原型 soft banner `#FEF3C7` / `#FEF2F2`） |

## frontendIntegration

| 项 | 结果 | 说明 |
|----|------|------|
| Vite `/api` 代理 | PASS | `vite.config.ts` 代理 `/api`→`VITE_BACKEND_PROXY_TARGET`（默认 8099），`/ws` ws:true；`VITE_API_BASE_URL=/api` |
| CORS | PASS | 含 5199/5175 localhost 与 127.0.0.1 |
| 真实联调（短时） | PASS（fallback） | uvicorn `127.0.0.1:8099`：注册→目标→资料→organize/list/patch/confirm/retry/401；`LIVE_OK fallback` |
| Mock 退出 | PASS | `VITE_USE_MOCK=false` 时 F004 feature 不走 mocks |

## 代码与规范抽检

- Plugin：`organize_knowledge` 已注册；未注册 `generate_study_plan`（属 T-020）
- 调用链：Router → `get_plugin_registry().execute` → Plugin → `KnowledgeOrganizeService`
- `llm_client.chat_completions`：无 Key 抛 `LlmUnavailableError`；`httpx.AsyncClient(trust_env=False)`
- 测试隔离：`tmp_path` + `dependency_overrides[get_db]`；pytest 后业务库仍有 14 表（含 knowledge_items）
- 抽检 ruff/mypy（F004 相关文件）：通过；前端 `npm run type-check` / `npm run lint`：通过
- `.sdd/experience.md` 已含 T-019 条目

## 超出范围发现（不影响当前任务判定）

| # | 问题 | 所属模块 | 建议处理方式 |
|---|------|---------|------------|
| 1 | 真实百炼联调未执行 | 外部服务 | Key 到位后另开联调/回归，不得回写本任务为「真实 LLM 已通过」 |
