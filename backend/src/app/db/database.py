"""PostgreSQL + pgvector. Uses DATABASE_URL, or a local embedded server (pgserver) when empty."""

from pathlib import Path

from pgvector.psycopg import register_vector_async
from psycopg import AsyncConnection
from psycopg_pool import AsyncConnectionPool

from app.config import EMBEDDING_DIMS, get_settings

SCHEMA = f"""
CREATE EXTENSION IF NOT EXISTS vector;

CREATE TABLE IF NOT EXISTS workspaces (
    id TEXT PRIMARY KEY,
    data JSONB NOT NULL,
    updated_at TIMESTAMPTZ NOT NULL DEFAULT now()
);
-- ticket 10: "Share traces with LangSmith", off until an owner turns it on
ALTER TABLE workspaces ADD COLUMN IF NOT EXISTS share_traces BOOLEAN NOT NULL DEFAULT false;

-- ticket 07: accounts. Passwords and session tokens are stored only hashed.
CREATE TABLE IF NOT EXISTS users (
    id TEXT PRIMARY KEY,
    email TEXT NOT NULL UNIQUE,
    password_hash TEXT NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS sessions (
    token_hash TEXT PRIMARY KEY,
    user_id TEXT NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    expires_at TIMESTAMPTZ NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS memberships (
    workspace_id TEXT NOT NULL REFERENCES workspaces(id) ON DELETE CASCADE,
    user_id TEXT NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    role TEXT NOT NULL CHECK (role IN ('owner', 'editor', 'viewer')),
    opened_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    PRIMARY KEY (workspace_id, user_id)
);
CREATE INDEX IF NOT EXISTS memberships_user_idx ON memberships (user_id);

CREATE TABLE IF NOT EXISTS share_tokens (
    id TEXT PRIMARY KEY,
    token_hash TEXT NOT NULL UNIQUE,
    workspace_id TEXT NOT NULL REFERENCES workspaces(id) ON DELETE CASCADE,
    role TEXT NOT NULL CHECK (role IN ('editor', 'viewer')),
    expires_at TIMESTAMPTZ NOT NULL,
    revoked BOOLEAN NOT NULL DEFAULT false,
    created_by TEXT REFERENCES users(id) ON DELETE SET NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE INDEX IF NOT EXISTS share_tokens_workspace_idx ON share_tokens (workspace_id);

-- ticket 16: one Startup Profile per user account (EU Funding for Startups), apart from Workspaces
CREATE TABLE IF NOT EXISTS startup_profiles (
    user_id TEXT PRIMARY KEY REFERENCES users(id) ON DELETE CASCADE,
    data JSONB NOT NULL,
    updated_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS api_cache (
    key TEXT PRIMARY KEY,
    source TEXT NOT NULL,
    body JSONB NOT NULL,
    fetched_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS calls (
    id TEXT PRIMARY KEY,
    data JSONB NOT NULL,
    content_hash TEXT NOT NULL,
    embedding vector({EMBEDDING_DIMS}),
    fetched_at TIMESTAMPTZ NOT NULL DEFAULT now()
);
-- ticket 20: when the app first stored the call (a later upsert keeps it): "new since your last
-- visit". Calls stored before this column existed get the time it was added.
ALTER TABLE calls ADD COLUMN IF NOT EXISTS first_seen_at TIMESTAMPTZ NOT NULL DEFAULT now();

CREATE TABLE IF NOT EXISTS call_rules (
    call_id TEXT PRIMARY KEY,
    data JSONB NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS documents (
    id BIGSERIAL PRIMARY KEY,
    content_hash TEXT NOT NULL,
    workspace_id TEXT NOT NULL DEFAULT '',
    source TEXT NOT NULL,
    ref TEXT NOT NULL,
    title TEXT NOT NULL,
    citation TEXT NOT NULL DEFAULT '',
    url TEXT NOT NULL DEFAULT '',
    chunk TEXT NOT NULL,
    embedding vector({EMBEDDING_DIMS}),
    tsv tsvector GENERATED ALWAYS AS (to_tsvector('english', title || ' ' || chunk)) STORED,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    UNIQUE (content_hash, workspace_id)
);
CREATE INDEX IF NOT EXISTS documents_tsv_idx ON documents USING GIN (tsv);
CREATE INDEX IF NOT EXISTS documents_embedding_idx ON documents
    USING hnsw (embedding vector_cosine_ops);

CREATE TABLE IF NOT EXISTS usage_log (
    id BIGSERIAL PRIMARY KEY,
    workspace_id TEXT,
    action TEXT NOT NULL,
    model TEXT NOT NULL,
    input_tokens INT NOT NULL DEFAULT 0,
    output_tokens INT NOT NULL DEFAULT 0,
    cost_usd DOUBLE PRECISION NOT NULL DEFAULT 0,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);
-- ticket 17: Find matches has no Workspace; its runs count per user account (rate limit)
ALTER TABLE usage_log ADD COLUMN IF NOT EXISTS user_id TEXT;
-- ticket 17: the latest matches are saved with the Startup Profile
ALTER TABLE startup_profiles ADD COLUMN IF NOT EXISTS matches JSONB;
-- ticket 18: the latest outreach drafts are saved with the Startup Profile
ALTER TABLE startup_profiles ADD COLUMN IF NOT EXISTS outreach JSONB;
-- ticket 20: the shortlist (saved copies of calls and PM Organisations) and the visits that
-- decide the "new since your last visit" badge (`visit_since`: when the previous visit ended)
ALTER TABLE startup_profiles ADD COLUMN IF NOT EXISTS shortlist JSONB;
ALTER TABLE startup_profiles ADD COLUMN IF NOT EXISTS last_seen_at TIMESTAMPTZ;
ALTER TABLE startup_profiles ADD COLUMN IF NOT EXISTS visit_since TIMESTAMPTZ;

-- ticket 19: CORDIS open data, one row per project participant (figures only, no names or
-- addresses), imported by `python -m app.import_cordis`; read for the typical SME contribution
CREATE TABLE IF NOT EXISTS cordis_participants (
    project_id TEXT NOT NULL,
    organisation_id TEXT NOT NULL,
    sme BOOLEAN NOT NULL,
    role TEXT NOT NULL,
    ec_contribution DOUBLE PRECISION NOT NULL DEFAULT 0
);
CREATE INDEX IF NOT EXISTS cordis_participants_project_idx ON cordis_participants (project_id);
"""

