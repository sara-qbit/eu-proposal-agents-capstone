"use client";

// 🤖💶 Funding Rules: the rates and rules of the call (Planner 🗺️). The budget planner moved to
// 🧾 Financial Administration/Budget (ticket 14), so each tab has one job.

import FundingView from "@/views/plan/FundingView";
import { usePlanning } from "./PlanningContext";

export default function FundingTab() {
  const { planner, setTab } = usePlanning();
  const v = {
    fr: planner?.funding || {},
    goFin: (e?: React.MouseEvent) => {
      e?.preventDefault();
      setTab("fin");
    },
  };
  return <FundingView v={v} />;
}
