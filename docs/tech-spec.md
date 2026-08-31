# 技术方案：学习打卡 Agent

specification: default

## 1 选型清单

> 逐项从 `harness-core/specification/default/backend/tech-stack.md` 与 `frontend/tech-stack.md` 白名单选取；版本号以项目 `backend/requirements.txt` / 根 `pyproject.toml` / `frontend/package.json` 锁定为准，**不低于**下表要求。

| 层 | 选型 | 版本 | 来源白名单 |
|---|---|---|---|
| 后端语言 | Python | 3.11+（本机指令 `python3`） | backend/tech-stack.md |
| Web 框架 | FastAPI（基于 pycore `APIServer`） | 以 requirements 锁定，不低于 0.110 | backend/tech-stack.md |
| ASGI 服务器 | uvicorn | 以 requirements 锁定，不低于 0.27 | backend/tech-stack.md |
| 后端底座 | pycore（`PYTHONPATH` 引入，禁止 pip 安装） | 项目内 `pycore/` | backend/tech-stack.md |
| ORM | SQLAlchemy（async） | >=2.0 | backend/tech-stack.md / layers.md |
| 数据库驱动 | aiosqlite | >=0.19.0 | layers.md |
| 数据库 | SQLite | — | backend/tech-stack.md |
| HTTP 客户端 | httpx（`trust_env=False`） | 以 requirements 锁定 | shared/security.md |
| 密码哈希 | bcrypt（禁止 passlib） | 以 requirements 锁定 | layers.md |
| JWT 签发/校验 | Python 标准库 `hmac` + `hashlib` + `json` + `base64`（不引入 PyJWT） | — | backend/tech-stack.md（标准库） |
| 文档文本提取 | Python 标准库：`open`（.txt）、`zipfile`+`xml.etree.ElementTree`（.docx）、`re` 流式文本抽取（.pdf 文本型） | — | backend/tech-stack.md（标准库） |
| AI 调用链 | Router → PluginRegistry → Plugin → Service | — | backend/plugin.md |
| 前端框架 | Vue 3（Composition API） | 以 package.json 锁定，不低于 3.4 | frontend/tech-stack.md |
| 前端语言 | TypeScript | 以 package.json 锁定，不低于 5.0 | frontend/tech-stack.md |
| 构建工具 | Vite | 以 package.json 锁定，不低于 5.0 | frontend/tech-stack.md |
| 状态管理 | Pinia | 以 package.json 锁定，不低于 2.1 | frontend/tech-stack.md |
| 前端路由 | Vue Router | 以 package.json 锁定，不低于 4.3 | frontend/tech-stack.md |
| HTTP 请求 | Axios（单一实例经 `services/`） | 以 package.json 锁定，不低于 1.6 | frontend/tech-stack.md |

### Plugin 清单（AI Agent 调用链）

| Plugin 名称 | 职责 | 消费 Feature | 下游 Service |
|---|---|---|---|
| `organize_knowledge` | 从已提取文档文本生成要点；按书名生成「讲了什么+核心观点」摘要；按岗位发起联网行业检索并带来源说明 | F-004 | `KnowledgeOrganizeService` |
| `generate_study_plan` | 将已纳入知识条目按学习目标拆成按日计划草案（含每日知识范围与建议题量） | F-005 | `StudyPlanService` |
| `generate_daily_questions` | 为计划日生成知识点、练习题与考试题（客观题，含参考答案与解释） | F-006 | `QuestionGenerateService` |
| `generate_checkin_report` | 根据考试评分结果生成打卡报告文案（薄弱点归纳、明日预告） | F-008 | `CheckinReportService` |

调用链：`api/routes/*.py` → `PluginRegistry.execute(plugin_name, ...)` → `BasePlugin.execute` → 对应 `Service`（含 LLM HTTP 调用与仓储读写）。

### 登录资源词推导

- 名词实体「学习者」（Domain Model §1）→ 资源词 `learners`
- 「登录」为动作，不产生 `login` / `sessions` 独立资源（api-design「动作不进资源词」）
- 登录路由：`POST /api/learners/login`（learners 资源上的子操作）

---

## 2 页面/功能矩阵

> 页面清单从 `docs/prototypes/index.html` 与 `docs/ui-design-spec.md` 继承；原型顶栏「原型走查」非产品页面，不列入。

