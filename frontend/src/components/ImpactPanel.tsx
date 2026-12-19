"use client";

// 🌍 Impact: four editable cards filled by the Scientific Excellence Agent, checked by the Planner.

type Row = Record<string, string>;
export type ImpactPlan = { outcomes: Row[]; lead_users: Row[]; pathway: Row[]; dec: Row[] };

const CARDS: { key: keyof ImpactPlan; title: string; help: string; cols: [string, string][] }[] = [
  {
    key: "outcomes",
    title: "1. Expected Outcomes → our results",
    help: "Every Expected Outcome of the call, the project result that serves it, and how.",
    cols: [["outcome", "Expected Outcome"], ["result", "Our result"], ["how", "How it contributes"]],
  },
  {
    key: "lead_users",
    title: "2. Lead Users and target groups",
    help: "Who will use the results, and how they are involved during the project.",
    cols: [["group", "Lead User / group"], ["use", "How they use the results"], ["involvement", "Involvement"]],  // prettier-ignore
  },
  {
    key: "pathway",
    title: "3. Pathway to impact",
    help: "Outputs → outcomes (short/medium term) → impacts (long term), each with a measurable KPI.",  // prettier-ignore
    cols: [["stage", "Stage"], ["description", "What happens"], ["kpi", "KPI"], ["target", "Target"], ["year", "Year"]],  // prettier-ignore
  },
  {
    key: "dec",
    title: "4. Dissemination, Exploitation, Communication",
    help: "Measures with their audience, channel and KPI.",
    cols: [["type", "Type"], ["measure", "Measure"], ["audience", "Audience"], ["channel", "Channel"], ["kpi", "KPI"]],  // prettier-ignore
  },
];

const input: React.CSSProperties = {
  width: "100%",
  boxSizing: "border-box",
  border: "1px solid #d1d5db",
  borderRadius: "8px",
  padding: "6px 8px",
  font: "inherit",
  fontSize: "13px",
};

