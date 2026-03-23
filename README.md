# ES Query Agent

轻量级 Elasticsearch 查询助手（M0 + Phase2 Agent Runtime Skeleton）。

目标是将中英文较结构化自然语言转换为安全、可解释的 Elasticsearch DSL，并在默认只读边界下执行（可切换 mock/real 执行模式）。

## 项目简介

- 技术栈：Python + FastAPI
- M0 架构：parser -> schema -> validator -> dsl_generator -> guardrails -> adapter
- Phase2（实验）：agent runtime -> policy -> action validator -> tool registry -> M0 tools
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

- `USE_MOCK_MAPPING`：是否使用本地 mapping（默认 `true`）
- `MOCK_MAPPING_DIR`：本地 mapping 目录（默认 `examples/schema`）
- `ES_EXECUTION_MODE`：`mock` 或 `real`（默认 `mock`）
- `ES_BASE_URL`：ES 地址（默认 `http://localhost:9200`）
- `ES_REQUEST_TIMEOUT_S`：ES 请求超时秒数（默认 `10.0`）
- `DEFAULT_SIZE`：默认 size（默认 `20`）
- `DEFAULT_TIMEOUT_MS`：默认 timeout 毫秒（默认 `5000`）
- `ENABLE_AGENT_RUNTIME`：是否启用实验性 `POST /agent/_search`（默认 `false`）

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

请求体示例：

```json
{
  "session_id": "sess-001",
  "index": "user",
  "query_text": "status=active and age>=18 sort by created_at desc top 20",
  "options": {
    "size": 20,
    "timeout_ms": 5000,
    "allow_scroll": false,
    "scroll_ttl": null
  },
  "context": {
    "step_id": "step-1",
    "depends_on": []
  }
}
```

### Phase2 Agent Runtime（实验）

```http
POST /agent/_search
Content-Type: application/json
```

说明：
- 默认关闭，需 `ENABLE_AGENT_RUNTIME=true`。
- 不影响现有 `GET /_search` 行为。
- 当前为 rule-based policy 骨架，不包含复杂 LLM prompt。

成功响应示例（简化）：

```json
{
  "status": "ok",
  "response": {
    "status": "ok",
    "dsl": {"query": {"bool": {"filter": [{"term": {"status": "active"}}]}}}
  },
  "trace": [
    {"step_no": 1, "action_type": "tool_call", "tool_name": "compile_query_ir", "ok": true}
  ]
}
```

## 已支持能力（M0）

- 规则优先意图解析（中英文结构化表达）
- term / match / range
- bool/filter 组合
- sort
- pagination（page/size、前N条）
- `_source`
- timeout
- schema 能力校验与 typo suggestion
- guardrails（只读拦截、高成本告警、默认值补全）
- explanation / warnings 独立模块生成

## 暂不支持能力

- 复杂 LLM prompt 驱动策略
- aggregation/cache/scroll 全量编排
- 高级 ES 语法（script、nested、复杂 query_string）

## 开发与测试

```bash
make lint
make test
```

当前测试覆盖 parser / schema / validator / dsl / guardrails / explainer / API 合约主流程，以及 phase2 runtime skeleton 的核心回归。