| 页面 | 路由 | Feature / AC | 内容 | 承载功能 | 调用接口 |
|---|---|---|---|---|---|
| 注册 | `/register` | F-001 / AC-F001-01、AC-F001-02、AC-F001-03 | 账号密码表单、成功/重复/校验提示 | 学习者注册 | API-F001-01 |
| 登录 | `/login` | F-002 / AC-F002-01、AC-F002-02、AC-F002-03 | 账号密码表单、错误提示 | 学习者登录 | API-F002-01 |
| 目标与资料向导 | `/setup` | F-003 / AC-F003-01、AC-F003-02、AC-F003-03 | 意向、岗位、期望、文档上传、书名列表、开始整理 | 建立学习目标与资料 | API-F003-01、API-F003-02、API-F003-03、API-F003-04、API-F003-05 |
| 知识要点确认 | `/knowledge` | F-004 / AC-F004-01～AC-F004-04 | 三列知识来源、剔除、确认纳入、重试 | 整理并确认知识要点 | API-F004-01～API-F004-05 |
| 学习计划确认 | `/plan` | F-005 / AC-F005-01、AC-F005-02、AC-F005-03 | 按日预览、天数与题量调节、确认开始 | 确认学习计划 | API-F005-01～API-F005-04 |
| 今日任务 | `/today` | F-006 / AC-F006-01、AC-F006-03；F-007 / AC-F007-02；F-008 / AC-F008-03、AC-F008-04；F-003 / AC-F003-03；F-010 / AC-F010-01 | 今日状态、主操作按钮、连续天数、知识范围、空态、放弃入口 | 出题就绪、练习/考试入口、已打卡回看、无计划引导、放弃入口 | API-F006-01、API-F006-02、API-F006-03、API-F007-02、API-F008-04、API-F008-05、API-F003-04、API-F010-01 |
| 今日练习 | `/today/practice` | F-007 / AC-F007-01、AC-F007-03 | 逐题作答、提交后解析、进度 | 完成当日练习 | API-F007-01～API-F007-04 |
| 今日考试 | `/today/exam` | F-008 / AC-F008-01、AC-F008-02、AC-F008-04 | 考试题作答、提交整卷、无解析 | 完成当日考试 | API-F008-01～API-F008-03、API-F008-04 |
| 打卡报告 | `/today/report`、`/report/:date` | F-008 / AC-F008-01、AC-F008-03；F-009 / AC-F009-02 | 正确率、对错清单、薄弱点、明日预告、今日/历史徽章 | 当日打卡报告、历史报告回看 | API-F008-05、API-F009-02 |
| 进度日历 | `/progress` | F-009 / AC-F009-01、AC-F009-03；F-010 / AC-F010-02 | 月历、连续天数、日状态、放弃入口 | 回顾进度与历史报告 | API-F009-01、API-F009-02、API-F009-03、API-F010-01 |
| 放弃计划确认 | `/abandon`（对话框，自 `/today` 或 `/progress` 打开） | F-010 / AC-F010-01、AC-F010-02、AC-F010-03 | 后果说明、取消/确认放弃 | 放弃进行中的计划 | API-F010-01、API-F010-02 |

**登录后路由守卫**：未登录访问 `/setup` 及之后路由 → 重定向 `/login`（AC-F002-03）；有进行中计划时登录落地 `/today`，无计划落地 `/setup` 或 `/today` 空态。

---

## 3 接口设计

> 响应统一经 pycore 信封：`success_response` / `error_response`（见 `api-design.md`）。下列 `data` 为信封内业务载荷。

### 3.1 API-F001-01 学习者注册：POST /api/learners

- 来源 Feature：F-001（覆盖 AC：AC-F001-01、AC-F001-02、AC-F001-03）
- 路由文件：`backend/src/api/routes/learners.py`
- 鉴权：无
- 请求模型：`LearnerCreate`
  - `username`: str（必填，长度 `USERNAME_MIN_LENGTH`～`USERNAME_MAX_LENGTH`）
  - `password`: str（必填，长度 ≥ `PASSWORD_MIN_LENGTH`）
- 响应模型：`LearnerPublic`（经 `success_response` 包装）
  - `id`: int
  - `username`: str
  - `display_name`: str | None = None
  - `created_at`: datetime
- 错误码：`VALIDATION_ERROR` 信息不完整或密码过短；`CONFLICT` 账号已存在

### 3.2 API-F002-01 学习者登录：POST /api/learners/login

- 来源 Feature：F-002（覆盖 AC：AC-F002-01、AC-F002-02）
- 路由文件：`backend/src/api/routes/learners.py`
- 鉴权：无
- 请求模型：`LearnerLogin`
  - `username`: str（必填）
  - `password`: str（必填）
- 响应模型：`LearnerSession`（经 `success_response` 包装）
  - `access_token`: str
  - `token_type`: Literal["bearer"] = "bearer"
  - `expires_in`: int（秒，来自 `JWT_EXPIRE_SECONDS`）
  - `learner`: `LearnerPublic`
- 错误码：`UNAUTHORIZED` 账号或密码不正确

### 3.3 API-F002-03 获取当前学习者：GET /api/learners/me

- 来源 Feature：F-002（覆盖 AC：AC-F002-03）
- 路由文件：`backend/src/api/routes/learners.py`
- 鉴权：`Depends(get_current_learner)`
- 请求模型：无
- 响应模型：`LearnerPublic`
- 错误码：`UNAUTHORIZED` 未登录或令牌失效

### 3.4 API-F003-04 检查进行中计划：GET /api/study_plans/active

- 来源 Feature：F-003（覆盖 AC：AC-F003-03）
- 路由文件：`backend/src/api/routes/study_plans.py`
- 鉴权：`Depends(get_current_learner)`
- 请求模型：无
- 响应模型：`StudyPlanSummary | null`
  - `id`: int
  - `status`: Literal["draft", "active", "completed", "abandoned"]
  - `job_title`: str
  - `started_at`: datetime | None
- 错误码：无（无进行中计划时 `data` 为 `null`）

### 3.5 API-F003-01 创建学习目标：POST /api/learning_goals

