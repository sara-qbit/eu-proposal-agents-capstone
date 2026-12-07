"""Saved calls and "Proceed" (user request, 2026-12-07): calls saved on Search appear in a saved
list; Eligibility checks a call the user proceeds with, and the Workspace keeps its own call until
the user saves. Tested through the API with the example calls (no Portal, no LLM)."""

import pytest_asyncio

from tests.conftest import signed_in_client


@pytest_asyncio.fixture
async def client(clean_db):
    async with signed_in_client() as c:
        yield c


async def new_workspace(client) -> str:
    return (await client.post("/api/workspaces", json={"name": "Grid pilot"})).json()["id"]


async def test_saved_calls_are_listed_with_their_details(client):
    ws = await new_workspace(client)
    await client.patch(
        f"/api/workspaces/{ws}", json={"saved": {"c2": True, "c1": True, "c3": False}}
    )

    resp = await client.get(f"/api/workspaces/{ws}/saved-calls")
    assert resp.status_code == 200, resp.text
    saved = resp.json()
    assert [c["id"] for c in saved] == ["c2", "c1"]  # soonest deadline first, c3 unsaved
    assert saved[0]["title"] == "Digital twins for circular manufacturing"
    assert saved[0]["action_type"] == "IA"
    assert saved[0]["deadline_text"] == "22 Feb 2027"


async def test_an_unknown_saved_call_is_left_out(client):
    ws = await new_workspace(client)
    await client.patch(f"/api/workspaces/{ws}", json={"saved": {"no-such-call": True}})
    assert (await client.get(f"/api/workspaces/{ws}/saved-calls")).json() == []


async def test_proceeding_checks_a_call_without_changing_the_workspace(client):
    ws = await new_workspace(client)
    resp = await client.get(f"/api/workspaces/{ws}/eligibility", params={"call": "c2"})
    assert resp.status_code == 200, resp.text
    assert resp.json()["target_id"] == "c2"
    assert (await client.get(f"/api/workspaces/{ws}")).json()["target"] == "gen-RIA"
    # the call being checked is offered in the list even before it is saved
    options = (await client.get(f"/api/workspaces/{ws}/targets", params={"call": "c2"})).json()
    assert "c2" in [o["id"] for o in options]


async def test_saving_sets_the_call_and_the_name(client):
    ws = await new_workspace(client)
    resp = await client.patch(f"/api/workspaces/{ws}", json={"target": "c2", "name": "Twins"})
    assert resp.status_code == 200, resp.text
    saved = (await client.get(f"/api/workspaces/{ws}")).json()
    assert (saved["target"], saved["name"]) == ("c2", "Twins")
    assert (await client.get(f"/api/workspaces/{ws}/eligibility")).json()["target_id"] == "c2"
