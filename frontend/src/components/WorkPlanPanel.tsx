"use client";

// 🗓️ Management and Implementation in Part B section 3 (ticket 11): the work package
// descriptions (3.1b), deliverables (3.1c) and milestones (3.1d), with the person-months
// table, risks and governance. Drafted by the Project Manager Agent, edited by the user.
// The list of work packages (3.1a) and the Gantt chart are the cards above.

import type { Workspace } from "@/lib/api";
import { partnerLabel } from "@/lib/workspace";

type Description = { objectives: string; tasks: string; partner_roles: string };
export type Deliverable = { number: string; name: string; wp: string; lead: number | null; type: string; dissemination: string; due_month: number };  // prettier-ignore
export type Milestone = { number: string; name: string; wps: string[]; due_month: number; verification: string };  // prettier-ignore
type Risk = { risk: string; likelihood: string; impact: string; work_package: string; mitigation: string };  // prettier-ignore
export type WorkPlanData = {
  descriptions: Record<string, Description>;
  deliverables: Deliverable[];
  milestones: Milestone[];
  effort: Record<string, Record<string, number>>; // WP code -> partner number -> person-months
  risks: Risk[];
  governance: string;
};

export const EMPTY_PLAN: WorkPlanData = { descriptions: {}, deliverables: [], milestones: [], effort: {}, risks: [], governance: "" };  // prettier-ignore

/** A saved plan with every table present (older saves may lack some). */
export function fullPlan(plan: Partial<WorkPlanData> | null | undefined): WorkPlanData {
  return { ...EMPTY_PLAN, ...(plan || {}) };
}

/** The plan after removing work package number `n` (1-based): its rows go and the later work
 * packages move up one code (WP3 becomes WP2), as the cards above are numbered by position. */
export function withoutWp(plan: WorkPlanData, n: number): WorkPlanData {
  const num = (code: string) => Number(code.replace(/^WP/, "")) || 0;
  const recode = (code: string) => (num(code) > n ? `WP${num(code) - 1}` : code);
  const rekey = <T,>(byCode: Record<string, T>) =>
    Object.fromEntries(Object.entries(byCode).filter(([c]) => num(c) !== n).map(([c, v]) => [recode(c), v]));  // prettier-ignore
  return {
    ...plan,
    descriptions: rekey(plan.descriptions),
    effort: rekey(plan.effort),
    deliverables: plan.deliverables.map((d) => ({ ...d, wp: num(d.wp) === n ? "" : recode(d.wp) })),
    milestones: plan.milestones.map((m) => ({ ...m, wps: m.wps.filter((w) => num(w) !== n).map(recode) })),  // prettier-ignore
  };
}

/** Person-months of one work package: the total of its staff effort (3.1f). */
export function wpPersonMonths(plan: WorkPlanData, code: string): number {
  return Object.values(plan.effort[code] || {}).reduce((a, b) => a + (Number(b) || 0), 0);
}

const TYPES = ["R", "DEM", "DEC", "DATA", "DMP", "ETHICS", "SECURITY", "OTHER"];
const LEVELS = [
  { value: "PU", label: "PU (public)" },
  { value: "SEN", label: "SEN (sensitive)" },
];

const cell: React.CSSProperties = { padding: "5px 8px", borderBottom: "1px solid #eef0f3", textAlign: "left", verticalAlign: "top" };  // prettier-ignore
const box: React.CSSProperties = { marginTop: "16px", border: "1px solid #e5e7eb", borderRadius: "14px", padding: "14px", overflowX: "auto" };  // prettier-ignore
const input: React.CSSProperties = { width: "100%", boxSizing: "border-box", minHeight: "34px", border: "1px solid #d1d5db", borderRadius: "6px", padding: "4px 6px", font: "inherit", fontSize: "13px", background: "#ffffff" };  // prettier-ignore
const area: React.CSSProperties = { ...input, minHeight: "64px", fontSize: "14px", padding: "6px 8px" };
const h3: React.CSSProperties = { margin: 0, fontSize: "16px", fontWeight: 600 };
const hint: React.CSSProperties = { margin: "4px 0 0", fontSize: "13px", color: "#4b5563" };
const addBtn: React.CSSProperties = { marginTop: "10px", minHeight: "38px", padding: "0 14px", borderRadius: "10px", border: "1.5px dashed #0b62e8", background: "#f5f9ff", font: "inherit", fontSize: "14px", fontWeight: 600, color: "#0b56cc", cursor: "pointer" };  // prettier-ignore
const removeBtn: React.CSSProperties = { minHeight: "34px", padding: "0 6px", background: "none", border: "none", font: "inherit", fontSize: "13px", color: "#b91c1c", cursor: "pointer" };  // prettier-ignore

