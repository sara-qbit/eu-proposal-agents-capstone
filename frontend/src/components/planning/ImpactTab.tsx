"use client";

// 🌍 Impact: the ⚛️🤖 Scientific Excellence Agent drafts the impact plan; the user edits it
// and can ask about it in the shared chat.

import ImpactPanel, { type ImpactPlan } from "@/components/ImpactPanel";
import MiniChat from "@/components/MiniChat";
import { usePlanning } from "./PlanningContext";

export default function ImpactTab() {
  const { agent, applyResult, chats, data, editAgentData, focusTitle, planner, saveLatest } = usePlanning();  // prettier-ignore
  return (
    <>
      <ImpactPanel
        plan={(data.impact_plan as ImpactPlan) || null}
        onChange={(p) => editAgentData({ impact_plan: p })}
        onGenerate={() =>
          agent.run("impact", {}, { onResult: applyResult }, saveLatest((w) => ({ wps: w.wps, search: w.search })))  // prettier-ignore
        }
        busy={agent.busy === "impact"}
        status={agent.status}
        tips={planner?.impact_tips || []}
      />
      <MiniChat
        title="Ask the ⚛️🤖 Scientific Excellence Agent about impact"
        hint="Same agent and conversation as in Best Partners and Best Idea; it knows your impact plan."
        messages={chats.seaChat}
        draft={chats.drafts.impact}
        onDraft={(t) => chats.setDraft("impact", t)}
        onSend={() => chats.send("sea", "impact", focusTitle)}
        busy={!!agent.busy}
      />
    </>
  );
}
