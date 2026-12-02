// Agent Actions over Server-Sent Events: progress, token, notice, interrupt, result, error.

import { API_URL, formatUsage } from "./api";

export type AgentEvent =
  | { type: "progress"; text: string }
  | { type: "token"; text: string }
  | { type: "message"; text: string }
  | { type: "preview"; text: string }
  // the fallback model answered because the chosen model was unavailable
  | { type: "notice"; text: string }
  | { type: "interrupt"; thread_id: string; value: ConsentRequest | Record<string, unknown> }
  | { type: "result"; action: string; agent_data: Record<string, unknown>; usage: Usage; preview?: boolean; model_notice?: string }  // prettier-ignore
  | { type: "error"; code: string; message: string };

export type Usage = { input_tokens: number; output_tokens: number; cost_usd: number };

/** "Done · 1,234 tokens · $0.0012", followed by the fallback-model notice when there is one. */
export function doneStatus(e: { usage: Usage; model_notice?: string }) {
  const u = formatUsage(e.usage);
  const done = u ? `Done · ${u}` : "Done";
  return e.model_notice ? `${done} · ⚠️ ${e.model_notice}` : done;
}

export type ConsentRequest = {
  type: "arxiv_consent";
  papers: { id: string; title: string; cached: boolean }[];
  seconds: number;
  tokens: number;
  cost_usd: number;
  model: string;
};

async function stream(path: string, body: unknown, onEvent: (e: AgentEvent) => void) {
  let resp: Response;
  try {
    resp = await fetch(`${API_URL}${path}`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(body),
    });
  } catch {
    onEvent({ type: "error", code: "network", message: "The app's backend is not reachable." });
    return;
  }
  if (!resp.ok || !resp.body) {
    const err = await resp.json().catch(() => ({}));
    onEvent({
      type: "error",
      code: err.error || "error",
      message: err.message || "Something went wrong, please try again.",
    });
    return;
  }
  const reader = resp.body.getReader();
  const decoder = new TextDecoder();
  let buffer = "";
  for (;;) {
    let chunk: ReadableStreamReadResult<Uint8Array>;
    try {
      chunk = await reader.read();
    } catch {
      onEvent({ type: "error", code: "error", message: "The connection to the agents broke off before they finished." });  // prettier-ignore
      return;
    }
    const { done, value } = chunk;
    if (done) break;
    buffer += decoder.decode(value, { stream: true }).replace(/\r\n/g, "\n");
    let idx;
    while ((idx = buffer.indexOf("\n\n")) !== -1) {
      const raw = buffer.slice(0, idx);
      buffer = buffer.slice(idx + 2);
      const data = raw
        .split("\n")
        .filter((l) => l.startsWith("data:"))
        .map((l) => l.slice(5).trim())
        .join("\n");
      if (data) {
        let event: AgentEvent;
        try {
          event = JSON.parse(data);
        } catch {
          // an unreadable event ends the run: later events could contradict the error
          onEvent({ type: "error", code: "error", message: "The app could not read the agents' answer." });  // prettier-ignore
          await reader.cancel();
          return;
        }
        onEvent(event);
      }
    }
  }
}

export function runAction(
  wsId: string,
  action: string,
  body: { model?: string; message?: string; focus?: string; keys?: string[] },
  onEvent: (e: AgentEvent) => void,
) {
  return stream(`/api/workspaces/${wsId}/actions/${action}`, body, onEvent);
}

export function resumeAction(
  wsId: string,
  threadId: string,
  value: Record<string, unknown>,
  onEvent: (e: AgentEvent) => void,
) {
  return stream(`/api/workspaces/${wsId}/runs/${encodeURIComponent(threadId)}/resume`, { value }, onEvent);
}
