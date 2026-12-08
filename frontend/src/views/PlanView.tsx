// Converted from the mockup by scripts/mockup_to_jsx.py (texts word for word), then adapted.
// The header and tab bar; the active tab is passed as children (ticket 06: one component per tab).
import React from "react";

import type { CallOption, OnChange, OnClick, ViewProps } from "./viewProps";

/** The mockup's tab names: each tab gives tabX, notTabX and goX. */
export type TabFlag = "Partners" | "Opp" | "Projects" | "Impact" | "Planning" | "Preparation" | "Funding" | "Fin";  // prettier-ignore
export type TabFlags = { [F in TabFlag as `tab${F}`]: boolean } & { [F in TabFlag as `notTab${F}`]: boolean } & { [F in TabFlag as `go${F}`]: () => void };  // prettier-ignore
export type PlanVals = TabFlags & {
  isPlan: boolean;
  readOnly: boolean;
  target: string;
  callOptions: CallOption[];
  onTarget: OnChange<HTMLSelectElement>;
  goElig: OnClick;
};

/** The flags of every tab, with `current` selected. */
export function tabFlags(flags: TabFlag[], current: TabFlag, select: (f: TabFlag) => void): TabFlags {
  const out: Record<string, boolean | (() => void)> = {};
  for (const f of flags) {
    out[`tab${f}`] = f === current;
    out[`notTab${f}`] = f !== current;
    out[`go${f}`] = () => select(f);
  }
  return out as TabFlags; // every key of TabFlags is set above
}