- 来源 Feature：F-003（覆盖 AC：AC-F003-01）
- 路由文件：`backend/src/api/routes/learning_goals.py`
- 鉴权：`Depends(get_current_learner)`；若已有 `active` 计划 → `CONFLICT`
- 请求模型：`LearningGoalCreate`
  - `intent`: Literal["on_job", "career_switch"]（在岗补知识 / 转岗求职）
  - `job_title`: str（必填，1～`JOB_TITLE_MAX_LENGTH` 字）
  - `desired_outcome`: str（必填，1～`DESIRED_OUTCOME_MAX_LENGTH` 字）
- 响应模型：`LearningGoalRead`
  - `id`: int
  - `intent`: Literal["on_job", "career_switch"]
  - `job_title`: str
  - `desired_outcome`: str
  - `status`: Literal["draft", "confirmed"] = "draft"
  - `created_at`: datetime
- 错误码：`CONFLICT` 已有进行中计划；`VALIDATION_ERROR` 字段不合规

### 3.6 API-F003-02 上传文档资料：POST /api/materials/documents

- 来源 Feature：F-003（覆盖 AC：AC-F003-01、AC-F003-02）
- 路由文件：`backend/src/api/routes/materials.py`
- 鉴权：`Depends(get_current_learner)`
- 请求模型：`multipart/form-data`
  - `learning_goal_id`: int（必填）
  - `file`: UploadFile（必填，扩展名 ∈ `DOC_ALLOWED_EXTENSIONS`，大小 ≤ `DOC_MAX_SIZE_MB` MB）
- 响应模型：`MaterialRead`
  - `id`: int
  - `learning_goal_id`: int
  - `material_type`: Literal["document"] = "document"
  - `filename`: str
  - `status`: Literal["submitted", "organizing", "organized", "failed"] = "submitted"
  - `created_at`: datetime
- 错误码：`VALIDATION_ERROR` 格式/大小不合规；`NOT_FOUND` 目标不存在；`CONFLICT` 超过 `MAX_DOCUMENTS_PER_GOAL`

### 3.7 API-F003-03 添加书名资料：POST /api/materials/books

- 来源 Feature：F-003（覆盖 AC：AC-F003-01、AC-F003-02）
- 路由文件：`backend/src/api/routes/materials.py`
- 鉴权：`Depends(get_current_learner)`
- 请求模型：`BookMaterialCreate`
  - `learning_goal_id`: int（必填）
  - `book_title`: str（必填，1～`BOOK_TITLE_MAX_LENGTH` 字）
- 响应模型：`MaterialRead`（`material_type`: Literal["book"]）
- 错误码：同 API-F003-02；`CONFLICT` 超过 `MAX_BOOK_TITLES_PER_GOAL`

### 3.8 API-F003-05 获取当前学习目标与资料：GET /api/learning_goals/current

- 来源 Feature：F-003（覆盖 AC：AC-F003-01、AC-F003-03）
- 路由文件：`backend/src/api/routes/learning_goals.py`
- 鉴权：`Depends(get_current_learner)`
- 请求模型：无
- 响应模型：`LearningGoalWithMaterials`
  - `goal`: `LearningGoalRead | null`
  - `materials`: list[`MaterialRead`]
  - `can_start_organize`: bool（目标完整且至少一种资料且无比进行中计划）
- 错误码：无

### 3.9 API-F004-01 开始整理知识：POST /api/knowledge_items/organize

- 来源 Feature：F-004（覆盖 AC：AC-F004-01、AC-F004-04）
- 路由文件：`backend/src/api/routes/knowledge_items.py`
- 鉴权：`Depends(get_current_learner)`
- 请求模型：`KnowledgeOrganizeRequest`
  - `learning_goal_id`: int（必填）
- 响应模型：`KnowledgeOrganizeStatus`
  - `status`: Literal["organizing", "partial_failed", "industry_failed", "all_failed", "ready"]
  - `materials`: list[`MaterialRead`]
  - `items`: list[`KnowledgeItemRead`]（`status` 均为 `pending`）
  - `industry_channel_ok`: bool
  - `message`: str | None
- 错误码：`NOT_FOUND`；`VALIDATION_ERROR` 无资料；`CONFLICT` 已在整理中
- Plugin：`organize_knowledge`

### 3.10 API-F004-02 列出待确认知识条目：GET /api/knowledge_items

- 来源 Feature：F-004（覆盖 AC：AC-F004-01、AC-F004-02、AC-F004-03）
- 路由文件：`backend/src/api/routes/knowledge_items.py`
- 鉴权：`Depends(get_current_learner)`
- 查询参数：`learning_goal_id`: int（必填）
- 响应模型：`KnowledgeItemList`
  - `status`: Literal["organizing", "partial_failed", "industry_failed", "all_failed", "ready"]
  - `industry_channel_ok`: bool
  - `items`: list[`KnowledgeItemRead`]
    - `id`: int
    - `source_type`: Literal["document", "book", "industry"]
    - `title`: str
    - `summary`: str
    - `source_note`: str | None（行业来源说明；书名为「公开知识摘要，非原文」）
    - `status`: Literal["pending", "included", "excluded"]
    - `material_id`: int | None
- 错误码：`NOT_FOUND`

### 3.11 API-F004-03 剔除/恢复知识条目：PATCH /api/knowledge_items/{item_id}

