# ES Query Agent

轻量级 Elasticsearch 查询助手（M0）。

目标是将中英文较结构化自然语言转换为安全、可解释的 Elasticsearch DSL，并在默认只读边界下执行（可切换 mock/real 执行模式）。

## 项目简介

- 技术栈：Python + FastAPI
- 架构：parser -> schema -> validator -> dsl_generator -> guardrails -> adapter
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

## API 示例

### 健康检查

```http
GET /health
```

### 查询接口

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

成功响应示例：

```json
{
  "request_id": "uuid",
  "status": "ok",
  "intent": {
    "index": "user",
    "language": "en",
    "query_types": ["term", "range", "bool", "filter", "sort"]
  },
  "dsl": {
    "query": {
      "bool": {
        "filter": [
          {"term": {"status": "active"}},
          {"range": {"age": {"gte": 18}}}
        ]
      }
    },
    "sort": [{"created_at": {"order": "desc"}}],
    "size": 20,
    "from": 0,
    "timeout": "5s"
  },
  "explanation": "在索引 user 中，过滤条件：status eq active; age gte 18；排序：created_at desc；返回 20 条，字段：全部字段。",
  "warnings": [
    "DEFAULT_VALUE_APPLIED: timeout=5s"
  ],
  "data": {
    "hits": [],
    "aggregations": null,
    "scroll_id": null
  },
  "memory": {
    "session_id": "sess-001",
    "step_id": "step-1",
    "stored": true,
    "store": "memory"
  },
  "error": null
}
```

错误响应示例：

```json
{
  "request_id": "uuid",
  "status": "error",
  "error": {
    "code": "UNKNOWN_FIELD",
    "message": "Field 'user_agee' does not exist in index 'user'.",
    "suggestion": "Did you mean 'user_age'?"
  }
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

- M1 能力（聚合、会话记忆增强、多步骤执行编排、缓存策略深化等）
- 复杂自由文本语义理解（当前以规则优先为主）
- 高级 ES 语法（script、nested、复杂 query_string）

## 开发与测试

```bash
make lint
make test
```

当前测试覆盖 parser / schema / validator / dsl / guardrails / explainer / API 合约主流程。
