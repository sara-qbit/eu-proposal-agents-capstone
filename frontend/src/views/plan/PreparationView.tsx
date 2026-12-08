// Converted from the mockup by scripts/mockup_to_jsx.py (texts word for word), then adapted.
// One Planning & Preparation tab, split out of PlanView (ticket 06).
import React from "react";

import type { OnChange, ViewProps } from "../viewProps";

export type PrepStep = { title: string; detail: string; done: boolean; when: string; late: boolean; toggle: OnChange };
export type PreparationVals = {
  deadlineIso: string;
  onDeadline: OnChange;
  daysLeftLabel: string;
  deadlineNote: string;
  steps: PrepStep[];
  prepDone: number;
  prepTotal: number;
  prepPct: number;
  prepHint: string;
};

export default function PreparationView({ v }: ViewProps<PreparationVals>) {
  return (
    <>
        <div style={{marginTop: "28px", display: "flex", flexWrap: "wrap", gap: "16px", alignItems: "stretch"}}>
          <div style={{flex: "1 1 260px", borderRadius: "16px", padding: "18px 20px", background: "#0b1f4d", color: "#ffffff"}}>
            <p style={{margin: "0", fontSize: "12px", fontWeight: "700", letterSpacing: "0.08em", textTransform: "uppercase", color: "#fcd34d"}}>Submission deadline</p>
            <label style={{marginTop: "8px", display: "flex", flexDirection: "column", gap: "4px", fontSize: "13px", color: "#c7d4f5"}}>Date
              <input type="date" value={v.deadlineIso} onChange={v.onDeadline} style={{height: "40px", border: "1px solid #3b5bb5", borderRadius: "8px", padding: "0 10px", font: "inherit", fontSize: "15px", color: "#111827", background: "#ffffff", maxWidth: "220px"}} />
            </label>
            <p style={{margin: "12px 0 0", fontSize: "30px", fontWeight: "700"}}>{v.daysLeftLabel}</p>
            <p style={{margin: "4px 0 0", fontSize: "13px", color: "#c7d4f5"}}>{v.deadlineNote}</p>
          </div>
          <div style={{flex: "2 1 360px", border: "1px solid #e5e7eb", borderRadius: "16px", padding: "18px 20px"}}>
            <div style={{display: "flex", justifyContent: "space-between", alignItems: "baseline", gap: "8px"}}>
              <p style={{margin: "0", fontSize: "15px", fontWeight: "600"}}>Preparation progress</p>
              <p style={{margin: "0", fontSize: "14px", color: "#4b5563"}}>{v.prepDone} of {v.prepTotal} done</p>
            </div>
            <div role="progressbar" aria-valuemin={0} aria-valuemax={100} aria-valuenow={v.prepPct} aria-label="Preparation progress" style={{marginTop: "10px", height: "12px", borderRadius: "999px", background: "#f3f4f6", overflow: "hidden"}}>
              <div style={{height: "100%", width: `${v.prepPct}%`, borderRadius: "999px", background: "#16a34a"}}></div>
            </div>
            <p style={{margin: "10px 0 0", fontSize: "14px", lineHeight: "1.5", color: "#374151"}}>{v.prepHint}</p>
          </div>
        </div>

        <h2 style={{margin: "28px 0 0", fontSize: "20px", fontWeight: "600"}}>Countdown plan</h2>
        <p style={{margin: "6px 0 0", fontSize: "14px", color: "#4b5563"}}>Working back from your deadline. Tick each step when it’s done.</p>
        <ol style={{margin: "12px 0 0", padding: "0", listStyle: "none", display: "flex", flexDirection: "column", gap: "10px"}}>
          {(v.steps || []).map((st, st_i) => (<React.Fragment key={st_i}>
            <li style={{border: "1px solid #e5e7eb", borderRadius: "14px", padding: "12px 14px", display: "flex", gap: "12px", alignItems: "flex-start"}}>
              <input type="checkbox" checked={st.done} onChange={st.toggle} aria-label={`Done: ${st.title}`} style={{flex: "none", marginTop: "3px", width: "20px", height: "20px", accentColor: "#16a34a"}} />
              <div style={{flex: "1", minWidth: "0"}}>
                <div style={{display: "flex", flexWrap: "wrap", gap: "6px 12px", alignItems: "baseline"}}>
                  <span style={{fontSize: "13px", fontWeight: "700", color: "#0b56cc"}}>{st.when}</span>
                  <span style={{fontSize: "15px", fontWeight: "600"}}>{st.title}</span>
                  {st.late && (<><span style={{fontSize: "12px", fontWeight: "600", padding: "2px 8px", borderRadius: "999px", background: "#fee2e2", color: "#991b1b"}}>overdue</span></>)}
                </div>
                <p style={{margin: "3px 0 0", fontSize: "14px", lineHeight: "1.5", color: "#4b5563"}}>{st.detail}</p>
              </div>
            </li>
          </React.Fragment>))}
        </ol>
    </>
  );
}