- 来源 Feature：F-004（覆盖 AC：AC-F004-01）
- 路由文件：`backend/src/api/routes/knowledge_items.py`
- 鉴权：`Depends(get_current_learner)`
- 请求模型：`KnowledgeItemUpdate`
  - `status`: Literal["pending", "excluded"]（恢复剔除用 `pending`）
- 响应模型：`KnowledgeItemRead`
- 错误码：`NOT_FOUND`；`FORBIDDEN` 非本人

### 3.12 API-F004-04 确认纳入知识条目：POST /api/knowledge_items/confirm

- 来源 Feature：F-004（覆盖 AC：AC-F004-01、AC-F004-04）
- 路由文件：`backend/src/api/routes/knowledge_items.py`
- 鉴权：`Depends(get_current_learner)`
- 请求模型：`KnowledgeConfirmRequest`
  - `learning_goal_id`: int（必填）
  - `included_item_ids`: list[int]（必填，长度 ≥ `KNOWLEDGE_ITEMS_MIN_CONFIRM`）
- 响应模型：`KnowledgeConfirmResult`
  - `included_count`: int
  - `learning_goal_status`: Literal["confirmed"]
  - `can_generate_plan`: bool = True
- 错误码：`VALIDATION_ERROR` 纳入条数不足或含无来源行业条目；`CONFLICT` 整理未完成

### 3.13 API-F004-05 重试知识整理：POST /api/knowledge_items/organize/retry

- 来源 Feature：F-004（覆盖 AC：AC-F004-04）
- 路由文件：`backend/src/api/routes/knowledge_items.py`
- 鉴权：`Depends(get_current_learner)`
- 请求模型：`KnowledgeOrganizeRequest`
- 响应模型：同 API-F004-01
- 错误码：同 API-F004-01；`CONFLICT` 超过 `ORGANIZE_MAX_RETRIES`
- Plugin：`organize_knowledge`

### 3.14 API-F005-01 生成学习计划草案：POST /api/study_plans/draft

- 来源 Feature：F-005（覆盖 AC：AC-F005-01）
- 路由文件：`backend/src/api/routes/study_plans.py`
- 鉴权：`Depends(get_current_learner)`
- 请求模型：`StudyPlanDraftCreate`
  - `learning_goal_id`: int（必填）
- 响应模型：`StudyPlanDraftRead`
  - `id`: int
  - `status`: Literal["draft"]
  - `total_days`: int
  - `daily_practice_count`: int
  - `daily_exam_count`: int
  - `plan_days`: list[`PlanDayPreview`]
    - `day_index`: int（从 1 开始）
    - `calendar_date`: date
    - `knowledge_scope`: list[str]
- 错误码：`NOT_FOUND`；`VALIDATION_ERROR` 无已纳入条目；`CONFLICT` 已有进行中计划
- Plugin：`generate_study_plan`

### 3.15 API-F005-02 获取学习计划草案：GET /api/study_plans/draft

- 来源 Feature：F-005（覆盖 AC：AC-F005-03）
- 路由文件：`backend/src/api/routes/study_plans.py`
- 鉴权：`Depends(get_current_learner)`
- 响应模型：`StudyPlanDraftRead | null`
- 错误码：无

### 3.16 API-F005-03 调整学习计划草案：PATCH /api/study_plans/draft

- 来源 Feature：F-005（覆盖 AC：AC-F005-01、AC-F005-02）
- 路由文件：`backend/src/api/routes/study_plans.py`
- 鉴权：`Depends(get_current_learner)`
- 请求模型：`StudyPlanDraftUpdate`
  - `total_days`: int | None（范围 `PLAN_DAYS_MIN`～`PLAN_DAYS_MAX`）
  - `daily_practice_count`: int | None（范围 `PRACTICE_QUESTIONS_MIN`～`PRACTICE_QUESTIONS_MAX`）
  - `daily_exam_count`: int | None（范围 `EXAM_QUESTIONS_MIN`～`EXAM_QUESTIONS_MAX`）
- 响应模型：`StudyPlanDraftRead`
- 错误码：`VALIDATION_ERROR` 题量或天数越界；`NOT_FOUND` 无草案

### 3.17 API-F005-04 确认开始学习计划：POST /api/study_plans/confirm

- 来源 Feature：F-005（覆盖 AC：AC-F005-01、AC-F005-02、AC-F005-03）
- 路由文件：`backend/src/api/routes/study_plans.py`
- 鉴权：`Depends(get_current_learner)`
- 请求模型：`StudyPlanConfirmRequest`
  - `study_plan_id`: int（必填）
- 响应模型：`StudyPlanActiveRead`
  - `id`: int
  - `status`: Literal["active"]
  - `total_days`: int
  - `daily_practice_count`: int
  - `daily_exam_count`: int
  - `started_at`: datetime
- 错误码：`VALIDATION_ERROR` 题量越界；`CONFLICT` 已有进行中计划

### 3.18 API-F006-01 获取今日计划日状态：GET /api/plan_days/today

