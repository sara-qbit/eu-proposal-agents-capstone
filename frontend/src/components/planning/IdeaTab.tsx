"use client";

// 💡 Scientific Excellence/Best Idea: TRL, the knowledge the agents are fed (funded projects,
// publications, expertise), the ⚛️🤖 ideas, the idea assessment, the key questions and the chat.

import IdeaAssessPanel, { type IdeaAssessment, type ImprovedIdea } from "@/components/IdeaAssessPanel";
import IdeaView from "@/views/plan/IdeaView";
import { KQ } from "./model";
import { useState } from "react";
import { useWorkspace } from "@/lib/workspace";
import { usePlanning, type Planning } from "./PlanningContext";
import { chatList } from "./useChats";

type Change<T> = React.ChangeEvent<T>;
type NewProject = { name: string; result: string };
/** This tab's values: the shared ones, the Workspace edits and the "add a funded project" form. */
type IdeaCtx = Planning & { update: ReturnType<typeof useWorkspace>["update"]; newProj: NewProject; setNewProj: (p: NewProject) => void };  // prettier-ignore

// the "add a funded project" form keeps its text across tab switches (the tab unmounts)
let keptProject: NewProject & { ws: string } = { ws: "", name: "", result: "" };

/** TRL selectors and the TRL ladder. */
function trlValues({ trl, update }: IdeaCtx) {
  const { source, start, target } = trl;
  return {
    trlStart: String(start),
    trlTarget: String(target),
    onTrlStart: (e: Change<HTMLSelectElement>) => update({ trl_initial: +e.target.value, trl_set_by_user: true }),  // prettier-ignore
    onTrlTarget: (e: Change<HTMLSelectElement>) => update({ trl_target: +e.target.value, trl_set_by_user: true }),  // prettier-ignore
    trlNote: trl.note,
    trlSteps: [1, 2, 3, 4, 5, 6, 7, 8, 9].map((n) => ({
      n,
      color: source === "none" ? "#ede9fe" : n < start ? "#9ca3af" : n <= target ? "#7c3aed" : "#ede9fe",
      weight: n === start || n === target ? "700" : "400",
    })),
    trlSummary: source === "none" ? "No TRL for this call." : target < start ? "The targeted TRL is lower than the initial one. Please check." : target === start ? `Your project stays at TRL ${start}.` : `Your project moves from TRL ${start} to TRL ${target}. RIAs usually stay at lower TRLs; IAs aim higher.`,  // prettier-ignore
  };
}

/** Funded projects, publications and expertise the agents are always fed with. */
function fedValues({ ws, update, chats, newProj, setNewProj }: IdeaCtx) {
  return {
    projects: ws.projects.map((p) => ({
      name: p.name,
      result: p.results || "No details yet",
      remove: () => update({ projects: ws.projects.filter((x) => x.id !== p.id) }),
    })),
    newProjName: newProj.name,
    newProjResult: newProj.result,
    onNewProjName: (e: Change<HTMLInputElement>) => setNewProj({ ...newProj, name: e.target.value }),
    onNewProjResult: (e: Change<HTMLInputElement>) => setNewProj({ ...newProj, result: e.target.value }),  // prettier-ignore
    addProject: () => {
      const n = newProj.name.trim();
      if (!n) return;
      const r = newProj.result.trim();
      const id = ws.projects.reduce((m, p) => Math.max(m, p.id), 0) + 1;
      update({ projects: [...ws.projects, { id, name: n, results: r }] });
      setNewProj({ name: "", result: "" });
      chats.sayInSea(`📥 Fed: project “${n}”${r ? ` (${r})` : ""}. I’ll build on it in ideas and answers.`);  // prettier-ignore
    },
    pubs: ws.pubs,
    onPubs: (e: Change<HTMLTextAreaElement>) => update({ pubs: e.target.value }),
    extra: ws.search.extra,
    onExtra: (e: Change<HTMLTextAreaElement>) => update({ search: { ...ws.search, extra: e.target.value } }),  // prettier-ignore
  };
}

