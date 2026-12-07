"use client";

// 🗓️ Management and Implementation in Part B section 3 (tickets 11 and 12): the work package
// descriptions (3.1b), deliverables (3.1c), milestones (3.1d), critical risks (3.1e), staff
// effort (3.1f), subcontracting (3.1g), purchase costs (3.1h), consortium capacity (3.2) and
// governance. Drafted by the Project Manager Agent, edited by the user.
// The list of work packages (3.1a) and the Gantt chart are the cards above.

import type { Workspace } from "@/lib/api";
import TABLES from "@/lib/section3-tables.json";
import { partnerLabel } from "@/lib/workspace";

type Description = { objectives: string; tasks: string; partner_roles: string };
export type Deliverable = { number: string; name: string; wp: string; lead: number | null; type: string; dissemination: string; due_month: number }; // prettier-ignore
export type Milestone = { number: string; name: string; wps: string[]; due_month: number; verification: string }; // prettier-ignore
export type Risk = { description: string; likelihood: string; severity: string; wps: string[]; mitigation: string }; // prettier-ignore
export type Subcontract = { partner: number | null; task: string; cost: number; justification: string }; // prettier-ignore
export type Purchase = { partner: number | null; category: string; cost: number; justification: string }; // prettier-ignore
export type WorkPlanData = {
  descriptions: Record<string, Description>;
  deliverables: Deliverable[];
  milestones: Milestone[];
  risks: Risk[];
  effort: Record<string, Record<string, number>>; // WP code -> partner number -> person-months
  subcontracting: Subcontract[];
  purchases: Purchase[];
  capacity: string;
  governance: string;
};

export const EMPTY_PLAN: WorkPlanData = { descriptions: {}, deliverables: [], milestones: [], risks: [], effort: {}, subcontracting: [], purchases: [], capacity: "", governance: "" }; // prettier-ignore

type TableKey = keyof typeof TABLES;
/** A table's heading from the names the backend also uses in a refused edit (C40). */
const heading = (key: TableKey) => TABLES[key].replace("(", key === "capacity" ? "(section " : "(table "); // prettier-ignore

/** A saved plan with every table present (older saves may lack some). */
export function fullPlan(
  plan: Partial<WorkPlanData> | null | undefined,
): WorkPlanData {
  return { ...EMPTY_PLAN, ...(plan || {}) };
}

/** The plan after removing work package number `n` (1-based): its rows go and the later work
 * packages move up one code (WP3 becomes WP2), as the cards above are numbered by position. */
export function withoutWp(plan: WorkPlanData, n: number): WorkPlanData {
  const num = (code: string) => Number(code.replace(/^WP/, "")) || 0;
  const recode = (code: string) =>
    num(code) > n ? `WP${num(code) - 1}` : code;
  const rekey = <T,>(byCode: Record<string, T>) =>
    Object.fromEntries(Object.entries(byCode).filter(([c]) => num(c) !== n).map(([c, v]) => [recode(c), v])); // prettier-ignore
  return {
    ...plan,
    descriptions: rekey(plan.descriptions),
    effort: rekey(plan.effort),
    deliverables: plan.deliverables.map((d) => ({
      ...d,
      wp: num(d.wp) === n ? "" : recode(d.wp),
    })),
    milestones: plan.milestones.map((m) => ({ ...m, wps: m.wps.filter((w) => num(w) !== n).map(recode) })), // prettier-ignore
    risks: plan.risks.map((r) => ({ ...r, wps: r.wps.filter((w) => num(w) !== n).map(recode) })), // prettier-ignore
  };
}

/** Person-months of one work package: the total of its staff effort (3.1f). */
export function wpPersonMonths(plan: WorkPlanData, code: string): number {
  return Object.values(plan.effort[code] || {}).reduce(
    (a, b) => a + (Number(b) || 0),
    0,
  );
}

const TYPES = ["R", "DEM", "DEC", "DATA", "DMP", "ETHICS", "SECURITY", "OTHER"];
const RATINGS = ["low", "medium", "high"];
const CATEGORIES = [
  { value: "travel", label: "Travel and subsistence" },
  { value: "equipment", label: "Equipment" },
  { value: "goods", label: "Other goods, works and services" },
];
const LEVELS = [
  { value: "PU", label: "PU (public)" },
  { value: "SEN", label: "SEN (sensitive)" },
];

