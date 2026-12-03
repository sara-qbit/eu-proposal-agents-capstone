"use client";

// Ticket 07: the signed-in user's Workspaces. Open one, rename the current one, or create one
// with a typed name ("Workspace N" when left empty). Ticket 08: a viewer cannot rename it; every
// member can open the Members page.

import Link from "next/link";
import { useState } from "react";
import { ERROR_KEYS } from "@/lib/errorKeys";
import { useErrors } from "@/lib/errors";
import { useWorkspace } from "@/lib/workspace";

const PILL = { minHeight: "32px", padding: "0 12px", borderRadius: "999px", border: "1px solid #c7d2fe", background: "#eff6ff", color: "#0b56cc", font: "inherit", fontSize: "13px", fontWeight: 600, cursor: "pointer" } as const;  // prettier-ignore
const INPUT = { border: "1px solid #d1d5db", borderRadius: "8px", padding: "6px 10px", font: "inherit", fontSize: "14px", color: "#111827", minWidth: 0, flex: 1 } as const;  // prettier-ignore
const ITEM = { display: "block", width: "100%", textAlign: "left", border: "none", background: "none", padding: "6px 8px", borderRadius: "8px", font: "inherit", fontSize: "14px", color: "#111827", cursor: "pointer" } as const;  // prettier-ignore
const SMALL = { fontSize: "12px", fontWeight: 600, color: "#6b7280", textTransform: "uppercase", letterSpacing: "0.04em" } as const;  // prettier-ignore

export default function WorkspaceMenu() {
  const { ws, workspaces, update, openWorkspace, createWorkspace, role, readOnly } = useWorkspace();
  const { report } = useErrors();
  const [newName, setNewName] = useState("");
  const [busy, setBusy] = useState(false);
  if (!ws) return null;

  const run = async (step: () => Promise<void>, title: string) => {
    setBusy(true);
    try {
      await step();
    } catch (e) {
      report(ERROR_KEYS.workspaces, title, e, () => run(step, title));
      setBusy(false);
    }
  };
  const create = (e: React.FormEvent) => {
    e.preventDefault();
    run(() => createWorkspace(newName.trim()), "The new workspace could not be created");
  };

  return (
    <details style={{ position: "relative" }}>
      <summary style={{ ...PILL, display: "inline-flex", alignItems: "center", gap: "6px", listStyle: "none" }}>  {/* prettier-ignore */}
        📁 {ws.name || "Workspace"} ▾
      </summary>
      <div style={{ position: "absolute", right: 0, top: "40px", zIndex: 20, width: "300px", padding: "12px", borderRadius: "14px", border: "1px solid #e5e7eb", background: "#ffffff", boxShadow: "0 10px 30px rgba(17,24,39,.12)", display: "flex", flexDirection: "column", gap: "12px" }}>  {/* prettier-ignore */}
        <label style={{ display: "flex", flexDirection: "column", gap: "6px" }}>
          <span style={SMALL}>Workspace name</span>
          <input value={ws.name} maxLength={100} disabled={readOnly} onChange={(e) => update({ name: e.target.value })} style={INPUT} />  {/* prettier-ignore */}
        </label>
        <p style={{ margin: 0, display: "flex", justifyContent: "space-between", alignItems: "center", fontSize: "14px", color: "#4b5563" }}>  {/* prettier-ignore */}
          <span>Your role: {role}</span>
          <Link href="/members" style={{ color: "#0b56cc", fontWeight: 600 }}>
            Members
          </Link>
        </p>
        <div>
          <span style={SMALL}>Your Workspaces</span>
          <ul style={{ listStyle: "none", margin: "6px 0 0", padding: 0 }}>
            {workspaces.map((w) => (
              <li key={w.id}>
                <button
                  type="button"
                  disabled={busy || w.id === ws.id}
                  aria-current={w.id === ws.id ? "true" : undefined}
                  onClick={() => run(() => openWorkspace(w.id), "The workspace could not be opened")}
                  style={{ ...ITEM, fontWeight: w.id === ws.id ? 700 : 400, background: w.id === ws.id ? "#f3f4f6" : "none" }}  // prettier-ignore
                >
                  {w.name || "Workspace"}
                </button>
              </li>
            ))}
          </ul>
        </div>
        <form onSubmit={create} style={{ display: "flex", gap: "8px" }}>
          <input aria-label="New workspace name" placeholder={`Workspace ${workspaces.length + 1}`} maxLength={100} value={newName} onChange={(e) => setNewName(e.target.value)} style={INPUT} />  {/* prettier-ignore */}
          <button type="submit" disabled={busy} style={PILL}>
            New workspace
          </button>
        </form>
      </div>
    </details>
  );
}
