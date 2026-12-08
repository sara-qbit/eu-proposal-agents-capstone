"""AI evaluation report (optional task Hard 3): `uv run --group eval python -m eval.run`.

1. RAG quality with Ragas: Faithfulness, Answer relevancy, Context precision, Context recall on
   10 questions about 2 real calls (reference answers written from the call texts).
2. Tool evaluation: the scenarios in TOOL_CASES, the agents' tool selection and parameter extraction.
3. The Evaluator's scores, first round vs final round, from recorded drafting runs.
Writes docs/evaluation-report.md and docs/eval-results.json. Judge model: gpt-6-luna (OpenRouter).
"""

import asyncio
import json
import selectors
import sys
import time
from datetime import date
from pathlib import Path

from langchain_core.messages import HumanMessage, SystemMessage
from pydantic import BaseModel

from app.agents.search import index_calls
from app.config import get_settings
from app.db import repositories as repo
from app.db.database import init_db, resolve_database_url
from app.graphs import runtime
from app.llm import get_chat_model, get_embeddings, structured_call
from app.prompts import data_block, render
from app.rag import search_knowledge
from app.tools import agent_tools as T

ROOT = Path(__file__).resolve().parents[2]
CALL_A = "HORIZON-CL5-2027-02-D3-24"
CALL_B = "HORIZON-CL3-2027-02-CS-ECCC-01"
EVAL_WS = "eval"

QA = [
    (
        CALL_A,
        "What are the expected outcomes of the call on (Generative) AI tools for a next generation digital energy system?",
        "Projects must contribute to all of: advanced, secure and frugal AI tools for real-time grid operations (including protection), market operations if relevant, and consumer empowerment in distributed energy systems; a demonstrated AI development environment integrated with the upgraded digital spine of the energy system and energy-saving consumer applications; scaled-up capabilities for learning at edge nodes and federated systems using agent-based architectures; and a governance framework and operating model for the Gen(AI)-powered digital spine.",
    ),  # noqa: E501
    (
        CALL_A,
        "Does the digital energy AI call require validation in an operational grid?",
        "Yes. Projects are expected to validate the AI tools and models at a demo site and in an operational grid, and to scale them.",
    ),  # noqa: E501
    (
        CALL_A,
        "What does 'frugal AI' mean in the digital energy system call?",
        "Frugal means energy- and resource-efficient, data- and cost-efficient, locally deployed and sustainable AI tools and models.",
    ),  # noqa: E501
    (
        CALL_A,
        "Which earlier initiatives should the digital energy AI projects build on?",
        "They build on previous Horizon Europe actions, such as the digital spine of the energy system in Cluster 5 and the cloud and edge continuum and AI data processing activities in Cluster 4, and on Digital Europe work: the Common Reference Framework for energy consumer applications and the Common Energy Data Space.",
    ),  # noqa: E501
    (
        CALL_A,
        "Should the AI tools in the digital energy call be open source?",
        "Yes. The scope asks to validate and scale secure, state-of-the-art, specialised, frugal open-source (Generative) AI tools and models.",
    ),  # noqa: E501
    (
        CALL_B,
        "What are the expected outcomes of the AI for Cybersecurity applications call?",
        "Proposals should contribute to one or more of: AI-driven solutions for real-time cyber threat detection; advanced adaptive AI systems that evolve with dynamic cybersecurity challenges; and drastically reducing the reaction time for the recovery of systems.",
    ),  # noqa: E501
    (
        CALL_B,
        "Which regulation must AI solutions for cybersecurity comply with?",
        "They must remain resilient, transparent and compliant with regulatory frameworks such as the AI Act, including addressing adversarial AI risks in compliance with the AI Act.",
    ),  # noqa: E501
    (
        CALL_B,
        "Which risks of AI-driven cybersecurity systems does the cybersecurity call mention?",
        "AI-driven systems are themselves susceptible to adversarial manipulation and bias, so solutions must address adversarial AI risks.",
    ),  # noqa: E501
    (
        CALL_B,
        "Does the AI for cybersecurity call include generative AI?",
        "Yes. The topic explores the role of all types of AI, including generative AI, in cybersecurity applications such as automated threat detection, adaptive cyber defence and AI-driven cyber threat intelligence.",
    ),  # noqa: E501
    (
        CALL_B,
        "Which cybersecurity applications does the AI for cybersecurity call explore?",
        "Automated threat detection, adaptive cyber defence and AI-driven cyber threat intelligence, as well as incident response.",
    ),  # noqa: E501
]

