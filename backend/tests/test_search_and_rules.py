from datetime import date

import httpx
import respx

from app.agents import call_rules, search
from app.agents.call_rules import ExtractedCondition, ExtractedConditions, merge_conditions
from app.agents.search import WhyItem, WhyList, keyword_overlap, query_words, run_search
from app.db import repositories as repo
from app.domain.calls import Call
from app.domain.rules_table import GENERAL
from app.domain.workspace import Workspace
from app.errors import ExternalAPIError
from app.llm import Usage
from tests.conftest import load_fixture

SEARCH_URL = "https://api.tech.ec.europa.eu/search-api/prod/rest/search"


def make_call(cid: str, title: str, **kw) -> Call:
    return Call(
        id=cid,
        programme="HORIZON",
        action_type="RIA",
        title=title,
        deadline=date(2027, 5, 1),
        expected_outcome=kw.pop("eo", ""),
        **kw,
    )


class FakeClient:
    def __init__(self, calls):
        self.calls = calls

    async def current_calls(self):
        return self.calls

    async def closed_h2020_calls(self, text):
        return []


def test_query_words_and_overlap():
    words = query_words("AI for smart grid flexibility, and energy")
    assert words == ["ai", "smart", "grid", "flexibility", "energy"]
    score, shared = keyword_overlap(words, make_call("x", "Smart grid flexibility"))
    assert shared == ["smart", "grid", "flexibility"] and 0 < score <= 1


async def test_search_ranks_with_embeddings_and_writes_why(clean_db, llm_on, monkeypatch):
    calls = [
        make_call("A", "Grid flexibility with AI", eo="energy grid"),
        make_call("B", "Soil health monitoring", eo="agriculture"),
    ]

    async def fake_embed(texts):
        # "grid" texts point one way, others the opposite way
        def vec(first):
            return [first, 1.0 - first] + [0.0] * 1534

        return [vec(1.0) if "grid" in t.lower() else vec(0.0) for t in texts], Usage()

    async def fake_sims(ids, qvec):
        return {"A": 0.6, "B": 0.1}

    async def fake_structured(schema, system, user, model_key=None, **kwargs):
        assert schema is WhyList
        return WhyList(items=[WhyItem(call_id="A", why="Fits your grid idea.")]), Usage(
            input_tokens=10, output_tokens=5, cost_usd=0.001
        )

    monkeypatch.setattr(search, "embed_texts", fake_embed)
    monkeypatch.setattr(search.repo, "call_similarities", fake_sims)
    monkeypatch.setattr(search, "structured_call", fake_structured)
    ws = Workspace(id="w1")
    ws.search.query = "AI grid flexibility"
    result = await run_search(ws, None, FakeClient(calls))
    assert [c.call.id for c in result.cards] == ["A", "B"]
    assert result.cards[0].score > result.cards[1].score
    assert result.cards[0].why == "Fits your grid idea."
    assert result.cards[0].eligibility.ok
    assert result.usage.cost_usd > 0


async def test_a_failed_why_it_fits_logs_the_real_reason(clean_db, llm_on, monkeypatch, caplog):
    """The card falls back to shared keywords, and the log keeps OpenRouter's reason (C-demo)."""
    calls = [make_call("A", "Grid flexibility with AI", eo="energy grid")]

    async def fake_embed(texts):
        return [[1.0, 0.0] + [0.0] * 1534 for _ in texts], Usage()

    async def fake_sims(ids, qvec):
        return {"A": 0.6}

    async def no_credit(*args, **kwargs):
        raise ExternalAPIError(
            "openrouter",
            "The AI model is not responding, please try again.",
            detail="Error code: 402 - exceeds your available credits",
        )

    monkeypatch.setattr(search, "embed_texts", fake_embed)
    monkeypatch.setattr(search.repo, "call_similarities", fake_sims)
    monkeypatch.setattr(search, "structured_call", no_credit)
    ws = Workspace(id="w1")
    ws.search.query = "AI grid flexibility"
    with caplog.at_level("WARNING", logger="app.agents.search"):
        result = await run_search(ws, None, FakeClient(calls))
    assert result.cards[0].why.startswith("Shared keywords")
    assert result.notice == "The AI model is not responding, please try again."
    assert "402" in caplog.text


async def test_search_preview_mode_uses_keywords(clean_db):
    ws = Workspace(id="w1")
    ws.search.query = "soil"
    result = await run_search(ws, None, FakeClient([make_call("B", "Soil health")]))
    assert result.cards[0].score == 33
    assert "Preview mode" in result.notice


