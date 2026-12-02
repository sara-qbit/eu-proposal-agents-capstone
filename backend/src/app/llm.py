"""Chat models and embeddings through OpenRouter, structured output and cost tracking."""

import asyncio
import logging
from collections.abc import Awaitable, Callable, Iterator
from contextlib import contextmanager, suppress
from contextvars import ContextVar
from dataclasses import dataclass, field
from typing import Any

import openai
from langchain_core.messages import BaseMessage, HumanMessage, SystemMessage
from langchain_openai import ChatOpenAI, OpenAIEmbeddings
from pydantic import BaseModel, ValidationError

from app.config import DEFAULT_MODEL, EMBEDDING_MODEL, EMBEDDING_PRICE, MODELS, get_settings
from app.errors import ExternalAPIError, LLMOutputError, UserInputError

log = logging.getLogger(__name__)


class Usage(BaseModel):
    input_tokens: int = 0
    output_tokens: int = 0
    cost_usd: float = 0.0

    def add(self, other: "Usage") -> None:
        self.input_tokens += other.input_tokens
        self.output_tokens += other.output_tokens
        self.cost_usd += other.cost_usd


def resolve_model(model_key: str | None) -> str:
    key = model_key or DEFAULT_MODEL
    if key not in MODELS:
        raise UserInputError(f"Unknown model '{key}'.", field="model")
    return key


# --- fallback model -------------------------------------------------------------------------
# OpenRouter answers 404 when no provider serves the model, 400 "... is not a valid model ID"
# for a wrong ID and 502/503 when providers fail; a provider can also fail inside a stream that
# began with HTTP 200 (a plain `openai.APIError`). These switch to the fallback at once.
# Passing errors (timeouts, 429 rate limits, 500) are retried on the same model first; 429 can
# be the account's own limit, which the fallback would only double.
FALLBACK_STATUSES = {404, 502, 503}
RETRY_STATUSES = {408, 409, 429, 500, 504}
RETRIES = 2
RETRY_DELAY = 0.5  # seconds, doubled on each retry


class ModelFallback(BaseModel):
    chosen: str  # model key
    answered_by: str  # model key


@dataclass
class FallbackLog:
    """The model fallbacks of one request (see track_fallbacks)."""

    fallbacks: list[ModelFallback] = field(default_factory=list)
    unsent: list[str] = field(default_factory=list)  # notices not yet shown to the user

    def take_notices(self) -> list[str]:
        out, self.unsent = self.unsent, []
        return out

    @property
    def notice(self) -> str:
        """'Opus 5.5 is unavailable, so Gemini answers instead.' (empty without fallbacks)"""
        pairs = dict.fromkeys((f.chosen, f.answered_by) for f in self.fallbacks)
        return " ".join(fallback_notice(chosen, used) for chosen, used in pairs)

    failed: set[str] = field(default_factory=set)  # models not asked again in this request

    def answered_by(self, model_key: str | None) -> str:
        """The model that last answered for `model_key` (for the cost log)."""
        key = resolve_model(model_key)
        return next((f.answered_by for f in reversed(self.fallbacks) if f.chosen == key), key)


# Set by track_fallbacks(); graph nodes and tools run in tasks that copy the context, so they
# all write to the same log.
_FALLBACKS: ContextVar[FallbackLog | None] = ContextVar("model_fallbacks", default=None)


@contextmanager
def track_fallbacks() -> Iterator[FallbackLog]:
    """Collect the model fallbacks of the calls made inside the block. Within the block a model
    that failed is not asked again: later calls go straight to its fallback. Nested blocks
    share the outer block's log."""
    outer = _FALLBACKS.get()
    if outer is not None:
        yield outer
        return
    found = FallbackLog()
    token = _FALLBACKS.set(found)
    try:
        yield found
    finally:
        with suppress(ValueError):  # closed from another context (e.g. a GC'd generator)
            _FALLBACKS.reset(token)


def fallback_notice(chosen: str, used: str) -> str:
    return f"{MODELS[chosen].label} is unavailable, so {MODELS[used].label} answers instead."


def is_model_failure(exc: BaseException) -> bool:
    """The model itself is unavailable (not found or its providers fail): try another one."""
    if isinstance(exc, openai.APIStatusError):
        if exc.status_code in FALLBACK_STATUSES:
            return True
        return exc.status_code == 400 and "not a valid model" in str(exc.message).lower()
    return type(exc) is openai.APIError  # an error event inside the stream


def is_passing(exc: BaseException) -> bool:
    if isinstance(exc, openai.APIConnectionError):  # includes timeouts
        return True
    return isinstance(exc, openai.APIStatusError) and exc.status_code in RETRY_STATUSES


def fallback_chain(model_key: str) -> list[str]:
    """The models that answer in turn when `model_key` fails: the default model first (when
    another model was chosen), then the configured fallbacks."""
    chain = [DEFAULT_MODEL, *get_settings().fallback_models]
    return [m for m in dict.fromkeys(chain) if m in MODELS and m != model_key]


