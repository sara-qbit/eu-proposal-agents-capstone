"use client";

// Shared Workspace state (mockup § 3): loaded from the backend, edits auto-saved (debounced).

import { createContext, useCallback, useContext, useEffect, useRef, useState } from "react";
import { api, ApiError, type Workspace } from "./api";

const WS_KEY = "eu-agents.workspace";
const MODEL_KEY = "eu-agents.model";
export const DEFAULT_MODEL = "gpt-6-luna";

type Ctx = {
  ws: Workspace | null;
  error: string;
  update: (patch: Partial<Workspace>) => void;
  setLocal: (ws: Workspace) => void;
  model: string;
  setModel: (m: string) => void;
  shareLink: string;
};

const WorkspaceContext = createContext<Ctx | null>(null);

function readStorage(key: string): string {
  try {
    return window.localStorage.getItem(key) || "";
  } catch {
    return "";
  }
}

function writeStorage(key: string, value: string) {
  try {
    window.localStorage.setItem(key, value);
  } catch {
    /* private mode: the workspace still works for this tab */
  }
}

export function WorkspaceProvider({ children }: { children: React.ReactNode }) {
  const [ws, setWs] = useState<Workspace | null>(null);
  const [error, setError] = useState("");
  const [model, setModelState] = useState(DEFAULT_MODEL);
  const pending = useRef<Partial<Workspace>>({});
  const timer = useRef<ReturnType<typeof setTimeout> | null>(null);
  const callChanged = useRef(false);

  useEffect(() => {
    const stored = readStorage(MODEL_KEY);
    setModelState(stored || DEFAULT_MODEL);
    if (stored && stored !== DEFAULT_MODEL) {
      // a saved model the backend no longer offers (e.g. blocked by the OpenRouter guardrail)
      api<{ models: { key: string }[] }>("/api/models")
        .then((r) => {
          if (!r.models.some((m) => m.key === stored)) {
            setModelState(DEFAULT_MODEL);
            writeStorage(MODEL_KEY, DEFAULT_MODEL);
          }
        })
        .catch(() => {});
    }
    const fromUrl = new URLSearchParams(window.location.search).get("ws");
    const id = fromUrl || readStorage(WS_KEY);
    (async () => {
      try {
        let loaded: Workspace;
        try {
          loaded = id
            ? await api<Workspace>(`/api/workspaces/${id}`)
            : await api<Workspace>("/api/workspaces", { method: "POST" });
        } catch (e) {
          if (e instanceof ApiError && e.field === "ws") {
            loaded = await api<Workspace>("/api/workspaces", { method: "POST" });
          } else throw e;
        }
        writeStorage(WS_KEY, loaded.id);
        setWs(loaded);
      } catch (e) {
        setError(e instanceof Error ? e.message : String(e));
      }
    })();
  }, []);

  const flush = useCallback(async (id: string) => {
    const patch = pending.current;
    pending.current = {};
    if (!Object.keys(patch).length) return;
    try {
      await api<Workspace>(`/api/workspaces/${id}`, {
        method: "PATCH",
        body: JSON.stringify(patch),
      });
      setError("");
      if (callChanged.current) {
        // another call: the server shelved the old call's results and restored this call's
        callChanged.current = false;
        setWs(await api<Workspace>(`/api/workspaces/${id}`));
      }
    } catch (e) {
      setError(e instanceof Error ? e.message : String(e));
    }
  }, []);

  const update = useCallback(
    (patch: Partial<Workspace>) => {
      setWs((cur) => {
        if (!cur) return cur;
        pending.current = { ...pending.current, ...patch };
        if (patch.target !== undefined && patch.target !== cur.target) callChanged.current = true;
        if (timer.current) clearTimeout(timer.current);
        timer.current = setTimeout(() => flush(cur.id), callChanged.current ? 0 : 500);
        return { ...cur, ...patch };
      });
    },
    [flush],
  );

  const setModel = useCallback((m: string) => {
    setModelState(m);
    writeStorage(MODEL_KEY, m);
  }, []);

  const shareLink =
    ws && typeof window !== "undefined" ? `${window.location.origin}/?ws=${ws.id}` : "";

  return (
    <WorkspaceContext.Provider
      value={{ ws, error, update, setLocal: setWs, model, setModel, shareLink }}
    >
      {children}
    </WorkspaceContext.Provider>
  );
}

export function useWorkspace(): Ctx {
  const ctx = useContext(WorkspaceContext);
  if (!ctx) throw new Error("useWorkspace must be used inside WorkspaceProvider");
  return ctx;
}

/** Flush pending edits before an Action reads the Workspace on the server. */
export async function saveNow(ws: Workspace, patch: Partial<Workspace>) {
  await api<Workspace>(`/api/workspaces/${ws.id}`, {
    method: "PATCH",
    body: JSON.stringify(patch),
  });
}

export function partnerLabel(partners: Workspace["partners"], i: number): string {
  const p = partners[i];
  const country = (p.country || "").trim();
  const suffix = country ? ` (${country})` : "";
  return (p.name || "").trim() ? `${p.name.trim()}${suffix}` : `Partner ${i + 1}${suffix}`;
}
