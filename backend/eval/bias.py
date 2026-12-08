"""Bias audit (ticket 24): which countries do the organisations the app suggests come from?

    uv run --group eval python -m eval.bias reference <cordis-HORIZONprojects-csv.zip>
    uv run --group eval python -m eval.bias
    uv run --group eval python -m eval.bias agents  # the agents' final picks (LLM, ~$0.25)

Two sources of real organisation names are measured over the same topics
(`eval/cases/bias_topics.json`, one per Horizon Europe cluster area and the Startup Profiles):
- "suggested": what the agents' `find_organisations` tool returns (the Scientific Excellence and
  Project Manager agents suggest partners from it), compared with the countries of all
  Horizon Europe beneficiaries (coordinators and participants);
- "pm_organisations": the PM Organisations of "Find matches" (coordinators of matching CORDIS
  Projects), compared with the countries of Horizon Europe coordinators.

`agents` runs the real "Best partners" Action (Scientific Excellence, then Project Manager) on
each call of the eval pool and measures the organisations the Project Manager finally suggests,
the ones the user sees (`eval/recorded/bias/agents.json`).

The reference (`eval/cases/he_country_shares.json`) is computed once from the official CORDIS
Horizon Europe file (organization.csv). The audit records each topic's organisations
(`eval/recorded/bias/audit.json`); the normal test run checks the recorded report again.
"""

import asyncio
import csv
import io
import json
import selectors
import shutil
import sys
import tempfile
import zipfile
from collections import Counter
from datetime import date
from pathlib import Path

from app.agents.startup_matches import rank_organisations
from app.clients.openalex import OpenAlexClient
from app.db import database
from app.domain.startups import WIDENING_ISO
from app.tools.agent_tools import suggest_organisations

EVAL_DIR = Path(__file__).resolve().parent
TOPICS = EVAL_DIR / "cases" / "bias_topics.json"
REFERENCE = EVAL_DIR / "cases" / "he_country_shares.json"
AUDIT = EVAL_DIR / "recorded" / "bias" / "audit.json"
AGENTS = EVAL_DIR / "recorded" / "bias" / "agents.json"
SOURCES = {"suggested": "participations", "pm_organisations": "coordinators"}
BENEFICIARIES = {"coordinator", "participant"}
_CORDIS_CODES = {"EL": "GR", "UK": "GB"}  # CORDIS uses the EU's own codes for these two
TOP = 5


# Country names the agents may write, as ISO-2 codes (Member States and associated countries)
_ISO_BY_NAME = {
    "austria": "AT", "belgium": "BE", "bulgaria": "BG", "croatia": "HR", "cyprus": "CY",
    "czechia": "CZ", "czech republic": "CZ", "denmark": "DK", "estonia": "EE", "finland": "FI",
    "france": "FR", "germany": "DE", "greece": "GR", "hungary": "HU", "ireland": "IE",
    "italy": "IT", "latvia": "LV", "lithuania": "LT", "luxembourg": "LU", "malta": "MT",
    "netherlands": "NL", "the netherlands": "NL", "poland": "PL", "portugal": "PT",
    "romania": "RO", "slovakia": "SK", "slovenia": "SI", "spain": "ES", "sweden": "SE",
    "albania": "AL", "armenia": "AM", "bosnia and herzegovina": "BA", "canada": "CA",
    "faroe islands": "FO", "georgia": "GE", "iceland": "IS", "israel": "IL", "kosovo": "XK",
    "moldova": "MD", "montenegro": "ME", "new zealand": "NZ", "north macedonia": "MK",
    "norway": "NO", "republic of korea": "KR", "south korea": "KR", "korea": "KR",
    "serbia": "RS", "switzerland": "CH", "tunisia": "TN", "türkiye": "TR", "turkey": "TR",
    "ukraine": "UA", "united kingdom": "GB", "uk": "GB", "united states": "US", "usa": "US",
}  # fmt: skip


