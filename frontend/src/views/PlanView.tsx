// Converted from the mockup by scripts/mockup_to_jsx.py (texts word for word), then adapted.
// @ts-nocheck
import React from "react";

export default function PlanView({ v }: { v: any }) {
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
          <select value={v.target} onChange={v.onTarget} style={{height: "40px", border: "1px solid #d1d5db", borderRadius: "10px", padding: "0 10px", font: "inherit", fontSize: "15px", fontWeight: "400", color: "#111827", background: "#ffffff", maxWidth: "100%"}}>
            <optgroup label="General Horizon Europe rules">
              <option value="gen-RIA">General rules · RIA</option>
              <option value="gen-IA">General rules · IA</option>
              <option value="gen-CSA">General rules · CSA</option>
            </optgroup>
            <optgroup label="A specific call">
              {(v.callOptions || []).map((o: any) => (<option key={o.id} value={o.id}>{o.label}</option>))}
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
      {v.tabPartners && (<>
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
              {(v.scopeNeeds || []).map((n: any, n_i: number) => (<React.Fragment key={n_i}><span style={{fontSize: "12px", fontWeight: "600", padding: "4px 10px", borderRadius: "999px", background: "rgba(252,211,77,0.16)", color: "#fde68a", border: "1px solid rgba(252,211,77,0.4)"}}>{n.t}</span></React.Fragment>))}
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
          {(v.coreRoles || []).map((r: any, r_i: number) => (<React.Fragment key={r_i}>
            <div style={{flex: "1 1 280px", border: "1px solid #ddd6fe", borderRadius: "16px", padding: "16px", display: "flex", flexDirection: "column", gap: "7px"}}>
              <div style={{display: "flex", alignItems: "center", justifyContent: "space-between", gap: "8px"}}>
                <span style={{fontSize: "17px", fontWeight: "700"}}>Partner {r.num}</span>
                <span style={{fontSize: "12px", fontWeight: "700", padding: "3px 10px", borderRadius: "999px", background: "#ede9fe", color: "#5b21b6"}}>Core</span>
              </div>
              <p style={{margin: "0", fontSize: "15px", fontWeight: "600"}}>{r.role}</p>
              <p style={{margin: "0", fontSize: "13px", color: "#4b5563"}}>Type: {r.org}</p>
              <p style={{margin: "0", fontSize: "13px", lineHeight: "1.5", color: "#4c1d95", background: "#faf5ff", borderRadius: "8px", padding: "6px 8px"}}>Why: {r.why}</p>
              <div style={{display: "flex", flexWrap: "wrap", gap: "6px"}}>{(r.skills || []).map((k: any, k_i: number) => (<React.Fragment key={k_i}><span style={{fontSize: "12px", padding: "3px 9px", borderRadius: "999px", background: "#f3f4f6", color: "#374151"}}>{k.t}</span></React.Fragment>))}</div>
            </div>
          </React.Fragment>))}
        </div>

        <h3 style={{margin: "24px 0 0", fontSize: "17px", fontWeight: "600"}}>🧭🤖 Optional partners, up to the manageable maximum</h3>
        <div style={{marginTop: "10px", display: "flex", flexWrap: "wrap", gap: "10px"}}>
          {(v.optRoles || []).map((r: any, r_i: number) => (<React.Fragment key={r_i}>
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
            {(v.suggestions || []).map((g: any, g_i: number) => (<div key={g_i} style={{flex: "1 1 300px", border: "1px solid #a5f3fc", borderRadius: "14px", padding: "12px 14px", background: "#ffffff"}}>
              <p style={{margin: "0", fontSize: "14px", fontWeight: "700", color: "#0e7490"}}>{g.role}</p>
              <ul style={{margin: "6px 0 0", paddingLeft: "18px", fontSize: "13px", lineHeight: "1.5", color: "#374151"}}>
                {(g.organisations || []).map((o: any, o_i: number) => (<li key={o_i}><strong>{o.name}</strong> ({o.country}) · {o.type}<br /><span style={{color: "#6b7280"}}>{o.evidence}</span></li>))}
              </ul>
            </div>))}
          </div>
        </>)}
        <div style={{marginTop: "14px", borderRadius: "16px", padding: "16px", background: "#ecfeff", border: "1px solid #cffafe"}}>
          <p style={{margin: "0", fontSize: "15px", fontWeight: "600"}}>🧭🤖 Project Manager’s notes</p>
          <ul style={{margin: "8px 0 0", paddingLeft: "20px", fontSize: "14px", lineHeight: "1.6", color: "#164e63"}}>{(v.pmNotes || []).map((t: any, t_i: number) => (<React.Fragment key={t_i}><li>{t.t}</li></React.Fragment>))}</ul>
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
              {(v.seaList || []).map((m: any, m_i: number) => (<React.Fragment key={m_i}>
                {m.isUser && (<><div style={{alignSelf: "flex-end", maxWidth: "85%", background: "#0b62e8", color: "#ffffff", borderRadius: "14px 14px 4px 14px", padding: "9px 12px", fontSize: "14px", lineHeight: "1.5", whiteSpace: "pre-wrap"}}>{m.text}</div></>)}
                {m.isAgent && (<><div style={{alignSelf: "flex-start", maxWidth: "90%", background: "#f5f3ff", color: "#111827", borderRadius: "14px 14px 14px 4px", padding: "9px 12px", fontSize: "14px", lineHeight: "1.5", whiteSpace: "pre-wrap"}}><span aria-hidden="true">⚛️🤖 </span>{m.text}</div></>)}
              </React.Fragment>))}
            </div>
            <div style={{padding: "10px", borderTop: "1px solid #f1f2f4", display: "flex", gap: "8px", alignItems: "flex-end"}}>
              <label style={{flex: "1", minWidth: "0"}}><span style={{position: "absolute", width: "1px", height: "1px", overflow: "hidden", clip: "rect(0 0 0 0)"}}>Message to ⚛️🤖 Scientific Excellence Agent</span>
                <textarea rows="2" value={v.seaDraft} onChange={v.seaOnDraft} placeholder="Write to the agent…" style={{width: "100%", boxSizing: "border-box", border: "1px solid #d1d5db", borderRadius: "10px", padding: "9px 12px", font: "inherit", fontSize: "14px", lineHeight: "1.5", color: "#111827", resize: "vertical"}}></textarea>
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
              {(v.pmList || []).map((m: any, m_i: number) => (<React.Fragment key={m_i}>
                {m.isUser && (<><div style={{alignSelf: "flex-end", maxWidth: "85%", background: "#0b62e8", color: "#ffffff", borderRadius: "14px 14px 4px 14px", padding: "9px 12px", fontSize: "14px", lineHeight: "1.5", whiteSpace: "pre-wrap"}}>{m.text}</div></>)}
                {m.isAgent && (<><div style={{alignSelf: "flex-start", maxWidth: "90%", background: "#ecfeff", color: "#111827", borderRadius: "14px 14px 14px 4px", padding: "9px 12px", fontSize: "14px", lineHeight: "1.5", whiteSpace: "pre-wrap"}}><span aria-hidden="true">🧭🤖 </span>{m.text}</div></>)}
              </React.Fragment>))}
            </div>
            <div style={{padding: "10px", borderTop: "1px solid #f1f2f4", display: "flex", gap: "8px", alignItems: "flex-end"}}>
              <label style={{flex: "1", minWidth: "0"}}><span style={{position: "absolute", width: "1px", height: "1px", overflow: "hidden", clip: "rect(0 0 0 0)"}}>Message to 🧭🤖 Project Manager Agent</span>
                <textarea rows="2" value={v.pmDraft} onChange={v.pmOnDraft} placeholder="Write to the agent…" style={{width: "100%", boxSizing: "border-box", border: "1px solid #d1d5db", borderRadius: "10px", padding: "9px 12px", font: "inherit", fontSize: "14px", lineHeight: "1.5", color: "#111827", resize: "vertical"}}></textarea>
              </label>
              <button type="button" onClick={v.pmSend} style={{flex: "none", minHeight: "44px", padding: "0 16px", borderRadius: "12px", border: "none", background: "#0e7490", font: "inherit", fontSize: "15px", fontWeight: "600", color: "#ffffff", cursor: "pointer"}}>Send</button>
            </div>
          </div>

        </div>
        <p style={{margin: "14px 0 0", fontSize: "13px", lineHeight: "1.5", color: "#6b7280"}}>Suggestions only. Always confirm partner requirements in the full topic text of your call.</p>
      </>)}

      {v.tabOpp && (<>
        <div style={{marginTop: "28px", display: "flex", alignItems: "center", gap: "14px", flexWrap: "wrap"}}>
          <svg width="56" height="48" viewBox="0 0 56 48" aria-hidden="true" style={{flex: "none"}}>
            <g className="ck-bot">
              <line x1="20" y1="4" x2="20" y2="9" stroke="#111827" strokeWidth="2" strokeLinecap="round"></line>
              <circle cx="20" cy="3.5" r="2.5" fill="#a855f7"></circle>
              <rect x="7" y="9" width="26" height="20" rx="6" fill="#111827"></rect>
              <circle cx="14" cy="18" r="2.2" fill="#ffffff"></circle>
              <circle cx="26" cy="18" r="2.2" fill="#ffffff"></circle>
              <path d="M14 23.5 Q20 26.5 26 23.5" stroke="#ffffff" strokeWidth="1.5" fill="none" strokeLinecap="round"></path>
              <rect x="11" y="30" width="18" height="14" rx="4" fill="#111827"></rect>
            </g>
            <circle className="pl-coin" cx="44" cy="14" r="8" fill="#fde68a"></circle>
            <path d="M41 22 h6 M42 25 h4" stroke="#b45309" strokeWidth="1.6" strokeLinecap="round"></path>
            <path d="M44 9 v3 M40 14 h-2 M50 14 h-2" stroke="#b45309" strokeWidth="1.4" strokeLinecap="round"></path>
          </svg>
          <div style={{minWidth: "0", flex: "1 1 300px"}}>
            <h2 style={{margin: "0", fontSize: "20px", fontWeight: "600"}}>Scientific Excellence Agent <span aria-hidden="true">🔬</span></h2>
            <p style={{margin: "4px 0 0", fontSize: "14px", lineHeight: "1.5", color: "#4b5563"}}>Partners feed the agent with projects and publications whose results you can build on. It proposes ideas with strong Excellence, and you can discuss them with it.</p>
          </div>
        </div>
        {v.ideaAssessPanel}

        <div style={{marginTop: "16px", border: "1px solid #e5e7eb", borderRadius: "18px", padding: "18px"}}>
          <div style={{display: "flex", flexWrap: "wrap", gap: "12px", alignItems: "flex-end", justifyContent: "space-between"}}>
            <div>
              <p style={{margin: "0", fontSize: "15px", fontWeight: "600"}}>Technology Readiness Level: from initial to targeted</p>
              <p style={{margin: "4px 0 0", fontSize: "13px", color: "#4b5563"}}>{v.trlSummary}</p>
              <p data-testid="trl-note" style={{margin: "6px 0 0", fontSize: "13px", lineHeight: "1.5", color: "#1e3a8a", background: "#eff6ff", borderRadius: "8px", padding: "6px 10px"}}>{v.trlNote}</p>
            </div>
            <div style={{display: "flex", flexWrap: "wrap", gap: "10px"}}>
              <label style={{display: "flex", flexDirection: "column", gap: "4px", fontSize: "13px", fontWeight: "600", color: "#374151"}}>Initial TRL
                <select value={v.trlStart} onChange={v.onTrlStart} style={{height: "40px", border: "1px solid #d1d5db", borderRadius: "10px", padding: "0 10px", font: "inherit", fontSize: "15px", fontWeight: "400", color: "#111827", background: "#ffffff"}}>
                  <option value="1">TRL 1</option><option value="2">TRL 2</option><option value="3">TRL 3</option><option value="4">TRL 4</option><option value="5">TRL 5</option><option value="6">TRL 6</option><option value="7">TRL 7</option><option value="8">TRL 8</option><option value="9">TRL 9</option>
                </select>
              </label>
              <label style={{display: "flex", flexDirection: "column", gap: "4px", fontSize: "13px", fontWeight: "600", color: "#374151"}}>Targeted TRL
                <select value={v.trlTarget} onChange={v.onTrlTarget} style={{height: "40px", border: "1px solid #d1d5db", borderRadius: "10px", padding: "0 10px", font: "inherit", fontSize: "15px", fontWeight: "400", color: "#111827", background: "#ffffff"}}>
                  <option value="1">TRL 1</option><option value="2">TRL 2</option><option value="3">TRL 3</option><option value="4">TRL 4</option><option value="5">TRL 5</option><option value="6">TRL 6</option><option value="7">TRL 7</option><option value="8">TRL 8</option><option value="9">TRL 9</option>
                </select>
              </label>
            </div>
          </div>
          <div style={{marginTop: "14px", display: "flex", gap: "4px"}} role="img" aria-label={v.trlSummary}>
            {(v.trlSteps || []).map((t: any, t_i: number) => (<React.Fragment key={t_i}>
              <div style={{flex: "1", minWidth: "0", display: "flex", flexDirection: "column", gap: "4px", alignItems: "stretch"}}>
                <div style={{height: "14px", borderRadius: "4px", background: t.color}}></div>
                <span style={{fontSize: "11px", textAlign: "center", color: "#4b5563", fontWeight: t.weight}}>{t.n}</span>
              </div>
            </React.Fragment>))}
          </div>
          <div style={{marginTop: "8px", display: "flex", flexWrap: "wrap", gap: "14px", fontSize: "12px", color: "#4b5563"}}>
            <span><span style={{display: "inline-block", width: "10px", height: "10px", borderRadius: "3px", background: "#9ca3af", verticalAlign: "middle"}}></span> Already reached</span>
            <span><span style={{display: "inline-block", width: "10px", height: "10px", borderRadius: "3px", background: "#7c3aed", verticalAlign: "middle"}}></span> This project</span>
            <span><span style={{display: "inline-block", width: "10px", height: "10px", borderRadius: "3px", background: "#ede9fe", verticalAlign: "middle"}}></span> After the project</span>
          </div>
        </div>

        <div style={{marginTop: "16px", border: "1px solid #e5e7eb", borderRadius: "18px", padding: "18px", display: "flex", flexWrap: "wrap", gap: "20px"}}>
          <div style={{flex: "1 1 320px", minWidth: "0"}}>
            <p style={{margin: "0", fontSize: "15px", fontWeight: "600"}}>1. Projects whose results you can use</p>
            <div style={{marginTop: "10px", display: "flex", flexDirection: "column", gap: "8px"}}>
              {(v.projects || []).map((pj: any, pj_i: number) => (<React.Fragment key={pj_i}>
                <div style={{display: "flex", gap: "10px", alignItems: "flex-start", background: "#f6f7f9", borderRadius: "12px", padding: "10px 12px"}}>
                  <span aria-hidden="true">📁</span>
                  <div style={{flex: "1", minWidth: "0"}}><p style={{margin: "0", fontSize: "14px", fontWeight: "600"}}>{pj.name}</p><p style={{margin: "2px 0 0", fontSize: "13px", lineHeight: "1.45", color: "#4b5563"}}>{pj.result}</p></div>
                  <button type="button" onClick={pj.remove} aria-label={`Remove ${pj.name}`} style={{flex: "none", minHeight: "32px", padding: "0 8px", background: "none", border: "none", font: "inherit", fontSize: "13px", color: "#b91c1c", cursor: "pointer"}}>Remove</button>
                </div>
              </React.Fragment>))}
            </div>
            <div style={{marginTop: "10px", display: "flex", flexDirection: "column", gap: "8px"}}>
              <label style={{display: "flex", flexDirection: "column", gap: "4px", fontSize: "13px", fontWeight: "600", color: "#374151"}}>Project name
                <input type="text" value={v.newProjName} onChange={v.onNewProjName} placeholder="e.g. a Horizon 2020 or national project" style={{height: "40px", border: "1px solid #d1d5db", borderRadius: "8px", padding: "0 10px", font: "inherit", fontSize: "15px", fontWeight: "400", color: "#111827"}} />
              </label>
              <label style={{display: "flex", flexDirection: "column", gap: "4px", fontSize: "13px", fontWeight: "600", color: "#374151"}}>Results you can reuse
                <input type="text" value={v.newProjResult} onChange={v.onNewProjResult} placeholder="e.g. dataset, algorithm, prototype, pilot site" style={{height: "40px", border: "1px solid #d1d5db", borderRadius: "8px", padding: "0 10px", font: "inherit", fontSize: "15px", fontWeight: "400", color: "#111827"}} />
              </label>
              <button type="button" onClick={v.addProject} style={{alignSelf: "flex-start", minHeight: "40px", padding: "0 16px", borderRadius: "10px", border: "1.5px dashed #7c3aed", background: "#faf5ff", font: "inherit", fontSize: "14px", fontWeight: "600", color: "#6d28d9", cursor: "pointer"}}>+ Add project</button>
            </div>
          </div>
          <div style={{flex: "1 1 320px", minWidth: "0", display: "flex", flexDirection: "column", gap: "12px"}}>
            <label style={{display: "flex", flexDirection: "column", gap: "6px", fontSize: "15px", fontWeight: "600", color: "#111827"}}>2. Publications (one per line, title or DOI)
              <textarea rows="4" value={v.pubs} onChange={v.onPubs} placeholder="e.g. Deep learning for short-term load forecasting, 2024" style={{border: "1px solid #d1d5db", borderRadius: "10px", padding: "10px 12px", font: "inherit", fontSize: "14px", fontWeight: "400", lineHeight: "1.5", color: "#111827", resize: "vertical"}}></textarea>
            </label>
            <label style={{display: "flex", flexDirection: "column", gap: "6px", fontSize: "15px", fontWeight: "600", color: "#111827"}}>3. Team expertise
              <textarea rows="2" value={v.extra} onChange={v.onExtra} placeholder="e.g. machine learning, smart grids, life-cycle assessment" style={{border: "1px solid #d1d5db", borderRadius: "10px", padding: "10px 12px", font: "inherit", fontSize: "14px", fontWeight: "400", lineHeight: "1.5", color: "#111827", resize: "vertical"}}></textarea>
            </label>
            <p style={{margin: "0", fontSize: "13px", color: "#4b5563"}}>Ideas are tailored to: <strong style={{color: "#111827"}}>{v.targetTitle}</strong></p>
            <button type="button" onClick={v.genIdeas} style={{alignSelf: "flex-start", display: "inline-flex", alignItems: "center", gap: "8px", minHeight: "46px", padding: "0 20px", borderRadius: "12px", border: "none", background: "#6d28d9", font: "inherit", fontSize: "15px", fontWeight: "600", color: "#ffffff", cursor: "pointer"}}>💡 Generate ideas</button>
          </div>
        </div>

        <div aria-live="polite">
          {v.ideasThinking && (<>
            <p role="status" style={{margin: "16px 0 0", fontSize: "15px", color: "#6d28d9"}}>🔬 {v.ideasStatus || "The agent is thinking…"}</p>
          </>)}
          {v.ideaNote && (<>
            <p style={{margin: "16px 0 0", fontSize: "13px", lineHeight: "1.5", color: "#92400e", background: "#fffbeb", borderRadius: "10px", padding: "8px 12px"}}>{v.ideaNote}</p>
          </>)}
        </div>
        <div style={{marginTop: "16px", display: "flex", flexWrap: "wrap", gap: "12px"}}>
          {(v.ideas || []).map((idea: any, idea_i: number) => (<React.Fragment key={idea_i}>
            <div style={{flex: "1 1 300px", border: "1px solid #e9d5ff", background: "#ffffff", borderRadius: "16px", padding: "16px", display: "flex", flexDirection: "column", gap: "8px"}}>
              <p style={{margin: "0", fontSize: "12px", fontWeight: "700", letterSpacing: "0.06em", textTransform: "uppercase", color: "#6d28d9"}}>Idea {idea.num}</p>
              <p style={{margin: "0", fontSize: "17px", fontWeight: "700", lineHeight: "1.3"}}>{idea.title}</p>
              <p style={{margin: "0", fontSize: "14px", lineHeight: "1.5", color: "#374151"}}>{idea.summary}</p>
              <p style={{margin: "0", fontSize: "13px", lineHeight: "1.5", color: "#374151"}}><strong>Builds on:</strong> {idea.buildsOn}</p>
              <p style={{margin: "0", fontSize: "13px", lineHeight: "1.5", color: "#374151"}}><strong>Beyond the state of the art:</strong> {idea.beyond}</p>
              <p style={{margin: "0", fontSize: "13px", lineHeight: "1.5", color: "#374151"}}><strong>Why it’s excellent:</strong> {idea.excellence}</p>
              {idea.citations && idea.citations.length > 0 && (<p style={{margin: "0", fontSize: "12px", lineHeight: "1.5", color: "#6b7280"}}><strong>State-of-the-art sources:</strong> {idea.citations.join(" · ")}</p>)}
              <div>
                <p style={{margin: "0", fontSize: "13px", fontWeight: "700"}}>Possible publications</p>
                <ul style={{margin: "4px 0 0", paddingLeft: "18px", fontSize: "13px", lineHeight: "1.5", color: "#374151"}}>{(idea.pubList || []).map((pb: any, pb_i: number) => (<React.Fragment key={pb_i}><li>{pb.t}</li></React.Fragment>))}</ul>
              </div>
              <button type="button" onClick={idea.discuss} style={{marginTop: "auto", alignSelf: "flex-start", minHeight: "38px", padding: "0 14px", borderRadius: "10px", border: "1px solid #6d28d9", background: "#faf5ff", font: "inherit", fontSize: "14px", fontWeight: "600", color: "#6d28d9", cursor: "pointer"}}>💬 Discuss this idea</button>
            </div>
          </React.Fragment>))}
        </div>

        <div style={{marginTop: "24px", border: "1px solid #e5e7eb", borderRadius: "18px", padding: "18px"}}>
          <div style={{display: "flex", flexWrap: "wrap", gap: "12px", alignItems: "flex-end", justifyContent: "space-between"}}>
            <div style={{maxWidth: "640px"}}>
              <h3 style={{margin: "0", fontSize: "18px", fontWeight: "600"}}>The five key questions</h3>
              <p style={{margin: "4px 0 0", fontSize: "14px", lineHeight: "1.5", color: "#4b5563"}}>Optional for partners. Write your own answer, ask the Scientific Excellence Agent to answer, or both. Your answers also feed the agent.</p>
            </div>
            <button type="button" onClick={v.kqAskAll} style={{minHeight: "42px", padding: "0 16px", borderRadius: "12px", border: "none", background: "#6d28d9", font: "inherit", fontSize: "14px", fontWeight: "600", color: "#ffffff", cursor: "pointer"}}>⚛️🤖 Agent, answer all</button>
          </div>
          <div style={{marginTop: "14px", display: "flex", flexDirection: "column", gap: "14px"}}>
            {(v.kqs || []).map((q: any, q_i: number) => (<React.Fragment key={q_i}>
              <div style={{borderRadius: "14px", padding: "14px", background: "#fafafa", border: "1px solid #f1f2f4"}}>
                <div style={{display: "flex", flexWrap: "wrap", alignItems: "baseline", gap: "8px"}}>
                  <span style={{fontSize: "16px", fontWeight: "700"}}>{q.num}. {q.q}</span>
                  {q.killer && (<><span style={{fontSize: "11px", fontWeight: "700", letterSpacing: "0.04em", textTransform: "uppercase", padding: "3px 8px", borderRadius: "999px", background: "#fee2e2", color: "#b91c1c"}}>Killer question</span></>)}
                </div>
                <p style={{margin: "2px 0 0", fontSize: "13px", color: "#4b5563"}}>{q.hint}</p>
                <div style={{marginTop: "10px", display: "flex", flexWrap: "wrap", gap: "12px"}}>
                  <label style={{flex: "1 1 300px", display: "flex", flexDirection: "column", gap: "4px", fontSize: "13px", fontWeight: "600", color: "#374151"}}>Partners’ answer (optional)
                    <textarea rows="3" value={q.value} onChange={q.onChange} placeholder="Write your answer…" style={{border: "1px solid #d1d5db", borderRadius: "10px", padding: "9px 12px", font: "inherit", fontSize: "14px", fontWeight: "400", lineHeight: "1.5", color: "#111827", background: "#ffffff", resize: "vertical"}}></textarea>
                  </label>
                  <div style={{flex: "1 1 300px", display: "flex", flexDirection: "column", gap: "6px"}}>
                    <span style={{fontSize: "13px", fontWeight: "600", color: "#6d28d9"}}>⚛️🤖 Agent’s answer</span>
                    {q.busy && (<><p style={{margin: "0", fontSize: "14px", color: "#6d28d9"}}>Thinking…</p></>)}
                    {q.hasAns && (<><p style={{margin: "0", fontSize: "14px", lineHeight: "1.55", color: "#1f2937", background: "#faf5ff", border: "1px solid #ede9fe", borderRadius: "10px", padding: "9px 12px", whiteSpace: "pre-wrap"}}>{q.ans}</p></>)}
                    <button type="button" onClick={q.ask} style={{alignSelf: "flex-start", minHeight: "36px", padding: "0 12px", borderRadius: "10px", border: "1px solid #6d28d9", background: "#ffffff", font: "inherit", fontSize: "13px", fontWeight: "600", color: "#6d28d9", cursor: "pointer"}}>{q.askLabel}</button>
                  </div>
                </div>
              </div>
            </React.Fragment>))}
          </div>
          {v.kqNote && (<><p style={{margin: "12px 0 0", fontSize: "13px", lineHeight: "1.5", color: "#92400e", background: "#fffbeb", borderRadius: "10px", padding: "8px 12px"}}>{v.kqNote}</p></>)}
        </div>

        <div id="sea-chat" style={{marginTop: "20px", border: "1px solid #e5e7eb", borderRadius: "18px", overflow: "hidden"}}>
          <div style={{padding: "14px 16px", background: "#faf5ff", borderBottom: "1px solid #ede9fe"}}>
            <p style={{margin: "0", fontSize: "15px", fontWeight: "600"}}>💬 Discuss with the Scientific Excellence Agent</p>
            <p style={{margin: "2px 0 0", fontSize: "13px", color: "#4b5563"}}>{v.chatContext}</p>
            <p style={{margin: "6px 0 0", fontSize: "12px", lineHeight: "1.45", color: "#6d28d9", background: "#ffffff", border: "1px solid #ede9fe", borderRadius: "8px", padding: "5px 8px"}}>🧠 {v.seaKnows}</p>
          </div>
          <div style={{padding: "16px", display: "flex", flexDirection: "column", gap: "10px", maxHeight: "420px", overflowY: "auto"}} aria-live="polite">
            {v.chatEmpty && (<>
              <p style={{margin: "0", fontSize: "14px", color: "#6b7280"}}>Ask anything, for example: “How can we make the objectives more ambitious?” or “Which methodology would convince evaluators?”</p>
            </>)}
            {(v.chat || []).map((m: any, m_i: number) => (<React.Fragment key={m_i}>
              {m.isUser && (<><div style={{alignSelf: "flex-end", maxWidth: "80%", background: "#0b62e8", color: "#ffffff", borderRadius: "14px 14px 4px 14px", padding: "10px 12px", fontSize: "14px", lineHeight: "1.5", whiteSpace: "pre-wrap"}}>{m.text}</div></>)}
              {m.isAgent && (<><div style={{alignSelf: "flex-start", maxWidth: "85%", background: "#f3f4f6", color: "#111827", borderRadius: "14px 14px 14px 4px", padding: "10px 12px", fontSize: "14px", lineHeight: "1.5", whiteSpace: "pre-wrap"}}><span aria-hidden="true">🔬 </span>{m.text}</div></>)}
            </React.Fragment>))}
          </div>
          <div style={{padding: "12px", borderTop: "1px solid #f1f2f4", display: "flex", gap: "8px", alignItems: "flex-end"}}>
            <label style={{flex: "1", minWidth: "0"}}><span style={{position: "absolute", width: "1px", height: "1px", overflow: "hidden", clip: "rect(0 0 0 0)"}}>Message to the agent</span>
              <textarea rows="2" value={v.chatDraft} onChange={v.onChatDraft} placeholder="Write your question or idea… the agent always knows what you fed it" style={{width: "100%", boxSizing: "border-box", border: "1px solid #d1d5db", borderRadius: "10px", padding: "10px 12px", font: "inherit", fontSize: "14px", lineHeight: "1.5", color: "#111827", resize: "vertical"}}></textarea>
            </label>
            <button type="button" onClick={v.sendChat} style={{flex: "none", minHeight: "46px", padding: "0 18px", borderRadius: "12px", border: "none", background: "#6d28d9", font: "inherit", fontSize: "15px", fontWeight: "600", color: "#ffffff", cursor: "pointer"}}>Send</button>
          </div>
        </div>
      </>)}

      {v.tabProjects && (<>
        {v.projectListPanel}
      </>)}
      {v.tabImpact && (<>
        {v.impactPanel}
      </>)}
      {v.tabPlanning && (<>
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
              <div style={{flex: "1", display: "flex", justifyContent: "space-between"}}>{(v.monthTicks || []).map((m: any, m_i: number) => (<React.Fragment key={m_i}><span>M{m.label}</span></React.Fragment>))}</div>
            </div>
            <div style={{marginTop: "8px", display: "flex", flexDirection: "column", gap: "8px"}}>
              {(v.gantt || []).map((g: any, g_i: number) => (<React.Fragment key={g_i}>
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
          {(v.wps || []).map((w: any, w_i: number) => (<React.Fragment key={w_i}>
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
                <button type="button" onClick={w.remove} aria-label={`Remove ${w.code}`} style={{minHeight: "40px", padding: "0 10px", background: "none", border: "none", font: "inherit", fontSize: "14px", color: "#b91c1c", cursor: "pointer"}}>Remove</button>
              </div>
              <div style={{marginTop: "10px", display: "flex", flexWrap: "wrap", alignItems: "center", gap: "6px"}}>
                <span style={{fontSize: "13px", fontWeight: "600", color: "#374151", marginRight: "4px"}}>Lead</span>
                {(w.leads || []).map((l: any, l_i: number) => (<React.Fragment key={l_i}>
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
            {(v.planTips || []).map((t: any, t_i: number) => (<React.Fragment key={t_i}><li>{t.text}</li></React.Fragment>))}
          </ul>
        </div>
        {v.workPlanPanel}
      </>)}
      {v.tabPreparation && (<>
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
            <div role="progressbar" aria-valuemin="0" aria-valuemax="100" aria-valuenow={v.prepPct} aria-label="Preparation progress" style={{marginTop: "10px", height: "12px", borderRadius: "999px", background: "#f3f4f6", overflow: "hidden"}}>
              <div style={{height: "100%", width: `${v.prepPct}%`, borderRadius: "999px", background: "#16a34a"}}></div>
            </div>
            <p style={{margin: "10px 0 0", fontSize: "14px", lineHeight: "1.5", color: "#374151"}}>{v.prepHint}</p>
          </div>
        </div>

        <h2 style={{margin: "28px 0 0", fontSize: "20px", fontWeight: "600"}}>Countdown plan</h2>
        <p style={{margin: "6px 0 0", fontSize: "14px", color: "#4b5563"}}>Working back from your deadline. Tick each step when it’s done.</p>
        <ol style={{margin: "12px 0 0", padding: "0", listStyle: "none", display: "flex", flexDirection: "column", gap: "10px"}}>
          {(v.steps || []).map((st: any, st_i: number) => (<React.Fragment key={st_i}>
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
      </>)}
      {v.tabFin && (<>
        <div style={{marginTop: "28px", border: "1.5px dashed #c7d2fe", borderRadius: "18px", padding: "28px", background: "#f5f9ff", textAlign: "center"}}>
          <p style={{margin: "0", fontSize: "40px"}} aria-hidden="true">🧾</p>
          <h2 style={{margin: "8px 0 0", fontSize: "22px", fontWeight: "600"}}>Financial Administration/Budget</h2>
          <p style={{margin: "8px auto 0", fontSize: "15px", lineHeight: "1.6", color: "#374151", maxWidth: "520px"}}>This section is coming soon in the Capstone Project.</p>
        </div>
      </>)}
      {v.tabFunding && (<>


      <h2 style={{margin: "28px 0 0", fontSize: "20px", fontWeight: "600"}}>Funding rules</h2>
      <div style={{marginTop: "12px", display: "flex", flexWrap: "wrap", gap: "12px"}}>
        <div style={{flex: "1 1 240px", borderRadius: "16px", padding: "18px", background: "#eff6ff", border: "1px solid #d4e3fb"}}>
          <p style={{margin: "0", fontSize: "13px", fontWeight: "700", letterSpacing: "0.06em", textTransform: "uppercase", color: "#0b56cc"}}>Funding rate</p>
          <p style={{margin: "6px 0 0", fontSize: "26px", fontWeight: "700", color: "#111827"}}>{v.fr.rateHeadline}</p>
          <p style={{margin: "6px 0 0", fontSize: "14px", lineHeight: "1.5", color: "#374151"}}>{v.fr.rateText}</p>
        </div>
        <div style={{flex: "1 1 240px", borderRadius: "16px", padding: "18px", background: "#fffbeb", border: "1px solid #fde68a"}}>
          <p style={{margin: "0", fontSize: "13px", fontWeight: "700", letterSpacing: "0.06em", textTransform: "uppercase", color: "#b45309"}}>Indirect costs (overheads)</p>
          <p style={{margin: "6px 0 0", fontSize: "26px", fontWeight: "700", color: "#111827"}}>{v.fr.indirectHeadline}</p>
          <p style={{margin: "6px 0 0", fontSize: "14px", lineHeight: "1.5", color: "#374151"}}>{v.fr.indirectText}</p>
        </div>
        <div style={{flex: "1 1 240px", borderRadius: "16px", padding: "18px", background: "#f6f7f9", border: "1px solid #eceef1"}}>
          <p style={{margin: "0", fontSize: "13px", fontWeight: "700", letterSpacing: "0.06em", textTransform: "uppercase", color: "#374151"}}>Eligible costs</p>
          <p style={{margin: "6px 0 0", fontSize: "14px", lineHeight: "1.55", color: "#374151"}}>Real, recorded, needed for the project and spent during it: personnel, travel, equipment, consumables, other goods and services, and subcontracting.</p>
        </div>
      </div>
      {v.fr.note && (<>
        <p style={{margin: "10px 0 0", fontSize: "13px", lineHeight: "1.5", color: "#92400e", background: "#fffbeb", borderRadius: "10px", padding: "8px 12px"}}>{v.fr.note}</p>
      </>)}

      {v.planClosed && (<>
        <div style={{marginTop: "24px", borderRadius: "16px", padding: "18px 20px", background: "#f3f4f6", border: "1.5px solid #d1d5db"}}>
          <p style={{margin: "0", fontSize: "20px", fontWeight: "700", color: "#374151"}}>🔒 Closed call</p>
          <p style={{margin: "6px 0 0", fontSize: "14px", lineHeight: "1.5", color: "#4b5563"}}>You can’t budget for a closed call. Pick an open call above to plan your budget.</p>
        </div>
      </>)}

      {v.planOpen && (<>
        <h2 style={{margin: "32px 0 0", fontSize: "20px", fontWeight: "600"}}>Budget planner</h2>
        <p style={{margin: "6px 0 0", fontSize: "14px", color: "#4b5563"}}>Amounts in euro for the whole project. Indirect costs and EU contribution are calculated for you.</p>
        <div style={{marginTop: "12px", display: "flex", flexDirection: "column", gap: "12px"}}>
          {(v.budgetRows || []).map((b: any, b_i: number) => (<React.Fragment key={b_i}>
            <div style={{border: "1px solid #e5e7eb", borderRadius: "14px", padding: "14px", display: "flex", flexWrap: "wrap", gap: "14px", alignItems: "flex-end"}}>
              <div style={{flex: "1 1 180px", minWidth: "0"}}>
                <p style={{margin: "0", fontSize: "16px", fontWeight: "600"}}>{b.label}</p>
                <p style={{margin: "2px 0 0", fontSize: "13px", color: "#4b5563"}}>{b.kind} · funded at {b.rate}%</p>
              </div>
              <label style={{flex: "1 1 130px", display: "flex", flexDirection: "column", gap: "4px", fontSize: "13px", fontWeight: "600", color: "#374151"}}>Personnel €
                <input type="number" min="0" step="1000" value={b.personnel} onChange={b.onPersonnel} style={{height: "40px", border: "1px solid #d1d5db", borderRadius: "8px", padding: "0 10px", font: "inherit", fontSize: "15px", fontWeight: "400", color: "#111827"}} />
              </label>
              <label style={{flex: "1 1 130px", display: "flex", flexDirection: "column", gap: "4px", fontSize: "13px", fontWeight: "600", color: "#374151"}}>Other direct €
                <input type="number" min="0" step="1000" value={b.other} onChange={b.onOther} style={{height: "40px", border: "1px solid #d1d5db", borderRadius: "8px", padding: "0 10px", font: "inherit", fontSize: "15px", fontWeight: "400", color: "#111827"}} />
              </label>
              <label style={{flex: "1 1 130px", display: "flex", flexDirection: "column", gap: "4px", fontSize: "13px", fontWeight: "600", color: "#374151"}}>Subcontracting €
                <input type="number" min="0" step="1000" value={b.sub} onChange={b.onSub} style={{height: "40px", border: "1px solid #d1d5db", borderRadius: "8px", padding: "0 10px", font: "inherit", fontSize: "15px", fontWeight: "400", color: "#111827"}} />
              </label>
              <div style={{flex: "1 1 220px", display: "flex", gap: "16px", justifyContent: "flex-end", flexWrap: "wrap"}}>
                <div style={{textAlign: "right"}}><p style={{margin: "0", fontSize: "12px", color: "#6b7280"}}>Indirect</p><p style={{margin: "2px 0 0", fontSize: "15px", fontWeight: "600"}}>{b.indirectFmt}</p></div>
                <div style={{textAlign: "right"}}><p style={{margin: "0", fontSize: "12px", color: "#6b7280"}}>Total costs</p><p style={{margin: "2px 0 0", fontSize: "15px", fontWeight: "600"}}>{b.totalFmt}</p></div>
                <div style={{textAlign: "right"}}><p style={{margin: "0", fontSize: "12px", color: "#6b7280"}}>EU contribution</p><p style={{margin: "2px 0 0", fontSize: "15px", fontWeight: "700", color: "#0b56cc"}}>{b.euFmt}</p></div>
              </div>
            </div>
          </React.Fragment>))}
        </div>

        <div style={{marginTop: "16px", borderRadius: "16px", padding: "18px 20px", background: "#0b1f4d", color: "#ffffff", display: "flex", flexWrap: "wrap", gap: "24px", alignItems: "center", justifyContent: "space-between"}}>
          <div><p style={{margin: "0", fontSize: "13px", color: "#c7d4f5"}}>Total project costs</p><p style={{margin: "4px 0 0", fontSize: "24px", fontWeight: "700"}}>{v.totalCostsFmt}</p></div>
          <div><p style={{margin: "0", fontSize: "13px", color: "#c7d4f5"}}>Requested EU contribution</p><p style={{margin: "4px 0 0", fontSize: "24px", fontWeight: "700", color: "#fcd34d"}}>{v.totalEuFmt}</p></div>
          <div><p style={{margin: "0", fontSize: "13px", color: "#c7d4f5"}}>Your own share</p><p style={{margin: "4px 0 0", fontSize: "24px", fontWeight: "700"}}>{v.ownShareFmt}</p></div>
        </div>
        <div aria-live="polite">
          {v.budgetOk && (<>
            <p style={{margin: "10px 0 0", fontSize: "14px", color: "#166534", background: "#f0fdf4", borderRadius: "10px", padding: "8px 12px"}}>✅ {v.budgetMsg}</p>
          </>)}
          {v.budgetOver && (<>
            <p style={{margin: "10px 0 0", fontSize: "14px", color: "#991b1b", background: "#fef2f2", borderRadius: "10px", padding: "8px 12px"}}>⚠️ {v.budgetMsg}</p>
          </>)}
        </div>
      </>)}
      <p style={{margin: "20px 0 0", fontSize: "13px", lineHeight: "1.5", color: "#6b7280"}}>Horizon Europe rates follow the general rules. Digital Europe and CEF figures here are examples; always use the rates in your call documents.</p>
      </>)}
    </div>
  </main>
</>)}
    </>
  );
}
