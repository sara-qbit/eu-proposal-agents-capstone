"""The Workspace: all shared data for one New Proposed Project (mockup § 3).

Free-text fields carry their length cap (`capped`); it is checked on the user's edits only.
"""

from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, PrivateAttr

from app.domain.limits import WORKSPACE_NAME_MAX, capped

CountryStatus = Literal["MS", "AC", "OTHER"]
OrgType = Literal["HE", "RES", "PUB", "SME", "COMP", "NGO"]
NONPROFIT = {"HE", "RES", "PUB", "NGO"}
# Ticket 14: the rows of the form's budget table. An affiliated entity is listed under its
# beneficiary without a number; an associated partner gets no EU funding (crossed cells).
PartnerRole = Literal["beneficiary", "affiliated", "associated"]

ORG_KIND = {
    "HE": "University",
    "RES": "Research organisation",
    "PUB": "Public body",
    "SME": "SME",
    "COMP": "Large company",
    "NGO": "NGO",
}


class Partner(BaseModel):
    id: int
    name: Annotated[str, capped("Partner name", 200)] = ""
    country: Annotated[str, capped("Partner country", 100)] = ""
    status: CountryStatus = "MS"
    type: OrgType = "HE"
    gep: bool = False
    role: PartnerRole = "beneficiary"
    affiliated_to: int | None = None  # the beneficiary's partner id (affiliated entities only)
    # what the partner contributes, so every agent can give it the right tasks (C81)
    skills: Annotated[str, capped("Partner skills and expertise", 2000)] = ""


def partner_numbers(partners: list[Partner]) -> dict[int, int]:
    """Partner id -> partner number (1, 2...), the list position the agents and table 3.1f use."""
    return {p.id: i + 1 for i, p in enumerate(partners)}


def partner_label(partners: list[Partner], partner: Partner) -> str:
    """'Name (country)' when a name is given (decision 2), else a label from the partner's role
    (C67): 'Partner N' with N its beneficiary number (the budget's "No"), 'Affiliated entity of
    <its beneficiary>' or 'Associated partner N', each followed by ' (country)'."""
    label, country = short_label(partners, partner), partner.country.strip()
    return f"{label} ({country})" if country else label


def short_label(partners: list[Partner], partner: Partner) -> str:
    """The partner's label without its country: its name, or the label of its role (C67)."""
    if name := partner.name.strip():
        return name
    if partner.role == "associated":
        associated = [p.id for p in partners if p.role == "associated"]
        return f"Associated partner {_position(associated, partner.id)}"
    if partner.role == "affiliated":
        of = next((p for p in partners if p.id == partner.affiliated_to
                   and p.role == "beneficiary"), None)  # fmt: skip
        if of is None:
            return "Affiliated entity"
        siblings = [p.id for p in partners if p.role == "affiliated" and p.affiliated_to == of.id
                    and not p.name.strip()]  # fmt: skip
        n = f" {_position(siblings, partner.id)}" if len(siblings) > 1 else ""
        return f"Affiliated entity{n} of {short_label(partners, of)}"
    beneficiaries = [p.id for p in partners if p.role == "beneficiary"]
    return f"Partner {_position(beneficiaries, partner.id)}"


def _position(ids: list[int], partner_id: int) -> int:
    return ids.index(partner_id) + 1 if partner_id in ids else 1


class SearchInputs(BaseModel):
    query: Annotated[str, capped("Project idea", 2000)] = ""
    # "Other key search and expertise" (also the team expertise)
    extra: Annotated[str, capped("Other key search and expertise", 2000)] = ""
    cluster: Annotated[str, capped("Cluster", 50)] = "all"
    types: dict[str, bool] = Field(default_factory=lambda: {"RIA": True, "IA": True, "CSA": True})
    progs: dict[str, bool] = Field(default_factory=dict)  # H2020 / DIGITAL / CEF ticks
    only_eligible: bool = False


class FundedProject(BaseModel):
    id: int
    name: Annotated[str, capped("Funded Project name", 200)] = ""
    results: Annotated[str, capped("Funded Project results", 2000)] = ""


class WorkPackage(BaseModel):
    id: int
    name: Annotated[str, capped("Work package name", 200)] = ""
    start: int = 1
    end: int = 1
    lead: int | None = None


class Costs(BaseModel):
    """The old Funding Rules budget planner (before ticket 14). Moved into `budget` and the
    section 3 tables when a Workspace opens (`budget.migrate_costs`)."""

    personnel: float = 0
    other: float = 0
    sub: float = 0


Euro = Annotated[float, Field(ge=0)]
OtherCost = Literal["d1", "d2", "d3", "d4", "d5", "d6", "d7", "d8"]  # D. Other cost categories


class PartnerBudget(BaseModel):
    """One partner's own budget figures and administrative data (ticket 14). Personnel,
    subcontracting and purchase costs come from the section 3 tables, not from here."""

    rate: Euro = 0  # monthly personnel rate: personnel (a1) = person-months (3.1f) x rate
    other: dict[OtherCost, Euro] = Field(default_factory=dict)  # D.1-D.8
    requested: Euro | None = None  # (m); None: the maximum EU contribution (l)
    income: Euro = 0  # (o) income generated by the action
    contributions: Euro = 0  # (q) financial contributions
    own: Euro | None = None  # (r) own resources; None: the rest of the costs
    pic: Annotated[str, capped("PIC", 20)] = ""  # Participant Identification Code
    sme: bool | None = None  # None: from the organisation type
    nonprofit: bool | None = None  # None: from the organisation type


