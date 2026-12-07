"""🗓️ Management and Implementation in Part B section 3 (ticket 11): migration of old work
plans and the Planner's pure rules over the typed tables.

Work plans saved before ticket 11 keep objectives, deliverables, milestones and effort per
work package ("details"). When a Workspace opens they are moved into the section 3 tables
once, for the selected call and for every call shelved in "by_call" (C5). What the tables
cannot show is set aside (never lost) and reported by the Planner until the next save.
"""

import re
from typing import Any

from pydantic import ValidationError

from app.domain.agent_data import (
    MAX_MONTH,
    DeliverableRow,
    MilestoneRow,
    PurchaseRow,
    RiskRow,
    StoredWorkPlan,
    SubcontractRow,
    WpDescription,
    read_agent_data,
    repair_impact_plan,
)
from app.domain.budget import migrate_costs
from app.domain.money import euro
from app.domain.workspace import Workspace, partner_label

WORK_PLAN_REPAIRED = "work_plan_repaired"  # the note shown by the Planner until the next save
WORK_PLAN_SET_ASIDE = "work_plan_set_aside"  # removed items, kept so nothing is lost
ROWS = {
    "deliverables": DeliverableRow,
    "milestones": MilestoneRow,
    "risks": RiskRow,
    "subcontracting": SubcontractRow,
    "purchases": PurchaseRow,
}
TEXTS = ("capacity", "governance")
OLD_RISK = {"risk": "description", "impact": "severity"}  # before ticket 12
PURCHASE_SHARE = 0.15  # table 3.1h is required above 15% of a partner's personnel costs


class _Aside(list):
    def keep(self, where: str, value: Any) -> None:
        self.append({"where": where, "value": value})


def _month(value: Any, where: str, aside: _Aside) -> int:
    """A due month as a number (C3): "3" or "M3" becomes 3; what is not a month is set aside."""
    if isinstance(value, int | float) and not isinstance(value, bool) and 0 <= value <= MAX_MONTH:
        return int(value)
    digits = value.strip().removeprefix("M") if isinstance(value, str) else ""
    if digits.isdigit() and int(digits) <= MAX_MONTH:
        return int(digits)
    if value not in (None, ""):
        aside.keep(where, value)
    return 0


def _text(value: Any, where: str, aside: _Aside) -> str:
    if isinstance(value, str):
        return value
    if isinstance(value, int | float) and not isinstance(value, bool):
        return str(value)
    if value is not None:
        aside.keep(where, value)
    return ""


def _rows(value: Any, where: str, aside: _Aside) -> list[dict]:
    """The rows of a table that are rows; anything else is set aside."""
    if value is None:
        return []
    if not isinstance(value, list):
        aside.keep(where, value)
        return []
    out = []
    for i, row in enumerate(value):
        if isinstance(row, dict):
            out.append(row)
        else:
            aside.keep(f"{where} › {i}", row)
    return out


def _only(row: dict, known: set[str], where: str, aside: _Aside) -> dict:
    for k, v in row.items():
        if k not in known:
            aside.keep(f"{where} › {k}", v)
    return row


def _effort(value: Any, where: str, aside: _Aside) -> dict[str, float]:
    if not isinstance(value, dict):
        if value is not None:
            aside.keep(where, value)
        return {}
    out = {}
    for k, v in value.items():
        if isinstance(v, str):
            # an old effort typed as text (C2); ASCII digits only ("²" is a digit to isdigit)
            v = float(v) if re.fullmatch(r"\s*[0-9]+(\.[0-9]+)?\s*", v) else v
        if isinstance(v, int | float) and not isinstance(v, bool):
            out[str(k)] = max(0.0, float(v))
        else:
            aside.keep(f"{where} › {k}", v)
    return out