/** The five key questions, each answered by the agent on request. */
function keyQuestionValues({ ws, update, agent, applyResult, data, saveLatest }: IdeaCtx) {
  const kqAns = (data.kq_answers as Record<string, string>) || {};
  const saveAnswers = saveLatest((w) => ({ key_answers: w.key_answers }));
  const busy = agent.busy === "key_questions";
  return {
    kqs: KQ.map((x, i) => ({
      num: i + 1,
      q: x.q,
      hint: x.hint,
      killer: !!x.killer,
      value: ws.key_answers[x.key] || "",
      onChange: (e: Change<HTMLTextAreaElement>) => update({ key_answers: { ...ws.key_answers, [x.key]: e.target.value } }),  // prettier-ignore
      ans: kqAns[x.key] || "",
      hasAns: !!kqAns[x.key] && !busy,
      busy,
      askLabel: kqAns[x.key] ? "Ask again" : "Ask the agent",
      ask: () => agent.run("key_questions", { keys: [x.key] }, { onResult: applyResult }, saveAnswers),  // prettier-ignore
    })),
    kqNote: busy ? agent.status : "",
    kqAskAll: () =>
      agent.run("key_questions", { keys: KQ.map((x) => x.key) }, { onResult: applyResult }, saveAnswers),  // prettier-ignore
  };
}

export default function IdeaTab() {
  const { update, saveAgentData } = useWorkspace();
  const planning = usePlanning();
  const [newProj, setProj] = useState<NewProject>(keptProject.ws === planning.ws.id ? keptProject : { name: "", result: "" });  // prettier-ignore
  const setNewProj = (np: NewProject) => {
    keptProject = { ...np, ws: planning.ws.id };
    setProj(np);
  };
  const p: IdeaCtx = { ...planning, update, newProj, setNewProj };
  const { ws, agent, applyResult, chats, elig, ideas, focusTitle, saveLatest } = p;
  const saveIdeaInputs = saveLatest((w) => ({ projects: w.projects, pubs: w.pubs, search: w.search, trl_initial: w.trl_initial, trl_target: w.trl_target }));  // prettier-ignore

  const useImprovedIdea = (idea: ImprovedIdea) => {
    const rest = ideas.filter((x) => x.title !== idea.title).slice(0, 2);
    saveAgentData({ ideas: [idea, ...rest], focus_idea: 0 });
  };
  const ideaAssessPanel = (
    <IdeaAssessPanel
      key={ws.target}
      assessment={p.data.idea_assessment as IdeaAssessment | undefined}
      busy={!!agent.busy}
      status={agent.busy === "assess_idea" ? agent.status : ""}
      onAssess={(idea) =>
        agent.run("assess_idea", { message: idea }, { onResult: applyResult }, saveIdeaInputs)
      }
      onUse={useImprovedIdea}
    />
  );

  const v = {
    targetTitle: elig?.title || "",
    seaKnows: p.knowsLine,
    ...trlValues(p),
    ...fedValues(p),
    // ideas
    genIdeas: () => agent.run("ideas", {}, { onResult: applyResult }, saveIdeaInputs),
    ideasThinking: agent.busy === "ideas",
    ideasStatus: agent.busy === "ideas" ? agent.status : "",
    ideaNote: agent.busy !== "ideas" && agent.status && !agent.status.startsWith("Done") && !ideas.length ? agent.status : "",  // prettier-ignore
    ideas: ideas.map((d, i) => ({
      num: i + 1,
      title: d.title,
      summary: d.summary,
      buildsOn: d.builds_on,
      beyond: d.beyond,
      excellence: d.excellence,
      citations: d.citations || [],
      unverifiedCitations: d.unverified_citations || [],
      pubList: (d.publications || []).map((t) => ({ t })),
      discuss: () => {
        saveAgentData({ focus_idea: i });
        chats.sayInSea(`Let’s work on “${d.title}”. What would you like to sharpen first: the objectives, the methodology, or how it goes beyond the state of the art?`);  // prettier-ignore
        document.getElementById("sea-chat")?.scrollIntoView({ behavior: "smooth", block: "start" });
      },
    })),
    ideaAssessPanel,
    ...keyQuestionValues(p),
    // chat
    chat: chatList(chats.seaChat),
    chatEmpty: chats.seaChat.length === 0,
    chatDraft: chats.drafts.chat,
    onChatDraft: (e: Change<HTMLTextAreaElement>) => chats.setDraft("chat", e.target.value),
    sendChat: () => chats.send("sea", "chat", focusTitle),
    chatContext: focusTitle ? "Discussing: " + focusTitle : "Ask a question or share an idea anytime, or pick “Discuss this idea”.",  // prettier-ignore
  };
  return <IdeaView v={v} />;
}
