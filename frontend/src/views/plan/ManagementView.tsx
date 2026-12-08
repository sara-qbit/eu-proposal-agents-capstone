// Converted from the mockup by scripts/mockup_to_jsx.py (texts word for word), then adapted.
// One Planning & Preparation tab, split out of PlanView (ticket 06).
import React from "react";

import type { OnChange, Slot, ViewProps } from "../viewProps";

export type WpLead = { name: string; on: boolean; off: boolean; pick: () => void };
export type WpRow = {
  id: number;
  code: string;
  pm: number;
  name: string;
  start: number;
  end: number;
  color: string;
  leadName: string;
  left: string;
  width: string;
  onName: OnChange;
  onStart: OnChange;
  onEnd: OnChange;
  remove: () => void;
  leads: WpLead[];
};
export type ManagementVals = {
  duration: number;
  onDuration: OnChange<HTMLSelectElement>;
  wps: WpRow[];
  gantt: WpRow[];
  monthTicks: { label: number }[];
  planTips: { text: string }[];
  addWp: () => void;
  workPlanPanel: Slot;
};

export default function ManagementView({ v }: ViewProps<ManagementVals>) {
  return (
    <>
        <div style={{marginTop: "28px", display: "flex", flexWrap: "wrap", alignItems: "flex-end", justifyContent: "space-between", gap: "12px"}}>
          <div>
            <h2 style={{margin: "0", fontSize: "20px", fontWeight: "600"}}>Project plan</h2>
            <p style={{margin: "6px 0 0", fontSize: "14px", color: "#4b5563"}}>Set your work packages, who leads them and when they run. The timeline updates as you type.</p>
          </div>
          <label style={{display: "flex", alignItems: "center", gap: "10px", fontSize: "14px", fontWeight: "600", color: "#374151"}}>Duration
            <select value={v.duration} onChange={v.onDuration} style={{height: "40px", border: "1px solid #d1d5db", borderRadius: "10px", padding: "0 10px", font: "inherit", fontSize: "15px", fontWeight: "400", color: "#111827", background: "#ffffff"}}>
              <option value="24">24 months</option>
              <option value="36">36 months</option>
              <option value="48">48 months</option>
            </select>
          </label>
        </div>

        <div style={{marginTop: "16px", border: "1px solid #e5e7eb", borderRadius: "16px", padding: "16px", overflowX: "auto"}}>
          <div style={{minWidth: "560px"}}>
            <div style={{display: "flex", alignItems: "center", gap: "12px", fontSize: "12px", color: "#6b7280"}}>
              <span style={{flex: "none", width: "190px"}}>Work package</span>
              <div style={{flex: "1", display: "flex", justifyContent: "space-between"}}>{(v.monthTicks || []).map((m, m_i) => (<React.Fragment key={m_i}><span>M{m.label}</span></React.Fragment>))}</div>
            </div>
            <div style={{marginTop: "8px", display: "flex", flexDirection: "column", gap: "8px"}}>
              {(v.gantt || []).map((g, g_i) => (<React.Fragment key={g_i}>
                <div style={{display: "flex", alignItems: "center", gap: "12px"}}>
                  <span style={{flex: "none", width: "190px", fontSize: "14px", fontWeight: "600", whiteSpace: "nowrap", overflow: "hidden", textOverflow: "ellipsis"}}>{g.code} · {g.name}</span>
                  <div style={{flex: "1", height: "26px", borderRadius: "8px", background: "#f3f4f6", position: "relative"}}>
                    <div style={{position: "absolute", top: "0", bottom: "0", left: `${g.left}%`, width: `${g.width}%`, borderRadius: "8px", background: g.color, display: "flex", alignItems: "center", padding: "0 8px", boxSizing: "border-box", overflow: "hidden"}}>
                      <span style={{fontSize: "12px", fontWeight: "600", color: "#ffffff", whiteSpace: "nowrap"}}>M{g.start}–M{g.end} · {g.leadName}</span>
                    </div>
                  </div>
                </div>
              </React.Fragment>))}
            </div>
          </div>
        </div>

        <div style={{marginTop: "16px", display: "flex", flexDirection: "column", gap: "12px"}}>
          {(v.wps || []).map((w, w_i) => (<React.Fragment key={w_i}>
            <div style={{border: "1px solid #e5e7eb", borderRadius: "14px", padding: "14px"}}>
              <div style={{display: "flex", flexWrap: "wrap", gap: "10px", alignItems: "flex-end"}}>
                <span style={{flex: "none", display: "inline-flex", alignItems: "center", justifyContent: "center", minWidth: "44px", height: "40px", borderRadius: "10px", background: w.color, color: "#ffffff", fontSize: "14px", fontWeight: "700"}}>{w.code}</span>
                <label style={{flex: "3 1 220px", display: "flex", flexDirection: "column", gap: "4px", fontSize: "13px", fontWeight: "600", color: "#374151"}}>Work package name
                  <input type="text" value={w.name} onChange={w.onName} style={{height: "40px", border: "1px solid #d1d5db", borderRadius: "8px", padding: "0 10px", font: "inherit", fontSize: "15px", fontWeight: "400", color: "#111827"}} />
                </label>
                <label style={{flex: "1 1 90px", display: "flex", flexDirection: "column", gap: "4px", fontSize: "13px", fontWeight: "600", color: "#374151"}}>Start month
                  <input type="number" min="1" max={v.duration} value={w.start} onChange={w.onStart} style={{height: "40px", border: "1px solid #d1d5db", borderRadius: "8px", padding: "0 10px", font: "inherit", fontSize: "15px", fontWeight: "400", color: "#111827"}} />
                </label>
                <label style={{flex: "1 1 90px", display: "flex", flexDirection: "column", gap: "4px", fontSize: "13px", fontWeight: "600", color: "#374151"}}>End month
                  <input type="number" min="1" max={v.duration} value={w.end} onChange={w.onEnd} style={{height: "40px", border: "1px solid #d1d5db", borderRadius: "8px", padding: "0 10px", font: "inherit", fontSize: "15px", fontWeight: "400", color: "#111827"}} />
                </label>
                <span aria-label={`${w.code} person-months`} title="From the staff effort table" style={{flex: "0 1 110px", display: "flex", flexDirection: "column", gap: "4px", fontSize: "13px", fontWeight: "600", color: "#374151"}}>Person-months<span style={{height: "40px", display: "flex", alignItems: "center", fontSize: "15px", fontWeight: "400", color: "#111827"}}>{w.pm}</span></span>
                <button type="button" onClick={w.remove} aria-label={`Remove ${w.code}`} style={{minHeight: "40px", padding: "0 10px", background: "none", border: "none", font: "inherit", fontSize: "14px", color: "#b91c1c", cursor: "pointer"}}>Remove</button>
              </div>
              <div style={{marginTop: "10px", display: "flex", flexWrap: "wrap", alignItems: "center", gap: "6px"}}>
                <span style={{fontSize: "13px", fontWeight: "600", color: "#374151", marginRight: "4px"}}>Lead</span>
                {(w.leads || []).map((l, l_i) => (<React.Fragment key={l_i}>
                  {l.on && (<><button type="button" aria-pressed="true" onClick={l.pick} style={{minHeight: "34px", padding: "0 12px", borderRadius: "999px", border: "1.5px solid #0b62e8", background: "#eff6ff", font: "inherit", fontSize: "13px", fontWeight: "600", color: "#0b56cc", cursor: "pointer"}}>{l.name}</button></>)}
                  {l.off && (<><button type="button" aria-pressed="false" onClick={l.pick} style={{minHeight: "34px", padding: "0 12px", borderRadius: "999px", border: "1px solid #e5e7eb", background: "#ffffff", font: "inherit", fontSize: "13px", color: "#374151", cursor: "pointer"}}>{l.name}</button></>)}
                </React.Fragment>))}
              </div>
            </div>
          </React.Fragment>))}
        </div>
        <button type="button" onClick={v.addWp} style={{marginTop: "12px", display: "inline-flex", alignItems: "center", gap: "8px", minHeight: "44px", padding: "0 18px", borderRadius: "12px", border: "1.5px dashed #0b62e8", background: "#f5f9ff", font: "inherit", fontSize: "15px", fontWeight: "600", color: "#0b56cc", cursor: "pointer"}}>+ Add work package</button>

        <div style={{marginTop: "20px", borderRadius: "16px", padding: "16px", background: "#f6f7f9"}}>
          <p style={{margin: "0", fontSize: "15px", fontWeight: "600"}}>Planner’s tips <span aria-hidden="true">🗺️</span></p>
          <ul style={{margin: "8px 0 0", paddingLeft: "20px", fontSize: "14px", lineHeight: "1.6", color: "#374151"}}>
            {(v.planTips || []).map((t, t_i) => (<React.Fragment key={t_i}><li>{t.text}</li></React.Fragment>))}
          </ul>
        </div>
        {v.workPlanPanel}
    </>
  );
}
