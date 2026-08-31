# 测试报告：T-016 学习者注册功能闭环

**测试时间**：2026-08-31 21:28 (UTC+8)
**Tester Agent ID**：tester（Cursor subagent）

## 结果：PASS

## 验收标准逐条验证

| # | 标准 | 结果 | 说明 |
|---|------|------|------|
| 1 | [AC-F001-01] 用户在注册页填写合格信息并提交，页面提示注册成功并可前往登录 | PASS | `RegisterPage.vue` 调用 `registerLearner` 成功后展示「注册成功，请登录」，并保留「已有账号，去登录」链至 `/login`。真实 `POST /api/learners` 返回 `200` + `{code:200,message:ok,data:{id,username,display_name,created_at}}`（短时 uvicorn:8099）。 |
| 2 | [AC-F001-02] 用户在注册页用已存在账号提交，页面提示应登录或更换账号 | PASS | 前端对消息「该账号已注册，请直接登录」展示 `#reg-dup`。真实接口重复注册返回 `409` + `code=CONFLICT`，文案与 API-F001-01 / 原型一致。 |
| 3 | [AC-F001-03] 用户在注册页信息不完整时无法提交注册 | PASS | `canSubmit` 要求账号 trim 非空且密码非空；按钮 `:disabled="!canSubmit"`。后端短密码/缺字段返回 `400 VALIDATION_ERROR`「请填写账号和密码」。 |
| 4 | [视觉] 注册页布局、主色 #0F766E、圆角 8px 与全部中文文案与原型注册视图一致 | PASS | 文案与 `docs/prototypes/index.html` `pageRegister` 逐字一致；`app.css` `--primary:#0F766E`、`--radius:8px`、auth 卡片布局与原型一致。 |

## technicalChecks

| # | 检查项 | 结果 | 说明 |
|---|--------|------|------|
| 1 | pytest backend/tests --timeout=120 | PASS | 独立重跑：`32 passed`（项目 `.venv`，`--timeout=120`）。 |
| 2 | VITE_USE_MOCK=false 时命中真实 POST /api/learners | PASS | `api.ts`：`REAL_API_READY` 含 `register`，`VITE_USE_MOCK==='false'` 时 `shouldUseMock('register')===false`；`learners.ts` 走 `api.post('/learners')`。`vite.config.ts` 代理 `/api`→`VITE_BACKEND_PROXY_TARGET`；`.env` / `.env.example` 中 `VITE_API_BASE_URL=/api`（相对路径）。 |
| 3 | 页面不展示 [Mock] | PASS | `RegisterPage.vue` / `App.vue` 无 `[Mock]` 或 Mock-only 文案。 |
| 4 | API 契约 API-F001-01 | PASS | 成功/冲突/校验信封、路径、字段与契约一致；密码 bcrypt 入库，响应无明文/无 `password_hash`。 |
| 5 | ruff check backend/src backend/tests | PASS | 独立重跑：All checks passed。 |
| 6 | design-tokens 色值/字号/圆角/间距 | PASS | `--ink/#18181B`、`--primary/#0F766E`、`--radius:8px`、正文 14px/行高 1.5、标题 20px Outfit、间距 8/16/24/32 与取值表及原型一致（含 `.ok` 13px，与原型一致）。 |

## frontendIntegration

| # | 项 | 结果 | 说明 |
|---|----|------|------|
| 1 | required=true 真实联调 | PASS | 短时启动 `uvicorn`@8099；注册成功/冲突/校验均按契约；业务库 `learners` 存 bcrypt（`$2b$`），非明文。 |
| 2 | mockExitCriteria | PASS | `VITE_USE_MOCK=false` 不走 `mockRegisterLearner`；注册页无 `[Mock]`。 |
| 3 | 测试库隔离 | PASS | `test_register.py` 用 `tmp_path` + `dependency_overrides[get_db]`；pytest 后业务库表仍在，未被 `drop_all`。 |

## 质量命令证据（独立重跑）

- `python -m pytest backend/tests --timeout=120` → 32 passed
- `python -m ruff check backend/src backend/tests` → passed
- `python -m mypy backend/src backend/tests` → Success, 28 files（附加）
- `npm run type-check` / `npm run lint`（frontend）→ exit 0

## 安全抽检

- 密码：`hash_password`/`bcrypt`；落盘非明文。
- `.sdd/experience.md` 等可读产出未发现真实 Key 泄露。
- CORS 含 5199/5175 四源。

## 超出范围发现（不影响当前任务判定）

| # | 问题 | 所属模块 | 建议处理方式 |
|---|------|---------|------------|
| 1 | 登录/me 等仍 Mock（`isMockEnabled`）属 T-017 范围 | F-002 | 由后续任务验收 |
