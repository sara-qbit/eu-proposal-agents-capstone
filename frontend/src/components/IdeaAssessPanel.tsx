"use client";

// ⚛️🤖 "What idea do you have?" (v1.5): the Scientific Excellence Agent checks the consortium's own
// idea against the selected call: does it exist, which Expected Outcomes and Scope items it covers,
// how to extend it, European added value, regulations, the five key questions, an improved idea.

import { useState } from "react";

type Coverage = { item: string; status: string; how: string };
export type ImprovedIdea = {
  title: string;
  summary: string;
  builds_on: string;
  beyond: string;
  excellence: string;
  publications: string[];
  citations: string[];
};
export type IdeaAssessment = {
  restated: string;
  exists: string;
  similar_work: { title: string; source: string; year: string; overlap: string; difference: string }[];  // prettier-ignore
  outcome_coverage: Coverage[];
  scope_coverage: Coverage[];
  extensions: string[];
  european_added_value: string;
  regulations: { name: string; implication: string }[];
  key_answers: { key: string; answer: string }[];
  improved_idea: ImprovedIdea;
};

const MARK: Record<string, { icon: string; color: string; bg: string; label: string }> = {
  covered: { icon: "✓", color: "#15803d", bg: "#dcfce7", label: "covered" },
  partly: { icon: "!", color: "#b45309", bg: "#fef3c7", label: "partly covered" },
  missing: { icon: "✕", color: "#b91c1c", bg: "#fee2e2", label: "missing" },
};
const EXISTS: Record<string, string> = {
  new: "🟢 New: we found no work that already does this.",
  partly: "🟡 Partly exists: close work exists; the difference must be clear.",
  exists: "🔴 Already exists: change the idea or go clearly beyond it.",
};
const KQ_LABEL: Record<string, string> = {
  why: "Why is this project needed?",
  eu: "Why at EU level?",
  avail: "Is the solution already available?",
  now: "Why now?",
  you: "Why this consortium?",
};

const h3: React.CSSProperties = { margin: "16px 0 6px", fontSize: "15px", fontWeight: 600 };
const p: React.CSSProperties = { margin: "4px 0 0", fontSize: "14px", lineHeight: 1.6, color: "#1f2937" };  // prettier-ignore

function CoverageList({ title, rows, prefix }: { title: string; rows: Coverage[]; prefix: string }) {
  if (!rows.length) return null;
  return (
    <>
      <h3 style={h3}>{title}</h3>
      <ul style={{ margin: 0, padding: 0, listStyle: "none" }}>
        {rows.map((r, i) => {
          const m = MARK[r.status] || MARK.partly;
          return (
            <li key={i} style={{ display: "flex", gap: "8px", padding: "5px 0", fontSize: "14px", lineHeight: 1.5 }}>  {/* prettier-ignore */}
              <span aria-label={m.label} style={{ flex: "none", width: "22px", height: "22px", borderRadius: "999px", background: m.bg, color: m.color, display: "inline-flex", alignItems: "center", justifyContent: "center", fontWeight: 700 }}>{m.icon}</span>  {/* prettier-ignore */}
              <span>
                <strong>{prefix}{i + 1}</strong> {r.item}
                {r.how && <span style={{ display: "block", color: "#4b5563" }}>{r.how}</span>}
              </span>
            </li>
          );
        })}
      </ul>
    </>
  );
}

