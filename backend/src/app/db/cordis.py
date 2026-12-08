"""SQL for the CORDIS participants (ticket 19): imported from the CORDIS open data, read to
compute the typical EU contribution an SME partner received in matching CORDIS Projects."""

import tempfile
from pathlib import Path

from app.clients import cordis
from app.db.database import get_pool


async def import_participants(
    sources: list[Path] | None = None, *, download_to: Path | None = None
) -> int:
    """Replace every participant row with those in `sources` (CORDIS zips or organization.csv
    files); without sources, download the official files first. Returns the rows imported."""
    if sources is None:
        folder = download_to or Path(tempfile.mkdtemp(prefix="cordis-"))
        sources = await cordis.download(folder)
    count = 0
    async with get_pool().connection() as conn, conn.transaction():
        await conn.execute("DELETE FROM cordis_participants")
        async with conn.cursor().copy(
            "COPY cordis_participants (project_id, organisation_id, sme, role, ec_contribution) "
            "FROM STDIN"
        ) as copy:
            for source in sources:
                for p in cordis.read_participants(source):
                    await copy.write_row(
                        (p.project_id, p.organisation_id, p.sme, p.role, p.ec_contribution)
                    )
                    count += 1
    return count


async def participant_count() -> int:
    async with get_pool().connection() as conn:
        cur = await conn.execute("SELECT count(*) FROM cordis_participants")
        row = await cur.fetchone()
    return int(row[0]) if row else 0


async def sme_contributions(project_ids: list[str]) -> dict[str, list[float]]:
    """Project id -> the EU contributions its SME participants received (above 0)."""
    if not project_ids:
        return {}
    async with get_pool().connection() as conn:
        cur = await conn.execute(
            """SELECT project_id, ec_contribution FROM cordis_participants
               WHERE project_id = ANY(%s) AND sme AND ec_contribution > 0
               ORDER BY project_id, ec_contribution""",
            (project_ids,),
        )
        rows = await cur.fetchall()
    out: dict[str, list[float]] = {}
    for pid, amount in rows:
        out.setdefault(pid, []).append(float(amount))
    return out