- 来源 Feature：F-006（覆盖 AC：AC-F006-01、AC-F006-03）；F-007（AC-F007-02）；F-008（AC-F008-03、AC-F008-04）
- 路由文件：`backend/src/api/routes/plan_days.py`
- 鉴权：`Depends(get_current_learner)`
- 响应模型：`TodayPlanDayStatus`
  - `plan_day_id`: int | None
  - `calendar_date`: date
  - `plan_status`: Literal["no_plan", "not_started", "checkinable", "checked_in", "missed", "closed"] | None
  - `question_status`: Literal["pending", "generating", "ready", "failed"] | None
  - `practice_status`: Literal["not_started", "in_progress", "completed"] | None
  - `exam_status`: Literal["locked", "available", "in_progress", "submitted"] | None
  - `checkin_status`: Literal["not_checked_in", "checked_in", "report_failed"] | None
  - `streak_days`: int
  - `knowledge_points`: list[str]
  - `job_title`: str | None
  - `can_start_practice`: bool
  - `can_start_exam`: bool
  - `can_view_report`: bool
  - `can_retry_questions`: bool
  - `can_retry_report`: bool
- 错误码：无

### 3.19 API-F006-02 触发出题：POST /api/plan_days/today/generate_questions

- 来源 Feature：F-006（覆盖 AC：AC-F006-01、AC-F006-02）
- 路由文件：`backend/src/api/routes/plan_days.py`
- 鉴权：`Depends(get_current_learner)`
- 请求模型：无
- 响应模型：`QuestionGenerationStatus`
  - `status`: Literal["generating", "ready", "failed"]
  - `practice_ready_count`: int
  - `exam_ready_count`: int
  - `required_practice_count`: int
  - `required_exam_count`: int
- 错误码：`NOT_FOUND` 无今日计划日；`CONFLICT` 已打卡日不可重生成
- Plugin：`generate_daily_questions`

### 3.20 API-F006-03 重试出题：POST /api/plan_days/today/generate_questions/retry

- 来源 Feature：F-006（覆盖 AC：AC-F006-03）
- 路由文件：`backend/src/api/routes/plan_days.py`
- 鉴权：`Depends(get_current_learner)`
- 请求模型：无
- 响应模型：同 API-F006-02
- 错误码：`CONFLICT` 超过 `QUESTION_GENERATION_MAX_RETRIES`
- Plugin：`generate_daily_questions`

### 3.21 API-F007-01 开始今日练习：POST /api/practice_sessions

- 来源 Feature：F-007（覆盖 AC：AC-F007-01、AC-F007-03）
- 路由文件：`backend/src/api/routes/practice_sessions.py`
- 鉴权：`Depends(get_current_learner)`
- 请求模型：`PracticeSessionCreate`
  - `plan_day_id`: int（必填，必须为今日且 `question_status=ready`）
- 响应模型：`PracticeSessionRead`
  - `id`: int
  - `plan_day_id`: int
  - `status`: Literal["in_progress", "completed"]
  - `total_questions`: int
  - `answered_count`: int
  - `questions`: list[`PracticeQuestionRead`]（不含 `correct_answer` 直到提交单题后返回解析）
    - `id`: int
    - `order_index`: int
    - `question_type`: Literal["single_choice", "multiple_choice", "true_false"]
    - `stem`: str
    - `options`: list[`QuestionOption`]（`key`: str, `text`: str）
    - `user_answer`: list[str] | None
    - `is_correct`: bool | None
    - `explanation`: str | None
- 错误码：`FORBIDDEN` 非今日；`CONFLICT` 题目未就绪或已打卡

### 3.22 API-F007-02 获取今日练习进度：GET /api/practice_sessions/today

- 来源 Feature：F-007（覆盖 AC：AC-F007-01、AC-F007-02）
- 路由文件：`backend/src/api/routes/practice_sessions.py`
- 鉴权：`Depends(get_current_learner)`
- 响应模型：`PracticeSessionRead | null`
- 错误码：无

### 3.23 API-F007-03 提交单题练习答案：POST /api/practice_sessions/{session_id}/answers

- 来源 Feature：F-007（覆盖 AC：AC-F007-01）
- 路由文件：`backend/src/api/routes/practice_sessions.py`
- 鉴权：`Depends(get_current_learner)`
- 请求模型：`PracticeAnswerSubmit`
  - `question_id`: int（必填）
  - `answer`: list[str]（必填，选项 key 列表）
- 响应模型：`PracticeAnswerResult`
  - `question_id`: int
  - `is_correct`: bool
  - `explanation`: str
  - `answered_count`: int
  - `total_questions`: int
  - `session_status`: Literal["in_progress", "completed"]
- 错误码：`NOT_FOUND`；`CONFLICT` 该题已作答

### 3.24 API-F007-04 完成练习（幂等）：POST /api/practice_sessions/{session_id}/complete

- 来源 Feature：F-007（覆盖 AC：AC-F007-01、AC-F007-02）
- 路由文件：`backend/src/api/routes/practice_sessions.py`
- 鉴权：`Depends(get_current_learner)`
- 请求模型：无
- 响应模型：`PracticeSessionRead`（`status`: `"completed"`）
- 错误码：`CONFLICT` 尚有未作答题目

### 3.25 API-F008-01 开始今日考试：POST /api/exams

- 来源 Feature：F-008（覆盖 AC：AC-F008-01、AC-F008-02）
- 路由文件：`backend/src/api/routes/exams.py`
- 鉴权：`Depends(get_current_learner)`
- 请求模型：`ExamCreate`
  - `plan_day_id`: int（必填，今日；练习已完成）