@respx.mock
async def test_search_falls_back_to_example_calls(clean_db):
    respx.post(SEARCH_URL).mock(return_value=httpx.Response(500))
    ws = Workspace(id="w1")
    ws.search.query = "grid"
    result = await run_search(ws, None)
    assert result.fallback
    assert result.notice == "The EU Portal is not responding; showing example calls."
    assert {c.call.id for c in result.cards} == {"c1", "c8", "c9"}
    assert all(c.call.source == "example" for c in result.cards)


def test_filters_programme_type_and_cluster():
    ws = Workspace()
    c = make_call("A", "x", cluster="5")
    assert search.passes_filters(c, ws)
    ws.search.types["RIA"] = False
    assert not search.passes_filters(c, ws)
    ws.search.types["RIA"] = True
    ws.search.cluster = "1"
    assert not search.passes_filters(c, ws)
    ws.search.cluster = "all"
    ws.search.progs = {"CEF": True}
    assert not search.passes_filters(c, ws)


def test_merge_conditions():
    base = GENERAL["gen-RIA"]["rules"]
    extracted = ExtractedConditions(
        conditions=[
            ExtractedCondition(
                kind="member_states_only",
                label="Member States only",
                quote="only legal entities established in Member States",
                confident=True,
            ),  # noqa: E501
            ExtractedCondition(
                kind="required_partner_type",
                value="PUB",
                label="A hospital",
                quote="must include a hospital",
                confident=True,
            ),
            ExtractedCondition(
                kind="min_partners",
                value="5",
                label="5 partners",
                quote="maybe five?",
                confident=False,
            ),
        ]
    )
    rules = merge_conditions(base, extracted)
    assert rules.ms_only and not rules.allow_other
    assert rules.require[0].types == ["PUB"]
    assert rules.min_partners == 3
    assert rules.uncertain == ["5 partners: “maybe five?”"]


async def test_call_rules_extracted_once_and_cached(clean_db, llm_on, monkeypatch):
    call = make_call("T1", "Topic", conditions="Only Member States may participate.")
    await repo.upsert_calls([call])
    calls_made = []

    async def fake_structured(schema, system, user, model_key=None, **kwargs):
        calls_made.append(user)
        return ExtractedConditions(
            conditions=[
                ExtractedCondition(
                    kind="member_states_only",
                    label="Member States only",
                    quote="Only Member States may participate.",
                    confident=True,
                )
            ]
        ), Usage()

    monkeypatch.setattr(call_rules, "structured_call", fake_structured)
    target, _ = await call_rules.resolve_target("T1", None)
    assert target.rules.ms_only
    target2, _ = await call_rules.resolve_target("T1", None)
    assert target2.rules.ms_only and len(calls_made) == 1
    assert "<data" in calls_made[0]  # untrusted text is wrapped as data


async def test_call_rules_without_llm_use_general_rules(clean_db):
    call = make_call("T2", "Topic", conditions="Some conditions.")
    await repo.upsert_calls([call])
    target, _ = await call_rules.resolve_target("T2", None)
    assert not target.rules.call_rules_checked
    assert target.rules.min_partners == 3


def test_fixture_is_valid_json():
    assert load_fixture("portal_search.json")["totalResults"] == 387


async def test_search_names_the_fallback_model(clean_db, llm_on, monkeypatch):
    """Ticket 03: the chosen model is not found, the fallback writes 'why it fits'."""
    import openai
    from langchain_core.messages import AIMessage

    class Model:
        def __init__(self, key):
            self.key = key

        def with_structured_output(self, schema, **kwargs):
            return self

        async def ainvoke(self, messages):
            if self.key == "gemini":
                response = httpx.Response(404, request=httpx.Request("POST", "https://x"))
                raise openai.NotFoundError("No endpoints found", response=response, body=None)
            return {"raw": AIMessage(""), "parsed": WhyList(items=[WhyItem(call_id="A",
                    why="Fits your grid idea.")])}  # fmt: skip

    async def fake_embed(texts):
        return [[1.0] + [0.0] * 1535 for _ in texts], Usage()

    async def fake_sims(ids, qvec):
        return {"A": 0.6}

    monkeypatch.setattr("app.llm.get_chat_model", lambda key=None, **k: Model(key))
    monkeypatch.setattr(search, "embed_texts", fake_embed)
    monkeypatch.setattr(search.repo, "call_similarities", fake_sims)
    ws = Workspace(id="w1")
    ws.search.query = "AI grid flexibility"

    result = await run_search(ws, "gemini", FakeClient([make_call("A", "Grid flexibility")]))

    assert result.cards[0].why == "Fits your grid idea."
    assert result.notice == "Gemini is unavailable, so gpt-6-luna answers instead."
