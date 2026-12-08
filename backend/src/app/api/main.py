"""FastAPI app: Workspace, Search and Eligibility endpoints (v0.1)."""

import asyncio
import logging
from contextlib import aclosing, asynccontextmanager
from datetime import date
from typing import Any

import psycopg
from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from pydantic import BaseModel

from app import model_checks, tracing
from app.agents import actions as agent_actions
from app.agents import project_list as plist
from app.agents.call_brief import get_call_brief
from app.agents.call_rules import resolve_target
from app.agents.eligibility import EligibilityResult, evaluate
from app.agents.planner import PlannerOutput, plan
from app.agents.project_list import ProjectItem
from app.agents.search import SearchResponse, run_search
from app.api.auth import CurrentUser, EditorWorkspace, MemberWorkspace
from app.api.auth import router as auth_router
from app.api.members import router as members_router
from app.api.privacy import router as privacy_router
from app.api.share_links import router as share_links_router
from app.api.startups import router as startups_router
from app.config import DEFAULT_MODEL, MODELS, get_settings
from app.db import accounts
from app.db import repositories as repo
from app.db.accounts import User, WorkspaceEntry
from app.db.database import close_db, init_db, resolve_database_url
from app.domain.accounts import role_allows
from app.domain.agent_data import IMPACT_REPAIRED, validate_patch
from app.domain.budget import BUDGET_REPAIRED
from app.domain.calls import Call
from app.domain.limits import (
    KEYS_MAX,
    RESUME_MAX,
    WORKSPACE_NAME_MAX,
    check_caps,
    check_json_size,
    check_text,
)
from app.domain.rules_table import EXAMPLE_CALLS, GENERAL
from app.domain.work_plan import WORK_PLAN_REPAIRED, renumber_effort
from app.domain.workspace import Workspace, active_call, switch_call
from app.errors import AppError, UserInputError, from_validation
from app.graphs import runtime
from app.llm import Usage, track_fallbacks
from app.tools.agent_tools import memories_for

log = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(_app: FastAPI):
    tracing.configure()  # off; each Workspace opts in (ticket 10)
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


app.include_router(auth_router)
app.include_router(members_router)
app.include_router(share_links_router)
app.include_router(privacy_router)
app.include_router(startups_router)


@app.exception_handler(AppError)
async def app_error_handler(_request: Request, exc: AppError) -> JSONResponse:
    body: dict[str, Any] = {"error": exc.code, "message": exc.user_message}
    if isinstance(exc, UserInputError) and exc.field:
        body["field"] = exc.field
    if exc.detail:
        log.warning("%s: %s", exc.code, exc.detail)
    return JSONResponse(status_code=exc.status_code, content=body)


@app.exception_handler(RequestValidationError)
async def request_validation_handler(request: Request, exc: RequestValidationError) -> JSONResponse:
    """A typed body FastAPI refuses is shown like every other UserInputError (C52)."""
    return await app_error_handler(request, from_validation(list(exc.errors())))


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


class NewWorkspace(BaseModel):
    name: str = ""


@app.get("/api/workspaces")
async def my_workspaces(user: CurrentUser) -> list[WorkspaceEntry]:
    """The signed-in user's Workspaces, most recently opened first."""
    return await accounts.workspaces_of(user.id)


@app.post("/api/workspaces")
async def create_workspace(user: CurrentUser, body: NewWorkspace | None = None) -> Workspace:
    """A new Workspace owned by its creator ("Workspace N" when no name is given)."""
    name = (body.name if body else "").strip()
    check_text(name, "The Workspace name", WORKSPACE_NAME_MAX, "name")
    if not name:
        name = f"Workspace {len(await accounts.workspaces_of(user.id)) + 1}"
    ws = await repo.create_workspace(name)
    await accounts.add_member(ws.id, user.id, "owner")
    return ws


@app.get("/api/workspaces/{workspace_id}")
async def get_workspace(ws: MemberWorkspace, user: CurrentUser) -> Workspace:
    await accounts.mark_opened(ws.id, user.id)  # the next sign-in opens this Workspace
    return ws