_server = None
_pool: AsyncConnectionPool | None = None


def resolve_database_url(pgdata_dir: Path | None = None) -> str:
    """Return DATABASE_URL, or start the embedded pgserver and return its URI."""
    global _server
    settings = get_settings()
    if settings.database_url:
        return settings.database_url
    import pgserver  # local import: only needed without DATABASE_URL

    if _server is None:
        data_dir = pgdata_dir or settings.pgdata_dir
        data_dir.mkdir(parents=True, exist_ok=True)
        _server = pgserver.get_server(str(data_dir), cleanup_mode="stop")
    return _server.get_uri()


async def _configure(conn: AsyncConnection) -> None:
    await register_vector_async(conn)


async def init_db(url: str | None = None) -> AsyncConnectionPool:
    """Create the schema and open the connection pool (idempotent)."""
    global _pool
    if _pool is not None:
        return _pool
    url = url or resolve_database_url()
    async with await AsyncConnection.connect(url, autocommit=True) as conn:
        await conn.execute("CREATE EXTENSION IF NOT EXISTS vector;")
        await conn.execute(SCHEMA)
    _pool = AsyncConnectionPool(
        url, configure=_configure, open=False, kwargs={"autocommit": True}, min_size=1, max_size=8
    )
    await _pool.open()
    return _pool


def get_pool() -> AsyncConnectionPool:
    if _pool is None:
        raise RuntimeError("Database not initialised; call init_db() first.")
    return _pool


async def close_db() -> None:
    global _pool
    if _pool is not None:
        await _pool.close()
        _pool = None
