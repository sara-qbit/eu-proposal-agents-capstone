"use client";

// Token usage and cost of this workspace (optional task Medium 1).

import { useEffect, useState } from "react";
import { api } from "@/lib/api";
import { useErrors } from "@/lib/errors";
import { useWorkspace } from "@/lib/workspace";

type Usage = { input_tokens: number; output_tokens: number; cost_usd: number; actions: number };

export default function UsageBadge() {
  const { ws } = useWorkspace();
  const { report, dismiss } = useErrors();
  const [u, setU] = useState<Usage | null>(null);
  const id = ws?.id;
  useEffect(() => {
    if (!id) return;
    // polled: a failure shows once and clears itself when the backend answers again
    const load = () =>
      api<Usage>(`/api/workspaces/${id}/usage`)
        .then((usage) => {
          setU(usage);
          dismiss("usage");
        })
        .catch((e) => report("usage", "The token usage could not be loaded", e, load));
    load();
    const t = setInterval(load, 10000);
    return () => clearInterval(t);
  }, [id, report, dismiss]);
  if (!u || !u.actions) return null;
  const tokens = (u.input_tokens + u.output_tokens).toLocaleString("en-US");
  return (
    <span
      title="Tokens and cost of all agent actions in this workspace"
      style={{ fontSize: "13px", color: "#4b5563", background: "#f6f7f9", border: "1px solid #eceef1", borderRadius: "999px", padding: "4px 10px" }}  // prettier-ignore
    >
      🪙 {tokens} tokens · ${u.cost_usd.toFixed(3)} · {u.actions} agent calls
    </span>
  );
}
