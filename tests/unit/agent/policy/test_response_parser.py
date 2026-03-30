"""Policy response parser tests."""

import pytest

from es_query_agent.agent.policy.response_parser import PolicyParseError, PolicyResponseParser


def test_parser_accepts_strict_json() -> None:
    parser = PolicyResponseParser()
    output = parser.parse('{"action_type":"finish","tool_input":{},"confidence":0.8}')
    assert output.action_type == "finish"


def test_parser_accepts_fenced_json() -> None:
    parser = PolicyResponseParser()
    output = parser.parse('```json\n{"action_type":"tool_call","tool_name":"compile_query_ir","tool_input":{},"confidence":0.8}\n```')
    assert output.action_type == "tool_call"
    assert output.tool_name == "compile_query_ir"


def test_parser_rejects_invalid_json() -> None:
    parser = PolicyResponseParser()
    with pytest.raises(PolicyParseError):
        parser.parse("not-json")
