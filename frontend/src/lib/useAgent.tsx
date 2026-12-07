"use client";

// Runs agent Actions, shows progress, pauses for the arXiv consent dialog and resumes.
// v2.3: a failed Action is reported with its typed message and a Retry that runs it again.

import { useCallback, useLayoutEffect, useRef, useState } from "react";
import ConsentDialog from "@/components/ConsentDialog";
import { doneStatus, resumeAction, runAction, type AgentEvent, type ConsentRequest } from "./actions";
import type { Workspace } from "./api";
import { actionKey } from "./errorKeys";
import { useErrors } from "./errors";

type Handlers = {
  onToken?: (text: string) => void;
  onMessage?: (text: string) => void;
  // the chosen model failed and the fallback takes over (in a chat: clear the broken answer)
  onNotice?: (text: string) => void;
  // `wps`: the work packages the Action wrote (the work plan rewrites them, C21)
  onResult?: (agentData: Record<string, unknown>, modelNotice: string, wps?: Workspace["wps"]) => void;
  onError?: (message: string) => void;
  onReview?: () => void;
};
type Body = { message?: string; focus?: string; keys?: string[] };
type Run = (action: string, body: Body, h?: Handlers, save?: () => Promise<unknown>) => Promise<void>;  // prettier-ignore
type Resume = (action: string, thread: string, value: Record<string, unknown>, h: Handlers) => Promise<void>;  // prettier-ignore
const BUSY_TITLE = "Another agent task is still running";

export const AGENT_ERROR_TITLE = "The agents could not finish";

export function useAgent(wsId: string | undefined, model: string) {
  const { report, dismiss } = useErrors();
  const [busy, setBusy] = useState<string>("");
  const [status, setStatus] = useState<string>("");
  const [consent, setConsent] = useState<{ thread: string; req: ConsentRequest } | null>(null);
  const [handlers, setHandlers] = useState<Handlers>({});
  // Retry runs the latest `run`/`resume` (the ones captured at the error still see `busy`)
  const latest = useRef<{ run?: Run; resume?: Resume; busy: string }>({ busy: "" });

  const handle = useCallback(
    (action: string, h: Handlers, retry: () => unknown) => (e: AgentEvent) => {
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
        dismiss(actionKey(action));
        h.onResult?.(e.agent_data, e.model_notice || "", e.wps);
        if (!e.preview) setStatus(doneStatus(e));
        setBusy("");
      } else if (e.type === "error") {
        // refused input (e.g. the guard's refusal in a chat) shown in place needs no toast:
        // retrying it cannot help
        if (!(h.onError && e.code === "user_input_error")) report(actionKey(action), AGENT_ERROR_TITLE, e, retry);  // prettier-ignore
        h.onError?.(e.message);
        setStatus(e.message);
        setBusy("");
      }
    },
    [report, dismiss],
  );

  /** Runs an Action; `save` first stores the edits the Action reads (Retry repeats both). */
  const run = useCallback(
    async (action: string, body: Body, h: Handlers = {}, save?: () => Promise<unknown>) => {
      if (!wsId || busy) return;
      const retry = (): unknown =>
        latest.current.busy
          ? report(actionKey(action), BUSY_TITLE, { code: "busy", message: "Retry when it has finished." }, retry)  // prettier-ignore
          : latest.current.run?.(action, body, h, save);
      setBusy(action);
      setStatus("Starting…");
      setHandlers(h);
      if (save) {
        try {
          await save();
        } catch (e) {
          report(actionKey(action), "Your changes could not be saved before the agents start", e, retry);  // prettier-ignore
          setStatus("");
          setBusy("");
          return;
        }
      }
      let paused = false;
      const inner = handle(action, h, retry);
      await runAction(wsId, action, { model, ...body }, (e) => {
        if (e.type === "interrupt" && (e.value as { type?: string }).type === "arxiv_consent") paused = true;  // prettier-ignore
        inner(e);
      });
      if (!paused) setBusy("");
    },
    [wsId, busy, model, handle, report],
  );

  const resume = useCallback(
    async (action: string, thread: string, value: Record<string, unknown>, h: Handlers) => {
      if (!wsId) return;
      setBusy(action);
      setStatus(value.action === "skip" ? "Using abstracts only…" : "Reading the full texts…");
      let paused = false;
      const retry = (): unknown =>
        latest.current.busy
          ? report(actionKey(action), BUSY_TITLE, { code: "busy", message: "Retry when it has finished." }, retry)  // prettier-ignore
          : latest.current.resume?.(action, thread, value, h);
      const inner = handle(action, h, retry);
      await resumeAction(wsId, thread, value, (e) => {
        if (e.type === "interrupt") paused = true;
        inner(e);
      });
      if (!paused) setBusy("");
    },
    [wsId, handle, report],
  );

  // updated after render, never during it
  useLayoutEffect(() => {
    latest.current = { run, resume, busy };
  });

  const decide = useCallback(
    async (value: { action: "approve" | "skip"; ids?: string[] }) => {
      if (!consent) return;
      setConsent(null);
      await resume(busy, consent.thread, value, handlers);
    },
    [consent, busy, handlers, resume],
  );

  const dialog = consent ? <ConsentDialog request={consent.req} onDecide={decide} /> : null;
  return { busy, status, run, dialog, setStatus };
}
