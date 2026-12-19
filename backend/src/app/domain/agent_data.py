"""Schemas for the agent data a user can edit (ticket 04).

Each editable `agent_data` key has a Pydantic model. Edits are validated before they are saved,
and the Planner reads saved data through `read_agent_data`, so a malformed row is reported
instead of crashing a check. Rows in the editable tables may be half-filled, so text fields
default to "" and lists to []; a wrong type (a list where text belongs, text where a month
number belongs) or an unknown column is refused.
"""

from typing import Annotated, Any, Literal

from pydantic import BaseModel, ConfigDict, Field, TypeAdapter, ValidationError

from app.domain.limits import AGENT_DATA_MAX, check_json_size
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
    unverified_citations: list[str] = []  # cited papers not found in OpenAlex (ticket 24)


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


# --- 🗓️ Management and Implementation: Horizon Europe Part B section 3 (ticket 11) ---------
# The work packages themselves (3.1a: number, title, lead, start, end) are the Workspace's
# `wps`; their person-months are the totals of the staff effort. Work packages are named by
# code (WP1, WP2...), as in the application form.

MAX_MONTH = 120  # longer than any Horizon Europe project
Month = Annotated[int, Field(strict=True, ge=0, le=MAX_MONTH)]  # 0 = not set yet


class WpDescription(Row):
    """Table 3.1b: one work package's description."""

    objectives: str = ""
    tasks: str = ""
    partner_roles: str = ""


# The form's codes; the agent writes only these (rows typed by a user may hold other text)
DELIVERABLE_TYPES = ("R", "DEM", "DEC", "DATA", "DMP", "ETHICS", "SECURITY", "OTHER")
DISSEMINATION = ("PU", "SEN")


class DeliverableRow(Row):
    """Table 3.1c."""

    number: str = ""  # D1.1
    name: str = ""
    wp: str = ""  # WP1
    lead: int | None = None  # partner id
    type: str = ""  # R, DEM, DEC, DATA, DMP, ETHICS, SECURITY, OTHER
    dissemination: str = ""  # PU, SEN
    due_month: Month = 0


class MilestoneRow(Row):
    """Table 3.1d."""

    number: str = ""  # MS1
    name: str = ""
    wps: list[str] = []
    due_month: Month = 0
    verification: str = ""


PersonMonths = Annotated[float, Field(strict=True, ge=0)]
Effort = dict[str, PersonMonths]  # partner number (1, 2...) -> person-months
Euro = Annotated[float, Field(strict=True, ge=0)]


class RiskRow(Row):
    """Table 3.1e: a critical risk for implementation."""

    description: str = ""
    likelihood: str = ""  # low, medium, high
    severity: str = ""  # low, medium, high
    wps: list[str] = []
    mitigation: str = ""


class SubcontractRow(Row):
    """Table 3.1g."""

    partner: int | None = None  # partner id
    task: str = ""
    cost: Euro = 0
    justification: str = ""


class PurchaseRow(Row):
    """Table 3.1h. Categories C.1 travel and subsistence, C.2 equipment, C.3 other goods,
    works and services, as in the budget form."""

    partner: int | None = None  # partner id
    category: Literal["", "travel", "equipment", "goods"] = ""
    cost: Euro = 0
    justification: str = ""


class StoredWorkPlan(Row):
    descriptions: dict[str, WpDescription] = {}  # WP code -> 3.1b
    deliverables: list[DeliverableRow] = []  # 3.1c
    milestones: list[MilestoneRow] = []  # 3.1d
    risks: list[RiskRow] = []  # 3.1e
    effort: dict[str, Effort] = {}  # WP code -> staff effort (3.1f)
    subcontracting: list[SubcontractRow] = []  # 3.1g
    purchases: list[PurchaseRow] = []  # 3.1h
    capacity: str = ""  # 3.2
    governance: str = ""


# --- 🧾 Budget justification (ticket 15) ----------------------------------------------------
# One main cost item = one partner x one cost category of the budget form. The amounts are not
# stored: they are read from the budget, so the text and the budget never disagree.

COST_CATEGORIES = {
    "a1": "A. Personnel costs",
    "b": "B. Subcontracting costs",
    "c1": "C.1 Travel and subsistence",
    "c2": "C.2 Equipment",
    "c3": "C.3 Other goods, works and services",
    "d": "D. Other cost categories",
}
CostCategory = Literal["a1", "b", "c1", "c2", "c3", "d"]


class JustificationRow(Row):
    """The justification of one main cost item."""

    partner: int  # partner id
    category: CostCategory
    wps: list[str] = []  # the work packages the cost serves
    justification: str = ""


SCHEMAS: dict[str, TypeAdapter] = {
    "ideas": TypeAdapter(list[StoredIdea]),
    "focus_idea": TypeAdapter(Annotated[int, Field(ge=0)]),
    "kq_answers": TypeAdapter(dict[str, str]),
    "impact_plan": TypeAdapter(StoredImpactPlan),
    "work_plan": TypeAdapter(StoredWorkPlan),
    "budget_justification": TypeAdapter(list[JustificationRow]),
    # the call's Expected Outcomes the project addresses, ticked on the 🌍 Impact tab (C81)
    "chosen_outcomes": TypeAdapter(
        Annotated[list[Annotated[str, Field(max_length=2000)]], Field(max_length=40)]
    ),
}
EDITABLE = frozenset(SCHEMAS)


