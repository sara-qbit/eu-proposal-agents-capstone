"""SQL for EU Funding for Startups (ticket 16): one Startup Profile per user account."""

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