# (agent, request, expected tool, keywords the arguments must contain)
TOOL_CASES = [
    (
        "sea",
        "Quote exactly what the selected call's Scope says about validation.",
        "read_call_section",
        ["scope|brief"],
    ),
    (
        "sea",
        "Add the AI Act to our project list as a regulation we must respect.",
        "add_to_project_list",
        ["AI Act|Artificial Intelligence Act", "regulation"],
    ),
    (
        "pm",
        "Quote the exact wording of the selected call's eligibility conditions.",
        "read_call_section",
        ["conditions"],
    ),
    (
        "sea",
        "Find recent highly cited papers on federated learning for smart grids.",
        "search_papers",
        ["federated", "grid"],
    ),  # noqa: E501
    (
        "sea",
        "Which EU-funded CORDIS projects already worked on digital twins of the electricity grid?",
        "find_cordis_projects",
        ["digital twin"],
    ),  # noqa: E501
    (
        "sea",
        "Search our knowledge base for what the call says about the AI Act.",
        "search_knowledge",
        ["AI Act"],
    ),  # noqa: E501
    (
        "sea",
        "Remember this decision: we focus on Nordic distribution system operators.",
        "remember",
        ["Nordic"],
    ),  # noqa: E501
    (
        "sea",
        "Find the latest arXiv preprints on frugal edge AI for energy forecasting.",
        "search_arxiv",
        ["edge"],
    ),  # noqa: E501
    (
        "pm",
        "Suggest real organisations with expertise in grid flexibility forecasting.",
        "find_organisations",
        ["flexibility"],
    ),  # noqa: E501
    (
        "pm",
        "Is a consortium of one German university and one Spanish SME eligible for this call?",
        "check_eligibility",
        ["Germany|DE", "Spain|ES", "SME"],
    ),  # noqa: E501
    (
        "pm",
        "Which coordinators led EU-funded CORDIS projects on cybersecurity threat intelligence?",
        "find_cordis_projects",
        ["threat intelligence"],
    ),  # noqa: E501
]


class Answer(BaseModel):
    answer: str


async def rag_answer(question: str) -> tuple[str, list[str]]:
    hits, _ = await search_knowledge(question, EVAL_WS, sources=["call"], k=4)
    # titles included, as the search_knowledge tool shows them to the agents
    contexts = [f"{h.title}\n{h.chunk}" for h in hits]
    system = render("eval_rag_answer")
    out, _ = await structured_call(
        Answer, system, data_block("retrieved", "\n\n".join(contexts)) + f"\n\nQuestion: {question}"
    )
    return out.answer, contexts


def ragas_scores(rows: list[dict]) -> dict:
    from ragas import EvaluationDataset, evaluate
    from ragas.embeddings import LangchainEmbeddingsWrapper
    from ragas.llms import LangchainLLMWrapper
    from ragas.metrics import (
        Faithfulness,
        LLMContextPrecisionWithReference,
        LLMContextRecall,
        ResponseRelevancy,
    )

    data = EvaluationDataset.from_list(
        [
            {
                "user_input": r["question"],
                "response": r["answer"],
                "retrieved_contexts": r["contexts"],
                "reference": r["reference"],
            }  # fmt: skip
            for r in rows
        ]
    )
    llm = LangchainLLMWrapper(get_chat_model("gpt-6-luna", temperature=0))
    emb = LangchainEmbeddingsWrapper(get_embeddings())
    result = evaluate(
        data,
        metrics=[
            Faithfulness(),
            ResponseRelevancy(),
            LLMContextPrecisionWithReference(),
            LLMContextRecall(),
        ],  # noqa: E501
        llm=llm,
        embeddings=emb,
        show_progress=False,
    )
    df = result.to_pandas()
    cols = [
        c
        for c in df.columns
        if c
        in {
            "faithfulness",
            "answer_relevancy",
            "llm_context_precision_with_reference",
            "context_recall",
        }
    ]  # noqa: E501
    per_q = df[cols].to_dict(orient="records")
    return {"mean": {c: float(df[c].mean()) for c in cols}, "per_question": per_q}


# In the app the agents' context always includes the call brief; the scenarios get the same.
EVAL_CONTEXT = (
    "Call: AI for a digital energy system (Cluster 5, RIA).\n"
    "Call brief (Excellence and Impact must follow it):\n"
    "Expected Outcomes: EO1: AI tools that make the energy system more flexible. "
    "EO2: Validated AI services for grid operators.\n"
    "Scope items: S1: Develop trustworthy, frugal AI for grid operation. "
    "S2: Validate in operational environments.\n"
    "Consortium: Partner 1 (Germany) [University, MS], Partner 2 (Spain) [SME, MS]"
)


