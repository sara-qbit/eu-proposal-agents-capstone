"use client";

// Planning & Preparation: port of the mockup's planning values (renderVals) onto the agents
// (⚛️🤖 Scientific Excellence, 🧭🤖 Project Manager) and the rule-based Planner 🗺️.
// Ticket 06: one component per tab (components/planning/), sharing state through PlanningContext.

import { useRouter } from "next/navigation";
import MemoryPanel from "@/components/MemoryPanel";
import ReadOnlyArea from "@/components/ReadOnlyArea";
import SavePageBar from "@/components/SavePageBar";
import FundingTab from "@/components/planning/FundingTab";
import IdeaTab from "@/components/planning/IdeaTab";
import ImpactTab from "@/components/planning/ImpactTab";
import ManagementTab from "@/components/planning/ManagementTab";
import PartnersTab from "@/components/planning/PartnersTab";
import { PlanningProvider, usePlanningState, type Tab } from "@/components/planning/PlanningContext";  // prettier-ignore
import PreparationTab from "@/components/planning/PreparationTab";
import ProjectsTab from "@/components/planning/ProjectsTab";
import { useWorkspace } from "@/lib/workspace";
import PlanView from "@/views/PlanView";
import FinView from "@/views/plan/FinView";

const TABS: Record<Tab, { flag: string; render: () => React.ReactNode }> = {
  partners: { flag: "Partners", render: () => <PartnersTab /> },
  idea: { flag: "Opp", render: () => <IdeaTab /> },
  projects: { flag: "Projects", render: () => <ProjectsTab /> },
  impact: { flag: "Impact", render: () => <ImpactTab /> },
  management: { flag: "Planning", render: () => <ManagementTab /> },
  preparation: { flag: "Preparation", render: () => <PreparationTab /> },
  funding: { flag: "Funding", render: () => <FundingTab /> },
  fin: { flag: "Fin", render: () => <FinView v={{}} /> },
};

export default function PlanningPage() {
  const planning = usePlanningState();
  const { readOnly, update } = useWorkspace();
  const router = useRouter();
  if (!planning) return <main style={{ flex: 1, padding: "40px 32px" }}>Loading…</main>;
  const { ws, tab, setTab, options, agent } = planning;

  // header and tab bar: tabX / notTabX / goX for each tab, with the mockup's names (flag)
  const tabFlags = Object.fromEntries(
    (Object.keys(TABS) as Tab[]).flatMap((t) => {
      const f = TABS[t].flag;
      return [[`tab${f}`, tab === t], [`notTab${f}`, tab !== t], [`go${f}`, () => setTab(t)]];
    }),
  );
  const v = {
    isPlan: true,
    readOnly,
    target: ws.target,
    callOptions: options.filter((o) => !o.id.startsWith("gen-")),
    onTarget: (e: React.ChangeEvent<HTMLSelectElement>) => update({ target: e.target.value }),
    goElig: (e?: React.MouseEvent) => {
      e?.preventDefault();
      router.push("/eligibility");
    },
    ...tabFlags,
  };
  const otherCalls = Object.keys((planning.data.by_call as Record<string, unknown>) || {}).filter((c) => c !== ws.target);  // prettier-ignore

  return (
    <PlanningProvider value={planning}>
      <div style={{ display: "flex", flex: 1, flexDirection: "column" }}>
        {otherCalls.length > 0 && (
          <p role="status" style={{ maxWidth: "1120px", width: "100%", margin: "16px auto 0", padding: "0 32px", boxSizing: "border-box", fontSize: "14px", color: "#4b5563" }}>  {/* prettier-ignore */}
            The agents work on the selected call only. Your work on {otherCalls.length} other{" "}
            {otherCalls.length === 1 ? "call is" : "calls are"} saved and comes back when you select{" "}
            {otherCalls.length === 1 ? "it" : "one"} again ({otherCalls.join(", ")}).
          </p>
        )}
        <PlanView v={v}>
          <ReadOnlyArea>{TABS[tab].render()}</ReadOnlyArea>
        </PlanView>
        {(tab === "idea" || tab === "partners") && (
          <div style={{ maxWidth: "1120px", width: "100%", margin: "0 auto", padding: "0 32px 48px", boxSizing: "border-box" }}>  {/* prettier-ignore */}
            <ReadOnlyArea>
              <MemoryPanel key={ws.target} />
            </ReadOnlyArea>
          </div>
        )}
        <SavePageBar />
        {agent.dialog}
      </div>
    </PlanningProvider>
  );
}
