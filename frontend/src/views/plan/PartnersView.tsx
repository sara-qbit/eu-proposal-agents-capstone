// Converted from the mockup by scripts/mockup_to_jsx.py (texts word for word), then adapted.
// One Planning & Preparation tab, split out of PlanView (ticket 06).
import React from "react";

import type { PmPartners } from "@/components/planning/model";
import type { ChatMsg, OnChange, ViewProps } from "../viewProps";

type Text = { t: string };
export type CoreRole = { num: number; role: string; org: string; why: string; skills: Text[] };
export type OptionalRole = { num: number; role: string; org: string; why: string };
export type PartnersVals = {
  targetTitle: string;
  targetUrl: string;
  trlLabel: string;
  agNoCall: boolean;
  agHasCall: boolean;
  scopeText: string;
  scopeSource: string;
  scopeNeeds: Text[];
  runPartners: () => void;
  partnersBusy: boolean;
  partnersButton: string;
  partnersStatus: string;
  pMin: number;
  pMax: number;
  bandName: string;
  bandText: string;
  legalRule: string;
  coreRoles: CoreRole[];
  optRoles: OptionalRole[];
  pmNotes: Text[];
  hasSuggestions: boolean;
  suggestions: PmPartners["suggestions"];
  // the two agents' chats
  seaKnows: string;
  seaList: ChatMsg[];
  seaEmpty: boolean;
  seaDraft: string;
  seaOnDraft: OnChange<HTMLTextAreaElement>;
  seaSend: () => void;
  pmList: ChatMsg[];
  pmEmpty: boolean;
  pmDraft: string;
  pmOnDraft: OnChange<HTMLTextAreaElement>;
  pmSend: () => void;
};

