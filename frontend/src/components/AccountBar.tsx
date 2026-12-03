"use client";

// Ticket 07: the signed-in email and "Sign out". Sign-out first saves pending edits; when some
// still fail, the user confirms losing them. Then this app's data leaves the browser.

import { useAuth } from "@/lib/auth";
import { ERROR_KEYS } from "@/lib/errorKeys";
import { useErrors } from "@/lib/errors";
import { clearAppStorage, useWorkspace } from "@/lib/workspace";

export default function AccountBar() {
  const { email, signOut } = useAuth();
  const { saveAll } = useWorkspace();
  const { report } = useErrors();

  const out = async () => {
    const saved = await saveAll();
    if (!saved && !window.confirm("Some edits are not saved yet. Sign out anyway?")) return;
    try {
      await signOut();
      clearAppStorage();
    } catch (e) {
      report(ERROR_KEYS.signOut, "You could not be signed out", e, out);
    }
  };

  return (
    <span style={{ display: "inline-flex", alignItems: "center", gap: "8px", fontSize: "13px", color: "#4b5563" }}>  {/* prettier-ignore */}
      {email} ·
      <button type="button" onClick={out} style={{ border: "none", background: "none", padding: 0, font: "inherit", color: "#0b56cc", textDecoration: "underline", cursor: "pointer" }}>  {/* prettier-ignore */}
        Sign out
      </button>
    </span>
  );
}