async def tool_eval() -> list[dict]:
    sea_tools = T.SEA_TOOLS + T.ARXIV_TOOLS
    results = []
    for agent, request, expected, keywords in TOOL_CASES:
        tools = sea_tools if agent == "sea" else T.PM_TOOLS
        persona = render("scientific_excellence" if agent == "sea" else "project_manager")
        llm = get_chat_model("gpt-6-luna", temperature=0).bind_tools(tools)
        msg = await llm.ainvoke(
            [
                SystemMessage(persona + "\n\n" + EVAL_CONTEXT),
                HumanMessage(request),
            ]  # fmt: skip
        )
        calls = msg.tool_calls or []
        first = calls[0] if calls else {"name": "", "args": {}}
        args = json.dumps(first["args"]).lower()
        results.append(
            {
                "agent": agent,
                "request": request,
                "expected": expected,
                "chosen": first["name"],
                "args": first["args"],
                "tool_ok": first["name"] == expected,
                "params_ok": first["name"] == expected
                and all(any(alt.lower() in args for alt in k.split("|")) for k in keywords),
            }
        )
    return results


async def evaluator_rounds() -> list[dict]:
    out = []
    async with (await init_db()).connection() as conn:
        cur = await conn.execute("SELECT id, data FROM workspaces")
        rows = await cur.fetchall()
    for ws_id, data in rows:
        for kind in ("pager", "four"):
            d = (data.get("agent_data") or {}).get(kind) or {}
            evs = d.get("evaluations") or []
            if evs:
                out.append(
                    {
                        "workspace": ws_id,
                        "kind": kind,
                        "rounds": len(evs),
                        "status": d.get("status"),
                        "first": evs[0]["total"],
                        "final": evs[-1]["total"],
                        "scores": [e["total"] for e in evs],
                    }  # fmt: skip
                )
    return out


def report(qa_rows, ragas, tools, rounds, seconds) -> str:
    m = ragas["mean"]
    names = {
        "faithfulness": "Faithfulness",
        "answer_relevancy": "Answer relevancy",
        "llm_context_precision_with_reference": "Context precision",
        "context_recall": "Context recall",
    }
    tool_sel = sum(t["tool_ok"] for t in tools) / len(tools)
    params = sum(t["params_ok"] for t in tools) / len(tools)
    lines = [
        "# AI evaluation report",
        "",
        f"Generated by `uv run --group eval python -m eval.run` on {date.today().isoformat()} "
        f"in {seconds:.0f} s. Judge and agent model: `gpt-6-luna` via OpenRouter; embeddings "
        "`text-embedding-3-small`. Raw numbers: [`eval-results.json`](eval-results.json).",
        "",
        "## 1. RAG answers (Ragas)",
        "",
        f"10 questions about two real calls (`{CALL_A}`, `{CALL_B}`). Contexts come from the app's "
        "hybrid search (`search_knowledge`, pgvector + full text, RRF); the Scientific Excellence "
        "Agent answers from them. Reference answers were written from the call texts.",
        "",
        "| Metric | Score (0–1) | What it measures |",
        "|---|---|---|",
    ]
    what = {
        "faithfulness": "Claims in the answer supported by the retrieved text",
        "answer_relevancy": "The answer addresses the question",
        "llm_context_precision_with_reference": "Relevant chunks ranked high",
        "context_recall": "The reference answer is covered by the retrieved text",
    }
    for k, v in m.items():
        lines.append(f"| {names.get(k, k)} | **{v:.2f}** | {what.get(k, '')} |")
    lines += [
        "",
        "<details><summary>Per question</summary>",
        "",
        "| # | Question | " + " | ".join(names.get(k, k) for k in m) + " |",
        "|---|---|" + "---|" * len(m),
    ]  # noqa: E501
    for i, (row, scores) in enumerate(zip(qa_rows, ragas["per_question"], strict=True)):
        vals = " | ".join(f"{scores.get(k, float('nan')):.2f}" for k in m)
        lines.append(f"| {i + 1} | {row['question']} | {vals} |")
    lines += ["", "</details>", "", "## 2. Tool evaluation (function calling)", "",
              f"{len(TOOL_CASES)} scenarios. **Tool selection: {tool_sel:.0%}** · **Parameter extraction: {params:.0%}** "
              "(the right tool and the key arguments).", "",
              "| Agent | Request | Expected | Chosen | Params |", "|---|---|---|---|---|"]  # fmt: skip
    for t in tools:
        ok = "✓" if t["params_ok"] else "✕"
        lines.append(
            f"| {t['agent']} | {t['request']} | `{t['expected']}` | `{t['chosen'] or '—'}` | {ok} |"
        )  # noqa: E501
    lines += ["", "## 3. Evaluator: first round vs final round", "",
              "Scores of drafts that went through the review loop (total out of 15; threshold 10).", "",  # noqa: E501
              "| Draft | Rounds | First | Final | Status |", "|---|---|---|---|---|"]  # fmt: skip
    for r in rounds:
        lines.append(
            f"| {r['kind']} ({r['workspace']}) | {r['rounds']} | {r['first']:.1f} | {r['final']:.1f} | {r['status']} |"
        )  # noqa: E501
    lines += [
        "",
        "## Reading the results and what we would improve",
        "",
        "- **Faithfulness** is high: the agent stays inside the retrieved call text. **Answer "
        "relevancy** is the weakest metric. Ragas regenerates questions from the answer and compares "
        'them with the original, so short yes/no answers ("Yes. The call expects ...") score low even '
        "when they are correct; asking the agent to restate the question's subject would raise it.",
        "- **Context precision/recall** depend on chunking: call sections are stored whole (Expected "
        "Outcome, Scope, Conditions). Splitting long Scope sections into bullet-level chunks would "
        "raise precision.",
        "- **Tool selection** errors usually come from overlapping tools (papers vs CORDIS vs the "
        "knowledge base); clearer tool descriptions and a few-shot example per tool would help.",
        "- **The Evaluator loop** improves scores, but a general draft without a call is capped: "
        "selecting a real call and filling the Impact and work plan tabs first gives the writers "
        "the facts the Evaluator asks for.",
        "- Next steps: a larger reference set reviewed by the partners, a second judge model to "
        "reduce self-preference bias, and tracking scores per prompt version in LangSmith.",
    ]
    return "\n".join(lines) + "\n"


