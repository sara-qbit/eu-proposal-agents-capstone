"""Run the API: `uv run python -m app` (selector event loop on Windows for psycopg)."""

import asyncio
import selectors
import sys

import uvicorn


def main() -> None:
    config = uvicorn.Config("app.api.main:app", host="127.0.0.1", port=8000, loop="none")
    server = uvicorn.Server(config)
    if sys.platform == "win32":
        asyncio.run(
            server.serve(),
            loop_factory=lambda: asyncio.SelectorEventLoop(selectors.SelectSelector()),
        )
    else:
        asyncio.run(server.serve())


if __name__ == "__main__":
    main()
