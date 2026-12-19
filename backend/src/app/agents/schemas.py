"""Pydantic outputs of the Scientific Excellence and Project Manager agents (structured output)."""

from typing import Literal

from pydantic import BaseModel, Field

from app.domain.agent_data import DELIVERABLE_TYPES, DISSEMINATION, CostCategory


class ExpertiseNeed(BaseModel):
    skill: str = Field(description="Discipline or expertise the call scope demands")
    why: str = Field(description="Why the scope needs it, citing the scope or Expected Outcome")
    core: bool = Field(description="True if essential (must be in the minimum consortium)")


class RolePlan(BaseModel):
    role: str
    org_type: str = Field(description="e.g. University, Research organisation, SME, Public body")
    why: str
    skills: list[str]


class PartnerNeeds(BaseModel):
    """SEA: expertise the call demands and the minimum optimum consortium."""

    scope_summary: str = Field(description="Two sentences: what the call scope asks for")
    expertise: list[ExpertiseNeed]
    core_partners: list[RolePlan]
    minimum_optimum: int


class OrgSuggestion(BaseModel):
    name: str
    country: str
    type: str
    evidence: str = Field(description="e.g. '12 CORDIS projects, 340 papers on the topic'")


class RoleSuggestion(BaseModel):
    role: str
    organisations: list[OrgSuggestion]


class OptionalRole(BaseModel):
    role: str
    org_type: str
    reason: str


class PartnerPlan(BaseModel):
    """PM: manageable maximum, optional partners, real organisation suggestions, notes."""

    manageable_maximum: int
    optional_partners: list[OptionalRole]
    suggestions: list[RoleSuggestion]
    notes: list[str] = Field(description="Management notes: coordination, WP leads, governance")


class Idea(BaseModel):
    title: str
    summary: str = Field(description="Two sentences")
    builds_on: str = Field(description="Which Funded Projects, results or publications it reuses")
    beyond: str = Field(description="What goes beyond the state of the art")
    excellence: str = Field(description="Why evaluators would score Excellence high")
    publications: list[str] = Field(description="2 or 3 possible paper titles")
    citations: list[str] = Field(
        description="State-of-the-art sources used (author, year, title, DOI)"
    )  # noqa: E501


class Ideas(BaseModel):
    ideas: list[Idea]


class KeyAnswer(BaseModel):
    key: str = Field(description="One of: why, eu, avail, now, you")
    answer: str = Field(description="60 to 100 words, concrete and persuasive")


class KeyAnswers(BaseModel):
    answers: list[KeyAnswer]


# --- 🌍 Impact (SEA) -------------------------------------------------------------------------


class OutcomeLink(BaseModel):
    outcome: str = Field(
        description="One Expected Outcome of the call, quoted or closely summarised"
    )
    result: str = Field(description="The project result that serves it")
    how: str = Field(description="How the result contributes, concretely")


class LeadUser(BaseModel):
    group: str = Field(description="Lead User or target group (organisation types, not people)")
    use: str = Field(description="How they use the results")
    involvement: str = Field(description="How they are involved during the project")


class PathwayStep(BaseModel):
    stage: str = Field(description="output, outcome (short/medium term) or impact (long term)")
    description: str
    kpi: str = Field(description="Measurable indicator")
    target: str = Field(description="Target value with a number")
    year: str = Field(description="Target year, e.g. 2029")


class DecMeasure(BaseModel):
    type: str = Field(description="dissemination, exploitation or communication")
    measure: str
    audience: str
    channel: str
    kpi: str = Field(description="Measurable indicator with a target number")


class ImpactPlan(BaseModel):
    outcomes: list[OutcomeLink]
    lead_users: list[LeadUser]
    pathway: list[PathwayStep]
    dec: list[DecMeasure]


# --- 🗓️ Management and Implementation (PM): Part B section 3 (ticket 13) ------------------
# The agent writes the section 3 tables' own rows (C38); a test keeps the columns equal to the
# stored rows. Partners are named by number (1, 2...) and work packages by code (WP1, WP2...).


