# 项目经验

> 当前项目长期有效的经验。  
> Developer / Tester / Bugfix 在任务完成后维护本文件。

---

## Harness 系统经验摘要

新项目开始时，Developer / Tester / Bugfix 需要同时参考：

- 当前项目经验：`.sdd/experience.md`
- 系统级经验：`<SDD_V6>/memory/harness-experience.md`

---

（项目经验将在开发过程中追加）

### T-001: 注册页前端 Mock
- **陷阱**：`mock.md` 要求界面 Mock 数据带 `[Mock]` 标识，但注册页全部中文文案必须以 `docs/prototypes/index.html` 的 `render('register')` 逐字为准（含「创建账号后开始岗位学习。」句末句号）。两者冲突时跟原型，否则 Tester 高保真文案会 FAIL。
- **经验**：API-F001-01 成功信封 `message` 为 `ok`，页面成功提示必须用原型文案「注册成功，请登录」，不能展示 `ok`。重复账号走 Mock 内存里已存在的 `wangli`，返回契约 `CONFLICT` 文案「该账号已注册，请直接登录」，提交后不跳转。空账号或空密码只做前端禁用按钮 + 旁侧「请填写账号和密码」，不发请求。
- **避坑**：Mock handler 必须显式 map `LearnerPublic`（`id` / `username` / `display_name` / `created_at`），禁止把内部实体直接塞进 `data`。默认 `VITE_USE_MOCK=true` 时 `services/learners.ts` 走 `frontend/src/mocks/`，不要打到 Vite `/api` 代理。色值/圆角/间距照抄 `docs/prototypes/design-tokens.md` 与原型 CSS，禁止近似值。

### T-002: 登录页前端 Mock
- **陷阱**：`mock.md` 要求界面 Mock 带 `[Mock]`，登录视图文案必须以 `pageLogin` / `pageLoginGuard` 为准，登录页不得加 `[Mock]`。今日任务完整页属 T-006，占位页才可标 `[Mock]`，且不得渲染计划/知识点/连续天数。
- **经验**：API-F002-01 成功信封 `message` 为 `ok`，页面错误提示用契约/原型文案「账号或密码不正确」，不展示 `ok`。守卫重定向带 `?guard=1`，登录页同一 `#login-err` 展示「请先登录后查看学习数据」。种子账号 `wangli` 的 Mock 口令写在 `frontend/src/mocks/learners.ts` 内部实体，不写进 docs/tasks。Token 用 `mock-token-<id>` 存 localStorage，禁止真实 JWT 签发。登录 401 不得走 axios 拦截器清 token + 整页跳转，否则会冲掉表单错误态。
- **避坑**：登录按钮按原型始终可点（空凭证提交也提示错误，不像注册那样禁用）。账号预填 `wangli`。受保护路由为 `/setup` 及之后；未登录不得渲染学习数据页。Login 响应必须显式构造 `access_token` / `token_type` / `expires_in` / `learner`，禁止把内部实体塞进 `data`。

### T-003: 目标与资料向导前端 Mock
- **陷阱**：`mock.md` 要求界面 Mock 带 `[Mock]`，向导文案必须以 `pageWizard` / `pageWizardBlocked` 为准，不得加 `[Mock]`。`unwrapEnvelope` 若把 HTTP 200 + `data: null` 当失败，API-F003-04 无计划会被误判。警告横幅底色 `#FEF3C7` 来自原型 CSS，不在 design-tokens 表内，不得改成近似色。
- **经验**：进行中计划冲突用 `/setup?blocked=1` 写入 `localStorage mock-setup-blocked`，`/setup?blocked=0` 清除；Mock `GET /api/study_plans/active` 有计划时显式构造 `id/status/job_title/started_at`，无计划返回 `data: null`。横幅用原型全文「已有进行中的学习计划，不能再建立新的目标与资料。请先放弃当前计划。」。「开始整理」禁用条件与原型 `syncWizard` 一致：岗位+期望+(有效文档或书名)。默认示例含 PDF 与书名，清空书名后需点「选择文档」切到「扫描件照片.jpg」才会无资料禁用。点击后 POST 目标/文档/书名再跳转 `/knowledge` 占位，不调用整理 API（属 T-004）。
- **避坑**：文档上传响应 DTO 不含 `book_title`；书名响应必须含 `book_title` 且 `filename` 为 null；当前目标列表项两者都有。向导无顶栏。选择文档点击按原型在合格 PDF 与非法 jpg 间切换；隐藏 `#doc-file` 仅供可选真实文件。扩展名仅 `.pdf/.docx/.txt`。

