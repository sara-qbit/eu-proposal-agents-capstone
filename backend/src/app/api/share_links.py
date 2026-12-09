"""Share links (ticket 09): an owner invites people with a link that grants one role in one
Workspace until it expires or is revoked. The token is random and shown once; the database keeps
only its SHA-256 digest, so a database copy holds no working link."""

from datetime import UTC, datetime

from fastapi import APIRouter
from pydantic import BaseModel

from app.api.auth import CurrentMembership, CurrentUser, require_owner
from app.api.rate_limits import per_address
from app.db import accounts
from app.db.accounts import Joined, ShareLink
from app.domain import accounts as rules
from app.domain.accounts import ShareRole
from app.errors import ForbiddenError, UserInputError

router = APIRouter()


class NewShareLink(BaseModel):
    role: ShareRole = "viewer"
    days: int = rules.SHARE_DAYS_DEFAULT


class CreatedShareLink(ShareLink):
    token: str  # shown once, never stored


class ShareToken(BaseModel):
    token: str = ""


class ShareOptions(BaseModel):
    """The link lengths the page offers (C34): the same ones the backend accepts."""

    days: list[int]
    default: int


@router.get("/api/share-links/options")
async def share_link_options() -> ShareOptions:
    return ShareOptions(days=list(rules.SHARE_DAYS), default=rules.SHARE_DAYS_DEFAULT)


@router.get("/api/workspaces/{workspace_id}/share-links")
async def list_share_links(workspace_id: str, me: CurrentMembership) -> list[ShareLink]:
    require_owner(me)
    return await accounts.share_links_of(workspace_id)


@router.post("/api/workspaces/{workspace_id}/share-links")
async def create_share_link(
    workspace_id: str, body: NewShareLink, me: CurrentMembership
) -> CreatedShareLink:
    require_owner(me)
    expires_at = rules.share_expiry(body.days, datetime.now(UTC))
    token = rules.new_secret_token()
    link = await accounts.create_share_token(
        workspace_id, rules.token_digest(token), body.role, expires_at, me.user.id
    )
    return CreatedShareLink(**link.model_dump(), token=token)


@router.delete("/api/workspaces/{workspace_id}/share-links/{link_id}")
async def revoke_share_link(
    workspace_id: str, link_id: str, me: CurrentMembership
) -> list[ShareLink]:
    require_owner(me)
    if not await accounts.revoke_share_token(workspace_id, link_id):
        raise UserInputError("This share link does not exist.")
    return await accounts.share_links_of(workspace_id)


@router.post("/api/share-links/join", dependencies=[per_address("join")])
async def join_with_share_link(body: ShareToken, user: CurrentUser) -> Joined:
    """Become a member of the link's Workspace with the link's role (never a lower one)."""
    token = body.token.strip()
    joined = None
    if 0 < len(token) <= rules.SHARE_TOKEN_MAX:
        joined = await accounts.join_by_share_token(rules.token_digest(token), user.id)
    if joined is None:  # unknown, expired and revoked links look the same
        raise ForbiddenError(rules.SHARE_INVALID)
    return joined