class WorkPackageDraft(BaseModel):
    """Tables 3.1a (title, lead, months) and 3.1b (objectives, tasks, partner roles)."""

    title: str
    lead_partner: int = Field(description="Partner number (1, 2, 3, ...) leading the work package")
    start: int = Field(description="Start month")
    end: int = Field(description="End month, within the project's duration")
    objectives: str = Field(description="Objectives linked to the project's objectives")
    tasks: str = Field(description="One task per line: 'T1.1 Title (M1-M12)'")
    partner_roles: str = Field(description="What each partner does in this work package")


class DeliverableDraft(BaseModel):
    """Table 3.1c."""

    number: str = Field(description="e.g. D1.1")
    name: str
    wp: str = Field(description="Work package code, e.g. WP1")
    lead: int = Field(description="Partner number leading the deliverable")
    type: Literal[DELIVERABLE_TYPES] = Field(  # type: ignore[valid-type]
        description="R report, DEM demonstrator, DEC websites and videos, DATA data sets, "
        "DMP data management plan, ETHICS, SECURITY, OTHER"
    )
    dissemination: Literal[DISSEMINATION] = Field(  # type: ignore[valid-type]
        description="PU public, SEN sensitive (consortium and Commission only)"
    )
    due_month: int


class MilestoneDraft(BaseModel):
    """Table 3.1d."""

    number: str = Field(description="e.g. MS1")
    name: str
    wps: list[str] = Field(description="Work package codes, e.g. ['WP2', 'WP3']")
    due_month: int
    verification: str = Field(description="Means of verification")


class RiskDraft(BaseModel):
    """Table 3.1e."""

    description: str
    likelihood: Literal["low", "medium", "high"]
    severity: Literal["low", "medium", "high"]
    wps: list[str] = Field(description="Work package codes it affects")
    mitigation: str


class EffortDraft(BaseModel):
    """One cell of table 3.1f."""

    wp: str = Field(description="Work package code, e.g. WP1")
    partner: int = Field(description="Partner number")
    person_months: float


class SubcontractDraft(BaseModel):
    """Table 3.1g."""

    partner: int = Field(description="Partner number")
    task: str
    cost: float = Field(description="Euro")
    justification: str


class PurchaseDraft(BaseModel):
    """Table 3.1h."""

    partner: int = Field(description="Partner number")
    category: Literal["travel", "equipment", "goods"] = Field(
        description="travel and subsistence, equipment, or other goods, works and services"
    )
    cost: float = Field(description="Euro")
    justification: str


class WorkPlan(BaseModel):
    work_packages: list[WorkPackageDraft]
    deliverables: list[DeliverableDraft]
    milestones: list[MilestoneDraft]
    risks: list[RiskDraft]
    effort: list[EffortDraft] = Field(description="Person-months per partner and work package")
    subcontracting: list[SubcontractDraft] = Field(description="Empty when none is needed")
    purchases: list[PurchaseDraft] = Field(
        description="Main travel, equipment and other goods, works and services"
    )
    capacity: str = Field(
        description="Section 3.2: why each partner is needed and how the partners complement "
        "each other"
    )
    governance: str = Field(
        description="Coordinator, steering committee, executive board if 9+ partners, "
        "WP leaders, decision-making"
    )


# --- 🧾 Budget justification (PM, ticket 15) ------------------------------------------------


class CostJustificationDraft(BaseModel):
    """The justification of one main cost item (a partner's cost category); the amount is the
    budget's own, given in the task."""

    partner: int = Field(description="Partner number (1, 2, 3, ...)")
    category: CostCategory = Field(  # type: ignore[valid-type]
        description="a1 personnel, b subcontracting, c1 travel and subsistence, c2 equipment, "
        "c3 other goods, works and services, d other cost categories"
    )
    wps: list[str] = Field(description="Codes of the work packages the cost serves, e.g. WP2")
    justification: str = Field(
        description="2 or 3 sentences: what the money buys, why it is needed for the work "
        "packages, and why the amount is reasonable"
    )