### T-004: 知识要点确认前端 Mock
- **陷阱**：`mock.md` 要求界面 Mock 带 `[Mock]`，知识确认文案必须以 `pageKnowledge` / `pageKnowledgeFail` / `pageKnowledgeIndustry` 为准，不得加 `[Mock]`，也不得出现「已整理完成」。失败横幅底色 `#FEF2F2`（`--danger-soft`）来自原型 CSS，不在 design-tokens 表内。
- **经验**：场景切换对照向导 `/setup?blocked=1`，用 `/knowledge?fail=1`（全部失败）与 `/knowledge?industry=1`（行业通道失败）；无 query 时必须回到正常三列，避免向导跳转 `/knowledge` 仍停在失败态。API-F004-01 含 `materials`+`message`，API-F004-02 只有 `status`/`industry_channel_ok`/`items`，PATCH/确认各用独立 DTO。书名「查看全书」只出弹窗「不提供全书原文」，不调用真实 LLM。确认纳入后 Mock 跳转 `/plan` 占位（属 T-005）。
- **避坑**：无来源行业条目不得进入列表；行业失败横幅用「行业知识未获取成功，仍可用左侧内容确认。」且文档/书名仍可确认。全部失败时「确认纳入，去拆计划」禁用并展示「重试」+「请先重试，不能拆计划」。条目文案（含书名角标「公开知识摘要，非原文」）跟原型不跟契约示例的缩短句。Mock handler 必须显式 map `KnowledgeItemRead`，禁止把内部实体塞进 `data`。

### T-005: 学习计划确认前端 Mock
- **陷阱**：`mock.md` 要求界面 Mock 带 `[Mock]`，计划确认文案必须以 `pagePlan` 为准，不得加 `[Mock]`。向导无顶栏，本页同样 `showBar(false)`。默认草案 `total_days=14` 但 `plan_days` 只预览 2 天（契约示例与原型一致：第 1 天 8 月 31 日、第 2 天 9 月 1 日）。日期格式为 `8 月 31 日`（月日前空格）。题量范围文案用全角 `～`。
- **经验**：越界禁用只跟原型 `sync()`：练习 <5 或 >20、考试 <3 或 >10；天数不参与禁用。`#plan-err` 固定文案「题量超出允许范围，不能确认」。确认成功跳转 `/today` 占位（完整今日页属 T-006）。待确认标记写入 `localStorage mock-plan-status=draft`，确认后改为 `active`，供 T-006 判断「开始今日练习」不可用。草案/确认/进行中摘要三个 DTO 分开：`StudyPlanDraftRead` 含 `plan_days`，`StudyPlanConfirmResponse` 含 `started_at` 不含 `job_title`，`StudyPlanActive` 含 `job_title`。
- **避坑**：直接打开 `/plan` 且尚无已纳入条目时，Mock 会补种子并纳入默认条目；若知识页已有 pending 但未确认，则返回「没有可拆计划的知识条目」。不要把内部计划实体直接塞进 `data`。不要在本任务实现完整今日任务页。重置计划态需清 `mock-plan-status`。

