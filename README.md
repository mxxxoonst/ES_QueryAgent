# ES Query Agent

轻量级 Elasticsearch 查询助手（M0 + Agent Runtime）。

目标是将中英文较结构化自然语言转换为安全、可解释的 Elasticsearch DSL，并在默认只读边界下执行（可切换 mock/real 执行模式）。

## 项目简介

- 技术栈：Python + FastAPI
- M0 架构：parser -> schema -> validator -> dsl_generator -> guardrails -> adapter
- Agent Runtime 架构：runtime -> policy -> action validator -> tool contracts -> tool registry -> M0 tools
- 设计原则：模块解耦、规则优先、可测试、默认安全

## 启动方式

### 方式一：uv（推荐）

```bash
make install-uv
make test
make dev
```

### 方式二：pip

```bash
python3 -m pip install -r requirements.txt
make test
make dev
```

服务默认启动后访问：`http://127.0.0.1:8000`

## 配置说明

通过环境变量配置：

### 基础执行

- `USE_MOCK_MAPPING`：是否使用本地 mapping（默认 `true`）
- `MOCK_MAPPING_DIR`：本地 mapping 目录（默认 `examples/schema`）
- `ES_EXECUTION_MODE`：`mock` 或 `real`（默认 `mock`）
- `ES_BASE_URL`：ES 地址（默认 `http://localhost:9200`）
- `ES_REQUEST_TIMEOUT_S`：ES 请求超时秒数（默认 `10.0`）
- `DEFAULT_SIZE`：默认 size（默认 `20`）
- `DEFAULT_TIMEOUT_MS`：默认 timeout 毫秒（默认 `5000`）

### Agent Runtime 开关

- `ENABLE_AGENT_RUNTIME`：是否启用 `POST /agent/_search` 与 `POST /agent/_continue`（默认 `false`）
- `AGENT_POLICY_PROVIDER`：`mock` / `llm_mock` / `openai`（默认 `mock`）

### OpenAI Provider（当 `AGENT_POLICY_PROVIDER=openai`）

- `OPENAI_API_KEY`：OpenAI API Key
- `OPENAI_MODEL`：模型名（默认 `gpt-5-mini`）
- `OPENAI_RESPONSES_ENDPOINT`：Responses API Endpoint（默认 `https://api.openai.com/v1/responses`）

### State Store

- `AGENT_STATE_STORE_BACKEND`：`memory` / `redis`（默认 `memory`）
- `REDIS_URL`：Redis 连接串（`redis` backend 必填）
- `AGENT_SESSION_TTL_SECONDS`：session TTL（默认 `1800`）

### Runtime Limits / Cost Guardrails

- `AGENT_MAX_STEPS`（默认 `6`）
- `AGENT_MAX_TOOL_CALLS`（默认 `10`）
- `AGENT_MAX_RUNTIME_MS`（默认 `20000`）
- `AGENT_MAX_CLARIFICATION_TURNS`（默认 `2`）
- `AGENT_MAX_LLM_CALLS`（默认 `10`）
- `AGENT_MAX_TOTAL_TOKENS`（默认 `50000`）

## API 示例

### 健康检查

```http
GET /health
```

### M0 查询接口

```http
GET /_search
Content-Type: application/json
```

### Agent Runtime 查询（实验）

```http
POST /agent/_search
Content-Type: application/json
```

### Agent Clarification Continue（实验）

```http
POST /agent/_continue
Content-Type: application/json
```

请求体：

```json
{
  "session_id": "from previous clarification_required response",
  "user_answer": "status=active and age>=18"
}
```

说明：

- 默认关闭，需 `ENABLE_AGENT_RUNTIME=true`。
- 不影响现有 `GET /_search` 行为。
- `/_search` 返回 `clarification_required` 时，可用 `/_continue` 继续执行。
- 响应包含 `trace + metrics`（steps/tool_calls/llm_calls/token_usage_total 等）。

## 已支持能力（M0 + Runtime）

- M0：规则优先意图解析、schema 校验、DSL 生成、guardrails、执行适配
- Runtime：action/tool contracts、session continuation、strict policy JSON parser + retry、runtime/cost limits、tracing/metrics

## 暂不支持能力

- aggregation/cache/scroll 全量 agent 编排
- 复杂业务模板化 prompt 工程体系
- 高级 ES 语法（script、nested、复杂 query_string）

## 开发与测试

```bash
make lint
make test
```

当前测试覆盖 parser / schema / validator / dsl / guardrails / explainer / API 主流程，以及 runtime/policy/tool-contract/state-store/continue/provider 的核心回归。
