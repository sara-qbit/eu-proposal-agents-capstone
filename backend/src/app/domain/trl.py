"""The Technology Readiness Level comes from the call itself, never from a default.

A Horizon Europe topic that sets a TRL says so in its own words, usually in the conditions:
"Activities are expected to achieve TRL 5-6 by the end of the project – see General Annex B."
When the call states none (e.g. most CSAs), the agents must not invent one; the consortium may still
set its own estimate in Planning.
"""

import re
from typing import Literal

from pydantic import BaseModel

from app.domain.calls import Call
from app.domain.workspace import Workspace

# TRL scale, General Annex B of the Horizon Europe Work Programme.
ANNEX_B = {
    1: "basic principles observed",
    2: "technology concept formulated",
    3: "experimental proof of concept",
    4: "technology validated in lab",
    5: "technology validated in relevant environment",
    6: "technology demonstrated in relevant environment",
    7: "system prototype demonstration in operational environment",
    8: "system complete and qualified",
    9: "actual system proven in operational environment",
}

_D = r"([1-9])\b"
_SEP = r"\s*(?:-|–|—|to|or)\s*"
_START_ACHIEVE = re.compile(
    rf"start\w*\s+at\s+TRLs?\s*{_D}(?:{_SEP}{_D})?.{{0,40}}?(?:achiev|reach)\w*\s+TRLs?\s*{_D}"
    rf"(?:{_SEP}{_D})?",
    re.I,
)
_FROM_TO = re.compile(rf"from\s+TRLs?\s*{_D}\s*(?:to|until|up to)\s*(?:TRLs?\s*)?{_D}", re.I)
_RANGE = re.compile(rf"\bTRLs?\s*{_D}\s*(?:-|–|—|to|and|or)\s*(?:TRLs?\s*)?{_D}", re.I)
_SINGLE = re.compile(rf"\bTRLs?\s*(?:of\s*)?{_D}", re.I)
# Outside the topic's own TRL section, only a clear project target counts (not a tool's TRL).
_TARGET_WORDS = re.compile(r"achiev|reach|by the end|expected to|start at|from TRL", re.I)


class CallTRL(BaseModel):
    low: int
    high: int
    start: int | None = None  # only when the call itself says where the work starts
    quote: str


class EffectiveTRL(BaseModel):
    source: Literal["call", "user", "none"]
    start: int | None = None
    target: int | None = None
    quote: str = ""
    call_range: tuple[int, int] | None = None

    def text(self) -> str:
        """The line every agent gets about the TRL."""
        if self.source == "call":
            lo, hi = self.call_range or (self.target, self.target)
            rng = f"TRL {lo}" if lo == hi else f"TRL {lo}–{hi}"
            start = f" Our starting point: TRL {self.start}." if self.start else ""
            return (f"Technology Readiness Level (stated by the call: {rng}): “{self.quote}”. "
                    f"Our target: TRL {self.target}.{start} (TRL scale: General Annex B.)")  # fmt: skip  # noqa: E501
        if self.source == "user":
            return (f"Technology Readiness Level: the call does not state a TRL. The consortium's own "  # noqa: E501
                    f"estimate is from TRL {self.start} to TRL {self.target}; present it as the "
                    f"consortium's choice, not as a call requirement.")  # fmt: skip
        return ("Technology Readiness Level: the call does not state a TRL, and the consortium has "
                "not set one. Do not state or invent a TRL; describe the maturity of the work in "
                "words instead.")  # fmt: skip


def _sentence(text: str, start: int, end: int) -> str:
    left = max(text.rfind(".", 0, start), text.rfind("\n", 0, start)) + 1
    stops = [i for i in (text.find(".", end), text.find("\n", end)) if i != -1]
    right = min(stops) + 1 if stops else len(text)
    return " ".join(text[left:right].split()).strip()


def _parse(text: str, strict: bool) -> CallTRL | None:
    if m := _START_ACHIEVE.search(text):
        start = int(m[1])
        nums = [int(x) for x in (m[3], m[4]) if x]
        return CallTRL(low=min(nums), high=max(nums), start=start,
                       quote=_sentence(text, m.start(), m.end()))  # fmt: skip
    if m := _FROM_TO.search(text):
        a, b = sorted((int(m[1]), int(m[2])))
        return CallTRL(low=b, high=b, start=a, quote=_sentence(text, m.start(), m.end()))
    for pattern, rng in ((_RANGE, True), (_SINGLE, False)):
        for m in pattern.finditer(text):
            quote = _sentence(text, m.start(), m.end())
            if strict and not _TARGET_WORDS.search(quote):
                continue
            a, b = sorted((int(m[1]), int(m[2]))) if rng else (int(m[1]), int(m[1]))
            return CallTRL(low=a, high=b, quote=quote)
    return None


def read_call_trl(call: Call | None) -> CallTRL | None:
    """The TRL the call states: the topic's own TRL section first, then conditions, Expected
    Outcome and Scope (there only a clear project target counts). None when the call states none."""
    if call is None:
        return None
    if call.trl_text and (found := _parse(call.trl_text, strict=True)):
        return found
    for text in (call.conditions, call.expected_outcome, call.scope):
        if text and (found := _parse(text, strict=True)):
            return found
    return None


def effective_trl(ws: Workspace, call: Call | None) -> EffectiveTRL:
    """The TRL the agents and drafts use: the call's, else the consortium's own estimate, else none."""  # noqa: E501
    stated = read_call_trl(call)
    if stated:
        target = stated.high
        if ws.trl_set_by_user:
            target = min(max(ws.trl_target, stated.low), stated.high)
        start = stated.start or (min(ws.trl_initial, target) if ws.trl_set_by_user else None)
        return EffectiveTRL(source="call", start=start, target=target, quote=stated.quote,
                            call_range=(stated.low, stated.high))  # fmt: skip
    if ws.trl_set_by_user:
        return EffectiveTRL(source="user", start=min(ws.trl_initial, ws.trl_target),
                            target=ws.trl_target)  # fmt: skip
    return EffectiveTRL(source="none")
