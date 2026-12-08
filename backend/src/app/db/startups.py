"""SQL for EU Funding for Startups: one Startup Profile per user account (ticket 16) and its
latest matches (ticket 17), outreach drafts (ticket 18), shortlist and visits (ticket 20)."""

from collections.abc import Callable
from datetime import datetime

from psycopg.types.json import Jsonb

from app.db.database import get_pool
from app.domain.startups import StartupProfile


async def get_profile(user_id: str) -> StartupProfile | None:
    async with get_pool().connection() as conn:
        cur = await conn.execute("SELECT data FROM startup_profiles WHERE user_id = %s", (user_id,))
        row = await cur.fetchone()
    return StartupProfile.model_validate(row[0]) if row else None


async def save_profile(user_id: str, profile: StartupProfile) -> None:
    async with get_pool().connection() as conn:
        await conn.execute(
            """INSERT INTO startup_profiles (user_id, data) VALUES (%s, %s)
               ON CONFLICT (user_id) DO UPDATE SET data = EXCLUDED.data, updated_at = now()""",
            (user_id, Jsonb(profile.model_dump(mode="json"))),
        )


async def get_saved(user_id: str) -> tuple[dict | None, dict | None]:
    """The latest Find matches result (ticket 17) and outreach drafts (ticket 18) saved with the
    profile."""
    async with get_pool().connection() as conn:
        cur = await conn.execute(
            "SELECT matches, outreach FROM startup_profiles WHERE user_id = %s", (user_id,)
        )
        row = await cur.fetchone()
    return (row[0], row[1]) if row else (None, None)


async def get_profile_and_saved(
    user_id: str,
) -> tuple[StartupProfile | None, dict | None, dict | None]:
    """The profile with its saved matches and outreach drafts, in one query (C60)."""
    async with get_pool().connection() as conn:
        cur = await conn.execute(
            "SELECT data, matches, outreach FROM startup_profiles WHERE user_id = %s", (user_id,)
        )
        row = await cur.fetchone()
    if not row:
        return None, None, None
    return StartupProfile.model_validate(row[0]), row[1], row[2]


async def save_matches(user_id: str, matches: dict) -> None:
    async with get_pool().connection() as conn:
        await conn.execute(
            "UPDATE startup_profiles SET matches = %s WHERE user_id = %s",
            (Jsonb(matches), user_id),
        )


async def save_outreach(user_id: str, outreach: dict) -> None:
    async with get_pool().connection() as conn:
        await conn.execute(
            "UPDATE startup_profiles SET outreach = %s WHERE user_id = %s",
            (Jsonb(outreach), user_id),
        )


# --- ticket 20: the shortlist and the visits ----------------------------------------------------


async def get_follow_up(user_id: str) -> tuple[dict | None, datetime | None]:
    """The saved shortlist and when the previous visit ended (None on a first visit)."""
    async with get_pool().connection() as conn:
        cur = await conn.execute(
            "SELECT shortlist, visit_since FROM startup_profiles WHERE user_id = %s", (user_id,)
        )
        row = await cur.fetchone()
    return (row[0], row[1]) if row else (None, None)


async def edit_shortlist(
    user_id: str, edit: Callable[[dict | None, dict | None], dict]
) -> dict | None:
    """Apply `edit(shortlist, matches)` to the saved shortlist in one transaction (the row is
    locked, so two quick clicks never lose one). None when there is no profile yet."""
    async with get_pool().connection() as conn, conn.transaction():
        cur = await conn.execute(
            "SELECT shortlist, matches FROM startup_profiles WHERE user_id = %s FOR UPDATE",
            (user_id,),
        )
        row = await cur.fetchone()
        if not row:
            return None
        shortlist = edit(row[0], row[1])
        await conn.execute(
            "UPDATE startup_profiles SET shortlist = %s WHERE user_id = %s",
            (Jsonb(shortlist), user_id),
        )
    return shortlist


async def visit(
    user_id: str,
    roll: Callable[[datetime | None, datetime | None, datetime], tuple[datetime | None, datetime]],
) -> None:
    """Stamp a page visit: `roll(last_seen, since, now)` gives the new (since, last_seen). The
    database clock is used, the same one that stamps when a call was first seen."""
    async with get_pool().connection() as conn, conn.transaction():
        cur = await conn.execute(
            "SELECT last_seen_at, visit_since, now() FROM startup_profiles "
            "WHERE user_id = %s FOR UPDATE",
            (user_id,),
        )
        row = await cur.fetchone()
        if not row:
            return
        since, last_seen = roll(row[0], row[1], row[2])
        await conn.execute(
            "UPDATE startup_profiles SET visit_since = %s, last_seen_at = %s WHERE user_id = %s",
            (since, last_seen, user_id),
        )
