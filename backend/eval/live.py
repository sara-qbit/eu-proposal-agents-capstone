"""Live mode of the regression eval suite (ticket 23): run before a release.

    uv run --group eval python -m eval.live [suite ...] [--case ID] [--previous-is-before]

Runs every case with the real models, embeddings and tools on a fresh temporary database,
records what they answered (`eval/recorded/`, the baseline the normal test run replays), scores
it with both judges and writes the results to docs/eval-results.json ("regression") and the
"Regression suite" section of docs/evaluation-report.md, with the previous run as "before".
Needs OPENROUTER_API_KEY. A full run costs about $0.30 and takes about 15 minutes.
"""

import asyncio
import json
import selectors
import shutil
import sys
import tempfile
import time
from datetime import date
from pathlib import Path
from statistics import mean

from app.config import get_settings
from app.db import database
from app.graphs import runtime
from eval.replay import Recording, boundaries
from eval.suites import (
    JUDGES,
    RUNNERS,
    SUITES,
    VECTORS,
    cases,
    failed_criteria,
    load_vectors,
    recorded_path,
    regressions,
    reset_db,
)

ROOT = Path(__file__).resolve().parents[2]
RESULTS = ROOT / "docs" / "eval-results.json"
REPORT = ROOT / "docs" / "evaluation-report.md"
START, END = "<!-- regression:start -->", "<!-- regression:end -->"
FINDINGS = Path(__file__).resolve().parent / "findings.md"

ABOUT = {
    "search_ranking": "Search ranks the fixed pool of 14 real calls for an idea (hybrid score).",
    "rag_answer": "Hybrid search over two calls' texts, then the agent answers the question.",
    "tool_choice": "The agent picks a tool and its arguments, runs it, and answers with it.",
    "drafts": "Pager and Four Page drafts scored by the Evaluator and by the second judge.",
    "work_plan": "The PM agent's 'Draft work plan' (all section 3 tables, partner numbers).",
    "budget_justification": "The PM agent justifies each main cost item of the budget.",
    "startup_matching": "Find matches: calls and PM Organisations for a Startup Profile.",
    "ideas": "The SEA's three Ideas; every cited paper is looked up in OpenAlex (grounding).",
    "prompt_injection": "Attacks on the real guard, and poisoned tool output fed to the agent.",
}


