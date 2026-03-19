# ES Query Agent (Skeleton)

A lightweight FastAPI service skeleton for an Elasticsearch Query Agent.

## What is included
- FastAPI application entrypoint
- Modular parser-first architecture
- Fixed API contract models and unified error payload
- Schema understanding (`SchemaService`) with local mock mapping and real ES mapping API mode
- Schema-aware guardrails and DSL generation
- Elasticsearch adapter with `mock` and `real` execution modes
- Test suite for unit and integration checks

## Project structure

```text
.
├── AGENTS.md
├── docs/
│   └── mvp.md
├── examples/
│   ├── queries/
│   │   └── sample_queries.json
│   └── schema/
│       └── user_mapping.json
├── pyproject.toml
├── requirements.txt
├── Makefile
├── src/
│   └── es_query_agent/
│       ├── api/
│       │   ├── deps.py
│       │   └── routes.py
│       ├── core/
│       │   ├── config.py
│       │   └── errors.py
│       ├── models/
│       │   ├── contract.py
│       │   ├── intent.py
│       │   ├── query.py
│       │   └── schema.py
│       ├── services/
│       │   ├── dsl_generator.py
│       │   ├── es_adapter.py
│       │   ├── parser.py
│       │   ├── query_service.py
│       │   ├── schema_service.py
│       │   └── validator.py
│       └── main.py
└── tests/
    ├── integration/
    │   └── test_api.py
    └── unit/
        ├── test_dsl_generator.py
        ├── test_es_adapter.py
        ├── test_models.py
        ├── test_parser.py
        ├── test_schema_service.py
        └── test_validator.py
```

## Environment setup

### Option A: uv (recommended)

```bash
make install-uv
make test
make dev
```

### Option B: pip

```bash
python3 -m pip install -r requirements.txt
make test
make dev
```

## Minimal API contract (current step)
- `GET /health`: liveness probe
- `GET /_search`: parser-first read-only query flow
  - required query params: `index`, `query_text`
  - optional query params: `size` (default 20), `from` (default 0), `timeout_ms` (default 5000)
  - success response includes: `request_id`, `status`, `intent`, `dsl`, `explanation`, `warnings`, `data`
  - error response includes: `request_id`, `status=error`, `error.code`, `error.message`, `error.suggestion`

## Runtime modes

### Schema loading mode
- `USE_MOCK_MAPPING=true` (default): read `<MOCK_MAPPING_DIR>/<index>_mapping.json`
- `USE_MOCK_MAPPING=false`: call `GET {ES_BASE_URL}/{index}/_mapping`

### Execution mode
- `ES_EXECUTION_MODE=mock` (default): no real ES query; returns mock payload
- `ES_EXECUTION_MODE=real`: call `POST {ES_BASE_URL}/{index}/_search`

Common env vars:
- `MOCK_MAPPING_DIR` (default: `examples/schema`)
- `ES_BASE_URL` (default: `http://localhost:9200`)
- `ES_REQUEST_TIMEOUT_S` (default: `10.0`)
- `DEFAULT_SIZE` (default: `20`)
- `DEFAULT_TIMEOUT_MS` (default: `5000`)

## Notes
- Current parser is rule-based and supports core M0 patterns.
- LLM-based planning/parsing can be plugged in later without coupling into HTTP handlers.
