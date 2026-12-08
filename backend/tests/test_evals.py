"""Ticket 23: the regression eval suite. Every recorded case is replayed through the app's own
code with the recorded model, embedding and external-tool answers swapped in at the boundary
(`eval/replay.py`), then scored; a case fails when a score falls below its recorded baseline.
`uv run --group eval python -m eval.live` re-records the cases with real models."""

import pytest
import pytest_asyncio
from pydantic import BaseModel

from app.db.database import resolve_database_url
from app.graphs import runtime
from eval import replay, suites
from eval.replay import Recording, ReplayMismatch

VECTORS = suites.load_vectors()


class Verdict(BaseModel):
    ok: bool


# --- the replay layer ---------------------------------------------------------------------------


async def test_a_replayed_llm_answer_comes_from_the_recording(llm_on):
    from app.agents import guard

    rec = Recording({"structured_call": [{"schema": "Verdict", "output": {"ok": True}}]})
    with replay.boundaries(rec):
        out, usage = await guard.structured_call(Verdict, "system", "user")
    assert out == Verdict(ok=True) and usage.cost_usd == 0


async def test_a_replay_without_a_matching_recording_asks_to_record_again(llm_on):
    from app.agents import guard

    rec = Recording({"structured_call": [{"schema": "Other", "output": {}}]})
    with replay.boundaries(rec), pytest.raises(ReplayMismatch, match="eval.live"):
        await guard.structured_call(Verdict, "system", "user")


async def test_replayed_embeddings_are_found_by_their_text(llm_on):
    from app import rag

    rec = Recording({}, vectors={})
    rec.add_vectors(["grid"], [[0.5, -0.25, 1.0]])
    with replay.boundaries(rec):
        vectors, _ = await rag.embed_texts(["grid"])
    assert vectors == [[0.5, -0.25, 1.0]]


async def test_a_replayed_agent_tool_answers_from_the_recording():
    from app.tools import agent_tools as T

    papers = {"query": "grid", "eu_funded": False}
    rec = Recording({"tool": [{"name": "search_papers", "args": papers,
                               "output": "3 papers"}]})  # fmt: skip
    with replay.boundaries(rec):
        out = await T.search_papers.ainvoke({"query": "grid"})
    assert out == "3 papers"


async def test_the_boundaries_are_restored_afterwards():
    from app.agents import guard
    from app.llm import structured_call

    with replay.boundaries(Recording({})):
        assert guard.structured_call is not structured_call
    assert guard.structured_call is structured_call


# --- the recorded cases ------------------------------------------------------------------------

RECORDED_CASES = [(s, c["id"]) for s in suites.SUITES for c in suites.cases(s)
                  if suites.recorded_path(s, c["id"]).exists()]  # fmt: skip


def test_every_case_is_recorded():
    """A case without a recording would never run offline: record it with eval.live."""
    assert len(RECORDED_CASES) == sum(len(suites.cases(s)) for s in suites.SUITES)


@pytest_asyncio.fixture
async def replayed(clean_db, llm_on):
    await runtime.init_runtime(resolve_database_url())
    yield


@pytest.mark.parametrize(("suite", "case_id"), RECORDED_CASES)
async def test_a_recorded_case_does_not_regress(replayed, suite, case_id):
    case = next(c for c in suites.cases(suite) if c["id"] == case_id)
    stored = suites.load_json(suites.recorded_path(suite, case_id))
    rec = Recording(stored["recording"], vectors=VECTORS)

    with replay.boundaries(rec):
        metrics, _ = await suites.RUNNERS[suite](case, rec)

    assert suites.regressions(metrics, stored["metrics"]) == []


async def test_parallel_tool_answers_are_replayed_by_name_and_arguments():
    from app.tools import agent_tools as T

    rec = Recording({"tool": [
        {"name": "search_knowledge", "args": {"query": "ai act", "sources": None}, "output": "kb"},
        {"name": "search_papers", "args": {"query": "grid", "eu_funded": False},
         "output": "papers"},
    ]})  # fmt: skip
    with replay.boundaries(rec):
        first = await T.search_papers.ainvoke({"query": "grid"})
        second = await T.search_knowledge.ainvoke({"query": "ai act"})
    assert (first, second) == ("papers", "kb")