### T-006: 今日任务前端 Mock
- **陷阱**：`mock.md` 要求界面 Mock 带 `[Mock]`，今日任务文案必须以 `pageToday` 各态为准，不得加 `[Mock]`。练习/考试/报告完整页属 T-007/T-008/T-009，主按钮只跳占位路由。完整放弃对话框属 T-010，本页只保留「放弃当前计划」入口。
- **经验**：无 query 时按 `mock-plan-status` 派生：`none`→空态、`draft`→就绪布局但 `can_start_practice=false`（AC-F005-03）、`active`→就绪。场景开关沿用 `?fail=1`：`fail` 出题失败、`loading` 出题中、`examoff` 考试禁用、`exam` 可考试、`done` 已打卡、`reportfail` 报告失败、`empty` 无计划、`draft` 待确认。GET `/api/plan_days/today` 必须显式构造 `TodayPlanDayStatus`，禁止把内部实体塞进 `data`。空态文案「还没有学习计划」+「设定学习目标」；失败文案「题目还没准备好，请重试。今日尚未打卡。」与「报告未生成，今日尚未打卡。」跟原型。连续天数未打卡用 `.metric.warn`（`#B45309`），已打卡用 Primary。
- **避坑**：考试入口只在 ready/examoff（及 draft）出现且禁用，旁注「请先完成今日练习」；loading/genfail 不渲染考试按钮。`plan_day_id` 为 null 时不要用 `??` 回落到默认 id。不要启动开发服务器。重置今日场景去掉 query 即可，待确认仍看 `mock-plan-status`。

### T-007: 今日练习前端 Mock
- **陷阱**：`mock.md` 要求界面 Mock 带 `[Mock]`，练习文案必须以 `pagePractice` 为准（进度「第 N 题 / 共 2 题 · 练习（提交后可见解析）」、按钮「提交本题 / 下一题 / 完成练习」、反馈「正确。」「错误。」紧接解析），不得加 `[Mock]`。考试完整页属 T-008，完成练习后回到今日任务可考试态，主按钮「开始今日考试」再 Mock 跳转 `/today/exam` 占位。
- **经验**：API-F007-01/02/04 用 `PracticeSessionRead`（题目不含 `correct_answer`，未作答 `explanation` 为 null），API-F007-03 用独立 `PracticeAnswerResult`。非今日 `plan_day_id` 返回 403「只能完成今天的练习」。未答完完成练习返回 409「请先完成今日练习」。练习进行中写入 `localStorage mock-practice-status=in_progress`，全部答完改为 `completed`；无 query 时 T-006 `resolveScene` 据此派生 examoff/exam，保证未练完「开始今日考试」仍禁用。
- **避坑**：选项只展示契约 `text`，不要拼 A/B/C。正确色 `#0F766E`（`.ok`）、错误色 `#B91C1C`（`.err`），卡片 `max-width:720px` 跟原型。两题文案跟原型 `practiceItems`，不要用契约示例缩短题干。不要提供其他日期或补做入口。重置练习进度需清 `mock-practice-status` 与 `mock-practice-session`。不要启动开发服务器。

### T-008: 今日考试前端 Mock
- **陷阱**：`mock.md` 要求界面 Mock 带 `[Mock]`，考试文案必须以 `pageExam` / `pageExamFail` 为准（提示「考试 · 提交前看不到对错与解释」、按钮「提交试卷」、旁注「请答完所有题目」、失败横幅「报告未生成，今日尚未打卡。」），不得加 `[Mock]`。打卡报告完整页属 T-009，交卷成功只 Mock 跳转 `/today/report` 占位。
- **经验**：考试页一次出示全部题目（不是练习的逐题），题干格式 `第 N 题　` 用全角空格。`ExamQuestionRead` 不得含 `correct_answer` / `explanation` / `is_correct`。API-F008-03 成功用独立 `ExamSubmitResult`，已打卡再提交仍 200 且 `checkin_status=checked_in`、同一 `checkin_report_id`，页面不出现新增打卡提示。`/today/exam?fail=1` 直接出示 `pageExamFail`；`/today/exam?done=1` 预填已交卷并可再次提交。练习未完成 POST `/api/exams` 返回 409「请先完成今日练习」。
- **避坑**：选项只展示契约 `text`，不要拼 A/B/C，进行中不要渲染解析区。失败横幅底色 `#FEF2F2`（`--danger-soft`）跟原型，不在 design-tokens 表内。交卷成功写 `mock-checkin-status=checked_in`，供今日任务派生已打卡。重置需清 `mock-exam-session`、`mock-exam-scene`、`mock-checkin-status`。不要实现 API-F008-04/05。不要启动开发服务器。

