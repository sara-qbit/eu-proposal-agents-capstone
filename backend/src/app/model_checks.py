"""Check of every configured OpenRouter model ID and price (chat models, the fallback and the
embedding model) against OpenRouter's model lists.

It runs in the background from startup (never delaying or stopping it): again once a day, and
every few minutes while OpenRouter cannot be read. Problems are logged and reported by the
health endpoint; a wrong chat model is covered by the fallback model at run time."""

import asyncio
import logging
from datetime import UTC, datetime
from typing import Literal

import httpx
from pydantic import BaseModel

from app.clients.openrouter import OpenRouterModel, fetch_models
from app.config import EMBEDDING_MODEL, EMBEDDING_PRICE, MODELS, get_settings
from app.errors import ExternalAPIError

log = logging.getLogger(__name__)

PRICE_TOLERANCE = 0.01  # relative: below this a difference is rounding
RECHECK_AFTER = 24 * 3600.0  # once a day (the user's choice) while OpenRouter answers
RETRY_AFTER = 300.0  # seconds between checks while it does not
EMBEDDINGS = "embeddings"  # the `model` of an embedding-model problem


class ModelProblem(BaseModel):
    model: str  # key in MODELS, the configured fallback key, or "embeddings"
    problem: str


class ModelCheckReport(BaseModel):
    # ok: all IDs and prices match; problems: see the list; unchecked: the lists were not read
    status: Literal["ok", "problems", "unchecked"]
    checked_at: str = ""  # empty: the check has not run yet
    problems: list[ModelProblem] = []
    missing: list[str] = []  # model keys OpenRouter does not have (skipped as fallbacks)
    detail: str = ""


_report = ModelCheckReport(status="unchecked", detail="The model check has not run yet.")


def latest_report() -> ModelCheckReport:
    return _report


def _differs(configured: float, offered: float | None) -> bool:
    if offered is None:  # missing or variable price: nothing to compare
        return False
    return abs(configured - offered) > PRICE_TOLERANCE * max(configured, offered, 1e-9)


def _missing(model: str, openrouter_id: str) -> ModelProblem:
    return ModelProblem(model=model, problem=f"OpenRouter has no model '{openrouter_id}'.")


def check_models(
    chat: list[OpenRouterModel], embeddings: list[OpenRouterModel]
) -> list[ModelProblem]:
    """Problems with the configured models against OpenRouter's chat and embedding lists."""
    offered = {m.id: m for m in chat}
    problems = []
    for option in MODELS.values():
        found = offered.get(option.openrouter_id)
        if found is None:
            problems.append(_missing(option.key, option.openrouter_id))
        elif _differs(option.price_in, found.price_in) or _differs(
            option.price_out, found.price_out
        ):
            problems.append(ModelProblem(
                model=option.key,
                problem=(
                    f"Price differs: configured ${option.price_in:g} / ${option.price_out:g}, "
                    f"OpenRouter ${found.price_in:g} / ${found.price_out:g} per 1M tokens "
                    "(input / output)."
                ),
            ))  # fmt: skip
    embedding = next((m for m in embeddings if m.id == EMBEDDING_MODEL), None)
    if embedding is None:
        problems.append(_missing(EMBEDDINGS, EMBEDDING_MODEL))
    elif _differs(EMBEDDING_PRICE, embedding.price_in):
        problems.append(ModelProblem(
            model=EMBEDDINGS,
            problem=f"Price differs: configured ${EMBEDDING_PRICE:g}, "
            f"OpenRouter ${embedding.price_in:g} per 1M tokens.",
        ))  # fmt: skip
    for fallback in get_settings().fallback_models:
        if fallback not in MODELS:
            problems.append(ModelProblem(
                model=fallback,
                problem=f"The fallback model '{fallback}' is not a configured model.",
            ))  # fmt: skip
    return problems


async def run_model_checks(http: httpx.AsyncClient | None = None) -> ModelCheckReport:
    """Read OpenRouter's model lists and check the configuration. Never raises."""
    global _report
    now = datetime.now(UTC).isoformat(timespec="seconds")
    try:
        chat = await fetch_models(http)
        embeddings = await fetch_models(http, embeddings=True)
        problems = check_models(chat, embeddings)
    except ExternalAPIError as exc:
        log.warning("Model check skipped: %s", exc.detail or exc.user_message)
        _report = ModelCheckReport(status="unchecked", checked_at=now, detail=exc.user_message)
        return _report
    except Exception as exc:  # noqa: BLE001 - the check runs unattended and must keep running
        log.exception("Model check failed")
        _report = ModelCheckReport(status="unchecked", checked_at=now, detail=str(exc))
        return _report
    for p in problems:
        log.error("Model check: %s: %s", p.model, p.problem)
    missing = [p.model for p in problems if p.model in MODELS and "has no model" in p.problem]
    _report = ModelCheckReport(
        status="problems" if problems else "ok",
        checked_at=now,
        problems=problems,
        missing=missing,
    )
    return _report


async def keep_checking(
    http: httpx.AsyncClient | None = None,
    *,
    recheck_after: float = RECHECK_AFTER,
    retry_after: float = RETRY_AFTER,
) -> None:
    """Run the check now and then again and again (a background task; cancel it to stop)."""
    while True:
        report = await run_model_checks(http)
        await asyncio.sleep(retry_after if report.status == "unchecked" else recheck_after)
