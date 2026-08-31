# 数据模型

> 物理数据结构的唯一事实来源。每个实体和字段必须能追溯到 Feature 或通用基础设施需求。选型与路径默认值以 `docs/tech-spec.md` 为准：SQLite `data/study-punch-agent.db`，时区 `APP_TIMEZONE=Asia/Shanghai`。

## 1. 数据设计原则

- 数据库类型：SQLite（SQLAlchemy async + aiosqlite）
- ID 策略：整型自增主键 `id`
- 时间与时区：存储 UTC 的 `created_at` / `updated_at`；业务自然日按 `APP_TIMEZONE` 的 `calendar_date`（ISO 日期）切分
- 软删除 / 归档策略：MVP 不物理删除学习者、计划、报告；计划以 `completed` / `abandoned` 结束；计划日未完成则 `closed`
- 审计策略：业务表具备 `created_at`；状态变更不另建审计表

## 2. 实体总览

| 实体/表 | 业务对象 | Owner Feature | 读写 Feature | 生命周期 |
|---|---|---|---|---|
| learners | 学习者 | F-001 | F-001 / F-002 | 有效（MVP 不停用） |
| learning_goals | 学习目标 | F-003 | F-003 / F-004 / F-005 | draft → confirmed |
| materials | 资料 | F-003 | F-003 / F-004 | submitted → organizing → organized / failed |
| knowledge_items | 知识条目 | F-004 | F-004 / F-005 / F-006 | pending → included / excluded |
| study_plans | 学习计划 | F-005 | F-005 / F-008 / F-009 / F-010 | draft → active → completed / abandoned |
| plan_days | 计划日 | F-005 | F-005～F-010 | not_started → checkinable → checked_in / closed |
| knowledge_points | 知识点 | F-006 | F-006 / F-007 / F-008 | generated → examinable |
| questions | 题目 | F-006 | F-006 / F-007 / F-008 | generated → answered |
| practice_sessions | 练习记录 | F-007 | F-007 / F-008 | in_progress → completed |
| practice_answers | 练习作答 | F-007 | F-007 | 随练习记录 |
| exams | 考试记录 | F-008 | F-008 / F-009 | in_progress → submitted |
| exam_answers | 考试作答 | F-008 | F-008 | 随考试提交 |
| checkin_reports | 打卡报告 | F-008 | F-008 / F-009 | ready（只读） |
| checkin_records | 打卡记录 | F-008 | F-008 / F-009 | checked_in（不可改写） |

## 3. 实体定义

### learners

| 字段 | 类型 | 必填 | 默认值 | 业务含义 | 来源 Feature/AC | 约束 |
|---|---|---|---|---|---|---|
| id | integer | 是 | 自增 | 主键 | platform | PK |
| username | varchar(32) | 是 | - | 登录账号 | F-001 / AC-F001-01 | UNIQUE；长度 USERNAME_MIN～MAX |
| password_hash | varchar(255) | 是 | - | 密码哈希 | F-001 / AC-F001-01 | bcrypt |
| display_name | varchar(64) | 否 | null | 展示名 | F-002 / AC-F002-01 | 可空 |
| created_at | datetime | 是 | now | 注册时间 | platform | |

### learning_goals

| 字段 | 类型 | 必填 | 默认值 | 业务含义 | 来源 Feature/AC | 约束 |
|---|---|---|---|---|---|---|
| id | integer | 是 | 自增 | 主键 | platform | PK |
| learner_id | integer | 是 | - | 所属学习者 | F-003 / AC-F003-01 | FK learners；BR-001 |
| intent | varchar(32) | 是 | - | 在岗/转岗 | F-003 / AC-F003-01 | on_job / career_switch |
| job_title | varchar(100) | 是 | - | 目标岗位 | F-003 / AC-F003-01 | 非空 |
| desired_outcome | varchar(500) | 是 | - | 希望掌握的结果 | F-003 / AC-F003-01 | 非空 |
| status | varchar(16) | 是 | draft | 草稿/已确认 | F-003、F-005 | draft / confirmed |
| organize_retry_count | integer | 是 | 0 | 知识整理重试次数 | F-004 / AC-F004-04 | ≤ ORGANIZE_MAX_RETRIES |
| created_at | datetime | 是 | now | 创建时间 | platform | |

### materials

