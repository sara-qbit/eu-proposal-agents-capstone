"""Record and replay the answers the app gets from outside: the LLM (`structured_call` and the
tool-calling chat model), the embeddings, OpenAlex and the agents' tools.

`boundaries(recording)` swaps these in every `app.*` and `eval.*` module for the length of the
block. A live recording (`Recording(live=True)`) calls the real services and keeps what they
answered; a replayed one gives the kept answers back in the same order, so the regression suite
runs the app's own code offline. A replay that asks for something the recording does not hold
raises ReplayMismatch: the case must be recorded again.
"""

import base64
import hashlib
import sys
from collections.abc import Callable, Iterator
from contextlib import contextmanager
from typing import Any

import numpy as np
from langchain_core.messages import AIMessage
from pydantic import BaseModel

from app import llm
from app.clients.openalex import CoordinatedProject, OpenAlexClient
from app.db import repositories
from app.llm import Usage

RERECORD = "re-record the case with `uv run --group eval python -m eval.live`"


class ReplayMismatch(AssertionError):
    """The replayed code asked for an answer the recording does not hold."""

    def __init__(self, what: str):
        super().__init__(f"{what}: {RERECORD}")


def text_key(text: str) -> str:
    return hashlib.sha1(text[:8000].encode("utf-8")).hexdigest()[:16]


def pack(vector: list[float]) -> str:
    """A vector as base64 float16 (4 KB for text-embedding-3-small instead of 30 KB of JSON)."""
    return base64.b64encode(np.asarray(vector, dtype="<f2").tobytes()).decode("ascii")


def unpack(text: str) -> list[float]:
    return np.frombuffer(base64.b64decode(text), dtype="<f2").astype(float).tolist()


class Recording:
    """One case's answers from outside, by boundary, in the order they were given."""

    def __init__(
        self, data: dict | None = None, *, live: bool = False, vectors: dict | None = None
    ):
        """`vectors`: text key -> packed embedding, shared by all recorded cases."""
        self.live = live
        self.calls: dict[str, list[dict]] = {k: list(v) for k, v in (data or {}).items()}
        self.vectors: dict[str, str] = vectors if vectors is not None else {}
        self._next: dict[str, int] = {}
        self._used: dict[str, set[int]] = {}
        self.usage = Usage()  # what a live recording cost

    def add(self, name: str, entry: dict) -> None:
        self.calls.setdefault(name, []).append(entry)

    def take(self, name: str, kind: str = "") -> dict:
        i = self._next.get(name, 0)
        entries = self.calls.get(name) or []
        if i >= len(entries):
            raise ReplayMismatch(f"no recorded answer {i + 1} for {name} {kind}".strip())
        entry = entries[i]
        if kind and entry.get("schema", kind) != kind:
            raise ReplayMismatch(f"{name} answer {i + 1} is a {entry.get('schema')}, not {kind}")
        self._next[name] = i + 1
        return entry

    def take_matching(self, name: str, wanted: dict) -> dict:
        """The first answer of `name` not given back yet whose keys match `wanted`: tools the
        agent calls in parallel finish in any order (ticket 24)."""
        used = self._used.setdefault(name, set())
        for i, entry in enumerate(self.calls.get(name) or []):
            if i not in used and all(entry.get(k) == v for k, v in wanted.items()):
                used.add(i)
                self._next[name] = len(used)
                return entry
        raise ReplayMismatch(f"no recorded answer for {name} {wanted}")

    def taken(self, name: str) -> list[dict]:
        """The entries of `name` given back (or recorded) so far."""
        entries = self.calls.get(name) or []
        return entries if self.live else entries[: self._next.get(name, 0)]

    def add_vectors(self, texts: list[str], vectors: list[list[float]]) -> None:
        for text, vector in zip(texts, vectors, strict=True):
            self.vectors[text_key(text)] = pack(vector)

    def vector(self, text: str) -> list[float]:
        packed = self.vectors.get(text_key(text))
        if packed is None:
            raise ReplayMismatch(f"no recorded embedding for {text[:60]!r}")
        return unpack(packed)

    def to_json(self) -> dict:
        return dict(self.calls)


