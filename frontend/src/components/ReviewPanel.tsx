"use client";

// 🧑‍⚖️ Evaluator score card + the human review step (revise with editable feedback, accept,
// or for the Four Page: proceed / revise / terminate). Scores are kept per round.

import { useState } from "react";

export type Weakness = { criterion: string; part: string; owner: "sea" | "pm"; issue: string; fix: string };  // prettier-ignore
export type Evaluation = {
  round: number;
  excellence: number;
  impact: number;
  implementation: number;
  total: number;
  recommendation: "proceed" | "revise";
  outcomes: { outcome: string; status: "covered" | "partly" | "missing"; where: string }[];
  strengths: string[];
  weaknesses: Weakness[];
  summary: string;
};

const STATUS = {
  covered: { icon: "✓", color: "#15803d", bg: "#dcfce7" },
  partly: { icon: "!", color: "#b45309", bg: "#fef3c7" },
  missing: { icon: "✕", color: "#b91c1c", bg: "#fee2e2" },
};

function Score({ label, value }: { label: string; value: number }) {
  const ok = value >= 3;
  return (
    <div style={{ flex: "1 1 140px", borderRadius: "14px", padding: "12px 14px", background: ok ? "#f0fdf4" : "#fef2f2", border: `1px solid ${ok ? "#86efac" : "#fecaca"}` }}>  {/* prettier-ignore */}
      <p style={{ margin: 0, fontSize: "12px", fontWeight: 700, letterSpacing: "0.06em", textTransform: "uppercase", color: "#374151" }}>{label}</p>  {/* prettier-ignore */}
      <p style={{ margin: "4px 0 0", fontSize: "26px", fontWeight: 700, color: ok ? "#15803d" : "#b91c1c" }}>
        {value.toFixed(1)}
        <span style={{ fontSize: "14px", color: "#6b7280" }}> / 5</span>
      </p>
    </div>
  );
}