- 响应模型：`ExamRead`
  - `id`: int
  - `plan_day_id`: int
  - `status`: Literal["in_progress", "submitted"]
  - `total_questions`: int
  - `questions`: list[`ExamQuestionRead`]（无 `correct_answer` / `explanation`）
    - `id`: int
    - `order_index`: int
    - `question_type`: Literal["single_choice", "multiple_choice", "true_false"]
    - `stem`: str
    - `options`: list[`QuestionOption`]
    - `user_answer`: list[str] | None
- 错误码：`CONFLICT` 练习未完成或已打卡

### 3.26 API-F008-02 获取今日考试：GET /api/exams/today

- 来源 Feature：F-008（覆盖 AC：AC-F008-02、AC-F008-03）
- 路由文件：`backend/src/api/routes/exams.py`
- 鉴权：`Depends(get_current_learner)`
- 响应模型：`ExamRead | null`
- 错误码：无

### 3.27 API-F008-03 提交考试试卷：POST /api/exams/{exam_id}/submit

- 来源 Feature：F-008（覆盖 AC：AC-F008-01、AC-F008-03、AC-F008-04）
- 路由文件：`backend/src/api/routes/exams.py`
- 鉴权：`Depends(get_current_learner)`
- 请求模型：`ExamSubmit`
  - `answers`: list[`ExamAnswerItem`]
    - `question_id`: int
    - `answer`: list[str]
- 响应模型：`ExamSubmitResult`
  - `exam_id`: int
  - `status`: Literal["submitted"]
  - `report_status`: Literal["generating", "ready", "failed"]
  - `checkin_status`: Literal["not_checked_in", "checked_in"]
  - `checkin_report_id`: int | None
- 错误码：`VALIDATION_ERROR` 未答完；`CONFLICT` 已打卡（返回已有报告 ID，不新增打卡）
- Plugin：`generate_checkin_report`（评分由客观题对错本地完成，报告文案走 Plugin）

### 3.28 API-F008-04 重试生成打卡报告：POST /api/checkin_reports/today/retry

- 来源 Feature：F-008（覆盖 AC：AC-F008-04）
- 路由文件：`backend/src/api/routes/checkin_reports.py`
- 鉴权：`Depends(get_current_learner)`
- 请求模型：无
- 响应模型：`CheckinReportRead`
- 错误码：`CONFLICT` 无已提交考试或超过 `REPORT_GENERATION_MAX_RETRIES`；报告未成功前 `checkin_status` 保持 `not_checked_in`
- Plugin：`generate_checkin_report`

### 3.29 API-F008-05 获取今日打卡报告：GET /api/checkin_reports/today

- 来源 Feature：F-008（覆盖 AC：AC-F008-01、AC-F008-03）
- 路由文件：`backend/src/api/routes/checkin_reports.py`
- 鉴权：`Depends(get_current_learner)`
- 响应模型：`CheckinReportRead | null`
  - `id`: int
  - `plan_day_id`: int
  - `calendar_date`: date
  - `accuracy_rate`: float（0～1）
  - `streak_days`: int
  - `is_checked_in`: bool
  - `is_historical`: bool = False
  - `question_results`: list[`ReportQuestionResult`]
    - `question_id`: int
    - `order_index`: int
    - `is_correct`: bool
    - `stem`: str
  - `weak_points`: list[str]
  - `tomorrow_preview`: str | None
- 错误码：无

### 3.30 API-F009-01 获取进度日历：GET /api/checkin_records/progress

- 来源 Feature：F-009（覆盖 AC：AC-F009-01、AC-F009-03）
- 路由文件：`backend/src/api/routes/checkin_records.py`
- 鉴权：`Depends(get_current_learner)`
- 查询参数：`year`: int（必填）；`month`: int（必填，1～12）
- 响应模型：`ProgressCalendar`
  - `streak_days`: int
  - `plan_id`: int | None
  - `plan_status`: Literal["active", "completed", "abandoned"] | None
  - `days`: list[`CalendarDay`]
    - `calendar_date`: date
    - `display_status`: Literal["not_started", "checkinable", "checked_in", "missed", "closed"]
    - `has_report`: bool
  - `can_abandon`: bool
- 错误码：无

### 3.31 API-F009-02 获取指定日打卡报告：GET /api/checkin_reports/{calendar_date}

- 来源 Feature：F-009（覆盖 AC：AC-F009-02、AC-F009-03）
- 路由文件：`backend/src/api/routes/checkin_reports.py`
- 鉴权：`Depends(get_current_learner)`
- 路径参数：`calendar_date`: date（`YYYY-MM-DD`）
- 响应模型：`CheckinReportRead`（`is_historical`: true）
- 错误码：`NOT_FOUND` 该日未打卡；漏打日无报告

### 3.32 API-F009-03 获取指定日计划日详情：GET /api/plan_days/{calendar_date}

- 来源 Feature：F-009（覆盖 AC：AC-F009-03）
- 路由文件：`backend/src/api/routes/plan_days.py`
- 鉴权：`Depends(get_current_learner)`
- 路径参数：`calendar_date`: date
- 响应模型：`PlanDayDetail`
  - `calendar_date`: date
  - `display_status`: Literal["not_started", "checkinable", "checked_in", "missed", "closed"]
  - `message`: str（漏打日为「该日未打卡，不能补记」）
  - `can_makeup`: bool = False
