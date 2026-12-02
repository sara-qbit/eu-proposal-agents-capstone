"use client";

// Shared Workspace state (mockup § 3): loaded from the backend, edits auto-saved (debounced).
// v2.3: a failed save is shown with Retry, and unsaved edits are kept (also across a reload)
// until the backend accepts them. A refused edit is set aside, so it never blocks other edits.

import { createContext, useCallback, useContext, useEffect, useRef, useState } from "react";
import { api, ApiError, type Workspace } from "./api";
import { ERROR_KEYS, type ErrorKey } from "./errorKeys";
import { describeError, useErrors } from "./errors";
import { useLatest } from "./useReportedLoad";

const WS_KEY = "eu-agents.workspace";
const MODEL_KEY = "eu-agents.model";
export const DEFAULT_MODEL = "gpt-6-luna";

type Patch = Record<string, unknown>;
type Unsaved = { ws: Patch; agent: Patch };
const unsavedKey = (id: string) => `eu-agents.unsaved.${id}`;

type Ctx = {
  ws: Workspace | null;
  error: string;
  update: (patch: Partial<Workspace>) => void;
  setLocal: React.Dispatch<React.SetStateAction<Workspace | null>>;
  /** Save user edits of agent results (`PATCH /agent-data`); `delay` debounces typing. */
  saveAgentData: (patch: Patch, delay?: number) => void;
  /** Show an Action's new results; they replace older unsaved edits of the same keys. */
  applyAgentResult: (agentData: Patch) => void;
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

/** False when the browser refuses storage (private mode); the workspace still works in this tab. */
function writeStorage(key: string, value: string): boolean {
  try {
    if (value) window.localStorage.setItem(key, value);
    else window.localStorage.removeItem(key);
    return true;
  } catch {
    return false;
  }
}

function readUnsaved(id: string): Unsaved {
  try {
    const u = JSON.parse(readStorage(unsavedKey(id)) || "{}");
    return { ws: u.ws || {}, agent: u.agent || {} };
  } catch {
    return { ws: {}, agent: {} }; // a damaged backup cannot be restored
  }
}

function omit(patch: Patch, keys: Iterable<string>): Patch {
  const rest = { ...patch };
  for (const k of keys) delete rest[k];
  return rest;
}

/**
 * Debounced saving of one kind of patch. Failed edits stay pending (Retry sends them again);
 * edits the backend refuses (`user_input_error`) are set aside until the user changes them,
 * because the backend refuses the whole patch and would refuse every later edit with them.
 */
function useSaver(
  errorKey: ErrorKey,
  title: string,
  send: (id: string, patch: Patch) => Promise<unknown>,
  onChange: () => void,
) {
  const { report, dismiss } = useErrors();
  const pending = useRef<Patch>({});
  const inFlight = useRef<Patch>({});
  const refused = useRef(new Set<string>());
  const timer = useRef<ReturnType<typeof setTimeout> | undefined>(undefined);

  /** What is not saved yet and may be sent again (kept in the browser). */
  const unsaved = useCallback(() => ({ ...inFlight.current, ...pending.current }), []);

  const flush = useCallback(
    async (id: string): Promise<void> => {
      clearTimeout(timer.current);
      const patch = pending.current;
      pending.current = {};
      if (!Object.keys(patch).length) return;
      inFlight.current = patch;
      try {
        await send(id, patch);
        inFlight.current = {};
        for (const k of Object.keys(patch)) refused.current.delete(k);
        onChange();
        if (!refused.current.size) dismiss(errorKey);
      } catch (e) {
        inFlight.current = {};
        const err = describeError(e);
        if (err.code === "user_input_error") {
          const field = e instanceof ApiError ? e.field : undefined;
          const bad = field && field in patch ? [field] : Object.keys(patch);
          bad.forEach((k) => refused.current.add(k));
          // the other edits of this patch were fine: send them again
          pending.current = { ...omit(patch, bad), ...pending.current };
          report(errorKey, title, e);
          if (Object.keys(pending.current).length) timer.current = setTimeout(() => flush(id), 0);
        } else {
          // keep the edit; newer edits made meanwhile win over the failed ones
          pending.current = { ...patch, ...pending.current };
          report(errorKey, title, e, () => flush(id));
        }
        onChange();
      }
    },
    [errorKey, title, send, onChange, report, dismiss],
  );

  const queue = useCallback(
    (id: string, patch: Patch, delay: number) => {
      pending.current = { ...pending.current, ...patch };
      onChange();
      clearTimeout(timer.current);
      timer.current = setTimeout(() => flush(id), delay);
    },
    [flush, onChange],
  );

  /** Newer data from the server replaces unsaved edits of these keys. */
  const forget = useCallback(
    (keys: string[]) => {
      pending.current = omit(pending.current, keys);
      keys.forEach((k) => refused.current.delete(k));
      if (!refused.current.size) dismiss(errorKey);
      onChange();
    },
    [errorKey, dismiss, onChange],
  );

  const restore = useCallback((patch: Patch) => {
    pending.current = patch;
  }, []);

  return { flush, queue, forget, restore, unsaved };
}

const sendWorkspace = (id: string, patch: Patch) =>
  api<Workspace>(`/api/workspaces/${id}`, { method: "PATCH", body: JSON.stringify(patch) });
const sendAgentData = (id: string, patch: Patch) =>
  api(`/api/workspaces/${id}/agent-data`, { method: "PATCH", body: JSON.stringify(patch) });

export function WorkspaceProvider({ children }: { children: React.ReactNode }) {
  const { report } = useErrors();
  const [ws, setWs] = useState<Workspace | null>(null);
  const [error, setError] = useState("");
  const [model, setModelState] = useState(DEFAULT_MODEL);
  const wsId = useRef("");
  const callChanged = useRef(false);

  // both savers keep their unsaved edits in one browser backup per Workspace
  const savers = useRef<{ ws?: { unsaved: () => Patch }; agent?: { unsaved: () => Patch } }>({});
  const keepUnsaved = useCallback(() => {
    if (!wsId.current) return;
    const u = { ws: savers.current.ws?.unsaved() || {}, agent: savers.current.agent?.unsaved() || {} };  // prettier-ignore
    const empty = !Object.keys(u.ws).length && !Object.keys(u.agent).length;
    writeStorage(unsavedKey(wsId.current), empty ? "" : JSON.stringify(u));
  }, []);

  const sendWs = useCallback(async (id: string, patch: Patch) => {
    await sendWorkspace(id, patch);
    if (callChanged.current) {
      // another call: the server shelved the old call's results and restored this call's
      callChanged.current = false;
      setWs(await api<Workspace>(`/api/workspaces/${id}`));
    }
  }, []);
  const wsSaver = useSaver(ERROR_KEYS.autosave, "Your changes are not saved yet", sendWs, keepUnsaved);
  const agentSaver = useSaver(ERROR_KEYS.agentData, "Your edit of the agents' results is not saved", sendAgentData, keepUnsaved);  // prettier-ignore
  savers.current = { ws: wsSaver, agent: agentSaver };
  const { queue: queueWs } = wsSaver;
  const { queue: queueAgent, forget: forgetAgent } = agentSaver;
  const latestWs = useLatest(ws);

  useEffect(() => {
    const stored = readStorage(MODEL_KEY);
    setModelState(stored || DEFAULT_MODEL);
    if (stored && stored !== DEFAULT_MODEL) {
      // a saved model the backend no longer offers (e.g. blocked by the OpenRouter guardrail)
      const check = () =>
        api<{ models: { key: string }[] }>("/api/models")
          .then((r) => {
            if (!r.models.some((m) => m.key === stored)) {
              setModelState(DEFAULT_MODEL);
              writeStorage(MODEL_KEY, DEFAULT_MODEL);
            }
          })
          .catch((e) => report(ERROR_KEYS.savedModel, "Your chosen model could not be checked", e, check));
      check();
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
        wsId.current = loaded.id;
        // edits from an earlier visit that never reached the backend: show them and save them
        const unsaved = readUnsaved(loaded.id);
        wsSaver.restore(unsaved.ws);
        agentSaver.restore(unsaved.agent);
        setWs({ ...loaded, ...unsaved.ws, agent_data: { ...loaded.agent_data, ...unsaved.agent } });
        wsSaver.flush(loaded.id);
        agentSaver.flush(loaded.id);
      } catch (e) {
        setError(e instanceof Error ? e.message : String(e));
      }
    })();
    // runs once: the savers keep their state in refs
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  const update = useCallback(
    (patch: Partial<Workspace>) => {
      const cur = latestWs.current;
      if (!cur) return;
      if (patch.target !== undefined && patch.target !== cur.target) callChanged.current = true;
      setWs((w) => w && { ...w, ...patch });
      queueWs(cur.id, patch, callChanged.current ? 0 : 500);
    },
    [queueWs, latestWs],
  );

  const saveAgentData = useCallback(
    (patch: Patch, delay = 0) => {
      setWs((cur) => cur && { ...cur, agent_data: { ...cur.agent_data, ...patch } });
      if (wsId.current) queueAgent(wsId.current, patch, delay);
    },
    [queueAgent],
  );

  const applyAgentResult = useCallback(
    (agentData: Patch) => {
      forgetAgent(Object.keys(agentData));
      setWs((cur) => cur && { ...cur, agent_data: { ...cur.agent_data, ...agentData } });
    },
    [forgetAgent],
  );

  const setModel = useCallback((m: string) => {
    setModelState(m);
    writeStorage(MODEL_KEY, m);
  }, []);

  const shareLink =
    ws && typeof window !== "undefined" ? `${window.location.origin}/?ws=${ws.id}` : "";

  return (
    <WorkspaceContext.Provider
      value={{ ws, error, update, setLocal: setWs, saveAgentData, applyAgentResult, model, setModel, shareLink }}  // prettier-ignore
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
  await sendWorkspace(ws.id, patch);
}

export function partnerLabel(partners: Workspace["partners"], i: number): string {
  const p = partners[i];
  const country = (p.country || "").trim();
  const suffix = country ? ` (${country})` : "";
  return (p.name || "").trim() ? `${p.name.trim()}${suffix}` : `Partner ${i + 1}${suffix}`;
}