const cell: React.CSSProperties = { padding: "5px 8px", borderBottom: "1px solid #eef0f3", textAlign: "left", verticalAlign: "top" }; // prettier-ignore
const box: React.CSSProperties = { marginTop: "16px", border: "1px solid #e5e7eb", borderRadius: "14px", padding: "14px", overflowX: "auto" }; // prettier-ignore
const input: React.CSSProperties = { width: "100%", boxSizing: "border-box", minHeight: "34px", border: "1px solid #d1d5db", borderRadius: "6px", padding: "4px 6px", font: "inherit", fontSize: "13px", background: "#ffffff" }; // prettier-ignore
const area: React.CSSProperties = {
  ...input,
  minHeight: "64px",
  fontSize: "14px",
  padding: "6px 8px",
};
const h3: React.CSSProperties = {
  margin: 0,
  fontSize: "16px",
  fontWeight: 600,
};
const hint: React.CSSProperties = {
  margin: "4px 0 0",
  fontSize: "13px",
  color: "#4b5563",
};
const addBtn: React.CSSProperties = { marginTop: "10px", minHeight: "38px", padding: "0 14px", borderRadius: "10px", border: "1.5px dashed #0b62e8", background: "#f5f9ff", font: "inherit", fontSize: "14px", fontWeight: 600, color: "#0b56cc", cursor: "pointer" }; // prettier-ignore
const removeBtn: React.CSSProperties = { minHeight: "34px", padding: "0 6px", background: "none", border: "none", font: "inherit", fontSize: "13px", color: "#b91c1c", cursor: "pointer" }; // prettier-ignore

