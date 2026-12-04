"""Privacy (ticket 10): an owner chooses whether the Workspace's agent runs are traced in
LangSmith (off by default, always redacted), and can delete the Workspace with all its data."""

from fastapi import APIRouter
from pydantic import BaseModel

from app import tracing
from app.api.auth import CurrentMembership, require_owner
from app.db import repositories as repo
from app.errors import OWNER_ONLY_DELETE, OWNER_ONLY_PRIVACY
from app.graphs import runtime

router = APIRouter(prefix="/api/workspaces/{workspace_id}")


class Privacy(BaseModel):
    share_traces: bool
    tracing_available: bool  # LangSmith is configured on this server


class PrivacyChange(BaseModel):
    share_traces: bool


async def _privacy(workspace_id: str) -> Privacy:
    return Privacy(
        share_traces=await repo.traces_shared(workspace_id),
        tracing_available=tracing.available(),
    )


@router.get("/privacy")
async def get_privacy(workspace_id: str, me: CurrentMembership) -> Privacy:
    return await _privacy(workspace_id)


@router.put("/privacy")
async def set_privacy(workspace_id: str, body: PrivacyChange, me: CurrentMembership) -> Privacy:
    require_owner(me, OWNER_ONLY_PRIVACY)
    await repo.set_traces_shared(workspace_id, body.share_traces)
    return await _privacy(workspace_id)


@router.delete("")
async def delete_workspace(workspace_id: str, me: CurrentMembership) -> dict:
    """The Workspace and all its data: members, share links, knowledge documents, usage,
    memories, Project lists, chats and paused runs.

    LangGraph's data goes first: if the rows cannot be deleted after it, the Workspace is still
    listed and the owner deletes it again; the other order could leave memories nobody can reach."""
    require_owner(me, OWNER_ONLY_DELETE)
    await runtime.forget_workspace(workspace_id)
    await repo.delete_workspace(workspace_id)
    return {"ok": True}