export default function PartnersView({ v }: ViewProps<PartnersVals>) {
  return (
    <>
        <div style={{marginTop: "28px"}}>
          <h2 style={{margin: "0", fontSize: "20px", fontWeight: "600"}}>Best partners</h2>
          <p style={{margin: "6px 0 0", fontSize: "14px", lineHeight: "1.5", color: "#4b5563", maxWidth: "720px"}}>Two agents build your consortium together. The Scientific Excellence Agent reads your call and decides which expertise is truly needed. The Project Manager Agent keeps the consortium manageable and balanced.</p>
        </div>

        <div style={{marginTop: "16px", display: "flex", flexWrap: "wrap", gap: "12px"}}>
          <div style={{flex: "1 1 300px", display: "flex", gap: "14px", alignItems: "center", borderRadius: "18px", padding: "16px", background: "linear-gradient(135deg, #faf5ff, #ede9fe)", border: "1px solid #ddd6fe"}}>
            <svg width="64" height="64" viewBox="0 0 64 64" aria-hidden="true" style={{flex: "none"}}>
              <g className="ag-orbit"><ellipse cx="32" cy="9" rx="11" ry="4" fill="none" stroke="#7c3aed" strokeWidth="1.6"></ellipse><ellipse cx="32" cy="9" rx="11" ry="4" fill="none" stroke="#a78bfa" strokeWidth="1.6" transform="rotate(60 32 9)"></ellipse><ellipse cx="32" cy="9" rx="11" ry="4" fill="none" stroke="#c4b5fd" strokeWidth="1.6" transform="rotate(120 32 9)"></ellipse></g>
              <circle cx="32" cy="9" r="2.4" fill="#7c3aed"></circle>
              <rect x="14" y="18" width="36" height="28" rx="9" fill="#1e1b4b"></rect>
              <rect x="18" y="25" width="28" height="10" rx="5" fill="#a78bfa"></rect>
              <circle className="ag-blink" cx="25" cy="30" r="3" fill="#ffffff"></circle>
              <circle className="ag-blink" cx="39" cy="30" r="3" fill="#ffffff"></circle>
              <path d="M26 40 Q32 43 38 40" stroke="#ffffff" strokeWidth="1.8" fill="none" strokeLinecap="round"></path>
              <rect x="20" y="48" width="24" height="12" rx="4" fill="#1e1b4b"></rect>
              <text x="32" y="57.5" textAnchor="middle" fontSize="8" fill="#fde68a" fontFamily="Inter, sans-serif">✦</text>
            </svg>
            <div style={{minWidth: "0"}}>
              <p style={{margin: "0", fontSize: "16px", fontWeight: "700"}}>⚛️🤖 Scientific Excellence Agent</p>
              <p style={{margin: "4px 0 0", fontSize: "13px", lineHeight: "1.45", color: "#4c1d95"}}>Reads the call scope, finds the expertise it demands and proposes the minimum optimum consortium.</p>
            </div>
          </div>
          <div style={{flex: "1 1 300px", display: "flex", gap: "14px", alignItems: "center", borderRadius: "18px", padding: "16px", background: "linear-gradient(135deg, #ecfeff, #cffafe)", border: "1px solid #a5f3fc"}}>
            <svg width="64" height="64" viewBox="0 0 64 64" aria-hidden="true" style={{flex: "none"}}>
              <path d="M14 26 Q14 10 32 10 Q50 10 50 26" stroke="#0e7490" strokeWidth="3" fill="none" strokeLinecap="round"></path>
              <rect x="9" y="24" width="7" height="12" rx="3" fill="#0e7490"></rect>
              <rect x="48" y="24" width="7" height="12" rx="3" fill="#0e7490"></rect>
              <path d="M52 36 Q52 44 42 45" stroke="#0e7490" strokeWidth="2" fill="none" strokeLinecap="round"></path>
              <circle cx="41" cy="45" r="2" fill="#0e7490"></circle>
              <rect x="16" y="16" width="32" height="28" rx="9" fill="#083344"></rect>
              <circle className="ag-blink" cx="26" cy="28" r="3" fill="#ffffff"></circle>
              <circle className="ag-blink" cx="38" cy="28" r="3" fill="#ffffff"></circle>
              <path d="M26 36 Q32 39.5 38 36" stroke="#ffffff" strokeWidth="1.8" fill="none" strokeLinecap="round"></path>
              <g className="ag-tick"><rect x="20" y="47" width="24" height="14" rx="3" fill="#ffffff" stroke="#0e7490" strokeWidth="1.4"></rect><rect x="23" y="51" width="8" height="2.4" rx="1" fill="#0891b2"></rect><rect x="27" y="55" width="12" height="2.4" rx="1" fill="#22d3ee"></rect></g>
            </svg>
            <div style={{minWidth: "0"}}>
              <p style={{margin: "0", fontSize: "16px", fontWeight: "700"}}>🧭🤖 Project Manager Agent</p>
              <p style={{margin: "4px 0 0", fontSize: "13px", lineHeight: "1.45", color: "#164e63"}}>Checks roles, balance and size, and tells you the largest consortium you can still manage well.</p>
            </div>
          </div>
        </div>

        {v.agNoCall && (<>
          <div style={{marginTop: "16px", borderRadius: "16px", padding: "16px 18px", background: "#fffbeb", border: "1px solid #fde68a"}}>
            <p style={{margin: "0", fontSize: "15px", fontWeight: "600", color: "#78350f"}}>⚛️🤖 “Please select a call first.”</p>
            <p style={{margin: "4px 0 0", fontSize: "14px", lineHeight: "1.5", color: "#92400e"}}>Choose a specific call in “Your call” above, or click “Check eligibility” on a call in Search. Until then I can only suggest a general consortium for your TRL.</p>
          </div>
        </>)}
        {v.agHasCall && (<>
          <div style={{marginTop: "16px", borderRadius: "18px", padding: "18px", background: "#0b1f4d", color: "#ffffff"}}>
            <p style={{margin: "0", fontSize: "12px", fontWeight: "700", letterSpacing: "0.08em", textTransform: "uppercase", color: "#fcd34d"}}>⚛️🤖 I read the call scope</p>
            <p style={{margin: "6px 0 0", fontSize: "17px", fontWeight: "600"}}>{v.targetTitle}</p>
            <p style={{margin: "8px 0 0", fontSize: "14px", lineHeight: "1.6", color: "#dbe4ff", fontStyle: "italic"}}>“{v.scopeText}”</p>
            <p style={{margin: "12px 0 0", fontSize: "13px", fontWeight: "600", color: "#c7d4f5"}}>Expertise this scope demands:</p>
            <div style={{marginTop: "6px", display: "flex", flexWrap: "wrap", gap: "6px"}}>
              {(v.scopeNeeds || []).map((n, n_i) => (<React.Fragment key={n_i}><span style={{fontSize: "12px", fontWeight: "600", padding: "4px 10px", borderRadius: "999px", background: "rgba(252,211,77,0.16)", color: "#fde68a", border: "1px solid rgba(252,211,77,0.4)"}}>{n.t}</span></React.Fragment>))}
            </div>
            <p style={{margin: "10px 0 0", fontSize: "12px", color: "#a5b4dc"}}>{v.scopeSource}{v.targetUrl && (<> · <a href={v.targetUrl} target="_blank" rel="noopener noreferrer" style={{color: "#fcd34d"}}>Open the topic ↗</a></>)}</p>
          </div>
        </>)}

        {v.agHasCall && (<div style={{marginTop: "12px", display: "flex", flexWrap: "wrap", alignItems: "center", gap: "12px"}}>
          <button type="button" onClick={v.runPartners} disabled={v.partnersBusy} style={{display: "inline-flex", alignItems: "center", gap: "8px", minHeight: "46px", padding: "0 20px", borderRadius: "12px", border: "none", background: "#6d28d9", font: "inherit", fontSize: "15px", fontWeight: "600", color: "#ffffff", cursor: "pointer", opacity: v.partnersBusy ? 0.7 : 1}}>{v.partnersButton}</button>
          <span role="status" style={{fontSize: "14px", color: "#4b5563"}}>{v.partnersStatus}</span>
        </div>)}

        <div style={{marginTop: "16px", display: "flex", flexWrap: "wrap", gap: "12px"}}>
          <div style={{flex: "1 1 220px", borderRadius: "16px", padding: "18px", background: "#faf5ff", border: "1px solid #ddd6fe"}}>
            <p style={{margin: "0", fontSize: "13px", fontWeight: "700", letterSpacing: "0.06em", textTransform: "uppercase", color: "#6d28d9"}}>⚛️🤖 Minimum optimum</p>
            <p style={{margin: "6px 0 0", fontSize: "30px", fontWeight: "700"}}>{v.pMin} partners</p>
            <p style={{margin: "4px 0 0", fontSize: "13px", lineHeight: "1.45", color: "#4c1d95"}}>Every one covers expertise the scope asks for.</p>
          </div>
          <div style={{flex: "1 1 220px", borderRadius: "16px", padding: "18px", background: "#ecfeff", border: "1px solid #a5f3fc"}}>
            <p style={{margin: "0", fontSize: "13px", fontWeight: "700", letterSpacing: "0.06em", textTransform: "uppercase", color: "#0e7490"}}>🧭🤖 Manageable maximum</p>
            <p style={{margin: "6px 0 0", fontSize: "30px", fontWeight: "700"}}>{v.pMax} partners</p>
            <p style={{margin: "4px 0 0", fontSize: "13px", lineHeight: "1.45", color: "#164e63"}}>Beyond this, coordination costs grow faster than value.</p>
          </div>
          <div style={{flex: "2 1 300px", borderRadius: "16px", padding: "18px", background: "#f6f7f9", border: "1px solid #eceef1"}}>
            <p style={{margin: "0", fontSize: "13px", fontWeight: "700", letterSpacing: "0.06em", textTransform: "uppercase", color: "#374151"}}>{v.trlLabel} · {v.bandName}</p>
            <p style={{margin: "6px 0 0", fontSize: "14px", lineHeight: "1.55", color: "#374151"}}>{v.bandText}</p>
            <p style={{margin: "8px 0 0", fontSize: "13px", lineHeight: "1.5", color: "#4b5563"}}>Set the TRL in 💡 Scientific Excellence/Best Idea. Call rule: {v.legalRule}</p>
          </div>
        </div>

        <h3 style={{margin: "24px 0 0", fontSize: "17px", fontWeight: "600"}}>⚛️🤖 Core partners, the minimum optimum</h3>
        <div style={{marginTop: "10px", display: "flex", flexWrap: "wrap", gap: "12px"}}>
          {(v.coreRoles || []).map((r, r_i) => (<React.Fragment key={r_i}>
            <div style={{flex: "1 1 280px", border: "1px solid #ddd6fe", borderRadius: "16px", padding: "16px", display: "flex", flexDirection: "column", gap: "7px"}}>
              <div style={{display: "flex", alignItems: "center", justifyContent: "space-between", gap: "8px"}}>
                <span style={{fontSize: "17px", fontWeight: "700"}}>Partner {r.num}</span>
                <span style={{fontSize: "12px", fontWeight: "700", padding: "3px 10px", borderRadius: "999px", background: "#ede9fe", color: "#5b21b6"}}>Core</span>
              </div>
              <p style={{margin: "0", fontSize: "15px", fontWeight: "600"}}>{r.role}</p>
              <p style={{margin: "0", fontSize: "13px", color: "#4b5563"}}>Type: {r.org}</p>
              <p style={{margin: "0", fontSize: "13px", lineHeight: "1.5", color: "#4c1d95", background: "#faf5ff", borderRadius: "8px", padding: "6px 8px"}}>Why: {r.why}</p>
              <div style={{display: "flex", flexWrap: "wrap", gap: "6px"}}>{(r.skills || []).map((k, k_i) => (<React.Fragment key={k_i}><span style={{fontSize: "12px", padding: "3px 9px", borderRadius: "999px", background: "#f3f4f6", color: "#374151"}}>{k.t}</span></React.Fragment>))}</div>
            </div>
          </React.Fragment>))}
        </div>

        <h3 style={{margin: "24px 0 0", fontSize: "17px", fontWeight: "600"}}>🧭🤖 Optional partners, up to the manageable maximum</h3>
        <div style={{marginTop: "10px", display: "flex", flexWrap: "wrap", gap: "10px"}}>
          {(v.optRoles || []).map((r, r_i) => (<React.Fragment key={r_i}>
            <div style={{flex: "1 1 240px", border: "1px dashed #67e8f9", borderRadius: "14px", padding: "12px 14px"}}>
              <p style={{margin: "0", fontSize: "14px", fontWeight: "700"}}>Partner {r.num} <span style={{fontWeight: "500", color: "#0e7490"}}>· optional</span></p>
              <p style={{margin: "4px 0 0", fontSize: "14px", fontWeight: "600"}}>{r.role}</p>
              <p style={{margin: "2px 0 0", fontSize: "13px", color: "#4b5563"}}>{r.org} · {r.why}</p>
            </div>
          </React.Fragment>))}
        </div>
        {v.hasSuggestions && (<>
          <h3 style={{margin: "24px 0 0", fontSize: "17px", fontWeight: "600"}}>🧭🤖 Organisations you could approach</h3>
          <p style={{margin: "4px 0 0", fontSize: "13px", color: "#6b7280"}}>Data from OpenAlex and CORDIS. Organisations listed are suggestions only and are not affiliated with this website.</p>
          <div style={{marginTop: "10px", display: "flex", flexWrap: "wrap", gap: "10px"}}>
            {(v.suggestions || []).map((g, g_i) => (<div key={g_i} style={{flex: "1 1 300px", border: "1px solid #a5f3fc", borderRadius: "14px", padding: "12px 14px", background: "#ffffff"}}>
              <p style={{margin: "0", fontSize: "14px", fontWeight: "700", color: "#0e7490"}}>{g.role}</p>
              <ul style={{margin: "6px 0 0", paddingLeft: "18px", fontSize: "13px", lineHeight: "1.5", color: "#374151"}}>
                {(g.organisations || []).map((o, o_i) => (<li key={o_i}><strong>{o.name}</strong> ({o.country}) · {o.type}<br /><span style={{color: "#6b7280"}}>{o.evidence}</span></li>))}
              </ul>
            </div>))}
          </div>
        </>)}
        <div style={{marginTop: "14px", borderRadius: "16px", padding: "16px", background: "#ecfeff", border: "1px solid #cffafe"}}>
          <p style={{margin: "0", fontSize: "15px", fontWeight: "600"}}>🧭🤖 Project Manager’s notes</p>
          <ul style={{margin: "8px 0 0", paddingLeft: "20px", fontSize: "14px", lineHeight: "1.6", color: "#164e63"}}>{(v.pmNotes || []).map((t, t_i) => (<React.Fragment key={t_i}><li>{t.t}</li></React.Fragment>))}</ul>
        </div>

        <div style={{marginTop: "20px", display: "flex", flexWrap: "wrap", gap: "14px", alignItems: "stretch"}}>
          <div style={{flex: "1 1 340px", minWidth: "0", border: "1px solid #ddd6fe", borderRadius: "18px", overflow: "hidden", display: "flex", flexDirection: "column"}}>
            <div style={{padding: "12px 14px", background: "#faf5ff", borderBottom: "1px solid #ddd6fe"}}>
              <p style={{margin: "0", fontSize: "15px", fontWeight: "600"}}>💬 Chat with ⚛️🤖 Scientific Excellence Agent</p>
              <p style={{margin: "2px 0 0", fontSize: "13px", color: "#4b5563"}}>Same agent and conversation as in 💡 Scientific Excellence/Best Idea. Ask about expertise, disciplines and scientific quality.</p>
              <p style={{margin: "6px 0 0", fontSize: "12px", lineHeight: "1.45", color: "#6d28d9", background: "#ffffff", border: "1px solid #ede9fe", borderRadius: "8px", padding: "5px 8px"}}>🧠 {v.seaKnows}</p>
            </div>
            <div style={{flex: "1", padding: "14px", display: "flex", flexDirection: "column", gap: "10px", minHeight: "160px", maxHeight: "360px", overflowY: "auto"}} aria-live="polite">
              {v.seaEmpty && (<><p style={{margin: "0", fontSize: "14px", color: "#6b7280"}}>Try: “Do we need a social sciences partner for this scope?”</p></>)}
              {(v.seaList || []).map((m, m_i) => (<React.Fragment key={m_i}>
                {m.isUser && (<><div style={{alignSelf: "flex-end", maxWidth: "85%", background: "#0b62e8", color: "#ffffff", borderRadius: "14px 14px 4px 14px", padding: "9px 12px", fontSize: "14px", lineHeight: "1.5", whiteSpace: "pre-wrap"}}>{m.text}</div></>)}
                {m.isAgent && (<><div style={{alignSelf: "flex-start", maxWidth: "90%", background: "#f5f3ff", color: "#111827", borderRadius: "14px 14px 14px 4px", padding: "9px 12px", fontSize: "14px", lineHeight: "1.5", whiteSpace: "pre-wrap"}}><span aria-hidden="true">⚛️🤖 </span>{m.text}</div></>)}
              </React.Fragment>))}
            </div>
            <div style={{padding: "10px", borderTop: "1px solid #f1f2f4", display: "flex", gap: "8px", alignItems: "flex-end"}}>
              <label style={{flex: "1", minWidth: "0"}}><span style={{position: "absolute", width: "1px", height: "1px", overflow: "hidden", clip: "rect(0 0 0 0)"}}>Message to ⚛️🤖 Scientific Excellence Agent</span>
                <textarea rows={2} value={v.seaDraft} onChange={v.seaOnDraft} placeholder="Write to the agent…" style={{width: "100%", boxSizing: "border-box", border: "1px solid #d1d5db", borderRadius: "10px", padding: "9px 12px", font: "inherit", fontSize: "14px", lineHeight: "1.5", color: "#111827", resize: "vertical"}}></textarea>
              </label>
              <button type="button" onClick={v.seaSend} style={{flex: "none", minHeight: "44px", padding: "0 16px", borderRadius: "12px", border: "none", background: "#6d28d9", font: "inherit", fontSize: "15px", fontWeight: "600", color: "#ffffff", cursor: "pointer"}}>Send</button>
            </div>
          </div>

          <div style={{flex: "1 1 340px", minWidth: "0", border: "1px solid #a5f3fc", borderRadius: "18px", overflow: "hidden", display: "flex", flexDirection: "column"}}>
            <div style={{padding: "12px 14px", background: "#ecfeff", borderBottom: "1px solid #a5f3fc"}}>
              <p style={{margin: "0", fontSize: "15px", fontWeight: "600"}}>💬 Chat with 🧭🤖 Project Manager Agent</p>
              <p style={{margin: "2px 0 0", fontSize: "13px", color: "#4b5563"}}>Ask about roles, work package leads, governance, budget split and risks.</p>
            </div>
            <div style={{flex: "1", padding: "14px", display: "flex", flexDirection: "column", gap: "10px", minHeight: "160px", maxHeight: "360px", overflowY: "auto"}} aria-live="polite">
              {v.pmEmpty && (<><p style={{margin: "0", fontSize: "14px", color: "#6b7280"}}>Try: “Who should coordinate, and how do we split work packages?”</p></>)}
              {(v.pmList || []).map((m, m_i) => (<React.Fragment key={m_i}>
                {m.isUser && (<><div style={{alignSelf: "flex-end", maxWidth: "85%", background: "#0b62e8", color: "#ffffff", borderRadius: "14px 14px 4px 14px", padding: "9px 12px", fontSize: "14px", lineHeight: "1.5", whiteSpace: "pre-wrap"}}>{m.text}</div></>)}
                {m.isAgent && (<><div style={{alignSelf: "flex-start", maxWidth: "90%", background: "#ecfeff", color: "#111827", borderRadius: "14px 14px 14px 4px", padding: "9px 12px", fontSize: "14px", lineHeight: "1.5", whiteSpace: "pre-wrap"}}><span aria-hidden="true">🧭🤖 </span>{m.text}</div></>)}
              </React.Fragment>))}
            </div>
            <div style={{padding: "10px", borderTop: "1px solid #f1f2f4", display: "flex", gap: "8px", alignItems: "flex-end"}}>
              <label style={{flex: "1", minWidth: "0"}}><span style={{position: "absolute", width: "1px", height: "1px", overflow: "hidden", clip: "rect(0 0 0 0)"}}>Message to 🧭🤖 Project Manager Agent</span>
                <textarea rows={2} value={v.pmDraft} onChange={v.pmOnDraft} placeholder="Write to the agent…" style={{width: "100%", boxSizing: "border-box", border: "1px solid #d1d5db", borderRadius: "10px", padding: "9px 12px", font: "inherit", fontSize: "14px", lineHeight: "1.5", color: "#111827", resize: "vertical"}}></textarea>
              </label>
              <button type="button" onClick={v.pmSend} style={{flex: "none", minHeight: "44px", padding: "0 16px", borderRadius: "12px", border: "none", background: "#0e7490", font: "inherit", fontSize: "15px", fontWeight: "600", color: "#ffffff", cursor: "pointer"}}>Send</button>
            </div>
          </div>

        </div>
        <p style={{margin: "14px 0 0", fontSize: "13px", lineHeight: "1.5", color: "#6b7280"}}>Suggestions only. Always confirm partner requirements in the full topic text of your call.</p>
    </>
  );
}
