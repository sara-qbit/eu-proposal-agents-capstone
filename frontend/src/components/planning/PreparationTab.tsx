"use client";

// 🧰 Preparation: the submission deadline and the preparation steps of the Planner 🗺️.

import PreparationView from "@/views/plan/PreparationView";
import { useWorkspace } from "@/lib/workspace";
import { usePlanning } from "./PlanningContext";

export default function PreparationTab() {
  const { ws, planner } = usePlanning();
  const { update } = useWorkspace();
  const v = {
    deadlineIso: planner?.deadline_iso || "",
    onDeadline: (e: React.ChangeEvent<HTMLInputElement>) => update({ deadline_override: { ...ws.deadline_override, [ws.target]: e.target.value } }),  // prettier-ignore
    daysLeftLabel: planner?.days_left_label || "",
    deadlineNote: planner?.deadline_note || "",
    steps: (planner?.steps || []).map((st, i) => ({
      ...st,
      toggle: (e: React.ChangeEvent<HTMLInputElement>) =>
        update({ steps_done: { ...ws.steps_done, [String(i)]: e.target.checked } }),
    })),
    prepDone: planner?.prep_done || 0,
    prepTotal: planner?.prep_total || 10,
    prepPct: planner ? Math.round((planner.prep_done / planner.prep_total) * 100) : 0,
    prepHint: planner?.prep_hint || "",
  };
  return <PreparationView v={v} />;
}
