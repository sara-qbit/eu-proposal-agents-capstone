"""Chat models and embeddings through OpenRouter, structured output and cost tracking."""

import logging
from collections.abc import Awaitable, Callable, Iterator
from contextlib import contextmanager, suppress
from contextvars import ContextVar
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
# for a wrong ID and 502/503 when providers fail. (429 is left out: it can be the account's
# own rate limit, which the fallback would only double.)
FALLBACK_STATUSES = {404, 502, 503}


class ModelFallback(BaseModel):
    chosen: str  # model key
    answered_by: str  # model key


# The fallbacks of one request: set by track_fallbacks(); graph nodes and tools run in tasks
# that copy the context, so they append to the same list.
_FALLBACKS: ContextVar[list[ModelFallback] | None] = ContextVar("model_fallbacks", default=None)


@contextmanager
def track_fallbacks() -> Iterator[list[ModelFallback]]:
    """Collect the model fallbacks of the calls made inside the block."""
    found: list[ModelFallback] = []
    token = _FALLBACKS.set(found)
    try:
        yield found
    finally:
        with suppress(ValueError):  # closed from another context (e.g. a GC'd generator)
            _FALLBACKS.reset(token)


def is_model_failure(exc: BaseException) -> bool:
    """The model itself is unavailable (not found or its providers fail): try another one."""
    if not isinstance(exc, openai.APIStatusError):
        return False
    if exc.status_code in FALLBACK_STATUSES:
        return True
    return exc.status_code == 400 and "not a valid model" in str(exc.message).lower()


def fallback_for(model_key: str) -> str | None:
    fallback = get_settings().fallback_model
    return fallback if fallback in MODELS and fallback != model_key else None


async def with_fallback[T](
    model_key: str | None, call: Callable[[str], Awaitable[T]]
) -> tuple[T, str]:
    """`call(key)` with the chosen model; on a model failure once more with the fallback.

    Returns the answer and the key of the model that gave it (for pricing and the notice).
    """
    key = resolve_model(model_key)
    try:
        return await call(key), key
    except openai.APIError as exc:
        fallback = fallback_for(key)
        if fallback is None or not is_model_failure(exc):
            raise
        log.warning("Model %s failed (%s); falling back to %s", key, exc, fallback)
    result = await call(fallback)
    found = _FALLBACKS.get()
    if found is not None:
        found.append(ModelFallback(chosen=key, answered_by=fallback))
    return result, fallback


def answered_by(model_key: str | None) -> str:
    """The model that answered for `model_key` in the tracked calls so far (for the cost log)."""
    key = resolve_model(model_key)
    found = _FALLBACKS.get() or []
    return next((f.answered_by for f in reversed(found) if f.chosen == key), key)


def fallback_notice(fallbacks: list[ModelFallback]) -> str:
    """'Opus 5.5 was unavailable, so Gemini answered instead.' (empty without fallbacks)"""
    pairs = list(dict.fromkeys((f.chosen, f.answered_by) for f in fallbacks))
    return " ".join(
        f"{MODELS[chosen].label} was unavailable, so {MODELS[used].label} answered instead."
        for chosen, used in pairs
    )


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
        max_retries=2,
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
