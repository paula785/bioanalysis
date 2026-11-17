"""Launch the compiled GenomeLens studio and local FastAPI service."""

import argparse
import logging
import sys
import threading
import time
import urllib.error
import urllib.request
import webbrowser
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT_DIR))


def open_when_ready(url):
    for _ in range(60):
        try:
            with urllib.request.urlopen(f"{url}/api/health", timeout=1):
                webbrowser.open(url)
                return
        except (OSError, urllib.error.URLError):
            time.sleep(0.5)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port", type=int, default=8000)
    parser.add_argument("--no-browser", action="store_true")
    args = parser.parse_args()
    if not 1 <= args.port <= 65535:
        parser.error("port must be 1-65535")
    if not (ROOT_DIR / "frontend/dist/index.html").is_file():
        raise SystemExit(
            "Build the interface first: cd frontend, npm ci, npm run build. Then run python run.py from the project root."
        )
    from server.registry import ASSETS
    from server.config import VERSION

    print(f"GenomeLens {VERSION} - Local research studio")
    for name, relative in ASSETS.items():
        print(f"  [{'PRESENT' if (ROOT_DIR / relative).is_file() else 'UNAVAILABLE'}] {name}")
    url = f"http://127.0.0.1:{args.port}"
    print(f"Studio: {url}\nAPI docs: {url}/api/docs\nReadiness: {url}/api/readiness")
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(name)s %(message)s")
    if not args.no_browser:
        threading.Thread(target=open_when_ready, args=(url,), daemon=True).start()
    import uvicorn

    uvicorn.run(
        "server.main:app", host="127.0.0.1", port=args.port, log_level="info", access_log=False
    )


if __name__ == "__main__":
    main()
