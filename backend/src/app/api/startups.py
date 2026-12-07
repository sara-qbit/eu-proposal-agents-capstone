"""EU Funding for Startups (ticket 16): the Startup Profile and eligibility at a glance.

A profile belongs to one user account: every profile route reads and writes only the signed-in
user's own profile, so no ID can reach another user's. The country list is public (the page's
overview is readable signed out).
"""

from typing import Any

from fastapi import APIRouter, Body
from pydantic import BaseModel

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


def _view(profile: StartupProfile | None) -> ProfileView:
    return ProfileView(profile=profile, glance=at_a_glance(profile) if profile else None)


@router.get("/countries")
async def countries() -> list[CountryResult]:
    """Member States, then associated countries, each with its status and Widening flag."""
    return [country_status(c) for c in MEMBER_STATES + ASSOCIATED_COUNTRIES]


@router.get("/profile")
async def get_profile(user: CurrentUser) -> ProfileView:
    return _view(await store.get_profile(user.id))


@router.put("/profile")
async def save_profile(user: CurrentUser, body: Any = Body(...)) -> ProfileView:  # noqa: B008
    profile = parse_profile(body)
    await store.save_profile(user.id, profile)
    return _view(profile)
