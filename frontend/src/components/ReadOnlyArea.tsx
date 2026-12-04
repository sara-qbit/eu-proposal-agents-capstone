"use client";

// Ticket 08: for a viewer, every field and button inside is disabled (a disabled fieldset), while
// the layout stays as it is (`display: contents`). Tabs and links outside it keep working.

import { useWorkspace } from "@/lib/workspace";

export default function ReadOnlyArea({ children }: { children: React.ReactNode }) {
  const { readOnly } = useWorkspace();
  return (
    <fieldset disabled={readOnly} style={{ display: "contents" }}>
      {children}
    </fieldset>
  );
}

/** Shown under the header while a viewer has a Workspace open. */
export function ReadOnlyBanner() {
  const { readOnly, role } = useWorkspace();
  if (!readOnly) return null;
  if (role === null) {
    return (
      <p role="status" style={{ margin: 0, padding: "10px 40px", background: "#fef2f2", color: "#b91c1c", fontSize: "14px", borderBottom: "1px solid #fecaca" }}>  {/* prettier-ignore */}
        You are no longer a member of this Workspace. Open another one from the Workspace menu.
      </p>
    );
  }
  return (
    <p role="status" style={{ margin: 0, padding: "10px 40px", background: "#fffbeb", color: "#92400e", fontSize: "14px", borderBottom: "1px solid #fde68a" }}>  {/* prettier-ignore */}
      You are a viewer: you can read this Workspace but not change it or run the agents. Ask an owner for the editor role.  {/* prettier-ignore */}
    </p>
  );
}
