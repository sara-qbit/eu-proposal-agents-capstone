"""FastAPI app: Workspace, Search and Eligibility endpoints (v0.1)."""

import asyncio
import logging
import os
from contextlib import asynccontextmanager
from typing import Any

import psycopg
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from pydantic import BaseModel

from app import model_checks
from app.agents import actions as agent_actions
from app.agents import project_list as plist
from app.agents.call_brief import get_call_brief
from app.agents.call_rules import resolve_target
from app.agents.eligibility import EligibilityResult, evaluate
from app.agents.planner import PlannerOutput, plan
from app.agents.project_list import ProjectItem
from app.agents.search import SearchResponse, run_search
from app.config import DEFAULT_MODEL, MODELS, get_settings
from app.db import repositories as repo
from app.db.database import close_db, init_db, resolve_database_url
from app.domain.agent_data import IMPACT_REPAIRED, repair_impact_plan, validate_patch
from app.domain.calls import Call
from app.domain.limits import (
    KEYS_MAX,
    RESUME_MAX,
    check_json_size,
    check_workspace_text,
)
from app.domain.rules_table import EXAMPLE_CALLS, GENERAL
from app.domain.workspace import Workspace, active_call, switch_call
from app.errors import AppError, UserInputError
from app.graphs import runtime
from app.llm import Usage, track_fallbacks
from app.tools.agent_tools import memories_for

log = logging.getLogger(__name__)


def configure_tracing() -> None:
    """LangSmith tracing (optional task Hard 2) when a key is configured."""
    s = get_settings()
    if s.langsmith_api_key and s.langsmith_tracing:
        os.environ.setdefault("LANGSMITH_TRACING", "true")
        os.environ.setdefault("LANGSMITH_API_KEY", s.langsmith_api_key)
        os.environ.setdefault("LANGSMITH_PROJECT", s.langsmith_project)
        if s.langsmith_endpoint:
            os.environ.setdefault("LANGSMITH_ENDPOINT", s.langsmith_endpoint)
        if s.langsmith_workspace_id:
            os.environ.setdefault("LANGSMITH_WORKSPACE_ID", s.langsmith_workspace_id)


@asynccontextmanager
async def lifespan(_app: FastAPI):
    configure_tracing()
    await init_db()
    await runtime.init_runtime(resolve_database_url())
    # in the background: it never delays or stops the start (results in /api/health)
    checks = asyncio.create_task(model_checks.keep_checking())
    yield
    checks.cancel()
    await runtime.close_runtime()
    await close_db()


