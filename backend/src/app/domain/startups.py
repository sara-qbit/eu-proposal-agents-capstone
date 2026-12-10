"""EU Funding for Startups (ticket 16): the Startup Profile and the pure "eligibility at a
glance" rules: the EU SME definition, the startup's funding rate per action type, and its
country's status (Member State, Associated Country, Widening country).

The SME definition is Commission Recommendation 2003/361/EC: fewer than 250 staff and a
turnover of at most €50M or a balance-sheet total of at most €43M (micro and small have lower
ceilings). The country lists follow the Horizon Europe Programme Guide and its list of
associated countries; association agreements change, so the page links to the Portal's list.
"""

import statistics
from datetime import date
from typing import Annotated, Literal

from pydantic import (
    BaseModel,
    Field,
    ModelWrapValidatorHandler,
    ValidationError,
    field_validator,
    model_validator,
)
from pydantic_core import PydanticCustomError

from app.domain.budget import funding_for
from app.domain.calls import CallStatus
from app.domain.workspace import CountryStatus
from app.errors import USER_MESSAGE_ERROR

SmeSize = Literal["micro", "small", "medium", "not_sme", "check"]

# (size, staff fewer than, turnover at most, balance-sheet total at most), smallest first
_SME_CEILINGS: list[tuple[SmeSize, int, float, float]] = [
    ("micro", 10, 2e6, 2e6),
    ("small", 50, 10e6, 10e6),
    ("medium", 250, 50e6, 43e6),
]
_LINKED_ENTERPRISES_NOTE = (
    " Count the staff and money of partner and linked enterprises too (for example a large "
    "company that owns 25% or more of you)."
)
_SME_TEXT: dict[SmeSize, str] = {
    "micro": "Your startup is a micro enterprise, an SME under the EU definition.",
    "small": "Your startup is a small enterprise, an SME under the EU definition.",
    "medium": "Your startup is a medium-sized enterprise, an SME under the EU definition.",
    "not_sme": (
        "Your startup is not an SME under the EU definition (250 staff or more, or both "
        "turnover above €50M and balance-sheet total above €43M). It can still join a "
        "consortium as a company."
    ),
    "check": (
        "Add {missing} to check the EU SME definition: fewer than 250 staff, and turnover up "
        "to €50M or balance-sheet total up to €43M."
    ),
}
_MAYBE_SMALLER = " With your {missing} it may be a smaller size class."


class SmeResult(BaseModel):
    size: SmeSize
    text: str

    @property
    def is_sme(self) -> bool:
        return self.size in ("micro", "small", "medium")


def _size_class(headcount: int, turnover: float | None, balance: float | None) -> SmeSize:
    """The smallest size class whose ceilings fit; a missing figure never fits."""
    for size, staff, max_turnover, max_balance in _SME_CEILINGS:
        money_fits = (turnover is not None and turnover <= max_turnover) or (
            balance is not None and balance <= max_balance
        )
        if headcount < staff and money_fits:
            return size
    return "not_sme"


def sme_status(headcount: int | None, turnover: float | None, balance: float | None) -> SmeResult:
    """The EU SME definition: staff headcount and (turnover or balance-sheet total).

    With one financial figure missing, the result is only what is sure: an SME size class the
    known figure already gives (the missing one could only make it smaller), or "check" when
    only the missing figure could still make the startup an SME."""
    if headcount is not None and headcount >= 250:
        return SmeResult(size="not_sme", text=_SME_TEXT["not_sme"])
    missing = ["your team size"] if headcount is None else []
    if turnover is None and balance is None:
        missing.append("your annual turnover or balance-sheet total")
    if headcount is None or missing:
        return SmeResult(
            size="check", text=_SME_TEXT["check"].format(missing=" and ".join(missing))
        )
    other = (
        ""
        if turnover is not None and balance is not None
        else ("balance-sheet total" if balance is None else "annual turnover")
    )
    sure = _size_class(headcount, turnover, balance)
    best = _size_class(
        headcount, turnover if turnover is not None else 0, balance if balance is not None else 0
    )
    if sure == "not_sme" and best != "not_sme":
        return SmeResult(size="check", text=_SME_TEXT["check"].format(missing=f"your {other}"))
    text = _SME_TEXT[sure]
    if sure != best:
        text += _MAYBE_SMALLER.format(missing=other)
    if sure != "not_sme":
        text += _LINKED_ENTERPRISES_NOTE
    return SmeResult(size=sure, text=text)