# The section 3 table names, for refused-edit messages (C8). The frontend reads the same list
# from `frontend/src/lib/section3-tables.json`; a test keeps both equal (C40).
TABLES = {
    "descriptions": "Work package descriptions (3.1b)",
    "deliverables": "Deliverables (3.1c)",
    "milestones": "Milestones (3.1d)",
    "risks": "Critical risks (3.1e)",
    "effort": "Staff effort (3.1f)",
    "subcontracting": "Subcontracting (3.1g)",
    "purchases": "Purchase costs (3.1h)",
    "capacity": "Consortium capacity (3.2)",
}


ROW_LISTS = {"budget_justification": "Budget justification"}  # whole-list keys, by name


def _where(loc: tuple) -> str:
    """Where an error is, for a person: the table, its row and its column (C8)."""
    if not loc:
        return "the value"
    names = {**TABLES, **ROW_LISTS}
    if loc[0] not in names:
        return " › ".join(str(x) for x in loc)
    parts = [names[loc[0]]]
    if len(loc) >= 2:
        parts.append(f"row {loc[1] + 1}" if isinstance(loc[1], int) else str(loc[1]))
    if len(loc) >= 3:
        parts.append("column " + str(loc[2]).replace("_", " "))
    return ", ".join(parts)


def _problem(e: ValidationError, key: str = "") -> str:
    """The first error in plain words: where it is and what is wrong."""
    err = e.errors()[0]
    loc = tuple(err["loc"])
    return f"{_where((key, *loc) if key in ROW_LISTS else loc)}: {err['msg']}"


def validate_edit(key: str, value: Any) -> None:
    """Refuse an edit of `key` that does not match its schema (the value is saved as sent)."""
    try:
        SCHEMAS[key].validate_python(value)
    except ValidationError as e:
        raise UserInputError(
            f"This edit could not be saved: {_problem(e, key)}.", field=key, detail=str(e)
        ) from e


def validate_patch(patch: dict[str, Any], saved: dict) -> None:
    """Check a whole agent-data edit before anything is saved: known keys, size, each key's
    schema, and that the chosen idea exists among the ideas."""
    for key, value in patch.items():
        if key not in EDITABLE:
            raise UserInputError(f"'{key}' cannot be edited here.", field=key)
        check_json_size(value, "This edit", AGENT_DATA_MAX, key)
        validate_edit(key, value)
    if "focus_idea" in patch:
        ideas = patch["ideas"] if "ideas" in patch else saved.get("ideas")
        if patch["focus_idea"] >= (len(ideas) if isinstance(ideas, list) else 0):
            raise UserInputError(
                "This edit could not be saved: the chosen idea is not in the list of ideas.",
                field="focus_idea",
            )


def read_agent_data(key: str, value: Any) -> tuple[Any, str]:
    """Saved data as its model. Returns (model, "") when valid, (None, problem) when malformed,
    and (None, "") when nothing is saved."""
    if value is None:
        return None, ""
    try:
        return SCHEMAS[key].validate_python(value), ""
    except ValidationError as e:
        return None, _problem(e)


# --- repair of old Impact tables (ticket 04) ------------------------------------------------
# The page sends the whole Impact table on every save, so one broken row saved by an older
# version would make every later save fail. When a Workspace opens, such a table is repaired
# once: missing values and numbers become text, and what the table cannot show is set aside.

IMPACT_REPAIRED = "impact_plan_repaired"  # the note shown by the Planner until the next save
IMPACT_SET_ASIDE = "impact_plan_set_aside"  # removed items, kept so nothing is lost
IMPACT_ROWS: dict[str, type[Row]] = {
    "outcomes": OutcomeRow,
    "lead_users": LeadUserRow,
    "pathway": PathwayRow,
    "dec": DecRow,
}


def _repair_row(card: str, i: int, row: dict, aside: list[dict]) -> tuple[dict, int]:
    columns = IMPACT_ROWS[card].model_fields
    clean, fixed = {}, 0
    for col, value in row.items():
        where = f"{card} › {i} › {col}"
        if col not in columns:
            aside.append({"where": where, "value": value})
        elif isinstance(value, str):
            clean[col] = value
        elif value is None or isinstance(value, int | float):
            clean[col] = "" if value is None else str(value)
            fixed += 1
        else:
            aside.append({"where": where, "value": value})
            clean[col] = ""
    return clean, fixed


def repair_impact_plan(data: dict) -> bool:
    """Repair a saved Impact table that no longer matches its schema. Returns True if changed."""
    plan = data.get("impact_plan")
    if plan is None or not read_agent_data("impact_plan", plan)[1]:
        return False
    aside: list[dict] = []
    fixed = 0
    clean: dict[str, list[dict]] = {}
    for card, rows in (plan if isinstance(plan, dict) else {"impact_plan": plan}).items():
        if card not in IMPACT_ROWS or not isinstance(rows, list):
            aside.append({"where": card, "value": rows})
            continue
        clean[card] = []
        for i, row in enumerate(rows):
            if not isinstance(row, dict):
                aside.append({"where": f"{card} › {i}", "value": row})
                continue
            row_clean, row_fixed = _repair_row(card, i, row, aside)
            clean[card].append(row_clean)
            fixed += row_fixed
    data["impact_plan"] = clean
    if aside:
        data.setdefault(IMPACT_SET_ASIDE, []).extend(aside)
    parts = []
    if fixed:
        parts.append(f"{fixed} empty or number values became text")
    if aside:
        parts.append(f"{len(aside)} items the table cannot show were set aside")
    data[IMPACT_REPAIRED] = (
        "Some saved Impact rows were repaired when this Workspace opened: "
        + " and ".join(parts)
        + ". Check the Impact table."
    )
    return True
