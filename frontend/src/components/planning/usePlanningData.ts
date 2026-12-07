"use client";

// The data every planning tab reads: the call (target) with its rules, and the rule-based
// Planner 🗺️, rerun after every change. Each load saves the edits it depends on first.

import { api, loadCall, type CallOption, type EligibilityResponse, type Workspace } from "@/lib/api";
import { ERROR_KEYS } from "@/lib/errorKeys";
import { useReportedLoad } from "@/lib/useReportedLoad";
import type { SaveNow } from "@/lib/workspace";
import type { Planner } from "./model";

type CallData = { elig: EligibilityResponse; options: CallOption[] };

export function usePlanningData(
  ws: Workspace | null,
  model: string,
  saveNow: SaveNow,
  saveAll: () => Promise<boolean>,
) {
  const targetKey = ws ? JSON.stringify([ws.target, ws.partners]) : "";
  const call = useReportedLoad<CallData>(
    ERROR_KEYS.call,
    "The call and its rules could not be loaded",
    async () => {
      const w = ws!;
      await saveNow(w, { target: w.target, partners: w.partners });
      return loadCall(w.id, model);
    },
    [targetKey],
    { delay: 300, enabled: !!ws },
  );

  const planKey = ws
    ? JSON.stringify([ws.target, ws.partners, ws.wps, ws.duration, ws.budget, ws.steps_done, ws.deadline_override, ws.agent_data.impact_plan, ws.agent_data.work_plan, ws.agent_data.budget_justification])  // prettier-ignore
    : "";
  const planner = useReportedLoad<Planner>(
    ERROR_KEYS.planner,
    "The Planner 🗺️ could not update your plan",
    async () => {
      const w = ws!;
      await saveNow(w, {
        wps: w.wps,
        duration: w.duration,
        budget: w.budget,
        steps_done: w.steps_done,
        deadline_override: w.deadline_override,
      });
      // a table edit waits for its autosave: send it first, or the Planner checks the old plan
      await saveAll();
      return api<Planner>(`/api/workspaces/${w.id}/planner`);
    },
    [planKey],
    { delay: 500, enabled: !!ws },
  );

  return {
    elig: call.data?.elig ?? null,
    options: call.data?.options ?? [],
    planner: planner.data,
  };
}