### T-009: 打卡报告前端 Mock
- **陷阱**：`mock.md` 要求界面 Mock 带 `[Mock]`，报告文案必须以 `pageReport('today')` / `pageReport('history')` 为准（徽章「今日已打卡 / 历史回看」、标题「打卡报告 · 8 月 30 日」、指标「考试 4 对 1 错」「4 天」「已打卡」、清单「第 N 题　正确/错误」全角空格、薄弱点与明日预告、按钮「返回今日 / 返回进度」），不得加 `[Mock]`，不得出现「再打一次卡」。完整进度日历属 T-010。
- **经验**：API-F008-05 无报告时 `data` 为 null（未打卡/报告失败）；成功 `CheckinReportRead` 的 `is_historical=false`。API-F009-02 漏打日 404「该日未打卡，不能补记」；已打卡日 `is_historical=true`。对错清单只渲染「第 N 题　正确/错误」，不要把 `stem` 拼进列表。原型当日与历史报告都写 8 月 30 日，Mock 今日报告 `calendar_date` 用 `2026-08-30` 对齐文案。历史入口先用当日报告页 `打开该日报告` 链到 `/report/2026-08-30`。
- **避坑**：Mock handler 必须显式 map `CheckinReportRead`，禁止把内部实体塞进 `data`。历史回看顶栏点亮「进度」。三列 `.metric` 用 Primary `#0F766E`。不要实现进度月历或 API-F008-04。不要启动开发服务器。重置需清 `mock-checkin-status`。

### T-010: 进度日历与放弃确认前端 Mock
- **陷阱**：`mock.md` 要求界面 Mock 带 `[Mock]`，进度与放弃文案必须以 `pageProgress` / `pageProgressClosed` / `openAbandon()` 为准，不得加 `[Mock]`，不得出现「补打卡」或「补做练习」。登录后顶栏仅「今日 / 进度」。
- **经验**：API-F009-01 显式构造 `streak_days/plan_id/plan_status/can_abandon/days[]`（`calendar_date/display_status/has_report`）。默认八月 25–27 未开始、28/30 已打卡、29 已漏打、31 可打卡；`/progress?closed=1` 或 `mock-plan-status=abandoned` 时 31 为已关闭且无放弃入口。已打卡日跳转 T-009 `/report/:date`。漏打日只展示原型句「未打卡，不能补记…」，不调用补记接口。放弃对话框取消不发 API-F010-01；确认才 POST `{confirmed:true}`，成功后 Mock 跳转 `/setup`。预览文案由 API-F010-02 日期格式化为「将关闭：9 月 1 日、9 月 2 日等未完成日。将保留：8 月 30 日打卡报告。」
- **避坑**：月历是 7 列 `grid-4` 且 gap 8px，可打卡日用 `.day.today` 底色 `#FEF3C7`（原型 CSS，不在 design-tokens 表内）。危险按钮 `#B91C1C`。点遮罩不得关闭放弃层。今日页「放弃当前计划」必须打开同一对话框，不要再走占位路由。不要启动开发服务器。重置进度关闭态去掉 `closed` query 并清 `mock-plan-status`。

