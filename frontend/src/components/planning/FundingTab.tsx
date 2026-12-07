"use client";

// 🤖💶 Funding Rules: the rates of the call and the budget planner (Planner 🗺️).

import FundingView from "@/views/plan/FundingView";
import { euro } from "./model";
import { useWorkspace } from "@/lib/workspace";
import { usePlanning } from "./PlanningContext";

type Cost = "personnel" | "other" | "sub";

export default function FundingTab() {
  const { ws, planner } = usePlanning();
  const { update } = useWorkspace();
  const fr = planner?.funding || {};
  const budgetRows = (planner?.budget_rows || []).map((b) => {
    const setCost = (field: Cost, value: string) => {
      const cur = ws.costs[String(b.id)] || { personnel: 0, other: 0, sub: 0 };
      update({ costs: { ...ws.costs, [String(b.id)]: { ...cur, [field]: Math.max(0, Number(value) || 0) } } });  // prettier-ignore
    };
    const on = (field: Cost) => (e: React.ChangeEvent<HTMLInputElement>) => setCost(field, e.target.value);  // prettier-ignore
    return { ...b, onPersonnel: on("personnel"), onOther: on("other"), onSub: on("sub") };
  });
  const v = {
    fr,
    planClosed: !!fr.closed,
    planOpen: !fr.closed,
    budgetRows,
    totalCostsFmt: euro(planner?.total_costs || 0),
    totalEuFmt: euro(planner?.total_eu || 0),
    ownShareFmt: euro((planner?.total_costs || 0) - (planner?.total_eu || 0)),
    budgetOk: planner?.budget_ok ?? true,
    budgetOver: planner ? !planner.budget_ok : false,
    budgetMsg: planner?.budget_msg || "",
  };
  return <FundingView v={v} />;
}
