"""Demo: readiness verdict for a stdio MCP tool server. Offline simulation."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from rust_mcp_server_readiness.core import run_demo

if __name__ == "__main__":
    for key, value in run_demo().items():
        print(f"{key}: {value}")