/** A month typed in a cell, stored as a number (0 = not set yet). */
const month = (value: string) => Math.max(0, Math.round(Number(value) || 0));

export default function WorkPlanPanel({
  ws,
  plan: saved,
  onChange,
  onGenerate,
  busy,
  status,
}: {
  ws: Workspace;
  plan: WorkPlanData | null;
  onChange: (p: WorkPlanData) => void;
  onGenerate: () => void;
  busy: boolean;
  status: string;
  tips?: string[];
}) {
  const plan = fullPlan(saved);
  const codes = ws.wps.map((_, i) => `WP${i + 1}`);
  const partners = ws.partners.map((p, i) => ({ id: p.id, name: partnerLabel(ws.partners, i) }));

  const setDescription = (code: string, patch: Partial<Description>) => {
    const d = plan.descriptions[code] || { objectives: "", tasks: "", partner_roles: "" };
    onChange({ ...plan, descriptions: { ...plan.descriptions, [code]: { ...d, ...patch } } });
  };
  const setDeliverable = (i: number, patch: Partial<Deliverable>) =>
    onChange({ ...plan, deliverables: plan.deliverables.map((x, j) => (j === i ? { ...x, ...patch } : x)) });  // prettier-ignore
  const setMilestone = (i: number, patch: Partial<Milestone>) =>
    onChange({ ...plan, milestones: plan.milestones.map((x, j) => (j === i ? { ...x, ...patch } : x)) });  // prettier-ignore
  const setEffort = (code: string, partnerNum: number, value: string) => {
    const effort = { ...(plan.effort[code] || {}), [String(partnerNum)]: Math.max(0, Number(value) || 0) };  // prettier-ignore
    onChange({ ...plan, effort: { ...plan.effort, [code]: effort } });
  };
  /** The next free number after the highest one used ("D1.2" -> 3, "MS4" -> 5). */
  const next = (numbers: string[], pattern: RegExp) =>
    numbers.reduce((m, n) => Math.max(m, Number(pattern.exec(n)?.[1] || 0)), 0) + 1;
  const addDeliverable = () => {
    // a new row goes in the work package of the last deliverable (WP1 for the first one)
    const wp = plan.deliverables.at(-1)?.wp || codes[0] || "";
    const n = next(plan.deliverables.filter((d) => d.wp === wp).map((d) => d.number), /\.(\d+)$/);
    const lead = ws.wps[codes.indexOf(wp)]?.lead ?? null;
    onChange({ ...plan, deliverables: [...plan.deliverables, { number: wp ? `D${wp.slice(2)}.${n}` : "", name: "", wp, lead, type: "R", dissemination: "PU", due_month: 0 }] });  // prettier-ignore
  };
  const addMilestone = () =>
    onChange({ ...plan, milestones: [...plan.milestones, { number: `MS${next(plan.milestones.map((m) => m.number), /^MS(\d+)$/)}`, name: "", wps: codes.slice(0, 1), due_month: 0, verification: "" }] });  // prettier-ignore

  return (
    <div style={{ marginTop: "24px" }}>
      <div style={{ display: "flex", flexWrap: "wrap", alignItems: "center", gap: "12px", borderRadius: "16px", padding: "16px", background: "#ecfeff", border: "1px solid #a5f3fc" }}>  {/* prettier-ignore */}
        <div style={{ flex: "1 1 360px", minWidth: 0 }}>
          <p style={{ margin: 0, fontSize: "16px", fontWeight: 700 }}>🧭🤖 Project Manager Agent: the full work plan</p>
          <p style={{ margin: "4px 0 0", fontSize: "13px", lineHeight: 1.5, color: "#164e63" }}>
            Objectives, deliverables and milestones per work package, person-months per partner,
            risks and governance. Drafting replaces the work packages above; everything stays
            editable. The Pager (parts 6–8) and B3 Implementation are written from this plan.
          </p>
        </div>
        <button
          type="button"
          onClick={onGenerate}
          disabled={busy}
          style={{ minHeight: "46px", padding: "0 20px", borderRadius: "12px", border: "none", background: "#0e7490", color: "#ffffff", font: "inherit", fontSize: "15px", fontWeight: 600, cursor: "pointer", opacity: busy ? 0.7 : 1 }}  // prettier-ignore
        >
          {busy ? "🧭🤖 Working…" : saved ? "🗓️ Draft the work plan again" : "🗓️ Draft work plan"}
        </button>
      </div>
      {status && <p role="status" style={{ margin: "10px 0 0", fontSize: "14px", color: "#4b5563" }}>{status}</p>}  {/* prettier-ignore */}

      <section style={box} aria-label="Work package descriptions (3.1b)">
        <h3 style={h3}>Work package descriptions (table 3.1b)</h3>
        <p style={hint}>Objectives, the tasks of each work package and the role of each partner, as in the application form.</p>  {/* prettier-ignore */}
        {codes.map((code, i) => {
          const d = plan.descriptions[code] || { objectives: "", tasks: "", partner_roles: "" };
          return (
            <div key={code} style={{ marginTop: "12px" }}>
              <p style={{ margin: 0, fontSize: "14px", fontWeight: 600 }}>{code} · {ws.wps[i]?.name}</p>  {/* prettier-ignore */}
              <div style={{ display: "flex", flexWrap: "wrap", gap: "10px", marginTop: "6px" }}>
                {([["objectives", "Objectives"], ["tasks", "Description of work (tasks)"], ["partner_roles", "Role of partners"]] as const).map(([key, label]) => (  // prettier-ignore
                  <label key={key} style={{ flex: "1 1 240px", display: "flex", flexDirection: "column", gap: "4px", fontSize: "13px", fontWeight: 600, color: "#374151" }}>  {/* prettier-ignore */}
                    {label}
                    <textarea aria-label={`${code} ${label}`} value={d[key]} onChange={(e) => setDescription(code, { [key]: e.target.value })} style={area} />  {/* prettier-ignore */}
                  </label>
                ))}
              </div>
            </div>
          );
        })}
        {!codes.length && <p style={hint}>Add a work package above first.</p>}
      </section>

      <section style={box} aria-label="Deliverables (3.1c)">
        <h3 style={h3}>Deliverables (table 3.1c)</h3>
        <table style={{ marginTop: "8px", borderCollapse: "collapse", fontSize: "13px", width: "100%", minWidth: "820px" }}>  {/* prettier-ignore */}
          <thead>
            <tr><th style={cell}>Number</th><th style={cell}>Name</th><th style={cell}>WP</th><th style={cell}>Lead</th><th style={cell}>Type</th><th style={cell}>Dissemination level</th><th style={cell}>Due month</th><th style={cell} /></tr>  {/* prettier-ignore */}
          </thead>
          <tbody>
            {plan.deliverables.map((x, i) => {
              const row = `Deliverable ${i + 1}`;
              return (
                <tr key={i}>
                  <td style={{ ...cell, width: "80px" }}><input aria-label={`${row} number`} value={x.number} onChange={(e) => setDeliverable(i, { number: e.target.value })} style={input} /></td>  {/* prettier-ignore */}
                  <td style={cell}><input aria-label={`${row} name`} value={x.name} onChange={(e) => setDeliverable(i, { name: e.target.value })} style={input} /></td>  {/* prettier-ignore */}
                  <td style={{ ...cell, width: "90px" }}>
                    <select aria-label={`${row} work package`} value={x.wp} onChange={(e) => setDeliverable(i, { wp: e.target.value })} style={input}>  {/* prettier-ignore */}
                      <option value="">none</option>
                      {codes.map((c) => <option key={c} value={c}>{c}</option>)}
                    </select>
                  </td>
                  <td style={{ ...cell, width: "150px" }}>
                    <select aria-label={`${row} lead`} value={x.lead ?? ""} onChange={(e) => setDeliverable(i, { lead: e.target.value ? Number(e.target.value) : null })} style={input}>  {/* prettier-ignore */}
                      <option value="">no lead yet</option>
                      {partners.map((p) => <option key={p.id} value={p.id}>{p.name}</option>)}
                    </select>
                  </td>
                  <td style={{ ...cell, width: "110px" }}>
                    <select aria-label={`${row} type`} value={x.type} onChange={(e) => setDeliverable(i, { type: e.target.value })} style={input}>  {/* prettier-ignore */}
                      {!TYPES.includes(x.type) && <option value={x.type}>{x.type || "choose"}</option>}
                      {TYPES.map((t) => <option key={t} value={t}>{t}</option>)}
                    </select>
                  </td>
                  <td style={{ ...cell, width: "140px" }}>
                    <select aria-label={`${row} dissemination level`} value={x.dissemination} onChange={(e) => setDeliverable(i, { dissemination: e.target.value })} style={input}>  {/* prettier-ignore */}
                      {!LEVELS.some((l) => l.value === x.dissemination) && <option value={x.dissemination}>{x.dissemination || "choose"}</option>}  {/* prettier-ignore */}
                      {LEVELS.map((l) => <option key={l.value} value={l.value}>{l.label}</option>)}
                    </select>
                  </td>
                  <td style={{ ...cell, width: "80px" }}><input type="number" min={1} max={ws.duration} aria-label={`${row} due month`} value={x.due_month || ""} onChange={(e) => setDeliverable(i, { due_month: month(e.target.value) })} style={input} /></td>  {/* prettier-ignore */}
                  <td style={cell}><button type="button" aria-label={`Remove ${row}`} onClick={() => onChange({ ...plan, deliverables: plan.deliverables.filter((_, j) => j !== i) })} style={removeBtn}>Remove</button></td>  {/* prettier-ignore */}
                </tr>
              );
            })}
          </tbody>
        </table>
        <p style={hint}>Type: R report, DEM demonstrator, DEC websites and videos, DATA data sets, DMP data management plan. PU: fully public; SEN: only for the consortium and the Commission.</p>  {/* prettier-ignore */}
        <button type="button" onClick={addDeliverable} style={addBtn}>+ Add deliverable</button>
      </section>

      <section style={box} aria-label="Milestones (3.1d)">
        <h3 style={h3}>Milestones (table 3.1d)</h3>
        <table style={{ marginTop: "8px", borderCollapse: "collapse", fontSize: "13px", width: "100%", minWidth: "760px" }}>  {/* prettier-ignore */}
          <thead>
            <tr><th style={cell}>Number</th><th style={cell}>Name</th><th style={cell}>Work packages</th><th style={cell}>Due month</th><th style={cell}>Means of verification</th><th style={cell} /></tr>  {/* prettier-ignore */}
          </thead>
          <tbody>
            {plan.milestones.map((x, i) => {
              const row = `Milestone ${i + 1}`;
              return (
                <tr key={i}>
                  <td style={{ ...cell, width: "80px" }}><input aria-label={`${row} number`} value={x.number} onChange={(e) => setMilestone(i, { number: e.target.value })} style={input} /></td>  {/* prettier-ignore */}
                  <td style={cell}><input aria-label={`${row} name`} value={x.name} onChange={(e) => setMilestone(i, { name: e.target.value })} style={input} /></td>  {/* prettier-ignore */}
                  <td style={{ ...cell, width: "160px" }}>
                    <div style={{ display: "flex", flexWrap: "wrap", gap: "6px" }}>
                      {codes.map((c) => (
                        <label key={c} style={{ display: "inline-flex", alignItems: "center", gap: "3px" }}>
                          <input
                            type="checkbox"
                            aria-label={`${row} in ${c}`}
                            checked={x.wps.includes(c)}
                            onChange={(e) => setMilestone(i, { wps: e.target.checked ? [...x.wps, c] : x.wps.filter((w) => w !== c) })}  // prettier-ignore
                          />
                          {c}
                        </label>
                      ))}
                    </div>
                  </td>
                  <td style={{ ...cell, width: "80px" }}><input type="number" min={1} max={ws.duration} aria-label={`${row} due month`} value={x.due_month || ""} onChange={(e) => setMilestone(i, { due_month: month(e.target.value) })} style={input} /></td>  {/* prettier-ignore */}
                  <td style={cell}><input aria-label={`${row} means of verification`} value={x.verification} onChange={(e) => setMilestone(i, { verification: e.target.value })} style={input} /></td>  {/* prettier-ignore */}
                  <td style={cell}><button type="button" aria-label={`Remove ${row}`} onClick={() => onChange({ ...plan, milestones: plan.milestones.filter((_, j) => j !== i) })} style={removeBtn}>Remove</button></td>  {/* prettier-ignore */}
                </tr>
              );
            })}
          </tbody>
        </table>
        <button type="button" onClick={addMilestone} style={addBtn}>+ Add milestone</button>
      </section>

      <section style={box}>
        <h3 style={h3}>Effort: person-months per partner</h3>
        <table style={{ marginTop: "8px", borderCollapse: "collapse", fontSize: "13px" }}>
          <thead>
            <tr>
              <th style={cell}>Partner</th>
              {codes.map((c) => <th key={c} style={cell}>{c}</th>)}
              <th style={cell}>Total</th>
            </tr>
          </thead>
          <tbody>
            {ws.partners.map((p, pi) => {
              const values = codes.map((c) => plan.effort[c]?.[String(pi + 1)] || 0);
              return (
                <tr key={p.id}>
                  <td style={cell}>{partnerLabel(ws.partners, pi)}</td>
                  {codes.map((c, ci) => (
                    <td key={c} style={cell}>
                      <input
                        type="number"
                        min={0}
                        aria-label={`${partnerLabel(ws.partners, pi)} person-months in ${c}`}
                        value={values[ci]}
                        onChange={(e) => setEffort(c, pi + 1, e.target.value)}
                        style={{ width: "64px", border: "1px solid #d1d5db", borderRadius: "6px", padding: "4px", font: "inherit" }}  // prettier-ignore
                      />
                    </td>
                  ))}
                  <td style={{ ...cell, fontWeight: 700 }}>{values.reduce((a, b) => a + b, 0)}</td>
                </tr>
              );
            })}
          </tbody>
        </table>
      </section>
      {saved && (
        <section style={box}>
          <h3 style={h3}>Risks and mitigation</h3>
          <table style={{ marginTop: "8px", borderCollapse: "collapse", fontSize: "13px", width: "100%" }}>  {/* prettier-ignore */}
            <thead>
              <tr><th style={cell}>Risk</th><th style={cell}>Likelihood</th><th style={cell}>Impact</th><th style={cell}>WP</th><th style={cell}>Mitigation</th></tr>  {/* prettier-ignore */}
            </thead>
            <tbody>
              {plan.risks.map((r, i) => (
                <tr key={i}><td style={cell}>{r.risk}</td><td style={cell}>{r.likelihood}</td><td style={cell}>{r.impact}</td><td style={cell}>{r.work_package}</td><td style={cell}>{r.mitigation}</td></tr>  // prettier-ignore
              ))}
            </tbody>
          </table>
        </section>
      )}
      <section style={box}>
        <h3 style={h3}>Governance</h3>
        <textarea
          aria-label="Governance"
          rows={4}
          value={plan.governance}
          onChange={(e) => onChange({ ...plan, governance: e.target.value })}
          style={{ marginTop: "8px", width: "100%", boxSizing: "border-box", border: "1px solid #d1d5db", borderRadius: "10px", padding: "8px 10px", font: "inherit", fontSize: "14px" }}  // prettier-ignore
        />
      </section>
    </div>
  );
}
