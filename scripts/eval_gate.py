"""Eval gate: security cap and schema rules must hold. Prints PASS/FAIL."""
import copy
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from rust_mcp_server_readiness.core import GOOD_TOOL, SECURITY_GATES, assess, run_demo

def main():
    checks = [("demo server is READY", run_demo()["verdict"] == "READY")]
    gates = {g: True for g in SECURITY_GATES}; gates["audit_logging"] = False
    capped = assess([GOOD_TOOL], "stdio",
                    {"single_binary": True, "no_stdout_logging": True,
                     "stderr_logging": True, "clean_shutdown_on_eof": True,
                     "no_network_listener": True}, gates)
    checks.append(("failed security gate caps verdict", capped["verdict"] == "NOT_READY"))
    bad = copy.deepcopy(GOOD_TOOL); bad["input_schema"]["additionalProperties"] = True
    out = assess([bad], "stdio", {}, {g: True for g in SECURITY_GATES})
    checks.append(("open schema is flagged", bool(out["schema_problems"])))
    failed = [n for n, ok in checks if not ok]
    for name, ok in checks:
        print(f"{'ok  ' if ok else 'FAIL'} {name}")
    print("PASS" if not failed else "FAIL")
    return 1 if failed else 0

if __name__ == "__main__":
    raise SystemExit(main())
