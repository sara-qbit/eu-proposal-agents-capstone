"""SQL for accounts (ticket 07): users, sessions and Workspace memberships."""

import uuid
from datetime import UTC, datetime, timedelta

import psycopg
from pydantic import BaseModel

from app.db.database import get_pool
from app.domain.accounts import Role, check_member_change


class User(BaseModel):
    id: str
    email: str


class StoredUser(User):
    """A user with the stored password hash (never sent to the browser)."""

    password_hash: str


class WorkspaceEntry(BaseModel):
    """One line of the user's Workspace menu, most recently opened first."""

    id: str
    name: str
    role: Role


async def create_user(email: str, password_hash: str) -> User | None:
    """None when the email is already registered."""
    user = User(id=uuid.uuid4().hex, email=email)
    try:
        async with get_pool().connection() as conn:
            await conn.execute(
                "INSERT INTO users (id, email, password_hash) VALUES (%s, %s, %s)",
                (user.id, email, password_hash),
            )
    except psycopg.errors.UniqueViolation:
        return None
    return user


async def find_user(email: str) -> StoredUser | None:
    async with get_pool().connection() as conn:
        cur = await conn.execute(
            "SELECT id, email, password_hash FROM users WHERE email = %s", (email,)
        )
        row = await cur.fetchone()
    return StoredUser(id=row[0], email=row[1], password_hash=row[2]) if row else None


async def set_password_hash(user_id: str, password_hash: str) -> None:
    async with get_pool().connection() as conn:
        await conn.execute(
            "UPDATE users SET password_hash = %s WHERE id = %s", (password_hash, user_id)
        )


# --- sessions ------------------------------------------------------------------------


async def create_session(user_id: str, token_hash: str, days: int) -> None:
    async with get_pool().connection() as conn:
        await conn.execute(
            "INSERT INTO sessions (token_hash, user_id, expires_at) VALUES (%s, %s, %s)",
            (token_hash, user_id, datetime.now(UTC) + timedelta(days=days)),
        )


async def session_user(token_hash: str) -> User | None:
    """The user of a session that has not expired."""
    async with get_pool().connection() as conn:
        cur = await conn.execute(
            """SELECT u.id, u.email FROM sessions s JOIN users u ON u.id = s.user_id
               WHERE s.token_hash = %s AND s.expires_at > now()""",
            (token_hash,),
        )
        row = await cur.fetchone()
    return User(id=row[0], email=row[1]) if row else None


async def delete_session(token_hash: str) -> None:
    async with get_pool().connection() as conn:
        await conn.execute(
            "DELETE FROM sessions WHERE token_hash = %s OR expires_at < now()", (token_hash,)
        )


# --- memberships ----------------------------------------------------------------------


async def add_member(workspace_id: str, user_id: str, role: Role) -> None:
    async with get_pool().connection() as conn:
        await conn.execute(
            """INSERT INTO memberships (workspace_id, user_id, role) VALUES (%s, %s, %s)
               ON CONFLICT (workspace_id, user_id) DO NOTHING""",  # never lowers a role
            (workspace_id, user_id, role),
        )


async def role_of(workspace_id: str, user_id: str) -> Role | None:
    async with get_pool().connection() as conn:
        cur = await conn.execute(
            "SELECT role FROM memberships WHERE workspace_id = %s AND user_id = %s",
            (workspace_id, user_id),
        )
        row = await cur.fetchone()
    return row[0] if row else None


async def mark_opened(workspace_id: str, user_id: str) -> None:
    async with get_pool().connection() as conn:
        await conn.execute(
            "UPDATE memberships SET opened_at = now() WHERE workspace_id = %s AND user_id = %s",
            (workspace_id, user_id),
        )


async def workspaces_of(user_id: str) -> list[WorkspaceEntry]:
    async with get_pool().connection() as conn:
        cur = await conn.execute(
            """SELECT w.id, COALESCE(w.data->>'name', ''), m.role FROM memberships m
               JOIN workspaces w ON w.id = m.workspace_id
               WHERE m.user_id = %s ORDER BY m.opened_at DESC, w.id""",
            (user_id,),
        )
        rows = await cur.fetchall()
    return [WorkspaceEntry(id=r[0], name=r[1], role=r[2]) for r in rows]


# --- members (ticket 08) ----------------------------------------------------------------


class Member(BaseModel):
    user_id: str
    email: str
    role: Role


async def members_of(workspace_id: str) -> list[Member]:
    """Owners first, then editors, then viewers; by email within a role."""
    async with get_pool().connection() as conn:
        cur = await conn.execute(
            """SELECT u.id, u.email, m.role FROM memberships m JOIN users u ON u.id = m.user_id
               WHERE m.workspace_id = %s
               ORDER BY array_position(ARRAY['owner', 'editor', 'viewer'], m.role), u.email""",
            (workspace_id,),
        )
        rows = await cur.fetchall()
    return [Member(user_id=r[0], email=r[1], role=r[2]) for r in rows]


async def add_new_member(workspace_id: str, user_id: str, role: Role) -> bool:
    """False when the user is already a member (their role stays as it is)."""
    async with get_pool().connection() as conn:
        cur = await conn.execute(
            """INSERT INTO memberships (workspace_id, user_id, role) VALUES (%s, %s, %s)
               ON CONFLICT (workspace_id, user_id) DO NOTHING""",
            (workspace_id, user_id, role),
        )
        return cur.rowcount == 1


async def change_member(
    workspace_id: str, actor_id: str, user_id: str, new_role: Role | None
) -> None:
    """Give a member a new role, or remove them (None), when `check_member_change` allows it.

    The Workspace's membership rows stay locked until the change is written, so the actor's own
    role is the current one, and two owners who demote each other at the same moment cannot
    leave the Workspace without an owner.
    """
    async with get_pool().connection() as conn, conn.transaction():
        cur = await conn.execute(
            "SELECT user_id, role FROM memberships WHERE workspace_id = %s FOR UPDATE",
            (workspace_id,),
        )
        roles = {r[0]: r[1] for r in await cur.fetchall()}
        check_member_change(roles, actor_id, user_id, new_role)
        if new_role is None:
            await conn.execute(
                "DELETE FROM memberships WHERE workspace_id = %s AND user_id = %s",
                (workspace_id, user_id),
            )
        else:
            await conn.execute(
                "UPDATE memberships SET role = %s WHERE workspace_id = %s AND user_id = %s",
                (new_role, workspace_id, user_id),
            )
