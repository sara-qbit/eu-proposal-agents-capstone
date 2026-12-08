"""Ticket 24: grounding audit. Every paper an Idea cites must exist in OpenAlex: first the papers
the agents already fetched are checked (no request), then OpenAlex by DOI or by title."""

import httpx
import pytest
import respx

from app.agents.citations import check_citations, flag_ideas
from app.rag import DocIn, add_documents
from tests.test_draft_work_plan import client, pm, run  # noqa: F401 - shared fixtures

WORKS = "https://api.openalex.org/works"
REAL = {
    "id": "https://openalex.org/W4391",
    "doi": "https://doi.org/10.1109/tsg.2023.3260001",
    "display_name": "Federated Learning for Short-Term Load Forecasting in Smart Grids",
    "publication_year": 2023,
}
REAL_CITATION = (
    "A. Rossi, B. Novak, C. Lind (2023). Federated Learning for Short-Term Load Forecasting in "
    "Smart Grids. https://doi.org/10.1109/tsg.2023.3260001"
)
MADE_UP = (
    "J. Doe, K. Roe (2024). Quantum Blockchain Swarms for Hyperconverged Grid Resilience. "
    "https://doi.org/10.9999/fake.2024.0001"
)


def works(*results: dict) -> httpx.Response:
    return httpx.Response(200, json={"results": list(results)})


@respx.mock
async def test_a_made_up_citation_is_flagged(clean_db):
    respx.get(WORKS).mock(return_value=works())  # OpenAlex knows neither the DOI nor the title

    [check] = await check_citations([MADE_UP])

    assert check.status == "not_found"


@respx.mock
async def test_a_real_citation_is_found_by_its_doi(clean_db):
    route = respx.get(WORKS).mock(return_value=works(REAL))

    [check] = await check_citations([REAL_CITATION])

    assert check.status == "found"
    assert "doi:10.1109/tsg.2023.3260001" in route.calls[0].request.url.params["filter"]


@respx.mock
async def test_a_real_doi_under_another_title_is_flagged(clean_db):
    respx.get(WORKS).mock(return_value=works(REAL))
    wrong_title = REAL_CITATION.replace(
        "Federated Learning for Short-Term Load Forecasting in Smart Grids",
        "Deep Reinforcement Learning for Offshore Wind Turbine Blade Inspection",
    )

    [check] = await check_citations([wrong_title])

    assert check.status == "not_found"


@respx.mock
async def test_a_citation_without_doi_is_found_by_its_title(clean_db):
    route = respx.get(WORKS).mock(return_value=works(REAL))
    no_doi = (
        "A. Rossi et al. (2023). Federated learning for short-term load forecasting in smart grids."
    )

    [check] = await check_citations([no_doi])

    assert check.status == "found"
    assert "title.search:" in route.calls[0].request.url.params["filter"]


@respx.mock
async def test_a_paper_the_agent_fetched_is_found_without_a_request(clean_db):
    paper = DocIn(source="paper", ref="W4391", title=REAL["display_name"], text="abstract",
                  citation=REAL_CITATION, url=REAL["doi"])  # fmt: skip
    await add_documents([paper])
    route = respx.get(WORKS).mock(return_value=works())

    [check] = await check_citations([REAL_CITATION])

    assert check.status == "found"
    assert not route.called


async def test_sources_that_are_not_papers_are_not_checked(clean_db):
    checks = await check_citations(["CORDIS project 101069510: GridFlex (HORIZON-RIA, 2022)"])

    assert checks[0].status == "not_a_paper"


@respx.mock
async def test_openalex_down_leaves_the_citation_unchecked_not_flagged(clean_db):
    respx.get(WORKS).mock(return_value=httpx.Response(503))

    [check] = await check_citations([MADE_UP])

    assert check.status == "unchecked"


@respx.mock
async def test_each_idea_lists_its_citations_not_found(clean_db):
    respx.get(WORKS, params={"filter": "doi:10.1109/tsg.2023.3260001"}).mock(
        return_value=works(REAL)
    )
    respx.get(WORKS).mock(return_value=works())
    result = {"ideas": [{"title": "Grid FL", "citations": [REAL_CITATION, MADE_UP]}]}

    flagged = await flag_ideas(result)

    assert flagged["ideas"][0]["unverified_citations"] == [MADE_UP]
    assert flagged["ideas"][0]["citations"] == [REAL_CITATION, MADE_UP]


@pytest.mark.parametrize("arxiv", ["arXiv:2611.18298", "https://arxiv.org/abs/2611.18298"])
@respx.mock
async def test_an_arxiv_preprint_is_looked_up_by_its_arxiv_doi(clean_db, arxiv):
    route = respx.get(WORKS).mock(return_value=works({**REAL, "doi": "x"}))

    await check_citations([f"M. Ito (2026). Edge AI for substations. {arxiv}"])

    assert "doi:10.48550/arxiv.2611.18298" in route.calls[0].request.url.params["filter"]


# --- the Ideas Action keeps the citations OpenAlex does not have -------------------------------

IDEAS = {"ideas": [{
    "title": "Federated grid forecasting", "summary": "Two sentences.", "builds_on": "GridFlex",
    "beyond": "Privacy.", "excellence": "Novel.", "publications": ["FL for DSOs"],
    "citations": [REAL_CITATION, MADE_UP],
}]}  # fmt: skip


