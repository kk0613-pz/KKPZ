# API 契约

> 契约权威。接口技术形态沿用 `docs/tech-spec.md` §3 编号与路由，不另设一套。Mock、前端类型、后端实现与测试均以本文档为准。响应信封见 `harness-core/specification/default/backend/api-design.md`。

## 通用约定

### 成功 / 错误信封

成功：

```json
{"code": 200, "message": "ok", "data": {}}
```

失败：

```json
{"code": "VALIDATION_ERROR", "message": "参数验证失败", "data": null}
```

`data` 为业务对象、列表或 `null`。禁止返回裸对象或裸数组。

### HTTP 状态码

| HTTP | 信封 code | 含义 |
|---|---|---|
| 200 | 200 | 成功 |
| 400 | VALIDATION_ERROR | 参数不合规 |
| 401 | UNAUTHORIZED | 未认证或凭证错误 |
| 403 | FORBIDDEN | 非本人或业务禁止 |
| 404 | NOT_FOUND | 资源不存在 |
| 409 | CONFLICT | 状态冲突（已有进行中计划、未练完就考试、同日重复打卡等） |
| 500 | INTERNAL_ERROR | 服务器内部错误 |

### 分页、排序、筛选

MVP 列表接口均按当前学习者 + 当前目标/计划过滤，不使用分页。进度日历用 `year`、`month` 筛选。

### 鉴权

- 注册、登录：无令牌
- 其余接口：`Authorization: Bearer <access_token>`，依赖 `get_current_learner`
- 未登录访问受保护接口：HTTP 401 / `UNAUTHORIZED`（覆盖 AC-F002-03）

### 幂等

- `POST /api/practice_sessions/{id}/complete`：已完成则原样返回
- `POST /api/exams/{id}/submit`：已打卡则不新增 `checkin_records`，返回已有报告
- `POST /api/study_plans/{id}/abandon`：`confirmed` 必须为 true；重复放弃已放弃计划返回 `CONFLICT`

### 时间、枚举、空值

- 日期：`YYYY-MM-DD`，时区 `APP_TIMEZONE`
- 日期时间：ISO-8601，UTC
- 枚举：与 tech-spec Literal 一致的 snake_case 字符串
- 空：JSON `null`；无进行中计划、无今日练习时 `data` 可为 `null`

无 API 说明：AC-F010-03（放弃对话框点取消）不调用后端，属纯前端。

---

## API-F001-01 学习者注册

- 来源 Feature：F-001
- 覆盖 AC：AC-F001-01、AC-F001-02、AC-F001-03
- 业务动作：访问者提交账号密码，获得有效学习者
- Method / Path：POST /api/learners
- 权限：无
- 幂等性：同一 username 第二次返回 CONFLICT，不创建第二条

### 请求

- Request Body：`username` string 必填；`password` string 必填，长度 ≥ `PASSWORD_MIN_LENGTH`

### 成功响应

- HTTP 200

```json
{"code": 200, "message": "ok", "data": {"id": 1, "username": "wangli", "display_name": null, "created_at": "2026-08-31T04:00:00Z"}}
```

### 失败响应

| 场景 | HTTP | 业务错误码 | 返回内容 |
|---|---|---|---|
| 缺字段或密码过短 | 400 | VALIDATION_ERROR | `{"code":"VALIDATION_ERROR","message":"请填写账号和密码","data":null}` |
| 账号已存在 | 409 | CONFLICT | `{"code":"CONFLICT","message":"该账号已注册，请直接登录","data":null}` |

### 数据影响

- 创建实体：learners
- 状态变化：无账号 → 有效学习者

---

## API-F002-01 学习者登录

- 来源 Feature：F-002
- 覆盖 AC：AC-F002-01、AC-F002-02
- 业务动作：核验凭证并签发访问令牌
- Method / Path：POST /api/learners/login
- 权限：无
- 幂等性：每次成功签发新令牌

### 请求

- Request Body：`username` string；`password` string

### 成功响应

- HTTP 200

```json
{"code": 200, "message": "ok", "data": {"access_token": "eyJhbGciOiJIUzI1NiJ9.example", "token_type": "bearer", "expires_in": 604800, "learner": {"id": 1, "username": "wangli", "display_name": "王立", "created_at": "2026-08-31T04:00:00Z"}}}
```

### 失败响应

| 场景 | HTTP | 业务错误码 | 返回内容 |
|---|---|---|---|
| 账号或密码不正确 | 401 | UNAUTHORIZED | `{"code":"UNAUTHORIZED","message":"账号或密码不正确","data":null}` |

