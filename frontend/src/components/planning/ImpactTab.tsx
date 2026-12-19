"use client";

// 🌍 Impact: the ⚛️🤖 Scientific Excellence Agent drafts the impact plan; the user edits it
// and can ask about it in the shared chat.

import ImpactPanel, { type ImpactPlan } from "@/components/ImpactPanel";
import MiniChat from "@/components/MiniChat";
import { api } from "@/lib/api";
import { ERROR_KEYS } from "@/lib/errorKeys";
import { useReportedLoad } from "@/lib/useReportedLoad";
import { useWorkspace } from "@/lib/workspace";
import { usePlanning } from "./PlanningContext";

/** The call's Expected Outcomes, to tick the ones the project addresses (C81). */
function OutcomeChooser({ chosen, onChange }: { chosen: string[]; onChange: (c: string[]) => void }) {  // prettier-ignore
  const { ws, isCall } = usePlanning();
  const { model } = useWorkspace();
  const brief = useReportedLoad(
    ERROR_KEYS.impactOutcomes,
    "The call's Expected Outcomes could not be read",
    () => api<{ brief: { expected_outcomes: string[] } | null }>(`/api/workspaces/${ws.id}/call-brief?model=${encodeURIComponent(model)}`),  // prettier-ignore
    [ws.id, ws.target, model],
    { enabled: isCall },
  );
  if (!isCall) return null;
  const all = brief.data?.brief?.expected_outcomes || [];
  const label = (o: string, i: number) => `EO${i + 1}: ${o}`;
  const toggle = (text: string, on: boolean) =>
    onChange(on ? [...chosen.filter((c) => c !== text), text] : chosen.filter((c) => c !== text));
  return (
    <section style={{ marginTop: "28px", border: "1px solid #bbf7d0", borderRadius: "16px", padding: "16px", background: "#f7fef9" }}>  {/* prettier-ignore */}
      <h3 style={{ margin: 0, fontSize: "17px", fontWeight: 600 }}>Which Expected Outcomes does your project address?</h3>  {/* prettier-ignore */}
      <p style={{ margin: "2px 0 0", fontSize: "13px", color: "#4b5563" }}>
        Tick only the outcomes your project targets. The agents link and write only about these.
        With none ticked, every Expected Outcome of the call is used.
      </p>
      {brief.loading && <p style={{ margin: "8px 0 0", fontSize: "13px", color: "#6b7280" }}>Reading the call…</p>}  {/* prettier-ignore */}
      <div style={{ display: "flex", flexDirection: "column", gap: "8px", marginTop: "10px" }}>
        {all.map((o, i) => {
          const text = label(o, i);
          return (
            <label key={text} style={{ display: "flex", gap: "10px", alignItems: "flex-start", fontSize: "14px", lineHeight: 1.5, cursor: "pointer" }}>  {/* prettier-ignore */}
              <input type="checkbox" checked={chosen.includes(text)} onChange={(e) => toggle(text, e.target.checked)} style={{ marginTop: "4px" }} />  {/* prettier-ignore */}
              <span>{text}</span>
            </label>
          );
        })}
      </div>
    </section>
  );
}

export default function ImpactTab() {
  const { agent, applyResult, chats, data, editAgentData, focusTitle, planner, saveLatest } = usePlanning();  // prettier-ignore
  return (
    <>
      <OutcomeChooser
        chosen={(data.chosen_outcomes as string[]) || []}
        onChange={(c) => editAgentData({ chosen_outcomes: c })}
      />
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
