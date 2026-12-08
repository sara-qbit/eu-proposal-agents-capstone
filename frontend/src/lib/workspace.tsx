"use client";

// Shared Workspace state (mockup § 3): loaded from the backend, edits auto-saved (debounced).
// v2.3: a failed save is shown with Retry, and unsaved edits are kept (also across a reload)
// until the backend accepts them. A refused edit is set aside, so it never blocks other edits.
// Ticket 07: only the signed-in user's Workspaces open; the most recently opened one loads first.
// Ticket 08: a viewer's edits are never queued or sent (the screens are read-only too).

import { createContext, useCallback, useContext, useEffect, useRef, useState } from "react";
import { api, ApiError, FORBIDDEN_EVENT, JOIN_PATH, type Role, type Workspace, type WorkspaceEntry } from "./api";
import { ERROR_KEYS, type ErrorKey } from "./errorKeys";
import { describeError, useErrors } from "./errors";
import { useLatest, useReportedStep } from "./useReportedLoad";

const MODEL_KEY = "eu-agents.model";
export const DEFAULT_MODEL = "gpt-6-luna";

type Patch = Record<string, unknown>;
/** Save edits at once (a viewer saves nothing). */
export type SaveNow = (ws: Workspace, patch: Partial<Workspace>) => Promise<void>;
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
  /** Show Workspace fields an Action rewrote (the work plan's `wps`); other unsaved edits stay (C21). */
  applyWorkspaceResult: (patch: Partial<Workspace>) => void;
  model: string;
  setModel: (m: string) => void;
  /** The signed-in user's Workspaces, most recently opened first. */
  workspaces: WorkspaceEntry[];
  /** Save pending edits, then open another Workspace (the page reloads with it). */
  openWorkspace: (id: string) => Promise<void>;
  /** Create a Workspace ("Workspace N" when the name is empty) and open it. */
  createWorkspace: (name: string) => Promise<void>;
  /** Send pending edits now; true when nothing is left unsaved (before sign-out). */
  saveAll: () => Promise<boolean>;
  /** Save edits at once, before an Action or a check reads them on the server. */
  saveNow: SaveNow;
  /** The signed-in user's role in this Workspace. */
  role: Role | null;
  /** A viewer: nothing can be changed. */
  readOnly: boolean;
};

const WorkspaceContext = createContext<Ctx | null>(null);

function readStorage(key: string): string {
  try {
    return window.localStorage.getItem(key) || "";
  } catch {
    return "";
  }
}

