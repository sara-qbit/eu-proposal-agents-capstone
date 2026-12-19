// 🧾 Financial Administration/Budget (ticket 14). The mockup said "coming soon"; this view
// follows the budget part of the official proposal form, in its order and with its letters.
import React, { type CSSProperties } from "react";
import type { BudgetRow, Money } from "@/components/planning/model";
import type { Partner } from "@/lib/api";
import type { OnChange, ViewProps } from "../viewProps";

const h2: CSSProperties = { margin: "32px 0 0", fontSize: "20px", fontWeight: "600" };
const hint: CSSProperties = { margin: "6px 0 0", fontSize: "14px", lineHeight: "1.5", color: "#4b5563" };
const label: CSSProperties = { display: "flex", flexDirection: "column", gap: "4px", fontSize: "13px", fontWeight: "600", color: "#374151" };
const field: CSSProperties = { height: "40px", border: "1px solid #d1d5db", borderRadius: "8px", padding: "0 10px", font: "inherit", fontSize: "15px", fontWeight: "400", color: "#111827", background: "#ffffff" };
const th: CSSProperties = { padding: "8px 6px", fontSize: "12px", fontWeight: "600", color: "#1e3a8a", background: "#dbe8f8", border: "1px solid #b8cbe6", textAlign: "center", verticalAlign: "bottom" };
const td: CSSProperties = { padding: "6px", fontSize: "13px", border: "1px solid #d7dee8", textAlign: "right", whiteSpace: "nowrap" };
const tdText: CSSProperties = { ...td, textAlign: "left", whiteSpace: "normal" };
// an associated partner gets no EU funding: the form crosses its cells
const crossed: CSSProperties = { ...td, background: "linear-gradient(to top right, transparent calc(50% - 1px), #94a3b8, transparent calc(50% + 1px))" };
const total: CSSProperties = { ...td, fontWeight: "700", background: "#eef2f7" };
const money: CSSProperties = { width: "110px", height: "34px", border: "1px solid #d1d5db", borderRadius: "6px", padding: "0 6px", font: "inherit", fontSize: "13px", textAlign: "right" };

/** Each money column formatted in euro: a1Fmt, bFmt... */
export type MoneyFmt = { [K in keyof Money as `${K}Fmt`]: string };
type Field = OnChange<HTMLInputElement | HTMLSelectElement | HTMLTextAreaElement>;
export type OtherCostCell = { key: string; label: string; value: number | string; onChange: Field; fmt: string }; // value: empty until set
export type FinRow = BudgetRow & MoneyFmt & {
  noText: number | string; // an input value: empty until set
  roleText: string;
  uText: string;
  pmText: string;
  type: Partner["type"];
  onType: Field;
  onPic: Field;
  onSme: OnChange;
  onNonprofit: OnChange;
  rateValue: number | string; // an input value: empty until set
  rateReason: string; // C81: the PM agent's reason for its estimated rate
  onRate: Field;
  requestedValue: number | string; // an input value: empty until set
  onRequested: Field;
  incomeValue: number | string; // an input value: empty until set
  onIncome: Field;
  contributionsValue: number | string; // an input value: empty until set
  onContributions: Field;
  ownValue: number | string; // an input value: empty until set
  onOwn: Field;
  others: OtherCostCell[];
};
export type JustificationRow = {
  key: string;
  name: string;
  label: string;
  amountFmt: string;
  text: string;
  textLabel: string;
  onText: Field;
  wps: { code: string; on: boolean; label: string; toggle: () => void }[];
};
export type FinVals = {
  loading: boolean;
  closed: boolean;
  open: boolean;
  indirect: number;
  topic: string;
  action: string;
  call: string;
  mga: string;
  acronym: string;
  onAcronym: Field;
  title: string;
  onTitle: Field;
  titleCount: string;
  rows: FinRow[];
  total: Partial<MoneyFmt>;
  totalOthers: string[];
  otherCosts: readonly { key: string; label: string }[];
  totalCostsFmt: string;
  totalEuFmt: string;
  ownShareFmt: string;
  budgetOk: boolean;
  budgetOver: boolean;
  budgetMsg: string;
  warnings: string[];
  justification: JustificationRow[];
  hasCosts: boolean;
  draftJustification: () => void;
  estimate: () => void;
  estimateDisabled: boolean;
  estimateLabel: string;
  draftDisabled: boolean;
  draftLabel: string;
  agentStatus: string;
  estimateStatus: string; // the status line under the estimate button (C81)
};

