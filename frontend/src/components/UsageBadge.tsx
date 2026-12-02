"use client";

// Token usage and cost of this workspace (optional task Medium 1).

import { api } from "@/lib/api";
import { ERROR_KEYS } from "@/lib/errorKeys";
import { useReportedLoad } from "@/lib/useReportedLoad";
import { useWorkspace } from "@/lib/workspace";

type Usage = { input_tokens: number; output_tokens: number; cost_usd: number; actions: number };

export default function UsageBadge() {
  const { ws } = useWorkspace();
  const id = ws?.id;
  // polled: a failure shows once and clears itself when the backend answers again
  const { data: u } = useReportedLoad(
    ERROR_KEYS.usage,
    "The token usage could not be loaded",
    () => api<Usage>(`/api/workspaces/${id}/usage`),
    [id],
    { poll: 10000, enabled: !!id },
  );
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
