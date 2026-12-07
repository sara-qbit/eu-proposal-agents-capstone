"use client";

// The calls saved on Search (user request, 2026-12-07): a list at the top of the results, each
// with Proceed (check it on Eligibility Criteria) and Remove.

import type { Call } from "@/lib/api";

const ROW = { display: "flex", flexWrap: "wrap", alignItems: "center", gap: "10px", padding: "10px 0", borderTop: "1px solid #e5e7eb" } as const;  // prettier-ignore
const PROCEED = { minHeight: "36px", padding: "0 14px", borderRadius: "10px", border: "none", background: "#111827", color: "#ffffff", font: "inherit", fontSize: "14px", fontWeight: 500, cursor: "pointer" } as const;  // prettier-ignore
const REMOVE = { minHeight: "36px", padding: "0 12px", borderRadius: "10px", border: "1px solid #e5e7eb", background: "#ffffff", font: "inherit", fontSize: "14px", color: "#374151", cursor: "pointer" } as const;  // prettier-ignore

type Props = {
  calls: Call[];
  note: string; // loading or error text, shown while there is no list
  onProceed: (id: string) => void;
  onRemove: (id: string) => void;
};

export default function SavedCalls({ calls, note, onProceed, onRemove }: Props) {
  return (
    <section aria-label="Saved calls" style={{ marginBottom: "24px", padding: "16px 18px", border: "1px solid #e5e7eb", borderRadius: "16px", background: "#f9fafb" }}>  {/* prettier-ignore */}
      <h2 style={{ margin: 0, fontSize: "18px", fontWeight: 600 }}>Saved calls ({calls.length})</h2>
      {calls.length === 0 && (
        <p style={{ margin: "6px 0 0", fontSize: "14px", color: "#6b7280" }}>
          {note || "No saved calls yet. Click Save on a call below to keep it here."}
        </p>
      )}
      <ul style={{ listStyle: "none", margin: "8px 0 0", padding: 0 }}>
        {calls.map((c) => (
          <li key={c.id} style={ROW}>
            <span style={{ flex: "1 1 320px", minWidth: 0 }}>
              <span style={{ display: "block", fontSize: "15px", fontWeight: 600 }}>{c.title}</span>
              <span style={{ fontSize: "13px", color: "#6b7280" }}>
                {[c.programme, c.action_type, c.deadline_text && `Deadline ${c.deadline_text}`].filter(Boolean).join(" · ")}  {/* prettier-ignore */}
              </span>
            </span>
            <button type="button" onClick={() => onProceed(c.id)} aria-label={`Proceed with ${c.title}`} style={PROCEED}>  {/* prettier-ignore */}
              Proceed
            </button>
            <button type="button" onClick={() => onRemove(c.id)} aria-label={`Remove ${c.title} from saved calls`} style={REMOVE}>  {/* prettier-ignore */}
              Remove
            </button>
          </li>
        ))}
      </ul>
    </section>
  );
}