# --- country status -------------------------------------------------------------------------

MEMBER_STATES = [
    "Austria", "Belgium", "Bulgaria", "Croatia", "Cyprus", "Czechia", "Denmark", "Estonia",
    "Finland", "France", "Germany", "Greece", "Hungary", "Ireland", "Italy", "Latvia",
    "Lithuania", "Luxembourg", "Malta", "Netherlands", "Poland", "Portugal", "Romania",
    "Slovakia", "Slovenia", "Spain", "Sweden",
]  # fmt: skip
# countries associated to Horizon Europe (Canada, Japan, New Zealand and the Republic of Korea:
# Pillar II only); checked 2026-12-10 (Egypt and Japan added, 23 countries); the page links
# to the Portal's current list
ASSOCIATED_COUNTRIES = [
    "Albania", "Armenia", "Bosnia and Herzegovina", "Canada", "Egypt", "Faroe Islands",
    "Georgia", "Iceland", "Israel", "Japan", "Kosovo", "Moldova", "Montenegro", "New Zealand",
    "North Macedonia", "Norway", "Republic of Korea", "Serbia", "Switzerland", "Tunisia",
    "Türkiye", "Ukraine", "United Kingdom",
]  # fmt: skip
# Widening countries (Horizon Europe Programme Guide): low research and innovation performance
WIDENING = {
    "Bulgaria", "Croatia", "Cyprus", "Czechia", "Estonia", "Greece", "Hungary", "Latvia",
    "Lithuania", "Malta", "Poland", "Portugal", "Romania", "Slovakia", "Slovenia",
    "Albania", "Armenia", "Bosnia and Herzegovina", "Faroe Islands", "Georgia", "Kosovo",
    "Moldova", "Montenegro", "North Macedonia", "Serbia", "Tunisia", "Türkiye", "Ukraine",
}  # fmt: skip
# the same Widening countries as ISO-2 codes (OpenAlex and CORDIS give codes; Kosovo: XK)
WIDENING_ISO = {
    "BG", "HR", "CY", "CZ", "EE", "GR", "HU", "LV", "LT", "MT", "PL", "PT", "RO", "SK", "SI",
    "AL", "AM", "BA", "FO", "GE", "XK", "MD", "ME", "MK", "RS", "TN", "TR", "UA",
}  # fmt: skip
PILLAR_II_ONLY = {"Canada", "Japan", "New Zealand", "Republic of Korea"}
_ALIASES = {"czech republic": "Czechia", "turkey": "Türkiye", "uk": "United Kingdom",
            "south korea": "Republic of Korea", "korea": "Republic of Korea"}  # fmt: skip
_BY_KEY = {c.lower(): c for c in MEMBER_STATES + ASSOCIATED_COUNTRIES} | _ALIASES


class CountryResult(BaseModel):
    country: str
    status: CountryStatus
    widening: bool
    text: str


def country_status(country: str) -> CountryResult:
    """Member State, Associated Country or another country, and whether it is a Widening one."""
    name = _BY_KEY.get(country.strip().lower(), country.strip())
    widening = name in WIDENING
    if name in MEMBER_STATES:
        status: CountryStatus = "MS"
        text = f"{name} is an EU Member State: it counts towards every consortium rule."
    elif name in ASSOCIATED_COUNTRIES:
        status = "AC"
        text = (
            f"{name} is associated to Horizon Europe: you can take part and be funded like a "
            "Member State partner."
        )
        if name in PILLAR_II_ONLY:
            text = (
                f"{name} is associated to Horizon Europe for Pillar II only: in the Clusters' "
                "calls you can take part and be funded like a Member State partner; elsewhere "
                "check the call."
            )
    else:
        status = "OTHER"
        text = (
            f"{name or 'This country'} is neither an EU Member State nor associated to Horizon "
            "Europe: you can join a consortium, but usually without EU funding."
        )
    if widening:
        text += (
            " It is a Widening country: consortia actively look for partners like you, and some "
            "Widening calls are reserved for organisations from Widening countries."
        )
    return CountryResult(country=name, status=status, widening=widening, text=text)


