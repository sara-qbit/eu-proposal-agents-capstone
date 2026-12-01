"""Chat models and embeddings through OpenRouter, structured output and cost tracking."""

import logging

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
    llm = get_chat_model(model_key).with_structured_output(
        schema, method="json_schema", include_raw=True
    )
    messages = [SystemMessage(system), HumanMessage(user)]
    usage = Usage()
    last_error = ""
    for _attempt in range(retries + 1):
        try:
            result = await llm.ainvoke(messages)
        except openai.APIError as exc:
            raise ExternalAPIError(
                "openrouter", "The AI model is not responding, please try again.", detail=str(exc)
            ) from exc
        usage.add(usage_from_message(result.get("raw"), model_key))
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
