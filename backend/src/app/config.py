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
        # Opus 5.5 and Llama 4 Scout left the selector (2026-12-02): Turing's OpenRouter
        # guardrail blocks them for this key. Only models that work are offered.
        ModelOption(
            key="gemini",
            label="Gemini",
            openrouter_id="google/gemini-3.5-flash-lite",
            price_in=0.30,
            price_out=2.50,
        ),
        # Fallback-only (the user's chain, 2026-12-02): the cheapest non-Chinese models the
        # guardrail allows that passed live structured-output and tool-call tests. GPT-5 Nano
        # passed too but was removed: too slow (11 s for a short structured answer).
        ModelOption(
            key="gemini-2.5-flash-lite",
            label="Gemini 2.5 Flash Lite",
            openrouter_id="google/gemini-2.5-flash-lite",
            price_in=0.10,
            price_out=0.40,
            selectable=False,
        ),
        ModelOption(
            key="claude-haiku-5.5",
            label="Claude Haiku 5.5",
            openrouter_id="anthropic/claude-haiku-5.5",
            price_in=0.10,
            price_out=0.50,
            supports_temperature=False,
            selectable=False,
            require_parameters=True,  # 2 of its 5 providers have no structured output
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
    # (keys in MODELS; empty = no fallback), cheapest first. gpt-6-luna, the default, always
    # comes first when another model was chosen. In .env: a JSON list.
    fallback_models: list[str] = ["gemini-2.5-flash-lite", "claude-haiku-5.5"]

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

    # ticket 07: registration needs this code (empty = open registration, e.g. locally)
    invite_code: str = ""
    # the session cookie is sent only over HTTPS when true (the public demo); false locally
    cookie_secure: bool = False
    # ticket 26: sign-in, register, add member and share-link join, per client address and
    # route; and wrong passwords per email, within the same window
    requests_per_address: int = 10
    failed_sign_ins_per_email: int = 5
    rate_limit_minutes: int = 15

    cors_origins: list[str] = ["http://localhost:3000"]
    actions_per_hour: int = 30

    @property
    def llm_available(self) -> bool:
        return bool(self.openrouter_api_key)


@lru_cache
def get_settings() -> Settings:
    return Settings()
