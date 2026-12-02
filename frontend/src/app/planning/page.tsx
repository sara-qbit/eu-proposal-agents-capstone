"use client";

// Planning & Preparation: port of the mockup's planning values (renderVals) onto the agents
// (⚛️🤖 Scientific Excellence, 🧭🤖 Project Manager) and the rule-based Planner 🗺️.

import { useRouter } from "next/navigation";
import { useCallback, useEffect, useRef, useState } from "react";
import IdeaAssessPanel, { type IdeaAssessment, type ImprovedIdea } from "@/components/IdeaAssessPanel";
import ImpactPanel, { type ImpactPlan } from "@/components/ImpactPanel";
import MemoryPanel from "@/components/MemoryPanel";
import MiniChat from "@/components/MiniChat";
import ProjectListPanel from "@/components/ProjectListPanel";
import WorkPlanPanel, { type WorkPlanData } from "@/components/WorkPlanPanel";
import { api, type EligibilityResponse, type Workspace } from "@/lib/api";
import { useErrors } from "@/lib/errors";
import { useAgent } from "@/lib/useAgent";
import { partnerLabel, saveNow, useWorkspace } from "@/lib/workspace";
import PlanView from "@/views/PlanView";

type Planner = {
  trl?: { source: "call" | "user" | "none"; start: number | null; target: number | null; quote: string; call_range: [number, number] | null; annex_b: Record<string, string> };  // prettier-ignore
  tips: string[];
  impact_tips: string[];
  steps: { title: string; detail: string; done: boolean; when: string; late: boolean }[];
  prep_done: number;
  prep_total: number;
  prep_hint: string;
  deadline_iso: string;
  days_left_label: string;
  deadline_note: string;
  funding: Record<string, string | number | boolean>;
  budget_rows: {
    id: number;
    label: string;
    kind: string;
    rate: number;
    personnel: number;
    other: number;
    sub: number;
    indirectFmt: string;
    totalFmt: string;
    euFmt: string;
  }[];
  total_costs: number;
  total_eu: number;
  budget_ok: boolean;
  budget_msg: string;
};

type Idea = {
  title: string;
  summary: string;
  builds_on: string;
  beyond: string;
  excellence: string;
  publications: string[];
  citations: string[];
};
type RolePlan = { role: string; org_type: string; why: string; skills: string[] };
type SeaPartners = {
  scope_summary: string;
  expertise: { skill: string; why: string; core: boolean }[];
  core_partners: RolePlan[];
  minimum_optimum: number;
};
type PmPartners = {
  manageable_maximum: number;
  optional_partners: { role: string; org_type: string; reason: string }[];
  suggestions: { role: string; organisations: { name: string; country: string; type: string; evidence: string }[] }[];  // prettier-ignore
  notes: string[];
};
// "notice": the fallback model wrote the answer above it
type Msg = { role: "user" | "agent" | "notice"; text: string };

const COLORS = ["#0b62e8", "#15803d", "#b45309", "#7e22ce", "#0e7490", "#be185d"];
const KQ = [
  { key: "why", q: "Why bother?", hint: "What problem are you trying to solve?" },
  { key: "eu", q: "Is it a European priority?", hint: "Could it be solved at national level?" },
  { key: "avail", q: "Is the solution already available?", hint: "Product, service, technology transfer" },  // prettier-ignore
  { key: "now", q: "Why now?", hint: "What would happen if this research was not completed now?", killer: true },  // prettier-ignore
  { key: "you", q: "Why you?", hint: "Do you have the best consortium to do this work?" },
];
type Band = { name: string; min: number; max: number; skill: string; text: string };
const BANDS: Record<string, Band> = {
  low: { name: "Fundamental research", min: 3, max: 6, skill: "Fundamental research", text: "The project ends at an early TRL, so strong scientific partners and complementary disciplines matter most. Industry mainly steers future use." },  // prettier-ignore
  mid: { name: "Validation and demonstration", min: 4, max: 9, skill: "Prototyping and validation", text: "The project takes results from the lab to a relevant environment, so you need technology developers, testers and real users." },  // prettier-ignore
  high: { name: "Deployment and market", min: 5, max: 12, skill: "Industrialisation and deployment", text: "The project ends close to market, so industry and real operators lead, with several pilots to prove replication." },  // prettier-ignore
};