export default function ReviewPanel({
  evaluations,
  reviewing,
  options,
  canRevise,
  busy,
  onDecide,
}: {
  evaluations: Evaluation[];
  reviewing: boolean;
  options: string[];
  canRevise: boolean;
  busy: boolean;
  onDecide: (decision: string, weaknesses?: Weakness[]) => void;
}) {
  const ev = evaluations[evaluations.length - 1];
  const [edited, setEdited] = useState<Record<number, string>>({});
  if (!ev) return null;
  const weaknesses = ev.weaknesses.map((w, i) => ({ ...w, fix: edited[i] ?? w.fix }));
  const pass = ev.recommendation === "proceed";
  return (
    <section aria-label="Evaluator’s score" style={{ marginTop: "20px", border: "1.5px solid #c7d2fe", borderRadius: "18px", padding: "20px", background: "#f8faff" }}>  {/* prettier-ignore */}
      <div style={{ display: "flex", flexWrap: "wrap", alignItems: "baseline", justifyContent: "space-between", gap: "8px" }}>  {/* prettier-ignore */}
        <h2 style={{ margin: 0, fontSize: "19px", fontWeight: 600 }}>🧑‍⚖️ Evaluator’s score · round {ev.round}</h2>
        <span style={{ fontSize: "14px", fontWeight: 700, color: pass ? "#15803d" : "#b45309" }}>
          {ev.total.toFixed(1)} / 15 · {pass ? "above the thresholds" : "below the thresholds (3 per criterion, 10 overall)"}  {/* prettier-ignore */}
        </span>
      </div>
      {evaluations.length > 1 && (
        <p style={{ margin: "4px 0 0", fontSize: "13px", color: "#4b5563" }}>
          Progress: {evaluations.map((e) => `${e.total.toFixed(1)}/15`).join(" → ")}
        </p>
      )}
      <div style={{ marginTop: "12px", display: "flex", flexWrap: "wrap", gap: "10px" }}>
        <Score label="Excellence" value={ev.excellence} />
        <Score label="Impact" value={ev.impact} />
        <Score label="Implementation" value={ev.implementation} />
      </div>
      <p style={{ margin: "8px 0 0", fontSize: "12px", color: "#6b7280" }}>
        A simulated evaluation by an AI agent to guide your revisions, not a prediction of the real
        EU score. Check each point against the call text.
      </p>
      <p style={{ margin: "12px 0 0", fontSize: "14px", lineHeight: 1.6, color: "#1f2937" }}>{ev.summary}</p>
      <h3 style={{ margin: "14px 0 0", fontSize: "15px", fontWeight: 600 }}>The call’s Expected Outcomes</h3>
      <ul style={{ margin: "6px 0 0", padding: 0, listStyle: "none" }}>
        {ev.outcomes.map((o, i) => {
          const st = STATUS[o.status] || STATUS.partly;
          return (
            <li key={i} style={{ display: "flex", gap: "8px", padding: "4px 0", fontSize: "14px", lineHeight: 1.5 }}>  {/* prettier-ignore */}
              <span aria-label={o.status} style={{ flex: "none", width: "22px", height: "22px", borderRadius: "999px", background: st.bg, color: st.color, display: "inline-flex", alignItems: "center", justifyContent: "center", fontWeight: 700 }}>{st.icon}</span>  {/* prettier-ignore */}
              <span>
                {o.outcome} <span style={{ color: "#6b7280" }}>· {o.where}</span>
              </span>
            </li>
          );
        })}
      </ul>
      {ev.strengths.length > 0 && (
        <>
          <h3 style={{ margin: "14px 0 0", fontSize: "15px", fontWeight: 600 }}>Strengths</h3>
          <ul style={{ margin: "6px 0 0", paddingLeft: "20px", fontSize: "14px", lineHeight: 1.6 }}>
            {ev.strengths.map((s, i) => <li key={i}>{s}</li>)}
          </ul>
        </>
      )}
      <h3 style={{ margin: "14px 0 0", fontSize: "15px", fontWeight: 600 }}>
        Weaknesses {reviewing && canRevise ? "(you can edit the fix before revising)" : ""}
      </h3>
      <ul style={{ margin: "6px 0 0", padding: 0, listStyle: "none" }}>
        {weaknesses.map((w, i) => (
          <li key={i} style={{ marginTop: "8px", padding: "10px 12px", borderRadius: "12px", background: "#ffffff", border: "1px solid #e5e7eb" }}>  {/* prettier-ignore */}
            <p style={{ margin: 0, fontSize: "13px", fontWeight: 700, color: w.owner === "sea" ? "#6d28d9" : "#0e7490" }}>  {/* prettier-ignore */}
              {w.criterion} · {w.owner === "sea" ? "⚛️🤖 Scientific Excellence Agent" : "🧭🤖 Project Manager Agent"} · part “{w.part}”  {/* prettier-ignore */}
            </p>
            <p style={{ margin: "4px 0 0", fontSize: "14px", lineHeight: 1.5 }}>{w.issue}</p>
            {reviewing && canRevise ? (
              <label style={{ display: "block", marginTop: "6px", fontSize: "13px", fontWeight: 600, color: "#374151" }}>  {/* prettier-ignore */}
                Fix
                <textarea
                  rows={2}
                  value={w.fix}
                  onChange={(e) => setEdited({ ...edited, [i]: e.target.value })}
                  style={{ display: "block", width: "100%", boxSizing: "border-box", marginTop: "4px", border: "1px solid #d1d5db", borderRadius: "8px", padding: "6px 8px", font: "inherit", fontSize: "14px", fontWeight: 400 }}  // prettier-ignore
                />
              </label>
            ) : (
              <p style={{ margin: "4px 0 0", fontSize: "13px", color: "#4b5563" }}>Fix: {w.fix}</p>
            )}
          </li>
        ))}
      </ul>
      {reviewing && (
        <div style={{ marginTop: "16px", display: "flex", flexWrap: "wrap", gap: "10px", alignItems: "center" }}>  {/* prettier-ignore */}
          {options.includes("revise") && canRevise && (
            <button type="button" disabled={busy} onClick={() => onDecide("revise", weaknesses)} style={btn("#6d28d9", "#ffffff")}>  {/* prettier-ignore */}
              Revise with this feedback
            </button>
          )}
          {options.includes("accept") && (
            <button type="button" disabled={busy} onClick={() => onDecide("accept")} style={btn("#16a34a", "#ffffff")}>  {/* prettier-ignore */}
              Accept draft
            </button>
          )}
          {options.includes("proceed") && (
            <button type="button" disabled={busy} onClick={() => onDecide("proceed")} style={btn("#16a34a", "#ffffff")}>  {/* prettier-ignore */}
              Proceed: the partners are convinced
            </button>
          )}
          {options.includes("terminate") && (
            <button type="button" disabled={busy} onClick={() => onDecide("terminate")} style={btn("#ffffff", "#b91c1c", "#fecaca")}>  {/* prettier-ignore */}
              Terminate this proposal
            </button>
          )}
          <span style={{ fontSize: "13px", color: "#4b5563" }}>
            The Evaluator recommends: <strong>{pass ? "proceed" : "revise"}</strong>. You decide.
            {!canRevise ? " (3 revision rounds used.)" : ""}
          </span>
        </div>
      )}
    </section>
  );
}

function btn(bg: string, color: string, border?: string): React.CSSProperties {
  return {
    minHeight: "44px",
    padding: "0 18px",
    borderRadius: "12px",
    border: border ? `1px solid ${border}` : "none",
    background: bg,
    color,
    font: "inherit",
    fontSize: "15px",
    fontWeight: 600,
    cursor: "pointer",
  };
}
