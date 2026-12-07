"""EU Funding for Startups: the Startup Profile and eligibility at a glance (ticket 16), and the
"Find matches" Action (ticket 17) and the "Draft outreach" Action (ticket 18), whose latest
results are saved with the profile.

A profile belongs to one user account: every profile route reads and writes only the signed-in
user's own profile, so no ID can reach another user's. The country list is public (the page's
overview is readable signed out).
"""

from typing import Any

from fastapi import APIRouter, Body
from pydantic import BaseModel

from app import tracing
from app.agents.startup_matches import Matches, find_matches
from app.agents.startup_outreach import Outreach, draft_outreach
from app.api.auth import CurrentUser
from app.db import startups as store
from app.domain.startups import (
    ASSOCIATED_COUNTRIES,
    MEMBER_STATES,
    CountryResult,
    Glance,
    StartupProfile,
    at_a_glance,
    country_status,
    parse_profile,
)

router = APIRouter(prefix="/api/startups")


class ProfileView(BaseModel):
    profile: StartupProfile | None
    glance: Glance | None
    matches: Matches | None = None
    outreach: Outreach | None = None


async def _view(user_id: str, profile: StartupProfile | None) -> ProfileView:
    matches, outreach = await store.get_saved(user_id) if profile else (None, None)
    return ProfileView(
        profile=profile, glance=at_a_glance(profile) if profile else None,
        matches=Matches.model_validate(matches) if matches else None,
        outreach=Outreach.model_validate(outreach) if outreach else None,
    )  # fmt: skip


class MatchRequest(BaseModel):
    model: str | None = None


class OutreachRequest(BaseModel):
    call_id: str
    organisations: list[str]
    model: str | None = None


@router.get("/countries")
async def countries() -> list[CountryResult]:
    """Member States, then associated countries, each with its status and Widening flag."""
    return [country_status(c) for c in MEMBER_STATES + ASSOCIATED_COUNTRIES]


@router.get("/profile")
async def get_profile(user: CurrentUser) -> ProfileView:
    return await _view(user.id, await store.get_profile(user.id))


@router.put("/profile")
async def save_profile(user: CurrentUser, body: Any = Body(...)) -> ProfileView:  # noqa: B008
    profile = parse_profile(body)
    await store.save_profile(user.id, profile)
    return await _view(user.id, profile)


@router.post("/matches")
async def matches(user: CurrentUser, body: MatchRequest) -> Matches:
    """Find matches for the saved profile; the result replaces the saved one. A profile has no
    "share traces" choice, so its runs are never traced."""
    with tracing.workspace_tracing(False):
        result = await find_matches(await store.get_profile(user.id), user.id, body.model)
    await store.save_matches(user.id, result.model_dump(mode="json"))
    return result


@router.post("/outreach")
async def outreach(user: CurrentUser, body: OutreachRequest) -> Outreach:
    """Draft a pitch email per chosen PM Organisation and a Capability Statement for one saved
    matching call; the result replaces the saved drafts. Never traced, like Find matches."""
    with tracing.workspace_tracing(False):
        result = await draft_outreach(
            await store.get_profile(user.id), await store.get_matches(user.id), body.call_id,
            body.organisations, user.id, body.model,
        )  # fmt: skip
    await store.save_outreach(user.id, result.model_dump(mode="json"))
    return result