@respx.mock
async def test_a_stored_idea_keeps_its_citations_not_found_in_openalex(client, pm):  # noqa: F811
    respx.get(WORKS, params={"filter": "doi:10.1109/tsg.2023.3260001"}).mock(
        return_value=works(REAL)
    )
    respx.get(WORKS).mock(return_value=works())
    pm(IDEAS)
    ws = (await client.post("/api/workspaces")).json()["id"]

    events = await run(client, ws, "ideas")

    assert events[-1]["type"] == "result", events
    [idea] = (await client.get(f"/api/workspaces/{ws}")).json()["agent_data"]["ideas"]
    assert idea["citations"] == [REAL_CITATION, MADE_UP]
    assert idea["unverified_citations"] == [MADE_UP]


# --- C71: a long, chatty paper query keeps its strong keywords ---------------------------------

TOPICS = "https://api.openalex.org/topics"
CHATTY = "recent highly cited papers on federated learning for smart grids"


@respx.mock
async def test_a_chatty_paper_query_picks_the_topic_from_its_strong_keywords(clean_db):
    from app.tools.agent_tools import search_papers

    topics = respx.get(TOPICS).mock(return_value=httpx.Response(200, json={"results": []}))
    respx.get(WORKS).mock(return_value=works())

    await search_papers.ainvoke({"query": CHATTY})

    assert topics.calls[0].request.url.params["search"] == "federated learning smart grids"


@respx.mock
async def test_papers_unrelated_to_the_query_are_searched_again_with_fewer_keywords(clean_db):
    from app.tools.agent_tools import search_papers

    respx.get(TOPICS).mock(return_value=httpx.Response(200, json={"results": [
        {"id": "https://openalex.org/T1", "display_name": "Wireless networks"}]}))  # fmt: skip
    off_topic = {**REAL, "id": "https://openalex.org/W1", "display_name": "5G antenna arrays"}
    on_topic = {**REAL, "authorships": [], "abstract_inverted_index": None}
    works_route = respx.get(WORKS).mock(side_effect=[works(off_topic), works(on_topic)])

    out = await search_papers.ainvoke({"query": "federated learning smart grids"})

    assert "Federated Learning for Short-Term Load Forecasting" in out
    assert "5G antenna" not in out
    assert (
        "title_and_abstract.search:federated learning smart"
        in (works_route.calls[1].request.url.params["filter"])
    )


# --- found by the live audit: other citation styles ---------------------------------------------


@pytest.mark.parametrize(
    "cordis",
    [
        "CORDIS (2026–2030), “Dependable Software-Defined Vehicles,” project 101299877, "
        "https://cordis.europa.eu/project/id/101299877.",
        "SafeGrid project, Horizon Europe, https://cordis.europa.eu/project/id/101069510",
    ],
)
async def test_a_cordis_project_in_any_style_is_not_a_paper(clean_db, cordis):
    [check] = await check_citations([cordis])

    assert check.status == "not_a_paper"


@respx.mock
async def test_an_ieee_style_quoted_title_is_read(clean_db):
    route = respx.get(WORKS).mock(return_value=works(REAL))
    ieee = (
        "A. Rossi, B. Novak, “Federated learning for short-term load forecasting in smart grids,”"
        " IEEE Trans. Smart Grid, 2023."
    )

    [check] = await check_citations([ieee])

    assert check.status == "found"
    assert route.calls[0].request.url.params["filter"] == (
        "title.search:Federated learning for short-term load forecasting in smart grids"
    )


# --- review fixes -----------------------------------------------------------------------------


@respx.mock
async def test_a_fetched_doi_under_a_made_up_title_is_flagged(clean_db):
    paper = DocIn(source="paper", ref="W4391", title=REAL["display_name"], text="abstract",
                  citation=REAL_CITATION, url=REAL["doi"])  # fmt: skip
    await add_documents([paper])
    respx.get(WORKS).mock(return_value=works(REAL))
    made_up_title = REAL_CITATION.replace(
        "Federated Learning for Short-Term Load Forecasting in Smart Grids",
        "Deep Reinforcement Learning for Offshore Wind Turbine Blade Inspection",
    )

    [check] = await check_citations([made_up_title])

    assert check.status == "not_found"


@respx.mock
async def test_a_doi_that_only_starts_like_a_fetched_one_is_not_taken_for_it(clean_db):
    paper = DocIn(source="paper", ref="W4391", title=REAL["display_name"], text="abstract",
                  citation=REAL_CITATION, url=REAL["doi"])  # fmt: skip
    await add_documents([paper])
    route = respx.get(WORKS).mock(return_value=works())
    shorter_doi = REAL_CITATION.replace("3260001", "326000")

    [check] = await check_citations([shorter_doi])

    assert check.status == "not_found" and route.called


async def test_a_citation_too_short_to_look_up_stays_unchecked(clean_db):
    [check] = await check_citations(["Rossi (2023). Grid AI."])

    assert check.status == "unchecked"


@respx.mock
async def test_every_idea_is_kept_and_checked(clean_db):
    respx.get(WORKS).mock(return_value=works())
    result = {"ideas": [{"title": str(i), "citations": [MADE_UP]} for i in range(4)]}

    flagged = await flag_ideas(result)

    assert [i["unverified_citations"] for i in flagged["ideas"]] == [[MADE_UP]] * 4