@app.patch("/api/workspaces/{workspace_id}")
async def patch_workspace(ws: EditorWorkspace, patch: dict[str, Any]) -> Workspace:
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
        checked = Workspace.model_validate(data)
    except ValueError as exc:
        raise UserInputError("Some values are not valid.", detail=str(exc)) from exc
    check_caps(Workspace, {k: v for k, v in patch.items() if k not in ("id", "agent_data")})
    if "partners" in patch:
        renumber_effort(ws, [p.id for p in checked.partners])  # C42: effort follows its partner
    for key in patch.keys() - {"id", "agent_data"}:
        setattr(ws, key, getattr(checked, key))  # the same copy saves only what changed (C24)
    if "budget" in patch:
        ws.agent_data.pop(BUDGET_REPAIRED, None)  # the migration note shows until the next edit
    await repo.save_workspace(ws)
    if {"projects", "pubs", "target"} & patch.keys():
        await plist.reindex(ws)  # the knowledge base follows the consortium's own work
    return ws


# --- search -----------------------------------------------------------------------------


class ActionRequest(BaseModel):
    model: str | None = None


@app.post("/api/workspaces/{workspace_id}/search")
async def search(ws: EditorWorkspace, body: ActionRequest) -> SearchResponse:
    with await _tracing(ws), track_fallbacks() as fallbacks:
        result = await run_search(ws, body.model)
    ws.agent_data["last_search"] = [
        {"id": c.call.id, "title": c.call.title, "programme": c.call.programme}
        for c in result.cards
    ]
    await repo.save_workspace(ws)
    if result.usage.input_tokens:
        await _log_usage(ws.id, "search", fallbacks.answered_by(body.model), result.usage)
    return result


async def _tracing(ws: Workspace):
    """LangSmith tracing for this request's LLM calls, as the Workspace's owner chose."""
    return tracing.workspace_tracing(await repo.traces_shared(ws.id))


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


async def _find_call(call_id: str) -> Call | None:
    """A stored Portal call, or an example call (offline fallback)."""
    return await repo.get_call(call_id) or next((c for c in EXAMPLE_CALLS if c.id == call_id), None)


@app.get("/api/workspaces/{workspace_id}/saved-calls")
async def saved_calls(ws: MemberWorkspace) -> list[Call]:
    """The calls saved on Search, the nearest deadline first (unknown IDs are left out)."""
    found = [await _find_call(call_id) for call_id, on in ws.saved.items() if on]
    calls = [c for c in found if c is not None]
    return sorted(calls, key=lambda c: (c.deadline is None, c.deadline or date.max, c.title))


@app.get("/api/workspaces/{workspace_id}/targets")
async def targets(ws: MemberWorkspace, call: str | None = None) -> list[TargetOption]:
    """The calls to check against: general rules, the last search, the Workspace's call and the
    call the user proceeds with (`call`, not saved to the Workspace yet)."""
    options = [
        TargetOption(id=k, label=f"General rules · {k.removeprefix('gen-')}") for k in GENERAL
    ]
    seen = set(GENERAL)
    for item in ws.agent_data.get("last_search", []):
        if item["id"] not in seen:
            options.append(TargetOption(id=item["id"], label=item["title"]))
            seen.add(item["id"])
    for extra in dict.fromkeys(x for x in (ws.target, call) if x and x not in seen):
        found = await _find_call(extra)
        if found:
            options.append(TargetOption(id=found.id, label=found.title))
    return options


async def reading_model(ws: Workspace, user: User, model: str | None) -> str | None:
    """C29: a read may start a call's one-time extraction (paid, logged as the Workspace's
    usage). Only editors choose its model; a viewer's read uses the default model."""
    role = await accounts.role_of(ws.id, user.id)
    return model if role is not None and role_allows(role, "editor") else None


@app.get("/api/workspaces/{workspace_id}/eligibility")
async def eligibility(
    ws: MemberWorkspace, user: CurrentUser, model: str | None = None, call: str | None = None
) -> EligibilityResponse:
    """Check the consortium against `call` (the call the user proceeds with) or, without it, the
    Workspace's own call. Checking never changes the Workspace: Save does."""
    model = await reading_model(ws, user, model)
    with await _tracing(ws), track_fallbacks() as fallbacks:
        target, usage = await resolve_target(call or ws.target, model)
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
async def usage(ws: MemberWorkspace) -> dict:
    return await repo.usage_summary(ws.id)


# --- planner (rule-based, rerun on every change) ---------------------------------------


@app.get("/api/workspaces/{workspace_id}/planner")
async def planner(ws: MemberWorkspace) -> PlannerOutput:
    call = None
    if ws.target not in GENERAL:
        call = await _find_call(ws.target)
    return plan(ws, call)


# --- agent Actions (SSE) ---------------------------------------------------------------


class AgentActionRequest(BaseModel):
    model: str | None = None
    message: str = ""
    focus: str = ""
    keys: list[str] = []


