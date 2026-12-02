"""Startup check of every configured OpenRouter model ID and price against OpenRouter's list.

Problems are logged and reported by the health endpoint; they never stop the app (a wrong
model is covered by the fallback model at run time)."""

import logging
from datetime import UTC, datetime
from typing import Literal

import httpx
from pydantic import BaseModel

from app.clients.openrouter import OpenRouterModel, fetch_models
from app.config import MODELS, get_settings
from app.errors import ExternalAPIError

log = logging.getLogger(__name__)

PRICE_TOLERANCE = 0.01  # relative: below this a difference is rounding


class ModelProblem(BaseModel):
    model: str  # key in MODELS (or the configured fallback key)
    problem: str


class ModelCheckReport(BaseModel):
    # ok: all IDs and prices match; problems: see the list; unchecked: the list was not read
    status: Literal["ok", "problems", "unchecked"]
    checked_at: str = ""
    problems: list[ModelProblem] = []
    detail: str = ""


_report = ModelCheckReport(status="unchecked", detail="The model check has not run yet.")


def latest_report() -> ModelCheckReport:
    return _report


def _differs(configured: float, offered: float | None) -> bool:
    if offered is None:
        return False
    return abs(configured - offered) > PRICE_TOLERANCE * max(configured, offered, 1e-9)


def check_models(catalogue: list[OpenRouterModel]) -> list[ModelProblem]:
    """Problems with the configured models (IDs, prices, fallback) against OpenRouter's list."""
    offered = {m.id: m for m in catalogue}
    problems = []
    for option in MODELS.values():
        found = offered.get(option.openrouter_id)
        if found is None:
            problems.append(ModelProblem(
                model=option.key,
                problem=f"OpenRouter has no model '{option.openrouter_id}'.",
            ))  # fmt: skip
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
    fallback = get_settings().fallback_model
    if fallback and fallback not in MODELS:
        problems.append(ModelProblem(
            model=fallback, problem=f"The fallback model '{fallback}' is not a configured model."
        ))  # fmt: skip
    return problems


async def run_model_checks(http: httpx.AsyncClient | None = None) -> ModelCheckReport:
    """Read OpenRouter's model list and check the configuration. Never raises."""
    global _report
    now = datetime.now(UTC).isoformat(timespec="seconds")
    try:
        problems = check_models(await fetch_models(http))
    except ExternalAPIError as exc:
        log.warning("Model check skipped: %s", exc.detail or exc.user_message)
        _report = ModelCheckReport(status="unchecked", checked_at=now, detail=exc.user_message)
        return _report
    except Exception as exc:  # noqa: BLE001 - the check must never stop the app starting
        log.exception("Model check failed")
        _report = ModelCheckReport(status="unchecked", checked_at=now, detail=str(exc))
        return _report
    for p in problems:
        log.error("Model check: %s: %s", p.model, p.problem)
    _report = ModelCheckReport(
        status="problems" if problems else "ok", checked_at=now, problems=problems
    )
    return _report