### 数据影响

- 读取实体：learners
- 不修改学习者生命周期

---

## API-F002-03 获取当前学习者

- 来源 Feature：F-002
- 覆盖 AC：AC-F002-03
- 业务动作：用令牌取回本人身份；失败则前端不得展示学习数据
- Method / Path：GET /api/learners/me
- 权限：已登录学习者
- 幂等性：只读

### 成功响应

- HTTP 200

```json
{"code": 200, "message": "ok", "data": {"id": 1, "username": "wangli", "display_name": "王立", "created_at": "2026-08-31T04:00:00Z"}}
```

### 失败响应

| 场景 | HTTP | 业务错误码 | 返回内容 |
|---|---|---|---|
| 无令牌或失效 | 401 | UNAUTHORIZED | `{"code":"UNAUTHORIZED","message":"请先登录后查看学习数据","data":null}` |

### 数据影响

- 读取实体：learners

---

## API-F003-04 检查进行中计划

- 来源 Feature：F-003
- 覆盖 AC：AC-F003-03
- 业务动作：查询本人是否已有 active 计划
- Method / Path：GET /api/study_plans/active
- 权限：已登录
- 幂等性：只读

### 成功响应

- HTTP 200，无计划时 `data` 为 null

```json
{"code": 200, "message": "ok", "data": {"id": 10, "status": "active", "job_title": "银行对公客户经理", "started_at": "2026-08-31T05:00:00Z"}}
```

无计划：`{"code":200,"message":"ok","data":null}`

### 数据影响

- 读取实体：study_plans、learning_goals

---

## API-F003-01 创建学习目标

- 来源 Feature：F-003
- 覆盖 AC：AC-F003-01
- 业务动作：写入岗位意向、岗位与期望结果
- Method / Path：POST /api/learning_goals
- 权限：已登录；已有 active 计划则 CONFLICT
- 幂等性：每次创建新草稿目标

### 请求

```json
{"intent": "on_job", "job_title": "银行对公客户经理", "desired_outcome": "能讲清贷前调查要点和近期对公信贷政策变化"}
```

### 成功响应

- HTTP 200

```json
{"code": 200, "message": "ok", "data": {"id": 3, "intent": "on_job", "job_title": "银行对公客户经理", "desired_outcome": "能讲清贷前调查要点和近期对公信贷政策变化", "status": "draft", "created_at": "2026-08-31T05:10:00Z"}}
```

### 失败响应

| 场景 | HTTP | 业务错误码 | 返回内容 |
|---|---|---|---|
| 已有进行中计划 | 409 | CONFLICT | `{"code":"CONFLICT","message":"请先放弃当前计划","data":null}` |
| 岗位或期望为空 | 400 | VALIDATION_ERROR | `{"code":"VALIDATION_ERROR","message":"请填写岗位目标","data":null}` |

### 数据影响

- 创建实体：learning_goals
- 状态变化：目标 draft

---

## API-F003-02 上传文档资料

- 来源 Feature：F-003
- 覆盖 AC：AC-F003-01、AC-F003-02
- 业务动作：上传 PDF/Word/纯文本
- Method / Path：POST /api/materials/documents
- 权限：已登录且目标属于本人
- 幂等性：每次上传一条 materials

### 请求

- multipart/form-data：`learning_goal_id` int；`file` 文件，扩展名 ∈ `DOC_ALLOWED_EXTENSIONS`，大小 ≤ `DOC_MAX_SIZE_MB`

### 成功响应

- HTTP 200

```json
{"code": 200, "message": "ok", "data": {"id": 7, "learning_goal_id": 3, "material_type": "document", "filename": "对公客户经理岗位说明书.pdf", "status": "submitted", "created_at": "2026-08-31T05:11:00Z"}}
```

### 失败响应

| 场景 | HTTP | 业务错误码 | 返回内容 |
|---|---|---|---|
| 扩展名不支持 | 400 | VALIDATION_ERROR | `{"code":"VALIDATION_ERROR","message":"该文件不能用于整理","data":null}` |
| 超过文档数上限 | 409 | CONFLICT | `{"code":"CONFLICT","message":"文档数量已达上限","data":null}` |
| 目标不存在 | 404 | NOT_FOUND | `{"code":"NOT_FOUND","message":"学习目标不存在","data":null}` |

### 数据影响

- 创建实体：materials（document, submitted）

---

