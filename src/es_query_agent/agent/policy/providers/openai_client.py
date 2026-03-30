"""OpenAI-backed policy provider using HTTP responses API."""

from __future__ import annotations

import json

import httpx

from es_query_agent.agent.policy.prompt_contract import PolicyInput
from es_query_agent.agent.policy.providers.base import PolicyProvider, PolicyRawResponse


class OpenAIProviderError(RuntimeError):
    """Raised when OpenAI provider request or response handling fails."""


class OpenAIResponsesProvider(PolicyProvider):
    """Minimal OpenAI Responses API adapter for policy generation."""

    def __init__(
        self,
        *,
        api_key: str,
        model: str,
        endpoint: str = "https://api.openai.com/v1/responses",
        timeout_s: float = 20.0,
    ) -> None:
        self._api_key = api_key
        self._model = model
        self._endpoint = endpoint
        self._timeout_s = timeout_s

    def generate(self, payload: PolicyInput) -> PolicyRawResponse:
        headers = {
            "Authorization": f"Bearer {self._api_key}",
            "Content-Type": "application/json",
        }
        prompt = self._build_prompt(payload)
        body = {
            "model": self._model,
            "input": [
                {
                    "role": "system",
                    "content": "You are a policy model. Return strict JSON only.",
                },
                {
                    "role": "user",
                    "content": prompt,
                },
            ],
        }

        try:
            response = httpx.post(self._endpoint, headers=headers, json=body, timeout=self._timeout_s)
            response.raise_for_status()
        except httpx.HTTPError as exc:
            raise OpenAIProviderError(f"OpenAI request failed: {exc}") from exc

        payload_json = response.json()
        text = self._extract_text(payload_json)
        if not text:
            raise OpenAIProviderError("OpenAI response did not contain textual output.")

        token_usage = None
        usage = payload_json.get("usage")
        if isinstance(usage, dict):
            total = usage.get("total_tokens")
            if isinstance(total, int):
                token_usage = total

        return PolicyRawResponse(text=text, token_usage=token_usage, provider="openai")

    def _build_prompt(self, payload: PolicyInput) -> str:
        return json.dumps(payload.model_dump(mode="json"), ensure_ascii=False)

    def _extract_text(self, payload: dict) -> str:
        if isinstance(payload.get("output_text"), str):
            return payload["output_text"]

        output = payload.get("output")
        if not isinstance(output, list):
            return ""

        chunks: list[str] = []
        for item in output:
            if not isinstance(item, dict):
                continue
            content = item.get("content")
            if not isinstance(content, list):
                continue
            for block in content:
                if isinstance(block, dict) and isinstance(block.get("text"), str):
                    chunks.append(block["text"])
        return "\n".join(chunks).strip()