| 字段 | 类型 | 必填 | 默认值 | 业务含义 | 来源 Feature/AC | 约束 |
|---|---|---|---|---|---|---|
| id | integer | 是 | 自增 | 主键 | platform | PK |
| learner_id | integer | 是 | - | 所属学习者 | F-003 / BR-013 | FK |
| learning_goal_id | integer | 是 | - | 所属目标 | F-003 / AC-F003-01 | FK |
| material_type | varchar(16) | 是 | - | 文档或书名 | F-003 | document / book |
| filename | varchar(255) | 否 | null | 上传文件名 | F-003 / AC-F003-01 | document 必填 |
| storage_path | varchar(512) | 否 | null | 落盘路径 | F-003 | 位于 UPLOAD_DIR |
| book_title | varchar(200) | 否 | null | 书名 | F-003 / AC-F003-01 | book 必填 |
| extracted_text | text | 否 | null | 解析文本 | F-004 | 截断 EXTRACTED_TEXT_MAX_CHARS |
| status | varchar(16) | 是 | submitted | 整理状态 | F-003 / F-004 | submitted / organizing / organized / failed |
| created_at | datetime | 是 | now | 提交时间 | platform | |

### knowledge_items

| 字段 | 类型 | 必填 | 默认值 | 业务含义 | 来源 Feature/AC | 约束 |
|---|---|---|---|---|---|---|
| id | integer | 是 | 自增 | 主键 | platform | PK |
| learner_id | integer | 是 | - | 所属学习者 | F-004 / BR-001 | FK |
| learning_goal_id | integer | 是 | - | 所属目标 | F-004 | FK |
| material_id | integer | 否 | null | 来源资料 | F-004 | FK，行业条目可空 |
| source_type | varchar(16) | 是 | - | 来源类型 | F-004 / AC-F004-02 | document / book / industry |
| title | varchar(200) | 是 | - | 要点标题 | F-004 / AC-F004-01 | |
| summary | text | 是 | - | 摘要 | F-004 / AC-F004-02 | 书名不得存全书原文 |
| source_note | varchar(500) | 否 | null | 来源说明 | F-004 / AC-F004-03 | 行业条目纳入前必填 |
| status | varchar(16) | 是 | pending | 确认状态 | F-004 / AC-F004-01 | pending / included / excluded |
| created_at | datetime | 是 | now | 产生时间 | platform | |

### study_plans

| 字段 | 类型 | 必填 | 默认值 | 业务含义 | 来源 Feature/AC | 约束 |
|---|---|---|---|---|---|---|
| id | integer | 是 | 自增 | 主键 | platform | PK |
| learner_id | integer | 是 | - | 所属学习者 | F-005 / BR-002 | FK；同时最多一条 status=active |
| learning_goal_id | integer | 是 | - | 对应目标 | F-005 / AC-F005-01 | FK |
| status | varchar(16) | 是 | draft | 计划状态 | F-005 / F-010 | draft / active / completed / abandoned |
| total_days | integer | 是 | - | 计划天数 | F-005 / AC-F005-02 | PLAN_DAYS_MIN～MAX |
| daily_practice_count | integer | 是 | - | 每日练习题量 | F-005 / AC-F005-02 | PRACTICE_QUESTIONS_MIN～MAX |
| daily_exam_count | integer | 是 | - | 每日考试题量 | F-005 / AC-F005-02 | EXAM_QUESTIONS_MIN～MAX |
| started_at | datetime | 否 | null | 确认开始时间 | F-005 / AC-F005-01 | |
| abandoned_at | datetime | 否 | null | 放弃时间 | F-010 / AC-F010-01 | |
| created_at | datetime | 是 | now | 草案创建时间 | platform | |

### plan_days

| 字段 | 类型 | 必填 | 默认值 | 业务含义 | 来源 Feature/AC | 约束 |
|---|---|---|---|---|---|---|
| id | integer | 是 | 自增 | 主键 | platform | PK |
| study_plan_id | integer | 是 | - | 所属计划 | F-005 | FK |
| learner_id | integer | 是 | - | 所属学习者 | F-005 | FK |
| day_index | integer | 是 | - | 第几天（从 1） | F-005 / AC-F005-01 | |
| calendar_date | date | 是 | - | 自然日 | F-005 / BR-011 | 同一计划内 UNIQUE |
| knowledge_scope | text | 是 | - | JSON 字符串列表，当日知识范围 | F-005 / AC-F005-01 | |
| status | varchar(16) | 是 | not_started | 计划日状态 | F-005 / F-008 / F-010 | not_started / checkinable / checked_in / closed |
| question_status | varchar(16) | 是 | pending | 出题状态 | F-006 / AC-F006-01 | pending / generating / ready / failed |
| question_retry_count | integer | 是 | 0 | 出题重试次数 | F-006 / AC-F006-03 | ≤ QUESTION_GENERATION_MAX_RETRIES |
| created_at | datetime | 是 | now | 创建时间 | platform | |

漏打为查询派生：`status=checkinable` 且 `calendar_date` 早于今日时区日期且无对应 `checkin_records`。

### knowledge_points