export default function ImpactPanel({
  plan,
  onChange,
  onGenerate,
  busy,
  status,
  tips,
}: {
  plan: ImpactPlan | null;
  onChange: (plan: ImpactPlan) => void;
  onGenerate: () => void;
  busy: boolean;
  status: string;
  tips: string[];
}) {
  const setCell = (card: keyof ImpactPlan, i: number, col: string, value: string) => {
    if (!plan) return;
    const rows = plan[card].map((r, j) => (j === i ? { ...r, [col]: value } : r));
    onChange({ ...plan, [card]: rows });
  };
  const removeRow = (card: keyof ImpactPlan, i: number) => {
    if (!plan) return;
    onChange({ ...plan, [card]: plan[card].filter((_, j) => j !== i) });
  };
  const addRow = (card: keyof ImpactPlan) => {
    const base = plan || { outcomes: [], lead_users: [], pathway: [], dec: [] };
    onChange({ ...base, [card]: [...base[card], {}] });
  };
  return (
    <div style={{ marginTop: "28px" }}>
      <div style={{ display: "flex", flexWrap: "wrap", alignItems: "center", gap: "14px", borderRadius: "18px", padding: "18px", background: "#f0fdf4", border: "1px solid #bbf7d0" }}>  {/* prettier-ignore */}
        <span aria-hidden="true" style={{ fontSize: "36px" }}>🌍</span>
        <div style={{ flex: "1 1 360px", minWidth: 0 }}>
          <h2 style={{ margin: 0, fontSize: "22px", fontWeight: 600, color: "#14532d" }}>Impact</h2>
          <p style={{ margin: "4px 0 0", fontSize: "14px", lineHeight: 1.55, color: "#166534" }}>
            The ⚛️🤖 Scientific Excellence Agent links the call’s Expected Outcomes to your results,
            names the Lead Users, builds the pathway to impact with measurable KPIs and plans
            dissemination, exploitation and communication. Edit anything; the Pager (part 5) and
            the Four Page Proposal (B2 Impact) are written from this plan.
          </p>
        </div>
        <button
          type="button"
          onClick={onGenerate}
          disabled={busy}
          style={{ minHeight: "46px", padding: "0 20px", borderRadius: "12px", border: "none", background: "#6d28d9", color: "#ffffff", font: "inherit", fontSize: "15px", fontWeight: 600, cursor: "pointer", opacity: busy ? 0.7 : 1 }}  // prettier-ignore
        >
          {busy ? "⚛️🤖 Working…" : plan ? "🌍 Generate the impact plan again" : "🌍 Generate impact plan"}
        </button>
      </div>
      {status && <p role="status" style={{ margin: "10px 0 0", fontSize: "14px", color: "#4b5563" }}>{status}</p>}  {/* prettier-ignore */}
      {tips.length > 0 && (
        <div style={{ marginTop: "14px", borderRadius: "14px", padding: "12px 16px", background: "#f6f7f9" }}>  {/* prettier-ignore */}
          <p style={{ margin: 0, fontSize: "15px", fontWeight: 600 }}>Planner’s checks 🗺️</p>
          <ul style={{ margin: "6px 0 0", paddingLeft: "20px", fontSize: "14px", lineHeight: 1.6 }}>
            {tips.map((t) => <li key={t}>{t}</li>)}
          </ul>
        </div>
      )}
      {CARDS.map((card) => (
        <section key={card.key} style={{ marginTop: "16px", border: "1px solid #e5e7eb", borderRadius: "16px", padding: "16px" }}>  {/* prettier-ignore */}
          <h3 style={{ margin: 0, fontSize: "17px", fontWeight: 600 }}>{card.title}</h3>
          <p style={{ margin: "2px 0 0", fontSize: "13px", color: "#6b7280" }}>{card.help}</p>
          <div style={{ overflowX: "auto", marginTop: "10px" }}>
            <table style={{ width: "100%", borderCollapse: "collapse", fontSize: "13px" }}>
              <thead>
                <tr>
                  {card.cols.map(([, label]) => (
                    <th key={label} style={{ textAlign: "left", padding: "4px 6px", color: "#374151" }}>{label}</th>  // prettier-ignore
                  ))}
                  <th aria-hidden="true" />
                </tr>
              </thead>
              <tbody>
                {(plan?.[card.key] || []).map((row, i) => (
                  <tr key={i}>
                    {card.cols.map(([col, label]) => (
                      <td key={col} style={{ padding: "3px 4px", verticalAlign: "top", minWidth: col === "year" ? "70px" : "120px" }}>  {/* prettier-ignore */}
                        <textarea
                          aria-label={`${card.title} row ${i + 1}: ${label}`}
                          rows={2}
                          value={row[col] || ""}
                          onChange={(e) => setCell(card.key, i, col, e.target.value)}
                          style={input}
                        />
                      </td>
                    ))}
                    <td style={{ padding: "3px 4px", verticalAlign: "top" }}>
                      <button
                        type="button"
                        onClick={() => removeRow(card.key, i)}
                        aria-label={`Remove ${card.title} row ${i + 1}`}
                        title="Remove this row"
                        style={{ minHeight: "34px", padding: "0 6px", background: "none", border: "none", font: "inherit", fontSize: "13px", color: "#b91c1c", cursor: "pointer", whiteSpace: "nowrap" }}  // prettier-ignore
                      >
                        🗑 Remove
                      </button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
          {!plan?.[card.key]?.length && (
            <p style={{ margin: "6px 0 0", fontSize: "13px", color: "#6b7280" }}>Nothing yet. Generate the impact plan or add a row.</p>  // prettier-ignore
          )}
          <button
            type="button"
            onClick={() => addRow(card.key)}
            style={{ marginTop: "8px", minHeight: "34px", padding: "0 12px", borderRadius: "10px", border: "1.5px dashed #16a34a", background: "#ffffff", color: "#15803d", font: "inherit", fontSize: "13px", fontWeight: 600, cursor: "pointer" }}  // prettier-ignore
          >
            + Add row
          </button>
        </section>
      ))}
    </div>
  );
}