### T-011: 前端 Mock 总验收
- **陷阱**：T-001～T-010 各自用 localStorage 场景开关（`mock-plan-status`、`mock-setup-blocked`、练习/考试/打卡进度）且未绑学习者。注册新账号后仍会吃到上一任务留下的 `active`，主路径「注册 → 登录 → 向导」会直接进今日任务或向导被拦截。报告失败「重试生成报告」若只跳 `/today/report`，GET 返回 `data: null` 会落到空白页。
- **经验**：计划状态与向导拦截必须带 `mock-plan-learner-id` / blocked-learner；无 owner 的遗留键只认种子账号 `wangli`(id=1)。确认计划时清掉练习/考试/打卡进度，保证今日从「可练习」开始。报告失败走 API-F008-04 `POST /api/checkin_reports/today/retry`，成功后才进报告页；报告页无数据时出示原型考试失败文案，不得空白。
- **避坑**：不要重写各页。原型走查失败态用 query（`/knowledge?fail=1`、`/today?fail=1`、`/today?reportfail=1`、`/today/exam?fail=1`、题量越界、漏打日、放弃取消/确认）。登录后 chrome 仅「今日 / 进度」，无 `[Mock]`。不要启动开发服务器。`VITE_USE_MOCK=true`。不要改 tasks.json status。

### T-012: 后端脚手架与 pycore 集成
- **陷阱**：项目内 `pycore/` 没有 `pyproject.toml`，不能按字面从该路径复制。pycore `ConfigManager` 默认只注册 TOML 加载器，直接 `load(..., "backend/.env")` 会报无 loader。模板 `deps.py` 从 `pycore.integrations.db.session` 导入 `get_db`，运行时禁用。Windows 项目 `.venv` 可执行文件是 `python.exe` 而不是 `python3.exe`。
- **经验**：项目根 `pyproject.toml` 从 harness 根 pycore 配置复制后，把 ruff/mypy/pytest 范围收敛到 `backend/src` 与 `backend/tests`，`extend-exclude`/`exclude`/`testpaths` 都不要包含 `pycore/`。配置用 `DotEnvConfigLoader` 注册到 `ConfigManager`，`init_config()` 固定 `use_env=False`，`.env` 路径用 `backend/src/core/config.py` 的 `__file__` 解析到 `backend/.env`，不依赖 cwd。`SECRET_KEY` 已配置于 `backend/.env`，无默认值。日志用 `pycore.core.get_logger()`。短时启动：`cd backend` 且 `PYTHONPATH=..`。
- **避坑**：不要 `FastAPI()`；不要 `os.getenv` 读业务配置；不要把 `pycore/` 纳入质量门禁；本任务不要实现业务 API、全量 config 键、`db/session.py` 或 `get_current_learner`。ruff B008 会误伤 FastAPI `Depends()`，模板行加 noqa 即可。不要把密钥写入 `.md`/`.json`。不要改 `tasks.json` status，不要 commit。

### T-013: 配置加载与 .env.example
- **陷阱**：tech-spec §4 把 `VITE_*` / 前后端端口键与后端键写在同一张表；`LLM_API_KEY` 在表里是必填，但 `tasks.json` / Plan 当前是 fallback 降级，不能按必填去假写 key。pycore `ConfigManager` 是单例，配置单测必须 `reset()` 后再恢复运行时 `.env`，否则会污染脚手架冒烟测试。
- **经验**：`AppSettings` 字段名 = §4 键名小写，默认值照抄 tech-spec，不自造 `database_url` 等别名。`SECRET_KEY` 无默认、仅存在于 `backend/.env`（T-012 已生成则保留）。`LLM_API_KEY` 默认空字符串，`.env.example` 写「可空/降级」。`.env` 与 `.env.example` 键集合必须 49 项一一对应；数组键用 JSON。加载仍走已有 `DotEnvConfigLoader` + `use_env=False`，不重写 ConfigManager。
- **避坑**：不要把真实密钥写入 `.md` / `.json` / 测试 / 回复。不要实现业务 API、DB 表或 JWT 签发（属后续任务）。不要 `os.getenv`。不要把 `pycore/` 纳入门禁。测试用临时 `.env` 与占位密钥，不要读取运行时 `SECRET_KEY` 值。不要改 `tasks.json` status，不要 commit。

