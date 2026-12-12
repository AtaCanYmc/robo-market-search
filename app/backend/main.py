"""
Robo Market Search — API Backend Entrypoint.
Starts the production-ready REST API (robo_market_api).

Running directly:
    cd app/backend
    python main.py
"""

from pathlib import Path
import sys

# Ensure root and src directory are in sys.path
BASE_DIR = Path(__file__).parent
REPO_ROOT = BASE_DIR.parent.parent
if str(REPO_ROOT / "src") not in sys.path:
    sys.path.insert(0, str(REPO_ROOT / "src"))
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

if __name__ == "__main__" and len(sys.argv) == 3 and sys.argv[1] == "--robo-document-worker":
    from robo_market_service.document_worker import run_worker

    run_worker(Path(sys.argv[2]))
    raise SystemExit(0)

from robo_market_api.app.main import app, cli_main  # noqa: E402

__all__ = ["app", "cli_main"]

if __name__ == "__main__":
    cli_main()
