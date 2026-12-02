"use client";

// Visible errors (v2.3): every failed save, load or agent call is reported here and shown as a
// toast with its typed message, a hint for what to do and, where it can help, a Retry.

import { createContext, useCallback, useContext, useMemo, useState } from "react";
import { ApiError } from "./api";
import type { ErrorKey } from "./errorKeys";

type Retry = () => unknown;

type Problem = {
  id: string;
  title: string;
  code: string;
  message: string;
  // one retry per reporter: a backend outage collects every failed save and load in one toast
  retries: Record<string, Retry | null>;
};

type Ctx = {
  /** Show (or replace) the error of `key`; `retry` repeats the failed step. */
  report: (key: ErrorKey, title: string, err: unknown, retry?: Retry) => void;
  /** The step of `key` succeeded: remove its error. */
  dismiss: (key: ErrorKey) => void;
};

const NETWORK = "network";

/** What the user can do about each typed error (backend `errors.py`, plus "network"). */
const HINTS: Record<string, string> = {
  external_api_error: "An outside service did not answer. Wait a moment, then retry.",
  llm_output_error:
    "The model's answer could not be used. Retry, or choose another model on the Overview page.",
  user_input_error:
    "Retrying the same input will not help. Change it, then save or ask again.",
  busy: "Only one agent task runs at a time in a workspace.",
  [NETWORK]: "Start the backend, then retry. Unsaved edits are kept in this browser meanwhile.",
};
const DEFAULT_HINT = "Please retry. If it keeps failing, reload the page.";

/** Typed code and message of anything thrown by `api()` or sent as an agent `error` event. */
export function describeError(err: unknown): { code: string; message: string } {
  if (err instanceof ApiError) return { code: err.code, message: err.message };
  if (err && typeof err === "object" && "message" in err) {
    const e = err as { code?: unknown; message: unknown };
    return { code: typeof e.code === "string" ? e.code : "error", message: String(e.message) };
  }
  return { code: "error", message: String(err) };
}

const ErrorContext = createContext<Ctx | null>(null);

export function ErrorProvider({ children }: { children: React.ReactNode }) {
  const [problems, setProblems] = useState<Problem[]>([]);

  const report = useCallback((key: ErrorKey, title: string, err: unknown, retry?: Retry) => {
    const { code, message } = describeError(err);
    const id = code === NETWORK ? NETWORK : key;
    setProblems((list) => {
      const old = list.find((p) => p.id === id);
      const next: Problem = {
        id,
        title: code === NETWORK ? "The app's backend is not reachable" : title,
        code,
        message,
        retries: { ...(old?.retries || {}), [key]: retry ?? null },
      };
      return old ? list.map((p) => (p.id === id ? next : p)) : [...list, next];
    });
  }, []);

  const dismiss = useCallback((key: ErrorKey) => {
    setProblems((list) => {
      if (!list.some((p) => key in p.retries)) return list;
      return list
        .map((p) => {
          if (!(key in p.retries)) return p;
          const retries = { ...p.retries };
          delete retries[key];
          return { ...p, retries };
        })
        .filter((p) => Object.keys(p.retries).length > 0);
    });
  }, []);

  const close = (id: string) => setProblems((list) => list.filter((p) => p.id !== id));
  const retry = (p: Problem) => {
    close(p.id);
    for (const fn of Object.values(p.retries)) fn?.();
  };

  const value = useMemo(() => ({ report, dismiss }), [report, dismiss]);
  return (
    <ErrorContext.Provider value={value}>
      {children}
      <ErrorToasts problems={problems} onRetry={retry} onClose={close} />
    </ErrorContext.Provider>
  );
}

export function useErrors(): Ctx {
  const ctx = useContext(ErrorContext);
  if (!ctx) throw new Error("useErrors must be used inside ErrorProvider");
  return ctx;
}

function ErrorToasts({
  problems,
  onRetry,
  onClose,
}: {
  problems: Problem[];
  onRetry: (p: Problem) => void;
  onClose: (id: string) => void;
}) {
  if (!problems.length) return null;
  return (
    <div
      style={{ position: "fixed", right: "16px", bottom: "16px", zIndex: 50, display: "flex", flexDirection: "column", gap: "10px", width: "min(420px, calc(100vw - 32px))" }}  // prettier-ignore
    >
      {problems.map((p) => {
        const canRetry = p.code !== "user_input_error" && Object.values(p.retries).some(Boolean);
        return (
          <div
            key={p.id}
            role="alert"
            data-code={p.code}
            style={{ background: "#fef2f2", border: "1px solid #fecaca", borderRadius: "14px", padding: "12px 14px", color: "#7f1d1d", fontSize: "14px", lineHeight: 1.5, boxShadow: "0 8px 24px rgba(17,24,39,0.12)" }}  // prettier-ignore
          >
            <p style={{ margin: 0, fontWeight: 600 }}>⚠️ {p.title}</p>
            <p style={{ margin: "4px 0 0", color: "#b91c1c" }}>{p.message}</p>
            <p style={{ margin: "4px 0 0", fontSize: "13px", color: "#6b7280" }}>
              {HINTS[p.code] || DEFAULT_HINT}
            </p>
            <div style={{ marginTop: "10px", display: "flex", gap: "8px" }}>
              {canRetry && (
                <button
                  type="button"
                  onClick={() => onRetry(p)}
                  style={{ minHeight: "32px", padding: "0 14px", borderRadius: "10px", border: "1px solid #b91c1c", background: "#b91c1c", color: "#fff", font: "inherit", fontSize: "13px", fontWeight: 600, cursor: "pointer" }}  // prettier-ignore
                >
                  Retry
                </button>
              )}
              <button
                type="button"
                onClick={() => onClose(p.id)}
                style={{ minHeight: "32px", padding: "0 12px", borderRadius: "10px", border: "1px solid #fecaca", background: "#fff", color: "#7f1d1d", font: "inherit", fontSize: "13px", cursor: "pointer" }}  // prettier-ignore
              >
                Dismiss
              </button>
            </div>
          </div>
        );
      })}
    </div>
  );
}
