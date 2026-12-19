// Converted from the mockup by scripts/mockup_to_jsx.py (texts word for word), then adapted.
import React from "react";

import type { Partner } from "@/lib/api";
import type { CallOption, OnChange, OnClick, Slot, ViewProps } from "./viewProps";

export type EligPartnerRow = Partner & {
  num: number;
  unnamed: string; // the partner's label while it has no name (C67)
  label: string;
  needsGep: boolean;
  onName: OnChange;
  onCountry: OnChange;
  onStatus: OnChange<HTMLSelectElement>;
  onType: OnChange<HTMLSelectElement>;
  onGep: OnChange;
  skills: string;
  onSkills: OnChange<HTMLTextAreaElement>;
  role: NonNullable<Partner["role"]>;
  isAffiliated: boolean;
  affiliatedTo: number | "";
  beneficiaries: { id: number; label: string }[];
  onRole: OnChange<HTMLSelectElement>;
  onAffiliatedTo: OnChange<HTMLSelectElement>;
  remove: () => void;
};
export type EligCheck = { title: string; detail: string; pass: boolean; fail: boolean; warn: boolean };
export type EligVals = {
  isElig: boolean;
  target: string;
  callOptions: CallOption[];
  onTarget: OnChange<HTMLSelectElement>;
  saveSection: Slot;
  targetTitle: string;
  targetMeta: string;
  modelNotice: string;
  targetUrl: string;
  targetExample: boolean;
  conditions: { text: string }[];
  partners: EligPartnerRow[];
  addPartner: () => void;
  checks: EligCheck[];
  allPass: boolean;
  notPass: boolean;
  targetClosed: boolean;
  goSearch: OnClick;
};