### T-014: 数据库骨架与 init_db.py
- **陷阱**：`cd backend && PYTHONPATH=.. python scripts/init_db.py` 时 `sys.path` 只有项目根（pycore），没有 `backend/`，直接 `from src.db` 会 ModuleNotFoundError。测试若 `from src.db.session import engine` 后 `drop_all` 会清掉真实 `data/study-punch-agent.db`。`main.py` 若在 `init_config()` 之前导入 session，ConfigManager 未加载会失败。
- **经验**：从 pycore `integrations/db/models.py` 与 `session.py` 复制后扩展；运行时 `get_db` 必须来自 `src.db.session`。`DATABASE_PATH=data/study-punch-agent.db` 用 session.py 的 `__file__` 解析到 `backend/data/` 绝对路径并 `mkdir` 父目录，再生成 `sqlite+aiosqlite` URL。init_db.py 把 `backend/` 插入 `sys.path`。schema 单测用 `tmp_path` 独立 SQLite `create_all`，禁止对运行时 engine 清表。pytest 后复查真实库 14 张表仍在（含 `organize_retry_count`、`UNIQUE(learner_id, calendar_date)`）。
- **避坑**：不要重写 ConfigManager / APIServer。不要从 `pycore.integrations.db.session` 导入运行时 DB。不要漏 data-model 表或自造字段名。不要把密钥写入文档。不要改 `tasks.json` status，不要 commit。Windows 用项目 `.venv\Scripts\python.exe`。

### T-015: 健康检查、CORS 与认证依赖
- **陷阱**：HTTPBearer 默认 `auto_error=True` 会把缺凭证打成 403，不是契约 401。FastAPI 默认 `HTTPException` 信封是 `{"detail":...}`，不是 `{"code","message","data"}`。新版 FastAPI 的 `app.routes` 把 `include_router` 收成 `_IncludedRouter`，直接扫 `path` 找不到探测路由。
- **经验**：`GET /health` 与 CORS 由 `APIServer` + `settings.cors_origins` 提供，不要重写 FastAPI/CORS。JWT 用标准库 `hmac`+`hashlib`+`json`+`base64` 做 HS256，禁止 PyJWT。`get_current_learner` 必须是路由级 `Depends`，401 文案用契约「请先登录后查看学习数据」。为验 401 只加 `/api/_internal/auth_probe`，不要做 `POST /api/learners/login`（属 T-017）。
- **避坑**：SECRET_KEY 只从 `backend/.env` 经 ConfigManager 读，不要写入 `.md`/测试打印。认证不要进 `app.user_middleware`。测试用 TestClient，不对运行时库 `drop_all`。短时启动：`cd backend && PYTHONPATH=..` 端口 8099。不要改 `tasks.json` status，不要 commit。

### T-016: 学习者注册功能闭环
- **陷阱**：`VITE_USE_MOCK=false` 若全局关掉所有 Mock，登录等未闭环页会打到尚未实现的真实 API。pycore `success_response` / `error_response` 字段是 `success/error_code`，产品契约是 `{code,message,data}`；Pydantic 缺字段默认 422 不是契约 400。
- **经验**：用 pycore 信封工厂再映射成契约信封。密码 `bcrypt`（`BCRYPT_ROUNDS` 来自 config），禁止 passlib、禁止明文落库。注册 Service 校验长度读 `USERNAME_*` / `PASSWORD_MIN_LENGTH`，不要在 Pydantic `Field` 里写死 6/2/32。测试用 `tmp_path` 覆盖 `get_db`，禁止对运行时 `study-punch-agent.db` `drop_all`。前端 `shouldUseMock('register')`：仅注册在 `VITE_USE_MOCK=false` 时走真实 `POST /api/learners`，其余 feature 仍 Mock。页面成功文案跟原型「注册成功，请登录」，不要展示信封 `ok`。
- **避坑**：不要实现 `POST /api/learners/login` 或 `GET /api/learners/me`（属 T-017）。不要改 Vite 代理默认 8099。不要把密钥写入 `.md`/`.json`。不要改 `tasks.json` status，不要 commit。Windows 用项目 `.venv\Scripts\python.exe`。

