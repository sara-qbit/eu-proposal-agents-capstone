"""RAG over PostgreSQL + pgvector: one `documents` table, hybrid search with reciprocal rank fusion.

Calls, papers and CORDIS Projects are global (workspace_id = ''); Funded Projects and
publications belong to one Workspace. Content hashes stop the same text being embedded twice.
"""

import logging

import numpy as np
from pydantic import BaseModel

from app.config import get_settings
from app.db import repositories as repo
from app.db.database import get_pool
from app.errors import AppError
from app.llm import Usage, embed_texts

log = logging.getLogger(__name__)
CHUNK_CHARS = 3200  # ~800 tokens
OVERLAP_CHARS = 400  # ~100 tokens
RRF_K = 60


class DocIn(BaseModel):
    source: str  # call | paper | arxiv | cordis | funded_project | publication | project_list
    ref: str
    title: str
    text: str
    citation: str = ""
    url: str = ""
    workspace_id: str = ""


class Hit(BaseModel):
    source: str
    ref: str
    title: str
    citation: str
    url: str
    chunk: str
    score: float


def chunk_text(text: str) -> list[str]:
    text = text.strip()
    if len(text) <= CHUNK_CHARS:
        return [text] if text else []
    chunks, start = [], 0
    while start < len(text):
        end = min(len(text), start + CHUNK_CHARS)
        if end < len(text):
            cut = text.rfind(" ", start + CHUNK_CHARS // 2, end)
            end = cut if cut > 0 else end
        chunks.append(text[start:end].strip())
        if end >= len(text):
            break
        start = end - OVERLAP_CHARS
    return chunks


async def add_documents(docs: list[DocIn]) -> Usage:
    """Insert new chunks (deduplicated by content hash) and embed them (write-through)."""
    usage = Usage()
    new_rows: list[tuple[int, str]] = []
    async with get_pool().connection() as conn:
        for doc in docs:
            for chunk in chunk_text(doc.text):
                cur = await conn.execute(
                    """INSERT INTO documents (content_hash, workspace_id, source, ref, title,
                       citation, url, chunk) VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
                       ON CONFLICT (content_hash, workspace_id) DO NOTHING RETURNING id""",
                    (
                        repo.content_hash(doc.source + doc.ref + chunk),
                        doc.workspace_id,
                        doc.source,
                        doc.ref,
                        doc.title[:500],
                        doc.citation[:1000],
                        doc.url,
                        chunk,
                    ),
                )
                row = await cur.fetchone()
                if row:
                    new_rows.append((row[0], f"{doc.title}\n{chunk}"))
    if not new_rows or not get_settings().llm_available:
        return usage
    try:
        for i in range(0, len(new_rows), 64):
            batch = new_rows[i : i + 64]
            vectors, u = await embed_texts([t for _, t in batch])
            usage.add(u)
            async with get_pool().connection() as conn:
                for (doc_id, _), vec in zip(batch, vectors, strict=True):
                    await conn.execute(
                        "UPDATE documents SET embedding = %s WHERE id = %s", (np.array(vec), doc_id)
                    )
    except AppError as exc:  # keyword search still works without embeddings
        log.warning("Embedding skipped: %s", exc.user_message)
    return usage


async def search_knowledge(
    query: str,
    workspace_id: str,
    *,
    sources: list[str] | None = None,
    k: int = 6,
    call_id: str | None = None,
) -> tuple[list[Hit], Usage]:
    """Hybrid search: pgvector top 20 + full-text top 20, merged by reciprocal rank fusion.
    With `call_id`, call texts are limited to that call ("" = no call texts at all)."""
    usage = Usage()
    where = "(workspace_id = '' OR workspace_id = %(ws)s)"
    params: dict = {"ws": workspace_id, "q": query}
    if call_id is not None:
        where += " AND (source <> 'call' OR ref = %(call)s)"
        params["call"] = call_id
    if sources:
        where += " AND source = ANY(%(sources)s)"
        params["sources"] = sources
    ranked: dict[int, float] = {}
    rows: dict[int, tuple] = {}
    cols = "id, source, ref, title, citation, url, chunk"
    async with get_pool().connection() as conn:
        cur = await conn.execute(
            f"""SELECT {cols} FROM documents WHERE {where}
                AND tsv @@ websearch_to_tsquery('english', %(q)s)
                ORDER BY ts_rank(tsv, websearch_to_tsquery('english', %(q)s)) DESC LIMIT 20""",
            params,
        )
        for rank, row in enumerate(await cur.fetchall()):
            rows[row[0]] = row
            ranked[row[0]] = ranked.get(row[0], 0) + 1 / (RRF_K + rank + 1)
    if get_settings().llm_available:
        try:
            [qvec], u = await embed_texts([query])
            usage.add(u)
            params["v"] = np.array(qvec)
            async with get_pool().connection() as conn:
                cur = await conn.execute(
                    f"""SELECT {cols} FROM documents WHERE {where} AND embedding IS NOT NULL
                        ORDER BY embedding <=> %(v)s LIMIT 20""",
                    params,
                )
                for rank, row in enumerate(await cur.fetchall()):
                    rows[row[0]] = row
                    ranked[row[0]] = ranked.get(row[0], 0) + 1 / (RRF_K + rank + 1)
        except AppError as exc:
            log.warning("Vector search skipped: %s", exc.user_message)
    best = sorted(ranked.items(), key=lambda kv: kv[1], reverse=True)[:k]
    hits = [
        Hit(
            source=rows[i][1],
            ref=rows[i][2],
            title=rows[i][3],
            citation=rows[i][4],
            url=rows[i][5],
            chunk=rows[i][6],
            score=round(score, 4),
        )
        for i, score in best
    ]
    return hits, usage