## API-F003-03 添加书名资料

- 来源 Feature：F-003
- 覆盖 AC：AC-F003-01、AC-F003-02
- 业务动作：登记书名（不拉取全书）
- Method / Path：POST /api/materials/books
- 权限：已登录

### 请求

```json
{"learning_goal_id": 3, "book_title": "商业银行风险管理"}
```

### 成功响应

- HTTP 200

```json
{"code": 200, "message": "ok", "data": {"id": 8, "learning_goal_id": 3, "material_type": "book", "filename": null, "status": "submitted", "created_at": "2026-08-31T05:12:00Z"}}
```

响应 DTO 另含 `book_title` 字段 `"商业银行风险管理"`（与 MaterialRead 扩展一致）。完整示例如下：

```json
{"code": 200, "message": "ok", "data": {"id": 8, "learning_goal_id": 3, "material_type": "book", "filename": null, "book_title": "商业银行风险管理", "status": "submitted", "created_at": "2026-08-31T05:12:00Z"}}
```

### 失败响应

| 场景 | HTTP | 业务错误码 | 返回内容 |
|---|---|---|---|
| 书名为空 | 400 | VALIDATION_ERROR | `{"code":"VALIDATION_ERROR","message":"请填写书名","data":null}` |
| 超过书名数上限 | 409 | CONFLICT | `{"code":"CONFLICT","message":"书名数量已达上限","data":null}` |

### 数据影响

- 创建实体：materials（book）

---

## API-F003-05 获取当前学习目标与资料

- 来源 Feature：F-003
- 覆盖 AC：AC-F003-01、AC-F003-03
- 业务动作：判断能否开始整理（目标完整且至少一种资料且无 active 计划）
- Method / Path：GET /api/learning_goals/current
- 权限：已登录
- 幂等性：只读

### 成功响应

- HTTP 200

```json
{"code": 200, "message": "ok", "data": {"goal": {"id": 3, "intent": "on_job", "job_title": "银行对公客户经理", "desired_outcome": "能讲清贷前调查要点和近期对公信贷政策变化", "status": "draft", "created_at": "2026-08-31T05:10:00Z"}, "materials": [{"id": 7, "learning_goal_id": 3, "material_type": "document", "filename": "对公客户经理岗位说明书.pdf", "book_title": null, "status": "submitted", "created_at": "2026-08-31T05:11:00Z"}, {"id": 8, "learning_goal_id": 3, "material_type": "book", "filename": null, "book_title": "商业银行风险管理", "status": "submitted", "created_at": "2026-08-31T05:12:00Z"}], "can_start_organize": true}}
```

无目标：`goal` 为 null，`can_start_organize` 为 false。

### 数据影响

- 读取实体：learning_goals、materials、study_plans

---

## API-F004-01 开始整理知识

- 来源 Feature：F-004
- 覆盖 AC：AC-F004-01、AC-F004-04
- 业务动作：解析资料并生成待确认知识条目（Plugin `organize_knowledge`）
- Method / Path：POST /api/knowledge_items/organize
- 权限：已登录

### 请求

```json
{"learning_goal_id": 3}
```

### 成功响应

- HTTP 200

```json
{"code": 200, "message": "ok", "data": {"status": "ready", "industry_channel_ok": true, "message": null, "materials": [{"id": 7, "learning_goal_id": 3, "material_type": "document", "filename": "对公客户经理岗位说明书.pdf", "book_title": null, "status": "organized", "created_at": "2026-08-31T05:11:00Z"}], "items": [{"id": 21, "source_type": "document", "title": "贷前调查要覆盖借款人、担保和用途三方面", "summary": "来自岗位说明书的要点。", "source_note": null, "status": "pending", "material_id": 7}, {"id": 22, "source_type": "book", "title": "信用风险是对公业务的核心风险", "summary": "《商业银行风险管理》公开知识摘要。", "source_note": "公开知识摘要，非原文", "status": "pending", "material_id": 8}, {"id": 23, "source_type": "industry", "title": "2026 年对公房地产贷款集中度监管仍在收紧", "summary": "监管政策检索摘要。", "source_note": "监管政策检索摘要", "status": "pending", "material_id": null}]}}
```

全部失败时 `status` 为 `all_failed`，`items` 为空数组，`message` 为「整理失败，请重试。尚未完成知识整理。」

### 失败响应

