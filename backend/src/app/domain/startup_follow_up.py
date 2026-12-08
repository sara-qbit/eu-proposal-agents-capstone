"""EU Funding for Startups, follow-up (ticket 20): pure rules for the shortlist, the "new since
your last visit" badge and the Workspace a startup opens from a matching call.

- Shortlist: calls and PM Organisations saved per account as copies, so an item stays (with its
  details) after newer matches leave it out, until the startup removes it. Only items of the
  saved matches can be added.
- Visits: a visit starts when the page is opened after VISIT_GAP without opening it; reloads and
  quick returns keep the same visit, so its badges stay. A call is new when it was first seen
  (stored in the calls table) after the end of the previous visit.
- Workspace: the startup becomes partner 1 (name, country, SME or company) of a new Workspace
  with the call selected; the two example partners stay, so the default work plan still works.
"""

from datetime import date, datetime, timedelta
from typing import Literal

from pydantic import BaseModel, Field

from app.domain.limits import WORKSPACE_NAME_MAX
from app.domain.startups import (
    MatchedCall,
    PMOrganisation,
    StartupProfile,
    country_status,
    sme_status,
)
from app.domain.workspace import Partner, Workspace
from app.errors import UserInputError

VISIT_GAP = timedelta(hours=1)
NO_NAME = "My startup"
CLOSED_CALL = "This call is closed, so it cannot open a Workspace."


class Shortlist(BaseModel):
    calls: list[MatchedCall] = Field(default_factory=list)
    organisations: list[PMOrganisation] = Field(default_factory=list)


class ShortlistEdit(BaseModel):
    kind: Literal["call", "organisation"]
    key: str  # the call ID or the organisation's name
    saved: bool = True


def edit_shortlist(
    shortlist: Shortlist,
    calls: list[MatchedCall],
    organisations: list[PMOrganisation],
    edit: ShortlistEdit,
) -> Shortlist:
    """Add an item of the saved matches (once), or remove an item. Removing works on any saved
    copy, even one the latest matches left out."""
    if edit.kind == "call":
        items, matches, key = shortlist.calls, calls, (lambda c: c.id)
    else:
        items, matches, key = shortlist.organisations, organisations, (lambda o: o.name)
    if not edit.saved:
        kept = [i for i in items if key(i) != edit.key]
    elif any(key(i) == edit.key for i in items):
        kept = items  # already shortlisted: kept once
    else:
        found = next((m for m in matches if key(m) == edit.key), None)
        if found is None:
            what = "call" if edit.kind == "call" else "PM Organisation"
            raise UserInputError(f"Only a {what} from your matching results can be shortlisted.",
                                 field="key")  # fmt: skip
        kept = [*items, found]
    if edit.kind == "call":
        return Shortlist(calls=kept, organisations=shortlist.organisations)
    return Shortlist(calls=shortlist.calls, organisations=kept)


def next_visit(last_seen: datetime | None, since: datetime | None,
               now: datetime) -> tuple[datetime | None, datetime]:  # fmt: skip
    """(since, last_seen) after the page is opened at `now`. `since` is when the previous visit
    ended: calls first seen after it are new. A first visit has nothing new."""
    if last_seen is None:
        return None, now
    if now - last_seen >= VISIT_GAP:
        return last_seen, now
    return since, now


def new_since(first_seen: dict[str, datetime], call_ids: list[str],
              since: datetime | None) -> list[str]:  # fmt: skip
    """The matching calls, in their order, first seen after `since` (none on a first visit).
    A call never stored (an offline example call) is never new."""
    if since is None:
        return []
    return [c for c in call_ids if c in first_seen and first_seen[c] > since]


def call_closed(call: MatchedCall, today: date) -> bool:
    """C65: a call closes at the end of its deadline day (the page's countdown says "closed").
    A call with no ISO deadline is never taken as closed."""
    try:
        return date.fromisoformat(call.deadline) < today
    except ValueError:
        return False


def startup_partner(profile: StartupProfile) -> Partner:
    """The startup as partner 1: an SME unless its own figures rule it out. GEP is not asked of
    companies."""
    sme = sme_status(profile.team_size, profile.turnover, profile.balance_sheet)
    country = profile.country.strip()
    status = country_status(country).status if country else "OTHER"
    return Partner(id=1, name=profile.name.strip(), country=country, status=status,
                   type="COMP" if sme.size == "not_sme" else "SME", gep=False)  # fmt: skip


def workspace_name(profile: StartupProfile, call_id: str) -> str:
    return f"{profile.name.strip() or NO_NAME} · {call_id}"[:WORKSPACE_NAME_MAX]


def startup_workspace(ws: Workspace, profile: StartupProfile, call_id: str) -> Workspace:
    """A new Workspace with the startup as partner 1 and the call selected and saved."""
    ws.name = workspace_name(profile, call_id)
    ws.partners = [startup_partner(profile), *ws.partners[1:]]
    ws.target = call_id
    ws.saved = {call_id: True}
    return ws
