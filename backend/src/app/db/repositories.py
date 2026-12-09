"""Small SQL helpers: workspaces, API cache, calls, call rules, usage."""

import hashlib
import json
import uuid
from datetime import datetime, timedelta
from typing import Any

from psycopg.types.json import Jsonb

from app.db.database import get_pool
from app.domain.calls import Call, Rules
from app.domain.workspace import Workspace
from app.errors import CallChangedError, ForbiddenError


def content_hash(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


async def ping() -> None:
    """Raise when the database cannot answer (health endpoint)."""
    async with get_pool().connection() as conn:
        await conn.execute("SELECT 1")


# --- workspaces -------------------------------------------------------------


async def create_workspace(name: str = "") -> Workspace:
    ws = Workspace(id=uuid.uuid4().hex[:12], name=name)
    await save_workspace(ws)
    return ws


async def get_workspace(workspace_id: str) -> Workspace | None:
    async with get_pool().connection() as conn:
        cur = await conn.execute("SELECT data FROM workspaces WHERE id = %s", (workspace_id,))
        row = await cur.fetchone()
    if not row:
        return None
    ws = Workspace.model_validate(row[0])
    ws.mark_stored()
    return ws


_MISSING = object()
CALL_CHANGED = (
    "The call changed while the agent worked, so its result was not saved. "
    "Run it again for the selected call."
)


def _merge(current: dict, base: dict, mine: dict) -> dict:
    """`current` with every top-level key (and agent-data key) that `mine` changed since `base`.

    Keys this copy did not change keep what others saved meanwhile (C24)."""
    merged = {**current}
    for key, value in mine.items():
        if key != "agent_data" and value != base.get(key, _MISSING):
            merged[key] = value
    merged["agent_data"] = _merge_keys(
        current.get("agent_data") or {}, base.get("agent_data") or {}, mine.get("agent_data") or {}
    )
    return merged


def _merge_keys(current: dict, base: dict, mine: dict) -> dict:
    """`current` with the keys `mine` changed since `base`. Paused runs ("pending") are merged
    per run, so two Actions pausing or ending at once keep each other's runs (C27)."""
    out = dict(current)
    for key in mine.keys() | base.keys():
        value = mine.get(key, _MISSING)
        if value == base.get(key, _MISSING):
            continue
        if value is _MISSING:
            out.pop(key, None)
        elif key == "pending" and isinstance(value, dict):
            now = current.get(key) if isinstance(current.get(key), dict) else {}
            was = base.get(key) if isinstance(base.get(key), dict) else {}
            out[key] = _merge_keys(now, was, value)
        else:
            out[key] = value
    return out


async def save_workspace(ws: Workspace, *, for_call: str | None = None) -> None:
    """Write this copy's changes. The row stays locked from read to write, so two overlapping
    saves of different fields both land; a copy that was never loaded is written whole.

    A loaded copy whose row is gone was deleted meanwhile (ticket 10): it is not written back.
    With `for_call`, an Action's result is saved only while the row still has that call (C27):
    checked under the same lock as the write."""
    base, mine = ws.stored_as(), ws.model_dump(mode="json")
    async with get_pool().connection() as conn, conn.transaction():
        cur = await conn.execute("SELECT data FROM workspaces WHERE id = %s FOR UPDATE", (ws.id,))
        row = await cur.fetchone()
        if row is None and base is not None:
            raise ForbiddenError("This Workspace was deleted.")
        if row and for_call is not None and row[0].get("target") != for_call:
            raise CallChangedError(CALL_CHANGED)
        data = _merge(row[0], base, mine) if row and base is not None else mine
        await conn.execute(
            """INSERT INTO workspaces (id, data) VALUES (%s, %s)
               ON CONFLICT (id) DO UPDATE SET data = EXCLUDED.data, updated_at = now()""",
            (ws.id, Jsonb(data)),
        )
    ws.mark_stored()


async def traces_shared(workspace_id: str) -> bool:
    """Whether the Workspace's owner shares its (redacted) traces with LangSmith."""
    async with get_pool().connection() as conn:
        cur = await conn.execute(
            "SELECT share_traces FROM workspaces WHERE id = %s", (workspace_id,)
        )
        row = await cur.fetchone()
    return bool(row and row[0])


async def set_traces_shared(workspace_id: str, shared: bool) -> None:
    async with get_pool().connection() as conn:
        await conn.execute(
            "UPDATE workspaces SET share_traces = %s WHERE id = %s", (shared, workspace_id)
        )


async def delete_workspace(workspace_id: str) -> None:
    """The Workspace and its rows: memberships and share tokens go with it (ON DELETE CASCADE),
    its own knowledge-base documents and its usage log are deleted here."""
    async with get_pool().connection() as conn, conn.transaction():
        await conn.execute("DELETE FROM documents WHERE workspace_id = %s", (workspace_id,))
        await conn.execute("DELETE FROM usage_log WHERE workspace_id = %s", (workspace_id,))
        await conn.execute("DELETE FROM workspaces WHERE id = %s", (workspace_id,))


# --- API cache ---------------------------------------------------------------


async def cache_get(key: str, max_age: timedelta) -> Any | None:
    async with get_pool().connection() as conn:
        cur = await conn.execute(
            "SELECT body FROM api_cache WHERE key = %s AND fetched_at > now() - %s",
            (key, max_age),
        )
        row = await cur.fetchone()
    return row[0] if row else None


async def cache_put(key: str, source: str, body: Any) -> None:
    async with get_pool().connection() as conn:
        await conn.execute(
            """INSERT INTO api_cache (key, source, body) VALUES (%s, %s, %s)
               ON CONFLICT (key) DO UPDATE SET body = EXCLUDED.body, fetched_at = now()""",
            (key, source, Jsonb(body)),
        )


def cache_key(method: str, url: str, payload: Any = None) -> str:
    raw = method + " " + url + " " + json.dumps(payload, sort_keys=True, default=str)
    return content_hash(raw)


# --- calls ----------------------------------------------------------------------


async def upsert_calls(calls: list[Call]) -> None:
    async with get_pool().connection() as conn:
        for call in calls:
            await conn.execute(
                """INSERT INTO calls (id, data, content_hash) VALUES (%s, %s, %s)
                   ON CONFLICT (id) DO UPDATE SET data = EXCLUDED.data,
                     embedding = CASE WHEN calls.content_hash = EXCLUDED.content_hash
                                      THEN calls.embedding ELSE NULL END,
                     content_hash = EXCLUDED.content_hash, fetched_at = now()""",
                (
                    call.id,
                    Jsonb(call.model_dump(mode="json")),
                    content_hash(call.text_for_matching()),
                ),
            )


async def calls_without_embedding(ids: list[str]) -> list[Call]:
    async with get_pool().connection() as conn:
        cur = await conn.execute(
            "SELECT data FROM calls WHERE id = ANY(%s) AND embedding IS NULL", (ids,)
        )
        rows = await cur.fetchall()
    return [Call.model_validate(r[0]) for r in rows]


async def set_call_embeddings(pairs: list[tuple[str, list[float]]]) -> None:
    import numpy as np

    async with get_pool().connection() as conn:
        for call_id, vector in pairs:
            await conn.execute(
                "UPDATE calls SET embedding = %s WHERE id = %s", (np.array(vector), call_id)
            )


async def call_similarities(ids: list[str], query_vector: list[float]) -> dict[str, float]:
    import numpy as np

    async with get_pool().connection() as conn:
        cur = await conn.execute(
            """SELECT id, 1 - (embedding <=> %s) FROM calls
               WHERE id = ANY(%s) AND embedding IS NOT NULL""",
            (np.array(query_vector), ids),
        )
        rows = await cur.fetchall()
    return {r[0]: float(r[1]) for r in rows}


async def get_call(call_id: str) -> Call | None:
    async with get_pool().connection() as conn:
        cur = await conn.execute("SELECT data FROM calls WHERE id = %s", (call_id,))
        row = await cur.fetchone()
    return Call.model_validate(row[0]) if row else None


# --- call rules --------------------------------------------------------------------


async def get_call_rules(call_id: str) -> Rules | None:
    async with get_pool().connection() as conn:
        cur = await conn.execute("SELECT data FROM call_rules WHERE call_id = %s", (call_id,))
        row = await cur.fetchone()
    return Rules.model_validate(row[0]) if row else None


async def save_call_rules(call_id: str, rules: Rules) -> None:
    async with get_pool().connection() as conn:
        await conn.execute(
            """INSERT INTO call_rules (call_id, data) VALUES (%s, %s)
               ON CONFLICT (call_id) DO UPDATE SET data = EXCLUDED.data, created_at = now()""",
            (call_id, Jsonb(rules.model_dump(mode="json"))),
        )


# --- usage (tokens and cost) -----------------------------------------------------------


async def log_usage(
    workspace_id: str | None, action: str, model: str, tokens_in: int, tokens_out: int,
    cost: float, *, user_id: str | None = None,
) -> None:  # fmt: skip
    """One row per LLM use; `user_id` for Actions without a Workspace (Find matches)."""
    async with get_pool().connection() as conn:
        await conn.execute(
            """INSERT INTO usage_log (workspace_id, action, model, input_tokens, output_tokens,
               cost_usd, user_id) VALUES (%s, %s, %s, %s, %s, %s, %s)""",
            (workspace_id, action, model, tokens_in, tokens_out, cost, user_id),
        )


UNFINISHED = "unfinished"
"""The model of a run that started and has not logged its usage (yet): it still counts (C57)."""


async def start_user_action(user_id: str, action: str, limit: int) -> int | None:
    """Count a run of an Action without a Workspace when it starts (C57): its usage_log row is
    written now, under a per-user lock, so parallel requests cannot all pass the hourly check
    and a run that fails still counts. Returns the row's ID, or None at the limit."""
    async with get_pool().connection() as conn, conn.transaction():
        await conn.execute(
            "SELECT pg_advisory_xact_lock(hashtext(%s))", (f"usage:{user_id}:{action}",)
        )
        cur = await conn.execute(
            """SELECT COUNT(*) FROM usage_log WHERE user_id = %s AND action = %s
               AND created_at > now() - interval '1 hour'""",
            (user_id, action),
        )
        row = await cur.fetchone()
        if int(row[0]) >= limit:
            return None
        cur = await conn.execute(
            """INSERT INTO usage_log (workspace_id, action, model, user_id)
               VALUES (NULL, %s, %s, %s) RETURNING id""",
            (action, UNFINISHED, user_id),
        )
        row = await cur.fetchone()
    return int(row[0])


async def finish_user_action(
    row_id: int, model: str, tokens_in: int, tokens_out: int, cost: float
) -> None:
    """The finished run's model and usage, on the row written when it started."""
    async with get_pool().connection() as conn:
        await conn.execute(
            """UPDATE usage_log SET model = %s, input_tokens = %s, output_tokens = %s,
               cost_usd = %s WHERE id = %s""",
            (model, tokens_in, tokens_out, cost, row_id),
        )


async def usage_summary(workspace_id: str) -> dict:
    async with get_pool().connection() as conn:
        cur = await conn.execute(
            """SELECT COALESCE(SUM(input_tokens),0), COALESCE(SUM(output_tokens),0),
                      COALESCE(SUM(cost_usd),0), COUNT(*)
               FROM usage_log WHERE workspace_id = %s""",
            (workspace_id,),
        )
        row = await cur.fetchone()
        cur = await conn.execute(
            "SELECT model, SUM(cost_usd) FROM usage_log WHERE workspace_id = %s GROUP BY model",
            (workspace_id,),
        )
        by_model = {model: cost for model, cost in await cur.fetchall()}
    return {
        "input_tokens": row[0],
        "output_tokens": row[1],
        "cost_usd": row[2],
        "actions": row[3],
        "by_model": by_model,  # cost per model that answered
    }


async def actions_last_hour(workspace_id: str) -> int:
    async with get_pool().connection() as conn:
        cur = await conn.execute(
            """SELECT COUNT(*) FROM usage_log
               WHERE workspace_id = %s AND created_at > now() - interval '1 hour'
               AND action NOT IN ('guard', 'search', 'eligibility_rules')""",
            (workspace_id,),
        )
        row = await cur.fetchone()
    return int(row[0])


async def first_seen(call_ids: list[str]) -> dict[str, datetime]:
    """Ticket 20: when each stored call was first stored (calls never stored are left out)."""
    if not call_ids:
        return {}
    async with get_pool().connection() as conn:
        cur = await conn.execute(
            "SELECT id, first_seen_at FROM calls WHERE id = ANY(%s)", (call_ids,)
        )
        return dict(await cur.fetchall())


async def fetched_papers(doi: str, title: str) -> list[list[str]]:
    """[citation, title] of the papers an agent tool already fetched (OpenAlex or arXiv) whose
    citation contains the DOI (plain text, no wildcards) or whose title is the same (case
    ignored). The caller checks the DOI exactly."""
    async with get_pool().connection() as conn:
        cur = await conn.execute(
            """SELECT DISTINCT citation, title FROM documents WHERE source IN ('paper', 'arxiv')
               AND ((%s <> '' AND strpos(lower(citation), %s) > 0)
                    OR (%s <> '' AND lower(title) = %s)) LIMIT 20""",
            (doi, doi.lower(), title, title.lower()),
        )
        return [[c, t] for c, t in await cur.fetchall()]