# --- funding rate per action type ------------------------------------------------------------

_ACTIONS: list[tuple[Literal["RIA", "IA", "CSA"], str]] = [
    ("RIA", "Research and Innovation Action"),
    ("IA", "Innovation Action"),
    ("CSA", "Coordination and Support Action"),
]


class FundingRate(BaseModel):
    action_type: Literal["RIA", "IA", "CSA"]
    label: str
    rate: int  # % of the startup's eligible costs


def funding_rates() -> list[FundingRate]:
    """A startup is a for-profit company: the Horizon Europe rate it gets per action type, from
    the same rules table as the budget tab."""
    rates = []
    for action, label in _ACTIONS:
        rate = funding_for(None, f"gen-{action}")["rate"]
        forprofit = rate.get("forprofit", rate.get("all", 0))
        rates.append(FundingRate(action_type=action, label=label, rate=forprofit))
    return rates


# --- the Startup Profile ------------------------------------------------------------------------

StartupRole = Literal["technology", "pilot", "data", "exploitation"]
AvailableTime = Literal["", "days", "quarter", "half", "full"]
# the labels the page shows for the roles and the available time (frontend `ROLES`, `TIMES`)
ROLE_LABELS: dict[StartupRole, str] = {
    "technology": "Technology provider",
    "pilot": "Pilot or demonstration site",
    "data": "Data provider",
    "exploitation": "Exploitation or market partner",
}


def role_labels_text() -> str:
    """The startup roles for the prompts (C59): '"A", "B" or "C"'."""
    labels = [f'"{label}"' for label in ROLE_LABELS.values()]
    return ", ".join(labels[:-1]) + " or " + labels[-1]


ROLE_HELP: dict[StartupRole, str] = {
    "technology": "You build the technology the project develops or uses.",
    "pilot": "You test or show the results in real conditions.",
    "data": "You bring data sets, sensors or access to data.",
    "exploitation": "You take the results to customers and markets.",
}
TIME_LABELS: dict[AvailableTime, str] = {
    "days": "a few days a month",
    "quarter": "about a quarter of one person",
    "half": "about half of one person",
    "full": "one person or more",
}
SME_LABELS: dict[SmeSize, str] = {
    "micro": "SME: micro enterprise",
    "small": "SME: small enterprise",
    "medium": "SME: medium-sized enterprise",
    "not_sme": "Not an SME",
    "check": "SME status to confirm",
}
STATUS_LABELS: dict[CountryStatus, str] = {
    "MS": "EU Member State",
    "AC": "Associated Country",
    "OTHER": "Other country",
}
NAME_MAX = 120
EXPERTISE_MAX = 2000
KEYWORD_MAX = 60
COUNTRY_MAX = 60
GRANTS_MAX = 1000
KEYWORDS_MAX = 15
Keyword = Annotated[str, Field(max_length=KEYWORD_MAX)]


