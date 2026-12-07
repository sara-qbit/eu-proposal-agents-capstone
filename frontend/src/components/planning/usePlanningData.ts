"use client";

// The data every planning tab reads: the call (target) with its rules, and the rule-based
// Planner 🗺️, rerun after every change. Each load saves the edits it depends on first.

import { api, type EligibilityResponse, type Workspace } from "@/lib/api";
import { ERROR_KEYS } from "@/lib/errorKeys";
import { useReportedLoad } from "@/lib/useReportedLoad";
import type { SaveNow } from "@/lib/workspace";
import type { Planner } from "./model";

type CallData = { elig: EligibilityResponse; options: { id: string; label: string }[] };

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
      const [elig, options] = await Promise.all([
        api<EligibilityResponse>(`/api/workspaces/${w.id}/eligibility?model=${encodeURIComponent(model)}`),  // prettier-ignore
        api<{ id: string; label: string }[]>(`/api/workspaces/${w.id}/targets`),
      ]);
      return { elig, options };
    },
    [targetKey],
    { delay: 300, enabled: !!ws },
  );

  const planKey = ws
    ? JSON.stringify([ws.target, ws.partners, ws.wps, ws.duration, ws.costs, ws.steps_done, ws.deadline_override, ws.agent_data.impact_plan, ws.agent_data.work_plan])  // prettier-ignore
    : "";
  const planner = useReportedLoad<Planner>(
    ERROR_KEYS.planner,
    "The Planner 🗺️ could not update your plan",
    async () => {
      const w = ws!;
      await saveNow(w, {
        wps: w.wps,
        duration: w.duration,
        costs: w.costs,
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
