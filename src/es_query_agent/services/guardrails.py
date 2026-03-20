"""Composable validation and guardrail rules for search safety boundaries."""
#规则边界安全补充和风险告警
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Protocol

from es_query_agent.core.errors import QueryAgentError
from es_query_agent.models.contract import ErrorCode
from es_query_agent.models.intent import ParsedIntent


@dataclass
class GuardrailContext:
    """Mutable context shared across guardrail rules."""

    raw_query_text: str
    dsl: dict
    intent: ParsedIntent
    warnings: list[str] = field(default_factory=list)


class GuardrailRule(Protocol):
    """Protocol for pluggable guardrail rules."""

    def apply(self, context: GuardrailContext) -> None:
        """Apply validation/transformation to context."""


class ReadOnlyOperationRule:
    """Reject explicit write-operation intent in query text."""

    _BLOCKED_KEYWORDS = ("delete", "update", "index", "bulk", "reindex")

    def apply(self, context: GuardrailContext) -> None:
        lowered = context.raw_query_text.lower()
        for keyword in self._BLOCKED_KEYWORDS:
            if keyword in lowered:
                raise QueryAgentError(
                    code=ErrorCode.UNSUPPORTED_OPERATION,
                    message=f"Blocked write operation keyword detected: '{keyword}'.",
                    suggestion="Use read-only query intent only.",
                    status_code=400,
                )


class DefaultPaginationTimeoutRule:
    """Apply default size/timeout values when missing."""

    def __init__(self, default_size: int = 20, default_timeout: str = "5s") -> None:
        self._default_size = default_size
        self._default_timeout = default_timeout

    def apply(self, context: GuardrailContext) -> None:
        context.dsl.setdefault("size", self._default_size)
        context.dsl.setdefault("timeout", self._default_timeout)


class WildcardHeavyRule:
    """Warn on wildcard-heavy patterns to reduce expensive scans."""

    def apply(self, context: GuardrailContext) -> None:
        wildcard_count = context.raw_query_text.count("*")
        if wildcard_count >= 2:
            context.warnings.append(
                "High-risk query detected: wildcard-heavy pattern may impact performance."
            )


class UnboundedQueryRule:
    """Warn when query appears unbounded or broad."""

    def apply(self, context: GuardrailContext) -> None:
        is_match_all = context.dsl.get("query") == {"match_all": {}}
        size = context.dsl.get("size")
        if is_match_all:
            context.warnings.append("Unbounded query detected: match_all without explicit filter.")
        if size is None:
            context.warnings.append("Query size is missing; default cap will be applied.")
        elif isinstance(size, int) and size > 1000:
            context.warnings.append("Large result window requested; consider reducing size.")


class BoolDepthRule:
    """Reserve rule for deep bool nesting detection."""

    _DEPTH_WARNING_THRESHOLD = 3

    def apply(self, context: GuardrailContext) -> None:
        depth = self._bool_depth(context.dsl.get("query", {}))
        if depth > self._DEPTH_WARNING_THRESHOLD:
            context.warnings.append(
                f"Bool nesting depth={depth} exceeds threshold={self._DEPTH_WARNING_THRESHOLD}."
            )

    def _bool_depth(self, node, depth: int = 0) -> int:
        if not isinstance(node, dict):
            return depth

        current = depth + 1 if "bool" in node else depth
        values = node.values()
        if not values:
            return current

        max_child = current
        for value in values:
            if isinstance(value, list):
                for item in value:
                    max_child = max(max_child, self._bool_depth(item, current))
            else:
                max_child = max(max_child, self._bool_depth(value, current))
        return max_child


class GuardrailEngine:
    """Compose and run multiple guardrail rules in order."""

    def __init__(self, rules: list[GuardrailRule] | None = None) -> None:
        self._rules = rules or [
            ReadOnlyOperationRule(),
            DefaultPaginationTimeoutRule(),
            WildcardHeavyRule(),
            UnboundedQueryRule(),
            BoolDepthRule(),
        ]

    def apply(self, *, raw_query_text: str, dsl: dict, intent: ParsedIntent) -> GuardrailContext:
        """Run configured guardrail rules and return the final context."""
        context = GuardrailContext(raw_query_text=raw_query_text, dsl=dsl, intent=intent)
        for rule in self._rules:
            rule.apply(context)
        return context