/** A month typed in a cell, stored as a number (0 = not set yet). */
const month = (value: string) => Math.max(0, Math.round(Number(value) || 0));
/** Euro or person-months typed in a cell, stored as a number. */
const amount = (value: string) => Math.max(0, Number(value) || 0);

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
  const partners = ws.partners.map((p, i) => ({
    id: p.id,
    name: partnerLabel(ws.partners, i),
  }));

  const setDescription = (code: string, patch: Partial<Description>) => {
    const d = plan.descriptions[code] || {
      objectives: "",
      tasks: "",
      partner_roles: "",
    };
    onChange({
      ...plan,
      descriptions: { ...plan.descriptions, [code]: { ...d, ...patch } },
    });
  };
  const setDeliverable = (i: number, patch: Partial<Deliverable>) =>
    onChange({ ...plan, deliverables: plan.deliverables.map((x, j) => (j === i ? { ...x, ...patch } : x)) }); // prettier-ignore
  const setMilestone = (i: number, patch: Partial<Milestone>) =>
    onChange({ ...plan, milestones: plan.milestones.map((x, j) => (j === i ? { ...x, ...patch } : x)) }); // prettier-ignore
  type RowKey = "risks" | "subcontracting" | "purchases";
  const setRow = <K extends RowKey>(
    key: K,
    i: number,
    patch: Partial<WorkPlanData[K][number]>,
  ) =>
    onChange({
      ...plan,
      [key]: plan[key].map((x, j) => (j === i ? { ...x, ...patch } : x)),
    });
  const removeRow = (key: RowKey, i: number) => onChange({ ...plan, [key]: plan[key].filter((_, j) => j !== i) }); // prettier-ignore
  const partnerSelect = (
    label: string,
    value: number | null,
    set: (v: number | null) => void,
  ) => (
    <select
      aria-label={label}
      value={value ?? ""}
      onChange={(e) => set(e.target.value ? Number(e.target.value) : null)}
      style={input}
    >
      {" "}
      {/* prettier-ignore */}
      <option value="">choose a partner</option>
      {partners.map((p) => (
        <option key={p.id} value={p.id}>
          {p.name}
        </option>
      ))}
      {value !== null && !partners.some((p) => p.id === value) && (
        <option value={value}>removed partner</option>
      )}{" "}
      {/* prettier-ignore */}
    </select>
  );
  const setEffort = (code: string, partnerNum: number, value: string) => {
    const effort = {
      ...(plan.effort[code] || {}),
      [String(partnerNum)]: amount(value),
    };
    onChange({ ...plan, effort: { ...plan.effort, [code]: effort } });
  };
  /** The next free number after the highest one used ("D1.2" -> 3, "MS4" -> 5). */
  const next = (numbers: string[], pattern: RegExp) =>
    numbers.reduce(
      (m, n) => Math.max(m, Number(pattern.exec(n)?.[1] || 0)),
      0,
    ) + 1;
  const addDeliverable = () => {
    // a new row goes in the work package of the last deliverable (WP1 for the first one)
    const wp = plan.deliverables.at(-1)?.wp || codes[0] || "";
    const n = next(
      plan.deliverables.filter((d) => d.wp === wp).map((d) => d.number),
      /\.(\d+)$/,
    );
    const lead = ws.wps[codes.indexOf(wp)]?.lead ?? null;
    onChange({ ...plan, deliverables: [...plan.deliverables, { number: wp ? `D${wp.slice(2)}.${n}` : "", name: "", wp, lead, type: "R", dissemination: "PU", due_month: 0 }] }); // prettier-ignore
  };
  const addMilestone = () =>
    onChange({ ...plan, milestones: [...plan.milestones, { number: `MS${next(plan.milestones.map((m) => m.number), /^MS(\d+)$/)}`, name: "", wps: codes.slice(0, 1), due_month: 0, verification: "" }] }); // prettier-ignore

  return (
    <div style={{ marginTop: "24px" }}>
      <div
        style={{
          display: "flex",
          flexWrap: "wrap",
          alignItems: "center",
          gap: "12px",
          borderRadius: "16px",
          padding: "16px",
          background: "#ecfeff",
          border: "1px solid #a5f3fc",
        }}
      >
        {" "}
        {/* prettier-ignore */}
        <div style={{ flex: "1 1 360px", minWidth: 0 }}>
          <p style={{ margin: 0, fontSize: "16px", fontWeight: 700 }}>🧭🤖 Project Manager Agent: the full work plan</p>
          <p style={{ margin: "4px 0 0", fontSize: "13px", lineHeight: 1.5, color: "#164e63" }}>
            Objectives, deliverables and milestones per work package, critical risks, person-months
            per partner, subcontracting, purchase costs, consortium capacity and governance. Drafting replaces the work packages above; everything stays
            editable. The Pager (parts 6–8) and B3 Implementation are written from this plan.
          </p>
        </div>
        <button
          type="button"
          onClick={onGenerate}
          disabled={busy}
          style={{ minHeight: "46px", padding: "0 20px", borderRadius: "12px", border: "none", background: "#0e7490", color: "#ffffff", font: "inherit", fontSize: "15px", fontWeight: 600, cursor: "pointer", opacity: busy ? 0.7 : 1 }} // prettier-ignore
        >
          {busy
            ? "🧭🤖 Working…"
            : saved
              ? "🗓️ Draft the work plan again"
              : "🗓️ Draft work plan"}
        </button>
      </div>
      {status && (
        <p
          role="status"
          style={{ margin: "10px 0 0", fontSize: "14px", color: "#4b5563" }}
        >
          {status}
        </p>
      )}{" "}
      {/* prettier-ignore */}
      <section style={box} aria-label={TABLES.descriptions}>
        <h3 style={h3}>{heading("descriptions")}</h3>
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
      <section style={box} aria-label={TABLES.deliverables}>
        <h3 style={h3}>{heading("deliverables")}</h3>
        <table
          style={{
            marginTop: "8px",
            borderCollapse: "collapse",
            fontSize: "13px",
            width: "100%",
            minWidth: "820px",
          }}
        >
          {" "}
          {/* prettier-ignore */}
          <thead>
            <tr><th style={cell}>Number</th><th style={cell}>Name</th><th style={cell}>WP</th><th style={cell}>Lead</th><th style={cell}>Type</th><th style={cell}>Dissemination level</th><th style={cell}>Due month</th><th style={cell} /></tr>  {/* prettier-ignore */}
          </thead>
          <tbody>
            {plan.deliverables.map((x, i) => {
              const row = `Deliverable ${i + 1}`;
              return (
                <tr key={i}>
                  <td style={{ ...cell, width: "80px" }}>
                    <input
                      aria-label={`${row} number`}
                      value={x.number}
                      onChange={(e) =>
                        setDeliverable(i, { number: e.target.value })
                      }
                      style={input}
                    />
                  </td>{" "}
                  {/* prettier-ignore */}
                  <td style={cell}><input aria-label={`${row} name`} value={x.name} onChange={(e) => setDeliverable(i, { name: e.target.value })} style={input} /></td>{" "}
                  {/* prettier-ignore */}
                  <td style={{ ...cell, width: "90px" }}>
                    <select aria-label={`${row} work package`} value={x.wp} onChange={(e) => setDeliverable(i, { wp: e.target.value })} style={input}>  {/* prettier-ignore */}
                      <option value="">none</option>
                      {codes.map((c) => <option key={c} value={c}>{c}</option>)}
                    </select>
                  </td>
                  <td style={{ ...cell, width: "150px" }}>
                    <select
                      aria-label={`${row} lead`}
                      value={x.lead ?? ""}
                      onChange={(e) =>
                        setDeliverable(i, {
                          lead: e.target.value ? Number(e.target.value) : null,
                        })
                      }
                      style={input}
                    >
                      {" "}
                      {/* prettier-ignore */}
                      <option value="">no lead yet</option>
                      {partners.map((p) => (
                        <option key={p.id} value={p.id}>
                          {p.name}
                        </option>
                      ))}
                    </select>
                  </td>
                  <td style={{ ...cell, width: "110px" }}>
                    <select
                      aria-label={`${row} type`}
                      value={x.type}
                      onChange={(e) =>
                        setDeliverable(i, { type: e.target.value })
                      }
                      style={input}
                    >
                      {" "}
                      {/* prettier-ignore */}
                      {!TYPES.includes(x.type) && (
                        <option value={x.type}>{x.type || "choose"}</option>
                      )}
                      {TYPES.map((t) => (
                        <option key={t} value={t}>
                          {t}
                        </option>
                      ))}
                    </select>
                  </td>
                  <td style={{ ...cell, width: "140px" }}>
                    <select
                      aria-label={`${row} dissemination level`}
                      value={x.dissemination}
                      onChange={(e) =>
                        setDeliverable(i, { dissemination: e.target.value })
                      }
                      style={input}
                    >
                      {" "}
                      {/* prettier-ignore */}
                      {!LEVELS.some((l) => l.value === x.dissemination) && (
                        <option value={x.dissemination}>
                          {x.dissemination || "choose"}
                        </option>
                      )}{" "}
                      {/* prettier-ignore */}
                      {LEVELS.map((l) => (
                        <option key={l.value} value={l.value}>
                          {l.label}
                        </option>
                      ))}
                    </select>
                  </td>
                  <td style={{ ...cell, width: "80px" }}>
                    <input
                      type="number"
                      min={1}
                      max={ws.duration}
                      aria-label={`${row} due month`}
                      value={x.due_month || ""}
                      onChange={(e) =>
                        setDeliverable(i, { due_month: month(e.target.value) })
                      }
                      style={input}
                    />
                  </td>{" "}
                  {/* prettier-ignore */}
                  <td style={cell}><button type="button" aria-label={`Remove ${row}`} onClick={() => onChange({ ...plan, deliverables: plan.deliverables.filter((_, j) => j !== i) })} style={removeBtn}>Remove</button></td>{" "}
                  {/* prettier-ignore */}
                </tr>
              );
            })}
          </tbody>
        </table>
        <p style={hint}>
          Type: R report, DEM demonstrator, DEC websites and videos, DATA data
          sets, DMP data management plan. PU: fully public; SEN: only for the
          consortium and the Commission.
        </p>{" "}
        {/* prettier-ignore */}
        <button type="button" onClick={addDeliverable} style={addBtn}>+ Add deliverable</button>
      </section>
      <section style={box} aria-label={TABLES.milestones}>
        <h3 style={h3}>{heading("milestones")}</h3>
        <table
          style={{
            marginTop: "8px",
            borderCollapse: "collapse",
            fontSize: "13px",
            width: "100%",
            minWidth: "760px",
          }}
        >
          {" "}
          {/* prettier-ignore */}
          <thead>
            <tr><th style={cell}>Number</th><th style={cell}>Name</th><th style={cell}>Work packages</th><th style={cell}>Due month</th><th style={cell}>Means of verification</th><th style={cell} /></tr>  {/* prettier-ignore */}
          </thead>
          <tbody>
            {plan.milestones.map((x, i) => {
              const row = `Milestone ${i + 1}`;
              return (
                <tr key={i}>
                  <td style={{ ...cell, width: "80px" }}>
                    <input
                      aria-label={`${row} number`}
                      value={x.number}
                      onChange={(e) =>
                        setMilestone(i, { number: e.target.value })
                      }
                      style={input}
                    />
                  </td>{" "}
                  {/* prettier-ignore */}
                  <td style={cell}><input aria-label={`${row} name`} value={x.name} onChange={(e) => setMilestone(i, { name: e.target.value })} style={input} /></td>{" "}
                  {/* prettier-ignore */}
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
                  <td style={{ ...cell, width: "80px" }}>
                    <input
                      type="number"
                      min={1}
                      max={ws.duration}
                      aria-label={`${row} due month`}
                      value={x.due_month || ""}
                      onChange={(e) =>
                        setMilestone(i, { due_month: month(e.target.value) })
                      }
                      style={input}
                    />
                  </td>{" "}
                  {/* prettier-ignore */}
                  <td style={cell}><input aria-label={`${row} means of verification`} value={x.verification} onChange={(e) => setMilestone(i, { verification: e.target.value })} style={input} /></td>{" "}
                  {/* prettier-ignore */}
                  <td style={cell}><button type="button" aria-label={`Remove ${row}`} onClick={() => onChange({ ...plan, milestones: plan.milestones.filter((_, j) => j !== i) })} style={removeBtn}>Remove</button></td>{" "}
                  {/* prettier-ignore */}
                </tr>
              );
            })}
          </tbody>
        </table>
        <button type="button" onClick={addMilestone} style={addBtn}>
          + Add milestone
        </button>
      </section>
      <section style={box} aria-label={TABLES.risks}>
        <h3 style={h3}>{heading("risks")}</h3>
        <p style={hint}>
          Critical risks for implementation, how likely and how severe they are,
          the work packages involved and how you reduce them.
        </p>{" "}
        {/* prettier-ignore */}
        <table style={{ marginTop: "8px", borderCollapse: "collapse", fontSize: "13px", width: "100%", minWidth: "820px" }}>  {/* prettier-ignore */}
          <thead>
            <tr><th style={cell}>Description of risk</th><th style={cell}>Likelihood</th><th style={cell}>Severity</th><th style={cell}>Work packages</th><th style={cell}>Proposed risk-mitigation measures</th><th style={cell} /></tr>  {/* prettier-ignore */}
          </thead>
          <tbody>
            {plan.risks.map((x, i) => {
              const row = `Risk ${i + 1}`;
              const rating = (key: "likelihood" | "severity") => (
                <select aria-label={`${row} ${key}`} value={x[key]} onChange={(e) => setRow("risks", i, { [key]: e.target.value })} style={input}>  {/* prettier-ignore */}
                  {!RATINGS.includes(x[key]) && <option value={x[key]}>{x[key] || "choose"}</option>}
                  {RATINGS.map((r) => <option key={r} value={r}>{r}</option>)}
                </select>
              );
              return (
                <tr key={i}>
                  <td style={cell}><input aria-label={`${row} description`} value={x.description} onChange={(e) => setRow("risks", i, { description: e.target.value })} style={input} /></td>  {/* prettier-ignore */}
                  <td style={{ ...cell, width: "100px" }}>{rating("likelihood")}</td>
                  <td style={{ ...cell, width: "100px" }}>{rating("severity")}</td>
                  <td style={{ ...cell, width: "160px" }}>
                    <div style={{ display: "flex", flexWrap: "wrap", gap: "6px" }}>
                      {codes.map((c) => (
                        <label key={c} style={{ display: "inline-flex", alignItems: "center", gap: "3px" }}>
                          <input type="checkbox" aria-label={`${row} in ${c}`} checked={x.wps.includes(c)} onChange={(e) => setRow("risks", i, { wps: e.target.checked ? [...x.wps, c] : x.wps.filter((w) => w !== c) })} />  {/* prettier-ignore */}
                          {c}
                        </label>
                      ))}
                    </div>
                  </td>
                  <td style={cell}><input aria-label={`${row} mitigation`} value={x.mitigation} onChange={(e) => setRow("risks", i, { mitigation: e.target.value })} style={input} /></td>  {/* prettier-ignore */}
                  <td style={cell}><button type="button" aria-label={`Remove ${row}`} onClick={() => removeRow("risks", i)} style={removeBtn}>Remove</button></td>  {/* prettier-ignore */}
                </tr>
              );
            })}
          </tbody>
        </table>
        <button
          type="button"
          onClick={() =>
            onChange({
              ...plan,
              risks: [
                ...plan.risks,
                {
                  description: "",
                  likelihood: "medium",
                  severity: "medium",
                  wps: [],
                  mitigation: "",
                },
              ],
            })
          }
          style={addBtn}
        >
          + Add risk
        </button>{" "}
        {/* prettier-ignore */}
      </section>
      <section style={box} aria-label={TABLES.effort}>
        <h3 style={h3}>{heading("effort")}</h3>
        <p style={hint}>
          Person-months per partner in each work package. They feed the
          personnel costs of the budget.
        </p>{" "}
        {/* prettier-ignore */}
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
            <tr>
              <td style={{ ...cell, fontWeight: 700 }}>Total person-months</td>
              {codes.map((c) => <td key={c} style={{ ...cell, fontWeight: 700 }} data-testid={`effort-total-${c}`}>{wpPersonMonths(plan, c)}</td>)}  {/* prettier-ignore */}
              <td style={{ ...cell, fontWeight: 700 }} data-testid="effort-total">{codes.reduce((a, c) => a + wpPersonMonths(plan, c), 0)}</td>  {/* prettier-ignore */}
            </tr>
          </tbody>
        </table>
      </section>
      <section style={box} aria-label={TABLES.subcontracting}>
        <h3 style={h3}>{heading("subcontracting")}</h3>
        <p style={hint}>
          Only for tasks a partner does not do itself; core tasks of the project
          cannot be subcontracted. The costs go to the budget.
        </p>{" "}
        {/* prettier-ignore */}
        <table style={{ marginTop: "8px", borderCollapse: "collapse", fontSize: "13px", width: "100%", minWidth: "760px" }}>  {/* prettier-ignore */}
          <thead>
            <tr><th style={cell}>Partner</th><th style={cell}>Task</th><th style={cell}>Cost (€)</th><th style={cell}>Justification</th><th style={cell} /></tr>  {/* prettier-ignore */}
          </thead>
          <tbody>
            {plan.subcontracting.map((x, i) => {
              const row = `Subcontract ${i + 1}`;
              return (
                <tr key={i}>
                  <td style={{ ...cell, width: "170px" }}>{partnerSelect(`${row} partner`, x.partner, (v) => setRow("subcontracting", i, { partner: v }))}</td>  {/* prettier-ignore */}
                  <td style={cell}><input aria-label={`${row} task`} value={x.task} onChange={(e) => setRow("subcontracting", i, { task: e.target.value })} style={input} /></td>  {/* prettier-ignore */}
                  <td style={{ ...cell, width: "110px" }}><input type="number" min={0} aria-label={`${row} cost`} value={x.cost || ""} onChange={(e) => setRow("subcontracting", i, { cost: amount(e.target.value) })} style={input} /></td>  {/* prettier-ignore */}
                  <td style={cell}><input aria-label={`${row} justification`} value={x.justification} onChange={(e) => setRow("subcontracting", i, { justification: e.target.value })} style={input} /></td>  {/* prettier-ignore */}
                  <td style={cell}><button type="button" aria-label={`Remove ${row}`} onClick={() => removeRow("subcontracting", i)} style={removeBtn}>Remove</button></td>  {/* prettier-ignore */}
                </tr>
              );
            })}
          </tbody>
        </table>
        <button
          type="button"
          onClick={() =>
            onChange({
              ...plan,
              subcontracting: [
                ...plan.subcontracting,
                {
                  partner: partners[0]?.id ?? null,
                  task: "",
                  cost: 0,
                  justification: "",
                },
              ],
            })
          }
          style={addBtn}
        >
          + Add subcontract
        </button>{" "}
        {/* prettier-ignore */}
      </section>
      <section style={box} aria-label={TABLES.purchases}>
        <h3 style={h3}>{heading("purchases")}</h3>
        <p style={hint}>
          Travel and subsistence, equipment, and other goods, works and
          services. The form requires this table for each partner whose purchase
          costs are over 15% of its personnel costs; the Planner flags it. The
          costs go to the budget.
        </p>{" "}
        {/* prettier-ignore */}
        <table style={{ marginTop: "8px", borderCollapse: "collapse", fontSize: "13px", width: "100%", minWidth: "820px" }}>  {/* prettier-ignore */}
          <thead>
            <tr><th style={cell}>Partner</th><th style={cell}>Category</th><th style={cell}>Cost (€)</th><th style={cell}>Justification</th><th style={cell} /></tr>  {/* prettier-ignore */}
          </thead>
          <tbody>
            {plan.purchases.map((x, i) => {
              const row = `Purchase ${i + 1}`;
              return (
                <tr key={i}>
                  <td style={{ ...cell, width: "170px" }}>{partnerSelect(`${row} partner`, x.partner, (v) => setRow("purchases", i, { partner: v }))}</td>  {/* prettier-ignore */}
                  <td style={{ ...cell, width: "220px" }}>
                    <select aria-label={`${row} category`} value={x.category} onChange={(e) => setRow("purchases", i, { category: e.target.value })} style={input}>  {/* prettier-ignore */}
                      <option value="">choose</option>
                      {CATEGORIES.map((c) => <option key={c.value} value={c.value}>{c.label}</option>)}
                    </select>
                  </td>
                  <td style={{ ...cell, width: "110px" }}><input type="number" min={0} aria-label={`${row} cost`} value={x.cost || ""} onChange={(e) => setRow("purchases", i, { cost: amount(e.target.value) })} style={input} /></td>  {/* prettier-ignore */}
                  <td style={cell}><input aria-label={`${row} justification`} value={x.justification} onChange={(e) => setRow("purchases", i, { justification: e.target.value })} style={input} /></td>  {/* prettier-ignore */}
                  <td style={cell}><button type="button" aria-label={`Remove ${row}`} onClick={() => removeRow("purchases", i)} style={removeBtn}>Remove</button></td>  {/* prettier-ignore */}
                </tr>
              );
            })}
          </tbody>
        </table>
        <button
          type="button"
          onClick={() =>
            onChange({
              ...plan,
              purchases: [
                ...plan.purchases,
                {
                  partner: partners[0]?.id ?? null,
                  category: "travel",
                  cost: 0,
                  justification: "",
                },
              ],
            })
          }
          style={addBtn}
        >
          + Add purchase cost
        </button>{" "}
        {/* prettier-ignore */}
      </section>
      <section style={box} aria-label={TABLES.capacity}>
        <h3 style={h3}>{heading("capacity")}</h3>
        <p style={hint}>
          Why each partner is needed, what it brings and how the partners
          complement each other.
        </p>{" "}
        {/* prettier-ignore */}
        <textarea aria-label="Consortium capacity" rows={5} value={plan.capacity} onChange={(e) => onChange({ ...plan, capacity: e.target.value })} style={{ ...area, marginTop: "8px", minHeight: "110px" }} />{" "}
        {/* prettier-ignore */}
      </section>
      <section style={box}>
        <h3 style={h3}>Governance</h3>
        <textarea
          aria-label="Governance"
          rows={4}
          value={plan.governance}
          onChange={(e) => onChange({ ...plan, governance: e.target.value })}
          style={{ marginTop: "8px", width: "100%", boxSizing: "border-box", border: "1px solid #d1d5db", borderRadius: "10px", padding: "8px 10px", font: "inherit", fontSize: "14px" }} // prettier-ignore
        />
      </section>
    </div>
  );
}
