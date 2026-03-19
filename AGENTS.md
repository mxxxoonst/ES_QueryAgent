# AGENTS.md

## Project goal
Build a lightweight Elasticsearch query agent assistant.
The assistant converts natural language requests into safe, explainable Elasticsearch DSL queries.

## Product scope
- Input: natural language query + optional index/schema metadata
- Output:
  1. generated Elasticsearch DSL
  2. short explanation of the query intent
  3. warnings when the request is ambiguous or risky
- Must support:
  - term / match / range / bool queries
  - filters
  - sort
  - pagination
  - selected fields
- Nice to have later:
  - aggregations
  - multi-index routing
  - query rewrite suggestions
  - follow-up clarification workflow

## Technical rules
- Prefer Python 3.11+
- Prefer FastAPI for backend service
- Keep architecture simple and modular
- Separate:
  - natural language parsing / intent extraction
  - schema understanding
  - DSL generation
  - validation / guardrails
  - Elasticsearch execution adapter
- Do not couple prompt logic directly into HTTP handlers

## Elasticsearch safety rules
- Never generate dangerous write operations
- Default to read-only search flows
- Reject delete/update/index/bulk unless explicitly enabled
- Validate fields against provided schema when available
- Reject unknown fields with explicit error messages
- Add sensible defaults for size and timeout
- Avoid wildcard-heavy or unbounded queries unless explicitly requested

## Engineering rules
- Every non-trivial feature should include tests
- Prefer small reviewable commits
- Run lint and tests before considering a task done
- Update docs when changing public behavior
- Keep functions short and composable

## Done means
A task is done only when:
1. implementation is complete
2. tests are added or updated
3. lint/type checks pass
4. README or docs are updated when behavior changes
5. a short summary of what changed is provided