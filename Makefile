.PHONY: install install-uv dev test lint run

install:
	python3 -m pip install -r requirements.txt

install-uv:
	uv sync --dev

dev:
	uv run uvicorn es_query_agent.main:app --app-dir src --reload --host 0.0.0.0 --port 8000

test:
	uv run pytest -q

lint:
	uv run ruff check .

run:
	uv run uvicorn es_query_agent.main:app --app-dir src --host 0.0.0.0 --port 8000