| 字段 | 类型 | 必填 | 默认值 | 业务含义 | 来源 Feature/AC | 约束 |
|---|---|---|---|---|---|---|
| id | integer | 是 | 自增 | 主键 | platform | PK |
| plan_day_id | integer | 是 | - | 所属计划日 | F-006 | FK |
| knowledge_item_id | integer | 否 | null | 来源条目 | F-006 / BR-015 | FK |
| title | varchar(200) | 是 | - | 知识点标题 | F-006 / AC-F006-01 | |
| status | varchar(16) | 是 | generated | 是否可考核 | F-006 | generated / examinable |

### questions

| 字段 | 类型 | 必填 | 默认值 | 业务含义 | 来源 Feature/AC | 约束 |
|---|---|---|---|---|---|---|
| id | integer | 是 | 自增 | 主键 | platform | PK |
| plan_day_id | integer | 是 | - | 所属计划日 | F-006 | FK |
| knowledge_point_id | integer | 是 | - | 对应知识点 | F-006 / AC-F006-02 | FK；无则不出示 |
| usage | varchar(16) | 是 | - | 练习或考试 | F-006 / F-007 / F-008 | practice / exam |
| order_index | integer | 是 | - | 出示顺序 | F-007 / AC-F007-01 | |
| question_type | varchar(32) | 是 | - | 题型 | F-006 | single_choice / multiple_choice / true_false |
| stem | text | 是 | - | 题干 | F-007 / AC-F007-01 | |
| options_json | text | 是 | - | 选项 JSON | F-007 | `[{key,text}]` |
| correct_answer_json | text | 是 | - | 参考答案 key 列表 | F-006 / AC-F006-02 | 空则不得出示 |
| explanation | text | 是 | - | 简要解释 | F-007 / AC-F007-01 | 考试提交前不对学习者返回 |

### practice_sessions

| 字段 | 类型 | 必填 | 默认值 | 业务含义 | 来源 Feature/AC | 约束 |
|---|---|---|---|---|---|---|
| id | integer | 是 | 自增 | 主键 | platform | PK |
| learner_id | integer | 是 | - | 所属学习者 | F-007 | FK |
| plan_day_id | integer | 是 | - | 所属计划日 | F-007 / AC-F007-03 | FK；每计划日最多一条未废弃记录 |
| status | varchar(16) | 是 | in_progress | 练习状态 | F-007 / AC-F007-01 | in_progress / completed |
| created_at | datetime | 是 | now | 开始时间 | platform | |
| completed_at | datetime | 否 | null | 完成时间 | F-007 / AC-F007-02 | |

### practice_answers

| 字段 | 类型 | 必填 | 默认值 | 业务含义 | 来源 Feature/AC | 约束 |
|---|---|---|---|---|---|---|
| id | integer | 是 | 自增 | 主键 | platform | PK |
| session_id | integer | 是 | - | 练习记录 | F-007 / AC-F007-01 | FK |
| question_id | integer | 是 | - | 题目 | F-007 | FK；同一 session 内 UNIQUE |
| answer_json | text | 是 | - | 作答 key 列表 | F-007 / AC-F007-01 | |
| is_correct | boolean | 是 | - | 是否正确 | F-007 / AC-F007-01 | |
| created_at | datetime | 是 | now | 提交时间 | platform | |

### exams

| 字段 | 类型 | 必填 | 默认值 | 业务含义 | 来源 Feature/AC | 约束 |
|---|---|---|---|---|---|---|
| id | integer | 是 | 自增 | 主键 | platform | PK |
| learner_id | integer | 是 | - | 所属学习者 | F-008 | FK |
| plan_day_id | integer | 是 | - | 所属计划日 | F-008 / AC-F008-01 | FK |
| status | varchar(16) | 是 | in_progress | 考试状态 | F-008 | in_progress / submitted |
| report_status | varchar(16) | 是 | pending | 报告生成状态 | F-008 / AC-F008-04 | pending / generating / ready / failed |
| report_retry_count | integer | 是 | 0 | 报告重试次数 | F-008 / AC-F008-04 | |
| created_at | datetime | 是 | now | 开始时间 | platform | |
| submitted_at | datetime | 否 | null | 交卷时间 | F-008 / AC-F008-01 | |

### exam_answers

| 字段 | 类型 | 必填 | 默认值 | 业务含义 | 来源 Feature/AC | 约束 |
|---|---|---|---|---|---|---|
| id | integer | 是 | 自增 | 主键 | platform | PK |
| exam_id | integer | 是 | - | 考试记录 | F-008 / AC-F008-01 | FK |
| question_id | integer | 是 | - | 题目 | F-008 | FK |
| answer_json | text | 是 | - | 作答 | F-008 | |
| is_correct | boolean | 是 | - | 对错（本地评分） | F-008 / AC-F008-01 | |

