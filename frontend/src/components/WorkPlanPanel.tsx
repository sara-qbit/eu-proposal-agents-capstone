"use client";

// 🗓️ Management and Implementation additions: per-WP objectives, deliverables and milestones,
// the person-months table, risks and governance. Drafted by the Project Manager Agent.

import type { Workspace } from "@/lib/api";
import { partnerLabel } from "@/lib/workspace";

type Deliverable = { code: string; title: string; month: number; type: string };
type Milestone = { code: string; title: string; month: number; verification: string };
type WpDetail = { objectives: string[]; deliverables: Deliverable[]; milestones: Milestone[]; effort: Record<string, number> };  // prettier-ignore
type Risk = { risk: string; likelihood: string; impact: string; work_package: string; mitigation: string };  // prettier-ignore
export type WorkPlanData = { details: Record<string, WpDetail>; risks: Risk[]; governance: string };

const cell: React.CSSProperties = { padding: "5px 8px", borderBottom: "1px solid #eef0f3", textAlign: "left", verticalAlign: "top" };  // prettier-ignore

export default function WorkPlanPanel({
  ws,
  plan,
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
  const codes = ws.wps.map((_, i) => `WP${i + 1}`);
  const setEffort = (code: string, partnerNum: number, value: string) => {
    if (!plan) return;
    const d = plan.details[code] || { objectives: [], deliverables: [], milestones: [], effort: {} };
    const effort = { ...d.effort, [String(partnerNum)]: Math.max(0, Number(value) || 0) };
    onChange({ ...plan, details: { ...plan.details, [code]: { ...d, effort } } });
  };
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
          {busy ? "🧭🤖 Working…" : plan ? "🗓️ Draft the work plan again" : "🗓️ Draft work plan"}
        </button>
      </div>
      {status && <p role="status" style={{ margin: "10px 0 0", fontSize: "14px", color: "#4b5563" }}>{status}</p>}  {/* prettier-ignore */}
      {plan && (
        <>
          {codes.map((code, i) => {
            const d = plan.details[code];
            if (!d) return null;
            return (
              <section key={code} style={{ marginTop: "14px", border: "1px solid #e5e7eb", borderRadius: "14px", padding: "14px" }}>  {/* prettier-ignore */}
                <h3 style={{ margin: 0, fontSize: "16px", fontWeight: 600 }}>{code} · {ws.wps[i]?.name}</h3>  {/* prettier-ignore */}
                {d.objectives.length > 0 && (
                  <ul style={{ margin: "6px 0 0", paddingLeft: "20px", fontSize: "14px", lineHeight: 1.55 }}>  {/* prettier-ignore */}
                    {d.objectives.map((o) => <li key={o}>{o}</li>)}
                  </ul>
                )}
                <div style={{ display: "flex", flexWrap: "wrap", gap: "14px", marginTop: "8px" }}>
                  <table style={{ flex: "1 1 320px", borderCollapse: "collapse", fontSize: "13px" }}>
                    <caption style={{ textAlign: "left", fontWeight: 600, padding: "4px 0" }}>Deliverables</caption>  {/* prettier-ignore */}
                    <tbody>
                      {d.deliverables.map((x) => (
                        <tr key={x.code}><td style={cell}>{x.code}</td><td style={cell}>{x.title}</td><td style={cell}>M{x.month}</td><td style={cell}>{x.type}</td></tr>  // prettier-ignore
                      ))}
                    </tbody>
                  </table>
                  <table style={{ flex: "1 1 320px", borderCollapse: "collapse", fontSize: "13px" }}>
                    <caption style={{ textAlign: "left", fontWeight: 600, padding: "4px 0" }}>Milestones</caption>  {/* prettier-ignore */}
                    <tbody>
                      {d.milestones.map((x) => (
                        <tr key={x.code}><td style={cell}>{x.code}</td><td style={cell}>{x.title}</td><td style={cell}>M{x.month}</td><td style={cell}>{x.verification}</td></tr>  // prettier-ignore
                      ))}
                    </tbody>
                  </table>
                </div>
              </section>
            );
          })}
          <section style={{ marginTop: "16px", border: "1px solid #e5e7eb", borderRadius: "14px", padding: "14px", overflowX: "auto" }}>  {/* prettier-ignore */}
            <h3 style={{ margin: 0, fontSize: "16px", fontWeight: 600 }}>Effort: person-months per partner</h3>  {/* prettier-ignore */}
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
                  const values = codes.map((c) => plan.details[c]?.effort?.[String(pi + 1)] || 0);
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
          <section style={{ marginTop: "16px", border: "1px solid #e5e7eb", borderRadius: "14px", padding: "14px", overflowX: "auto" }}>  {/* prettier-ignore */}
            <h3 style={{ margin: 0, fontSize: "16px", fontWeight: 600 }}>Risks and mitigation</h3>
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
          <section style={{ marginTop: "16px", border: "1px solid #e5e7eb", borderRadius: "14px", padding: "14px" }}>  {/* prettier-ignore */}
            <h3 style={{ margin: 0, fontSize: "16px", fontWeight: 600 }}>Governance</h3>
            <textarea
              aria-label="Governance"
              rows={4}
              value={plan.governance}
              onChange={(e) => onChange({ ...plan, governance: e.target.value })}
              style={{ marginTop: "8px", width: "100%", boxSizing: "border-box", border: "1px solid #d1d5db", borderRadius: "10px", padding: "8px 10px", font: "inherit", fontSize: "14px" }}  // prettier-ignore
            />
          </section>
        </>
      )}
    </div>
  );
}
