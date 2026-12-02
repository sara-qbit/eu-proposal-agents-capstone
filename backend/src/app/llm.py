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
from langchain_core.outputs import ChatGenerationChunk
from langchain_openai import ChatOpenAI, OpenAIEmbeddings
from pydantic import BaseModel, ValidationError

from app import model_checks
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
        """E.g. 'gpt-6-luna is unavailable, so Gemini 2.5 Flash Lite answers instead.'"""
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


def unusable_notice(model: str, used: str) -> str:
    return (
        f"{MODELS[model].label} gave an unusable answer, so {MODELS[used].label} answers instead."
    )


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
    another model was chosen), then the configured fallbacks, without those the model check
    found missing on OpenRouter."""
    missing = set(model_checks.latest_report().missing)
    chain = [DEFAULT_MODEL, *get_settings().fallback_models]
    return [m for m in dict.fromkeys(chain) if m in MODELS and m != model_key and m not in missing]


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
    model_key: str | None, call: Callable[[str], Awaitable[T]], *, fallback: bool = True
) -> tuple[T, str]:
    """`call(key)` with the chosen model; when it is unavailable, with the next model of the
    fallback chain. A fallback model whose answer is unusable (`call` raises LLMOutputError)
    also passes on to the next one; the chosen model's does not. `fallback=False` (the safety
    check) asks only the chosen model.

    Returns the answer and the key of the model that gave it (for pricing and the notice).
    """
    key = resolve_model(model_key)
    found = _FALLBACKS.get()
    failed = found.failed if found is not None else set()
    if fallback:
        order = [m for m in [key, *fallback_chain(key)] if m not in failed] or [key]
    else:
        order = [key]
    for i, model in enumerate(order):
        last = i == len(order) - 1
        try:
            result = await _with_retries(call, model)
        except openai.APIError as exc:
            if not is_model_failure(exc) or not fallback:  # the safety check stays put
                raise
            failed.add(model)
            if last:
                raise
            log.warning("Model %s failed (%s); falling back to %s", model, exc, order[i + 1])
            if found is not None:
                found.unsent.append(fallback_notice(model, order[i + 1]))
            continue
        except LLMOutputError as exc:
            if model == key or last:
                raise
            log.warning("Model %s: unusable answer (%s); passing on to %s",
                        model, exc.detail, order[i + 1])  # fmt: skip
            if found is not None:
                found.unsent.append(unusable_notice(model, order[i + 1]))
            continue
        if model != key and found is not None:
            found.fallbacks.append(ModelFallback(chosen=key, answered_by=model))
        return result, model
    raise AssertionError("unreachable")


class OpenRouterChat(ChatOpenAI):
    """ChatOpenAI that keeps the cost OpenRouter sends in the last piece of a streamed answer
    (`usage.cost`); LangChain drops it. No extra request to OpenRouter."""

    def _convert_chunk_to_generation_chunk(
        self, chunk: dict, default_chunk_class: type, base_generation_info: dict | None
    ) -> ChatGenerationChunk | None:
        piece = super()._convert_chunk_to_generation_chunk(
            chunk, default_chunk_class, base_generation_info
        )
        cost = (chunk.get("usage") or {}).get("cost")
        if piece is not None and isinstance(cost, int | float):
            piece.message.response_metadata["token_usage"] = {"cost": float(cost)}
        return piece


def get_chat_model(
    model_key: str | None = None, *, temperature: float = 0.3, **client: Any
) -> ChatOpenAI:
    """`client`: extra ChatOpenAI arguments (tests pass a fake `http_async_client`)."""
    settings = get_settings()
    option = MODELS[resolve_model(model_key)]
    kwargs = {}
    if option.supports_temperature:
        kwargs["temperature"] = temperature
    provider: dict[str, Any] = {}
    if option.require_parameters:
        provider["require_parameters"] = True
    if option.provider_sort:
        provider["sort"] = option.provider_sort  # e.g. "price": the cheapest provider first
    return OpenRouterChat(
        model=option.openrouter_id,
        api_key=settings.openrouter_api_key or "missing",
        base_url=settings.openrouter_base_url,
        timeout=90,
        max_retries=0,  # retries and fallback: with_fallback
        # usage.include: OpenRouter returns what each call really cost
        extra_body={"provider": provider, "usage": {"include": True}},
        stream_usage=True,
        **kwargs,
        **client,
    )


def get_embeddings() -> OpenAIEmbeddings:
    settings = get_settings()
    return OpenAIEmbeddings(
        model=EMBEDDING_MODEL,
        api_key=settings.openrouter_api_key or "missing",
        base_url=settings.openrouter_base_url,
        check_embedding_ctx_length=False,
    )


def reported_cost(message: BaseMessage | None) -> float | None:
    """The cost OpenRouter reported for the call (USD), when it did."""
    meta = getattr(message, "response_metadata", None) or {}
    cost = (meta.get("token_usage") or {}).get("cost")
    return float(cost) if isinstance(cost, int | float) else None


def usage_from_message(message: BaseMessage | None, model_key: str) -> Usage:
    """Tokens and cost of one call: the cost OpenRouter reported, else the configured prices."""
    meta = getattr(message, "usage_metadata", None) or {}
    option = MODELS[resolve_model(model_key)]
    tin, tout = int(meta.get("input_tokens", 0)), int(meta.get("output_tokens", 0))
    cost = reported_cost(message)
    if cost is None:
        cost = tin / 1e6 * option.price_in + tout / 1e6 * option.price_out
    return Usage(input_tokens=tin, output_tokens=tout, cost_usd=cost)


async def structured_call[T: BaseModel](
    schema: type[T],
    system: str,
    user: str,
    *,
    model_key: str | None = None,
    retries: int = 1,
    fallback: bool = True,
) -> tuple[T, Usage]:
    """One LLM call whose answer must be a `schema` instance (json_schema structured output).

    Each model gets `retries` more tries when its answer does not fit the schema.
    `fallback=False` asks only the chosen model (the safety check)."""
    if not get_settings().llm_available:
        raise ExternalAPIError("openrouter", "No AI connection: the agents run in preview mode.")
    messages = [SystemMessage(system), HumanMessage(user)]
    usage = Usage()

    async def ask(key: str) -> T:
        llm = get_chat_model(key).with_structured_output(
            schema, method="json_schema", include_raw=True
        )
        last_error = ""
        for _attempt in range(retries + 1):
            result = await llm.ainvoke(messages)
            usage.add(usage_from_message(result.get("raw"), key))
            parsed = result.get("parsed")
            if isinstance(parsed, schema):
                return parsed
            last_error = str(result.get("parsing_error") or "empty answer")
            log.warning("Structured output failed (%s), retrying", last_error)
        raise LLMOutputError(detail=f"{key}: {last_error}")

    try:
        parsed, _ = await with_fallback(model_key, ask, fallback=fallback)
    except openai.APIError as exc:
        raise ExternalAPIError(
            "openrouter", "The AI model is not responding, please try again.", detail=str(exc)
        ) from exc
    return parsed, usage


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