### checkin_reports

| 字段 | 类型 | 必填 | 默认值 | 业务含义 | 来源 Feature/AC | 约束 |
|---|---|---|---|---|---|---|
| id | integer | 是 | 自增 | 主键 | platform | PK |
| learner_id | integer | 是 | - | 所属学习者 | F-008 | FK |
| plan_day_id | integer | 是 | - | 计划日 | F-008 / AC-F008-01 | FK UNIQUE |
| exam_id | integer | 是 | - | 来源考试 | F-008 | FK |
| calendar_date | date | 是 | - | 自然日 | F-008 / BR-010 | |
| accuracy_rate | float | 是 | - | 正确率 0～1 | F-008 / AC-F008-01 | |
| question_results_json | text | 是 | - | 对错清单 JSON | F-008 / AC-F008-01 | |
| weak_points_json | text | 是 | - | 薄弱点 JSON 列表 | F-008 / AC-F008-01 | |
| tomorrow_preview | text | 否 | null | 明日预告 | F-008 / AC-F008-01 | |
| created_at | datetime | 是 | now | 生成时间 | platform | 生成后只读 |

### checkin_records

| 字段 | 类型 | 必填 | 默认值 | 业务含义 | 来源 Feature/AC | 约束 |
|---|---|---|---|---|---|---|
| id | integer | 是 | 自增 | 主键 | platform | PK |
| learner_id | integer | 是 | - | 所属学习者 | F-008 / BR-010 | FK |
| plan_day_id | integer | 是 | - | 计划日 | F-008 | FK |
| calendar_date | date | 是 | - | 打卡自然日 | F-008 / AC-F008-03 | UNIQUE(learner_id, calendar_date) |
| checkin_report_id | integer | 是 | - | 对应报告 | F-008 | FK |
| created_at | datetime | 是 | now | 打卡成功时间 | F-008 / AC-F008-01 | 不可改写 |

## 4. 关系与约束

- `learning_goals.learner_id` → `learners.id`
- `materials.learning_goal_id` → `learning_goals.id`
- `knowledge_items.learning_goal_id` → `learning_goals.id`
- `study_plans.learning_goal_id` → `learning_goals.id`
- `plan_days.study_plan_id` → `study_plans.id`
- `knowledge_points.plan_day_id` → `plan_days.id`
- `questions.plan_day_id` → `plan_days.id`；`questions.knowledge_point_id` → `knowledge_points.id`
- `practice_sessions.plan_day_id` → `plan_days.id` UNIQUE
- `exams.plan_day_id` → `plan_days.id`
- `checkin_reports.plan_day_id` → `plan_days.id` UNIQUE
- `checkin_records (learner_id, calendar_date)` UNIQUE（BR-010）
- 同一 `learner_id` 最多一条 `study_plans.status='active'`（BR-002）
- `questions.correct_answer_json` 不得为空数组，否则该题不得进入练习/考试出示集（BR-015）
- 行业 `knowledge_items` 在 `status=included` 时 `source_note` 必填（BR-014）
- 已打卡 `plan_days.status='checked_in'` 后禁止改写出题与题量（BR-007）

## 5. 索引与查询依据

| 索引 | 服务查询 | 来源 Feature/AC | 原因 |
|---|---|---|---|
| learners.username UNIQUE | 注册查重、登录 | AC-F001-02、AC-F002-01 | 账号唯一 |
| study_plans (learner_id, status) | 进行中计划 | AC-F003-03 | 单计划约束 |
| plan_days (study_plan_id, calendar_date) UNIQUE | 今日任务、日历 | AC-F006-01、AC-F009-01 | 按日定位 |
| plan_days (learner_id, calendar_date) | 今日计划日 | AC-F006-01 | 按时区日期取今日 |
| checkin_records (learner_id, calendar_date) UNIQUE | 打卡与漏打派生 | AC-F008-03、AC-F009-03 | 同日一次成功 |
| knowledge_items (learning_goal_id, status) | 确认纳入 | AC-F004-01 | 列出待确认/已纳入 |
| questions (plan_day_id, usage) | 练习/考试出题 | AC-F007-01、AC-F008-02 | 分用途取题 |

## 6. 数据迁移与兼容性

- 初始建表：`backend/scripts/init_db.py` 按本模型一次创建全部表（命令与 PYTHONPATH 见全局 Plan）
- 变更策略：MVP 无存量用户，结构变更允许重建库；有打卡数据后改为迁移脚本
- 回滚边界：测试库与业务库隔离；pytest 不得 `drop_all` 运行时 `data/study-punch-agent.db`