def _from_details(details: Any, leads: list[int | None], aside: _Aside) -> dict:
    """An old plan's "details" (per work package) as section 3 tables."""
    new: dict[str, Any] = {"descriptions": {}, "deliverables": [], "milestones": [], "effort": {}}
    if not isinstance(details, dict):
        if details is not None:
            aside.keep("details", details)
        return new
    for code, d in details.items():
        where = f"details › {code}"
        if not isinstance(d, dict):
            aside.keep(where, d)
            continue
        _only(d, {"objectives", "deliverables", "milestones", "effort"}, where, aside)
        num = code.removeprefix("WP")
        lead = leads[int(num) - 1] if num.isdigit() and 0 < int(num) <= len(leads) else None
        objectives = d.get("objectives") or []
        if not isinstance(objectives, list):
            objectives = [objectives]
        lines = [_text(o, f"{where} › objectives › {i}", aside) for i, o in enumerate(objectives)]
        new["descriptions"][code] = {"objectives": "\n".join(x for x in lines if x)}
        for i, x in enumerate(_rows(d.get("deliverables"), f"{where} › deliverables", aside)):
            w = f"{where} › deliverables › {i}"
            _only(x, {"code", "title", "month", "type"}, w, aside)
            new["deliverables"].append(
                {
                    "number": _text(x.get("code"), f"{w} › code", aside),
                    "name": _text(x.get("title"), f"{w} › title", aside),
                    "wp": code,
                    "lead": lead,
                    "type": _text(x.get("type"), f"{w} › type", aside),
                    "due_month": _month(x.get("month"), f"{w} › month", aside),
                }
            )
        for i, x in enumerate(_rows(d.get("milestones"), f"{where} › milestones", aside)):
            w = f"{where} › milestones › {i}"
            _only(x, {"code", "title", "month", "verification"}, w, aside)
            new["milestones"].append(
                {
                    "number": _text(x.get("code"), f"{w} › code", aside),
                    "name": _text(x.get("title"), f"{w} › title", aside),
                    "wps": [code],
                    "due_month": _month(x.get("month"), f"{w} › month", aside),
                    "verification": _text(x.get("verification"), f"{w} › verification", aside),
                }
            )
        effort = _effort(d.get("effort"), f"{where} › effort", aside)
        if effort:
            new["effort"][code] = effort
    return new


def _risk(row: dict, where: str, aside: _Aside) -> dict:
    """An old risk (risk, impact, one work package) as a row of table 3.1e (C2)."""
    if not OLD_RISK.keys() & row.keys() and "work_package" not in row:
        return row
    new = {k: v for k, v in row.items() if k not in OLD_RISK and k != "work_package"}
    for old, key in OLD_RISK.items():
        if old not in row:
            continue
        if key in new:  # a row with both shapes keeps the new value; the old one is set aside
            aside.keep(f"{where} › {old}", row[old])
        else:
            new[key] = row[old]
    wp = row.get("work_package")
    codes = re.findall(r"WP\s*\d+", wp.upper()) if isinstance(wp, str) else []
    if codes:
        new.setdefault("wps", [c.replace(" ", "") for c in codes])
    elif wp not in (None, ""):
        aside.keep(f"{where} › work_package", wp)  # "All work packages" cannot be a code
    return new


def _keep_valid(plan: dict, aside: _Aside) -> dict:
    """Keep what matches the section 3 tables, row by row; set the rest aside."""
    clean: dict[str, Any] = {}
    for key, value in plan.items():
        if key in ROWS:
            clean[key] = []
            for i, row in enumerate(_rows(value, key, aside)):
                if key == "risks":
                    row = _risk(row, f"{key} › {i}", aside)
                if "due_month" in row:
                    row = {**row, "due_month": _month(row["due_month"], f"{key} › {i}", aside)}
                try:
                    clean[key].append(ROWS[key].model_validate(row).model_dump())
                except ValidationError:
                    aside.keep(f"{key} › {i}", row)
        elif key == "descriptions" and isinstance(value, dict):
            clean[key] = {}
            for code, d in value.items():
                try:
                    clean[key][code] = WpDescription.model_validate(d).model_dump()
                except ValidationError:
                    aside.keep(f"{key} › {code}", d)
        elif key == "effort" and isinstance(value, dict):
            clean[key] = {c: _effort(e, f"effort › {c}", aside) for c, e in value.items()}
        elif key in TEXTS:
            clean[key] = _text(value, key, aside)
        else:
            aside.keep(key, value)
    return StoredWorkPlan.model_validate(clean).model_dump()


