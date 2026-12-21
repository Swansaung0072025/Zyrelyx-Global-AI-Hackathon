"""ProofGrid CLI: database init and dev server."""

from __future__ import annotations

import sys

import uvicorn

from proofgrid.db.session import create_all, get_engine


def cmd_db_init() -> int:
    engine = get_engine()
    create_all()
    print("Database initialized:", engine.url if hasattr(engine, "url") else engine)
    return 0


def cmd_serve() -> int:
    uvicorn.run("proofgrid.api.app:app", host="127.0.0.1", port=8000, reload=True)
    return 0


def main() -> int:
    if len(sys.argv) < 2:
        print("Usage: proofgrid <db init|serve>")
        return 1
    command = sys.argv[1]
    if command == "db":
        if len(sys.argv) < 3 or sys.argv[2] != "init":
            print("Usage: proofgrid db init")
            return 1
        return cmd_db_init()
    if command == "serve":
        return cmd_serve()
    print(f"unknown command: {command}")
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