class Workspace(BaseModel):
    """Owned by the backend; graphs write back only the fields they own."""

    model_config = ConfigDict(extra="ignore")

    def stored_as(self) -> dict | None:
        """The stored JSON this copy was loaded from (or last saved as); None for a new copy.

        A save writes only the fields and agent-data keys that differ from it, so overlapping
        saves keep each other's edits (C24)."""
        return self._stored

    def mark_stored(self) -> None:
        """Remember this copy's current JSON as what is stored."""
        self._stored = self.model_dump(mode="json")

    _stored: dict | None = PrivateAttr(default=None)

    id: str = ""
    # ticket 07: typed by the owner ("Workspace N" by default)
    name: Annotated[str, capped("The Workspace name", WORKSPACE_NAME_MAX)] = ""
    # a call identifier or gen-RIA / gen-IA / gen-CSA
    target: Annotated[str, capped("The selected call", 200)] = "gen-RIA"
    partners: list[Partner] = Field(
        default_factory=lambda: [
            Partner(id=1, country="Germany", status="MS", type="HE", gep=True),
            Partner(id=2, country="Spain", status="MS", type="SME", gep=False),
            Partner(id=3, country="Norway", status="AC", type="RES", gep=True),
        ]
    )
    search: SearchInputs = Field(default_factory=SearchInputs)
    saved: dict[str, bool] = Field(default_factory=dict)
    trl_initial: int = 3
    trl_target: int = 5
    trl_set_by_user: bool = False  # v1.6: the TRL is the call's unless the consortium sets one
    projects: list[FundedProject] = Field(default_factory=list)
    pubs: Annotated[str, capped("Publications", 10000)] = ""
    key_answers: dict[str, Annotated[str, capped("Answer to a key question", 3000)]] = Field(
        default_factory=dict
    )
    duration: int = 36
    wps: list[WorkPackage] = Field(
        default_factory=lambda: [
            WorkPackage(id=1, name="Project management", start=1, end=36, lead=1),
            WorkPackage(id=2, name="Research & design", start=1, end=18, lead=3),
            WorkPackage(id=3, name="Development & pilots", start=12, end=30, lead=2),
            WorkPackage(
                id=4, name="Dissemination, exploitation & communication", start=1, end=36, lead=1
            ),
        ]
    )
    steps_done: dict[str, bool] = Field(default_factory=dict)
    # call id -> ISO date
    deadline_override: dict[str, Annotated[str, capped("Deadline", 40)]] = Field(
        default_factory=dict
    )
    costs: dict[str, Costs] = Field(default_factory=dict)  # before ticket 14; migrated on load
    # ticket 14: General information of the proposal form (mandatory)
    acronym: Annotated[str, capped("The acronym", 50)] = ""
    # understandable for non-specialists
    title: Annotated[str, capped("The proposal title", 200)] = ""
    budget: dict[str, PartnerBudget] = Field(default_factory=dict)  # partner id -> own figures
    # Filled by later versions (agents); kept as free JSON so the model stays forward compatible.
    agent_data: dict = Field(default_factory=dict)


# Agent results that belong to one call. They are kept per call so that agents never mix the
# previous call with the selected one (v1.4 stale-call fix); "last_search" and the consortium stay.
CALL_SCOPED_DATA = (
    "sea_partners",
    "pm_partners",
    "partners_for",
    "ideas",
    "focus_idea",
    "kq_answers",
    "impact_plan",
    "impact_plan_repaired",
    "impact_plan_set_aside",
    "work_plan",
    "work_plan_repaired",
    "work_plan_set_aside",
    "pager",
    "four",
    "idea_assessment",
)


def active_call(ws: Workspace) -> str:
    """The call the top-level agent results belong to (older workspaces: the current target)."""
    return str(ws.agent_data.get("active_call") or ws.target)


def switch_call(ws: Workspace, new_target: str) -> bool:
    """Shelve the current call's results and restore (or start fresh for) the new call."""
    current = active_call(ws)
    ws.agent_data["active_call"] = new_target
    if current == new_target:
        ws.target = new_target
        return False
    data = ws.agent_data
    shelf: dict = data.setdefault("by_call", {})
    saved = {k: data.pop(k) for k in CALL_SCOPED_DATA if k in data}
    saved["key_answers"] = ws.key_answers
    saved["wps"] = [w.model_dump() for w in ws.wps]
    if any(k in saved for k in CALL_SCOPED_DATA) or any(v.strip() for v in ws.key_answers.values()):
        shelf[current] = saved  # nothing worth keeping → no shelf entry
    restored = shelf.pop(new_target, {})
    for key in CALL_SCOPED_DATA:
        if key in restored:
            data[key] = restored[key]
    ws.key_answers = restored.get("key_answers", {})
    if restored.get("wps"):
        ws.wps = [WorkPackage.model_validate(w) for w in restored["wps"]]
    ws.target = new_target
    return True