async def _sse(workspace_id: str, gen):
    import json

    traced = tracing.traced_stream(await repo.traces_shared(workspace_id), gen)
    # a client that disconnects closes the run here, in the request's own context (C15)
    async with aclosing(agent_actions.safe_stream(traced)) as events:
        async for event in events:
            yield {"event": event.get("type", "message"), "data": json.dumps(event, default=str)}


@app.post("/api/workspaces/{workspace_id}/actions/{action}")
async def run_agent_action(ws: EditorWorkspace, action: str, body: AgentActionRequest):
    from sse_starlette.sse import EventSourceResponse

    check_json_size(body.keys, "The list of key questions", KEYS_MAX, "keys")
    params = {"message": body.message, "focus": body.focus, "keys": body.keys}
    return EventSourceResponse(
        _sse(ws.id, agent_actions.run_action(ws, action, body.model, params))
    )


class ResumeRequest(BaseModel):
    value: dict


@app.post("/api/workspaces/{workspace_id}/runs/{thread_id}/resume")
async def resume_agent_action(ws: EditorWorkspace, thread_id: str, body: ResumeRequest):
    from sse_starlette.sse import EventSourceResponse

    check_json_size(body.value, "Your answer", RESUME_MAX, "value")
    return EventSourceResponse(_sse(ws.id, agent_actions.resume_action(ws, thread_id, body.value)))


@app.get("/api/workspaces/{workspace_id}/chat/{agent}")
async def get_chat(ws: MemberWorkspace, agent: str) -> list[dict]:
    if agent not in ("sea", "pm"):
        raise UserInputError("Unknown agent.", field="agent")
    return await agent_actions.chat_history(ws, agent)


@app.get("/api/workspaces/{workspace_id}/agent-data")
async def agent_data(ws: MemberWorkspace) -> dict:
    return agent_actions.public_agent_data(ws)


@app.patch("/api/workspaces/{workspace_id}/agent-data")
async def patch_agent_data(ws: EditorWorkspace, patch: dict[str, Any]) -> dict:
    """User edits of agent results (e.g. the chosen idea), limited to known keys."""
    validate_patch(patch, ws.agent_data)  # every key is checked first: a refused edit saves nothing
    ws.agent_data.update(patch)
    if "impact_plan" in patch:
        ws.agent_data.pop(IMPACT_REPAIRED, None)
    if "work_plan" in patch:
        ws.agent_data.pop(WORK_PLAN_REPAIRED, None)
    await repo.save_workspace(ws)
    return agent_actions.public_agent_data(ws)


# --- v1.5: call brief and 📚 Project list -------------------------------------------------


@app.get("/api/workspaces/{workspace_id}/call-brief")
async def call_brief(ws: MemberWorkspace, user: CurrentUser, model: str | None = None) -> dict:
    """What the selected call asks for (numbered Expected Outcomes and Scope items, required
    activities, linked projects and initiatives, regulations). Extracted once and cached."""
    model = await reading_model(ws, user, model)
    with await _tracing(ws), track_fallbacks() as fallbacks:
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
async def get_project_list(ws: MemberWorkspace) -> list[ProjectItem]:
    return await plist.list_items(ws.id, ws.target)


@app.post("/api/workspaces/{workspace_id}/project-list")
async def add_project_item(ws: EditorWorkspace, item: ProjectItem) -> list[ProjectItem]:
    await plist.add_item(ws.id, ws.target, item.model_copy(update={"id": "", "added_by": "user"}))
    await plist.reindex(ws)
    return await plist.list_items(ws.id, ws.target)


@app.delete("/api/workspaces/{workspace_id}/project-list/{item_id}")
async def delete_project_item(ws: EditorWorkspace, item_id: str) -> list[ProjectItem]:
    await plist.delete_item(ws.id, ws.target, item_id)
    await plist.reindex(ws)
    return await plist.list_items(ws.id, ws.target)


# --- long-term memory -------------------------------------------------------------------


@app.get("/api/workspaces/{workspace_id}/memories")
async def list_memories(ws: MemberWorkspace) -> list[dict]:
    return await memories_for(ws.id, ws.target)


@app.delete("/api/workspaces/{workspace_id}/memories/{memory_id}")
async def delete_memory(ws: EditorWorkspace, memory_id: str) -> list[dict]:
    await runtime.store().adelete(("workspace", ws.id, "memories"), memory_id)
    return await memories_for(ws.id, ws.target)
