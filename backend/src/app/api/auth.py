"""Accounts and sign-in (ticket 07): register, sign in and out, and the authorization
dependencies every Workspace route uses (ticket 08: each names the minimum role).

The session lives in an httpOnly, SameSite=Lax cookie holding a random token; the database keeps
only its digest. A Workspace ID is never a credential: every Workspace route checks membership.
"""

import asyncio
from typing import Annotated

from fastapi import APIRouter, Depends, Request, Response
from pydantic import BaseModel

from app.api.rate_limits import check_failed_sign_ins, per_address, record_failed_sign_in
from app.config import get_settings
from app.db import accounts
from app.db import repositories as repo
from app.db.accounts import User
from app.domain import accounts as rules
from app.domain.accounts import Role
from app.domain.work_plan import repair_on_load
from app.domain.workspace import Workspace
from app.errors import (
    OWNER_ONLY,
    VIEWER_REFUSED,
    ForbiddenError,
    NotSignedInError,
    UserInputError,
)

router = APIRouter(prefix="/api/auth")


class Credentials(BaseModel):
    email: str = ""
    password: str = ""


class Registration(Credentials):
    invite_code: str = ""


class Me(BaseModel):
    email: str


class AuthConfig(BaseModel):
    invite_required: bool


def _set_session_cookie(response: Response, token: str) -> None:
    response.set_cookie(
        rules.SESSION_COOKIE,
        token,
        max_age=rules.SESSION_DAYS * 24 * 3600,
        httponly=True,
        samesite="lax",
        secure=get_settings().cookie_secure,
        path="/",
    )


async def _start_session(request: Request, response: Response, user: User) -> None:
    """A new session for this browser; the one it had before ends (and expired ones go)."""
    old = request.cookies.get(rules.SESSION_COOKIE)
    await accounts.delete_session(rules.token_digest(old) if old else "")
    token = rules.new_secret_token()
    await accounts.create_session(user.id, rules.token_digest(token), rules.SESSION_DAYS)
    _set_session_cookie(response, token)


@router.get("/config")
async def auth_config() -> AuthConfig:
    """What the register screen needs to know (whether to show the invite code field)."""
    return AuthConfig(invite_required=bool(get_settings().invite_code))


@router.post("/register", dependencies=[per_address("register")])
async def register(body: Registration, request: Request, response: Response) -> Me:
    """Create an account and sign it in."""
    email = rules.check_registration(
        body.email, body.password, body.invite_code, get_settings().invite_code
    )
    # Argon2 takes ~50 ms of CPU on purpose: off the event loop, so other requests go on
    password_hash = await asyncio.to_thread(rules.hash_password, body.password)
    user = await accounts.create_user(email, password_hash)
    if user is None:  # the same message for every refusal: no list of registered emails
        raise UserInputError("This account could not be created.", field="email")
    await _start_session(request, response, user)
    return Me(email=user.email)


@router.post("/sign-in", dependencies=[per_address("sign-in")])
async def sign_in(body: Credentials, request: Request, response: Response) -> Me:
    email = rules.normalise_email(body.email)
    check_failed_sign_ins(email)  # C25: password guessing on one account, from any address
    user = await accounts.find_user(email)
    stored = user.password_hash if user else None
    too_long = len(body.password) > rules.PASSWORD_MAX  # never hash unbounded input
    # an unknown email is checked against a stand-in hash: it takes as long as a wrong password
    ok = not too_long and await asyncio.to_thread(rules.verify_password, stored, body.password)
    if user is None or not ok:
        record_failed_sign_in(email)  # unknown emails too: the answer never tells them apart
        raise NotSignedInError("The email or password is wrong.")
    if rules.needs_rehash(user.password_hash):  # stronger hash settings since it was saved
        new_hash = await asyncio.to_thread(rules.hash_password, body.password)
        await accounts.set_password_hash(user.id, new_hash)
    await _start_session(request, response, user)
    return Me(email=user.email)


@router.post("/sign-out")
async def sign_out(request: Request, response: Response) -> dict:
    token = request.cookies.get(rules.SESSION_COOKIE)
    if token:
        await accounts.delete_session(rules.token_digest(token))
    response.delete_cookie(rules.SESSION_COOKIE, path="/")
    return {"ok": True}


# --- dependencies -------------------------------------------------------------------------


async def current_user(request: Request) -> User:
    """The signed-in user, or 401."""
    token = request.cookies.get(rules.SESSION_COOKIE)
    user = await accounts.session_user(rules.token_digest(token)) if token else None
    if user is None:
        raise NotSignedInError()
    return user


CurrentUser = Annotated[User, Depends(current_user)]


@router.get("/me")
async def me(user: CurrentUser) -> Me:
    return Me(email=user.email)


class Membership(BaseModel):
    """The signed-in user's place in a Workspace (ticket 08)."""

    user: User
    role: Role


async def _load(workspace_id: str, user: User, minimum: Role) -> tuple[Workspace, Role]:
    """The Workspace and the user's role, when they are a member with at least `minimum`.

    403 for non-members, also when the Workspace does not exist (an ID never reveals whether a
    Workspace exists); 403 with the role's own message when the role is too low."""
    role = await accounts.role_of(workspace_id, user.id)
    if role is None:
        raise ForbiddenError()
    if not rules.role_allows(role, minimum):
        raise ForbiddenError(OWNER_ONLY if minimum == "owner" else VIEWER_REFUSED)
    ws = await repo.get_workspace(workspace_id)
    if ws is None:
        raise ForbiddenError()
    if repair_on_load(ws):  # an old broken Impact table or work plan would block every save
        await repo.save_workspace(ws)
    return ws, role


def _workspace_for(minimum: Role):
    async def dependency(workspace_id: str, user: CurrentUser) -> Workspace:
        return (await _load(workspace_id, user, minimum))[0]

    return dependency


async def membership(workspace_id: str, user: CurrentUser) -> Membership:
    """Any member's role (the members screen, leaving a Workspace)."""
    _, role = await _load(workspace_id, user, "viewer")
    return Membership(user=user, role=role)


MemberWorkspace = Annotated[Workspace, Depends(_workspace_for("viewer"))]
"""Read: any member."""
EditorWorkspace = Annotated[Workspace, Depends(_workspace_for("editor"))]
"""Write and run Actions: editors and owners."""
CurrentMembership = Annotated[Membership, Depends(membership)]


def require_owner(me: Membership, message: str = OWNER_ONLY) -> None:
    """Members, share links, tracing and deleting the Workspace are for owners only."""
    if not rules.role_allows(me.role, "owner"):
        raise ForbiddenError(message)