| 场景 | HTTP | 业务错误码 | 返回内容 |
|---|---|---|---|
| 无资料 | 400 | VALIDATION_ERROR | `{"code":"VALIDATION_ERROR","message":"请填写岗位目标并上传文档或填写书名","data":null}` |
| 已在整理中 | 409 | CONFLICT | `{"code":"CONFLICT","message":"正在整理，请稍候","data":null}` |

### 数据影响

- 修改实体：materials 状态
- 创建实体：knowledge_items（pending）

---

## API-F004-02 列出待确认知识条目

- 来源 Feature：F-004
- 覆盖 AC：AC-F004-01、AC-F004-02、AC-F004-03
- 业务动作：三列展示；无来源行业条目不得出现；书名带非原文说明
- Method / Path：GET /api/knowledge_items?learning_goal_id=3
- 权限：已登录
- 幂等性：只读

### 成功响应

- HTTP 200，结构同 API-F004-01 的 `status` / `industry_channel_ok` / `items`（不含 materials）

```json
{"code": 200, "message": "ok", "data": {"status": "industry_failed", "industry_channel_ok": false, "items": [{"id": 21, "source_type": "document", "title": "贷前调查要覆盖借款人、担保和用途三方面", "summary": "来自岗位说明书的要点。", "source_note": null, "status": "pending", "material_id": 7}]}}
```

行业失败时不返回无 `source_note` 的 industry 条目。

### 数据影响

- 读取实体：knowledge_items、materials

---

## API-F004-03 剔除/恢复知识条目

- 来源 Feature：F-004
- 覆盖 AC：AC-F004-01
- Method / Path：PATCH /api/knowledge_items/{item_id}
- 权限：已登录且条目属于本人

### 请求

```json
{"status": "excluded"}
```

恢复用 `"pending"`。

### 成功响应

- HTTP 200

```json
{"code": 200, "message": "ok", "data": {"id": 23, "source_type": "industry", "title": "2026 年对公房地产贷款集中度监管仍在收紧", "summary": "监管政策检索摘要。", "source_note": "监管政策检索摘要", "status": "excluded", "material_id": null}}
```

### 失败响应

| 场景 | HTTP | 业务错误码 | 返回内容 |
|---|---|---|---|
| 非本人 | 403 | FORBIDDEN | `{"code":"FORBIDDEN","message":"不能操作他人的知识条目","data":null}` |
| 不存在 | 404 | NOT_FOUND | `{"code":"NOT_FOUND","message":"知识条目不存在","data":null}` |

### 数据影响

- 修改实体：knowledge_items.status

---

## API-F004-04 确认纳入知识条目

- 来源 Feature：F-004
- 覆盖 AC：AC-F004-01、AC-F004-04
- Method / Path：POST /api/knowledge_items/confirm
- 权限：已登录

### 请求

```json
{"learning_goal_id": 3, "included_item_ids": [21, 22]}
```

### 成功响应

- HTTP 200

```json
{"code": 200, "message": "ok", "data": {"included_count": 2, "learning_goal_status": "confirmed", "can_generate_plan": true}}
```

### 失败响应

| 场景 | HTTP | 业务错误码 | 返回内容 |
|---|---|---|---|
| 一条都未保留 | 400 | VALIDATION_ERROR | `{"code":"VALIDATION_ERROR","message":"请至少保留一条后再确认","data":null}` |
| 含无来源行业条目 | 400 | VALIDATION_ERROR | `{"code":"VALIDATION_ERROR","message":"无来源的行业知识不能纳入","data":null}` |
| 整理未完成 | 409 | CONFLICT | `{"code":"CONFLICT","message":"请先重试，不能拆计划","data":null}` |

### 数据影响

- 修改实体：knowledge_items（included/excluded）、learning_goals.status → confirmed（确认纳入后允许拆计划；计划确认时目标保持 confirmed）

---

## API-F004-05 重试知识整理

- 来源 Feature：F-004
- 覆盖 AC：AC-F004-04
- Method / Path：POST /api/knowledge_items/organize/retry
- 权限：已登录
- 请求/响应：同 API-F004-01
- 失败：超过 `ORGANIZE_MAX_RETRIES` → 409 CONFLICT `{"code":"CONFLICT","message":"重试次数已用尽","data":null}`
- 数据影响：materials 再进入 organizing；可重建 pending 条目

---

## API-F005-01 生成学习计划草案

- 来源 Feature：F-005
- 覆盖 AC：AC-F005-01
- Method / Path：POST /api/study_plans/draft
- Plugin：`generate_study_plan`

### 请求

```json
{"learning_goal_id": 3}
```

