"""Members of a Workspace (ticket 08): every member sees who is in it; owners add members by
email, change roles and remove members; any member may leave. A Workspace keeps one owner."""

from fastapi import APIRouter
from pydantic import BaseModel

from app.api.auth import CurrentMembership
from app.db import accounts
from app.db.accounts import Member
from app.domain import accounts as rules
from app.domain.accounts import Role
from app.errors import OWNER_ONLY, ForbiddenError, UserInputError

router = APIRouter(prefix="/api/workspaces/{workspace_id}/members")


class MembersView(BaseModel):
    you: str  # the signed-in user's ID
    role: Role  # the signed-in user's role
    members: list[Member]


class NewMember(BaseModel):
    email: str = ""
    role: Role = "viewer"


class RoleChange(BaseModel):
    role: Role


def _require_owner(me: CurrentMembership) -> None:
    if not rules.role_allows(me.role, "owner"):
        raise ForbiddenError(OWNER_ONLY)


async def _view(workspace_id: str, me: CurrentMembership) -> MembersView:
    members = await accounts.members_of(workspace_id)
    role = next((m.role for m in members if m.user_id == me.user.id), me.role)
    return MembersView(you=me.user.id, role=role, members=members)


@router.get("")
async def list_members(workspace_id: str, me: CurrentMembership) -> MembersView:
    return await _view(workspace_id, me)


@router.post("")
async def add_member(workspace_id: str, body: NewMember, me: CurrentMembership) -> MembersView:
    """Add someone who already has an account, by their email."""
    _require_owner(me)
    user = await accounts.find_user(rules.normalise_email(body.email))
    if user is None:
        raise UserInputError(
            "No account uses this email. Ask them to create an account first.", field="email"
        )
    if not await accounts.add_new_member(workspace_id, user.id, body.role):
        raise UserInputError(
            "This person is already a member. Change their role in the list.", field="email"
        )
    return await _view(workspace_id, me)


@router.patch("/{user_id}")
async def change_role(
    workspace_id: str, user_id: str, body: RoleChange, me: CurrentMembership
) -> MembersView:
    await accounts.change_member(workspace_id, me.user.id, user_id, body.role)
    return await _view(workspace_id, me)


@router.delete("/{user_id}")
async def remove_member(workspace_id: str, user_id: str, me: CurrentMembership) -> MembersView:
    """An owner removes a member; any member removes themselves (leaves)."""
    await accounts.change_member(workspace_id, me.user.id, user_id, None)
    return await _view(workspace_id, me)