async def _with_retries[T](call: Callable[[str], Awaitable[T]], key: str) -> T:
    for attempt in range(RETRIES + 1):
        try:
            return await call(key)
        except openai.APIError as exc:
            if attempt == RETRIES or not is_passing(exc):
                raise
            log.info("Model %s: %s, retrying", key, exc)
            await asyncio.sleep(RETRY_DELAY * 2**attempt)
    raise AssertionError("unreachable")


async def with_fallback[T](
    model_key: str | None, call: Callable[[str], Awaitable[T]]
) -> tuple[T, str]:
    """`call(key)` with the chosen model; on a model failure once more with the fallback.

    Returns the answer and the key of the model that gave it (for pricing and the notice).
    """
    key = resolve_model(model_key)
    found = _FALLBACKS.get()
    failed = found.failed if found is not None else set()
    order = [m for m in [key, *fallback_chain(key)] if m not in failed] or [key]
    for i, model in enumerate(order):
        try:
            result = await _with_retries(call, model)
        except openai.APIError as exc:
            if i == len(order) - 1 or not is_model_failure(exc):
                raise
            failed.add(model)
            log.warning("Model %s failed (%s); falling back to %s", model, exc, order[i + 1])
            if found is not None:
                found.unsent.append(fallback_notice(model, order[i + 1]))
            continue
        if model != key and found is not None:
            found.fallbacks.append(ModelFallback(chosen=key, answered_by=model))
        return result, model
    raise AssertionError("unreachable")


def get_chat_model(model_key: str | None = None, *, temperature: float = 0.3) -> ChatOpenAI:
    settings = get_settings()
    option = MODELS[resolve_model(model_key)]
    kwargs = {}
    if option.supports_temperature:
        kwargs["temperature"] = temperature
    return ChatOpenAI(
        model=option.openrouter_id,
        api_key=settings.openrouter_api_key or "missing",
        base_url=settings.openrouter_base_url,
        timeout=90,
        max_retries=0,  # retries and fallback: with_fallback
        # only providers that support every parameter sent (tools, structured output)
        extra_body={"provider": {"require_parameters": True}},
        stream_usage=True,
        **kwargs,
    )


def get_embeddings() -> OpenAIEmbeddings:
    settings = get_settings()
    return OpenAIEmbeddings(
        model=EMBEDDING_MODEL,
        api_key=settings.openrouter_api_key or "missing",
        base_url=settings.openrouter_base_url,
        check_embedding_ctx_length=False,
    )


def usage_from_message(message: BaseMessage | None, model_key: str) -> Usage:
    meta = getattr(message, "usage_metadata", None) or {}
    option = MODELS[resolve_model(model_key)]
    tin, tout = int(meta.get("input_tokens", 0)), int(meta.get("output_tokens", 0))
    cost = tin / 1e6 * option.price_in + tout / 1e6 * option.price_out
    return Usage(input_tokens=tin, output_tokens=tout, cost_usd=cost)


async def structured_call[T: BaseModel](
    schema: type[T],
    system: str,
    user: str,
    *,
    model_key: str | None = None,
    retries: int = 1,
) -> tuple[T, Usage]:
    """One LLM call whose answer must be a `schema` instance (json_schema structured output)."""
    if not get_settings().llm_available:
        raise ExternalAPIError("openrouter", "No AI connection: the agents run in preview mode.")
    model_key = resolve_model(model_key)
    messages = [SystemMessage(system), HumanMessage(user)]

    async def ask(key: str) -> Any:
        llm = get_chat_model(key).with_structured_output(
            schema, method="json_schema", include_raw=True
        )
        return await llm.ainvoke(messages)

    usage = Usage()
    last_error = ""
    for _attempt in range(retries + 1):
        try:
            result, used = await with_fallback(model_key, ask)
        except openai.APIError as exc:
            raise ExternalAPIError(
                "openrouter", "The AI model is not responding, please try again.", detail=str(exc)
            ) from exc
        model_key = used  # a retry stays with the model that answered
        usage.add(usage_from_message(result.get("raw"), used))
        parsed = result.get("parsed")
        if isinstance(parsed, schema):
            return parsed, usage
        last_error = str(result.get("parsing_error") or "empty answer")
        log.warning("Structured output failed (%s), retrying", last_error)
    raise LLMOutputError(detail=last_error)


async def embed_texts(texts: list[str]) -> tuple[list[list[float]], Usage]:
    if not get_settings().llm_available:
        raise ExternalAPIError("openrouter", "No AI connection: embeddings are unavailable.")
    try:
        vectors = await get_embeddings().aembed_documents([t[:8000] for t in texts])
    except (openai.APIError, ValidationError) as exc:
        raise ExternalAPIError(
            "openrouter", "The embedding service is not responding.", detail=str(exc)
        ) from exc
    approx_tokens = sum(len(t[:8000]) for t in texts) // 4
    return vectors, Usage(
        input_tokens=approx_tokens, cost_usd=approx_tokens / 1e6 * EMBEDDING_PRICE
    )
