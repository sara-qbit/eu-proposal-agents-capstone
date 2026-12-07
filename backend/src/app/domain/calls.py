"""Calls (Funding & Tenders Portal topics) and the eligibility rule model."""

import re
from datetime import date
from typing import Literal

from pydantic import BaseModel, Field, field_validator

Programme = Literal["HORIZON", "DIGITAL", "CEF", "H2020"]
CallStatus = Literal["Forthcoming", "Open", "Closed"]

TOPIC_PAGE = (
    "https://ec.europa.eu/info/funding-tenders/opportunities/portal/screen/opportunities/"
    "topic-details/"
)
_DATA_FILE = re.compile(r"/opportunities/data/topicDetails/([^/?#]+?)\.json$", re.IGNORECASE)

CLUSTER_NAMES = {
    "1": "Health",
    "2": "Culture, Creativity & Inclusive Society",
    "3": "Civil Security for Society",
    "4": "Digital, Industry & Space",
    "5": "Climate, Energy & Mobility",
    "6": "Food, Bioeconomy & Environment",
}

ACTION_FULL = {
    "RIA": "Research & Innovation",
    "IA": "Innovation Action",
    "CSA": "Coordination & Support",
}


class RequiredType(BaseModel):
    types: list[str]
    label: str


class Rules(BaseModel):
    """Parameters for the rule-based Eligibility-Checker (mockup `evaluate(rules)`)."""

    min_partners: int = 3
    min_countries: int = 3
    min_ms: int = 1
    ms_only: bool = False
    allow_other: bool = True
    gep: bool = True
    funding_note: bool = True
    require: list[RequiredType] = Field(default_factory=list)
    closed: bool = False
    text: list[str] = Field(default_factory=list)
    uncertain: list[str] = Field(default_factory=list)  # quotes the user must check
    call_rules_checked: bool = True


class Call(BaseModel):
    id: str
    source: Literal["portal", "example"] = "portal"
    programme: Programme
    action_type: str = ""  # RIA / IA / CSA / Simple Grant / Works / ...
    cluster: str = ""
    title: str
    call_identifier: str = ""
    deadline: date | None = None
    deadline_text: str = ""
    status: CallStatus = "Open"
    budget_text: str = ""
    budget_max: float | None = None  # EU contribution per project, EUR
    expected_outcome: str = ""
    scope: str = ""
    conditions: str = ""  # plain text of the topic conditions
    trl_text: str = ""  # the Work Programme topic's own "Technology Readiness Level" section (v1.6)
    url: str = ""
    tags: str = ""
    why: str = ""  # example calls only (the Search Agent writes its own)
    example_rules: Rules | None = None

    @field_validator("url")
    @classmethod
    def _topic_page(cls, url: str) -> str:
        """Older Portal records link a data file that answers "Not Found": open the topic page."""
        m = _DATA_FILE.search(url)
        return TOPIC_PAGE + m.group(1) if m else url

    @property
    def cluster_name(self) -> str:
        return CLUSTER_NAMES.get(self.cluster, "")

    @property
    def closed(self) -> bool:
        return self.status == "Closed"

    def text_for_matching(self) -> str:
        return " ".join(
            [self.title, self.cluster_name, self.tags, self.expected_outcome, self.scope]
        ).strip()
