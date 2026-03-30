"""Tool contract validator for runtime input/output schema enforcement."""

from __future__ import annotations

from pydantic import ValidationError

from es_query_agent.agent.tool_schemas import TOOL_INPUT_MODELS, TOOL_OUTPUT_MODELS


class ToolContractError(ValueError):
    """Raised when tool input/output violates declared schemas."""


class ToolContractValidator:
    """Validate tool payload and output against declared Pydantic contracts."""

    def validate_input(self, tool_name: str, payload: dict) -> None:
        model = TOOL_INPUT_MODELS.get(tool_name)
        if model is None:
            raise ToolContractError(f"missing input schema for tool '{tool_name}'")
        try:
            model.model_validate(payload)
        except ValidationError as exc:
            raise ToolContractError(f"invalid input for tool '{tool_name}': {exc}") from exc

    def validate_output(self, tool_name: str, payload: dict) -> None:
        model = TOOL_OUTPUT_MODELS.get(tool_name)
        if model is None:
            raise ToolContractError(f"missing output schema for tool '{tool_name}'")
        try:
            model.model_validate(payload)
        except ValidationError as exc:
            raise ToolContractError(f"invalid output for tool '{tool_name}': {exc}") from exc
