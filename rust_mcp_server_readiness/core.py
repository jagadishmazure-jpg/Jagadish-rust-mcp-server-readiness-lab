"""Offline Python simulation of MCP server readiness checks.

Models three questions you ask before shipping a Rust MCP tool server
(for example one built with the official rmcp SDK on Tokio):
1. Is each tool schema valid and safe to expose?
2. Is the chosen transport (stdio or Streamable HTTP) ready?
3. Do security gates pass - and if not, cap the verdict no matter how
   good everything else looks?
No Rust is compiled and no MCP server is run here.
"""

TRANSPORTS = ("stdio", "streamable_http")

TRANSPORT_CHECKLIST = {
    "stdio": [
        ("single_binary", 2), ("no_stdout_logging", 3), ("stderr_logging", 2),
        ("clean_shutdown_on_eof", 2), ("no_network_listener", 1),
    ],
    "streamable_http": [
        ("tls_enabled", 3), ("auth_required", 3), ("origin_validation", 2),
        ("session_timeout", 1), ("rate_limiting", 1),
    ],
}

# Security gates: failing any one caps the verdict at NOT_READY.
SECURITY_GATES = [
    "input_validation", "least_privilege_tools", "no_secrets_in_logs",
    "confirmation_for_writes", "audit_logging",
]

ALLOWED_TYPES = {"string", "number", "integer", "boolean", "object", "array"}


def validate_tool_schema(tool):
    """Return a list of problems with one tool definition (empty = valid)."""
    problems = []
    if not isinstance(tool, dict):
        return ["tool is not an object"]
    name = tool.get("name", "")
    if not name or not isinstance(name, str):
        problems.append("missing tool name")
    elif not all(c.islower() or c.isdigit() or c == "_" for c in name):
        problems.append(f"tool name {name!r} should be snake_case")
    if not tool.get("description"):
        problems.append(f"tool {name or '?'}: missing description")
    schema = tool.get("input_schema")
    if not isinstance(schema, dict):
        problems.append(f"tool {name or '?'}: missing input_schema")
        return problems
    if schema.get("type") != "object":
        problems.append(f"tool {name}: input_schema type must be object")
    props = schema.get("properties", {})
    if not isinstance(props, dict):
        problems.append(f"tool {name}: properties must be an object")
        return problems
    for prop, spec in props.items():
        if not isinstance(spec, dict) or spec.get("type") not in ALLOWED_TYPES:
            problems.append(f"tool {name}: property {prop} has no valid type")
        if isinstance(spec, dict) and spec.get("type") == "string" and "maxLength" not in spec:
            problems.append(f"tool {name}: string property {prop} needs maxLength")
    for required in schema.get("required", []):
        if required not in props:
            problems.append(f"tool {name}: required {required} not in properties")
    if schema.get("additionalProperties") is not False:
        problems.append(f"tool {name}: set additionalProperties false")
    return problems


def transport_score(transport, answers):
    """Weighted checklist score 0..100 for one transport."""
    if transport not in TRANSPORT_CHECKLIST:
        raise ValueError(f"unknown transport: {transport}")
    items = TRANSPORT_CHECKLIST[transport]
    total = sum(w for _, w in items)
    earned = sum(w for key, w in items if answers.get(key))
    missing = [key for key, _ in items if not answers.get(key)]
    return round(100 * earned / total), missing


def assess(tools, transport, transport_answers, security_answers):
    """Full readiness verdict. Security gates cap the verdict."""
    schema_problems = []
    for tool in tools:
        schema_problems.extend(validate_tool_schema(tool))
    if not tools:
        schema_problems.append("no tools defined")
    score, missing = transport_score(transport, transport_answers)
    failed_gates = [g for g in SECURITY_GATES if not security_answers.get(g)]
    if failed_gates:
        verdict = "NOT_READY"
    elif schema_problems:
        verdict = "NOT_READY"
    elif score >= 80:
        verdict = "READY"
    elif score >= 50:
        verdict = "READY_WITH_GAPS"
    else:
        verdict = "NOT_READY"
    return {
        "verdict": verdict,
        "transport": transport,
        "transport_score": score,
        "transport_missing": missing,
        "schema_problems": schema_problems,
        "failed_security_gates": failed_gates,
        "capped_by_security": bool(failed_gates),
    }


GOOD_TOOL = {
    "name": "lookup_policy",
    "description": "Look up one policy by id (read-only).",
    "input_schema": {
        "type": "object",
        "properties": {"policy_id": {"type": "string", "maxLength": 64}},
        "required": ["policy_id"],
        "additionalProperties": False,
    },
}


def run_demo():
    return assess(
        tools=[GOOD_TOOL],
        transport="stdio",
        transport_answers={"single_binary": True, "no_stdout_logging": True,
                           "stderr_logging": True, "clean_shutdown_on_eof": True,
                           "no_network_listener": True},
        security_answers={g: True for g in SECURITY_GATES},
    )