export default function PlanView({ v, children }: ViewProps<PlanVals> & { children?: React.ReactNode }) {
  return (
    <>
{v.isPlan && (<>
  <main style={{flex: "1", padding: "40px 32px 64px"}}>
    <div style={{maxWidth: "1120px", margin: "0 auto"}}>
      <h1 style={{margin: "0", fontSize: "36px", fontWeight: "600", letterSpacing: "-0.02em", lineHeight: "1.2", display: "flex", alignItems: "center", gap: "14px"}}>
        <svg width="76" height="60" viewBox="0 0 76 60" aria-hidden="true" style={{flex: "none"}}>
          <g className="ck-bot">
            <line x1="22" y1="6" x2="22" y2="12" stroke="#111827" strokeWidth="2" strokeLinecap="round"></line>
            <circle cx="22" cy="4.5" r="2.5" fill="#fbbf24"></circle>
            <rect x="8" y="12" width="28" height="22" rx="7" fill="#111827"></rect>
            <circle cx="16" cy="22" r="2.4" fill="#ffffff"></circle>
            <circle cx="28" cy="22" r="2.4" fill="#ffffff"></circle>
            <path d="M16 28 Q22 31.5 28 28" stroke="#ffffff" strokeWidth="1.6" fill="none" strokeLinecap="round"></path>
            <rect x="12" y="35" width="20" height="16" rx="5" fill="#111827"></rect>
            <line x1="12" y1="40" x2="6" y2="47" stroke="#111827" strokeWidth="3" strokeLinecap="round"></line>
            <line x1="32" y1="40" x2="42" y2="44" stroke="#111827" strokeWidth="3" strokeLinecap="round"></line>
          </g>
          <ellipse className="pl-coin" cx="58" cy="50" rx="10" ry="3.5" fill="#f59e0b"></ellipse>
          <ellipse className="pl-coin pl-c2" cx="58" cy="44" rx="10" ry="3.5" fill="#fbbf24"></ellipse>
          <ellipse className="pl-coin pl-c3" cx="58" cy="38" rx="10" ry="3.5" fill="#fcd34d"></ellipse>
          <text x="58" y="31" textAnchor="middle" fontSize="11" fontWeight="700" fill="#0b62e8" fontFamily="Inter, sans-serif">€</text>
        </svg>
        Planning &amp; Preparation
      </h1>
      <p style={{margin: "12px 0 0", fontSize: "16px", lineHeight: "1.6", color: "#4b5563", maxWidth: "700px"}}>Planner 🗺️ helps you plan the project, prepare the submission step by step, and apply the funding rules of your call.</p>

      <div style={{marginTop: "24px", display: "flex", flexWrap: "wrap", gap: "12px", alignItems: "flex-end"}}>
        <label style={{flex: "1 1 320px", maxWidth: "460px", display: "flex", flexDirection: "column", gap: "4px", fontSize: "14px", fontWeight: "600", color: "#374151"}}>Your call
          <select value={v.target} onChange={v.onTarget} disabled={v.readOnly} style={{height: "40px", border: "1px solid #d1d5db", borderRadius: "10px", padding: "0 10px", font: "inherit", fontSize: "15px", fontWeight: "400", color: "#111827", background: "#ffffff", maxWidth: "100%"}}>
            <optgroup label="General Horizon Europe rules">
              <option value="gen-RIA">General rules · RIA</option>
              <option value="gen-IA">General rules · IA</option>
              <option value="gen-CSA">General rules · CSA</option>
            </optgroup>
            <optgroup label="A specific call">
              {(v.callOptions || []).map((o) => (<option key={o.id} value={o.id}>{o.label}</option>))}
            </optgroup>
          </select>
        </label>
        <button type="button" onClick={v.goElig} style={{minHeight: "40px", padding: "0 14px", borderRadius: "10px", border: "1px solid #0b62e8", background: "#ffffff", font: "inherit", fontSize: "14px", fontWeight: "600", color: "#0b56cc", cursor: "pointer"}}>Edit partners</button>
      </div>
      <nav aria-label="Planning &amp; Preparation sections" style={{marginTop: "24px", display: "flex", flexWrap: "wrap", gap: "8px", padding: "6px", borderRadius: "999px", background: "#f3f4f6", width: "fit-content", maxWidth: "100%"}}>
        {v.tabPartners && (<><button type="button" aria-pressed="true" onClick={v.goPartners} style={{display: "inline-flex", alignItems: "center", gap: "8px", minHeight: "44px", padding: "0 16px", borderRadius: "999px", border: "1.5px solid #0b62e8", background: "#0b62e8", font: "inherit", fontSize: "15px", fontWeight: "600", color: "#ffffff", cursor: "pointer"}}><span aria-hidden="true">🤝</span> Best Partners</button></>)}
        {v.notTabPartners && (<><button type="button" aria-pressed="false" onClick={v.goPartners} style={{display: "inline-flex", alignItems: "center", gap: "8px", minHeight: "44px", padding: "0 16px", borderRadius: "999px", border: "1.5px solid #d1d5db", background: "#ffffff", font: "inherit", fontSize: "15px", fontWeight: "500", color: "#374151", cursor: "pointer"}}><span aria-hidden="true">🤝</span> Best Partners</button></>)}
        {v.tabProjects && (<><button type="button" aria-pressed="true" onClick={v.goProjects} style={{display: "inline-flex", alignItems: "center", gap: "8px", minHeight: "44px", padding: "0 16px", borderRadius: "999px", border: "1.5px solid #0b62e8", background: "#0b62e8", font: "inherit", fontSize: "15px", fontWeight: "600", color: "#ffffff", cursor: "pointer"}}><span aria-hidden="true">📚</span> Project list</button></>)}
        {v.notTabProjects && (<><button type="button" aria-pressed="false" onClick={v.goProjects} style={{display: "inline-flex", alignItems: "center", gap: "8px", minHeight: "44px", padding: "0 16px", borderRadius: "999px", border: "1.5px solid #d1d5db", background: "#ffffff", font: "inherit", fontSize: "15px", fontWeight: "500", color: "#374151", cursor: "pointer"}}><span aria-hidden="true">📚</span> Project list</button></>)}
        {v.tabOpp && (<><button type="button" aria-pressed="true" onClick={v.goOpp} style={{display: "inline-flex", alignItems: "center", gap: "8px", minHeight: "44px", padding: "0 16px", borderRadius: "999px", border: "1.5px solid #0b62e8", background: "#0b62e8", font: "inherit", fontSize: "15px", fontWeight: "600", color: "#ffffff", cursor: "pointer"}}><span aria-hidden="true">💡</span> Scientific Excellence/Best Idea</button></>)}
        {v.notTabOpp && (<><button type="button" aria-pressed="false" onClick={v.goOpp} style={{display: "inline-flex", alignItems: "center", gap: "8px", minHeight: "44px", padding: "0 16px", borderRadius: "999px", border: "1.5px solid #d1d5db", background: "#ffffff", font: "inherit", fontSize: "15px", fontWeight: "500", color: "#374151", cursor: "pointer"}}><span aria-hidden="true">💡</span> Scientific Excellence/Best Idea</button></>)}
        {v.tabImpact && (<><button type="button" aria-pressed="true" onClick={v.goImpact} style={{display: "inline-flex", alignItems: "center", gap: "8px", minHeight: "44px", padding: "0 16px", borderRadius: "999px", border: "1.5px solid #0b62e8", background: "#0b62e8", font: "inherit", fontSize: "15px", fontWeight: "600", color: "#ffffff", cursor: "pointer"}}><span aria-hidden="true">🌍</span> Impact</button></>)}
        {v.notTabImpact && (<><button type="button" aria-pressed="false" onClick={v.goImpact} style={{display: "inline-flex", alignItems: "center", gap: "8px", minHeight: "44px", padding: "0 16px", borderRadius: "999px", border: "1.5px solid #d1d5db", background: "#ffffff", font: "inherit", fontSize: "15px", fontWeight: "500", color: "#374151", cursor: "pointer"}}><span aria-hidden="true">🌍</span> Impact</button></>)}
        {v.tabPlanning && (<><button type="button" aria-pressed="true" onClick={v.goPlanning} style={{display: "inline-flex", alignItems: "center", gap: "8px", minHeight: "44px", padding: "0 16px", borderRadius: "999px", border: "1.5px solid #0b62e8", background: "#0b62e8", font: "inherit", fontSize: "15px", fontWeight: "600", color: "#ffffff", cursor: "pointer"}}><span aria-hidden="true">🗓️</span> Management and Implementation</button></>)}
        {v.notTabPlanning && (<><button type="button" aria-pressed="false" onClick={v.goPlanning} style={{display: "inline-flex", alignItems: "center", gap: "8px", minHeight: "44px", padding: "0 16px", borderRadius: "999px", border: "1.5px solid #d1d5db", background: "#ffffff", font: "inherit", fontSize: "15px", fontWeight: "500", color: "#374151", cursor: "pointer"}}><span aria-hidden="true">🗓️</span> Management and Implementation</button></>)}
        {v.tabPreparation && (<><button type="button" aria-pressed="true" onClick={v.goPreparation} style={{display: "inline-flex", alignItems: "center", gap: "8px", minHeight: "44px", padding: "0 16px", borderRadius: "999px", border: "1.5px solid #0b62e8", background: "#0b62e8", font: "inherit", fontSize: "15px", fontWeight: "600", color: "#ffffff", cursor: "pointer"}}><span aria-hidden="true">🧰</span> Preparation</button></>)}
        {v.notTabPreparation && (<><button type="button" aria-pressed="false" onClick={v.goPreparation} style={{display: "inline-flex", alignItems: "center", gap: "8px", minHeight: "44px", padding: "0 16px", borderRadius: "999px", border: "1.5px solid #d1d5db", background: "#ffffff", font: "inherit", fontSize: "15px", fontWeight: "500", color: "#374151", cursor: "pointer"}}><span aria-hidden="true">🧰</span> Preparation</button></>)}
        {v.tabFunding && (<><button type="button" aria-pressed="true" onClick={v.goFunding} style={{display: "inline-flex", alignItems: "center", gap: "8px", minHeight: "44px", padding: "0 16px", borderRadius: "999px", border: "1.5px solid #0b62e8", background: "#0b62e8", font: "inherit", fontSize: "15px", fontWeight: "600", color: "#ffffff", cursor: "pointer"}}><span aria-hidden="true">🤖💶</span> Funding Rules</button></>)}
        {v.notTabFunding && (<><button type="button" aria-pressed="false" onClick={v.goFunding} style={{display: "inline-flex", alignItems: "center", gap: "8px", minHeight: "44px", padding: "0 16px", borderRadius: "999px", border: "1.5px solid #d1d5db", background: "#ffffff", font: "inherit", fontSize: "15px", fontWeight: "500", color: "#374151", cursor: "pointer"}}><span aria-hidden="true">🤖💶</span> Funding Rules</button></>)}
        {v.tabFin && (<><button type="button" aria-pressed="true" onClick={v.goFin} style={{display: "inline-flex", alignItems: "center", gap: "8px", minHeight: "44px", padding: "0 16px", borderRadius: "999px", border: "1.5px solid #0b62e8", background: "#0b62e8", font: "inherit", fontSize: "15px", fontWeight: "600", color: "#ffffff", cursor: "pointer"}}><span aria-hidden="true">🧾</span> Financial Administration/Budget</button></>)}
        {v.notTabFin && (<><button type="button" aria-pressed="false" onClick={v.goFin} style={{display: "inline-flex", alignItems: "center", gap: "8px", minHeight: "44px", padding: "0 16px", borderRadius: "999px", border: "1.5px solid #d1d5db", background: "#ffffff", font: "inherit", fontSize: "15px", fontWeight: "500", color: "#374151", cursor: "pointer"}}><span aria-hidden="true">🧾</span> Financial Administration/Budget</button></>)}
      </nav>
      {children}
    </div>
  </main>
</>)}
    </>
  );
}
