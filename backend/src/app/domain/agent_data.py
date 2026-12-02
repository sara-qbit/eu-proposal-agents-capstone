"""Schemas for the agent data a user can edit (ticket 04).

Each editable `agent_data` key has a Pydantic model. Edits are validated before they are saved,
and the Planner reads saved data through `read_agent_data`, so a malformed row is reported
instead of crashing a check. Rows in the editable tables may be half-filled, so text fields
default to "" and lists to []; a wrong type (a list where text belongs, text where a month
number belongs) or an unknown column is refused.
"""

from typing import Annotated, Any

from pydantic import BaseModel, ConfigDict, Field, TypeAdapter, ValidationError

from app.errors import UserInputError


class Row(BaseModel):
    model_config = ConfigDict(extra="forbid")


class StoredIdea(Row):
    title: str
    summary: str = ""
    builds_on: str = ""
    beyond: str = ""
    excellence: str = ""
    publications: list[str] = []
    citations: list[str] = []


class OutcomeRow(Row):
    outcome: str = ""
    result: str = ""
    how: str = ""


class LeadUserRow(Row):
    group: str = ""
    use: str = ""
    involvement: str = ""


class PathwayRow(Row):
    stage: str = ""
    description: str = ""
    kpi: str = ""
    target: str = ""
    year: str = ""


class DecRow(Row):
    type: str = ""
    measure: str = ""
    audience: str = ""
    channel: str = ""
    kpi: str = ""


class StoredImpactPlan(Row):
    outcomes: list[OutcomeRow] = []
    lead_users: list[LeadUserRow] = []
    pathway: list[PathwayRow] = []
    dec: list[DecRow] = []


class DeliverableRow(Row):
    code: str = ""
    title: str = ""
    month: int = 0
    type: str = ""


class MilestoneRow(Row):
    code: str = ""
    title: str = ""
    month: int = 0
    verification: str = ""


class WpDetail(Row):
    objectives: list[str] = []
    deliverables: list[DeliverableRow] = []
    milestones: list[MilestoneRow] = []
    effort: dict[str, Annotated[float, Field(ge=0)]] = {}  # partner number -> person-months


class RiskRow(Row):
    risk: str = ""
    likelihood: str = ""
    impact: str = ""
    work_package: str = ""
    mitigation: str = ""


class StoredWorkPlan(Row):
    details: dict[str, WpDetail] = {}  # WP code (WP1, WP2...) -> details
    risks: list[RiskRow] = []
    governance: str = ""


SCHEMAS: dict[str, TypeAdapter] = {
    "ideas": TypeAdapter(list[StoredIdea]),
    "focus_idea": TypeAdapter(Annotated[int, Field(ge=0)]),
    "kq_answers": TypeAdapter(dict[str, str]),
    "impact_plan": TypeAdapter(StoredImpactPlan),
    "work_plan": TypeAdapter(StoredWorkPlan),
}
EDITABLE = frozenset(SCHEMAS)


def _problem(e: ValidationError) -> str:
    """The first error in plain words: where it is and what is wrong."""
    err = e.errors()[0]
    where = " › ".join(str(x) for x in err["loc"]) or "the value"
    return f"{where}: {err['msg']}"


def validate_edit(key: str, value: Any) -> None:
    """Refuse an edit of `key` that does not match its schema (the value is saved as sent)."""
    try:
        SCHEMAS[key].validate_python(value)
    except ValidationError as e:
        raise UserInputError(
            f"This edit could not be saved: {_problem(e)}.", field=key, detail=str(e)
        ) from e


def read_agent_data(key: str, value: Any) -> tuple[Any, str]:
    """Saved data as its model. Returns (model, "") when valid, (None, problem) when malformed,
    and (None, "") when nothing is saved."""
    if value is None:
        return None, ""
    try:
        return SCHEMAS[key].validate_python(value), ""
    except ValidationError as e:
        return None, _problem(e)
