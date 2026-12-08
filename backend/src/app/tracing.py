"""LangSmith tracing, opt-in per Workspace and redacted (ticket 10).

A trace shows how the agents worked (model, tokens, cost, latency, which tools ran), never what
they worked on: proposal texts, the idea, consortium and partner data and budget figures are
replaced with a placeholder before anything leaves the server.

Redaction keeps by allowlist, so a field added later is hidden until someone names it here.
"""

import re
from collections.abc import AsyncIterator, Iterator
from contextlib import aclosing, contextmanager
from functools import lru_cache
from typing import Any

import langsmith
from langsmith import Client

from app.config import get_settings

REDACTED = "[redacted]"

# Values under these keys are mechanics, kept whole wherever they appear. Token counts and the
# model's cost are kept only inside these usage blocks: a bare "cost" can be a budget figure.
# "id" holds message, tool-call and run IDs, partner numbers and public EU call identifiers.
_KEEP = {
    "model", "model_name", "usage", "usage_metadata", "token_usage", "finish_reason",
    "id", "tool_call_id", "lc",
    "thread_id", "checkpoint_ns", "run_attempt", "revision_id",  # run metadata
}  # fmt: skip
_KEEP_PREFIXES = ("ls_", "langgraph_")  # LangSmith's and LangGraph's own run metadata
# Kept only when the value is one of these (a partner's "type" is partner data).
_KINDS = {
    "type": {
        "human", "ai", "system", "tool", "function", "chat", "remove", "constructor",
        "tool_call", "tool_call_chunk", "AIMessageChunk", "HumanMessageChunk",
    },
    "role": {"user", "assistant", "system", "tool"},
}  # fmt: skip
_ERROR_KIND = re.compile(r"[A-Za-z_][\w.]*")


def _is_tool_call(d: dict) -> bool:
    """A tool call or a tool's reply: its "name" is the tool's name, not content."""
    return "args" in d or "arguments" in d or "tool_call_id" in d


def _kept(parent: dict, key: str, item: Any) -> bool:
    """Whether `parent[key]` is mechanics and is sent as it is."""
    if key in _KEEP or key.startswith(_KEEP_PREFIXES):
        return True
    if key == "name":
        return _is_tool_call(parent)
    return key in _KINDS and isinstance(item, str) and item in _KINDS[key]


def redact(value: Any) -> Any:
    """`value` with every text, number and flag replaced by `REDACTED`, except the mechanics."""
    if isinstance(value, dict):
        out = {}
        for key, item in value.items():
            if _kept(value, key, item):
                out[key] = item
            elif key == "error" and isinstance(item, str):
                kind = _ERROR_KIND.match(item)
                out[key] = f"{kind.group(0)}: {REDACTED}" if kind else REDACTED
            else:
                out[key] = redact(item)
        return out
    if isinstance(value, list | tuple):
        return [redact(item) for item in value]
    if value is None or value == "":
        return value
    return REDACTED


# --- the client and the per-Workspace switch --------------------------------------------------


def available() -> bool:
    """LangSmith is configured on this server (a Workspace's opt-in has an effect)."""
    s = get_settings()
    return bool(s.langsmith_api_key and s.langsmith_tracing)


@lru_cache
def trace_client() -> Client:
    """The only client that sends traces: every run passes the redaction first."""
    s = get_settings()
    return Client(
        api_url=s.langsmith_endpoint or None,
        api_key=s.langsmith_api_key,
        workspace_id=s.langsmith_workspace_id or None,
        anonymizer=redact,  # inputs, outputs, errors and run metadata
    )


def configure() -> None:
    """At startup: nothing is traced unless a Workspace's run turns it on (also when the
    environment sets LANGSMITH_TRACING)."""
    langsmith.configure(enabled=False)


@contextmanager
def workspace_tracing(shared: bool) -> Iterator[None]:
    """Trace the runs inside when the Workspace shares traces and LangSmith is configured;
    otherwise switch tracing off explicitly."""
    if not (shared and available()):
        with langsmith.tracing_context(enabled=False):
            yield
        return
    with langsmith.tracing_context(
        enabled=True, client=trace_client(), project_name=get_settings().langsmith_project
    ):
        yield


async def traced_stream(shared: bool, events: AsyncIterator[dict]) -> AsyncIterator[dict]:
    """An agent run's event stream, traced (or not) as its Workspace chose."""
    with workspace_tracing(shared):
        async with aclosing(events):  # a closed stream closes the run in this context (C15)
            async for event in events:
                yield event
