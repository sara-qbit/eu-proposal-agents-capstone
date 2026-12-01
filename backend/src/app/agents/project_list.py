"""📚 Project list (v1.5): what the consortium must take into account for the selected call.

Kept per call in the LangGraph Store, namespace ("workspace", <id>, "projects", <call>):
funded projects, CORDIS projects, other projects, and regulations or acts (e.g. the AI Act).
The consortium's own Funded Projects and publications (Best Idea tab), and this list, are
indexed into the knowledge base so agents can search them like any other source.
"""

import uuid
from typing import Literal

from pydantic import BaseModel, Field

from app.db.database import get_pool
from app.domain.workspace import Workspace
from app.graphs import runtime
from app.llm import Usage
from app.rag import DocIn, add_documents

Kind = Literal["funded", "cordis", "project", "regulation"]
KIND_LABEL = {
    "funded": "Funded project",
    "cordis": "CORDIS project",
    "project": "Other project or initiative",
    "regulation": "Regulation or act",
}
WORKSPACE_SOURCES = ["funded_project", "publication", "project_list"]


class ProjectItem(BaseModel):
    id: str = ""
    kind: Kind = "project"
    name: str = Field(min_length=1, max_length=200)
    note: str = Field(default="", max_length=600)  # how the consortium considers it
    added_by: Literal["user", "agent"] = "user"


def _ns(workspace_id: str, call: str) -> tuple[str, ...]:
    return ("workspace", workspace_id, "projects", call)


async def list_items(workspace_id: str, call: str) -> list[ProjectItem]:
    items = await runtime.store().asearch(_ns(workspace_id, call), limit=200)
    out = [ProjectItem.model_validate({**i.value, "id": i.key}) for i in items]
    return sorted(out, key=lambda x: (list(KIND_LABEL).index(x.kind), x.name.lower()))


async def add_item(workspace_id: str, call: str, item: ProjectItem) -> ProjectItem:
    item = item.model_copy(update={"id": item.id or uuid.uuid4().hex[:12]})
    await runtime.store().aput(_ns(workspace_id, call), item.id, item.model_dump(exclude={"id"}))
    return item


async def delete_item(workspace_id: str, call: str, item_id: str) -> None:
    await runtime.store().adelete(_ns(workspace_id, call), item_id)


def items_text(items: list[ProjectItem]) -> str:
    return "; ".join(
        f"{KIND_LABEL[x.kind]}: {x.name}" + (f" ({x.note})" if x.note else "") for x in items
    )


async def reindex(ws: Workspace) -> Usage:
    """Replace the workspace's own documents in the knowledge base (funded projects,
    publications and the selected call's Project list)."""
    async with get_pool().connection() as conn:
        await conn.execute(
            "DELETE FROM documents WHERE workspace_id = %s AND source = ANY(%s)",
            (ws.id, WORKSPACE_SOURCES),
        )
    docs = [
        DocIn(source="funded_project", ref=f"fp{p.id}", title=p.name, workspace_id=ws.id,
              text=f"{p.name}: {p.results or 'no details given'}",
              citation=f"Consortium's Funded Project: {p.name}")
        for p in ws.projects if p.name.strip()
    ]  # fmt: skip
    docs += [
        DocIn(source="publication", ref=f"pub{i}", title=line.strip()[:200], workspace_id=ws.id,
              text=line.strip(), citation=f"Consortium publication: {line.strip()[:200]}")
        for i, line in enumerate(ws.pubs.splitlines()) if line.strip()
    ]  # fmt: skip
    for item in await list_items(ws.id, ws.target) if runtime.ready() else []:
        docs.append(
            DocIn(source="project_list", ref=item.id, title=item.name, workspace_id=ws.id,
                  text=f"{KIND_LABEL[item.kind]}: {item.name}. {item.note}".strip(),
                  citation=f"Project list ({KIND_LABEL[item.kind]}): {item.name}")
        )  # fmt: skip
    return await add_documents(docs) if docs else Usage()