export const STORAGE_REFUSED =
  "Unsaved edits are lost if you reload this page: this browser does not allow the app to keep them (private mode or blocked site data). They are saved as soon as the backend answers.";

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
  onChange: (failed?: boolean) => void,
) {
  const { report, dismiss } = useErrors();
  const pending = useRef<Patch>({});
  const inFlight = useRef<Patch>({});
  const refused = useRef(new Set<string>());
  const timer = useRef<ReturnType<typeof setTimeout> | undefined>(undefined);
  // the save on its way (it never rejects): a flush waits for it, so whoever reads after a
  // flush (the Planner, an Action) reads every edit, also one sent a moment before
  const sending = useRef<Promise<void>>(Promise.resolve());

  /** What is not saved yet and may be sent again (kept in the browser). */
  const unsaved = useCallback(() => ({ ...inFlight.current, ...pending.current }), []);

  const flush = useCallback(
    async (id: string): Promise<void> => {
      clearTimeout(timer.current);
      await sending.current;
      const patch = pending.current;
      pending.current = {};
      if (!Object.keys(patch).length) return await sending.current; // another flush sent it
      inFlight.current = patch;
      let finished = () => {};
      sending.current = new Promise((resolve) => (finished = resolve));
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
          onChange();
        } else {
          // keep the edit; newer edits made meanwhile win over the failed ones
          pending.current = { ...patch, ...pending.current };
          report(errorKey, title, e, () => flush(id));
          onChange(true); // a reload now loses what the browser could not keep
        }
      } finally {
        finished();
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

let firstLoad: Promise<WorkspaceEntry[]> | null = null;

/** The user's Workspaces; a first one is created when there is none. Shared by the effect's
 * double run in development, so it never creates two. */
function myWorkspaces(): Promise<WorkspaceEntry[]> {
  firstLoad ??= (async () => {
    const list = await api<WorkspaceEntry[]>("/api/workspaces");
    if (list.length) return list;
    await api<Workspace>("/api/workspaces", { method: "POST", body: "{}" });
    return api<WorkspaceEntry[]>("/api/workspaces");
  })().finally(() => {
    firstLoad = null;
  });
  return firstLoad;
}

export function WorkspaceProvider({ children }: { children: React.ReactNode }) {
  const { report, dismiss } = useErrors();
  const attempt = useReportedStep();
  const [ws, setWs] = useState<Workspace | null>(null);
  const [error, setError] = useState("");
  const [model, setModelState] = useState(DEFAULT_MODEL);
  const [workspaces, setWorkspaces] = useState<WorkspaceEntry[]>([]);
  const wsId = useRef("");
  const callChanged = useRef(false);

  // both savers keep their unsaved edits in one browser backup per Workspace
  const savers = useRef<{ ws?: { unsaved: () => Patch }; agent?: { unsaved: () => Patch } }>({});
  // true while there are unsaved edits the browser refused to keep (private mode, C23)
  const unprotected = useRef(false);
  const keepUnsaved = useCallback((failed?: boolean) => {
    if (!wsId.current) return;
    const u = { ws: savers.current.ws?.unsaved() || {}, agent: savers.current.agent?.unsaved() || {} };  // prettier-ignore
    const empty = !Object.keys(u.ws).length && !Object.keys(u.agent).length;
    const kept = writeStorage(unsavedKey(wsId.current), empty ? "" : JSON.stringify(u));
    unprotected.current = !kept && !empty;
    if (unprotected.current && failed)
      report(ERROR_KEYS.storage, "This browser does not keep your unsaved edits", new Error(STORAGE_REFUSED));  // prettier-ignore
    else if (!unprotected.current) dismiss(ERROR_KEYS.storage);
  }, [report, dismiss]);

  // leaving or reloading would lose edits the browser could not keep: the browser asks first
  useEffect(() => {
    const warn = (e: BeforeUnloadEvent) => {
      if (!unprotected.current) return;
      e.preventDefault();
      e.returnValue = "";
    };
    window.addEventListener("beforeunload", warn);
    return () => window.removeEventListener("beforeunload", warn);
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
  const { queue: queueWs, flush: flushWs, forget: forgetWs } = wsSaver;
  const { queue: queueAgent, forget: forgetAgent, flush: flushAgent } = agentSaver;
  const latestWs = useLatest(ws);
  const role = workspaces.find((w) => w.id === ws?.id)?.role ?? null;
  // a viewer, or a member removed while the Workspace was open (no role any more)
  const readOnly = role === "viewer" || (!!ws && role === null);
  const latestReadOnly = useLatest(readOnly);

  useEffect(() => {
    const stored = readStorage(MODEL_KEY);
    setModelState(stored || DEFAULT_MODEL);
    if (stored && stored !== DEFAULT_MODEL) {
      // a saved model the backend no longer offers (e.g. blocked by the OpenRouter guardrail)
      // C12: the shared hook reports a failure, and its Retry checks again
      attempt(ERROR_KEYS.savedModel, "Your chosen model could not be checked", async () => {
        const r = await api<{ models: { key: string }[] }>("/api/models");
        if (!r.models.some((m) => m.key === stored)) {
          setModelState(DEFAULT_MODEL);
          writeStorage(MODEL_KEY, DEFAULT_MODEL);
        }
      });
    }
    // an old `?ws=` link opens nothing any more (ticket 07): drop it from the address
    if (new URLSearchParams(window.location.search).has("ws")) {
      window.history.replaceState(null, "", window.location.pathname);
    }
    // a share link (ticket 09) joins and then opens its Workspace: load none before (a new user
    // would otherwise get an empty first Workspace that could open instead of the shared one)
    if (window.location.pathname === JOIN_PATH) return;
    (async () => {
      try {
        const list = await myWorkspaces();
        const loaded = await api<Workspace>(`/api/workspaces/${list[0].id}`);
        setWorkspaces(list);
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
      if (!cur || latestReadOnly.current) return;
      if (patch.target !== undefined && patch.target !== cur.target) callChanged.current = true;
      setWs((w) => w && { ...w, ...patch });
      queueWs(cur.id, patch, callChanged.current ? 0 : 500);
    },
    [queueWs, latestWs, latestReadOnly],
  );

  const saveAgentData = useCallback(
    (patch: Patch, delay = 0) => {
      if (latestReadOnly.current) return;
      setWs((cur) => cur && { ...cur, agent_data: { ...cur.agent_data, ...patch } });
      if (wsId.current) queueAgent(wsId.current, patch, delay);
    },
    [queueAgent, latestReadOnly],
  );

  const applyAgentResult = useCallback(
    (agentData: Patch) => {
      forgetAgent(Object.keys(agentData));
      setWs((cur) => cur && { ...cur, agent_data: { ...cur.agent_data, ...agentData } });
    },
    [forgetAgent],
  );

  const applyWorkspaceResult = useCallback(
    (patch: Partial<Workspace>) => {
      forgetWs(Object.keys(patch));
      setWs((cur) => cur && { ...cur, ...patch });
    },
    [forgetWs],
  );

  const setModel = useCallback((m: string) => {
    setModelState(m);
    writeStorage(MODEL_KEY, m);
  }, []);

  /** Send pending edits now; true when nothing is left unsaved. */
  const saveAll = useCallback(async (): Promise<boolean> => {
    if (!wsId.current) return true;
    await Promise.all([flushWs(wsId.current), flushAgent(wsId.current)]);
    const left = { ...savers.current.ws?.unsaved(), ...savers.current.agent?.unsaved() };
    return !Object.keys(left).length;
  }, [flushWs, flushAgent]);

  const saveNow = useCallback(
    async (w: Workspace, patch: Partial<Workspace>) => {
      if (!latestReadOnly.current) await sendWorkspace(w.id, patch);
    },
    [latestReadOnly],
  );

  const openWorkspace = useCallback(
    async (id: string) => {
      await saveAll(); // unsaved edits that still fail stay in this browser's backup
      await api<Workspace>(`/api/workspaces/${id}`); // marks it as the latest opened
      window.location.reload();
    },
    [saveAll],
  );

  const createWorkspace = useCallback(
    async (name: string) => {
      await saveAll();
      await api<Workspace>("/api/workspaces", { method: "POST", body: JSON.stringify({ name }) });
      window.location.reload(); // the newest Workspace is the latest opened
    },
    [saveAll],
  );

  // C28: the role can change while the Workspace is open (an owner changes it, a share link
  // raises it). Reload the list, and with it the role, when the backend refuses a request and
  // when the user comes back to this tab, so the screens follow the new role without a reload.
  useEffect(() => {
    let loading = false;
    const refresh = async () => {
      if (loading || !wsId.current) return;
      loading = true;
      try {
        const list = await api<WorkspaceEntry[]>("/api/workspaces");
        const current = latestWs.current?.name;
        // keep the name typed here (it may not be saved yet)
        setWorkspaces(list.map((w) => (w.id === wsId.current && current !== undefined ? { ...w, name: current } : w)));  // prettier-ignore
        dismiss(ERROR_KEYS.role);
      } catch (e) {
        report(ERROR_KEYS.role, "Your role in this Workspace could not be checked", e, refresh);
      } finally {
        loading = false;
      }
    };
    const onVisible = () => {
      if (document.visibilityState === "visible") refresh();
    };
    window.addEventListener(FORBIDDEN_EVENT, refresh);
    window.addEventListener("focus", refresh);
    document.addEventListener("visibilitychange", onVisible);
    return () => {
      window.removeEventListener(FORBIDDEN_EVENT, refresh);
      window.removeEventListener("focus", refresh);
      document.removeEventListener("visibilitychange", onVisible);
    };
  }, [latestWs, report, dismiss]);

  // a renamed Workspace shows its new name in the menu at once
  const name = ws?.name;
  useEffect(() => {
    if (name === undefined) return;
    setWorkspaces((list) => list.map((w) => (w.id === wsId.current ? { ...w, name } : w)));
  }, [name]);

  return (
    <WorkspaceContext.Provider
      value={{ ws, error, update, setLocal: setWs, saveAgentData, applyAgentResult, applyWorkspaceResult, model, setModel, workspaces, openWorkspace, createWorkspace, saveAll, saveNow, role, readOnly }}  // prettier-ignore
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

/** After a Workspace is deleted: its unsaved-edit backup leaves the browser too (ticket 10). */
export function forgetWorkspaceLocally(id: string) {
  writeStorage(unsavedKey(id), "");
}

/** On sign-out: this app's data leaves the browser (unsaved-edit backups, chosen model). */
export function clearAppStorage() {
  try {
    const keys = Object.keys(window.localStorage).filter((k) => k.startsWith("eu-agents."));
    keys.forEach((k) => window.localStorage.removeItem(k));
  } catch {
    return; // storage refused (private mode): nothing was stored
  }
}

/** 'Name (country)', or for an unnamed partner a label from its role, as the backend writes it
 * (C67): 'Partner N' with N its beneficiary number (the budget's "No"), 'Affiliated entity of
 * <its beneficiary>' or 'Associated partner N', each followed by ' (country)'. */
export function partnerLabel(partners: Workspace["partners"], i: number): string {
  const country = (partners[i].country || "").trim();
  const label = shortPartnerLabel(partners, i);
  return country ? `${label} (${country})` : label;
}

/** The partner's label without its country (C67). */
export function shortPartnerLabel(partners: Workspace["partners"], i: number): string {
  const p = partners[i];
  const name = (p.name || "").trim();
  if (name) return name;
  const role = p.role || "beneficiary";
  const position = (ids: number[]) => Math.max(ids.indexOf(p.id), 0) + 1;
  if (role === "associated") {
    return `Associated partner ${position(partners.filter((x) => x.role === "associated").map((x) => x.id))}`;
  }
  if (role === "affiliated") {
    const of = partners.findIndex((x) => x.id === p.affiliated_to && (x.role || "beneficiary") === "beneficiary");  // prettier-ignore
    if (of < 0) return "Affiliated entity";
    const siblings = partners
      .filter((x) => x.role === "affiliated" && x.affiliated_to === p.affiliated_to && !(x.name || "").trim())
      .map((x) => x.id);
    const n = siblings.length > 1 ? ` ${position(siblings)}` : "";
    return `Affiliated entity${n} of ${shortPartnerLabel(partners, of)}`;
  }
  return `Partner ${position(partners.filter((x) => (x.role || "beneficiary") === "beneficiary").map((x) => x.id))}`;
}
