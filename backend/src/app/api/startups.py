"""EU Funding for Startups: the Startup Profile and eligibility at a glance (ticket 16), and the
"Find matches" Action (ticket 17) and the "Draft outreach" Action (ticket 18), whose latest
results are saved with the profile, and the follow-up (ticket 20): a shortlist, the "new since
your last visit" badge and "Open a Workspace from this call".

A profile belongs to one user account: every profile route reads and writes only the signed-in
user's own profile, so no ID can reach another user's. The country list is public (the page's
overview is readable signed out).
"""

from datetime import UTC, datetime

from fastapi import APIRouter
from pydantic import BaseModel, Field

from app import tracing
from app.agents.startup_matches import Matches, find_matches, keep_explanations
from app.agents.startup_outreach import MAX_ORGANISATIONS, Outreach, draft_outreach
from app.api.auth import CurrentUser
from app.db import accounts
from app.db import repositories as repo
from app.db import startups as store
from app.domain.startup_follow_up import (
    CLOSED_CALL,
    Shortlist,
    ShortlistEdit,
    call_closed,
    edit_shortlist,
    new_since,
    next_visit,
    startup_workspace,
)
from app.domain.startups import (
    ASSOCIATED_COUNTRIES,
    MEMBER_STATES,
    CountryResult,
    Glance,
    StartupOptions,
    StartupProfile,
    at_a_glance,
    country_status,
    startup_options,
)
from app.domain.workspace import Workspace
from app.errors import UserInputError

router = APIRouter(prefix="/api/startups")


class ProfileView(BaseModel):
    profile: StartupProfile | None
    glance: Glance | None
    matches: Matches | None = None
    outreach: Outreach | None = None
    shortlist: Shortlist = Field(default_factory=Shortlist)  # ticket 20
    new_calls: list[str] = Field(default_factory=list)  # matching calls new since the last visit


class MatchesView(Matches):
    """The new matches and which of their calls are new since the last visit (not saved)."""

    new_calls: list[str] = Field(default_factory=list)


async def _new_calls(matches: Matches | None, since: datetime | None) -> list[str]:
    ids = [c.id for c in matches.calls] if matches else []
    return new_since(await repo.first_seen(ids), ids, since)


async def _view(user_id: str, profile: StartupProfile | None) -> ProfileView:
    if not profile:
        return ProfileView(profile=None, glance=None)
    matches, outreach = await store.get_saved(user_id)
    shortlist, since = await store.get_follow_up(user_id)
    found = Matches.model_validate(matches) if matches else None
    return ProfileView(
        profile=profile, glance=at_a_glance(profile), matches=found,
        outreach=Outreach.model_validate(outreach) if outreach else None,
        shortlist=Shortlist.model_validate(shortlist or {}),
        new_calls=await _new_calls(found, since),
    )  # fmt: skip


class MatchRequest(BaseModel):
    model: str | None = None


class WorkspaceRequest(BaseModel):
    call_id: str


class OutreachRequest(BaseModel):
    call_id: str
    organisations: list[str]
    model: str | None = None


@router.get("/countries")
async def countries() -> list[CountryResult]:
    """Member States, then associated countries, each with its status and Widening flag."""
    return [country_status(c) for c in MEMBER_STATES + ASSOCIATED_COUNTRIES]


@router.get("/options")
async def options() -> StartupOptions:
    """The page's limits, labels, outreach limit and disclaimer, and the country list."""
    return startup_options(MAX_ORGANISATIONS)


@router.get("/profile")
async def get_profile(user: CurrentUser) -> ProfileView:
    return await _view(user.id, await store.get_profile(user.id))


@router.put("/profile")
async def save_profile(user: CurrentUser, profile: StartupProfile) -> ProfileView:
    """A wrong field is refused with its own message (the model's, through the API handler)."""
    await store.save_profile(user.id, profile)
    return await _view(user.id, profile)


@router.post("/matches")
async def matches(user: CurrentUser, body: MatchRequest) -> MatchesView:
    """Find matches for the saved profile; the result replaces the saved one. A profile has no
    "share traces" choice, so its runs are never traced."""
    profile, saved, _ = await store.get_profile_and_saved(user.id)
    with tracing.workspace_tracing(False):
        result = keep_explanations(await find_matches(profile, user.id, body.model), saved)
    await store.save_matches(user.id, result.model_dump(mode="json"))
    await store.visit(user.id, next_visit)  # the page is open: the new calls are seen now
    _, since = await store.get_follow_up(user.id)
    return MatchesView(**result.model_dump(), new_calls=await _new_calls(result, since))


@router.post("/outreach")
async def outreach(user: CurrentUser, body: OutreachRequest) -> Outreach:
    """Draft a pitch email per chosen PM Organisation and a Capability Statement for one saved
    matching call; the result replaces the saved drafts. Never traced, like Find matches."""
    profile, matches, _ = await store.get_profile_and_saved(user.id)
    with tracing.workspace_tracing(False):
        result = await draft_outreach(
            profile, matches, body.call_id, body.organisations, user.id, body.model
        )
    await store.save_outreach(user.id, result.model_dump(mode="json"))
    return result


# --- ticket 20: the follow-up -------------------------------------------------------------------


@router.post("/visit")
async def visit(user: CurrentUser) -> ProfileView:
    """Opening the page: stamps the visit (a new one after an hour away) and returns the profile
    with the calls that are new since the previous visit."""
    await store.visit(user.id, next_visit)
    return await _view(user.id, await store.get_profile(user.id))


@router.post("/shortlist")
async def shortlist(user: CurrentUser, body: ShortlistEdit) -> Shortlist:
    """Save a call or PM Organisation of the saved matches to the shortlist, or remove one."""

    def edit(saved: dict | None, matches: dict | None) -> dict:
        found = Matches.model_validate(matches) if matches else Matches(calls=[], organisations=[])
        current = Shortlist.model_validate(saved or {})
        return edit_shortlist(current, found.calls, found.organisations, body).model_dump(
            mode="json"
        )

    result = await store.edit_shortlist(user.id, edit)
    if result is None:
        raise UserInputError("Save your Startup Profile and find matches first.")
    return Shortlist.model_validate(result)


@router.post("/workspace")
async def open_workspace(user: CurrentUser, body: WorkspaceRequest) -> Workspace:
    """A new Workspace in the consortium app, owned by this user, with the startup as partner 1
    and the call selected. Only a matching or shortlisted call is accepted."""
    profile, matches, _ = await store.get_profile_and_saved(user.id)
    saved, _ = await store.get_follow_up(user.id)
    found = Matches.model_validate(matches).calls if matches else []
    call = next(
        (c for c in found + Shortlist.model_validate(saved or {}).calls if c.id == body.call_id),
        None,
    )
    if profile is None or call is None:
        raise UserInputError(
            "Only a call from your matching results or shortlist can open a Workspace.",
            field="call_id",
        )
    if call_closed(call, datetime.now(UTC).date()):
        raise UserInputError(CLOSED_CALL, field="call_id")
    ws = startup_workspace(await repo.create_workspace(), profile, body.call_id)
    await repo.save_workspace(ws)
    await accounts.add_member(ws.id, user.id, "owner")  # the newest Workspace opens next
    return ws