### 成功响应

- HTTP 200

```json
{"code": 200, "message": "ok", "data": {"id": 10, "status": "draft", "total_days": 14, "daily_practice_count": 8, "daily_exam_count": 5, "plan_days": [{"day_index": 1, "calendar_date": "2026-08-31", "knowledge_scope": ["贷前调查三要素", "信用风险定义"]}, {"day_index": 2, "calendar_date": "2026-09-01", "knowledge_scope": ["担保与押品", "集中度监管"]}]}}
```

### 失败响应

| 场景 | HTTP | 业务错误码 | 返回内容 |
|---|---|---|---|
| 无已纳入条目 | 400 | VALIDATION_ERROR | `{"code":"VALIDATION_ERROR","message":"没有可拆计划的知识条目","data":null}` |
| 已有进行中计划 | 409 | CONFLICT | `{"code":"CONFLICT","message":"请先放弃当前计划","data":null}` |

### 数据影响

- 创建实体：study_plans（draft）、plan_days（预览可先写入 draft 计划日）

---

## API-F005-02 获取学习计划草案

- 来源 Feature：F-005
- 覆盖 AC：AC-F005-03
- Method / Path：GET /api/study_plans/draft
- 权限：已登录
- 成功：同草案结构或 `data` null
- 数据影响：读取 study_plans、plan_days

---

## API-F005-03 调整学习计划草案

- 来源 Feature：F-005
- 覆盖 AC：AC-F005-01、AC-F005-02
- Method / Path：PATCH /api/study_plans/draft

### 请求

```json
{"total_days": 14, "daily_practice_count": 8, "daily_exam_count": 5}
```

题量越界示例 `daily_practice_count: 4` → HTTP 400 `{"code":"VALIDATION_ERROR","message":"题量超出允许范围，不能确认","data":null}`

### 成功响应

- HTTP 200，结构同 API-F005-01

### 数据影响

- 修改实体：study_plans 题量与天数；必要时重写 draft plan_days

---

## API-F005-04 确认开始学习计划

- 来源 Feature：F-005
- 覆盖 AC：AC-F005-01、AC-F005-02、AC-F005-03
- Method / Path：POST /api/study_plans/confirm

### 请求

```json
{"study_plan_id": 10}
```

### 成功响应

- HTTP 200

```json
{"code": 200, "message": "ok", "data": {"id": 10, "status": "active", "total_days": 14, "daily_practice_count": 8, "daily_exam_count": 5, "started_at": "2026-08-31T06:00:00Z"}}
```

### 失败响应

| 场景 | HTTP | 业务错误码 | 返回内容 |
|---|---|---|---|
| 题量越界 | 400 | VALIDATION_ERROR | `{"code":"VALIDATION_ERROR","message":"题量超出允许范围，不能确认","data":null}` |
| 已有 active | 409 | CONFLICT | `{"code":"CONFLICT","message":"请先放弃当前计划","data":null}` |

### 数据影响

- 修改实体：study_plans.status → active；learning_goals.status → confirmed；plan_days 进入 not_started

---

## API-F006-01 获取今日计划日状态

- 来源 Feature：F-006、F-007、F-008
- 覆盖 AC：AC-F006-01、AC-F006-03、AC-F007-02、AC-F008-03、AC-F008-04
- Method / Path：GET /api/plan_days/today
- 权限：已登录

### 成功响应

- HTTP 200，无计划时 `plan_day_id` 为 null，`plan_status` 为 `no_plan`

```json
{"code": 200, "message": "ok", "data": {"plan_day_id": 101, "calendar_date": "2026-08-31", "plan_status": "checkinable", "question_status": "ready", "practice_status": "not_started", "exam_status": "locked", "checkin_status": "not_checked_in", "streak_days": 3, "knowledge_points": ["贷前调查三要素", "信用风险与市场风险的区别"], "job_title": "银行对公客户经理", "can_start_practice": true, "can_start_exam": false, "can_view_report": false, "can_retry_questions": false, "can_retry_report": false}}
```

出题失败时 `question_status` 为 `failed`，`can_start_practice` 为 false，`can_retry_questions` 为 true。报告失败时 `checkin_status` 为 `report_failed`，`can_retry_report` 为 true，不得把 `checkin_status` 标为 `checked_in`。

### 数据影响

- 读取实体：plan_days、knowledge_points、practice_sessions、exams、checkin_records、study_plans

---

## API-F006-02 触发出题