export default function IdeaAssessPanel({
  assessment,
  busy,
  status,
  onAssess,
  onUse,
}: {
  assessment?: IdeaAssessment;
  busy: boolean;
  status: string;
  onAssess: (idea: string) => void;
  onUse: (idea: ImprovedIdea) => void;
}) {
  const [draft, setDraft] = useState("");
  const a = assessment;
  return (
    <section aria-label="Assess your idea" style={{ marginTop: "24px", border: "1.5px solid #ddd6fe", borderRadius: "18px", padding: "20px", background: "#faf5ff" }}>  {/* prettier-ignore */}
      <h2 style={{ margin: 0, fontSize: "19px", fontWeight: 600 }}>⚛️🤖 What idea do you have?</h2>
      <p style={{ ...p, color: "#4b5563" }}>
        Describe your idea in a few sentences. I check whether it already exists (papers and EU
        projects), how it covers the call’s Expected Outcomes and Scope, how to extend it to meet
        them and European expectations, which regulations apply, and I answer the five key
        questions for it.
      </p>
      <label style={{ display: "block", marginTop: "10px", fontSize: "14px", fontWeight: 600, color: "#374151" }}>  {/* prettier-ignore */}
        Your idea
        <textarea
          rows={4}
          value={draft}
          onChange={(e) => setDraft(e.target.value)}
          placeholder="e.g. An explainable AI model that warns ICU teams of sepsis 6 hours earlier, trained across hospitals without sharing patient data."  // prettier-ignore
          style={{ display: "block", width: "100%", boxSizing: "border-box", marginTop: "4px", border: "1px solid #d1d5db", borderRadius: "10px", padding: "8px 10px", font: "inherit", fontSize: "15px", fontWeight: 400 }}  // prettier-ignore
        />
      </label>
      <div style={{ marginTop: "10px", display: "flex", flexWrap: "wrap", gap: "10px", alignItems: "center" }}>  {/* prettier-ignore */}
        <button
          type="button"
          disabled={busy || !draft.trim()}
          onClick={() => onAssess(draft.trim())}
          style={{ minHeight: "44px", padding: "0 18px", borderRadius: "12px", border: "none", background: "#6d28d9", color: "#ffffff", font: "inherit", fontSize: "15px", fontWeight: 600, cursor: "pointer", opacity: busy || !draft.trim() ? 0.6 : 1 }}  // prettier-ignore
        >
          Assess my idea
        </button>
        {status && <span role="status" style={{ fontSize: "14px", color: "#4b5563" }}>{status}</span>}
      </div>

      {a && (
        <div style={{ marginTop: "18px", borderTop: "1px solid #e9d5ff", paddingTop: "8px" }}>
          <h3 style={h3}>Your idea, as I understand it</h3>
          <p style={p}>{a.restated}</p>
          <p style={{ ...p, fontWeight: 600 }}>{EXISTS[a.exists] || a.exists}</p>
          {a.similar_work.length > 0 && (
            <>
              <h3 style={h3}>Closest existing work</h3>
              <ul style={{ margin: 0, paddingLeft: "20px", fontSize: "14px", lineHeight: 1.6 }}>
                {a.similar_work.map((w, i) => (
                  <li key={i}>
                    <strong>{w.title}</strong> ({w.source}{w.year ? `, ${w.year}` : ""}): {w.overlap}{" "}
                    <em>Difference: {w.difference}</em>
                  </li>
                ))}
              </ul>
            </>
          )}
          <CoverageList title="The call’s Expected Outcomes" rows={a.outcome_coverage} prefix="EO" />
          <CoverageList title="The call’s Scope" rows={a.scope_coverage} prefix="S" />
          {a.extensions.length > 0 && (
            <>
              <h3 style={h3}>How to extend and improve it</h3>
              <ul style={{ margin: 0, paddingLeft: "20px", fontSize: "14px", lineHeight: 1.6 }}>
                {a.extensions.map((x, i) => <li key={i}>{x}</li>)}
              </ul>
            </>
          )}
          <h3 style={h3}>European added value</h3>
          <p style={p}>{a.european_added_value}</p>
          {a.regulations.length > 0 && (
            <>
              <h3 style={h3}>Regulations to respect</h3>
              <ul style={{ margin: 0, paddingLeft: "20px", fontSize: "14px", lineHeight: 1.6 }}>
                {a.regulations.map((r, i) => <li key={i}><strong>{r.name}</strong>: {r.implication}</li>)}  {/* prettier-ignore */}
              </ul>
            </>
          )}
          <h3 style={h3}>The five key questions (also filled in below)</h3>
          {a.key_answers.map((k) => (
            <p key={k.key} style={p}><strong>{KQ_LABEL[k.key] || k.key}</strong> {k.answer}</p>
          ))}
          <div style={{ marginTop: "16px", border: "1.5px solid #c4b5fd", borderRadius: "14px", padding: "14px", background: "#ffffff" }}>  {/* prettier-ignore */}
            <p style={{ margin: 0, fontSize: "12px", fontWeight: 700, letterSpacing: "0.06em", textTransform: "uppercase", color: "#6d28d9" }}>Improved idea</p>  {/* prettier-ignore */}
            <p style={{ margin: "4px 0 0", fontSize: "17px", fontWeight: 600 }}>{a.improved_idea.title}</p>
            <p style={p}>{a.improved_idea.summary}</p>
            {a.improved_idea.beyond && <p style={p}><strong>Beyond the state of the art:</strong> {a.improved_idea.beyond}</p>}  {/* prettier-ignore */}
            <button
              type="button"
              disabled={busy}
              onClick={() => onUse(a.improved_idea)}
              style={{ marginTop: "10px", minHeight: "44px", padding: "0 18px", borderRadius: "12px", border: "none", background: "#16a34a", color: "#ffffff", font: "inherit", fontSize: "15px", fontWeight: 600, cursor: "pointer" }}  // prettier-ignore
            >
              Use this idea
            </button>
          </div>
        </div>
      )}
    </section>
  );
}
