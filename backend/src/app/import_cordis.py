"""Import the CORDIS open data participants (ticket 19), for the typical SME contribution on
EU Funding for Startups. Run once per server, and again after the monthly CORDIS update:

    uv run python -m app.import_cordis                 # downloads the official files (~95 MB)
    uv run python -m app.import_cordis FILE.zip ...    # or reads files downloaded before
    uv run python -m app.import_cordis --if-empty      # only when no rows are imported yet
                                                       # (Docker Compose's first start, ticket 25)
"""

import asyncio
import selectors
import sys
from pathlib import Path

from app.db import cordis as cordis_db
from app.db.database import close_db, init_db
from app.errors import AppError

IF_EMPTY = "--if-empty"


def parse_args(argv: list[str]) -> tuple[list[Path] | None, bool]:
    """(sources, if_empty): no sources means download the official files."""
    sources = [Path(a) for a in argv if a != IF_EMPTY]
    return sources or None, IF_EMPTY in argv


async def import_once(sources: list[Path] | None, *, if_empty: bool) -> int | None:
    """Import, or with `if_empty` skip a server that already has rows (None: skipped)."""
    if if_empty and await cordis_db.participant_count() > 0:
        return None
    return await cordis_db.import_participants(sources)


async def run(sources: list[Path] | None, if_empty: bool = False) -> int | None:
    await init_db()
    try:
        return await import_once(sources, if_empty=if_empty)
    finally:
        await close_db()


def main(argv: list[str]) -> int:
    sources, if_empty = parse_args(argv)
    print("Importing CORDIS participants from", sources or "cordis.europa.eu (download)")
    coro = run(sources, if_empty)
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
    if count is None:
        print("CORDIS participants are already imported; run without --if-empty to refresh.")
    else:
        print(f"Imported {count} CORDIS participants.")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
