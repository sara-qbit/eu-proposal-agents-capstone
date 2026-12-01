"""LangGraph runtime: PostgreSQL checkpointer (paused runs) and Store (long-term memory)."""

from langgraph.checkpoint.postgres.aio import AsyncPostgresSaver
from langgraph.store.postgres.aio import AsyncPostgresStore
from psycopg.rows import dict_row
from psycopg_pool import AsyncConnectionPool

_pool: AsyncConnectionPool | None = None
_saver: AsyncPostgresSaver | None = None
_store: AsyncPostgresStore | None = None


async def init_runtime(url: str) -> None:
    global _pool, _saver, _store
    if _pool is not None:
        return
    _pool = AsyncConnectionPool(
        url,
        open=False,
        min_size=1,
        max_size=6,
        kwargs={"autocommit": True, "prepare_threshold": 0, "row_factory": dict_row},
    )
    await _pool.open()
    _saver = AsyncPostgresSaver(_pool)
    await _saver.setup()
    _store = AsyncPostgresStore(_pool)
    await _store.setup()


async def close_runtime() -> None:
    global _pool, _saver, _store
    if _pool is not None:
        await _pool.close()
    _pool = _saver = _store = None


def ready() -> bool:
    return _store is not None


def checkpointer() -> AsyncPostgresSaver:
    if _saver is None:
        raise RuntimeError("LangGraph runtime not initialised")
    return _saver


def store() -> AsyncPostgresStore:
    if _store is None:
        raise RuntimeError("LangGraph runtime not initialised")
    return _store