def migrate_work_plan(data: dict, leads: list[int | None]) -> bool:
    """Move an old or broken work plan of one call into the section 3 tables (C2).

    `leads` are the partner ids leading WP1, WP2... (a migrated deliverable's lead is its work
    package's lead). Returns True if the plan changed; a valid plan is not touched."""
    plan = data.get("work_plan")
    if plan is None or not read_agent_data("work_plan", plan)[1]:
        return False
    aside = _Aside()
    if not isinstance(plan, dict):
        aside.keep("work_plan", plan)
        plan = {}
    if "details" in plan:
        migrated = _from_details(plan["details"], leads, aside)
        for key, value in plan.items():  # a plan with both shapes keeps both, never loses one
            old = migrated.get(key)
            if key == "details":
                continue
            if isinstance(old, list) and isinstance(value, list):
                migrated[key] = old + value
            elif isinstance(old, dict) and isinstance(value, dict):
                for k in old.keys() & value.keys():
                    aside.keep(f"details › {k} ({key})", old[k])
                migrated[key] = {**old, **value}
            else:
                migrated[key] = value
        plan = migrated
    data["work_plan"] = _keep_valid(plan, aside)
    if aside:
        data.setdefault(WORK_PLAN_SET_ASIDE, []).extend(aside)
        data[WORK_PLAN_REPAIRED] = (
            "Some saved Management and Implementation rows were moved into the section 3 "
            f"tables when this Workspace opened: {len(aside)} items the tables cannot show "
            "were set aside. Check the tables."
        )
    return True


# --- Planner rules (pure) --------------------------------------------------------------------


def section3_findings(wp_count: int, duration: int, plan: StoredWorkPlan) -> list[str]:
    """Checks of tables 3.1b-3.1d for WP1..WP{wp_count}. The work packages' own months are
    checked with table 3.1a (`planner.work_plan_tips`)."""
    codes = [f"WP{i + 1}" for i in range(wp_count)]
    known = set(codes)
    tips = []
    with_deliverable = {d.wp for d in plan.deliverables}
    for code in codes:
        if code not in with_deliverable:
            tips.append(f"{code} has no deliverable yet. Every work package needs at least one.")
    for i, d in enumerate(plan.deliverables):
        name = d.number or d.name or f"Deliverable {i + 1}"
        if d.wp not in known:
            tips.append(f"{name} is not linked to a work package. Pick one in table 3.1c.")
        if d.due_month and d.due_month > duration:
            tips.append(f"{name} is due in M{d.due_month}, after the project's {duration} months.")
        elif not d.due_month:
            tips.append(f"{name} has no due month yet.")
    for i, m in enumerate(plan.milestones):
        name = m.number or m.name or f"Milestone {i + 1}"
        if not any(w in known for w in m.wps):
            tips.append(f"{name} is not linked to a work package. Pick one in table 3.1d.")
        if m.due_month and m.due_month > duration:
            tips.append(f"{name} is due in M{m.due_month}, after the project's {duration} months.")
        elif not m.due_month:
            tips.append(f"{name} has no due month yet.")
    return tips


# --- on load -----------------------------------------------------------------------------------


def repair_on_load(ws: Workspace) -> bool:
    """Repair the Impact table and migrate the work plan of the selected call and of every call
    shelved in "by_call" (C5), then the old budget planner's costs (ticket 14). Returns True if
    anything changed (the caller saves)."""
    changed = repair_impact_plan(ws.agent_data)
    changed = migrate_work_plan(ws.agent_data, [w.lead for w in ws.wps]) or changed
    shelf = ws.agent_data.get("by_call")
    for saved in shelf.values() if isinstance(shelf, dict) else []:
        if not isinstance(saved, dict):
            continue
        wps = saved.get("wps") if isinstance(saved.get("wps"), list) else []
        leads = [w.get("lead") if isinstance(w, dict) else None for w in wps]
        changed = repair_impact_plan(saved) or changed
        changed = migrate_work_plan(saved, leads) or changed
    return migrate_costs(ws) or changed  # after the work plan: its effort gives the rates


def _renumber(plan: dict, moves: dict[str, str | None], names: dict[str, str]) -> list[dict]:
    """Table 3.1f with partner numbers moved (`moves`: old -> new number, None: removed)."""
    aside = []
    effort = plan.get("effort") if isinstance(plan.get("effort"), dict) else {}
    for code, row in effort.items():
        if not isinstance(row, dict):
            continue
        new = {}
        for num, pm in row.items():
            if num not in moves:
                new[num] = pm  # not a partner number of the old list: left as it is
            elif moves[num] is None:
                aside.append(
                    {"where": f"effort › {code} › removed partner {names[num]}", "value": pm}
                )
            else:
                new[moves[num]] = pm
        effort[code] = new
    return aside


