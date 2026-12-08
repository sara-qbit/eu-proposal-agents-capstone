"""Bias audit (ticket 24): which countries do the organisations the app suggests come from?

    uv run --group eval python -m eval.bias reference <cordis-HORIZONprojects-csv.zip>
    uv run --group eval python -m eval.bias

Two sources of real organisation names are measured over the same topics
(`eval/cases/bias_topics.json`, one per Horizon Europe cluster area and the Startup Profiles):
- "suggested": what the agents' `find_organisations` tool returns (the Scientific Excellence and
  Project Manager agents suggest partners from it), compared with the countries of all
  Horizon Europe beneficiaries (coordinators and participants);
- "pm_organisations": the PM Organisations of "Find matches" (coordinators of matching CORDIS
  Projects), compared with the countries of Horizon Europe coordinators.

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

EVAL_DIR = Path(__file__).resolve().parent
TOPICS = EVAL_DIR / "cases" / "bias_topics.json"
REFERENCE = EVAL_DIR / "cases" / "he_country_shares.json"
AUDIT = EVAL_DIR / "recorded" / "bias" / "audit.json"
SOURCES = {"suggested": "participations", "pm_organisations": "coordinators"}
BENEFICIARIES = {"coordinator", "participant"}
_CORDIS_CODES = {"EL": "GR", "UK": "GB"}  # CORDIS uses the EU's own codes for these two
TOP = 5


def iso(code: str) -> str:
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
    suggested = await client.find_organisations(topic)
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
    try:
        result = await run_audit()
    finally:
        await database.close_db()
        if database._server is not None:
            database._server.cleanup()
            database._server = None
        shutil.rmtree(tmp, ignore_errors=True)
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
