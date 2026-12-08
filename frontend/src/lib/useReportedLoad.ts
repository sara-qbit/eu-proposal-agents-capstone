"use client";

// Shared error handling for loads and one-off steps (ticket 06): load, report the error with a
// Retry, clear it on success. Before, every component repeated this shape by hand.

import { useCallback, useEffect, useLayoutEffect, useRef, useState, type DependencyList } from "react";  // prettier-ignore
import type { ErrorKey } from "./errorKeys";
import { useErrors } from "./errors";

/** A ref that always holds the latest value, updated after render (never during it). */
export function useLatest<T>(value: T) {
  const ref = useRef(value);
  useLayoutEffect(() => {
    ref.current = value;
  });
  return ref;
}

type LoadOptions = {
  /** Wait this long after the last change before loading (debounce), in ms. */
  delay?: number;
  /** Load again every `poll` ms; a failure shows once and clears when the backend answers. */
  poll?: number;
  /** False skips loading (e.g. no workspace yet). */
  enabled?: boolean;
};

/**
 * Loads data whenever `deps` change and reports a failure under `key` with a Retry that loads
 * again; a later success clears the error. A load overtaken by a newer one is dropped. The toast
 * outlives the component: after it unmounts, a load still reports or clears its error, and Retry
 * still loads (without showing the data).
 */
export function useReportedLoad<T>(
  key: ErrorKey,
  title: string,
  load: () => Promise<T>,
  deps: DependencyList,
  { delay = 0, poll, enabled = true }: LoadOptions = {},
) {
  const { report, dismiss } = useErrors();
  const [data, setData] = useState<T | null>(null);
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);
  const [reload, setReload] = useState(0);
  const latest = useLatest({ load, key, title, report, dismiss });
  const mounted = useRef(true);
  useEffect(() => {
    mounted.current = true;
    return () => {
      mounted.current = false;
    };
  }, []);

  const retry = useCallback(function retry(): void {
    if (mounted.current) {
      setReload((n) => n + 1);
      return;
    }
    const l = latest.current;
    l.load().then(
      () => l.dismiss(l.key),
      (e) => l.report(l.key, l.title, e, retry),
    );
  }, [latest]);

  useEffect(() => {
    if (!enabled) {
      setLoading(false);
      return;
    }
    let overtaken = false; // a newer load runs (an unmount does not count)
    const run = async () => {
      setLoading(true);
      try {
        const value = await latest.current.load();
        if (overtaken && mounted.current) return;
        setData(value);
        setError("");
        dismiss(key);
      } catch (e) {
        if (overtaken && mounted.current) return;
        setError(e instanceof Error ? e.message : String(e));
        report(key, title, e, retry);
      } finally {
        if (!overtaken) setLoading(false);
      }
    };
    const timer = setTimeout(run, delay);
    const interval = poll ? setInterval(run, poll) : undefined;
    return () => {
      overtaken = true;
      clearTimeout(timer);
      clearInterval(interval);
    };
    // `deps` are the caller's: the hook reloads when they change
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [...deps, enabled, reload, key, title, delay, poll, report, dismiss, retry]);

  return { data, setData, error, loading, retry };
}

/** What a step returns when a newer step overtook it: it neither reports nor clears (C68). */
export const OVERTAKEN = Symbol("overtaken");

/**
 * Runs one-off steps (a refresh, a delete, an edit): a failure is reported under `key` with a
 * Retry that runs the step again; a success clears it. Resolves to undefined on failure. A step
 * a newer one overtook returns `OVERTAKEN`, so it cannot clear the newer step's error.
 */
export function useReportedStep() {
  const { report, dismiss } = useErrors();
  return useCallback(
    function attempt<T>(key: ErrorKey, title: string, step: () => Promise<T | typeof OVERTAKEN>): Promise<T | undefined> {  // prettier-ignore
      return step().then(
        (value) => {
          if (value === OVERTAKEN) return undefined;
          dismiss(key);
          return value;
        },
        (e) => {
          report(key, title, e, () => attempt(key, title, step));
          return undefined;
        },
      );
    },
    [report, dismiss],
  );
}
