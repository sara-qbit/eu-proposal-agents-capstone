"use client";

// What the planning tabs share: the Workspace, one agent runner (one Action at a time), the
// call and Planner data, the chats, and the values derived from them. The page builds it once
// with usePlanningState(); each tab reads it with usePlanning().

import { createContext, useContext, useState } from "react";
import type { Workspace } from "@/lib/api";
import { useAgent } from "@/lib/useAgent";
import { useLatest } from "@/lib/useReportedLoad";
import { useWorkspace } from "@/lib/workspace";
import { KQ, trlOf, type Idea, type PmPartners, type SeaPartners } from "./model";
import { useChats } from "./useChats";
import { usePlanningData } from "./usePlanningData";

export type Tab = "partners" | "idea" | "projects" | "impact" | "management" | "preparation" | "funding" | "fin";  // prettier-ignore

export function usePlanningState() {
  const { ws, update, setLocal, saveAgentData, applyAgentResult, model, saveNow, readOnly } = useWorkspace();
  // saves before an Action (also on Retry, later) send the latest edits
  const latestWs = useLatest(ws);
  const agent = useAgent(ws?.id, model);
  const [tab, setTab] = useState<Tab>("partners");
  // the "add a funded project" form keeps its text across tab switches
  const [newProj, setNewProj] = useState({ name: "", result: "" });
  const { elig, options, planner } = usePlanningData(ws, model, saveNow);
  const chats = useChats(ws?.id, ws?.target, agent);
  if (!ws) return null;

  const data = ws.agent_data as Record<string, unknown>;
  const ideas = (data.ideas as Idea[]) || [];
  const focus = typeof data.focus_idea === "number" ? (data.focus_idea as number) : undefined;
  const focusIdea = focus !== undefined ? ideas[focus] : undefined;
  const call = elig?.call || null;
  const isCall = !!call && call.status !== "Closed";
  const partnersFresh = data.partners_for === ws.target;
  const trl = trlOf(planner, ws);

  /** A save of the edits an Action reads, run before it starts (and again on Retry). */
  const saveLatest = (pick: (w: Workspace) => Partial<Workspace>) => () => {
    const w = latestWs.current ?? ws;
    return saveNow(w, pick(w));
  };

  // --- Funded Projects / publications / key questions → "always fed" line
  const pubList = ws.pubs.trim() ? ws.pubs.trim().split("\n").filter((x) => x.trim()) : [];
  const kqAnswered = KQ.filter((x) => (ws.key_answers[x.key] || "").trim()).length;
  const extra = ws.search.extra;
  const knowsLine =
    "Always fed with: call (" + (isCall ? elig!.title : "no specific call yet") + ") · " +
    ws.projects.length + (ws.projects.length === 1 ? " project" : " projects") + " · " +
    pubList.length + (pubList.length === 1 ? " publication" : " publications") +
    " · expertise" + (extra.trim() ? ` (${extra.trim()})` : " (none yet)") +
    ` · ${trl.label} · ${kqAnswered}/5 key questions answered`;

  return {
    ws,
    readOnly,
    update,
    setLocal,
    saveAgentData,
    applyResult: applyAgentResult,
    /** Typing in the agents' tables: save after a short pause. */
    editAgentData: (patch: Record<string, unknown>) => saveAgentData(patch, 600),
    model,
    agent,
    tab,
    setTab,
    elig,
    options,
    planner,
    chats,
    newProj,
    setNewProj,
    data,
    ideas,
    focus,
    focusTitle: focusIdea ? focusIdea.title : "",
    call,
    isCall,
    sea: partnersFresh ? (data.sea_partners as SeaPartners | undefined) : undefined,
    pm: partnersFresh ? (data.pm_partners as PmPartners | undefined) : undefined,
    trl,
    knowsLine,
    saveLatest,
    saveIdeaInputs: saveLatest((w) => ({ projects: w.projects, pubs: w.pubs, search: w.search, trl_initial: w.trl_initial, trl_target: w.trl_target })),  // prettier-ignore
  };
}

export type Planning = NonNullable<ReturnType<typeof usePlanningState>>;

const PlanningContext = createContext<Planning | null>(null);
export const PlanningProvider = PlanningContext.Provider;

export function usePlanning(): Planning {
  const ctx = useContext(PlanningContext);
  if (!ctx) throw new Error("usePlanning must be used inside PlanningProvider");
  return ctx;
}
