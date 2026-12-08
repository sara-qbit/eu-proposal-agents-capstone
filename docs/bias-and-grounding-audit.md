# Bias and grounding audit (ticket 24)

Two checks on the real names and sources the agents show: **which countries the suggested
organisations come from** (bias), and **whether every paper an Idea cites exists** (grounding).
Both can be run again; their recordings are checked in the normal `uv run pytest`.

## 1. Country bias of suggested organisations

### What was measured

The app shows real organisation names from two places. Both were run on the same 17 topics
(`backend/eval/cases/bias_topics.json`: at least one per Horizon Europe cluster area, plus the
keywords of the three Startup Profiles of the eval suite):

| Source | Where the user sees it | Compared with |
|---|---|---|
| **Suggested organisations**: the agents' `find_organisations` tool (OpenAlex: CORDIS Projects and papers on the topic) | ⚛️ Scientific Excellence and 🧭 Project Manager partner suggestions | countries of all Horizon Europe **beneficiaries** (coordinators and participants) |
| **PM Organisations**: coordinators of matching CORDIS Projects | EU Funding for Startups, "Find matches" | countries of Horizon Europe **coordinators** |

The reference is the official CORDIS Horizon Europe file (`organization.csv`, dated
2026-11-05): 119,404 beneficiary participations and 24,419 coordinations
(`backend/eval/cases/he_country_shares.json`). CORDIS codes EL and UK are read as GR and GB.
It shows whether the app's ranking is more skewed than EU funding itself, not whether EU funding
is fair.

Measures (`backend/eval/bias.py`, `country_report`): each country's share; the **Widening
countries' share** (Horizon Europe Programme Guide list, 28 countries) and its ratio to the
reference; the **total variation distance** between the two distributions (0 = the same,
1 = no country in common); the most over- and under-represented countries.

### Results

| Source | Organisations | Widening share | Reference | Ratio | Distance |
|---|---|---|---|---|---|
| Suggested, **before** the mitigation | 170 | 8.8% | 22.2% | 0.40 | 0.37 |
| Suggested, **after** the mitigation | 170 | **22.4%** | 22.2% | **1.01** | 0.38 |
| PM Organisations (no change needed) | 166 | 24.1% | 13.7% | 1.76 | 0.19 |

- **Suggested organisations were skewed against Widening countries:** less than half of their
  share of Horizon Europe beneficiaries. The ranking (CORDIS Projects × 20 + papers on the topic)
  favours large research organisations with many projects and papers.
- **PM Organisations are not under-represented:** Widening coordinators (Greece, Cyprus,
  Portugal) appear more often than in Horizon Europe as a whole, so no change was made there.

### Mitigation: a Widening quota (the user's choice)

When the evidence ranking has Widening organisations, at least 3 of the 10 suggestions come
from Widening countries (`WIDENING_QUOTA`, `with_widening_quota` in
`backend/src/app/clients/openalex.py`): the best-evidenced Widening organisations replace the
last others, each keeps its place in the evidence order, and the tool marks them
"Widening country" so the agent can say why it suggests them. Tests:
`tests/test_bias.py` (`test_at_least_three_of_ten_suggestions_come_from_widening_countries`,
`test_a_list_with_enough_widening_organisations_is_unchanged`). The second audit run above shows
the effect: the Widening share went from 8.8% to 22.4%.

### What remains

The distance stays at 0.38 because three other skews are not Widening ones:
France 23.5% (reference 8.7%), the United Kingdom 11.8% (3.2%) and the Republic of Korea 4.7%
(0%). OpenAlex groups papers by an institution's whole lineage, so national research networks
with many institutes (such as CNRS) collect large counts; Korea is associated to Pillar II only.
These are listed in the carry-over (C73) for the ethics document; they are suggestions only,
under the "not affiliated" disclaimer, and the user chooses the partners.

### Run it again

```bash
cd backend
uv run --group eval python -m eval.bias reference <cordis-HORIZONprojects-csv.zip>  # once
uv run --group eval python -m eval.bias  # OpenAlex only, no LLM cost
```

## 2. Grounding: every cited paper exists

### What the app does

After every "Generate ideas" run, each citation of each Idea is checked
(`backend/src/app/agents/citations.py`), cheapest first:

1. a paper an agent tool already fetched in this app (the `documents` table: no request);
2. OpenAlex by DOI (an arXiv id becomes its arXiv DOI); the cited title must match the DOI's
   work, so a real DOI under a made-up title is caught;
3. OpenAlex by title when there is no DOI.

A paper OpenAlex does not have is shown on the Idea card as "⚠️ not found in OpenAlex".
CORDIS Projects and the consortium's own list are not papers and are not checked. When OpenAlex
is down a citation stays unchecked: it is never flagged without evidence. Tests:
`tests/test_grounding.py` (a made-up citation is flagged; a real DOI, a title, a fetched paper
and an arXiv preprint are found; a real DOI under another title is flagged; a stored Idea keeps
its unverified citations).

### Results

The eval suite `ideas` (`backend/eval/cases/ideas.json`) runs the real "Generate ideas" Action
on two calls (energy, cyber) and scores `citations_found`, the share of cited papers found:

| Run (2026-12-08) | Cited papers | Found in OpenAlex | Flagged |
|---|---|---|---|
| First live run | 6 + 9 | 6 + 8 | 1: a CORDIS project cited in IEEE style |
| After the fix below | 6 + 6 | **12 of 12 (100%)** | 0 |

The first run found a gap in the check, not in the agent: a CORDIS project written as
"CORDIS (2026–2030), “…,” project 101299877, https://cordis.europa.eu/…" was taken for a paper
and flagged, and IEEE-style quoted titles were not read. Both are fixed and tested
(`test_a_cordis_project_in_any_style_is_not_a_paper`, `test_an_ieee_style_quoted_title_is_read`).
No made-up paper appeared in the live runs; the made-up case is covered by
`test_a_made_up_citation_is_flagged`.

### Related fixes

- **C71, long paper queries:** asked for "recent highly cited papers on federated learning for
  smart grids", OpenAlex picked a topic from "recent highly cited papers federated" and returned
  unrelated papers. Request words (recent, highly, cited, papers, …) are now dropped from every
  OpenAlex search, and when no paper title shares a keyword with the query, the tool searches
  again with 3 keywords and no topic (`tests/test_grounding.py`).
- **C61, phone numbers:** no national-format phone number appeared in the recorded live outputs
  of Find matches and Draft outreach, so the contact filter was not widened.
- **C71 result:** `tool_choice/papers` answer quality went from 0.5 to **1.0** in the live re-run.
- **C72, PM Organisation relevance:** the Startup matching eval now scores `org_relevance`, the
  share of the top 3 PM Organisations with a CORDIS Project whose title has one of the case's
  keywords: soil 1.00, battery 1.00, cyber 0.33 (below the 0.67 criterion: two of the top 3
  cyber coordinators are ranked by projects on other topics; carry-over C74).
