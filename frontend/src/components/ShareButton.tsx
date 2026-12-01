"use client";

// Share the Workspace with partners by link (no accounts yet: anyone with the link can edit).

import { useState } from "react";
import { useWorkspace } from "@/lib/workspace";

export default function ShareButton() {
  const { shareLink } = useWorkspace();
  const [copied, setCopied] = useState(false);
  if (!shareLink) return null;
  const copy = async () => {
    try {
      await navigator.clipboard.writeText(shareLink);
    } catch {
      window.prompt("Copy this link:", shareLink);
    }
    setCopied(true);
    setTimeout(() => setCopied(false), 4000);
  };
  return (
    <span style={{ display: "inline-flex", alignItems: "center", gap: "8px" }}>
      <button
        type="button"
        onClick={copy}
        title="Partners who open this link work in the same workspace. Anyone with the link can edit it."
        style={{ minHeight: "32px", padding: "0 12px", borderRadius: "999px", border: "1px solid #c7d2fe", background: "#eff6ff", color: "#0b56cc", font: "inherit", fontSize: "13px", fontWeight: 600, cursor: "pointer" }}  // prettier-ignore
      >
        🔗 {copied ? "Link copied" : "Share workspace"}
      </button>
      {copied && (
        <span role="status" style={{ fontSize: "12px", color: "#6b7280" }}>
          Anyone with the link can edit this workspace.
        </span>
      )}
    </span>
  );
}
