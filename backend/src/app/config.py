"""Settings loaded from backend/.env through Pydantic Settings. Keys never leave the backend."""

from functools import lru_cache
from pathlib import Path

from pydantic import BaseModel
from pydantic_settings import BaseSettings, SettingsConfigDict

BACKEND_DIR = Path(__file__).resolve().parents[2]


class ModelOption(BaseModel):
    """A chat model: an entry of the Overview model selector, or a fallback-only model."""

    key: str
    label: str
    openrouter_id: str
    price_in: float  # USD per 1M input tokens
    price_out: float  # USD per 1M output tokens
    supports_temperature: bool = True
    selectable: bool = True  # False: only answers as a fallback, not in the selector
    provider_sort: str = ""  # OpenRouter provider order, e.g. "price": the cheapest first
    # only providers that support every parameter sent (tools, structured output); set it only
    # where some providers lack them: on gpt-6-luna it leaves no endpoint at all (404, live)
    require_parameters: bool = False


MODELS: dict[str, ModelOption] = {
    m.key: m
    for m in [
        ModelOption(
            key="gpt-6-luna",
            label="gpt-6-luna",
            openrouter_id="openai/gpt-6-luna",
            price_in=0.10,
            price_out=0.50,
            provider_sort="price",  # the user's choice: always its cheapest provider
        ),
        ModelOption(
            key="opus-5.5",
            label="Opus 5.5",
            openrouter_id="anthropic/claude-opus-5.5",
            price_in=4.0,
            price_out=20.0,
            supports_temperature=False,
        ),
        ModelOption(
            key="gemini",
            label="Gemini",
            openrouter_id="google/gemini-3.5-flash-lite",
            price_in=0.30,
            price_out=2.50,
        ),
        ModelOption(
            key="llama",
            label="Llama",
            openrouter_id="meta-llama/llama-4-scout",
            price_in=0.10,
            price_out=0.30,
        ),
        # fallback-only: the cheapest models with tool calls and structured output (2026-12)
        ModelOption(
            key="mistral-nemo",
            label="Mistral Nemo",
            openrouter_id="mistralai/mistral-nemo",
            price_in=0.029,
            price_out=0.03,
            selectable=False,
            require_parameters=True,  # only 3 of its 6 providers have tools + structured output
        ),
        ModelOption(
            key="solar-mini",
            label="Solar Mini",
            openrouter_id="upstage/solar-mini-4-5",
            price_in=0.01,
            price_out=0.04,
            selectable=False,
        ),
    ]
}
DEFAULT_MODEL = "gpt-6-luna"
EMBEDDING_MODEL = "openai/text-embedding-3-small"
EMBEDDING_DIMS = 1536
EMBEDDING_PRICE = 0.02  # USD per 1M tokens


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=BACKEND_DIR / ".env", env_file_encoding="utf-8", extra="ignore"
    )

    openrouter_api_key: str = ""
    openrouter_base_url: str = "https://openrouter.ai/api/v1"
    # When the chosen model fails with model-not-found or a provider error, these answer in turn
    # (keys in MODELS; empty = no fallback): the cheapest first, Gemini last. gpt-6-luna, the
    # default, always comes first when another model was chosen. In .env: a JSON list.
    fallback_models: list[str] = ["solar-mini", "mistral-nemo", "gemini"]

    langsmith_tracing: bool = False
    langsmith_api_key: str = ""
    langsmith_project: str = "eu-proposal-agents"
    # EU accounts: https://eu.api.smith.langchain.com (empty = LangSmith default, US)
    langsmith_endpoint: str = ""
    langsmith_workspace_id: str = ""

    database_url: str = ""
    pgdata_dir: Path = BACKEND_DIR / ".pgdata"

    sedia_api_key: str = "SEDIA"
    portal_search_url: str = "https://api.tech.ec.europa.eu/search-api/prod/rest/search"
    portal_topic_url: str = (
        "https://ec.europa.eu/info/funding-tenders/opportunities/data/topicDetails/{id}.json"
    )
    openalex_api_key: str = ""

    cors_origins: list[str] = ["http://localhost:3000"]
    actions_per_hour: int = 30

    @property
    def llm_available(self) -> bool:
        return bool(self.openrouter_api_key)


@lru_cache
def get_settings() -> Settings:
    return Settings()