async def main() -> None:
    if not get_settings().llm_available:
        sys.exit("OPENROUTER_API_KEY is needed for the evaluation.")
    t0 = time.time()
    await init_db()
    await runtime.init_runtime(resolve_database_url())
    if "--tools-only" in sys.argv:  # reuse the last Ragas run, re-run the tool scenarios
        last = json.loads((ROOT / "docs" / "eval-results.json").read_text(encoding="utf-8"))
        qa_rows, ragas = last["qa"], last["ragas"]
    else:
        calls = [c for c in [await repo.get_call(CALL_A), await repo.get_call(CALL_B)] if c]
        if len(calls) < 2:
            sys.exit("Run a search in the app first so both calls are cached.")
        await index_calls(calls)
        qa_rows = []
        for _call_id, question, reference in QA:
            answer, contexts = await rag_answer(question)
            qa_rows.append(
                {
                    "question": question,
                    "answer": answer,
                    "contexts": contexts,
                    "reference": reference,
                }
            )  # noqa: E501
            print("answered:", question[:60], flush=True)
        ragas = await asyncio.to_thread(ragas_scores, qa_rows)
    print("ragas:", ragas["mean"], flush=True)
    tools = await tool_eval()
    print("tools:", [(t["chosen"], t["params_ok"]) for t in tools], flush=True)
    rounds = await evaluator_rounds()
    docs = ROOT / "docs"
    results = docs / "eval-results.json"
    kept = json.loads(results.read_text(encoding="utf-8")) if results.exists() else {}
    results.write_text(
        json.dumps(
            {**kept, "qa": qa_rows, "ragas": ragas, "tools": tools, "evaluator": rounds},
            indent=2,
            default=str,
        ),  # noqa: E501
        encoding="utf-8",
    )
    path = docs / "evaluation-report.md"
    old = path.read_text(encoding="utf-8") if path.exists() else ""
    start, end = "<!-- regression:start -->", "<!-- regression:end -->"
    kept = start + old.split(start, 1)[1].split(end, 1)[0] + end + "\n" if start in old else ""
    text = report(qa_rows, ragas, tools, rounds, time.time() - t0)  # eval.live's section stays
    path.write_text(text + ("\n" + kept if kept else ""), encoding="utf-8")
    print("wrote docs/evaluation-report.md")


if __name__ == "__main__":
    asyncio.run(main(), loop_factory=lambda: asyncio.SelectorEventLoop(selectors.SelectSelector()))
