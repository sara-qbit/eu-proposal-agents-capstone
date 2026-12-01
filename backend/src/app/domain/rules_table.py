"""General rules (from the General Annexes) and the mockup's example calls (offline fallback).

Texts are copied word for word from the mockup (app.html, renderVals()).
"""

from datetime import date

from app.domain.calls import Call, RequiredType, Rules

STD_TEXT = (
    "Standard Horizon Europe consortium: 3 independent organisations from 3 different EU or "
    "associated countries, at least 1 in an EU Member State."
)
GEP_TEXT = (
    "Universities, research organisations and public bodies from EU or associated countries "
    "need a Gender Equality Plan."
)
CSA_TEXT = "One organisation from an EU or associated country is enough."


def std(**extra) -> Rules:
    base = Rules(
        min_partners=3,
        min_countries=3,
        min_ms=1,
        ms_only=False,
        allow_other=True,
        gep=True,
        funding_note=True,
    )
    return base.model_copy(update=extra)


GENERAL: dict[str, dict] = {
    "gen-RIA": {
        "title": "General Horizon Europe rules",
        "meta": "Research & Innovation Action (RIA)",
        "rules": std(text=[STD_TEXT, GEP_TEXT]),
    },
    "gen-IA": {
        "title": "General Horizon Europe rules",
        "meta": "Innovation Action (IA)",
        "rules": std(text=[STD_TEXT, GEP_TEXT]),
    },
    "gen-CSA": {
        "title": "General Horizon Europe rules",
        "meta": "Coordination & Support Action (CSA)",
        "rules": std(min_partners=1, min_countries=1, min_ms=0, text=[CSA_TEXT, GEP_TEXT]),
    },
}

DIGITAL_TEXT = (
    "Digital Europe rules: only organisations from EU Member States and countries associated "
    "to Digital Europe."
)
NO_GEP_TEXT = "No Gender Equality Plan needed (that’s a Horizon Europe rule)."
CEF_TEXT = "Cross-border project: partners from at least 2 different EU Member States."


def general_rules_for(call: Call) -> Rules:
    """Programme + action-type defaults for a real Portal call (General Annexes)."""
    if call.closed:
        return Rules(closed=True, text=["This call is closed (for learning only)."])
    if call.programme == "DIGITAL":
        return Rules(
            min_partners=1,
            min_countries=1,
            min_ms=0,
            allow_other=False,
            gep=False,
            funding_note=False,
            text=[DIGITAL_TEXT, NO_GEP_TEXT],
        )
    if call.programme == "CEF":
        return Rules(
            min_partners=2,
            min_countries=2,
            min_ms=2,
            ms_only=True,
            allow_other=False,
            gep=False,
            funding_note=False,
            text=[CEF_TEXT],
        )
    if call.action_type == "CSA":
        return GENERAL["gen-CSA"]["rules"].model_copy(deep=True)
    return GENERAL["gen-RIA"]["rules"].model_copy(deep=True)


def _ex(**kw) -> Call:
    return Call(source="example", **kw)


