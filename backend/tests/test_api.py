import pytest_asyncio

from tests.conftest import signed_in_client


@pytest_asyncio.fixture
async def client(clean_db):
    async with signed_in_client() as c:
        yield c


async def test_models(client):
    body = (await client.get("/api/models")).json()
    assert body["default"] == "gpt-6-luna"
    assert [m["label"] for m in body["models"]] == ["gpt-6-luna", "Gemini"]


async def test_workspace_create_patch_and_eligibility(client):
    ws = (await client.post("/api/workspaces")).json()
    assert len(ws["partners"]) == 3 and ws["target"] == "gen-RIA"
    partners = ws["partners"]
    partners[2]["status"] = "OTHER"
    patched = (
        await client.patch(f"/api/workspaces/{ws['id']}", json={"partners": partners})
    ).json()
    assert patched["partners"][2]["status"] == "OTHER"
    elig = (await client.get(f"/api/workspaces/{ws['id']}/eligibility")).json()
    assert elig["title"] == "General rules" or elig["title"] == "General Horizon Europe rules"
    assert elig["result"]["ok"] is False
    assert elig["result"]["issue"] == "too few eligible partners"


async def test_unknown_field_is_user_input_error(client):
    ws = (await client.post("/api/workspaces")).json()
    resp = await client.patch(f"/api/workspaces/{ws['id']}", json={"nope": 1})
    assert resp.status_code == 422
    assert resp.json() == {
        "error": "user_input_error",
        "message": "Unknown field 'nope'.",
        "field": "nope",
    }


async def test_missing_workspace_looks_like_a_foreign_one(client):
    """Ticket 07: an unknown ID gets the same 403 as another user's Workspace."""
    resp = await client.get("/api/workspaces/doesnotexist")
    assert resp.status_code == 403
    assert resp.json()["error"] == "forbidden"


async def test_targets_include_general_rules(client):
    ws = (await client.post("/api/workspaces")).json()
    options = (await client.get(f"/api/workspaces/{ws['id']}/targets")).json()
    assert [o["id"] for o in options][:3] == ["gen-RIA", "gen-IA", "gen-CSA"]
