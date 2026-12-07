"""SQL for EU Funding for Startups: one Startup Profile per user account (ticket 16) and its
latest matches (ticket 17) and outreach drafts (ticket 18)."""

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


async def get_matches(user_id: str) -> dict | None:
    """The latest Find matches result saved with the profile (ticket 17)."""
    return (await get_saved(user_id))[0]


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