EXAMPLE_CALLS: list[Call] = [
    _ex(
        id="c1",
        programme="HORIZON",
        action_type="RIA",
        cluster="5",
        title="AI-driven grid flexibility for renewable-heavy regions",
        why="Strong fit with your AI and energy focus; asks for pilots in at least two regions.",
        deadline=date(2027, 4, 15),
        deadline_text="15 Apr 2027",
        budget_text="€6–8M",
        budget_max=8e6,
        tags="ai energy grid renewable flexibility",
        example_rules=std(
            text=[
                STD_TEXT,
                GEP_TEXT,
                "Pilots in at least two regions (described in your proposal, not checked here).",
            ]
        ),  # noqa: E501
    ),
    _ex(
        id="c2",
        programme="HORIZON",
        action_type="IA",
        cluster="4",
        title="Digital twins for circular manufacturing",
        why="Matches your industry partners; expects demonstration at higher technology readiness.",
        deadline=date(2027, 2, 22),
        deadline_text="22 Feb 2027",
        budget_text="€10–12M",
        budget_max=12e6,
        tags="digital twin manufacturing circular industry ai",
        example_rules=std(
            require=[
                RequiredType(types=["SME", "COMP"], label="an industrial partner (SME or company)")
            ],  # noqa: E501
            text=[STD_TEXT, "At least one industrial partner (SME or company).", GEP_TEXT],
        ),
    ),
    _ex(
        id="c3",
        programme="HORIZON",
        action_type="RIA",
        cluster="1",
        title="Early detection of neurodegenerative disease with multimodal data",
        why="Fits your data science work; clinical partners are required in the consortium.",
        deadline=date(2027, 4, 11),
        deadline_text="11 Apr 2027",
        budget_text="€7M",
        budget_max=7e6,
        tags="health ai data medicine detection",
        example_rules=std(
            require=[
                RequiredType(
                    types=["PUB"], label="a clinical partner (public body such as a hospital)"
                )
            ],  # noqa: E501
            text=[STD_TEXT, "At least one clinical partner, such as a public hospital.", GEP_TEXT],
        ),
    ),
    _ex(
        id="c4",
        programme="HORIZON",
        action_type="IA",
        cluster="6",
        title="Climate-resilient soil and water management",
        why="Partial fit; strengthen the field-testing part of your idea to score higher.",
        deadline=date(2027, 2, 17),
        deadline_text="17 Feb 2027",
        budget_text="€5–6M",
        budget_max=6e6,
        tags="soil water agriculture climate environment",
        example_rules=std(
            min_partners=4,
            text=[
                "At least 4 independent organisations (stricter than the standard 3), from 3 different EU or associated countries, at least 1 in an EU Member State.",
                GEP_TEXT,
            ],
        ),  # noqa: E501
    ),
    _ex(
        id="c5",
        programme="HORIZON",
        action_type="CSA",
        cluster="2",
        title="Networks for inclusive digital public services",
        why="Coordination action; works if your project centres on uptake and networking rather than research.",  # noqa: E501
        deadline=date(2027, 3, 12),
        deadline_text="12 Mar 2027",
        budget_text="€2M",
        budget_max=2e6,
        tags="digital public services inclusion society network coordination",
        example_rules=std(min_partners=1, min_countries=1, min_ms=0, text=[CSA_TEXT, GEP_TEXT]),
    ),
    _ex(
        id="c6",
        programme="HORIZON",
        action_type="RIA",
        cluster="3",
        title="Next-generation tools for crisis communication",
        why="Lower match; relevant only if you add an emergency-response use case.",
        deadline=date(2027, 11, 20),
        deadline_text="20 Nov 2027",
        budget_text="€4M",
        budget_max=4e6,
        tags="security crisis communication emergency ai",
        example_rules=std(
            ms_only=True,
            allow_other=False,
            text=[
                "Security-sensitive topic: only organisations from EU Member States can take part.",
                "3 organisations from 3 different EU Member States.",
                GEP_TEXT,
            ],
        ),  # noqa: E501
    ),
    _ex(
        id="c7",
        programme="DIGITAL",
        action_type="Simple Grant",
        title="Testing and experimentation facilities for edge AI",
        why="Good fit for deploying your AI work; focuses on uptake rather than research.",
        deadline=date(2027, 3, 24),
        deadline_text="24 Mar 2027",
        budget_text="€8M",
        budget_max=8e6,
        tags="ai edge digital testing deployment",
        example_rules=Rules(
            min_partners=1,
            min_countries=1,
            min_ms=0,
            ms_only=False,
            allow_other=False,
            gep=False,
            funding_note=False,
            text=[DIGITAL_TEXT, NO_GEP_TEXT],
        ),  # noqa: E501
    ),
    _ex(
        id="c8",
        programme="CEF",
        action_type="Works",
        title="Cross-border smart energy grid infrastructure",
        why="Infrastructure funding; relevant if your idea includes building real grid links.",
        deadline=date(2027, 6, 10),
        deadline_text="10 Jun 2027",
        budget_text="€15M",
        budget_max=15e6,
        tags="energy grid infrastructure cross-border",
        example_rules=Rules(
            min_partners=2,
            min_countries=2,
            min_ms=2,
            ms_only=True,
            allow_other=False,
            gep=False,
            funding_note=False,
            text=[
                CEF_TEXT,
                "Each Member State concerned must agree to the proposal (not checked here).",
            ],
        ),  # noqa: E501
    ),
    _ex(
        id="c9",
        programme="H2020",
        action_type="IA",
        status="Closed",
        title="Smart grid demonstration projects (past programme)",
        why="Closed call from the previous programme; useful to study funded projects and results.",
        deadline_text="Closed (2020)",
        budget_text="€10M",
        budget_max=10e6,
        tags="energy grid demonstration smart past projects",
        example_rules=Rules(closed=True, text=["This Horizon 2020 call closed in 2020."]),
    ),
]

EXAMPLE_SCORES = {
    "c1": 92,
    "c2": 87,
    "c3": 81,
    "c4": 76,
    "c5": 68,
    "c6": 64,
    "c7": 79,
    "c8": 71,
    "c9": 66,
}  # noqa: E501
