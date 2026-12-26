import copy

import pytest

from rust_mcp_server_readiness.core import (
    GOOD_TOOL, SECURITY_GATES, assess, run_demo, transport_score,
    validate_tool_schema,
)

ALL_GATES = {g: True for g in SECURITY_GATES}
STDIO_FULL = {"single_binary": True, "no_stdout_logging": True,
              "stderr_logging": True, "clean_shutdown_on_eof": True,
              "no_network_listener": True}
HTTP_FULL = {"tls_enabled": True, "auth_required": True,
             "origin_validation": True, "session_timeout": True,
             "rate_limiting": True}


def test_good_tool_schema_is_valid():
    assert validate_tool_schema(GOOD_TOOL) == []


def test_missing_name_flagged():
    t = copy.deepcopy(GOOD_TOOL); del t["name"]
    assert any("name" in p for p in validate_tool_schema(t))


def test_non_snake_case_name_flagged():
    t = copy.deepcopy(GOOD_TOOL); t["name"] = "LookupPolicy"
    assert any("snake_case" in p for p in validate_tool_schema(t))


def test_missing_description_flagged():
    t = copy.deepcopy(GOOD_TOOL); t["description"] = ""
    assert any("description" in p for p in validate_tool_schema(t))


def test_missing_input_schema_flagged():
    t = copy.deepcopy(GOOD_TOOL); del t["input_schema"]
    assert any("input_schema" in p for p in validate_tool_schema(t))


def test_schema_type_must_be_object():
    t = copy.deepcopy(GOOD_TOOL); t["input_schema"]["type"] = "array"
    assert any("must be object" in p for p in validate_tool_schema(t))


def test_string_property_needs_max_length():
    t = copy.deepcopy(GOOD_TOOL)
    del t["input_schema"]["properties"]["policy_id"]["maxLength"]
    assert any("maxLength" in p for p in validate_tool_schema(t))


def test_required_must_exist_in_properties():
    t = copy.deepcopy(GOOD_TOOL); t["input_schema"]["required"] = ["ghost"]
    assert any("ghost" in p for p in validate_tool_schema(t))


def test_additional_properties_must_be_false():
    t = copy.deepcopy(GOOD_TOOL); t["input_schema"]["additionalProperties"] = True
    assert any("additionalProperties" in p for p in validate_tool_schema(t))


def test_invalid_property_type_flagged():
    t = copy.deepcopy(GOOD_TOOL)
    t["input_schema"]["properties"]["policy_id"] = {"type": "funky"}
    assert validate_tool_schema(t)


def test_non_dict_tool_flagged():
    assert validate_tool_schema("nope") == ["tool is not an object"]


def test_stdio_full_score_is_100():
    score, missing = transport_score("stdio", STDIO_FULL)
    assert score == 100 and missing == []


def test_http_partial_score_and_missing():
    score, missing = transport_score("streamable_http", dict(HTTP_FULL, tls_enabled=False))
    assert score == 70 and missing == ["tls_enabled"]


def test_unknown_transport_raises():
    with pytest.raises(ValueError):
        transport_score("carrier_pigeon", {})


def test_ready_verdict_when_all_pass():
    out = assess([GOOD_TOOL], "stdio", STDIO_FULL, ALL_GATES)
    assert out["verdict"] == "READY" and out["capped_by_security"] is False


def test_security_gate_failure_caps_verdict():
    out = assess([GOOD_TOOL], "stdio", STDIO_FULL, dict(ALL_GATES, confirmation_for_writes=False))
    assert out["verdict"] == "NOT_READY" and out["capped_by_security"] is True
    assert out["failed_security_gates"] == ["confirmation_for_writes"]


def test_schema_problem_blocks_ready():
    bad = copy.deepcopy(GOOD_TOOL); bad["description"] = ""
    out = assess([bad], "stdio", STDIO_FULL, ALL_GATES)
    assert out["verdict"] == "NOT_READY" and out["schema_problems"]


def test_no_tools_is_not_ready():
    assert assess([], "stdio", STDIO_FULL, ALL_GATES)["verdict"] == "NOT_READY"


def test_mid_score_is_ready_with_gaps():
    answers = {"single_binary": True, "no_stdout_logging": True,
               "stderr_logging": False, "clean_shutdown_on_eof": False,
               "no_network_listener": False}
    out = assess([GOOD_TOOL], "stdio", answers, ALL_GATES)
    assert out["transport_score"] == 50 and out["verdict"] == "READY_WITH_GAPS"


def test_low_score_is_not_ready():
    out = assess([GOOD_TOOL], "streamable_http", {}, ALL_GATES)
    assert out["transport_score"] == 0 and out["verdict"] == "NOT_READY"


def test_demo_is_ready():
    out = run_demo()
    assert out["verdict"] == "READY" and out["transport_score"] == 100
