from app.agents import actions
from app.domain.workspace import FundedProject, Workspace


async def collect(gen):
    return [e async for e in gen]


async def test_preview_ideas_and_chat_without_llm(clean_db):
    from app.db import repositories as repo

    ws = Workspace(id="pv1", projects=[FundedProject(id=1, name="SOILX", results="sensor data")])
    await repo.save_workspace(ws)
    events = await collect(actions.run_action(ws, "ideas", None, {}))
    assert events[0]["type"] == "preview" and "Preview mode" in events[0]["text"]
    ideas = events[-1]["agent_data"]["ideas"]
    assert len(ideas) == 3 and ideas[0]["title"].startswith("Scaling SOILX")
    events = await collect(actions.run_action(ws, "chat_sea", None, {"message": "How?"}))
    msg = next(e for e in events if e["type"] == "message")
    assert "Projects: SOILX" in msg["text"] and "“How?”" in msg["text"]


async def test_preview_pager_and_key_questions(clean_db):
    ws = Workspace(id="pv2")
    events = await collect(actions.run_action(ws, "pager", None, {}))
    pager = events[-1]["agent_data"]["pager"]
    assert pager["status"] == "preview" and len(pager["parts"]) == 8
    assert pager["parts"][7]["paras"][0].startswith("Duration: 36 months")
    events = await collect(actions.run_action(ws, "key_questions", None, {"keys": ["now"]}))
    assert list(events[-1]["agent_data"]["kq_answers"]) == ["now"]