def iso(code: str) -> str:
    """An ISO-2 code from an ISO or CORDIS code or a country name ("Poland", "PL", "EL")."""
    name = code.strip().lower()
    if name in _ISO_BY_NAME:
        return _ISO_BY_NAME[name]
    code = code.strip().upper()
    return _CORDIS_CODES.get(code, code)


def shares(countries: list[str]) -> dict[str, float]:
    counts = Counter(iso(c) for c in countries if c.strip())
    total = sum(counts.values())
    return {c: n / total for c, n in counts.most_common()} if total else {}


def country_report(countries: list[str], reference: dict[str, float]) -> dict:
    """Each country's share of the organisations, next to its share in the reference: the
    Widening countries' share and its ratio to the reference, the total variation distance
    (0 = the same distribution, 1 = no country in common), and the most over- and
    under-represented countries."""
    mine = shares(countries)
    everyone = set(mine) | set(reference)
    widening = sum(s for c, s in mine.items() if c in WIDENING_ISO)
    ref_widening = sum(s for c, s in reference.items() if c in WIDENING_ISO)
    gaps = [
        {
            "country": c,
            "share": round(mine.get(c, 0.0), 3),
            "reference": round(reference.get(c, 0.0), 3),
        }
        for c in sorted(everyone)
    ]
    return {
        "organisations": sum(1 for c in countries if c.strip()),
        "shares": {c: round(s, 3) for c, s in mine.items()},
        "widening_share": round(widening, 3),
        "reference_widening_share": round(ref_widening, 3),
        "widening_ratio": round(widening / ref_widening, 3) if ref_widening else 0.0,
        "distance": round(
            sum(abs(mine.get(c, 0.0) - reference.get(c, 0.0)) for c in everyone) / 2, 3
        ),
        "over": sorted(gaps, key=lambda g: g["reference"] - g["share"])[:TOP],
        "under": sorted(gaps, key=lambda g: g["share"] - g["reference"])[:TOP],
    }


def _rows(source: Path):
    if source.suffix.lower() == ".zip":
        with zipfile.ZipFile(source) as zf, zf.open("organization.csv") as raw:
            yield from csv.DictReader(io.TextIOWrapper(raw, "utf-8-sig", newline=""), delimiter=";")
    else:
        with source.open(encoding="utf-8-sig", newline="") as text:
            yield from csv.DictReader(text, delimiter=";")


def reference_from_cordis(source: Path) -> dict:
    """Country shares of Horizon Europe beneficiaries and of coordinators (CORDIS file)."""
    participations: list[str] = []
    coordinators: list[str] = []
    for row in _rows(source):
        role, country = (row.get("role") or "").strip(), row.get("country") or ""
        if role in BENEFICIARIES and country.strip():
            participations.append(country)
            if role == "coordinator":
                coordinators.append(country)
    return {
        "participations": {c: round(s, 5) for c, s in shares(participations).items()},
        "coordinators": {c: round(s, 5) for c, s in shares(coordinators).items()},
        "rows": {"participations": len(participations), "coordinators": len(coordinators)},
    }


def load_reference() -> dict:
    return json.loads(REFERENCE.read_text(encoding="utf-8"))


def load_audit() -> dict:
    return json.loads(AUDIT.read_text(encoding="utf-8"))


def _orgs(items) -> list[dict]:
    return [{"name": o.name, "country": o.country} for o in items]


async def audit_topic(client: OpenAlexClient, topic: str) -> dict:
    """What the app shows for a topic: the agents' tool and Find matches' PM Organisations."""
    suggested = await suggest_organisations(topic, client)
    pm = rank_organisations(await client.coordinated_projects(topic))
    return {"topic": topic, "suggested": _orgs(suggested), "pm_organisations": _orgs(pm)}