export default function EligView({ v }: ViewProps<EligVals>) {
  return (
    <>
  {v.isElig && (<>
  <main style={{flex: "1", padding: "40px 32px 64px"}}>
    <div style={{maxWidth: "1120px", margin: "0 auto"}}>
      <h1 style={{margin: "0", fontSize: "36px", fontWeight: "600", letterSpacing: "-0.02em", lineHeight: "1.2", display: "flex", alignItems: "center", gap: "14px"}}>
        <svg width="76" height="60" viewBox="0 0 76 60" aria-hidden="true" style={{flex: "none"}}>
          <g className="ck-bot">
            <line x1="22" y1="6" x2="22" y2="12" stroke="#111827" strokeWidth="2" strokeLinecap="round"></line>
            <circle cx="22" cy="4.5" r="2.5" fill="#16a34a"></circle>
            <rect x="8" y="12" width="28" height="22" rx="7" fill="#111827"></rect>
            <circle cx="16" cy="22" r="2.4" fill="#ffffff"></circle>
            <circle cx="28" cy="22" r="2.4" fill="#ffffff"></circle>
            <path d="M16 28 Q22 31.5 28 28" stroke="#ffffff" strokeWidth="1.6" fill="none" strokeLinecap="round"></path>
            <rect x="12" y="35" width="20" height="16" rx="5" fill="#111827"></rect>
            <line x1="12" y1="40" x2="6" y2="47" stroke="#111827" strokeWidth="3" strokeLinecap="round"></line>
            <line x1="32" y1="40" x2="42" y2="38" stroke="#111827" strokeWidth="3" strokeLinecap="round"></line>
          </g>
          <rect x="42" y="18" width="28" height="38" rx="3" fill="#ffffff" stroke="#9ca3af" strokeWidth="1.4"></rect>
          <rect x="50" y="15" width="12" height="6" rx="2" fill="#6b7280"></rect>
          <path className="ck-tick" d="M46 28 l3 3 l5 -6" stroke="#16a34a" strokeWidth="2" fill="none" strokeLinecap="round" strokeLinejoin="round"></path>
          <line x1="57" y1="28" x2="66" y2="28" stroke="#d1d5db" strokeWidth="2" strokeLinecap="round"></line>
          <path className="ck-tick ck-t2" d="M46 38 l3 3 l5 -6" stroke="#16a34a" strokeWidth="2" fill="none" strokeLinecap="round" strokeLinejoin="round"></path>
          <line x1="57" y1="38" x2="66" y2="38" stroke="#d1d5db" strokeWidth="2" strokeLinecap="round"></line>
          <path className="ck-tick ck-t3" d="M46 48 l3 3 l5 -6" stroke="#16a34a" strokeWidth="2" fill="none" strokeLinecap="round" strokeLinejoin="round"></path>
          <line x1="57" y1="48" x2="66" y2="48" stroke="#d1d5db" strokeWidth="2" strokeLinecap="round"></line>
        </svg>
        Eligibility Criteria
      </h1>
      <p style={{margin: "12px 0 0", fontSize: "16px", lineHeight: "1.6", color: "#4b5563", maxWidth: "680px"}}>Add your partners, pick a call from your search, and the Eligibility-Checker Agent ✅ tests your consortium against the general rules plus that call’s own conditions, live as you type.</p>

      <div style={{marginTop: "28px", display: "flex", flexWrap: "wrap", gap: "28px", alignItems: "flex-start"}}>
        <section aria-label="Your consortium" style={{flex: "999 1 560px", minWidth: "0"}}>
          <div style={{display: "flex", flexWrap: "wrap", alignItems: "flex-end", justifyContent: "space-between", gap: "12px"}}>
            <h2 style={{margin: "0", fontSize: "20px", fontWeight: "600"}}>Your consortium</h2>
            <label style={{flex: "1 1 320px", maxWidth: "460px", display: "flex", flexDirection: "column", gap: "4px", fontSize: "14px", fontWeight: "600", color: "#374151"}}>Check against
              <select value={v.target} onChange={v.onTarget} style={{height: "40px", border: "1px solid #d1d5db", borderRadius: "10px", padding: "0 10px", font: "inherit", fontSize: "15px", fontWeight: "400", color: "#111827", background: "#ffffff", maxWidth: "100%"}}>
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
          </div>

          <div style={{marginTop: "16px", display: "flex", flexDirection: "column", gap: "12px"}}>
            {(v.partners || []).map((p, p_i) => (<React.Fragment key={p_i}>
              <div style={{border: "1px solid #e5e7eb", borderRadius: "14px", padding: "14px", background: "#ffffff"}}>
                <div style={{display: "flex", alignItems: "center", justifyContent: "space-between", gap: "8px"}}>
                  <span style={{fontSize: "13px", fontWeight: "700", color: "#0b56cc", letterSpacing: "0.04em", textTransform: "uppercase"}}>{p.label}</span>
                  <button type="button" onClick={p.remove} aria-label={`Remove partner ${p.num}`} style={{minHeight: "36px", padding: "0 10px", background: "none", border: "none", font: "inherit", fontSize: "14px", color: "#b91c1c", cursor: "pointer"}}>Remove</button>
                </div>
                <div style={{marginTop: "8px", display: "flex", flexWrap: "wrap", gap: "10px"}}>
                  <label style={{flex: "1 1 200px", display: "flex", flexDirection: "column", gap: "4px", fontSize: "13px", fontWeight: "600", color: "#374151"}}>Name (optional)
                    <input type="text" value={p.name} onChange={p.onName} placeholder={p.unnamed} style={{height: "40px", border: "1px solid #d1d5db", borderRadius: "8px", padding: "0 10px", font: "inherit", fontSize: "15px", fontWeight: "400", color: "#111827"}} />
                    <span style={{fontSize: "12px", fontWeight: "400", color: "#6b7280"}}>This name is sent to the AI model</span>
                  </label>
                  <label style={{flex: "1 1 140px", display: "flex", flexDirection: "column", gap: "4px", fontSize: "13px", fontWeight: "600", color: "#374151"}}>Country
                    <input type="text" value={p.country} onChange={p.onCountry} placeholder="e.g. Germany" style={{height: "40px", border: "1px solid #d1d5db", borderRadius: "8px", padding: "0 10px", font: "inherit", fontSize: "15px", fontWeight: "400", color: "#111827"}} />
                  </label>
                  <label style={{flex: "1 1 170px", display: "flex", flexDirection: "column", gap: "4px", fontSize: "13px", fontWeight: "600", color: "#374151"}}>Country status
                    <select value={p.status} onChange={p.onStatus} style={{height: "40px", border: "1px solid #d1d5db", borderRadius: "8px", padding: "0 8px", font: "inherit", fontSize: "15px", fontWeight: "400", color: "#111827", background: "#ffffff"}}>
                      <option value="MS">EU Member State</option>
                      <option value="AC">Associated Country</option>
                      <option value="OTHER">Other country</option>
                    </select>
                  </label>
                  <label style={{flex: "1 1 190px", display: "flex", flexDirection: "column", gap: "4px", fontSize: "13px", fontWeight: "600", color: "#374151"}}>Organisation type
                    <select value={p.type} onChange={p.onType} style={{height: "40px", border: "1px solid #d1d5db", borderRadius: "8px", padding: "0 8px", font: "inherit", fontSize: "15px", fontWeight: "400", color: "#111827", background: "#ffffff"}}>
                      <option value="HE">University / higher education</option>
                      <option value="RES">Research organisation</option>
                      <option value="PUB">Public body</option>
                      <option value="SME">SME</option>
                      <option value="COMP">Large company</option>
                      <option value="NGO">NGO / association</option>
                    </select>
                  </label>
                  <label style={{flex: "1 1 190px", display: "flex", flexDirection: "column", gap: "4px", fontSize: "13px", fontWeight: "600", color: "#374151"}}>Role in the proposal
                    <select value={p.role} onChange={p.onRole} style={{height: "40px", border: "1px solid #d1d5db", borderRadius: "8px", padding: "0 8px", font: "inherit", fontSize: "15px", fontWeight: "400", color: "#111827", background: "#ffffff"}}>
                      <option value="beneficiary">Beneficiary</option>
                      <option value="affiliated">Affiliated entity</option>
                      <option value="associated">Associated partner (no EU funding)</option>
                    </select>
                  </label>
                  {p.isAffiliated && (
                    <label style={{flex: "1 1 190px", display: "flex", flexDirection: "column", gap: "4px", fontSize: "13px", fontWeight: "600", color: "#374151"}}>Affiliated to
                      <select value={p.affiliatedTo} onChange={p.onAffiliatedTo} style={{height: "40px", border: "1px solid #d1d5db", borderRadius: "8px", padding: "0 8px", font: "inherit", fontSize: "15px", fontWeight: "400", color: "#111827", background: "#ffffff"}}>
                        <option value="">Pick a beneficiary</option>
                        {p.beneficiaries.map((b) => (<option key={b.id} value={b.id}>{b.label}</option>))}
                      </select>
                    </label>
                  )}
                </div>
                {p.needsGep && (<>
                  <label style={{marginTop: "10px", display: "flex", alignItems: "center", gap: "10px", minHeight: "36px", fontSize: "14px", color: "#374151", cursor: "pointer"}}>
                    <input type="checkbox" checked={p.gep} onChange={p.onGep} style={{width: "18px", height: "18px", accentColor: "#0b62e8"}} />
                    Has a Gender Equality Plan (required for this organisation type)
                  </label>
                </>)}
                <label style={{marginTop: "10px", display: "flex", flexDirection: "column", gap: "4px", fontSize: "13px", fontWeight: "600", color: "#374151"}}>Skills and expertise
                  <textarea rows={2} value={p.skills} onChange={p.onSkills} maxLength={2000} placeholder="What this partner contributes, e.g. post-quantum cryptography, side-channel testing, EUDI wallet pilots" style={{border: "1px solid #d1d5db", borderRadius: "8px", padding: "8px 10px", font: "inherit", fontSize: "14px", fontWeight: "400", lineHeight: "1.5", color: "#111827", resize: "vertical"}}></textarea>
                  <span style={{fontSize: "12px", fontWeight: "400", color: "#6b7280"}}>The agents use this to give each partner the right tasks, roles and budget.</span>
                </label>
              </div>
            </React.Fragment>))}
          </div>
          <button type="button" onClick={v.addPartner} style={{marginTop: "12px", display: "inline-flex", alignItems: "center", gap: "8px", minHeight: "44px", padding: "0 18px", borderRadius: "12px", border: "1.5px dashed #0b62e8", background: "#f5f9ff", font: "inherit", fontSize: "15px", fontWeight: "600", color: "#0b56cc", cursor: "pointer"}}>+ Add partner</button>
        </section>

        <aside aria-label="Eligibility-Checker Agent’s verdict" style={{flex: "1 1 320px", maxWidth: "420px", minWidth: "0", display: "flex", flexDirection: "column", gap: "14px"}}>
          <div style={{borderRadius: "16px", padding: "16px", background: "#0b1f4d", color: "#ffffff"}}>
            <p style={{margin: "0", fontSize: "12px", fontWeight: "700", letterSpacing: "0.08em", textTransform: "uppercase", color: "#fcd34d"}}>Checking against</p>
            <p style={{margin: "6px 0 0", fontSize: "17px", fontWeight: "600", lineHeight: "1.35"}}>{v.targetTitle}</p>
            <p style={{margin: "4px 0 0", fontSize: "13px", color: "#c7d4f5"}}>{v.targetMeta}</p>
            {v.modelNotice && (<p role="status" style={{margin: "6px 0 0", fontSize: "13px", color: "#fcd34d"}}>⚠️ {v.modelNotice}</p>)}
            <ul style={{margin: "10px 0 0", paddingLeft: "18px", fontSize: "14px", lineHeight: "1.55", color: "#e6ecff"}}>
              {(v.conditions || []).map((r, r_i) => (<React.Fragment key={r_i}><li>{r.text}</li></React.Fragment>))}
            </ul>
          </div>
          <div aria-live="polite">
            {v.allPass && (<>
              <div style={{borderRadius: "16px", padding: "18px 20px", background: "#f0fdf4", border: "1.5px solid #86efac"}}>
                <p style={{margin: "0", fontSize: "13px", fontWeight: "700", letterSpacing: "0.06em", textTransform: "uppercase", color: "#15803d"}}>Eligibility-Checker Agent’s verdict</p>
                <p style={{margin: "6px 0 0", fontSize: "22px", fontWeight: "700", color: "#14532d"}}>✅ Looks eligible</p>
                <p style={{margin: "6px 0 0", fontSize: "14px", lineHeight: "1.5", color: "#166534"}}>Your consortium meets the conditions the Eligibility-Checker Agent can test for this call.</p>
              </div>
            </>)}
            {v.notPass && (<>
              <div style={{borderRadius: "16px", padding: "18px 20px", background: "#fef2f2", border: "1.5px solid #fca5a5"}}>
                <p style={{margin: "0", fontSize: "13px", fontWeight: "700", letterSpacing: "0.06em", textTransform: "uppercase", color: "#b91c1c"}}>Eligibility-Checker Agent’s verdict</p>
                <p style={{margin: "6px 0 0", fontSize: "22px", fontWeight: "700", color: "#7f1d1d"}}>⚠️ Not eligible yet</p>
                <p style={{margin: "6px 0 0", fontSize: "14px", lineHeight: "1.5", color: "#991b1b"}}>Fix the points marked in red below.</p>
              </div>
            </>)}
{v.targetClosed && (<>
              <div style={{borderRadius: "16px", padding: "18px 20px", background: "#f3f4f6", border: "1.5px solid #d1d5db"}}>
                <p style={{margin: "0", fontSize: "22px", fontWeight: "700", color: "#374151"}}>🔒 Closed call</p>
                <p style={{margin: "6px 0 0", fontSize: "14px", lineHeight: "1.5", color: "#4b5563"}}>You can’t apply anymore. Use it to study funded projects, or pick an open call above.</p>
              </div>
            </>)}
          </div>

          <div style={{border: "1px solid #e5e7eb", borderRadius: "16px", padding: "6px 16px"}}>
            {(v.checks || []).map((c, c_i) => (<React.Fragment key={c_i}>
              <div style={{display: "flex", gap: "12px", padding: "12px 0", borderBottom: "1px solid #f1f2f4"}}>
                {c.pass && (<><span aria-label="Passed" style={{flex: "none", display: "inline-flex", alignItems: "center", justifyContent: "center", width: "26px", height: "26px", borderRadius: "999px", background: "#dcfce7", color: "#15803d", fontWeight: "700"}}>✓</span></>)}
                {c.fail && (<><span aria-label="Failed" style={{flex: "none", display: "inline-flex", alignItems: "center", justifyContent: "center", width: "26px", height: "26px", borderRadius: "999px", background: "#fee2e2", color: "#b91c1c", fontWeight: "700"}}>✕</span></>)}
                {c.warn && (<><span aria-label="Note" style={{flex: "none", display: "inline-flex", alignItems: "center", justifyContent: "center", width: "26px", height: "26px", borderRadius: "999px", background: "#fef3c7", color: "#b45309", fontWeight: "700"}}>!</span></>)}
                <div style={{minWidth: "0"}}>
                  <p style={{margin: "0", fontSize: "15px", fontWeight: "600"}}>{c.title}</p>
                  <p style={{margin: "3px 0 0", fontSize: "14px", lineHeight: "1.5", color: "#4b5563"}}>{c.detail}</p>
                </div>
              </div>
            </React.Fragment>))}
          </div>

          <div style={{borderRadius: "16px", padding: "16px", background: "#f6f7f9"}}>
            <p style={{margin: "0", fontSize: "15px", fontWeight: "600"}}>Before you submit</p>
            <ul style={{margin: "8px 0 0", paddingLeft: "20px", fontSize: "14px", lineHeight: "1.6", color: "#374151"}}>
              <li>Submit online in the EU Funding &amp; Tenders Portal before the deadline.</li>
              <li>Complete every part of the form and required annexes.</li>
              <li>Respect the page limit and layout rules stated in your call.</li>
              <li>Check any extra conditions in the topic text, such as budget caps or required partners.</li>
            </ul>
          </div>
          <p style={{margin: "0", fontSize: "13px", lineHeight: "1.5", color: "#6b7280"}}>{v.targetExample ? "This is an example call (the EU Portal was not reachable). Always read the full topic text of your real call." : "Call conditions come from the topic text on the EU Funding & Tenders Portal. Always read the full topic text of your real call."}{v.targetUrl && (<> <a href={v.targetUrl} target="_blank" rel="noopener noreferrer">Open the topic on the Portal ↗</a></>)}</p>
          <button type="button" onClick={v.goSearch} style={{alignSelf: "flex-start", display: "inline-flex", alignItems: "center", minHeight: "40px", padding: "0 14px", borderRadius: "10px", border: "1px solid #e5e7eb", background: "#ffffff", font: "inherit", fontSize: "14px", color: "#111827", cursor: "pointer"}}>← Back to calls</button>
        </aside>
      </div>
      {v.saveSection}
    </div>
  </main>
  </>)}
    </>
  );
}
