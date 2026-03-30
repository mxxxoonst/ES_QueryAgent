"""Tool input/output schema contracts for runtime validation."""

from __future__ import annotations

from pydantic import BaseModel, ConfigDict, Field

from es_query_agent.models.contract import SearchRequest
from es_query_agent.models.intent import ParsedIntent
from es_query_agent.models.schema import IndexSchema
from es_query_agent.query_ir.models import QueryIR


class CompileQueryIRInput(BaseModel):
    model_config = ConfigDict(extra="ignore")
    request: SearchRequest


class CompileQueryIROutput(BaseModel):
    model_config = ConfigDict(extra="ignore")
    intent: ParsedIntent
    query_ir: QueryIR
    parser_warnings: list[str] = Field(default_factory=list)


class LoadSchemaInput(BaseModel):
    model_config = ConfigDict(extra="ignore")
    index: str


class LoadSchemaOutput(BaseModel):
    model_config = ConfigDict(extra="ignore", populate_by_name=True)
    schema_obj: IndexSchema = Field(alias="schema")


class ValidateQueryIRInput(BaseModel):
    model_config = ConfigDict(extra="ignore", populate_by_name=True)
    intent: ParsedIntent
    schema_obj: IndexSchema = Field(alias="schema")


class ValidateQueryIROutput(BaseModel):
    model_config = ConfigDict(extra="ignore")
    validator_warnings: list[str] = Field(default_factory=list)


class GenerateDSLInput(BaseModel):
    model_config = ConfigDict(extra="ignore", populate_by_name=True)
    request: SearchRequest
    intent: ParsedIntent
    schema_obj: IndexSchema = Field(alias="schema")


class GenerateDSLOutput(BaseModel):
    model_config = ConfigDict(extra="ignore")
    dsl: dict
    guardrail_warnings: list[str] = Field(default_factory=list)


class ExecuteSearchInput(BaseModel):
    model_config = ConfigDict(extra="ignore")
    request: SearchRequest
    dsl: dict


class ExecuteSearchOutput(BaseModel):
    model_config = ConfigDict(extra="ignore")
    execution_result: dict


TOOL_INPUT_MODELS = {
    "compile_query_ir": CompileQueryIRInput,
    "load_schema": LoadSchemaInput,
    "validate_query_ir": ValidateQueryIRInput,
    "generate_dsl": GenerateDSLInput,
    "execute_search": ExecuteSearchInput,
}

TOOL_OUTPUT_MODELS = {
    "compile_query_ir": CompileQueryIROutput,
    "load_schema": LoadSchemaOutput,
    "validate_query_ir": ValidateQueryIROutput,
    "generate_dsl": GenerateDSLOutput,
    "execute_search": ExecuteSearchOutput,
}