# --- the replaced functions -----------------------------------------------------------------


def _structured_call(rec: Recording, real: Callable) -> Callable:
    async def call(schema: type[BaseModel], system: str, user: str, **kwargs: Any):
        if rec.live:
            out, usage = await real(schema, system, user, **kwargs)
            rec.usage.add(usage)
            rec.add("structured_call", {"schema": schema.__name__,
                                        "model": kwargs.get("model_key"),
                                        "output": out.model_dump(mode="json")})  # fmt: skip
            return out, usage
        entry = rec.take("structured_call", schema.__name__)
        return schema.model_validate(entry["output"]), Usage()

    return call


def _embed_texts(rec: Recording, real: Callable) -> Callable:
    async def embed(texts: list[str]):
        if rec.live:
            vectors, usage = await real(texts)
            rec.usage.add(usage)
            rec.add_vectors(texts, vectors)
            # the replay uses float16 vectors: the live run ranks with the same ones
            return [rec.vector(t) for t in texts], usage
        return [rec.vector(t) for t in texts], Usage()

    return embed


def _message_entry(message: AIMessage) -> dict:
    content = message.content if isinstance(message.content, str) else ""
    calls = [{"name": c["name"], "args": c["args"], "id": c.get("id") or f"call_{i}"}
             for i, c in enumerate(message.tool_calls or [])]  # fmt: skip
    return {"content": content, "tool_calls": calls}


class _Structured:
    def __init__(self, rec: Recording, schema: type[BaseModel], real: Any = None):
        self.rec, self.schema, self.real = rec, schema, real

    async def ainvoke(self, messages, config=None, **kwargs):
        if self.rec.live:
            out = await self.real.ainvoke(messages, config, **kwargs)
            self.rec.usage.add(llm.usage_from_message(out.get("raw"), "gpt-6-luna"))
            parsed = out.get("parsed")
            self.rec.add("chat_structured", {
                "schema": self.schema.__name__,
                "output": parsed.model_dump(mode="json") if isinstance(parsed, BaseModel) else None,
                "error": str(out.get("parsing_error") or ""),
            })  # fmt: skip
            return out
        entry = self.rec.take("chat_structured", self.schema.__name__)
        parsed = None if entry["output"] is None else self.schema.model_validate(entry["output"])
        return {"raw": AIMessage(""), "parsed": parsed, "parsing_error": entry.get("error")}


class Chat:
    """The tool-calling chat model of the agents' graphs."""

    def __init__(self, rec: Recording, real: Any = None):
        self.rec, self.real = rec, real

    def bind_tools(self, tools, **kwargs):
        return Chat(self.rec, self.real.bind_tools(tools, **kwargs) if self.rec.live else None)

    async def ainvoke(self, messages, config=None, **kwargs):
        if self.rec.live:
            message = await self.real.ainvoke(messages, config, **kwargs)
            self.rec.usage.add(llm.usage_from_message(message, "gpt-6-luna"))
            self.rec.add("chat", _message_entry(message))
            return message
        entry = self.rec.take("chat")
        return AIMessage(entry["content"], tool_calls=entry["tool_calls"])

    def with_structured_output(self, schema, **kwargs):
        real = self.real.with_structured_output(schema, **kwargs) if self.rec.live else None
        return _Structured(self.rec, schema, real)


def _get_chat_model(rec: Recording, real: Callable) -> Callable:
    def get(model_key: str | None = None, **kwargs: Any) -> Chat:
        return Chat(rec, real(model_key, **kwargs) if rec.live else None)

    return get


