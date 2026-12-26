# Rust MCP Server Readiness Lab

By Aventure Cloud

An offline Python simulation of the checks you run before shipping a Rust
MCP tool server (for example one built with the official `rmcp` SDK on
Tokio): tool schema validation, stdio vs Streamable HTTP transport
readiness scoring, and security gates that cap the verdict.

## Honest limits

- This is a **simulation**. No Rust is compiled and **no MCP server is
  run**. Rust snippets in the companion document are shown, not compiled.
- The checklist weights are a teaching model, not an official standard.
- Standard library only. Nothing here needs a network or a Rust toolchain.

## Run

```bash
uv run --with pytest pytest -q
python3 scripts/demo.py
python3 scripts/eval_gate.py
```

## What to learn from it

1. A tool schema is a contract: snake_case name, clear description, typed
   properties, bounded strings, `additionalProperties: false`.
2. stdio and Streamable HTTP have different readiness questions. stdio
   fears stdout logging corrupting the protocol; HTTP fears missing TLS,
   auth, and origin validation.
3. Security gates cap the verdict: one failed gate means NOT_READY, even
   with a perfect transport score.
