"""Export API contracts without loading models or starting an HTTP server."""

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from server.application import create_app


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="Fail if the saved schema differs")
    args = parser.parse_args()
    target = ROOT / "frontend/openapi.json"
    schema = (
        json.dumps(create_app(initialize_models=False).openapi(), indent=2, sort_keys=True) + "\n"
    )
    if args.check:
        if not target.exists() or target.read_text(encoding="utf-8") != schema:
            raise SystemExit(
                "OpenAPI drift: run python scripts/export_openapi.py, then npm run api:generate in frontend."
            )
        print("OpenAPI contract is current.")
    else:
        target.write_text(schema, encoding="utf-8")
        print("Exported frontend/openapi.json (no models loaded).")


if __name__ == "__main__":
    main()