- 错误码：`NOT_FOUND`

### 3.33 API-F010-02 放弃计划预览：GET /api/study_plans/{plan_id}/abandon-preview

- 来源 Feature：F-010（覆盖 AC：AC-F010-02）
- 路由文件：`backend/src/api/routes/study_plans.py`
- 鉴权：`Depends(get_current_learner)`
- 响应模型：`AbandonPreview`
  - `plan_id`: int
  - `will_close_dates`: list[date]
  - `will_keep_report_dates`: list[date]
- 错误码：`NOT_FOUND`；`CONFLICT` 非进行中计划

### 3.34 API-F010-01 确认放弃计划：POST /api/study_plans/{plan_id}/abandon

- 来源 Feature：F-010（覆盖 AC：AC-F010-01、AC-F010-02、AC-F010-03）
- 路由文件：`backend/src/api/routes/study_plans.py`
- 鉴权：`Depends(get_current_learner)`
- 请求模型：`StudyPlanAbandonRequest`
  - `confirmed`: bool（必填，必须为 `true`）
- 响应模型：`StudyPlanAbandonResult`
  - `plan_id`: int
  - `status`: Literal["abandoned"]
  - `closed_days_count`: int
- 错误码：`CONFLICT` 非进行中或 `confirmed` 不为 `true`

---

## 4 config 键清单

> 值与选型的单一权威源。`.env` 策略与端口见 `shared/env-policy.md`；密钥字段名见 `shared/security.md`。

| 键名 | 默认值 | 说明 | 使用处 |
|---|---|---|---|
| `DATABASE_PATH` | `data/study-punch-agent.db` | SQLite 数据库文件（从 `backend/` 解析） | `db/session.py` |
| `UPLOAD_DIR` | `data/uploads` | 上传文档持久化目录 | 文档上传 |
| `HOST` | `127.0.0.1` | 后端监听地址 | `main.py` |
| `PORT` | `8099` | Agent 自动开发/Tester 验证端口 | `main.py`、uvicorn |
| `DEBUG` | `true` | 调试模式 | `main.py` |
| `CORS_ORIGINS` | `["http://localhost:5199","http://127.0.0.1:5199","http://localhost:5175","http://127.0.0.1:5175"]` | 允许的前端来源 | `APIServer` |
| `SECRET_KEY` | （无默认，必填） | JWT 签名密钥 | `deps.py`、令牌签发 |
| `JWT_EXPIRE_SECONDS` | `604800` | 访问令牌有效期（7 天） | 登录 |
| `JWT_ALGORITHM` | `HS256` | JWT 算法 | 令牌签发/校验 |
| `PASSWORD_MIN_LENGTH` | `6` | 密码最短长度 | 注册校验 |
| `USERNAME_MIN_LENGTH` | `2` | 账号最短长度 | 注册校验 |
| `USERNAME_MAX_LENGTH` | `32` | 账号最长长度 | 注册校验 |
| `JOB_TITLE_MAX_LENGTH` | `100` | 岗位名称上限 | 学习目标 |
| `DESIRED_OUTCOME_MAX_LENGTH` | `500` | 期望结果上限 | 学习目标 |
| `BOOK_TITLE_MAX_LENGTH` | `200` | 书名上限 | 书名资料 |
| `MAX_DOCUMENTS_PER_GOAL` | `5` | 每个学习目标最多文档数 | 资料上传 |
| `MAX_BOOK_TITLES_PER_GOAL` | `5` | 每个学习目标最多书名数 | 书名资料 |
| `DOC_MAX_SIZE_MB` | `20` | 单文档大小上限（MB） | 上传校验 |
| `DOC_ALLOWED_EXTENSIONS` | `[".pdf",".docx",".txt"]` | 允许扩展名 | 上传校验 |
| `EXTRACTED_TEXT_MAX_CHARS` | `50000` | 单文档提取文本上限字符 | 文档解析 |
| `PLAN_DAYS_MIN` | `1` | 计划最少天数 | 计划确认 |
| `PLAN_DAYS_MAX` | `90` | 计划最多天数 | 计划确认 |
| `PLAN_DAYS_DEFAULT` | `14` | 默认计划天数 | 草案生成 |
| `PRACTICE_QUESTIONS_MIN` | `5` | 每日练习最少题量 | 计划确认 |
| `PRACTICE_QUESTIONS_MAX` | `20` | 每日练习最多题量 | 计划确认 |
| `PRACTICE_QUESTIONS_DEFAULT` | `8` | 默认每日练习题量 | 草案生成 |
| `EXAM_QUESTIONS_MIN` | `3` | 每日考试最少题量 | 计划确认 |
| `EXAM_QUESTIONS_MAX` | `10` | 每日考试最多题量 | 计划确认 |
| `EXAM_QUESTIONS_DEFAULT` | `5` | 默认每日考试题量 | 草案生成 |
| `KNOWLEDGE_ITEMS_MIN_CONFIRM` | `1` | 确认纳入最少条目数 | 知识确认 |
| `ORGANIZE_MAX_RETRIES` | `3` | 知识整理最大重试次数 | F-004 |
| `QUESTION_GENERATION_MAX_RETRIES` | `3` | 出题最大重试次数 | F-006 |
| `REPORT_GENERATION_MAX_RETRIES` | `3` | 报告生成最大重试次数 | F-008 |
| `LLM_BASE_URL` | `https://dashscope.aliyuncs.com/compatible-mode/v1` | 百炼 OpenAI 兼容根 URL | LLM 调用 |
| `LLM_API_KEY` | （无默认，必填） | 百炼 API Key | LLM 调用 |
| `LLM_MODEL` | `qwen-plus` | 对话模型名 | 全部 Plugin |
| `LLM_TIMEOUT_SECONDS` | `120` | LLM 单次请求超时（秒） | LLM 调用 |
| `LLM_MAX_TOKENS` | `4096` | 单次最大生成 token | LLM 调用 |
| `LLM_TEMPERATURE` | `0.3` | 生成温度 | LLM 调用 |
| `HTTP_CLIENT_TIMEOUT_SECONDS` | `30` | httpx 默认超时（秒） | 非 LLM HTTP |
| `SEARCH_TOP_K` | `5` | 行业检索纳入条目上限 | `organize_knowledge` |
| `LLM_ENABLE_SEARCH` | `true` | 行业检索时启用百炼联网搜索 | `organize_knowledge` |
| `APP_TIMEZONE` | `Asia/Shanghai` | 自然日切分与时区 | 计划日、打卡 |
| `BCRYPT_ROUNDS` | `12` | bcrypt 工作因子 | 密码哈希 |
| `VITE_API_BASE_URL` | `/api` | 前端 API 基路径 | `frontend/.env` |
| `VITE_BACKEND_PROXY_TARGET` | `http://127.0.0.1:8099` | Vite 开发代理目标（门禁验收改为 `http://127.0.0.1:8003`） | `vite.config.ts` |
| `FRONTEND_PORT_AGENT` | `5199` | Agent 前端端口 | Vite 启动 |
| `FRONTEND_PORT_ACCEPTANCE` | `5175` | 用户门禁验收前端端口 | Vite 启动 |
| `BACKEND_PORT_ACCEPTANCE` | `8003` | 用户门禁验收后端端口 | uvicorn 启动参数 |