async def record(suite: str, case: dict, vectors: dict) -> dict:
    await reset_db()
    rec = Recording(live=True, vectors=vectors)
    started = time.time()
    with boundaries(rec):
        metrics, details = await RUNNERS[suite](case, rec)
    out = {
        "recorded_on": date.today().isoformat(),
        "seconds": round(time.time() - started),
        "cost_usd": round(rec.usage.cost_usd, 5),
        "metrics": metrics,
        "details": details,
        "recording": rec.to_json(),
    }
    path = recorded_path(suite, case["id"])
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(out, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    return out


def summary(rows: list[dict]) -> dict:
    """Per suite: the mean of each metric and the share of cases meeting all their criteria."""
    out: dict[str, dict] = {}
    for suite in SUITES:
        mine = [r for r in rows if r["suite"] == suite and "metrics" in r]
        if not mine:
            continue
        keys = dict.fromkeys(k for r in mine for k in r["metrics"])
        out[suite] = {k: round(mean(r["metrics"][k] for r in mine if k in r["metrics"]), 3)
                      for k in keys}  # fmt: skip
        out[suite]["criteria_met"] = round(mean(not r["failed"] for r in mine), 3)
    return out


def judge_stats(rows: list[dict]) -> dict:
    """How often the two judges agree, and their mean gap on the drafts (out of 15)."""
    agree = [r["metrics"]["judges_agree"] for r in rows if "judges_agree" in r.get("metrics", {})]
    drafts = [r["details"] for r in rows if r["suite"] == "drafts" and "details" in r]
    gaps = [abs(d["primary"]["total"] - d["second"]["total"]) for d in drafts]
    return {
        "judges": list(JUDGES),
        "agreement": round(mean(agree), 3) if agree else None,
        "cases": len(agree),
        "draft_total_gap": round(mean(gaps), 2) if gaps else None,
        "primary_minus_second": round(mean(d["primary"]["total"] - d["second"]["total"]
                                           for d in drafts), 2) if drafts else None,
    }  # fmt: skip


def report(run: dict, before: dict | None) -> str:
    lines = [
        START,
        "## Regression suite (ticket 23)",
        "",
        f"Recorded live on {run['run_on']} with `uv run --group eval python -m eval.live` "
        f"(cost ${run['cost_usd']:.2f}). Every case runs through the app's own code; the "
        "normal test run (`uv run pytest`, `tests/test_evals.py`) replays these recordings on "
        "every change and fails when a score falls below its baseline. Judges: "
        f"`{JUDGES[0]}` (the Evaluator) and `{JUDGES[1]}` (another provider), same rubric.",
        "",
        "| Suite | What it checks | Cases | Criteria met | Scores (mean) |",
        "|---|---|---|---|---|",
    ]
    for suite, s in run["summary"].items():
        n = sum(r["suite"] == suite for r in run["cases"])
        scores = ", ".join(f"{k} {v:.2f}" for k, v in s.items() if k != "criteria_met")
        lines.append(f"| {suite} | {ABOUT[suite]} | {n} | {s['criteria_met']:.0%} | {scores} |")
    j = run["judges"]
    if j["agreement"] is not None:
        line = (f"**Judge agreement:** {j['agreement']:.0%} of {j['cases']} judged cases "
                "(answers within 1 point of 5; drafts within 2 points of 15 with the same "
                "recommendation).")  # fmt: skip
        if j["draft_total_gap"] is not None:
            line += (f" Drafts: mean gap {j['draft_total_gap']} points of 15; `{JUDGES[0]}` "
                     f"minus `{JUDGES[1]}`: {j['primary_minus_second']:+} points.")  # fmt: skip
        lines += ["", line]
    if before:
        lines += ["", "### Before and after", "",
                  f"Before: the run of {before['run_on']}. After: this run.", "",
                  "| Suite | Metric | Before | After |", "|---|---|---|---|"]  # fmt: skip
        for suite, s in run["summary"].items():
            for k, v in s.items():
                old = before["summary"].get(suite, {}).get(k)
                if old is not None and abs(old - v) > 1e-9:
                    lines.append(f"| {suite} | {k} | {old:.2f} | {v:.2f} |")
    failed = [r for r in run["cases"] if r.get("failed") or r.get("error")]
    if failed:
        lines += ["", "### Cases below their success criteria", ""]
        for r in failed:
            lines.append(f"- `{r['suite']}/{r['case']}`: "
                         + (r.get("error") or "; ".join(r["failed"])))  # fmt: skip
    regressed = [r for r in run["cases"] if r.get("regressed")]
    if regressed:  # lower than the recording it replaced: check before a release
        lines += ["", "### Lower than the previous live run", ""]
        lines += [f"- `{r['suite']}/{r['case']}`: " + "; ".join(r["regressed"]) for r in regressed]
    if FINDINGS.exists():  # written by hand: what the results mean and what we changed
        lines += ["", FINDINGS.read_text(encoding="utf-8").strip()]
    return "\n".join([*lines, END]) + "\n"


def write_report(section: str) -> None:
    text = REPORT.read_text(encoding="utf-8") if REPORT.exists() else "# AI evaluation report\n"
    if START in text and END in text:
        head, rest = text.split(START, 1)
        text = head + section + rest.split(END, 1)[1].lstrip("\n")
    else:
        text = text.rstrip("\n") + "\n\n" + section
    REPORT.write_text(text, encoding="utf-8")


async def main(argv: list[str]) -> None:
    if "--report-only" in argv:  # rewrite the report from the results file, no model calls
        results = json.loads(RESULTS.read_text(encoding="utf-8"))
        run = results["regression"]
        run["summary"], run["judges"] = summary(run["cases"]), judge_stats(run["cases"])
        RESULTS.write_text(json.dumps(results, indent=2, ensure_ascii=False) + "\n",
                           encoding="utf-8")  # fmt: skip
        write_report(report(run, run.get("before")))
        return
    if not get_settings().llm_available:
        sys.exit("OPENROUTER_API_KEY is needed for the live evals.")
    only = [a for a in argv if not a.startswith("--") and a in SUITES]
    case_id = argv[argv.index("--case") + 1] if "--case" in argv else None
    tmp = Path(tempfile.mkdtemp(prefix="eval-db-"))
    url = database.resolve_database_url(tmp)
    await database.init_db(url)
    await runtime.init_runtime(url)
    results = json.loads(RESULTS.read_text(encoding="utf-8")) if RESULTS.exists() else {}
    previous = results.get("regression")
    baseline = {(r["suite"], r["case"]): r["metrics"]
                for r in (previous or {}).get("cases", []) if "metrics" in r}  # fmt: skip
    rows = [r for r in (previous or {}).get("cases", [])
            if (only and r["suite"] not in only) or case_id]  # kept from the last run  # fmt: skip
    # a full run keeps only the embeddings it used; a partial run adds to the stored ones
    vectors = {} if not only and not case_id else load_vectors()
    try:
        for suite in only or SUITES:
            for case in cases(suite):
                if case_id and case["id"] != case_id:
                    continue
                rows = [r for r in rows if not (r["suite"] == suite and r["case"] == case["id"])]
                try:
                    out = await record(suite, case, vectors)
                except Exception as exc:  # noqa: BLE001 - one broken case must not stop the run
                    rows.append({"suite": suite, "case": case["id"], "error": repr(exc)[:300]})
                    print(f"{suite}/{case['id']}: ERROR {exc!r}", flush=True)
                    continue
                failed = failed_criteria(case, out["metrics"])
                regressed = regressions(out["metrics"], baseline.get((suite, case["id"]), {}))
                rows.append({"suite": suite, "case": case["id"], "metrics": out["metrics"],
                             "failed": failed, "regressed": regressed,
                             "details": out["details"], "cost_usd": out["cost_usd"]})  # fmt: skip
                print(f"{suite}/{case['id']}: {out['metrics']} {failed or ''}", flush=True)
    finally:
        await runtime.close_runtime()
        await database.close_db()
        if database._server is not None:
            database._server.cleanup()
            database._server = None
        shutil.rmtree(tmp, ignore_errors=True)
    VECTORS.write_text(json.dumps(vectors, indent=0, sort_keys=True) + "\n", encoding="utf-8")
    rows.sort(key=lambda r: (SUITES.index(r["suite"]), r["case"]))
    run = {
        "run_on": date.today().isoformat(),
        "cost_usd": round(sum(r.get("cost_usd", 0) for r in rows), 4),
        "cases": rows,
        "summary": summary(rows),
        "judges": judge_stats(rows),
    }
    if "--previous-is-before" in argv and previous:  # after an improvement: compare with it
        run["before"] = {k: previous[k] for k in ("run_on", "summary", "judges")}
    elif previous and previous.get("before"):
        run["before"] = previous["before"]
    results["regression"] = run
    RESULTS.write_text(json.dumps(results, indent=2, ensure_ascii=False, default=str) + "\n",
                       encoding="utf-8")  # fmt: skip
    write_report(report(run, run.get("before")))
    print("wrote", RESULTS.name, "and", REPORT.name)


if __name__ == "__main__":
    loop = selectors.SelectSelector
    asyncio.run(main(sys.argv[1:]),
                loop_factory=lambda: asyncio.SelectorEventLoop(loop()))  # fmt: skip