function euro(n: number) {
  return "€" + Math.round(n).toLocaleString("en-US");
}

export default function PlanningPage() {
  const { ws, update, setLocal, saveAgentData, applyAgentResult, model } = useWorkspace();
  // saves before an Action (also on Retry, later) send the latest edits
  const latestWs = useRef(ws);
  latestWs.current = ws;
  const { report, dismiss } = useErrors();
  const router = useRouter();
  const agent = useAgent(ws?.id, model);
  const [tab, setTab] = useState("partners");
  const [elig, setElig] = useState<EligibilityResponse | null>(null);
  const [options, setOptions] = useState<{ id: string; label: string }[]>([]);
  const [planner, setPlanner] = useState<Planner | null>(null);
  const [seaChat, setSeaChat] = useState<Msg[]>([]);
  const [pmChat, setPmChat] = useState<Msg[]>([]);
  const [drafts, setDrafts] = useState({ sea: "", pm: "", chat: "", impact: "" });
  const [newProj, setNewProj] = useState({ name: "", result: "" });
  const [notes, setNotes] = useState({ idea: "", kq: "" });
  // Retry of a failed load reruns its effect
  const [callReload, setCallReload] = useState(0);
  const [planReload, setPlanReload] = useState(0);

  // the call (target) and its rules
  const targetKey = ws ? JSON.stringify([ws.target, ws.partners]) : "";
  useEffect(() => {
    if (!ws) return;
    const t = setTimeout(async () => {
      try {
        await saveNow(ws, { target: ws.target, partners: ws.partners });
        const [e, o] = await Promise.all([
          api<EligibilityResponse>(`/api/workspaces/${ws.id}/eligibility?model=${encodeURIComponent(model)}`),  // prettier-ignore
          api<{ id: string; label: string }[]>(`/api/workspaces/${ws.id}/targets`),
        ]);
        setElig(e);
        setOptions(o);
        dismiss("call");
      } catch (e) {
        report("call", "The call and its rules could not be loaded", e, () => setCallReload((n) => n + 1));  // prettier-ignore
      }
    }, 300);
    return () => clearTimeout(t);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [targetKey, callReload]);

  // the rule-based Planner, rerun after every change
  const planKey = ws
    ? JSON.stringify([ws.target, ws.partners, ws.wps, ws.duration, ws.costs, ws.steps_done, ws.deadline_override, ws.agent_data.impact_plan, ws.agent_data.work_plan])  // prettier-ignore
    : "";
  useEffect(() => {
    if (!ws) return;
    const t = setTimeout(async () => {
      try {
        await saveNow(ws, {
          wps: ws.wps,
          duration: ws.duration,
          costs: ws.costs,
          steps_done: ws.steps_done,
          deadline_override: ws.deadline_override,
        });
        setPlanner(await api<Planner>(`/api/workspaces/${ws.id}/planner`));
        dismiss("planner");
      } catch (e) {
        report("planner", "The Planner 🗺️ could not update your plan", e, () => setPlanReload((n) => n + 1));  // prettier-ignore
      }
    }, 500);
    return () => clearTimeout(t);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [planKey, planReload]);

  // chat histories (short-term memory lives in the backend)
  const loadChats = useCallback(async () => {
    if (!ws) return;
    try {
      const [s, p] = await Promise.all([
        api<Msg[]>(`/api/workspaces/${ws.id}/chat/sea`),
        api<Msg[]>(`/api/workspaces/${ws.id}/chat/pm`),
      ]);
      setSeaChat(s);
      setPmChat(p);
      dismiss("chats");
    } catch (e) {
      report("chats", "The chat history could not be loaded", e, () => loadChats());
    }
  }, [ws?.id, ws?.target]); // eslint-disable-line react-hooks/exhaustive-deps
  useEffect(() => {
    loadChats();
  }, [loadChats]);

  if (!ws) return <main style={{ flex: 1, padding: "40px 32px" }}>Loading…</main>;

  const data = ws.agent_data as Record<string, unknown>;
  const otherCalls = Object.keys((data.by_call as Record<string, unknown>) || {}).filter((c) => c !== ws.target);  // prettier-ignore
  const ideas = (data.ideas as Idea[]) || [];
  const focus = typeof data.focus_idea === "number" ? (data.focus_idea as number) : undefined;
  const kqAns = (data.kq_answers as Record<string, string>) || {};
  const call = elig?.call || null;
  const rules = { text: elig?.conditions || [] };
  const isCall = !!call && call.status !== "Closed";
  const partnersFresh = data.partners_for === ws.target;
  const sea = partnersFresh ? (data.sea_partners as SeaPartners | undefined) : undefined;
  const pm = partnersFresh ? (data.pm_partners as PmPartners | undefined) : undefined;

  const applyResult = applyAgentResult;
  const saveLatest = (pick: (w: Workspace) => Partial<Workspace>) => () => {
    const w = latestWs.current ?? ws;
    return saveNow(w, pick(w));
  };
  // the edits an Action reads, saved before it starts
  const saveIdeaInputs = saveLatest((w) => ({ projects: w.projects, pubs: w.pubs, search: w.search, trl_initial: w.trl_initial, trl_target: w.trl_target }));  // prettier-ignore
  const saveAnswers = saveLatest((w) => ({ key_answers: w.key_answers }));

  // --- TRL and bands (deterministic, from the mockup)
  // v1.6: the TRL comes from the call (planner.trl); never a silent default
  const trlInfo = planner?.trl;
  const trlSource = trlInfo?.source ?? (ws.trl_set_by_user ? "user" : "none");
  const trlStart = trlInfo?.start ?? ws.trl_initial;
  const trlTarget = trlInfo?.target ?? ws.trl_target;
  const trlLabel =
    trlSource === "none" ? "TRL not stated by the call"
      : trlSource === "call" ? `TRL ${trlInfo?.start ? `${trlStart} → ` : ""}${trlTarget} (from the call)`
        : `TRL ${trlStart} → ${trlTarget} (your own estimate)`;  // prettier-ignore
  const annex = (n: number | null | undefined) => (n && trlInfo?.annex_b?.[String(n)]) || "";
  const trlNote =
    trlSource === "call"
      ? `From the call: “${trlInfo?.quote}” TRL ${trlTarget} = ${annex(trlTarget)} (General Annex B).`
      : trlSource === "user"
        ? "This call does not state a TRL. The values below are your own estimate; the agents present them as your choice."  // prettier-ignore
        : "This call does not state a TRL, so the agents will not use one. Set your own estimate below only if it helps your project.";  // prettier-ignore
  const band = trlSource === "none" ? BANDS.mid : trlTarget <= 3 ? BANDS.low : trlTarget <= 6 ? BANDS.mid : BANDS.high;
  const legalRule = rules.text[0] || "";

  // --- Best Partners: from the agents once they ran, else the band defaults
  const coreRoles = sea
    ? sea.core_partners.map((r, i) => ({
        num: i + 1,
        role: r.role,
        org: r.org_type,
        why: r.why,
        skills: [band.skill, ...r.skills].map((k) => ({ t: k })),
      }))
    : [];
  const pMin = sea ? sea.minimum_optimum || coreRoles.length : band.min;
  const pMax = pm ? Math.max(pMin, pm.manageable_maximum) : Math.max(pMin, band.max);
  const optRoles = pm
    ? pm.optional_partners.map((r, i) => ({ num: pMin + i + 1, role: r.role, org: r.org_type, why: r.reason }))  // prettier-ignore
    : [];
  const pmNotes = pm
    ? pm.notes.map((t) => ({ t }))
    : [
        { t: "Partner 1 coordinates. Give every core partner the lead of at least one work package." },  // prettier-ignore
        { t: pMax >= 9 ? `With ${pMax} partners, set up a steering committee and a small executive board.` : `With up to ${pMax} partners, one steering committee is enough.` },  // prettier-ignore
      ];

  // --- Funded Projects / publications / key questions → "always fed" line
  const pubList = ws.pubs.trim() ? ws.pubs.trim().split("\n").filter((x) => x.trim()) : [];
  const kqAnswered = KQ.filter((x) => (ws.key_answers[x.key] || "").trim()).length;
  const extra = ws.search.extra;
  const knowsLine =
    "Always fed with: call (" + (isCall ? elig!.title : "no specific call yet") + ") · " +
    ws.projects.length + (ws.projects.length === 1 ? " project" : " projects") + " · " +
    pubList.length + (pubList.length === 1 ? " publication" : " publications") +
    " · expertise" + (extra.trim() ? ` (${extra.trim()})` : " (none yet)") +
    ` · ${trlLabel} · ${kqAnswered}/5 key questions answered`;

  const chatList = (list: Msg[]) =>
    list.map((m) => ({
      text: m.role === "notice" ? `⚠️ ${m.text}` : m.text,
      isUser: m.role === "user",
      isAgent: m.role !== "user",
    }));

  const sendChat = (who: "sea" | "pm", draftKey: "sea" | "pm" | "chat" | "impact") => {
    const text = drafts[draftKey].trim();
    if (!text || agent.busy) return;
    const setList = who === "sea" ? setSeaChat : setPmChat;
    setDrafts({ ...drafts, [draftKey]: "" });
    setList((l) => [...l, { role: "user", text }, { role: "agent", text: "…" }]);
    let streamed = "";
    const focusTitle = focus !== undefined && ideas[focus] ? ideas[focus].title : "";
    agent.run(
      who === "sea" ? "chat_sea" : "chat_pm",
      { message: text, focus: who === "sea" ? focusTitle : "" },
      {
        onToken: (t) => {
          streamed += t;
          setList((l) => [...l.slice(0, -1), { role: "agent", text: streamed }]);
        },
        onMessage: (t) => setList((l) => [...l.slice(0, -1), { role: "agent", text: t || streamed }]),
        onNotice: (t) => {
          streamed = ""; // the broken answer is dropped; the fallback model answers from the start
          setList((l) => [...l.slice(0, -1), { role: "notice", text: t }, { role: "agent", text: "…" }]);
        },
        onResult: () => loadChats(),
        onError: (msg) => setList((l) => [...l.slice(0, -1), { role: "agent", text: msg }]),
      },
    );
  };

  // --- Planner values (from the backend)
  const ids = new Set(ws.partners.map((p) => p.id));
  const wps = ws.wps.map((w, i) => {
    const st = Math.min(Math.max(1, w.start || 1), ws.duration);
    const en = Math.min(Math.max(st, w.end || st), ws.duration);
    const lead = ws.partners.findIndex((p) => p.id === w.lead);
    const setWp = (patch: Partial<Workspace["wps"][number]>) =>
      update({ wps: ws.wps.map((x) => (x.id === w.id ? { ...x, ...patch } : x)) });
    return {
      id: w.id,
      code: "WP" + (i + 1),
      name: w.name,
      start: st,
      end: en,
      color: COLORS[i % COLORS.length],
      leadName: lead >= 0 && ids.has(w.lead ?? -1) ? partnerLabel(ws.partners, lead) : "no lead yet",
      left: (((st - 1) / ws.duration) * 100).toFixed(2),
      width: (((en - st + 1) / ws.duration) * 100).toFixed(2),
      onName: (e: React.ChangeEvent<HTMLInputElement>) => setWp({ name: e.target.value }),
      onStart: (e: React.ChangeEvent<HTMLInputElement>) => setWp({ start: parseInt(e.target.value, 10) || 1 }),  // prettier-ignore
      onEnd: (e: React.ChangeEvent<HTMLInputElement>) => setWp({ end: parseInt(e.target.value, 10) || 1 }),  // prettier-ignore
      remove: () => update({ wps: ws.wps.filter((x) => x.id !== w.id) }),
      leads: ws.partners.map((p, pi) => {
        const on = w.lead === p.id;
        return { name: partnerLabel(ws.partners, pi), on, off: !on, pick: () => setWp({ lead: p.id }) };
      }),
    };
  });
  const d = ws.duration;
  const monthTicks = [1, Math.round(d / 4), Math.round(d / 2), Math.round((d * 3) / 4), d].map((m) => ({ label: m }));  // prettier-ignore
  const nextWp = ws.wps.reduce((m, w) => Math.max(m, w.id), 0) + 1;
  const fr = planner?.funding || {};
  const budgetRows = (planner?.budget_rows || []).map((b) => {
    const setCost = (field: "personnel" | "other" | "sub", v: string) => {
      const cur = ws.costs[String(b.id)] || { personnel: 0, other: 0, sub: 0 };
      update({ costs: { ...ws.costs, [String(b.id)]: { ...cur, [field]: Math.max(0, Number(v) || 0) } } });  // prettier-ignore
    };
    return {
      ...b,
      onPersonnel: (e: React.ChangeEvent<HTMLInputElement>) => setCost("personnel", e.target.value),
      onOther: (e: React.ChangeEvent<HTMLInputElement>) => setCost("other", e.target.value),
      onSub: (e: React.ChangeEvent<HTMLInputElement>) => setCost("sub", e.target.value),
    };
  });
  const steps = (planner?.steps || []).map((st, i) => ({
    ...st,
    toggle: (e: React.ChangeEvent<HTMLInputElement>) =>
      update({ steps_done: { ...ws.steps_done, [String(i)]: e.target.checked } }),
  }));

  const partnersBusy = agent.busy === "best_partners";
  // typing in the agents' tables: save after a short pause
  const editAgentData = (patch: Record<string, unknown>) => saveAgentData(patch, 600);
  const refreshAll = async () => {
    try {
      setLocal(await api<Workspace>(`/api/workspaces/${ws.id}`));
      dismiss("refresh");
    } catch (e) {
      report("refresh", "The new results could not be loaded", e, refreshAll);
    }
  };
  const impactPanel = (
    <>
    <ImpactPanel
      plan={(data.impact_plan as ImpactPlan) || null}
      onChange={(p) => editAgentData({ impact_plan: p })}
      onGenerate={() =>
        agent.run("impact", {}, { onResult: applyResult }, saveLatest((w) => ({ wps: w.wps, search: w.search })))  // prettier-ignore
      }
      busy={agent.busy === "impact"}
      status={agent.busy === "impact" || (tab === "impact" && agent.status) ? agent.status : ""}
      tips={planner?.impact_tips || []}
    />
    <MiniChat
      title="Ask the ⚛️🤖 Scientific Excellence Agent about impact"
      hint="Same agent and conversation as in Best Partners and Best Idea; it knows your impact plan."
      messages={seaChat}
      draft={drafts.impact}
      onDraft={(t) => setDrafts({ ...drafts, impact: t })}
      onSend={() => sendChat("sea", "impact")}
      busy={!!agent.busy}
    />
    </>
  );
  const projectListPanel = (
    <ProjectListPanel key={ws.target} wsId={ws.id} target={ws.target} isCall={isCall} model={model} funded={ws.projects} />  // prettier-ignore
  );
  const useImprovedIdea = (idea: ImprovedIdea) => {
    const rest = ideas.filter((x) => x.title !== idea.title).slice(0, 2);
    saveAgentData({ ideas: [idea, ...rest], focus_idea: 0 });
  };
  const ideaAssessPanel = (
    <IdeaAssessPanel
      key={ws.target}
      assessment={data.idea_assessment as IdeaAssessment | undefined}
      busy={!!agent.busy}
      status={agent.busy === "assess_idea" ? agent.status : ""}
      onAssess={(idea) =>
        agent.run("assess_idea", { message: idea }, { onResult: applyResult }, saveIdeaInputs)
      }
      onUse={useImprovedIdea}
    />
  );
  const workPlanPanel = (
    <WorkPlanPanel
      ws={ws}
      plan={(data.work_plan as WorkPlanData) || null}
      onChange={(p) => editAgentData({ work_plan: p })}
      onGenerate={() =>
        agent.run("work_plan", {}, { onResult: (d) => { applyResult(d); refreshAll(); } }, saveLatest((w) => ({ wps: w.wps, duration: w.duration, partners: w.partners })))  // prettier-ignore
      }
      busy={agent.busy === "work_plan"}
      status={agent.busy === "work_plan" || (tab === "planning" && agent.status) ? agent.status : ""}
      tips={[]}
    />
  );
  const v = {
    isPlan: true,
    target: ws.target,
    callOptions: options.filter((o) => !o.id.startsWith("gen-")),
    onTarget: (e: React.ChangeEvent<HTMLSelectElement>) => update({ target: e.target.value }),
    targetTitle: elig?.title || "",
    targetUrl: call?.url || "",
    goElig: (e?: React.MouseEvent) => {
      e?.preventDefault();
      router.push("/eligibility");
    },
    // tabs
    tabPartners: tab === "partners", notTabPartners: tab !== "partners", goPartners: () => setTab("partners"),  // prettier-ignore
    tabOpp: tab === "opp", notTabOpp: tab !== "opp", goOpp: () => setTab("opp"),
    tabProjects: tab === "projects", notTabProjects: tab !== "projects", goProjects: () => setTab("projects"),  // prettier-ignore
    tabImpact: tab === "impact", notTabImpact: tab !== "impact", goImpact: () => setTab("impact"),
    tabPlanning: tab === "planning", notTabPlanning: tab !== "planning", goPlanning: () => setTab("planning"),  // prettier-ignore
    tabPreparation: tab === "preparation", notTabPreparation: tab !== "preparation", goPreparation: () => setTab("preparation"),  // prettier-ignore
    tabFunding: tab === "funding", notTabFunding: tab !== "funding", goFunding: () => setTab("funding"),  // prettier-ignore
    tabFin: tab === "fin", notTabFin: tab !== "fin", goFin: () => setTab("fin"),
    // best partners
    agNoCall: !isCall,
    agHasCall: isCall,
    scopeText: sea ? sea.scope_summary : (call?.scope || "").slice(0, 600) + ((call?.scope || "").length > 600 ? "…" : ""),  // prettier-ignore
    scopeSource: sea ? "Summary by the Scientific Excellence Agent from the call’s Scope on the EU Funding & Tenders Portal." : call?.source === "example" ? "Example call (the EU Portal was not reachable)." : "From the call’s Scope on the EU Funding & Tenders Portal.",  // prettier-ignore
    scopeNeeds: sea ? sea.expertise.map((n) => ({ t: n.skill + (n.core ? "" : " (optional)") })) : [],
    runPartners: () => agent.run("best_partners", {}, { onResult: applyResult }),
    partnersBusy,
    partnersButton: partnersBusy ? "⚛️🤖 → 🧭🤖 Working…" : sea ? "⚛️🤖 → 🧭🤖 Ask the agents again" : "⚛️🤖 → 🧭🤖 Read the call and propose partners",  // prettier-ignore
    partnersStatus: partnersBusy || agent.busy === "" ? (partnersBusy ? agent.status : sea ? "" : "The agents read the whole call, decide the expertise it needs and size your consortium.") : "",  // prettier-ignore
    pMin, pMax, bandName: band.name, bandText: band.text, legalRule,
    coreRoles, optRoles, pmNotes,
    hasSuggestions: !!pm && pm.suggestions.length > 0,
    suggestions: pm?.suggestions || [],
    // chats
    seaKnows: knowsLine,
    seaList: chatList(seaChat), seaEmpty: seaChat.length === 0, seaDraft: drafts.sea,
    seaOnDraft: (e: React.ChangeEvent<HTMLTextAreaElement>) => setDrafts({ ...drafts, sea: e.target.value }),  // prettier-ignore
    seaSend: () => sendChat("sea", "sea"),
    pmList: chatList(pmChat), pmEmpty: pmChat.length === 0, pmDraft: drafts.pm,
    pmOnDraft: (e: React.ChangeEvent<HTMLTextAreaElement>) => setDrafts({ ...drafts, pm: e.target.value }),  // prettier-ignore
    pmSend: () => sendChat("pm", "pm"),
    chat: chatList(seaChat), chatEmpty: seaChat.length === 0, chatDraft: drafts.chat,
    onChatDraft: (e: React.ChangeEvent<HTMLTextAreaElement>) => setDrafts({ ...drafts, chat: e.target.value }),  // prettier-ignore
    sendChat: () => sendChat("sea", "chat"),
    chatContext: focus !== undefined && ideas[focus] ? "Discussing: " + ideas[focus].title : "Ask a question or share an idea anytime, or pick “Discuss this idea”.",  // prettier-ignore
    impactPanel,
    workPlanPanel,
    projectListPanel,
    ideaAssessPanel,
    // TRL
    trlStart: String(trlStart),
    trlTarget: String(trlTarget),
    onTrlStart: (e: React.ChangeEvent<HTMLSelectElement>) => update({ trl_initial: +e.target.value, trl_set_by_user: true }),  // prettier-ignore
    onTrlTarget: (e: React.ChangeEvent<HTMLSelectElement>) => update({ trl_target: +e.target.value, trl_set_by_user: true }),  // prettier-ignore
    trlNote,
    trlLabel,
    trlSteps: [1, 2, 3, 4, 5, 6, 7, 8, 9].map((n) => ({
      n,
      color: trlSource === "none" ? "#ede9fe" : n < trlStart ? "#9ca3af" : n <= trlTarget ? "#7c3aed" : "#ede9fe",
      weight: n === trlStart || n === trlTarget ? "700" : "400",
    })),
    trlSummary: trlSource === "none" ? "No TRL for this call." : trlTarget < trlStart ? "The targeted TRL is lower than the initial one. Please check." : trlTarget === trlStart ? `Your project stays at TRL ${trlStart}.` : `Your project moves from TRL ${trlStart} to TRL ${trlTarget}. RIAs usually stay at lower TRLs; IAs aim higher.`,  // prettier-ignore
    // fed knowledge
    projects: ws.projects.map((p) => ({
      name: p.name,
      result: p.results || "No details yet",
      remove: () => update({ projects: ws.projects.filter((x) => x.id !== p.id) }),
    })),
    newProjName: newProj.name,
    newProjResult: newProj.result,
    onNewProjName: (e: React.ChangeEvent<HTMLInputElement>) => setNewProj({ ...newProj, name: e.target.value }),  // prettier-ignore
    onNewProjResult: (e: React.ChangeEvent<HTMLInputElement>) => setNewProj({ ...newProj, result: e.target.value }),  // prettier-ignore
    addProject: () => {
      const n = newProj.name.trim();
      if (!n) return;
      const r = newProj.result.trim();
      const id = ws.projects.reduce((m, p) => Math.max(m, p.id), 0) + 1;
      update({ projects: [...ws.projects, { id, name: n, results: r }] });
      setNewProj({ name: "", result: "" });
      setSeaChat((l) => [...l, { role: "agent", text: `📥 Fed: project “${n}”${r ? ` (${r})` : ""}. I’ll build on it in ideas and answers.` }]);  // prettier-ignore
    },
    pubs: ws.pubs,
    onPubs: (e: React.ChangeEvent<HTMLTextAreaElement>) => update({ pubs: e.target.value }),
    extra,
    onExtra: (e: React.ChangeEvent<HTMLTextAreaElement>) => update({ search: { ...ws.search, extra: e.target.value } }),  // prettier-ignore
    // ideas
    genIdeas: () => {
      setNotes({ ...notes, idea: "" });
      agent.run("ideas", {}, { onResult: applyResult }, saveIdeaInputs);
    },
    ideasThinking: agent.busy === "ideas",
    ideasStatus: agent.busy === "ideas" ? agent.status : "",
    ideaNote: agent.busy !== "ideas" && agent.status && !agent.status.startsWith("Done") && !ideas.length ? agent.status : notes.idea,  // prettier-ignore
    ideas: ideas.map((d, i) => ({
      num: i + 1,
      title: d.title,
      summary: d.summary,
      buildsOn: d.builds_on,
      beyond: d.beyond,
      excellence: d.excellence,
      citations: d.citations || [],
      pubList: (d.publications || []).map((t) => ({ t })),
      discuss: () => {
        saveAgentData({ focus_idea: i });
        setSeaChat((l) => [...l, { role: "agent", text: `Let’s work on “${d.title}”. What would you like to sharpen first: the objectives, the methodology, or how it goes beyond the state of the art?` }]);  // prettier-ignore
        document.getElementById("sea-chat")?.scrollIntoView({ behavior: "smooth", block: "start" });
      },
    })),
    // key questions
    kqs: KQ.map((x, i) => {
      const busy = agent.busy === "key_questions";
      return {
        num: i + 1,
        q: x.q,
        hint: x.hint,
        killer: !!x.killer,
        value: ws.key_answers[x.key] || "",
        onChange: (e: React.ChangeEvent<HTMLTextAreaElement>) => update({ key_answers: { ...ws.key_answers, [x.key]: e.target.value } }),  // prettier-ignore
        ans: kqAns[x.key] || "",
        hasAns: !!kqAns[x.key] && !busy,
        busy,
        askLabel: kqAns[x.key] ? "Ask again" : "Ask the agent",
        ask: () => agent.run("key_questions", { keys: [x.key] }, { onResult: applyResult }, saveAnswers),  // prettier-ignore
      };
    }),
    kqNote: agent.busy === "key_questions" ? agent.status : notes.kq,
    kqAskAll: () =>
      agent.run("key_questions", { keys: KQ.map((x) => x.key) }, { onResult: applyResult }, saveAnswers),  // prettier-ignore
    // work plan (Planner)
    duration: ws.duration,
    onDuration: (e: React.ChangeEvent<HTMLSelectElement>) => update({ duration: parseInt(e.target.value, 10) || 36 }),  // prettier-ignore
    wps,
    gantt: wps,
    monthTicks,
    planTips: (planner?.tips || []).map((t) => ({ text: t })),
    addWp: () => update({ wps: [...ws.wps, { id: nextWp, name: "New work package", start: 1, end: Math.min(12, ws.duration), lead: ws.partners[0]?.id ?? null }] }),  // prettier-ignore
    // preparation
    deadlineIso: planner?.deadline_iso || "",
    onDeadline: (e: React.ChangeEvent<HTMLInputElement>) => update({ deadline_override: { ...ws.deadline_override, [ws.target]: e.target.value } }),  // prettier-ignore
    daysLeftLabel: planner?.days_left_label || "",
    deadlineNote: planner?.deadline_note || "",
    steps,
    prepDone: planner?.prep_done || 0,
    prepTotal: planner?.prep_total || 10,
    prepPct: planner ? Math.round((planner.prep_done / planner.prep_total) * 100) : 0,
    prepHint: planner?.prep_hint || "",
    // funding rules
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

  return (
    <div style={{ display: "flex", flex: 1, flexDirection: "column" }}>
      {otherCalls.length > 0 && (
        <p role="status" style={{ maxWidth: "1120px", width: "100%", margin: "16px auto 0", padding: "0 32px", boxSizing: "border-box", fontSize: "14px", color: "#4b5563" }}>  {/* prettier-ignore */}
          The agents work on the selected call only. Your work on {otherCalls.length} other{" "}
          {otherCalls.length === 1 ? "call is" : "calls are"} saved and comes back when you select{" "}
          {otherCalls.length === 1 ? "it" : "one"} again ({otherCalls.join(", ")}).
        </p>
      )}
      <PlanView v={v} />
      {(tab === "opp" || tab === "partners") && (
        <div style={{ maxWidth: "1120px", width: "100%", margin: "0 auto", padding: "0 32px 48px", boxSizing: "border-box" }}>  {/* prettier-ignore */}
          <MemoryPanel key={ws.target} />
        </div>
      )}
      {agent.dialog}
    </div>
  );
}