---

## 5 外部服务规格（写死）

| 服务 | URL | 模型/字段 | 用途 | 额度来源 |
|---|---|---|---|---|
| 阿里云百炼（OpenAI 兼容 Chat） | `POST {LLM_BASE_URL}/chat/completions`（默认 `https://dashscope.aliyuncs.com/compatible-mode/v1/chat/completions`） | 模型：`qwen-plus`（config `LLM_MODEL`）；请求体：`{"model":"<LLM_MODEL>","messages":[{"role":"system","content":"..."},{"role":"user","content":"..."}],"temperature":<LLM_TEMPERATURE>,"max_tokens":<LLM_MAX_TOKENS>,"enable_search":<LLM_ENABLE_SEARCH>}`（`enable_search` 仅 `organize_knowledge` 行业检索时置 `true`）；响应取 `choices[0].message.content`；Header：`Authorization: Bearer <LLM_API_KEY>`；httpx `trust_env=False`，超时 `LLM_TIMEOUT_SECONDS` | 知识整理、书名摘要、行业检索、拆计划、出题、打卡报告文案 | 用户提供 `LLM_API_KEY` |

**文档解析（无额外外部服务）**

| 格式 | 方案 |
|---|---|
| `.txt` | 标准库 `open` 读取 UTF-8 |
| `.docx` | 标准库 `zipfile` + `xml.etree.ElementTree` 提取段落文本 |
| `.pdf` | 标准库 `re` 对文本型 PDF 做流式文本抽取；扫描件/无法抽取 → 该资料 `整理失败`，可重试或换格式 |
| 整理 | 提取文本截断至 `EXTRACTED_TEXT_MAX_CHARS` 后送入 `organize_knowledge` Plugin |

**行业联网检索**：不引入白名单外检索框架；通过百炼 `chat/completions` 请求体 `enable_search: true`，由模型返回带来源说明的摘要，服务端截取前 `SEARCH_TOP_K` 条且过滤无 `source_note` 条目（BR-014）。

---

## 6 风险清单

| 风险 | 影响 | 应对 |
|---|---|---|
| 文本型 PDF 抽取失败或乱码 | 文档通道不可用 | 标准库抽取失败标记 `整理失败`；UI 提示换 `.docx`/`.txt`；BR-016 可重试 |
| 百炼联网检索失败或幻觉 | 行业通道缺失或不准 | `industry_channel_ok=false`；允许仅用文档+书名确认（AC-F004-03）；无来源条目不纳入 |
| LLM 出题无参考答案或错题 | 练习/考试不可用 | BR-015：过滤无参考答案题目；不足题量视为未就绪（AC-F006-02） |
| 报告生成失败 | 当日不记打卡 | BR-016 / AC-F008-04：提供重试，不假完成 |
| 扫描件 PDF 不支持 | 用户上传失败 | MVP 明确不支持；上传校验与整理失败文案说明 |
| JWT 密钥泄露 | 账号被盗用 | `SECRET_KEY` 仅 `.env`；文档只写字段名 |
| 单计划约束与放弃 | 用户误操作 | 放弃二次确认（`/abandon`）；历史报告保留（BR-012） |
