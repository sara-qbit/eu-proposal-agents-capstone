"use client";

// Human-in-the-loop: the agent paused before fetching arXiv full texts and asks for consent.

import { useState } from "react";
import type { ConsentRequest } from "@/lib/actions";

export default function ConsentDialog({
  request,
  onDecide,
}: {
  request: ConsentRequest;
  onDecide: (value: { action: "approve" | "skip"; ids?: string[] }) => void;
}) {
  const [ticked, setTicked] = useState<Record<string, boolean>>(
    Object.fromEntries(request.papers.map((p) => [p.id, true])),
  );
  const chosen = request.papers.filter((p) => ticked[p.id]).map((p) => p.id);
  const cached = request.papers.filter((p) => p.cached).length;
  return (
    <div
      role="dialog"
      aria-modal="true"
      aria-labelledby="consent-title"
      style={{
        position: "fixed",
        inset: 0,
        zIndex: 50,
        background: "rgba(17,24,39,0.45)",
        display: "flex",
        alignItems: "center",
        justifyContent: "center",
        padding: "16px",
      }}
    >
      <div
        style={{
          maxWidth: "560px",
          width: "100%",
          background: "#ffffff",
          borderRadius: "18px",
          padding: "22px",
          boxShadow: "0 20px 50px rgba(17,24,39,0.25)",
        }}
      >
        <h2 id="consent-title" style={{ margin: 0, fontSize: "19px", fontWeight: 600 }}>
          📄 The agent wants to read {request.papers.length} arXiv full texts
        </h2>
        <p style={{ margin: "8px 0 0", fontSize: "14px", lineHeight: 1.55, color: "#374151" }}>
          {cached} already cached (free) · about {request.seconds} s to fetch (arXiv allows one
          request every 3 seconds) · about {request.tokens.toLocaleString("en-US")} tokens ≈ $
          {request.cost_usd.toFixed(4)} with {request.model}.
        </p>
        <ul style={{ margin: "12px 0 0", padding: 0, listStyle: "none", maxHeight: "240px", overflowY: "auto" }}>
          {request.papers.map((p) => (
            <li key={p.id} style={{ padding: "4px 0" }}>
              <label style={{ display: "flex", gap: "8px", fontSize: "14px", alignItems: "flex-start" }}>
                <input
                  type="checkbox"
                  checked={!!ticked[p.id]}
                  onChange={(e) => setTicked({ ...ticked, [p.id]: e.target.checked })}
                />
                <span>
                  {p.title} <span style={{ color: "#6b7280" }}>({p.id}{p.cached ? ", cached" : ""})</span>
                </span>
              </label>
            </li>
          ))}
        </ul>
        <div style={{ marginTop: "16px", display: "flex", flexWrap: "wrap", gap: "10px" }}>
          <button
            type="button"
            onClick={() => onDecide({ action: "approve", ids: chosen })}
            disabled={!chosen.length}
            style={{
              minHeight: "42px",
              padding: "0 16px",
              borderRadius: "12px",
              border: "none",
              background: "#6d28d9",
              color: "#ffffff",
              font: "inherit",
              fontWeight: 600,
              cursor: "pointer",
            }}
          >
            Approve {chosen.length === request.papers.length ? "all" : `${chosen.length} ticked`}
          </button>
          <button
            type="button"
            onClick={() => onDecide({ action: "skip" })}
            style={{
              minHeight: "42px",
              padding: "0 16px",
              borderRadius: "12px",
              border: "1px solid #e5e7eb",
              background: "#ffffff",
              font: "inherit",
              cursor: "pointer",
            }}
          >
            Skip: use abstracts only
          </button>
        </div>
      </div>
    </div>
  );
}
