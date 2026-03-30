"""Tool contract validator tests."""

import pytest

from es_query_agent.agent.tool_contract_validator import ToolContractError, ToolContractValidator
from es_query_agent.models.contract import SearchRequest


def test_validate_input_success() -> None:
    validator = ToolContractValidator()
    validator.validate_input("compile_query_ir", {"request": SearchRequest(index="user", query_text="status=active")})


def test_validate_input_failure() -> None:
    validator = ToolContractValidator()
    with pytest.raises(ToolContractError):
        validator.validate_input("load_schema", {})


def test_validate_output_failure() -> None:
    validator = ToolContractValidator()
    with pytest.raises(ToolContractError):
        validator.validate_output("execute_search", {})
