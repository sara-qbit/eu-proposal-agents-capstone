"use client";

// Bottom of Eligibility Criteria (user request, 2026-12-07): the call being checked becomes the
// Workspace's call only when the user saves it, together with the Workspace's name.

import { useState } from "react";

const INPUT = { height: "44px", border: "1px solid #d1d5db", borderRadius: "12px", padding: "0 12px", font: "inherit", fontSize: "15px", color: "#111827", minWidth: "260px" } as const;  // prettier-ignore
const SAVE = { minHeight: "44px", padding: "0 28px", borderRadius: "12px", border: "none", background: "#0b62e8", color: "#ffffff", font: "inherit", fontSize: "16px", fontWeight: 700, cursor: "pointer" } as const;  // prettier-ignore

type Props = {
  workspaceName: string;
  callTitle: string; // the call being checked
  saved: boolean; // it is already the Workspace's call, under this name
  busy: boolean;
  onSave: (name: string) => void;
};

export default function SaveCallBar({ workspaceName, callTitle, saved, busy, onSave }: Props) {
  const [name, setName] = useState(workspaceName);
  const [empty, setEmpty] = useState(false);
  const unchanged = saved && name.trim() === workspaceName;

  const submit = (e: React.FormEvent) => {
    e.preventDefault();
    if (!name.trim()) {
      setEmpty(true);
      return;
    }
    setEmpty(false);
    onSave(name.trim());
  };

  return (
    <form onSubmit={submit} aria-label="Save this call" style={{ marginTop: "32px", padding: "20px", border: "1px solid #e5e7eb", borderRadius: "16px", display: "flex", flexDirection: "column", gap: "12px" }}>  {/* prettier-ignore */}
      <p style={{ margin: 0, fontSize: "15px", color: "#374151", lineHeight: 1.5 }}>
        {unchanged
          ? `Saved: this Workspace works on “${callTitle}”.`
          : `To continue with “${callTitle || "this call"}”, give the Workspace a name and click Save.`}  {/* prettier-ignore */}
      </p>
      <div style={{ display: "flex", flexWrap: "wrap", alignItems: "flex-end", gap: "12px" }}>
        <label style={{ display: "flex", flexDirection: "column", gap: "6px", fontSize: "14px", fontWeight: 600, color: "#374151" }}>  {/* prettier-ignore */}
          Workspace name
          <input value={name} onChange={(e) => setName(e.target.value)} aria-invalid={empty} style={INPUT} />  {/* prettier-ignore */}
        </label>
        <button type="submit" disabled={busy} style={SAVE}>
          {busy ? "Saving…" : "Save"}
        </button>
      </div>
      {empty && (
        <p role="alert" style={{ margin: 0, fontSize: "14px", color: "#b91c1c" }}>
          Give the Workspace a name.
        </p>
      )}
    </form>
  );
}
