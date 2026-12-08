"""Import the CORDIS open data participants (ticket 19), for the typical SME contribution on
EU Funding for Startups. Run once per server, and again after the monthly CORDIS update:

    uv run python -m app.import_cordis                 # downloads the official files (~95 MB)
    uv run python -m app.import_cordis FILE.zip ...    # or reads files downloaded before
"""

import asyncio
import selectors
import sys
from pathlib import Path

from app.db import cordis as cordis_db
from app.db.database import close_db, init_db
from app.errors import AppError


async def run(sources: list[Path] | None) -> int:
    await init_db()
    try:
        return await cordis_db.import_participants(sources)
    finally:
        await close_db()


def main(argv: list[str]) -> int:
    sources = [Path(a) for a in argv] or None
    print("Importing CORDIS participants from", sources or "cordis.europa.eu (download)")
    coro = run(sources)
    try:
        if sys.platform == "win32":  # psycopg needs a selector event loop on Windows
            count = asyncio.run(
                coro, loop_factory=lambda: asyncio.SelectorEventLoop(selectors.SelectSelector())
            )
        else:
            count = asyncio.run(coro)
    except AppError as exc:
        print(exc.user_message, exc.detail, file=sys.stderr)
        return 1
    print(f"Imported {count} CORDIS participants.")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
