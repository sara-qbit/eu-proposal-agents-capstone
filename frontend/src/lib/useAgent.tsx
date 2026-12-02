"use client";

// Runs agent Actions, shows progress, pauses for the arXiv consent dialog and resumes.

import { useCallback, useState } from "react";
import ConsentDialog from "@/components/ConsentDialog";
import { doneStatus, resumeAction, runAction, type AgentEvent, type ConsentRequest } from "./actions";

type Handlers = {
  onToken?: (text: string) => void;
  onMessage?: (text: string) => void;
  // the chosen model failed and the fallback takes over (in a chat: clear the broken answer)
  onNotice?: (text: string) => void;
  onResult?: (agentData: Record<string, unknown>, modelNotice: string) => void;
  onError?: (message: string) => void;
  onReview?: () => void;
};

export function useAgent(wsId: string | undefined, model: string) {
  const [busy, setBusy] = useState<string>("");
  const [status, setStatus] = useState<string>("");
  const [consent, setConsent] = useState<{ thread: string; req: ConsentRequest } | null>(null);
  const [handlers, setHandlers] = useState<Handlers>({});

  const handle = useCallback(
    (action: string, h: Handlers) => (e: AgentEvent) => {
      if (e.type === "progress") setStatus(e.text);
      else if (e.type === "notice") {
        setStatus(`⚠️ ${e.text}`);
        h.onNotice?.(e.text);
      } else if (e.type === "token") h.onToken?.(e.text);
      else if (e.type === "message") h.onMessage?.(e.text);
      else if (e.type === "preview") {
        setStatus(e.text);
        setBusy("");
      } else if (e.type === "interrupt") {
        if ((e.value as { type?: string }).type === "arxiv_consent") {
          setConsent({ thread: e.thread_id, req: e.value as ConsentRequest });
          setStatus("Waiting for your decision…");
        } else {
          setStatus("🧑‍⚖️ The Evaluator scored the draft: your decision below.");
          h.onReview?.();
        }
      } else if (e.type === "result") {
        h.onResult?.(e.agent_data, e.model_notice || "");
        if (!e.preview) setStatus(doneStatus(e));
        setBusy("");
      } else if (e.type === "error") {
        h.onError?.(e.message);
        setStatus(e.message);
        setBusy("");
      }
    },
    [],
  );

  const run = useCallback(
    async (
      action: string,
      body: { message?: string; focus?: string; keys?: string[] },
      h: Handlers = {},
    ) => {
      if (!wsId || busy) return;
      setBusy(action);
      setStatus("Starting…");
      setHandlers(h);
      let paused = false;
      const inner = handle(action, h);
      await runAction(wsId, action, { model, ...body }, (e) => {
        if (e.type === "interrupt" && (e.value as { type?: string }).type === "arxiv_consent") paused = true;  // prettier-ignore
        inner(e);
      });
      if (!paused) setBusy("");
    },
    [wsId, busy, model, handle],
  );

  const decide = useCallback(
    async (value: { action: "approve" | "skip"; ids?: string[] }) => {
      if (!wsId || !consent) return;
      const thread = consent.thread;
      setConsent(null);
      setStatus(value.action === "skip" ? "Using abstracts only…" : "Reading the full texts…");
      let paused = false;
      const inner = handle(busy, handlers);
      await resumeAction(wsId, thread, value, (e) => {
        if (e.type === "interrupt") paused = true;
        inner(e);
      });
      if (!paused) setBusy("");
    },
    [wsId, consent, busy, handlers, handle],
  );

  const dialog = consent ? <ConsentDialog request={consent.req} onDecide={decide} /> : null;
  return { busy, status, run, dialog, setStatus };
}
