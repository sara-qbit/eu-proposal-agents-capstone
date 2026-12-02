"use client";

// Shared logic for the Pager-Proposal and Four Page Proposal pages: generate, show the draft,
// let the Evaluator score it and the partners decide (human in the loop).

import { useEffect, useState } from "react";
import ReviewPanel, { type Evaluation, type Weakness } from "@/components/ReviewPanel";
import { doneStatus, resumeAction, type AgentEvent } from "@/lib/actions";
import { api, type EligibilityResponse } from "@/lib/api";
import { useErrors } from "@/lib/errors";
import { AGENT_ERROR_TITLE, useAgent } from "@/lib/useAgent";
import { saveNow, useWorkspace } from "@/lib/workspace";

type Draft = {
  kind: string;
  title: string;
  parts: { key: string; heading: string; by: "sea" | "pm" | "auto"; paras: string[] }[];
  evaluations: Evaluation[];
  status: "in_review" | "accepted" | "terminated" | "preview";
  thread_id?: string;
  for_target: string;
  can_revise?: boolean;
  options?: string[];
};

const clean = (t: string) => t.replace(/\*\*/g, "").replace(/^#+\s*/gm, "");

function euro(n: number) {
  return "€" + Math.round(n).toLocaleString("en-US");
}

export function useDraftValues(kind: "pager" | "four") {
  const { ws, update, setLocal, applyAgentResult, model } = useWorkspace();
  const agent = useAgent(ws?.id, model);
  const { report, dismiss } = useErrors();
  const [reload, setReload] = useState(0); // Retry of a failed load reruns the effect
  const [elig, setElig] = useState<EligibilityResponse | null>(null);
  const [options, setOptions] = useState<{ id: string; label: string }[]>([]);
  const [budget, setBudget] = useState<number | null>(null);
  const [resuming, setResuming] = useState("");

  useEffect(() => {
    if (!ws) return;
    const t = setTimeout(async () => {
      try {
        await saveNow(ws, { target: ws.target });
        const [e, o, p] = await Promise.all([
          api<EligibilityResponse>(`/api/workspaces/${ws.id}/eligibility?model=${encodeURIComponent(model)}`),  // prettier-ignore
          api<{ id: string; label: string }[]>(`/api/workspaces/${ws.id}/targets`),
          api<{ total_eu: number }>(`/api/workspaces/${ws.id}/planner`),
        ]);
        setElig(e);
        setOptions(o);
        setBudget(p.total_eu);
        dismiss("draft-inputs");
      } catch (e) {
        report("draft-inputs", "The call and plan for this draft could not be loaded", e, () => setReload((n) => n + 1));  // prettier-ignore
      }
    }, 300);
    return () => clearTimeout(t);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [ws?.id, ws?.target, reload]);

  if (!ws) return null;
  const data = ws.agent_data as Record<string, unknown>;
  const draft = data[kind] as Draft | undefined;
  const ideas = (data.ideas as { title: string }[]) || [];
  const focus = typeof data.focus_idea === "number" ? (data.focus_idea as number) : 0;
  const mainIdea = ideas[focus] || ideas[0];
  const callName = elig?.title || "your project (no call selected yet)";
  const pagerAccepted = (data.pager as Draft | undefined)?.status === "accepted";
  const docInputs = [
    elig?.call ? "call and scope" : "no call yet",
    mainIdea ? `idea “${mainIdea.title}”` : "no idea generated yet",
    ws.trl_set_by_user ? `TRL ${ws.trl_initial} → ${ws.trl_target} (your estimate)` : "TRL as stated by the call",
    `${ws.partners.length} partners`,
    `${ws.wps.length} work packages`,
    budget !== null ? `budget ${euro(budget)} EU contribution` : "budget",
    `${ws.projects.length} fed projects`,
    ...(kind === "four" ? [pagerAccepted ? "your accepted Pager as the Abstract" : "no accepted Pager yet"] : []),  // prettier-ignore
  ].join(" · ");

  const applyResult = applyAgentResult;

  const refresh = async () => {
    try {
      const fresh = await api<Record<string, unknown>>(`/api/workspaces/${ws.id}/agent-data`);
      setLocal((cur) => cur && { ...cur, agent_data: fresh });
      dismiss("draft-refresh");
    } catch (e) {
      report("draft-refresh", "The latest draft could not be loaded", e, refresh);
    }
  };

  // agent.run reports its own errors (with Retry)
  const generate = () =>
    agent.run(kind, {}, { onResult: applyResult, onReview: () => refresh() }).then(refresh);

  const onDecide = async (decision: string, weaknesses?: Weakness[]) => {
    if (!draft?.thread_id) return;
    setResuming(decision);
    agent.setStatus(decision === "revise" ? "⚛️🤖 and 🧭🤖 are revising the flagged parts; then the 🧑‍⚖️ Evaluator scores again…" : "Saving your decision…");  // prettier-ignore
    await resumeAction(ws.id, draft.thread_id, { decision, weaknesses }, (e: AgentEvent) => {
      if (e.type === "progress") agent.setStatus(e.text);
      if (e.type === "notice") agent.setStatus(`⚠️ ${e.text}`);
      if (e.type === "error") {
        agent.setStatus(e.message);
        report(`decide:${kind}`, AGENT_ERROR_TITLE, e, () => onDecide(decision, weaknesses));
      }
      if (e.type === "result") {
        agent.setStatus(doneStatus(e));
        dismiss(`decide:${kind}`);
      }
    });
    await refresh();
    setResuming("");
  };

  const busy = agent.busy === kind || !!resuming;
  const reviewing = draft?.status === "in_review";
  const statusLabel = !draft
    ? "draft"
    : draft.status === "accepted"
      ? kind === "four" ? "accepted · the partners proceed" : "accepted"  // prettier-ignore
      : draft.status === "terminated"
        ? "terminated"
        : draft.status === "preview"
          ? "preview template (no AI connection, no Evaluator score)"
        : `draft · round ${draft.evaluations.length} · waiting for your decision`;

  const review = draft && draft.evaluations?.length ? (
    <ReviewPanel
      key={`${draft.thread_id}-${draft.evaluations.length}`}
      evaluations={draft.evaluations}
      reviewing={reviewing && !busy}
      options={draft.options || []}
      canRevise={draft.can_revise ?? false}
      busy={busy}
      onDecide={onDecide}
    />
  ) : null;

  const sections = (draft?.parts || []).map((p) => ({
    heading: p.heading,
    bySea: p.by === "sea",
    byPm: p.by === "pm",
    byAuto: p.by === "auto",
    paras: p.paras.map((t) => ({ t: clean(t) })),
  }));

  return {
    v: {
      target: ws.target,
      callOptions: options.filter((o) => !o.id.startsWith("gen-")),
      onTarget: (e: React.ChangeEvent<HTMLSelectElement>) => update({ target: e.target.value }),
      callName,
      docInputs,
      busyText: agent.status || "⚛️🤖 and 🧭🤖 are writing your draft together…",
      review,
      statusLabel,
      [`${kind}Gen`]: generate,
      [`${kind}Busy`]: busy,
      [`${kind}Note`]: !busy && agent.status ? agent.status : "",
      [`${kind}Has`]: !!draft,
      [`${kind}Stale`]: !!draft && draft.for_target !== ws.target,
      [`${kind}Title`]: clean(draft?.title || ""),
      [`${kind}For`]: callName,
      [`${kind}Sections`]: sections,
    },
    dialog: agent.dialog,
  };
}