app = FastAPI(title="EU Proposal Funding Agents Supporters", lifespan=lifespan)
app.add_middleware(
    CORSMiddleware,
    allow_origins=get_settings().cors_origins,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.exception_handler(AppError)
async def app_error_handler(_request: Request, exc: AppError) -> JSONResponse:
    body: dict[str, Any] = {"error": exc.code, "message": exc.user_message}
    if isinstance(exc, UserInputError) and exc.field:
        body["field"] = exc.field
    if exc.detail:
        log.warning("%s: %s", exc.code, exc.detail)
    return JSONResponse(status_code=exc.status_code, content=body)


# --- meta -------------------------------------------------------------------------------


@app.get("/api/health")
async def health() -> JSONResponse:
    """Database, LLM provider and model-check status. 503 only when the database is down."""
    database: dict[str, Any] = {"ok": True}
    try:
        await repo.ping()
    except (psycopg.Error, RuntimeError) as exc:  # pool closed/not opened: RuntimeError
        log.warning("Health: database check failed: %s", exc)
        database = {"ok": False, "message": "The database is not reachable."}
    report = model_checks.latest_report()
    settings = get_settings()
    body = {
        "ok": database["ok"],
        "database": database,
        "llm": {
            "configured": settings.llm_available,
            # OpenRouter's model list could be read at the last check (None: not run yet)
            "reachable": None if not report.checked_at else report.status != "unchecked",
            "fallback_models": settings.fallback_models,
        },
        "models": report.model_dump(),
    }
    return JSONResponse(status_code=200 if database["ok"] else 503, content=body)


@app.get("/api/models")
async def models() -> dict:
    return {
        "default": DEFAULT_MODEL,
        "models": [{"key": m.key, "label": m.label} for m in MODELS.values() if m.selectable],
        "llm_available": get_settings().llm_available,
    }


# --- workspaces -------------------------------------------------------------------------


async def load_workspace(workspace_id: str) -> Workspace:
    ws = await repo.get_workspace(workspace_id)
    if ws is None:
        raise UserInputError("This workspace does not exist. A new one was created.", field="ws")
    if repair_impact_plan(ws.agent_data):  # an old broken Impact table would block every save
        await repo.save_workspace(ws)
    return ws


@app.post("/api/workspaces")
async def create_workspace() -> Workspace:
    return await repo.create_workspace()


@app.get("/api/workspaces/{workspace_id}")
async def get_workspace(workspace_id: str) -> Workspace:
    return await load_workspace(workspace_id)


@app.patch("/api/workspaces/{workspace_id}")
async def patch_workspace(workspace_id: str, patch: dict[str, Any]) -> Workspace:
    ws = await load_workspace(workspace_id)
    new_target = patch.get("target")
    if isinstance(new_target, str) and new_target and new_target != active_call(ws):
        switch_call(ws, new_target)  # each call keeps its own agent results (stale-call fix)
        patch = {k: v for k, v in patch.items() if k != "key_answers"}
    data = ws.model_dump()
    for key, value in patch.items():
        if key in ("id", "agent_data"):
            continue
        if key not in data:
            raise UserInputError(f"Unknown field '{key}'.", field=key)
        data[key] = value
    try:
        updated = Workspace.model_validate(data)
    except ValueError as exc:
        raise UserInputError("Some values are not valid.", detail=str(exc)) from exc
    check_workspace_text(updated, set(patch))
    await repo.save_workspace(updated)
    if {"projects", "pubs", "target"} & patch.keys():
        await plist.reindex(updated)  # the knowledge base follows the consortium's own work
    return updated


# --- search -----------------------------------------------------------------------------


class ActionRequest(BaseModel):
    model: str | None = None


@app.post("/api/workspaces/{workspace_id}/search")
async def search(workspace_id: str, body: ActionRequest) -> SearchResponse:
    ws = await load_workspace(workspace_id)
    with track_fallbacks() as fallbacks:
        result = await run_search(ws, body.model)
    ws.agent_data["last_search"] = [
        {"id": c.call.id, "title": c.call.title, "programme": c.call.programme}
        for c in result.cards
    ]
    await repo.save_workspace(ws)
    if result.usage.input_tokens:
        await _log_usage(ws.id, "search", fallbacks.answered_by(body.model), result.usage)
    return result


async def _log_usage(workspace_id: str, action: str, model: str | None, usage: Usage) -> None:
    await repo.log_usage(
        workspace_id,
        action,
        model or DEFAULT_MODEL,
        usage.input_tokens,
        usage.output_tokens,
        usage.cost_usd,
    )


# --- eligibility ------------------------------------------------------------------------


class TargetOption(BaseModel):
    id: str
    label: str


class EligibilityResponse(BaseModel):
    target_id: str
    title: str
    meta: str
    conditions: list[str]
    call: Call | None
    result: EligibilityResult
    usage: Usage
    model_notice: str = ""  # the fallback model read the call's conditions


@app.get("/api/workspaces/{workspace_id}/targets")
async def targets(workspace_id: str) -> list[TargetOption]:
    ws = await load_workspace(workspace_id)
    options = [
        TargetOption(id=k, label=f"General rules · {k.removeprefix('gen-')}") for k in GENERAL
    ]
    seen = set(GENERAL)
    for item in ws.agent_data.get("last_search", []):
        if item["id"] not in seen:
            options.append(TargetOption(id=item["id"], label=item["title"]))
            seen.add(item["id"])
    if ws.target not in seen:
        call = await repo.get_call(ws.target) or next(
            (c for c in EXAMPLE_CALLS if c.id == ws.target), None
        )
        if call:
            options.append(TargetOption(id=call.id, label=call.title))
    return options


@app.get("/api/workspaces/{workspace_id}/eligibility")
async def eligibility(workspace_id: str, model: str | None = None) -> EligibilityResponse:
    ws = await load_workspace(workspace_id)
    with track_fallbacks() as fallbacks:
        target, usage = await resolve_target(ws.target, model)
    if usage.input_tokens:
        await _log_usage(ws.id, "eligibility_rules", fallbacks.answered_by(model), usage)
    return EligibilityResponse(
        target_id=target.id,
        title=target.title,
        meta=target.meta,
        conditions=target.rules.text,
        call=target.call,
        result=evaluate(target.rules, ws.partners),
        usage=usage,
        model_notice=fallbacks.notice,
    )


@app.get("/api/workspaces/{workspace_id}/usage")
async def usage(workspace_id: str) -> dict:
    return await repo.usage_summary(workspace_id)


# --- planner (rule-based, rerun on every change) ---------------------------------------


@app.get("/api/workspaces/{workspace_id}/planner")
async def planner(workspace_id: str) -> PlannerOutput:
    ws = await load_workspace(workspace_id)
    call = None
    if ws.target not in GENERAL:
        call = await repo.get_call(ws.target) or next(
            (c for c in EXAMPLE_CALLS if c.id == ws.target), None
        )
    return plan(ws, call)


# --- agent Actions (SSE) ---------------------------------------------------------------


class AgentActionRequest(BaseModel):
    model: str | None = None
    message: str = ""
    focus: str = ""
    keys: list[str] = []


async def _sse(gen):
    import json

    async for event in agent_actions.safe_stream(gen):
        yield {"event": event.get("type", "message"), "data": json.dumps(event, default=str)}


@app.post("/api/workspaces/{workspace_id}/actions/{action}")
async def run_agent_action(workspace_id: str, action: str, body: AgentActionRequest):
    from sse_starlette.sse import EventSourceResponse

    ws = await load_workspace(workspace_id)
    check_json_size(body.keys, "The list of key questions", KEYS_MAX, "keys")
    params = {"message": body.message, "focus": body.focus, "keys": body.keys}
    return EventSourceResponse(_sse(agent_actions.run_action(ws, action, body.model, params)))


class ResumeRequest(BaseModel):
    value: dict


@app.post("/api/workspaces/{workspace_id}/runs/{thread_id}/resume")
async def resume_agent_action(workspace_id: str, thread_id: str, body: ResumeRequest):
    from sse_starlette.sse import EventSourceResponse

    check_json_size(body.value, "Your answer", RESUME_MAX, "value")
    ws = await load_workspace(workspace_id)
    return EventSourceResponse(_sse(agent_actions.resume_action(ws, thread_id, body.value)))


@app.get("/api/workspaces/{workspace_id}/chat/{agent}")
async def get_chat(workspace_id: str, agent: str) -> list[dict]:
    if agent not in ("sea", "pm"):
        raise UserInputError("Unknown agent.", field="agent")
    ws = await load_workspace(workspace_id)
    return await agent_actions.chat_history(ws, agent)


@app.get("/api/workspaces/{workspace_id}/agent-data")
async def agent_data(workspace_id: str) -> dict:
    ws = await load_workspace(workspace_id)
    return agent_actions.public_agent_data(ws)


@app.patch("/api/workspaces/{workspace_id}/agent-data")
async def patch_agent_data(workspace_id: str, patch: dict[str, Any]) -> dict:
    """User edits of agent results (e.g. the chosen idea), limited to known keys."""
    ws = await load_workspace(workspace_id)
    validate_patch(patch, ws.agent_data)  # every key is checked first: a refused edit saves nothing
    ws.agent_data.update(patch)
    if "impact_plan" in patch:
        ws.agent_data.pop(IMPACT_REPAIRED, None)
    await repo.save_workspace(ws)
    return agent_actions.public_agent_data(ws)


# --- v1.5: call brief and 📚 Project list -------------------------------------------------


@app.get("/api/workspaces/{workspace_id}/call-brief")
async def call_brief(workspace_id: str, model: str | None = None) -> dict:
    """What the selected call asks for (numbered Expected Outcomes and Scope items, required
    activities, linked projects and initiatives, regulations). Extracted once and cached."""
    ws = await load_workspace(workspace_id)
    with track_fallbacks() as fallbacks:
        target, _ = await resolve_target(ws.target, model)
        if target.call is None:
            return {"call_id": "", "brief": None, "model_notice": ""}
        brief, usage = await get_call_brief(target.call, model)
    if usage.input_tokens:
        await _log_usage(ws.id, "call_brief", fallbacks.answered_by(model), usage)
    return {
        "call_id": target.call.id,
        "brief": brief.model_dump(),
        "model_notice": fallbacks.notice,  # the fallback model read the call
    }


@app.get("/api/workspaces/{workspace_id}/project-list")
async def get_project_list(workspace_id: str) -> list[ProjectItem]:
    ws = await load_workspace(workspace_id)
    return await plist.list_items(ws.id, ws.target)


@app.post("/api/workspaces/{workspace_id}/project-list")
async def add_project_item(workspace_id: str, item: ProjectItem) -> list[ProjectItem]:
    ws = await load_workspace(workspace_id)
    await plist.add_item(ws.id, ws.target, item.model_copy(update={"id": "", "added_by": "user"}))
    await plist.reindex(ws)
    return await plist.list_items(ws.id, ws.target)


@app.delete("/api/workspaces/{workspace_id}/project-list/{item_id}")
async def delete_project_item(workspace_id: str, item_id: str) -> list[ProjectItem]:
    ws = await load_workspace(workspace_id)
    await plist.delete_item(ws.id, ws.target, item_id)
    await plist.reindex(ws)
    return await plist.list_items(ws.id, ws.target)


# --- long-term memory -------------------------------------------------------------------


@app.get("/api/workspaces/{workspace_id}/memories")
async def list_memories(workspace_id: str) -> list[dict]:
    await load_workspace(workspace_id)
    return await memories_for(workspace_id, (await load_workspace(workspace_id)).target)


@app.delete("/api/workspaces/{workspace_id}/memories/{memory_id}")
async def delete_memory(workspace_id: str, memory_id: str) -> list[dict]:
    await load_workspace(workspace_id)
    await runtime.store().adelete(("workspace", workspace_id, "memories"), memory_id)
    return await memories_for(workspace_id, (await load_workspace(workspace_id)).target)