export default function FinView({ v }: ViewProps<FinVals>) {
  return (
    <>
      <h2 style={{margin: "28px 0 0", fontSize: "22px", fontWeight: "600"}}>🧾 Financial Administration/Budget</h2>
      <p style={hint}>The budget part of the proposal form. Personnel, subcontracting and purchase costs come from 🗓️ Management and Implementation (tables 3.1f, 3.1g and 3.1h), so the budget and the work plan always agree. Indirect costs, the EU contribution and the totals are calculated for you.</p>

      {v.closed && (<>
        <div style={{marginTop: "24px", borderRadius: "16px", padding: "18px 20px", background: "#f3f4f6", border: "1.5px solid #d1d5db"}}>
          <p style={{margin: "0", fontSize: "20px", fontWeight: "700", color: "#374151"}}>🔒 Closed call</p>
          <p style={{margin: "6px 0 0", fontSize: "14px", lineHeight: "1.5", color: "#4b5563"}}>You can’t budget for a closed call. Pick an open call above to plan your budget.</p>
        </div>
      </>)}
      {v.loading && (<p style={hint}>Calculating the budget…</p>)}

      {v.open && (<>
        <h2 style={h2}>1 – General information</h2>
        <div style={{marginTop: "12px", borderRadius: "14px", padding: "14px 16px", background: "#dbe8f8", display: "grid", gridTemplateColumns: "repeat(auto-fit, minmax(240px, 1fr))", gap: "10px 24px"}}>
          <p style={{margin: "0", fontSize: "14px"}}><strong>Topic</strong><br />{v.topic}</p>
          <p style={{margin: "0", fontSize: "14px"}}><strong>Type of action</strong><br />{v.action}</p>
          <p style={{margin: "0", fontSize: "14px"}}><strong>Call</strong><br />{v.call}</p>
          <p style={{margin: "0", fontSize: "14px"}}><strong>Type of Model Grant Agreement</strong><br />{v.mga}</p>
        </div>
        <div style={{marginTop: "12px", display: "flex", flexDirection: "column", gap: "10px"}}>
          <label style={label}>Acronym
            <input type="text" value={v.acronym} onChange={v.onAcronym} placeholder="Acronym is mandatory" maxLength={50} style={{...field, maxWidth: "320px"}} />
          </label>
          <label style={label}>Proposal title
            <textarea value={v.title} onChange={v.onTitle} placeholder="Max 200 characters (with spaces). Must be understandable for non-specialists in your field." maxLength={200} rows={2} style={{...field, height: "auto", padding: "8px 10px", resize: "vertical"}} />
            <span style={{fontSize: "12px", fontWeight: "400", color: "#6b7280"}}>{v.titleCount}</span>
          </label>
        </div>

        <h2 style={h2}>2 – Participants</h2>
        <p style={hint}>List of participating organisations. Change names, countries and roles on the Eligibility page.</p>
        <div style={{marginTop: "12px", overflowX: "auto"}}>
          <table style={{borderCollapse: "collapse", width: "100%"}}>
            <thead><tr><th style={{...th, width: "48px"}}>#</th><th style={th}>Participating Organisation Legal Name</th><th style={th}>Country</th></tr></thead>
            <tbody>
              {v.rows.map((r) => (
                <tr key={r.id}><td style={{...td, textAlign: "center"}}>{r.noText}</td><td style={tdText}>{r.legal_name}{r.roleText && <span style={{color: "#6b7280"}}> · {r.roleText}</span>}</td><td style={tdText}>{r.country}</td></tr>
              ))}
            </tbody>
          </table>
        </div>

        <h2 style={h2}>Administrative data and costs per partner</h2>
        <p style={hint}>Each partner’s PIC, legal status and own figures. Personnel costs are the person-months of table 3.1f times the monthly personnel rate. Leave the requested EU contribution empty to request the maximum, and own resources empty to cover the rest of the costs.</p>
        <div style={{marginTop: "12px", borderRadius: "14px", padding: "14px 16px", background: "#ecfeff", border: "1px solid #a5f3fc", display: "flex", flexWrap: "wrap", alignItems: "center", gap: "12px"}}>
          <p style={{margin: "0", flex: "1 1 320px", fontSize: "14px", lineHeight: "1.5", color: "#155e75"}}>The 🧭🤖 Project Manager Agent can estimate each partner’s monthly personnel rate from its country, organisation type and skills; the person-months come from 🗓️ Management and Implementation (table 3.1f). It fills only the rates you left empty, and every number stays editable.</p>
          <button type="button" onClick={v.estimate} disabled={v.estimateDisabled} style={{minHeight: "46px", padding: "0 20px", borderRadius: "12px", border: "none", background: "#0e7490", color: "#ffffff", font: "inherit", fontSize: "15px", fontWeight: "600", cursor: "pointer", opacity: v.estimateDisabled ? "0.7" : "1"}}>{v.estimateLabel}</button>
        </div>
        {v.estimateStatus && (<p role="status" style={{margin: "10px 0 0", fontSize: "14px", color: "#4b5563"}}>{v.estimateStatus}</p>)}
        <div style={{marginTop: "12px", display: "flex", flexDirection: "column", gap: "12px"}}>
          {v.rows.map((r) => (
            <div key={r.id} style={{border: "1px solid #e5e7eb", borderRadius: "14px", padding: "14px"}}>
              <p style={{margin: "0", fontSize: "16px", fontWeight: "600"}}>{r.name}{r.roleText && <span style={{fontWeight: "400", color: "#6b7280"}}> · {r.roleText}</span>}</p>
              <div style={{marginTop: "10px", display: "flex", flexWrap: "wrap", gap: "10px", alignItems: "flex-end"}}>
                <label style={{...label, flex: "1 1 150px"}}>PIC
                  <input type="text" value={r.pic} onChange={r.onPic} placeholder="9 digits" aria-label={`PIC of ${r.name}`} style={field} />
                </label>
                <label style={{...label, flex: "1 1 190px"}}>Legal entity type
                  <select value={r.type} onChange={r.onType} aria-label={`Legal entity type of ${r.name}`} style={field}>
                    <option value="HE">University / higher education</option>
                    <option value="RES">Research organisation</option>
                    <option value="PUB">Public body</option>
                    <option value="SME">SME</option>
                    <option value="COMP">Large company</option>
                    <option value="NGO">NGO / association</option>
                  </select>
                </label>
                <label style={{display: "flex", alignItems: "center", gap: "8px", minHeight: "40px", fontSize: "14px"}}>
                  <input type="checkbox" checked={r.sme} onChange={r.onSme} style={{width: "18px", height: "18px", accentColor: "#0b62e8"}} />SME
                </label>
                <label style={{display: "flex", alignItems: "center", gap: "8px", minHeight: "40px", fontSize: "14px"}}>
                  <input type="checkbox" checked={r.nonprofit} onChange={r.onNonprofit} style={{width: "18px", height: "18px", accentColor: "#0b62e8"}} />Non-profit
                </label>
                <p style={{margin: "0", minHeight: "40px", display: "flex", alignItems: "center", fontSize: "14px", color: "#4b5563"}}>Country: {r.country || "—"}</p>
              </div>
              {!r.crossed && (
                <div style={{marginTop: "10px", display: "flex", flexWrap: "wrap", gap: "10px", alignItems: "flex-end"}}>
                  <label style={{...label, flex: "1 1 170px"}}>Monthly personnel rate €
                    <input type="number" min="0" step="100" value={r.rateValue} onChange={r.onRate} aria-label={`Monthly personnel rate of ${r.name}`} style={field} />
                    <span style={{fontSize: "12px", fontWeight: "400", color: "#6b7280"}}>{r.pmText} → personnel {r.a1Fmt}</span>
                    {r.rateReason && (<span style={{fontSize: "12px", fontWeight: "400", color: "#0e7490"}}>🧭🤖 Estimate: {r.rateReason}</span>)}
                  </label>
                  <label style={{...label, flex: "1 1 170px"}}>Requested EU contribution (m) €
                    <input type="number" min="0" step="1000" value={r.requestedValue} onChange={r.onRequested} placeholder={r.lFmt} aria-label={`Requested EU contribution of ${r.name}`} style={field} />
                    <span style={{fontSize: "12px", fontWeight: "400", color: "#6b7280"}}>Total costs {r.hFmt} · own contribution {r.own_contributionFmt}</span>
                  </label>
                </div>
              )}
              <div style={{marginTop: "10px", display: "flex", flexWrap: "wrap", gap: "10px", alignItems: "flex-end"}}>
                <label style={{...label, flex: "1 1 170px"}}>Income generated by the action (o) €
                  <input type="number" min="0" step="1000" value={r.incomeValue} onChange={r.onIncome} aria-label={`Income generated by the action of ${r.name}`} style={field} />
                </label>
                <label style={{...label, flex: "1 1 170px"}}>Financial contributions (q) €
                  <input type="number" min="0" step="1000" value={r.contributionsValue} onChange={r.onContributions} aria-label={`Financial contributions of ${r.name}`} style={field} />
                </label>
                <label style={{...label, flex: "1 1 170px"}}>Own resources (r) €
                  <input type="number" min="0" step="1000" value={r.ownValue} onChange={r.onOwn} placeholder={r.rFmt} aria-label={`Own resources of ${r.name}`} style={field} />
                </label>
              </div>
            </div>
          ))}
        </div>

        <h2 style={h2}>3 – Budget for the proposal</h2>
        <p style={hint}>Amounts in euro for the whole project. E. Indirect costs are {v.indirect}% of the direct costs, without subcontracting and financial support to third parties. Associated partners receive no EU funding.</p>
        <div style={{marginTop: "12px", overflowX: "auto"}}>
          <table aria-label="Budget for the proposal" style={{borderCollapse: "collapse", minWidth: "1400px"}}>
            <thead>
              <tr>
                <th style={th}>No</th><th style={th}>Participant name</th><th style={th}>Country</th>
                <th style={th}>A. Personnel costs (a1)</th><th style={th}>B. Subcontracting costs (b)</th>
                <th style={th}>C.1 Travel and subsistence (c1)</th><th style={th}>C.2 Equipment (c2)</th><th style={th}>C.3 Other goods, works and services (c3)</th>
                <th style={th}>D. Other cost categories (dx)</th><th style={th}>E. Indirect costs (e)</th>
                <th style={th}>Total eligible costs (h)</th><th style={th}>Funding rate (U)</th>
                <th style={th}>Maximum EU contribution to eligible costs (l)</th><th style={th}>Requested EU contribution to eligible costs (m)</th>
                <th style={th}>Income generated by the action (o)</th><th style={th}>Financial contributions (q)</th><th style={th}>Own resources (r)</th>
                <th style={th}>Total estimated income (s)</th>
              </tr>
            </thead>
            <tbody>
              {v.rows.map((r) => {
                const cell = r.crossed ? crossed : td;
                return (
                  <tr key={r.id} data-testid={`budget-row-${r.id}`}>
                    <td style={{...td, textAlign: "center"}}>{r.noText}</td>
                    <td style={tdText}>{r.legal_name}{r.roleText && <span style={{color: "#6b7280"}}> · {r.roleText}</span>}</td>
                    <td style={tdText}>{r.country}</td>
                    <td style={cell}>{!r.crossed && r.a1Fmt}</td><td style={cell}>{!r.crossed && r.bFmt}</td>
                    <td style={cell}>{!r.crossed && r.c1Fmt}</td><td style={cell}>{!r.crossed && r.c2Fmt}</td><td style={cell}>{!r.crossed && r.c3Fmt}</td>
                    <td style={cell}>{!r.crossed && r.dFmt}</td><td style={cell}>{!r.crossed && r.eFmt}</td>
                    <td style={{...cell, fontWeight: "600"}}>{!r.crossed && r.hFmt}</td><td style={cell}>{r.uText}</td>
                    <td style={cell}>{!r.crossed && r.lFmt}</td><td style={{...cell, fontWeight: "600", color: "#0b56cc"}}>{!r.crossed && r.mFmt}</td>
                    <td style={td}>{r.oFmt}</td><td style={td}>{r.qFmt}</td><td style={td}>{r.rFmt}</td><td style={td}>{r.sFmt}</td>
                  </tr>
                );
              })}
              <tr data-testid="budget-total">
                <td style={{...total, textAlign: "center"}} colSpan={3}>Total</td>
                <td style={total}>{v.total.a1Fmt}</td><td style={total}>{v.total.bFmt}</td>
                <td style={total}>{v.total.c1Fmt}</td><td style={total}>{v.total.c2Fmt}</td><td style={total}>{v.total.c3Fmt}</td>
                <td style={total}>{v.total.dFmt}</td><td style={total}>{v.total.eFmt}</td><td style={total}>{v.total.hFmt}</td>
                <td style={total}></td><td style={total}>{v.total.lFmt}</td><td style={total}>{v.total.mFmt}</td>
                <td style={total}>{v.total.oFmt}</td><td style={total}>{v.total.qFmt}</td><td style={total}>{v.total.rFmt}</td><td style={total}>{v.total.sFmt}</td>
              </tr>
            </tbody>
          </table>
        </div>

        <div style={{marginTop: "16px", borderRadius: "16px", padding: "18px 20px", background: "#0b1f4d", color: "#ffffff", display: "flex", flexWrap: "wrap", gap: "24px", alignItems: "center", justifyContent: "space-between"}}>
          <div><p style={{margin: "0", fontSize: "13px", color: "#c7d4f5"}}>Total project costs</p><p data-testid="budget-total-costs" style={{margin: "4px 0 0", fontSize: "24px", fontWeight: "700"}}>{v.totalCostsFmt}</p></div>
          <div><p style={{margin: "0", fontSize: "13px", color: "#c7d4f5"}}>Requested EU contribution</p><p data-testid="budget-total-eu" style={{margin: "4px 0 0", fontSize: "24px", fontWeight: "700", color: "#fcd34d"}}>{v.totalEuFmt}</p></div>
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
        {v.warnings.length > 0 && (
          <ul aria-label="Budget checks" style={{margin: "12px 0 0", padding: "12px 16px 12px 32px", borderRadius: "12px", background: "#fffbeb", border: "1px solid #fde68a", fontSize: "14px", lineHeight: "1.55", color: "#92400e"}}>
            {v.warnings.map((w: string, i: number) => (<li key={i}>{w}</li>))}
          </ul>
        )}

        <h2 style={h2}>4 – D. Other cost categories</h2>
        <p style={hint}>Costs that fit no other category, per partner. They add to D. Other cost categories (dx) above.</p>
        <div style={{marginTop: "12px", overflowX: "auto"}}>
          <table aria-label="D. Other cost categories" style={{borderCollapse: "collapse", minWidth: "1300px"}}>
            <thead>
              <tr>
                <th style={th}>No</th><th style={th}>Participant name</th><th style={th}>Country</th>
                {v.otherCosts.map((c) => (<th key={c.key} style={th}>{c.label} ({c.key})</th>))}
              </tr>
            </thead>
            <tbody>
              {v.rows.map((r) => (
                <tr key={r.id}>
                  <td style={{...td, textAlign: "center"}}>{r.noText}</td>
                  <td style={tdText}>{r.legal_name}</td>
                  <td style={tdText}>{r.country}</td>
                  {r.others.map((c) => r.crossed ? (<td key={c.key} style={crossed}></td>) : (
                    <td key={c.key} style={td}><input type="number" min="0" step="1000" value={c.value} onChange={c.onChange} aria-label={`${c.label} of ${r.name}`} style={money} /></td>
                  ))}
                </tr>
              ))}
              <tr>
                <td style={{...total, textAlign: "center"}} colSpan={3}>Total</td>
                {v.totalOthers.map((t, i) => (<td key={i} style={total}>{t}</td>))}
              </tr>
            </tbody>
          </table>
        </div>

        <h2 style={h2}>5 – Budget justification</h2>
        <div style={{marginTop: "12px", display: "flex", flexWrap: "wrap", alignItems: "center", gap: "12px", borderRadius: "16px", padding: "16px", background: "#ecfeff", border: "1px solid #a5f3fc"}}>
          <div style={{flex: "1 1 360px", minWidth: "0"}}>
            <p style={{margin: "0", fontSize: "16px", fontWeight: "700"}}>🧭🤖 Project Manager Agent: why each cost is needed</p>
            <p style={{margin: "4px 0 0", fontSize: "13px", lineHeight: "1.5", color: "#164e63"}}>One justification per main cost item: each partner’s personnel, subcontracting, purchase and other costs, with the work packages they serve. The amounts come from the budget above; every text stays editable.</p>
          </div>
          <button type="button" onClick={v.draftJustification} disabled={v.draftDisabled} style={{minHeight: "46px", padding: "0 20px", borderRadius: "12px", border: "none", background: "#0e7490", color: "#ffffff", font: "inherit", fontSize: "15px", fontWeight: "600", cursor: "pointer", opacity: v.draftDisabled ? "0.7" : "1"}}>{v.draftLabel}</button>
        </div>
        {v.agentStatus && (<p role="status" style={{margin: "10px 0 0", fontSize: "14px", color: "#4b5563"}}>{v.agentStatus}</p>)}
        {!v.hasCosts && (<p style={hint}>No costs to justify yet. Add staff effort in 🗓️ Management and Implementation and a monthly personnel rate above.</p>)}
        {v.hasCosts && (
          <div style={{marginTop: "12px", overflowX: "auto"}}>
            <table aria-label="Budget justification" style={{borderCollapse: "collapse", width: "100%", minWidth: "900px"}}>
              <thead><tr><th style={th}>Participant</th><th style={th}>Cost item</th><th style={th}>Amount</th><th style={th}>Work packages</th><th style={th}>Justification</th></tr></thead>
              <tbody>
                {v.justification.map((j) => (
                  <tr key={j.key} data-testid={`justification-${j.key}`}>
                    <td style={{...tdText, width: "160px"}}>{j.name}</td>
                    <td style={{...tdText, width: "170px"}}>{j.label}</td>
                    <td style={{...td, width: "100px"}}>{j.amountFmt}</td>
                    <td style={{...tdText, width: "150px"}}>
                      <div style={{display: "flex", flexWrap: "wrap", gap: "4px"}}>
                        {j.wps.map((w) => (
                          <button key={w.code} type="button" aria-pressed={w.on} aria-label={w.label} onClick={w.toggle} style={{minHeight: "30px", padding: "0 8px", borderRadius: "8px", border: w.on ? "1.5px solid #0b62e8" : "1px solid #d1d5db", background: w.on ? "#dbe8f8" : "#ffffff", font: "inherit", fontSize: "12px", fontWeight: w.on ? "600" : "400", color: w.on ? "#0b56cc" : "#6b7280", cursor: "pointer"}}>{w.code}</button>
                        ))}
                      </div>
                    </td>
                    <td style={tdText}><textarea value={j.text} onChange={j.onText} aria-label={j.textLabel} placeholder="What the money pays for, why the work packages need it, and why the amount is reasonable." rows={3} style={{width: "100%", boxSizing: "border-box", border: "1px solid #d1d5db", borderRadius: "6px", padding: "6px 8px", font: "inherit", fontSize: "13px", resize: "vertical"}} /></td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </>)}
      <p style={{margin: "20px 0 0", fontSize: "13px", lineHeight: "1.5", color: "#6b7280"}}>Horizon Europe rates follow the general rules. Digital Europe and CEF figures here are examples; always use the rates in your call documents.</p>
    </>
  );
}
