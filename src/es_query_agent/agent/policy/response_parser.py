"""Strict JSON parser for policy model outputs."""

from __future__ import annotations

import json
import re

from pydantic import ValidationError

from es_query_agent.agent.policy.prompt_contract import PolicyOutput


class PolicyParseError(ValueError):
    """Raised when provider output cannot be parsed into PolicyOutput."""


class PolicyResponseParser:
    """Parse provider text into strict PolicyOutput JSON contract."""

    _FENCED_JSON = re.compile(r"```(?:json)?\s*(?P<body>\{.*?\})\s*```", re.DOTALL)

    def parse(self, raw_text: str) -> PolicyOutput:
        candidate = self._extract_json(raw_text)
        try:
            payload = json.loads(candidate)
        except json.JSONDecodeError as exc:
            raise PolicyParseError(f"model output is not valid JSON: {exc}") from exc

        try:
            return PolicyOutput.model_validate(payload)
        except ValidationError as exc:
            raise PolicyParseError(f"model output violates policy schema: {exc}") from exc

    def _extract_json(self, raw_text: str) -> str:
        stripped = raw_text.strip()
        if stripped.startswith("{") and stripped.endswith("}"):
            return stripped

        match = self._FENCED_JSON.search(raw_text)
        if match:
            return match.group("body").strip()

        start = raw_text.find("{")
        end = raw_text.rfind("}")
        if start >= 0 and end > start:
            return raw_text[start : end + 1].strip()

        return raw_text