class StartupProfile(BaseModel):
    """What a startup tells the app about itself; saved per user account, apart from Workspaces."""

    name: str = Field("", max_length=NAME_MAX)  # optional, shown only to its owner
    expertise: str = Field("", max_length=EXPERTISE_MAX)
    keywords: list[Keyword] = Field(default_factory=list, max_length=KEYWORDS_MAX)
    country: str = Field("", max_length=COUNTRY_MAX)
    team_size: int | None = Field(None, ge=1, le=1_000_000)
    founded: int | None = Field(None, ge=1800)
    trl: int | None = Field(None, ge=1, le=9)
    roles: list[StartupRole] = Field(default_factory=list)
    past_grants: str = Field("", max_length=GRANTS_MAX)
    available_time: AvailableTime = ""
    turnover: float | None = Field(None, ge=0)  # €, last closed year
    balance_sheet: float | None = Field(None, ge=0)  # €, balance-sheet total

    @field_validator("keywords")
    @classmethod
    def _clean_keywords(cls, value: list[str]) -> list[str]:
        seen: dict[str, str] = {}
        for k in (k.strip() for k in value):
            if k and k.lower() not in seen:
                seen[k.lower()] = k
        return list(seen.values())

    @field_validator("roles")
    @classmethod
    def _unique_roles(cls, value: list[str]) -> list[str]:
        return list(dict.fromkeys(value))

    @field_validator("founded")
    @classmethod
    def _not_in_the_future(cls, value: int | None) -> int | None:
        if value is not None and value > date.today().year:
            raise ValueError("the founding year is in the future")
        return value

    @model_validator(mode="wrap")
    @classmethod
    def _field_message(
        cls, data: object, handler: ModelWrapValidatorHandler["StartupProfile"]
    ) -> "StartupProfile":
        """Name the first wrong field with its own message (shown by the API's handler)."""
        try:
            return handler(data)
        except ValidationError as e:
            loc = e.errors()[0]["loc"]
            field = str(loc[0]) if loc else ""
            message = _FIELD_MESSAGES.get(field, "The Startup Profile could not be read.")
            raise PydanticCustomError(USER_MESSAGE_ERROR, message, {"field": field}) from e


_FIELD_MESSAGES = {
    "name": f"The startup name can be at most {NAME_MAX} characters.",
    "expertise": f"Describe your expertise in at most {EXPERTISE_MAX} characters.",
    "keywords": (
        f"Give at most {KEYWORDS_MAX} domain keywords, each up to {KEYWORD_MAX} characters."
    ),
    "country": "Choose your country from the list.",
    "team_size": "The team size is a whole number of people, at least 1.",
    "founded": "The founding year is a year from the past, such as 2021.",
    "trl": "The technology readiness level is a number from 1 to 9.",
    "roles": "Choose roles from the list.",
    "past_grants": f"Describe your past grants in at most {GRANTS_MAX} characters.",
    "available_time": "Choose your available time from the list.",
    "turnover": "The turnover is an amount in euro, 0 or more.",
    "balance_sheet": "The balance-sheet total is an amount in euro, 0 or more.",
}


# --- eligibility at a glance ------------------------------------------------------------------

PIC_STEP = (
    "Register your startup in the Participant Register of the EU Funding & Tenders Portal to "
    "get its 9-digit PIC (Participant Identification Code). Every consortium asks its partners "
    "for one."
)


class Glance(BaseModel):
    sme: SmeResult
    country: CountryResult | None  # None until a country is chosen
    rates: list[FundingRate]
    first_steps: list[str]


def at_a_glance(profile: StartupProfile) -> Glance:
    """Pure rules: the SME definition, the funding rates, the country status, the first steps."""
    sme = sme_status(profile.team_size, profile.turnover, profile.balance_sheet)
    country = country_status(profile.country) if profile.country.strip() else None
    steps = [PIC_STEP]
    if sme.is_sme:
        steps.append(
            "Declare your SME status in the Participant Register (the SME self-assessment), "
            "so consortia can count you as an SME partner."
        )
    if country and country.status == "OTHER":
        steps.append(
            "Check in each call's General Annexes whether organisations from your country "
            "can be funded."
        )
    return Glance(sme=sme, country=country, rates=funding_rates(), first_steps=steps)


# --- ticket 19: the typical EU contribution an SME partner received ------------------------------

NO_CORDIS_DATA = (
    "The CORDIS participant data is not loaded on this server yet, so the typical SME "
    "contribution cannot be shown."
)
NO_PROJECTS = "No matching CORDIS Projects were found, so there is no SME figure yet."


