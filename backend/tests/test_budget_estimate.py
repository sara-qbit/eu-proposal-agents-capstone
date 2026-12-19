"""C81: the 🧭🤖 Project Manager agent estimates each partner's monthly personnel rate for the
🧾 Budget from the work plan's staff effort (3.1f), the partners' countries, types and skills.
The estimate is kept by partner id; the page fills only the rates the user left empty."""

from app.agents.actions import NO_EFFORT
from tests.test_draft_work_plan import RECORDED, client, consortium, pm, run  # noqa: F401

ESTIMATE = {
    "rates": [
        {"partner": "1", "monthly_rate": 6200, "reason": "German university, senior staff."},
        {"partner": "2", "monthly_rate": 4800.4, "reason": "Spanish SME."},
        {"partner": "9", "monthly_rate": 5000, "reason": "Not a partner."},
        {"partner": "3", "monthly_rate": 0, "reason": "Invalid rate."},
    ]
}


async def test_the_pm_estimates_a_rate_for_each_partner(client, pm):  # noqa: F811
    pm(RECORDED)
    ws = await consortium(client)
    assert (await run(client, ws, "work_plan"))[-1]["type"] == "result"
    model = pm(ESTIMATE)

    events = await run(client, ws, "budget_estimate")

    assert events[-1]["type"] == "result", events
    assert events[-1]["agent_data"]["budget_estimate"] == {
        "11": {"rate": 6200, "reason": "German university, senior staff."},
        "12": {"rate": 4800, "reason": "Spanish SME."},
    }
    assert model.finals == 1  # the agent was asked once


async def test_no_estimate_before_the_work_plan_has_staff_effort(client, pm):  # noqa: F811
    model = pm(ESTIMATE)
    ws = await consortium(client)

    events = await run(client, ws, "budget_estimate")

    assert events[-1] == {"type": "error", "code": "user_input_error", "message": NO_EFFORT}
    assert model.finals == 0  # refused before any LLM cost