# External data the agents read (not the LLM): kept as JSON, typed again on replay.
METHODS: dict[str, tuple[type, str, Callable[[Any], Any], Callable[[Any], Any]]] = {
    "openalex.coordinated_projects": (
        OpenAlexClient, "coordinated_projects",
        lambda out: [p.model_dump(mode="json") for p in out],
        lambda data: [CoordinatedProject.model_validate(p) for p in data],
    ),
    "openalex.homepages": (OpenAlexClient, "homepages", dict, dict),
    "openalex.work_titles": (OpenAlexClient, "work_titles", list, list),  # cited papers (24)
}  # fmt: skip
# Database reads that depend on what the replaced tools would have stored.
FUNCTIONS: dict[str, tuple[Any, str]] = {
    "repo.fetched_paper": (repositories, "fetched_paper"),  # papers search_papers stored (24)
}


def _method(rec: Recording, name: str, real: Callable, dump: Callable, load: Callable):
    async def call(self, *args: Any):
        if rec.live:
            out = await real(self, *args)
            rec.add(name, {"args": list(args), "output": dump(out)})
            return out
        entry = rec.take(name)
        if entry["args"] != list(args):
            raise ReplayMismatch(f"{name} was asked {list(args)}, recorded {entry['args']}")
        return load(entry["output"])

    return call


def _function(rec: Recording, name: str, real: Callable) -> Callable:
    async def call(*args: Any):
        if rec.live:
            out = await real(*args)
            rec.add(name, {"args": list(args), "output": out})
            return out
        entry = rec.take(name)
        if entry["args"] != list(args):
            raise ReplayMismatch(f"{name} was asked {list(args)}, recorded {entry['args']}")
        return entry["output"]

    return call


def _tool(rec: Recording, name: str, real: Callable) -> Callable:
    """An agent tool: live, the real one runs in the run's agent context."""

    async def run(**args: Any) -> str:
        if rec.live:
            out = str(await real(**args))
            rec.add("tool", {"name": name, "args": args, "output": out})
            return out
        try:  # the same tool and arguments first (tools run in parallel), else the same tool
            return rec.take_matching("tool", {"name": name, "args": args})["output"]
        except ReplayMismatch:
            return rec.take_matching("tool", {"name": name})["output"]

    return run


def agent_tools() -> list:
    from app.tools import agent_tools as T

    return list({id(t): t for t in T.SEA_TOOLS + T.ARXIV_TOOLS + T.PM_TOOLS}.values())


@contextmanager
def boundaries(rec: Recording) -> Iterator[Recording]:
    """Swap the boundaries for the block; app.llm itself keeps the real ones (structured_call
    uses get_chat_model inside)."""
    real = {
        "structured_call": llm.structured_call,
        "embed_texts": llm.embed_texts,
        "get_chat_model": llm.get_chat_model,
    }
    fakes = {
        "structured_call": _structured_call(rec, llm.structured_call),
        "embed_texts": _embed_texts(rec, llm.embed_texts),
        "get_chat_model": _get_chat_model(rec, llm.get_chat_model),
    }
    swapped: list[tuple[Any, str, Any]] = []
    for mod_name, module in list(sys.modules.items()):
        if not mod_name.startswith(("app.", "eval.")) or mod_name in ("app.llm", __name__):
            continue
        for attr, fn in real.items():
            if getattr(module, attr, None) is fn:
                swapped.append((module, attr, fn))
                setattr(module, attr, fakes[attr])
    for name, (cls, attr, dump, load) in METHODS.items():
        original = getattr(cls, attr)
        swapped.append((cls, attr, original))
        setattr(cls, attr, _method(rec, name, original, dump, load))
    for name, (module, attr) in FUNCTIONS.items():
        original = getattr(module, attr)
        swapped.append((module, attr, original))
        setattr(module, attr, _function(rec, name, original))
    for tool in agent_tools():  # the graphs' ToolNodes hold these same objects
        swapped.append((tool, "coroutine", tool.coroutine))
        tool.coroutine = _tool(rec, tool.name, tool.coroutine)
    try:
        yield rec
    finally:
        for owner, attr, original in reversed(swapped):
            setattr(owner, attr, original)