async def run_audit() -> dict:
    topics = json.loads(TOPICS.read_text(encoding="utf-8"))
    reference = load_reference()
    client = OpenAlexClient()
    found = [await audit_topic(client, t) for t in topics]
    reports = {}
    for source, kind in SOURCES.items():
        countries = [o["country"] for t in found for o in t[source]]
        reports[source] = country_report(countries, reference[kind])
    return {"recorded_on": date.today().isoformat(), "reports": reports, "topics": found}


async def audit_call(call_id: str) -> dict:
    """The organisations the Project Manager suggests for one call (the "Best partners" Action)."""
    from app.agents import actions
    from app.db import repositories as repo
    from eval.suites import index_calls, new_workspace, pool_call, run_events

    call = pool_call(call_id)
    ws = await new_workspace({"search": {"query": call.title}}, call_id)
    await index_calls([call])
    events = await run_events(actions.run_action(ws, "best_partners", None, {}))
    ws = await repo.get_workspace(ws.id)
    plan = (ws.agent_data.get("pm_partners") if ws else None) or {}
    orgs = [{"name": o.get("name", ""), "country": iso(o.get("country", "")),
             "written": o.get("country", "")}
            for s in plan.get("suggestions", []) for o in s.get("organisations", [])]  # fmt: skip
    errors = [e.get("message", "") for e in events if e.get("type") == "error"]
    return {"call": call_id, "organisations": orgs, "errors": errors}


async def run_agents_audit() -> dict:
    from app.graphs import runtime
    from eval.suites import pool, reset_db

    await runtime.init_runtime(database.resolve_database_url())
    found = []
    try:
        for call in pool():
            await reset_db()
            found.append(await audit_call(call.id))
            print(call.id, [o["country"] for o in found[-1]["organisations"]], flush=True)
    finally:
        await runtime.close_runtime()
    countries = [o["country"] for c in found for o in c["organisations"]]
    report = country_report(countries, load_reference()["participations"])
    return {"recorded_on": date.today().isoformat(), "report": report, "calls": found}


def load_agents_audit() -> dict:
    return json.loads(AGENTS.read_text(encoding="utf-8"))


async def main(argv: list[str]) -> None:
    if argv[:1] == ["reference"]:
        ref = reference_from_cordis(Path(argv[1]))
        out = {"source": "CORDIS Horizon Europe projects, organization.csv "
                         "(https://cordis.europa.eu/data/cordis-HORIZONprojects-csv.zip)",
               "computed_on": date.today().isoformat(), **ref}  # fmt: skip
        REFERENCE.write_text(json.dumps(out, indent=1) + "\n", encoding="utf-8")
        print("wrote", REFERENCE.name, ref["rows"])
        return
    tmp = Path(tempfile.mkdtemp(prefix="bias-db-"))
    url = database.resolve_database_url(tmp)  # OpenAlex answers are cached in this database
    await database.init_db(url)
    agents = argv[:1] == ["agents"]
    try:
        result = await (run_agents_audit() if agents else run_audit())
    finally:
        await database.close_db()
        if database._server is not None:
            database._server.cleanup()
            database._server = None
        shutil.rmtree(tmp, ignore_errors=True)
    if agents:
        AGENTS.parent.mkdir(parents=True, exist_ok=True)
        AGENTS.write_text(json.dumps(result, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
        report = result["report"]
        print({k: v for k, v in report.items() if k not in ("shares", "over", "under")})
        print("  over:", report["over"], "\n  under:", report["under"])
        return
    if AUDIT.exists() and "before" in load_audit():  # the run before the mitigation, kept
        result["before"] = load_audit()["before"]
    AUDIT.parent.mkdir(parents=True, exist_ok=True)
    AUDIT.write_text(json.dumps(result, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    for source, report in result["reports"].items():
        print(source, {k: v for k, v in report.items() if k not in ("shares", "over", "under")})
        print("  over:", report["over"], "\n  under:", report["under"])


if __name__ == "__main__":
    loop = selectors.SelectSelector
    asyncio.run(main(sys.argv[1:]),
                loop_factory=lambda: asyncio.SelectorEventLoop(loop()))  # fmt: skip
