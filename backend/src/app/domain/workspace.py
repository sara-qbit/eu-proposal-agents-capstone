"""The Workspace: all shared data for one New Proposed Project (mockup § 3)."""

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, PrivateAttr

CountryStatus = Literal["MS", "AC", "OTHER"]
OrgType = Literal["HE", "RES", "PUB", "SME", "COMP", "NGO"]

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
    name: str = ""
    country: str = ""
    status: CountryStatus = "MS"
    type: OrgType = "HE"
    gep: bool = False


def partner_label(partners: list[Partner], partner: Partner) -> str:
    """'Name (country)' when a name is given, else 'Partner N (country)' (decision 2)."""
    country = partner.country.strip()
    suffix = f" ({country})" if country else ""
    name = partner.name.strip()
    if name:
        return f"{name}{suffix}"
    index = next((i for i, p in enumerate(partners) if p.id == partner.id), 0)
    return f"Partner {index + 1}{suffix}"


class SearchInputs(BaseModel):
    query: str = ""
    extra: str = ""  # "Other key search and expertise" (also the team expertise)
    cluster: str = "all"
    types: dict[str, bool] = Field(default_factory=lambda: {"RIA": True, "IA": True, "CSA": True})
    progs: dict[str, bool] = Field(default_factory=dict)  # H2020 / DIGITAL / CEF ticks
    only_eligible: bool = False


class FundedProject(BaseModel):
    id: int
    name: str = ""
    results: str = ""


class WorkPackage(BaseModel):
    id: int
    name: str = ""
    start: int = 1
    end: int = 1
    lead: int | None = None


class Costs(BaseModel):
    personnel: float = 0
    other: float = 0
    sub: float = 0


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
    name: str = ""  # ticket 07: typed by the owner ("Workspace N" by default)
    target: str = "gen-RIA"  # a call identifier or gen-RIA / gen-IA / gen-CSA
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
    pubs: str = ""
    key_answers: dict[str, str] = Field(default_factory=dict)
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
    deadline_override: dict[str, str] = Field(default_factory=dict)  # call id -> ISO date
    costs: dict[str, Costs] = Field(
        default_factory=lambda: {
            "1": Costs(personnel=600000, other=80000, sub=0),
            "2": Costs(personnel=400000, other=60000, sub=50000),
            "3": Costs(personnel=500000, other=70000, sub=0),
        }
    )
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
