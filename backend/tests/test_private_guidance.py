"""The optional private guidance file feeds the writers, the impact agent and the Evaluator.
Uses made-up guidance: the real file is local only."""

from app.agents import drafting

FAKE = {
    "four": {"parts": {"b2": {"heading": "B2 Impact", "brief": "BRIEF-B2"}}, "note": "NOTE-4"},
    "impact_method": {"steps": ["STEP-A", "STEP-B"], "pitfalls": ["PITFALL-A"]},
    "evaluator_checks": {"impact": "CHECK-IMPACT"},
}


def test_guidance_text(monkeypatch):
    monkeypatch.setattr(drafting, "private_structure", lambda: FAKE)
    method = drafting.impact_method()
    assert "1. STEP-A" in method and "2. STEP-B" in method and "- PITFALL-A" in method
    assert drafting.evaluator_checks() == "- Impact: CHECK-IMPACT"
    b2 = next(p for p in drafting.parts_spec("four") if p[0] == "b2")
    assert "BRIEF-B2" in b2[3]
    assert drafting.structure_note("four") == "NOTE-4"


def test_no_private_file(monkeypatch):
    monkeypatch.setattr(drafting, "private_structure", lambda: {})
    assert drafting.impact_method() == ""
    assert drafting.evaluator_checks() == ""
    assert drafting.writing_order("pager", "sea") == drafting.PAGER_ORDER_SEA


def test_impact_task_gets_method(monkeypatch):
    from app.agents import actions

    monkeypatch.setattr(drafting, "private_structure", lambda: FAKE)
    monkeypatch.setattr(actions, "impact_method", drafting.impact_method)
    src = actions.impact_method()
    assert "STEP-A" in src
