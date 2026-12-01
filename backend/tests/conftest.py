import asyncio
import json
import shutil
import sys
import tempfile
from pathlib import Path

import pytest
import pytest_asyncio

from app.config import get_settings
from app.db import database

FIXTURES = Path(__file__).parent / "fixtures"


def load_fixture(name: str):
    return json.loads((FIXTURES / name).read_text(encoding="utf-8"))


@pytest.fixture(scope="session")
def event_loop_policy():
    """psycopg async needs a selector event loop on Windows."""
    if sys.platform == "win32":
        return asyncio.WindowsSelectorEventLoopPolicy()
    return asyncio.DefaultEventLoopPolicy()


@pytest.fixture(scope="session", autouse=True)
def offline_settings():
    """Tests never call real services: no keys, LLM and HTTP are mocked."""
    settings = get_settings()
    settings.openrouter_api_key = ""
    settings.langsmith_api_key = ""
    settings.database_url = ""
    yield settings


@pytest_asyncio.fixture(scope="session")
async def db():
    tmp = Path(tempfile.mkdtemp(prefix="pgtest-"))
    url = database.resolve_database_url(tmp)
    pool = await database.init_db(url)
    yield pool
    from app.graphs import runtime

    await runtime.close_runtime()
    await database.close_db()
    if database._server is not None:
        database._server.cleanup()
        database._server = None
    shutil.rmtree(tmp, ignore_errors=True)


@pytest_asyncio.fixture
async def clean_db(db):
    async with db.connection() as conn:
        await conn.execute(
            "TRUNCATE workspaces, api_cache, calls, call_rules, usage_log, documents "
            "RESTART IDENTITY"
        )
    yield db


@pytest.fixture
def llm_on(offline_settings):
    offline_settings.openrouter_api_key = "test-key"
    yield offline_settings
    offline_settings.openrouter_api_key = ""
