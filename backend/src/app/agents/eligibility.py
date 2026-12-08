"""Eligibility-Checker ✅: pure rules (decision 4). Port of the mockup's `evaluate(rules)`."""

from typing import Literal

from pydantic import BaseModel

from app.domain.calls import Rules
from app.domain.workspace import Partner, partner_label

GEP_TYPES = {"HE", "RES", "PUB"}


class Check(BaseModel):
    status: Literal["pass", "fail", "warn"]
    title: str
    detail: str


class EligibilityResult(BaseModel):
    checks: list[Check]
    ok: bool
    closed: bool
    issue: str = ""


def evaluate(rules: Rules, partners: list[Partner]) -> EligibilityResult:
    checks: list[Check] = []
    first_issue = ""

    def names(items: list[Partner]) -> str:
        return ", ".join(partner_label(partners, p) for p in items)

    def add(status: str, title: str, detail: str) -> None:
        checks.append(Check(status=status, title=title, detail=detail))

    if rules.closed:
        return EligibilityResult(checks=[], ok=False, closed=True)

    # C47: only beneficiaries count (not affiliated entities or associated partners)
    counted = [p for p in partners if p.role == "beneficiary"]
    elig = [p for p in counted if p.status == "MS" or (not rules.ms_only and p.status == "AC")]
    ms = sum(1 for p in counted if p.status == "MS")
    distinct = len({p.country.strip().lower() for p in elig if p.country.strip()})
    where = "EU Member State" if rules.ms_only else "EU or associated"

    if len(elig) >= rules.min_partners and distinct >= rules.min_countries and ms >= rules.min_ms:
        org = "organisation" if len(elig) == 1 else "organisations"
        tail = " country." if distinct == 1 else " countries."
        add(
            "pass",
            "Consortium composition",
            f"{len(elig)} eligible {org} from {distinct} different {where}{tail}",
        )
    else:
        org = "organisation" if rules.min_partners == 1 else "organisations"
        countries = (
            f" from {rules.min_countries} different {where} countries"
            if rules.min_countries > 1
            else f" from an {where} country"
        )
        in_ms = (
            f", at least {rules.min_ms} in an EU Member State"
            if rules.min_ms and not rules.ms_only
            else ""
        )
        have_tail = " country." if distinct == 1 else " countries."
        add(
            "fail",
            "Consortium composition",
            f"Needs at least {rules.min_partners} {org}{countries}{in_ms}. "
            f"You have {len(elig)} eligible from {distinct}{have_tail}",
        )
        first_issue = first_issue or "too few eligible partners"

    ac = [p for p in partners if p.status == "AC"]
    if rules.ms_only and ac:
        add("fail", "Only EU Member States", f"{names(ac)} can’t take part in this call.")
        first_issue = first_issue or "associated-country partner"

    other = [p for p in partners if p.status == "OTHER"]
    if not rules.allow_other and other:
        add("fail", "Countries allowed", f"{names(other)} can’t take part in this call.")
        first_issue = first_issue or "partner from a non-eligible country"

    for rq in rules.require:
        has = any(p.type in rq.types and p.status != "OTHER" for p in partners)
        if has:
            add("pass", "Required partner", f"You have {rq.label}.")
        else:
            add("fail", "Required partner", f"This call needs {rq.label}.")
            first_issue = first_issue or f"missing {rq.label.split(' (')[0]}"

    if rules.gep:
        miss = [p for p in partners if p.type in GEP_TYPES and p.status != "OTHER" and not p.gep]
        if miss:
            add("fail", "Gender Equality Plan", f"Needed for: {names(miss)}.")
            first_issue = first_issue or "Gender Equality Plan missing"
        else:
            add(
                "pass",
                "Gender Equality Plan",
                "Every university, research organisation and public body that needs one has it.",
            )

    if rules.funding_note and rules.allow_other and other:
        add(
            "warn",
            "Funding for other countries",
            f"{names(other)} can join, but usually without EU funding unless the call allows it "
            "or the country is on the low- and middle-income list.",
        )

    for quote in rules.uncertain:
        add("warn", "Check this condition yourself", quote)

    if not rules.call_rules_checked:
        add(
            "warn",
            "Call-specific conditions",
            "Only the general programme rules were checked (no AI connection). "
            "Read the call's conditions.",
        )

    if any(not p.country.strip() for p in partners):
        add("warn", "Missing details", "Fill in the country for every partner.")

    ok = all(c.status != "fail" for c in checks)
    return EligibilityResult(checks=checks, ok=ok, closed=False, issue=first_issue)