### T-017: 学习者登录功能闭环
- **陷阱**：登录 401 若走 axios 拦截器清 token + 整页跳转，会冲掉「账号或密码不正确」。刷新后 `getCurrentLearner` 的 401 同样不能先整页跳转，否则路由守卫无法落到 `?guard=1` 文案。`VITE_USE_MOCK=false` 后真实 JWT 不是 `mock-token-<id>`，未闭环 Mock 页会 401 并误清登录态。
- **经验**：登录挂在 `POST /api/learners/login`（learners 动作，不是独立 login 资源）。JWT 用已有标准库 `encode_jwt`，`SECRET_KEY` / `JWT_EXPIRE_SECONDS` / `JWT_ALGORITHM` 只从 ConfigManager 读。错误凭证统一 401「账号或密码不正确」；`GET /api/learners/me` 无令牌仍用「请先登录后查看学习数据」。前端 `shouldUseMock('login'|'me')`：仅这两端在 `VITE_USE_MOCK=false` 时走真实 API。守卫 `restoreSession` 调真实 `/me` 保持刷新登录。登录落地：有 Mock 进行中计划去 `/today`，否则 `/setup`。
- **避坑**：不要实现向导资料 API（T-018）。不要把密钥或 JWT 写入 `.md`/测试打印/回复。测试用 `tmp_path` + `get_db` 覆盖，禁止对运行时库 `drop_all`。短时启动：`cd backend && PYTHONPATH=..` 端口 8099。不要改 `tasks.json` status，不要 commit。Windows 用项目 `.venv\Scripts\python.exe`。

### T-018: 建立学习目标与资料功能闭环
- **陷阱**：契约编号与路径顺序不一致：`GET /api/study_plans/active` 是 API-F003-04，`GET /api/learning_goals/current` 是 API-F003-05。文档上传 DTO 不含 `book_title`，书名 DTO 必须含 `book_title` 且 `filename` 为 null。`isMockEnabled()` 在 `VITE_USE_MOCK=false` 时仍为 true（未闭环 feature 继续 Mock），向导必须按端点 `shouldUseMock`。
- **经验**：五个真实 API 均走 `Depends(get_current_learner)`。`UPLOAD_DIR` 相对 `backend/` 解析为绝对路径后落盘。进行中计划时创建目标返回 409「请先放弃当前计划」，现有计划不变。无资料时 `can_start_organize=false`。测试用 `tmp_path` 覆盖 `get_db` 与 `upload_dir`，禁止对运行时库 `drop_all`。上传依赖 `python-multipart`。
- **避坑**：不要实现 `organize_knowledge` / 知识确认 API（T-019）。不要改向导原型文案与视觉。不要把密钥或 JWT 写入 `.md`/测试打印/回复。短时启动：`cd backend && PYTHONPATH=..`。不要改 `tasks.json` status，不要 commit。Windows 用项目 `.venv\Scripts\python.exe`。