class SmeContribution(BaseModel):
    """What each SME partner received in the matching consortium CORDIS Projects."""

    median: float | None = None  # EUR: the typical contribution
    low: float | None = None  # the middle half of the contributions: from low to high
    high: float | None = None
    participations: int = 0  # SME partners with an EU contribution
    projects: int = 0  # matching projects with at least one of them
    searched: int = 0  # matching consortium projects looked up
    note: str = ""  # why there is no figure


def typical_sme_contribution(
    by_project: dict[str, list[float]], searched: int, *, data_loaded: bool = True
) -> SmeContribution:
    """The median and the middle half (inclusive quartiles) of the SME partners' contributions."""
    if not data_loaded:
        return SmeContribution(searched=searched, note=NO_CORDIS_DATA)
    if searched == 0:
        return SmeContribution(note=NO_PROJECTS)
    amounts = sorted(a for values in by_project.values() for a in values if a > 0)
    if not amounts:
        projects = "Project" if searched == 1 else "Projects"
        return SmeContribution(
            searched=searched,
            note=f"None of the {searched} matching CORDIS {projects} lists an SME partner "
            "with an EU contribution.",
        )
    low, high = amounts[0], amounts[-1]
    if len(amounts) > 1:
        low, _, high = statistics.quantiles(amounts, n=4, method="inclusive")
    return SmeContribution(
        median=round(statistics.median(amounts), 2),
        low=round(low, 2),
        high=round(high, 2),
        participations=len(amounts),
        projects=sum(1 for values in by_project.values() if any(a > 0 for a in values)),
        searched=searched,
    )


# --- Find matches results (ticket 17), kept here so the follow-up rules (ticket 20) can use them

DISCLAIMER = (
    "Suggestions only: this organisation is not affiliated with this website and has not "
    "asked to be listed."
)


class MatchedCall(BaseModel):
    id: str
    title: str
    programme: str
    action_type: str = ""
    status: CallStatus
    deadline: str = ""  # ISO date: the page counts down to it
    deadline_text: str = ""
    budget_text: str = ""  # the EU contribution per project
    budget_max: float | None = None
    url: str = ""
    score: int
    why: str = ""
    role: str = ""
    scope_items: list[str] = Field(default_factory=list)


class Evidence(BaseModel):
    """One matching CORDIS Project the organisation coordinated."""

    id: str
    title: str
    year: int | None = None
    scheme: str = ""
    url: str = ""  # the project's public CORDIS page


class PMOrganisation(BaseModel):
    name: str
    country: str = ""
    website: str = ""
    projects: list[Evidence]
    latest_year: int | None = None
    disclaimer: str = DISCLAIMER


# --- C53, C59: what the page shows, from one source -----------------------------------------------


class Limits(BaseModel):
    name: int = NAME_MAX
    expertise: int = EXPERTISE_MAX
    keyword: int = KEYWORD_MAX
    keywords: int = KEYWORDS_MAX
    country: int = COUNTRY_MAX
    grants: int = GRANTS_MAX


class RoleOption(BaseModel):
    id: StartupRole
    label: str
    help: str


class TimeOption(BaseModel):
    id: AvailableTime
    label: str


class StartupOptions(BaseModel):
    """The Startup Profile's limits and labels, the outreach limit and the disclaimer, so the
    page never keeps its own copy (C53, C59). Public, like the country list it carries."""

    countries: list[CountryResult]
    limits: Limits = Field(default_factory=Limits)
    roles: list[RoleOption]
    times: list[TimeOption]
    sme_labels: dict[SmeSize, str] = Field(default_factory=lambda: dict(SME_LABELS))
    status_labels: dict[CountryStatus, str] = Field(default_factory=lambda: dict(STATUS_LABELS))
    outreach_max: int
    disclaimer: str = DISCLAIMER


def startup_options(outreach_max: int) -> StartupOptions:
    return StartupOptions(
        countries=[country_status(c) for c in MEMBER_STATES + ASSOCIATED_COUNTRIES],
        roles=[RoleOption(id=r, label=ROLE_LABELS[r], help=ROLE_HELP[r]) for r in ROLE_LABELS],
        times=[TimeOption(id=t, label=label) for t, label in TIME_LABELS.items()],
        outreach_max=outreach_max,
    )