- 来源 Feature：F-006
- 覆盖 AC：AC-F006-01、AC-F006-02
- Method / Path：POST /api/plan_days/today/generate_questions
- Plugin：`generate_daily_questions`
- 无参考答案的题目不得计入 ready_count（AC-F006-02）

### 成功响应

- HTTP 200

```json
{"code": 200, "message": "ok", "data": {"status": "ready", "practice_ready_count": 8, "exam_ready_count": 5, "required_practice_count": 8, "required_exam_count": 5}}
```

不足题量时 `status` 为 `failed`，不得把无答案题算入 ready_count。

### 失败响应

| 场景 | HTTP | 业务错误码 | 返回内容 |
|---|---|---|---|
| 无今日计划日 | 404 | NOT_FOUND | `{"code":"NOT_FOUND","message":"今日没有可出题的计划日","data":null}` |
| 已打卡日 | 409 | CONFLICT | `{"code":"CONFLICT","message":"已打卡日不能重新出题","data":null}` |

### 数据影响

- 创建实体：knowledge_points、questions
- 修改实体：plan_days.question_status

---

## API-F006-03 重试出题

- 来源 Feature：F-006
- 覆盖 AC：AC-F006-03
- Method / Path：POST /api/plan_days/today/generate_questions/retry
- 响应：同 API-F006-02
- 超过重试上限：409 `{"code":"CONFLICT","message":"出题重试次数已用尽","data":null}`
- 数据影响：同 API-F006-02；增加 question_retry_count

---

## API-F007-01 开始今日练习

- 来源 Feature：F-007
- 覆盖 AC：AC-F007-01、AC-F007-03
- Method / Path：POST /api/practice_sessions

### 请求

```json
{"plan_day_id": 101}
```

非今日 plan_day_id → 403 FORBIDDEN `{"code":"FORBIDDEN","message":"只能完成今天的练习","data":null}`

### 成功响应

- HTTP 200（题目不含 correct_answer，未作答时 explanation 为 null）

```json
{"code": 200, "message": "ok", "data": {"id": 50, "plan_day_id": 101, "status": "in_progress", "total_questions": 2, "answered_count": 0, "questions": [{"id": 801, "order_index": 1, "question_type": "single_choice", "stem": "对公贷前调查通常需要覆盖哪些方面？", "options": [{"key": "A", "text": "借款人资信、担保与押品、贷款用途"}, {"key": "B", "text": "仅利率水平"}, {"key": "C", "text": "仅客户经理个人判断"}], "user_answer": null, "is_correct": null, "explanation": null}]}}
```

### 数据影响

- 创建实体：practice_sessions

---

## API-F007-02 获取今日练习进度

- 来源 Feature：F-007
- 覆盖 AC：AC-F007-01、AC-F007-02
- Method / Path：GET /api/practice_sessions/today
- 成功：同 PracticeSessionRead 或 `data` null
- 数据影响：读取 practice_sessions、practice_answers、questions

---

## API-F007-03 提交单题练习答案

- 来源 Feature：F-007
- 覆盖 AC：AC-F007-01
- Method / Path：POST /api/practice_sessions/{session_id}/answers

### 请求

```json
{"question_id": 801, "answer": ["A"]}
```

### 成功响应

- HTTP 200

```json
{"code": 200, "message": "ok", "data": {"question_id": 801, "is_correct": true, "explanation": "贷前调查覆盖借款人、担保和用途，不能只看利率。", "answered_count": 1, "total_questions": 2, "session_status": "in_progress"}}
```

全部答完时 `session_status` 可为 `completed`。

### 失败响应

| 场景 | HTTP | 业务错误码 | 返回内容 |
|---|---|---|---|
| 该题已作答 | 409 | CONFLICT | `{"code":"CONFLICT","message":"该题已提交","data":null}` |

### 数据影响

- 创建实体：practice_answers
- 修改实体：practice_sessions（可能 completed）

---

## API-F007-04 完成练习

- 来源 Feature：F-007
- 覆盖 AC：AC-F007-01、AC-F007-02
- Method / Path：POST /api/practice_sessions/{session_id}/complete
- 幂等：已完成则原样返回
- 未答完：409 `{"code":"CONFLICT","message":"请先完成今日练习","data":null}`
- 成功：PracticeSessionRead `status=completed`
- 数据影响：practice_sessions.status → completed（解锁考试）

---

## API-F008-01 开始今日考试