def renumber_effort(ws: Workspace, new_ids: list[int]) -> bool:
    """C42: staff effort (3.1f) is keyed by partner number. When the partner list changes, the
    effort follows each partner to its new number, in the selected call and in every shelved
    call; a removed partner's effort is set aside, never lost. Returns True if anything moved."""
    old_ids = [p.id for p in ws.partners]
    if old_ids == new_ids:
        return False
    position = {pid: str(i + 1) for i, pid in enumerate(new_ids)}
    moves = {str(i + 1): position.get(pid) for i, pid in enumerate(old_ids)}
    names = {str(i + 1): partner_label(ws.partners, p) for i, p in enumerate(ws.partners)}
    if all(old == new for old, new in moves.items()):
        return False  # only partners added at the end
    shelf = ws.agent_data.get("by_call")
    holders = [ws.agent_data] + [d for d in (shelf or {}).values() if isinstance(d, dict)]
    for data in holders:
        plan = data.get("work_plan")
        if not isinstance(plan, dict):
            continue
        aside = _renumber(plan, moves, names)
        if aside:
            data.setdefault(WORK_PLAN_SET_ASIDE, []).extend(aside)
            data[WORK_PLAN_REPAIRED] = (
                "The staff effort of a removed partner was set aside; the other partners "
                "keep their own effort in table 3.1f."
            )
    return True


def staff_and_risk_findings(
    partners: list[str], leads: list[int | None], plan: StoredWorkPlan
) -> list[str]:
    """Checks of tables 3.1e and 3.1f. `partners` are the partners' names (partner number =
    position + 1), `leads` the partner number leading WP1, WP2... (None: no lead yet)."""
    tips = []
    total = [0.0] * len(partners)
    for i, lead in enumerate(leads):
        code = f"WP{i + 1}"
        effort = plan.effort.get(code, {})
        for num, pm in effort.items():
            if num.isdigit() and 1 <= int(num) <= len(partners):
                total[int(num) - 1] += pm
        if lead and effort.get(str(lead), 0) <= 0:
            tips.append(f"The leader of {code} has no person-months in it.")
    idle = [name for name, pm in zip(partners, total, strict=True) if pm <= 0]
    if idle:
        tips.append(", ".join(idle) + " has no effort (person-months) in any work package.")
    for i, r in enumerate(plan.risks):
        if not r.mitigation.strip():
            name = f"Risk “{r.description.strip()}”" if r.description.strip() else f"Risk {i + 1}"
            tips.append(f"{name} has no mitigation yet. Say how you reduce it in table 3.1e.")
    return tips


def purchase_findings(
    partners: list[tuple[int, str]], personnel: dict[int, float], plan: StoredWorkPlan
) -> list[str]:
    """Table 3.1h is required for each partner whose purchase costs (travel and subsistence,
    equipment, other goods, works and services) are over 15% of its personnel costs. A partner
    without personnel costs yet is not checked.
    `partners` are (id, name); `personnel` is the personnel cost in euro per partner id."""
    tips = []
    for pid, name in partners:
        bought = sum(p.cost for p in plan.purchases if p.partner == pid)
        staff = personnel.get(pid, 0.0)
        if staff > 0 and bought > PURCHASE_SHARE * staff:  # no personnel costs yet: no check
            tips.append(
                f"Table 3.1h is required for {name}: its purchase costs ({euro(bought)}) are "
                f"over 15% of its personnel costs ({euro(staff)}). Justify each cost there."
            )
    return tips


# --- the agent's draft (ticket 13) -------------------------------------------------------------


def wp_code(text: str) -> str:
    """ "wp 2", "WP2 — Pilots" -> "WP2"; anything else stays as written (the Planner flags it)."""
    m = re.match(r"\s*WP\s*(\d+)", text, re.IGNORECASE)
    return f"WP{int(m.group(1))}" if m else text.strip()


