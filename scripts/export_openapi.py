"""Export the REST contract without loading user configuration or starting services."""

from __future__ import annotations

import argparse
import os
from pathlib import Path
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_OUTPUT = ROOT / "sdks" / "typescript" / "openapi.json"


def render_schema() -> str:
    """Build the default API schema in an isolated interpreter and empty CWD.

    No lifespan, network search, plugin discovery or user .env is needed. The
    release metadata version is normalized so Release Please need not regenerate
    types when the HTTP contract itself has not changed.
    """
    code = f"""
import json
import sys
sys.path.insert(0, {str(ROOT / "src")!r})
from robo_market_api.app.main import app
schema = app.openapi()
schema['info']['version'] = 'schema-snapshot'
print(json.dumps(schema, ensure_ascii=False, indent=2, sort_keys=True))
"""
    env = {key: value for key, value in os.environ.items() if key in {"PATH", "SYSTEMROOT", "WINDIR", "TMPDIR", "TEMP", "TMP"}}
    with tempfile.TemporaryDirectory(prefix="robo-openapi-") as working_dir:
        result = subprocess.run(
            [sys.executable, "-I", "-c", code], cwd=working_dir, env=env, capture_output=True, text=True, check=True
        )
    return result.stdout


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    parser.add_argument("--check", action="store_true", help="Fail if the committed schema differs from the current API")
    args = parser.parse_args()
    schema = render_schema()
    if args.check:
        if not args.output.is_file() or args.output.read_text(encoding="utf-8") != schema:
            print(
                "OpenAPI snapshot is stale; run scripts/export_openapi.py and the TypeScript SDK generate script.",
                file=sys.stderr,
            )
            return 1
        print("PASS: OpenAPI snapshot matches the default REST contract")
        return 0
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(schema, encoding="utf-8")
    print(f"Wrote {args.output}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