### T-019: 整理并确认知识要点功能闭环
- **陷阱**：`VITE_USE_MOCK=false` 时 `isMockEnabled()` 仍为 true（未闭环 feature 继续 Mock），知识页必须按端点 `shouldUseMock`，不能再用全局 Mock 开关。用户明确不提供百炼 `LLM_API_KEY` 时，禁止为「探索响应结构」打真实 LLM；developer.md 的真实联调条款对本任务以编排器降级说明为准。
- **经验**：整理/重试走 Router → PluginRegistry → `organize_knowledge` Plugin → `KnowledgeOrganizeService`。`LLM_API_KEY` 为空时走 fallback 占位（三列原型文案或测试开关 `all_failed` / `industry_failed`），httpx `AsyncClient(trust_env=False)` 仅在字段非空时创建。全部失败文案「整理失败，请重试。尚未完成知识整理。」，确认 409「请先重试，不能拆计划」；书名 `source_note` 为「公开知识摘要，非原文」。确认纳入后只跳转 `/plan`，不实现 `generate_study_plan`（T-020）。测试用 `tmp_path` 覆盖 `get_db`，禁止对运行时库 `drop_all`。
- **避坑**：不要宣称真实百炼联调通过。不要把密钥写入 `.md`/`.json`/测试打印/回复。不要重写注册/登录/向导。页面无 `[Mock]`。短时启动：`cd backend && PYTHONPATH=..`。不要改 `tasks.json` status，不要 commit。Windows 用项目 `.venv\Scripts\python.exe`。

### T-020: 确认学习计划功能闭环
- **陷阱**：`VITE_USE_MOCK=false` 时 `isMockEnabled()` 仍为 true，F005 必须按端点 `shouldUseMock`。确认后今日页若仍走 Mock，会读不到真实 draft/active，AC-F005-03 会假失败。Windows 上 `ZoneInfo('Asia/Shanghai')` 需要项目依赖 `tzdata`。用户明确不提供百炼 `LLM_API_KEY` 时，禁止为探索响应打真实 LLM。
- **经验**：草案生成走 Router → PluginRegistry → `generate_study_plan` Plugin → `StudyPlanService`。`LLM_API_KEY` 为空时走 fallback 占位按日草案，不创建 httpx 客户端。练习 5～20、考试 3～10 越界：前端禁用并提示「题量超出允许范围，不能确认」，PATCH/确认返回 400，计划保持 draft。`GET /api/plan_days/today` 在待确认时 `can_start_practice=false` 且 `can_start_exam=false`。确认后 `study_plans.status=active`、计划日 `not_started`。不要实现 `generate_daily_questions`（T-021）。测试用 `tmp_path` 覆盖 `get_db`，禁止对运行时库 `drop_all`。
- **避坑**：真实百炼未验收。不要把密钥写入 `.md`/`.json`/测试打印/回复。不要重写 F001–F004 页面视觉。页面无 `[Mock]`。短时启动：`cd backend && PYTHONPATH=..`。不要改 `tasks.json` status，不要 commit。Windows 用项目 `.venv\Scripts\python.exe`。

### T-021: 生成每日题目功能闭环
- **陷阱**：`VITE_USE_MOCK=false` 时 `isMockEnabled()` 仍为 true，出题必须按端点 `shouldUseMock('todayStatus'|'generateQuestions'|'retryQuestions')`。GET `/api/plan_days/today` 在进行中计划的今日日应派生 `plan_status=checkinable`，否则今日页会把 pending 当成待确认草案而不自动出题。用户明确不提供百炼 `LLM_API_KEY` 时，禁止为探索响应打真实 LLM。
- **经验**：出题走 Router → PluginRegistry → `generate_daily_questions` Plugin → `QuestionGenerateService`。`LLM_API_KEY` 为空时走 fallback 占位题目（必须带参考答案），不创建 httpx 客户端。无答案题过滤后不落库、不计入 ready_count；不足计划题量则 `question_status=failed`，`can_start_practice=false`，`can_retry_questions=true`。今日页 pending 时先出示「题目准备中」再 POST generate；失败主按钮「重试出题」。练习作答属 T-022，按钮只跳 `/today/practice`。测试用 `tmp_path` 覆盖 `get_db`，禁止对运行时库 `drop_all`。
- **避坑**：真实百炼未验收。不要把密钥写入 `.md`/`.json`/测试打印/回复。不要重写 F001–F005 页面视觉。页面无 `[Mock]`。短时启动：`cd backend && PYTHONPATH=..`。不要改 `tasks.json` status，不要 commit。Windows 用项目 `.venv\Scripts\python.exe`。





