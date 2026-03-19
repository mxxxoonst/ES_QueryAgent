# Elasticsearch Query Agent MVP

## 1. 产品定位
构建一个轻量级 Elasticsearch 查询 Agent：
- 大模型负责查询任务规划（自然语言 -> 查询意图与步骤）
- 程序负责安全校验、DSL 生成与执行
- Elasticsearch 负责检索与聚合

该 MVP 以“可执行、可解释、可控风险”为优先。

## 2. 目标用户
- 主要用户：后端/数据工程师（熟悉 Elasticsearch 基本概念）
- 使用场景：通过中英文自然语言，快速生成并执行安全的 ES 查询，减少手写 DSL 时间

## 3. MVP 范围定义（分层，保证可实现）

### 3.1 M0（首批必须交付）
- 单点查询入口：`GET /_search`
- 输入必须包含 `index`（如 `user`）和结构化自然语言请求
- 基础查询能力：
  - `term` / `match` / `range` / `bool`
  - `filter`、`sort`、分页、指定返回字段（`_source`）
- 程序侧强校验：
  - 基于 mapping 校验字段存在性与字段类型
  - 未知字段直接报错
  - 默认只读，拒绝写操作
- 执行并返回真实 ES 结果
- 返回查询解释与风险提示
- 中英文输入支持

### 3.2 M1（你要求纳入 MVP 的增强能力）
- 聚合查询（常见 `terms` / `date_histogram` / `avg` / `sum` / `count`）
- 追问式澄清（缺少关键条件时返回可执行改写建议）
- 多轮会话记忆（基于 `session_id`）
- 多步骤查询与步骤引用（后一步可引用前一步结果）
- 中间结果缓存策略：优先内存，其次 Redis
- 大结果集能力：`scroll`（并预留后续迁移 `search_after`）

说明：M1 将显著增加实现复杂度，建议以开关控制，先保证 M0 稳定。

## 4. 支持的自然语言查询类型
- 精确查询："查询 user 索引中 status=active 的用户"
- 文本匹配："在 user 索引中匹配名字包含 Tom"
- 范围查询："查询最近 7 天登录次数大于 3 的用户"
- 组合条件："国家=US 且年龄 20-30，按创建时间倒序"
- 分页与字段选择："返回第 2 页，每页 20 条，只要 id,name,email"
- 聚合统计（M1）："按国家分组统计用户数，并返回前 10"
- 多步骤引用（M1）：
  - 第一步："先找最近 7 天活跃用户"
  - 第二步："在上一步结果里按国家聚合"

约束：用户需提供较结构化表达，尤其是 `index`、字段名、比较条件、排序/分页要求。

## 5. 输入/输出契约（Contract）

### 5.1 请求
- Endpoint：`GET /_search`
- Content-Type：`application/json`
- Body 示例：

```json
{
  "session_id": "optional-session-id",
  "index": "user",
  "query_text": "查询 user 中 status=active 且 age>=18 的用户，按 created_at 倒序，返回前20条的 id,name",
  "options": {
    "size": 20,
    "timeout_ms": 5000,
    "allow_scroll": true,
    "scroll_ttl": "1m"
  },
  "context": {
    "step_id": "optional-step-2",
    "depends_on": ["step-1"]
  }
}
```

### 5.2 响应

```json
{
  "request_id": "uuid",
  "status": "ok",
  "intent": {
    "index": "user",
    "query_type": ["bool", "range", "sort"],
    "is_aggregation": false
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
    "sort": [{"created_at": "desc"}],
    "size": 20,
    "_source": ["id", "name"],
    "timeout": "5s"
  },
  "explanation": "查询 user 索引中 status=active 且 age>=18 的文档，按 created_at 倒序返回前20条。",
  "warnings": [],
  "data": {
    "hits": [],
    "aggregations": null,
    "scroll_id": "optional"
  },
  "memory": {
    "session_id": "optional-session-id",
    "step_id": "optional-step-2",
    "stored": true,
    "store": "memory"
  },
  "error": null
}
```

### 5.3 错误响应

```json
{
  "request_id": "uuid",
  "status": "error",
  "error": {
    "code": "UNKNOWN_FIELD",
    "message": "字段 'user_agee' 不存在于索引 'user' 的 mapping 中",
    "suggestion": "请确认字段名，可能是 'user_age'"
  }
}
```

## 6. 暂不支持功能
- 写操作：`index` / `update` / `delete` / `bulk`
- 自动猜测 index（必须显式传 `index`）
- 跨集群查询与跨租户路由
- 复杂脚本查询（如高风险 painless 脚本）
- 向量检索与语义检索
- SQL 到 DSL 全量翻译
- 自动学习同义词词典（仅支持显式配置）

## 7. 风险边界
- 只读边界：默认拒绝任何写请求
- schema 边界：强依赖 mapping 校验，未知字段直接失败
- 资源边界：默认 `size=20`、`timeout=5s`，并限制无界查询
- 查询复杂度边界：限制深层嵌套 bool 与高代价 wildcard
- 会话边界：多轮记忆仅用于当前业务会话，不做长期知识记忆
- 隐私边界：日志中脱敏敏感字段值
- 可解释性边界：所有查询都返回 `dsl + explanation + warnings/error`

## 8. 验收标准（MVP）
- 给定明确中英文查询，能稳定生成合法 DSL 并成功执行
- 对未知字段、类型冲突、缺失关键条件，能返回明确错误或改写建议
- 能支持分页/排序/字段选择/基础聚合
- 多轮会话与步骤引用在单会话内可复现
- scroll 查询可在大结果集下正常翻页