- 来源 Feature：F-008
- 覆盖 AC：AC-F008-01、AC-F008-02
- Method / Path：POST /api/exams
- 练习未完成：409 `{"code":"CONFLICT","message":"请先完成今日练习","data":null}`

### 请求

```json
{"plan_day_id": 101}
```

### 成功响应

- HTTP 200，题目不含 explanation / correct_answer

```json
{"code": 200, "message": "ok", "data": {"id": 70, "plan_day_id": 101, "status": "in_progress", "total_questions": 2, "questions": [{"id": 901, "order_index": 1, "question_type": "single_choice", "stem": "信用风险主要指什么？", "options": [{"key": "A", "text": "借款人不能按时履约造成损失的风险"}, {"key": "B", "text": "利率波动风险"}, {"key": "C", "text": "操作人员舞弊风险"}], "user_answer": null}]}}
```

### 数据影响

- 创建实体：exams

---

## API-F008-02 获取今日考试

- 来源 Feature：F-008
- 覆盖 AC：AC-F008-02、AC-F008-03
- Method / Path：GET /api/exams/today
- 提交前响应不得包含答案或解释
- 数据影响：读取 exams

---

## API-F008-03 提交考试试卷

- 来源 Feature：F-008
- 覆盖 AC：AC-F008-01、AC-F008-03、AC-F008-04
- Method / Path：POST /api/exams/{exam_id}/submit

### 请求

```json
{"answers": [{"question_id": 901, "answer": ["A"]}, {"question_id": 902, "answer": ["A"]}]}
```

未答完：400 `{"code":"VALIDATION_ERROR","message":"请答完所有题目","data":null}`

### 成功响应（报告成功则记打卡）

- HTTP 200

```json
{"code": 200, "message": "ok", "data": {"exam_id": 70, "status": "submitted", "report_status": "ready", "checkin_status": "checked_in", "checkin_report_id": 80}}
```

报告失败：`report_status` 为 `failed`，`checkin_status` 为 `not_checked_in`，`checkin_report_id` 为 null。已打卡后再提交：`checkin_status` 仍为 `checked_in`，不新增记录。

### 数据影响

- 创建实体：exam_answers；成功时 checkin_reports、checkin_records
- 修改实体：exams.status → submitted；plan_days.status → checked_in（仅报告成功时）

---

## API-F008-04 重试生成打卡报告

- 来源 Feature：F-008
- 覆盖 AC：AC-F008-04
- Method / Path：POST /api/checkin_reports/today/retry
- 成功：CheckinReportRead（见 API-F008-05）；成功后才写 checkin_records
- 失败仍未打卡：409 或 200 带业务失败——统一 409 `{"code":"CONFLICT","message":"报告未生成，今日尚未打卡","data":null}` 直至成功
- 数据影响：创建 checkin_reports、checkin_records；plan_days → checked_in

---

## API-F008-05 获取今日打卡报告

- 来源 Feature：F-008
- 覆盖 AC：AC-F008-01、AC-F008-03
- Method / Path：GET /api/checkin_reports/today

### 成功响应

- HTTP 200，无报告时 `data` null

```json
{"code": 200, "message": "ok", "data": {"id": 80, "plan_day_id": 101, "calendar_date": "2026-08-31", "accuracy_rate": 0.8, "streak_days": 4, "is_checked_in": true, "is_historical": false, "question_results": [{"question_id": 901, "order_index": 1, "is_correct": true, "stem": "信用风险主要指什么？"}, {"question_id": 902, "order_index": 2, "is_correct": false, "stem": "贷款用途调查的目的是？"}], "weak_points": ["担保与押品的缓释作用"], "tomorrow_preview": "集中度监管与房地产贷款政策"}}
```

无「再打一次卡」接口。

### 数据影响

- 读取实体：checkin_reports、checkin_records

---

## API-F009-01 获取进度日历

- 来源 Feature：F-009
- 覆盖 AC：AC-F009-01、AC-F009-03
- Method / Path：GET /api/checkin_records/progress?year=2026&month=8

### 成功响应

- HTTP 200

```json
{"code": 200, "message": "ok", "data": {"streak_days": 1, "plan_id": 10, "plan_status": "active", "can_abandon": true, "days": [{"calendar_date": "2026-08-28", "display_status": "checked_in", "has_report": true}, {"calendar_date": "2026-08-29", "display_status": "missed", "has_report": false}, {"calendar_date": "2026-08-30", "display_status": "checked_in", "has_report": true}, {"calendar_date": "2026-08-31", "display_status": "checkinable", "has_report": false}]}}
```