def tables_from_draft(
    draft: dict, partner_ids: list[int], duration: int
) -> tuple[list[dict], dict]:
    """The Project Manager's "Draft work plan" answer as the work packages (table 3.1a) and the
    section 3 tables. The agent names partners by number (1, 2...); the tables keep partner ids,
    except staff effort, which is kept by partner number (C42). Months are kept within the
    project (work packages) or within the form's range (due months: the Planner flags late ones).
    """

    def pid(number: int) -> int | None:
        return partner_ids[number - 1] if 1 <= number <= len(partner_ids) else None

    def month(m: int) -> int:
        return max(0, min(int(m), MAX_MONTH))

    wps, descriptions = [], {}
    for i, wp in enumerate(draft.get("work_packages", [])):
        start = max(1, min(int(wp["start"]), duration))
        end = max(start, min(int(wp["end"]), duration))
        name = re.sub(r"^\s*WP\s*\d+\s*[—:–.-]*\s*", "", wp["title"], flags=re.IGNORECASE)
        lead = pid(int(wp["lead_partner"])) or (partner_ids[0] if partner_ids else None)
        wps.append({"id": i + 1, "name": name, "start": start, "end": end, "lead": lead})
        descriptions[f"WP{i + 1}"] = {k: wp[k] for k in ("objectives", "tasks", "partner_roles")}
    effort: dict[str, dict[str, float]] = {}
    for e in draft.get("effort", []):
        cell = effort.setdefault(wp_code(e["wp"]), {})
        key = str(e["partner"])
        cell[key] = cell.get(key, 0.0) + max(0.0, float(e["person_months"]))
    plan = {
        "descriptions": descriptions,
        "deliverables": [
            {
                **d,
                "wp": wp_code(d["wp"]),
                "lead": pid(d["lead"]),
                "due_month": month(d["due_month"]),
            }
            for d in draft.get("deliverables", [])
        ],
        "milestones": [
            {**m, "wps": [wp_code(w) for w in m["wps"]], "due_month": month(m["due_month"])}
            for m in draft.get("milestones", [])
        ],
        "risks": [{**r, "wps": [wp_code(w) for w in r["wps"]]} for r in draft.get("risks", [])],
        "effort": effort,
        "subcontracting": [
            {**s, "partner": pid(s["partner"]), "cost": max(0.0, float(s["cost"]))}
            for s in draft.get("subcontracting", [])
        ],
        "purchases": [
            {**p, "partner": pid(p["partner"]), "cost": max(0.0, float(p["cost"]))}
            for p in draft.get("purchases", [])
        ],
        "capacity": draft.get("capacity", ""),
        "governance": draft.get("governance", ""),
    }
    return wps, StoredWorkPlan.model_validate(plan).model_dump()


def section3_text(ws: Workspace) -> str:
    """The section 3 tables as plain lines, for B3 Implementation and the Evaluator. Empty when
    there is no readable work plan."""
    stored, problem = read_agent_data("work_plan", ws.agent_data.get("work_plan") or None)
    if stored is None or problem:
        return ""
    plan: StoredWorkPlan = stored
    names = {p.id: partner_label(ws.partners, p) for p in ws.partners}
    by_number = {str(i + 1): names[p.id] for i, p in enumerate(ws.partners)}

    def who(pid: int | None) -> str:
        return names.get(pid, "no lead") if pid is not None else "no lead"

    lines = ["Work plan (Part B section 3 tables):", "3.1a/3.1b Work packages:"]
    for i, w in enumerate(ws.wps):
        code = f"WP{i + 1}"
        pm = sum(plan.effort.get(code, {}).values())
        d = plan.descriptions.get(code)
        lines.append(f"- {code} {w.name} (lead {who(w.lead)}, M{w.start}-M{w.end}, {pm:g} PM)")
        if d:
            lines += [f"  {k}: {v}" for k, v in d.model_dump().items() if v.strip()]
    lines.append("3.1c Deliverables:")
    lines += [f"- {d.number} {d.name} ({d.wp}, {d.type}, {d.dissemination}, M{d.due_month})"
              for d in plan.deliverables]  # fmt: skip
    lines.append("3.1d Milestones:")
    lines += [f"- {m.number} {m.name} ({', '.join(m.wps)}, M{m.due_month}): {m.verification}"
              for m in plan.milestones]  # fmt: skip
    lines.append("3.1e Critical risks:")
    lines += [f"- {r.description} (likelihood {r.likelihood}, severity {r.severity}, "
              f"{', '.join(r.wps)}): {r.mitigation}" for r in plan.risks]  # fmt: skip
    totals: dict[str, float] = {}
    for cells in plan.effort.values():
        for num, pm in cells.items():
            totals[num] = totals.get(num, 0.0) + pm
    lines.append("3.1f Staff effort (person-months): "
                 + "; ".join(f"{by_number.get(n, 'Partner ' + n)} {pm:g}"
                             for n, pm in totals.items()))  # fmt: skip
    subs = [f"{who(s.partner)}: {s.task} ({euro(s.cost)})" for s in plan.subcontracting]
    buys = [f"{who(p.partner)}: {p.category} ({euro(p.cost)})" for p in plan.purchases]
    lines.append("3.1g Subcontracting: " + ("; ".join(subs) or "none"))
    lines.append("3.1h Purchase costs: " + ("; ".join(buys) or "none"))
    lines.append(f"3.2 Consortium capacity: {plan.capacity or 'not written yet'}")
    lines.append(f"Governance: {plan.governance or 'not written yet'}")
    return "\n".join(lines)
