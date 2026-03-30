"""Core data contracts for Elasticsearch query agent runtime."""

from __future__ import annotations

from enum import StrEnum
from typing import Any, Literal
from uuid import uuid4

from pydantic import BaseModel, Field, model_validator

from es_query_agent.models.contract import ErrorDetail, SearchResponse


class AgentStatus(StrEnum):
    """Lifecycle status of an agent session."""

    RUNNING = "running"
    WAITING_CLARIFICATION = "waiting_clarification"
    COMPLETED = "completed"
    FAILED = "failed"


class ActionType(StrEnum):
    """Supported action categories."""

    TOOL_CALL = "tool_call"
    ASK_CLARIFICATION = "ask_clarification"
    FINISH = "finish"


class ObservationError(BaseModel):
    """Structured tool-level error returned to policy/runtime."""

    code: str
    message: str
    retryable: bool = False


class AgentAction(BaseModel):
    """Policy-decided action to be validated by runtime before execution."""

    action_id: str = Field(default_factory=lambda: str(uuid4()))
    step_no: int = Field(ge=1)
    action_type: ActionType

    tool_name: str | None = None
    tool_input: dict[str, Any] = Field(default_factory=dict)

    message: str | None = None
    reason: str | None = None
    produced_by: Literal["policy", "system"] = "policy"

    references: list[str] = Field(default_factory=list)

    @model_validator(mode="after")
    def _validate_action_payload(self):
        if self.action_type == ActionType.TOOL_CALL:
            if not self.tool_name:
                raise ValueError("tool_name is required when action_type=tool_call")
            if self.message:
                raise ValueError("message must be empty when action_type=tool_call")
        if self.action_type == ActionType.ASK_CLARIFICATION and not self.message:
            raise ValueError("message is required when action_type=ask_clarification")
        if self.action_type == ActionType.FINISH and self.tool_name:
            raise ValueError("tool_name must be empty when action_type=finish")
        return self


class ToolObservation(BaseModel):
    """Tool execution observation appended to agent state history."""

    observation_id: str = Field(default_factory=lambda: str(uuid4()))
    action_id: str
    step_no: int = Field(ge=1)

    tool_name: str | None = None
    ok: bool
    output: dict[str, Any] | None = None
    warnings: list[str] = Field(default_factory=list)
    error: ObservationError | None = None

    latency_ms: int | None = Field(default=None, ge=0)
    references: list[str] = Field(default_factory=list)

    @model_validator(mode="after")
    def _validate_error_consistency(self):
        if self.ok and self.error is not None:
            raise ValueError("error must be empty when ok=true")
        if not self.ok and self.error is None:
            raise ValueError("error is required when ok=false")
        return self


class AgentStepTrace(BaseModel):
    """Compact runtime trace entry for one action/observation step."""

    step_no: int
    action_type: ActionType
    tool_name: str | None = None
    ok: bool = True
    detail: str | None = None


class AgentState(BaseModel):
    """Serializable runtime state for one query-agent session."""

    session_id: str
    index: str
    user_goal: str

    status: AgentStatus = AgentStatus.RUNNING
    current_step: int = Field(default=0, ge=0)
    max_steps: int = Field(default=6, ge=1, le=50)
    clarification_turns: int = Field(default=0, ge=0, le=20)

    history: list[ToolObservation] = Field(default_factory=list)
    memory_refs: list[str] = Field(default_factory=list)
    depends_on_step_ids: list[str] = Field(default_factory=list)

    artifacts: dict[str, Any] = Field(default_factory=dict)
    clarification_question: str | None = None
    final_error: ErrorDetail | None = None

    flags: dict[str, bool] = Field(default_factory=dict)

    def can_continue(self) -> bool:
        """Whether runtime may continue iterating."""
        return self.status == AgentStatus.RUNNING and self.current_step < self.max_steps


class AgentRunResult(BaseModel):
    """Structured runtime result for API layer."""

    run_id: str
    session_id: str
    status: Literal["ok", "clarification_required", "error"]
    response: SearchResponse | None = None
    clarification_question: str | None = None
    error: ErrorDetail | None = None
    trace: list[AgentStepTrace] = Field(default_factory=list)
    metrics: dict[str, Any] = Field(default_factory=dict)