漏打日 `has_report` 必为 false。无补打卡字段。

### 数据影响

- 读取实体：plan_days、checkin_records、study_plans

---

## API-F009-02 获取指定日打卡报告

- 来源 Feature：F-009
- 覆盖 AC：AC-F009-02、AC-F009-03
- Method / Path：GET /api/checkin_reports/{calendar_date}
- 漏打日：404 `{"code":"NOT_FOUND","message":"该日未打卡，不能补记","data":null}`
- 成功：CheckinReportRead，`is_historical` 为 true
- 数据影响：读取 checkin_reports

---

## API-F009-03 获取指定日计划日详情

- 来源 Feature：F-009
- 覆盖 AC：AC-F009-03
- Method / Path：GET /api/plan_days/{calendar_date}

### 成功响应

```json
{"code": 200, "message": "ok", "data": {"calendar_date": "2026-08-29", "display_status": "missed", "message": "该日未打卡，不能补记", "can_makeup": false}}
```

`can_makeup` 恒为 false。

### 数据影响

- 读取实体：plan_days、checkin_records

---

## API-F010-02 放弃计划预览

- 来源 Feature：F-010
- 覆盖 AC：AC-F010-02
- Method / Path：GET /api/study_plans/{plan_id}/abandon-preview

### 成功响应

```json
{"code": 200, "message": "ok", "data": {"plan_id": 10, "will_close_dates": ["2026-09-01", "2026-09-02"], "will_keep_report_dates": ["2026-08-30"]}}
```

### 数据影响

- 读取实体：study_plans、plan_days、checkin_reports

---

## API-F010-01 确认放弃计划

- 来源 Feature：F-010
- 覆盖 AC：AC-F010-01、AC-F010-02
- Method / Path：POST /api/study_plans/{plan_id}/abandon
- AC-F010-03 取消放弃：无 API（纯前端关闭对话框）

### 请求

```json
{"confirmed": true}
```

`confirmed` 不为 true：409 `{"code":"CONFLICT","message":"未确认，计划未放弃","data":null}`

### 成功响应

```json
{"code": 200, "message": "ok", "data": {"plan_id": 10, "status": "abandoned", "closed_days_count": 12}}
```

### 数据影响

- 修改实体：study_plans.status → abandoned；未完成 plan_days.status → closed
- 不删除 checkin_reports / checkin_records

---

## AC 覆盖索引

| AC | 接口 |
|---|---|
| AC-F001-01/02/03 | API-F001-01 |
| AC-F002-01/02 | API-F002-01 |
| AC-F002-03 | API-F002-03（及所有受保护接口 401） |
| AC-F003-01 | API-F003-01、API-F003-02、API-F003-03、API-F003-05 |
| AC-F003-02 | API-F003-02、API-F003-03、API-F003-05 |
| AC-F003-03 | API-F003-04、API-F003-01 |
| AC-F004-01 | API-F004-01、API-F004-02、API-F004-03、API-F004-04 |
| AC-F004-02 | API-F004-02 |
| AC-F004-03 | API-F004-02、API-F004-04 |
| AC-F004-04 | API-F004-01、API-F004-04、API-F004-05 |
| AC-F005-01 | API-F005-01、API-F005-03、API-F005-04 |
| AC-F005-02 | API-F005-03、API-F005-04 |
| AC-F005-03 | API-F005-02、API-F005-04 |
| AC-F006-01 | API-F006-01、API-F006-02 |
| AC-F006-02 | API-F006-02 |
| AC-F006-03 | API-F006-01、API-F006-03 |
| AC-F007-01 | API-F007-01、API-F007-03、API-F007-04 |
| AC-F007-02 | API-F007-02、API-F007-04、API-F006-01、API-F008-01 |
| AC-F007-03 | API-F007-01 |
| AC-F008-01 | API-F008-01、API-F008-03、API-F008-05 |
| AC-F008-02 | API-F008-01、API-F008-02 |
| AC-F008-03 | API-F008-03、API-F008-05 |
| AC-F008-04 | API-F008-03、API-F008-04、API-F006-01 |
| AC-F009-01 | API-F009-01 |
| AC-F009-02 | API-F009-02 |
| AC-F009-03 | API-F009-01、API-F009-02、API-F009-03 |
| AC-F010-01 | API-F010-01 |
| AC-F010-02 | API-F010-02、API-F010-01、API-F009-02 |
| AC-F010-03 | 无 API（纯前端取消） |
