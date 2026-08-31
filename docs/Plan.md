# 全局开发计划

specification: default

Python 指令：`python3`（3.11+）。项目内虚拟环境 `.venv`。后端从 `backend/` 启动且 `PYTHONPATH=..`。

## 1. Feature 交付总览

| Feature | 用户结果 | 依赖 | Spec | Plan | 优先级 | 状态 |
|---|---|---|---|---|---|---|
| F-001 学习者注册 | 获得可用账号 | 无 | features/F-001-learner-register/spec.md | features/F-001-learner-register/plan.md | MVP | Ready |
| F-002 学习者登录 | 进入本人学习空间 | F-001 | features/F-002-learner-login/spec.md | features/F-002-learner-login/plan.md | MVP | Ready |
| F-003 建立学习目标与资料 | 可以开始整理 | F-002 | features/F-003-goal-and-materials/spec.md | features/F-003-goal-and-materials/plan.md | MVP | Ready |
| F-004 整理并确认知识要点 | 知识已纳入 | F-003 | features/F-004-confirm-knowledge/spec.md | features/F-004-confirm-knowledge/plan.md | MVP | Ready |
| F-005 确认学习计划 | 计划生效 | F-004 | features/F-005-confirm-study-plan/spec.md | features/F-005-confirm-study-plan/plan.md | MVP | Ready |
| F-006 生成每日题目 | 题目就绪可打卡 | F-005 | features/F-006-generate-questions/spec.md | features/F-006-generate-questions/plan.md | MVP | Ready |
| F-007 完成当日练习 | 练习完成可考试 | F-006 | features/F-007-daily-practice/spec.md | features/F-007-daily-practice/plan.md | MVP | Ready |
| F-008 完成当日考试并打卡 | 报告已出且打卡成功 | F-007 | features/F-008-daily-exam-checkin/spec.md | features/F-008-daily-exam-checkin/plan.md | MVP | Ready |
| F-009 回顾进度与历史报告 | 看清日历与报告 | F-005 | features/F-009-review-progress/spec.md | features/F-009-review-progress/plan.md | MVP | Ready |
| F-010 放弃进行中的计划 | 可再建新计划 | F-005 | features/F-010-abandon-plan/spec.md | features/F-010-abandon-plan/plan.md | MVP | Ready |

运行进度由开发入口写入 `.sdd/tasks.json` 后与本表同步；当前尚未生成任务状态机。

## 2. 交付依赖图

```mermaid
flowchart LR
  F001 --> F002 --> F003 --> F004 --> F005 --> F006 --> F007 --> F008
  F005 --> F009
  F005 --> F010
```

## 3. 前端 Mock 验收阶段

先完成全部 MVP 前端页面（对照 `docs/prototypes/index.html` 与 `docs/ui-design-spec.md`），Mock 数据位于 `frontend/src/mocks/`，必须符合 `docs/api-contracts.md`。

页面 / Feature / AC 映射以 UI 说明书界面清单为准。原型验收门禁：11 个产品界面可走通主路径与失败态。前端全部完成并经 Tester/Agent 验收后，**触发用户门禁**，确认后再进入后端开发。

## 4. 后端基础设施阶段

- 目录：`backend/src/`（api/routes、services、repositories、plugins）+ 项目根 `pycore/`
- 配置：`backend/.env` 键与 tech-spec §4 一致；`DATABASE_PATH=data/study-punch-agent.db`；`UPLOAD_DIR=data/uploads`
- 初始化：`cd backend && PYTHONPATH=.. python3 scripts/init_db.py`
- 健康检查：`GET /health`
- 启动：`cd backend && PYTHONPATH=.. python3 -m uvicorn src.main:app --host 127.0.0.1 --port 8099`
- 认证：路由级 `get_current_learner`，非全局 AuthMiddleware
- CORS：5199 与 5175 的 localhost / 127.0.0.1

## 5. 逐 Feature 纵向闭环阶段

先前端 Mock 闭环，再按下列顺序做后端 + 真实联调；每完成一个 Feature 经 Tester 验证后用户门禁。

| 顺序 | Feature | 完整闭环 | 用户门禁 |
|---|---|---|---|
| 1 | F-001 | 注册成功/重复/校验 | 是 |
| 2 | F-002 | 登录、错误凭证、未登录拦截 | 是 |
| 3 | F-003 | 目标+资料、无资料禁用、有计划冲突 | 是 |
| 4 | F-004 | 整理确认、书摘非原文、检索降级、失败重试 | 是 |
| 5 | F-005 | 草案、题量越界、未确认不能打卡 | 是 |
| 6 | F-006 | 出题就绪、无答案题过滤、失败重试 | 是 |
| 7 | F-007 | 练习解析、未练完不能考、禁止非今日 | 是 |
| 8 | F-008 | 考试无解析、报告打卡、同日不重复、报告失败不打卡 | 是 |
| 9 | F-009 | 日历、历史报告、漏打不补 | 是 |
| 10 | F-010 | 放弃后可新建、历史仍在、取消不放弃 | 是 |

F-009 / F-010 在 F-005 之后即可开发，但日历有报告的验收安排在 F-008 之后更完整；实施顺序以本表为准。

## 6. 外部服务与测试权限清单

| 服务 | 用途 | 配置字段 | Tester 权限 | 缺失策略 | 状态 |
|---|---|---|---|---|---|
| 阿里云百炼 | 整理、书摘、行业检索、拆计划、出题、报告文案 | LLM_API_KEY、LLM_BASE_URL、LLM_MODEL | 需可用 Key | Mock/fallback；不得宣称完整联调通过 | 待用户提供 |
| JWT 签名 | 登录态 | SECRET_KEY | 本地 .env 占位可测 | 无密钥不能上真实登录 | 待配置 |
| SQLite 文件 | 业务库 | DATABASE_PATH | 可写 backend/data | 无则 BLOCKED | 开发时创建 |

## 7. 最终回归与交付

- 跨 Feature E2E：注册 → 向导 → 整理 → 计划 → 练习 → 考试 → 报告 → 日历 → 放弃再建
- 启动文档：全部通过后写 `docs/startup.md`
- 部署前检查：ruff / mypy / pytest --timeout=120；前端 lint/typecheck/build；真实库未被测试清空
- 质量命令：`python3 -m ruff check backend/src backend/tests`；`python3 -m mypy backend/src backend/tests`；`python3 -m pytest backend/tests --timeout=120`
