"use client";

// 🗓️ Management and Implementation: the list of work packages (Part B table 3.1a) and the
// Gantt chart, checked by the Planner 🗺️, and the section 3 tables (WorkPlanPanel) drafted by
// the 🧭🤖 Project Manager Agent.

import WorkPlanPanel, { fullPlan, withoutWp, wpPersonMonths, type WorkPlanData } from "@/components/WorkPlanPanel";
import { api, type Workspace } from "@/lib/api";
import { ERROR_KEYS } from "@/lib/errorKeys";
import { useReportedStep } from "@/lib/useReportedLoad";
import { partnerLabel, useWorkspace } from "@/lib/workspace";
import ManagementView from "@/views/plan/ManagementView";
import { COLORS } from "./model";
import { usePlanning } from "./PlanningContext";

type Change<T> = React.ChangeEvent<T>;

export default function ManagementTab() {
  const { ws, agent, applyResult, data, editAgentData, planner, saveLatest } = usePlanning();
  const { update, setLocal } = useWorkspace();
  const attempt = useReportedStep();
  const d = ws.duration;
  const ids = new Set(ws.partners.map((p) => p.id));
  const plan = fullPlan(data.work_plan as Partial<WorkPlanData> | undefined);

  const wps = ws.wps.map((w, i) => {
    const st = Math.min(Math.max(1, w.start || 1), d);
    const en = Math.min(Math.max(st, w.end || st), d);
    const lead = ws.partners.findIndex((p) => p.id === w.lead);
    const setWp = (patch: Partial<Workspace["wps"][number]>) =>
      update({ wps: ws.wps.map((x) => (x.id === w.id ? { ...x, ...patch } : x)) });
    return {
      id: w.id,
      code: "WP" + (i + 1),
      pm: wpPersonMonths(plan, "WP" + (i + 1), ws.partners.length),
      name: w.name,
      start: st,
      end: en,
      color: COLORS[i % COLORS.length],
      leadName: lead >= 0 && ids.has(w.lead ?? -1) ? partnerLabel(ws.partners, lead) : "no lead yet",
      left: (((st - 1) / d) * 100).toFixed(2),
      width: (((en - st + 1) / d) * 100).toFixed(2),
      onName: (e: Change<HTMLInputElement>) => setWp({ name: e.target.value }),
      onStart: (e: Change<HTMLInputElement>) => setWp({ start: parseInt(e.target.value, 10) || 1 }),
      onEnd: (e: Change<HTMLInputElement>) => setWp({ end: parseInt(e.target.value, 10) || 1 }),
      remove: () => {
        update({ wps: ws.wps.filter((x) => x.id !== w.id) });
        // the tables follow: a removed WP's rows lose their link, later WPs move up one code
        if (data.work_plan) editAgentData({ work_plan: withoutWp(plan, i + 1) });
      },
      leads: ws.partners.map((p, pi) => {
        const on = w.lead === p.id;
        return { name: partnerLabel(ws.partners, pi), on, off: !on, pick: () => setWp({ lead: p.id }) };
      }),
    };
  });
  const nextWp = ws.wps.reduce((m, w) => Math.max(m, w.id), 0) + 1;

  // the agent also rewrites the work packages: load the whole Workspace again
  const refreshAll = () =>
    attempt(ERROR_KEYS.refresh, "The new results could not be loaded", async () =>
      setLocal(await api<Workspace>(`/api/workspaces/${ws.id}`)),
    );
  const workPlanPanel = (
    <WorkPlanPanel
      ws={ws}
      plan={(data.work_plan as WorkPlanData) || null}
      onChange={(p) => editAgentData({ work_plan: p })}
      onGenerate={() =>
        agent.run("work_plan", {}, { onResult: (r) => { applyResult(r); refreshAll(); } }, saveLatest((w) => ({ wps: w.wps, duration: w.duration, partners: w.partners })))  // prettier-ignore
      }
      busy={agent.busy === "work_plan"}
      status={agent.status}
      tips={[]}
    />
  );

  const v = {
    duration: d,
    onDuration: (e: Change<HTMLSelectElement>) => update({ duration: parseInt(e.target.value, 10) || 36 }),  // prettier-ignore
    wps,
    gantt: wps,
    monthTicks: [1, Math.round(d / 4), Math.round(d / 2), Math.round((d * 3) / 4), d].map((m) => ({ label: m })),  // prettier-ignore
    planTips: (planner?.tips || []).map((t) => ({ text: t })),
    addWp: () => update({ wps: [...ws.wps, { id: nextWp, name: "New work package", start: 1, end: Math.min(12, d), lead: ws.partners[0]?.id ?? null }] }),  // prettier-ignore
    workPlanPanel,
  };
  return <ManagementView v={v} />;
}
