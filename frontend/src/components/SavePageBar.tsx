"use client";

// A Save button at the bottom of Search, Planning & Preparation, Pager-Proposal and Four Page
// Proposal (user request, 2026-12-07). Autosave stays on; Save sends every pending edit at once
// and confirms. A save that fails keeps its own error message with Retry (autosave toast).

import { useState } from "react";
import { useWorkspace } from "@/lib/workspace";

const BUTTON = { minHeight: "44px", padding: "0 28px", borderRadius: "12px", border: "none", background: "#0b62e8", color: "#ffffff", font: "inherit", fontSize: "16px", fontWeight: 700, cursor: "pointer" } as const;  // prettier-ignore

export default function SavePageBar() {
  const { saveAll, readOnly } = useWorkspace();
  const [state, setState] = useState<"idle" | "saving" | "saved" | "failed">("idle");
  if (readOnly) return null; // a viewer changes nothing

  const save = async () => {
    setState("saving");
    setState((await saveAll()) ? "saved" : "failed");
  };

  return (
    <div style={{ maxWidth: "1120px", width: "100%", margin: "0 auto", padding: "8px 32px 48px", boxSizing: "border-box", display: "flex", flexWrap: "wrap", alignItems: "center", gap: "14px" }}>  {/* prettier-ignore */}
      <button type="button" onClick={save} disabled={state === "saving"} style={BUTTON}>
        {state === "saving" ? "Saving…" : "Save"}
      </button>
      <span role="status" style={{ fontSize: "14px", color: state === "failed" ? "#b91c1c" : "#15803d" }}>  {/* prettier-ignore */}
        {state === "saved" && "✓ All changes saved"}
        {state === "failed" && "Some changes are not saved yet. See the message above and click Retry."}  {/* prettier-ignore */}
      </span>
    </div>
  );
}
