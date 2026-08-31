# 测试报告：T-014 数据库骨架与 init_db.py

**测试时间**：2026-08-31 09:12
**Tester Agent ID**：tester-T-014

## 结果：PASS

## 验收标准逐条验证

| # | 标准 | 结果 | 说明 |
|---|------|------|------|
| 1 | `cd backend && PYTHONPATH=.. python3 scripts/init_db.py` 执行成功 | PASS | 项目 `.venv` 独立执行成功（exit 0）；输出确认落盘至 `backend/data/study-punch-agent.db` |
| 2 | 真实 SQLite 文件 `data/study-punch-agent.db` 存在 | PASS | `backend/data/study-punch-agent.db` 存在；`resolve_database_path` 相对 `backend/` 解析为绝对路径 |
| 3 | 14 张业务表结构符合 data-model.md | PASS | 真实库含全部 14 表；列集合与 data-model 一致；UNIQUE/索引/FK/部分唯一索引（learner 最多一条 active plan）均已落盘 |

## 技术检查

| # | 检查项 | 结果 | 说明 |
|---|--------|------|------|
| 1 | pytest backend/tests --timeout=120 | PASS | 项目 `.venv` 独立重跑：15 passed |
| 2 | init_db.py 真实运行 | PASS | 见验收标准 #1 |
| 3 | SQLite 文件与目标表真实存在 | PASS | pytest 前后与 init_db 后均为 14 表，无缺失 |
| 4 | ruff check backend/src backend/tests | PASS | All checks passed |
| 5 | mypy backend/src backend/tests | PASS | Success: no issues found in 14 source files |

## 测试隔离

| # | 检查 | 结果 | 说明 |
|---|------|------|------|
| 1 | 测试禁止 drop 运行时库 | PASS | `backend/tests/test_db.py` 仅对 `tmp_path/t014-test.db` 调用 `create_all`，未导入运行时 `engine`/`async_session_maker` 执行 `drop_all` |
| 2 | pytest 后业务库仍在 | PASS | pytest 后复查：14 张核心表仍在，结构完整 |

## data-model 关键约束抽检（真实 SQLite）

| 约束 | 结果 |
|------|------|
| learners.username UNIQUE | PASS |
| plan_days (study_plan_id, calendar_date) UNIQUE | PASS |
| plan_days (learner_id, calendar_date) 索引 | PASS |
| study_plans (learner_id, status) 索引 | PASS |
| study_plans 部分唯一：同一 learner 最多一条 status=active | PASS |
| knowledge_items (learning_goal_id, status) 索引 | PASS |
| questions (plan_day_id, usage) 索引 | PASS |
| practice_sessions.plan_day_id UNIQUE | PASS |
| practice_answers (session_id, question_id) UNIQUE | PASS |
| checkin_reports.plan_day_id UNIQUE | PASS |
| checkin_records (learner_id, calendar_date) UNIQUE | PASS |
| 关键表 FK（抽样 learning_goals/materials/plan_days/questions/checkin_records） | PASS |

## 外部服务说明

- SQLite：本地文件库已初始化；本任务不依赖外部云服务 Key

## 超出范围发现（不影响当前任务判定）

| # | 问题 | 所属模块 | 建议处理方式 |
|---|------|---------|------------|
| 1 | Feature spec 路径 `docs/features/F-001-learner-register/spec.md` 在仓库中未找到（可能路径命名不同）；Developer 写错路径不导致本任务 FAIL | F-001 文档 | 编排器确认真实 Feature 路径即可；T-014 按 tasks.json AC + data-model 验收 |
| 2 | `deps.py` 中 `get_current_user` 仍为占位；JWT/`get_current_learner` 属 T-015 | 认证 | 后续任务验收 |