class BudgetJustification(BaseModel):
    items: list[CostJustificationDraft] = Field(description="One per main cost item given")


class RateEstimate(BaseModel):
    partner: str = Field(description="The partner number given, e.g. 1")
    monthly_rate: float = Field(ge=0, description="Average cost of one person-month, in euro")
    reason: str = Field(description="One sentence: country, organisation type and seniority")


class BudgetEstimate(BaseModel):
    """The 🧭🤖 PM's estimate of each partner's monthly personnel rate (C81)."""

    rates: list[RateEstimate] = Field(description="One per partner given")


# --- v1.5: the call brief, the idea assessment and the self-check ------------------------------


class LinkedItem(BaseModel):
    name: str = Field(description="Project, partnership, initiative, platform or programme named")
    kind: str = Field(description="One of: project, partnership, initiative, platform, other")
    how_to_relate: str = Field(
        description="What the call asks: build on it, link to it, contribute"
    )


class Regulation(BaseModel):
    name: str = Field(description="Regulation, act, directive or standard, e.g. the AI Act")
    why: str = Field(description="Why it matters for projects under this call (one sentence)")


class CallBrief(BaseModel):
    """What the selected call asks for, extracted once from its full text."""

    expected_outcomes: list[str] = Field(description="Each Expected Outcome as one short line")
    scope_items: list[str] = Field(description="Each distinct point of the Scope as one line")
    required_activities: list[str] = Field(
        description="Activities the call requires or expects: pilots, validation, TRL, data, "
        "clustering with other projects, open science, etc."
    )
    linked_items: list[LinkedItem] = Field(
        description="Projects, partnerships, initiatives or platforms the call names"
    )
    regulations: list[Regulation] = Field(
        description="Regulations, acts or policies the call names or clearly implies"
    )
    cross_cutting: list[str] = Field(
        description="Cross-cutting expectations: social sciences and humanities, gender, ethics, "
        "international cooperation, standardisation"
    )


class SimilarWork(BaseModel):
    title: str
    source: str = Field(description="paper, cordis or arxiv")
    year: str = ""
    overlap: str = Field(description="What it already does that the idea also proposes")
    difference: str = Field(description="How the idea differs or goes further")


class Coverage(BaseModel):
    item: str = Field(description="The Expected Outcome or Scope item, short")
    status: str = Field(description="covered, partly or missing")
    how: str = Field(description="How the idea covers it, or what to add to cover it")


class RegulationNote(BaseModel):
    name: str
    implication: str = Field(description="What the project must do because of it")


class IdeaAssessment(BaseModel):
    """⚛️🤖 SEA's assessment of the user's own idea against the selected call."""

    restated: str = Field(description="The user's idea restated in two sentences")
    exists: str = Field(description="new, partly or exists: does this idea already exist?")
    similar_work: list[SimilarWork] = Field(description="Closest papers and EU projects found")
    outcome_coverage: list[Coverage] = Field(description="One row per Expected Outcome")
    scope_coverage: list[Coverage] = Field(description="One row per Scope item")
    extensions: list[str] = Field(
        description="Concrete changes that extend the idea to meet the Scope and Expected Outcomes"
    )
    european_added_value: str = Field(
        description="Why it needs EU level and how it meets European expectations and policies"
    )
    regulations: list[RegulationNote] = Field(description="Regulations to respect, with effects")
    key_answers: list[KeyAnswer] = Field(description="The five key questions for this idea")
    improved_idea: Idea = Field(description="The idea extended and improved, ready to choose")


class SelfCheck(BaseModel):
    ok: bool = Field(
        description="true if the answer follows the call's Scope and Expected Outcomes"
    )
    issues: list[str] = Field(description="What contradicts or ignores the call; empty when ok")
