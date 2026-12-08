// C14 (ticket 25): the shared load and step hooks carry the error handling of 8+ components.
// The error toasts are replaced by spies: the hooks' contract is when they report and dismiss.

import { act, renderHook } from "@testing-library/react";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { ERROR_KEYS } from "./errorKeys";
import { OVERTAKEN, useLatest, useReportedLoad, useReportedStep } from "./useReportedLoad";

const errors = vi.hoisted(() => ({ report: vi.fn(), dismiss: vi.fn() }));
vi.mock("./errors", () => ({ useErrors: () => errors }));

const KEY = ERROR_KEYS.search;

/** A promise the test settles by hand. */
function deferred<T>() {
  let resolve!: (v: T) => void;
  let reject!: (e: unknown) => void;
  const promise = new Promise<T>((res, rej) => {
    resolve = res;
    reject = rej;
  });
  return { promise, resolve, reject };
}

const flush = (ms = 0) => act(() => vi.advanceTimersByTimeAsync(ms));
const retryOf = (call: number) => errors.report.mock.calls[call][3] as () => unknown;

beforeEach(() => {
  vi.useFakeTimers();
  errors.report.mockReset();
  errors.dismiss.mockReset();
});
afterEach(() => vi.useRealTimers());

describe("useLatest", () => {
  it("holds the value of the latest render", () => {
    const { result, rerender } = renderHook(({ v }) => useLatest(v), { initialProps: { v: 1 } });
    rerender({ v: 2 });
    expect(result.current.current).toBe(2);
  });
});

describe("useReportedLoad", () => {
  it("shows the data and clears an earlier error when the load succeeds", async () => {
    const { result } = renderHook(() =>
      useReportedLoad(KEY, "Search failed", async () => "calls", []),
    );
    await flush();
    expect(result.current.data).toBe("calls");
    expect(result.current.loading).toBe(false);
    expect(errors.dismiss).toHaveBeenCalledWith(KEY);
    expect(errors.report).not.toHaveBeenCalled();
  });

  it("reports a failure with a Retry that loads again", async () => {
    const load = vi.fn().mockRejectedValueOnce(new Error("down")).mockResolvedValue("calls");
    const { result } = renderHook(() => useReportedLoad(KEY, "Search failed", load, []));
    await flush();
    expect(result.current.error).toBe("down");
    expect(errors.report).toHaveBeenCalledWith(
      KEY,
      "Search failed",
      expect.any(Error),
      expect.any(Function),
    );

    act(() => void retryOf(0)());
    await flush();
    expect(load).toHaveBeenCalledTimes(2);
    expect(result.current.data).toBe("calls");
    expect(result.current.error).toBe("");
    expect(errors.dismiss).toHaveBeenCalledWith(KEY);
  });

  it("waits for the last change before loading (debounce)", async () => {
    const load = vi.fn().mockResolvedValue("calls");
    const { rerender } = renderHook(
      ({ q }) => useReportedLoad(KEY, "Search failed", () => load(q), [q], { delay: 300 }),
      { initialProps: { q: "a" } },
    );
    await flush(100);
    rerender({ q: "ai" });
    await flush(100);
    rerender({ q: "ai health" });
    await flush(299);
    expect(load).not.toHaveBeenCalled();
    await flush(1);
    expect(load).toHaveBeenCalledTimes(1);
    expect(load).toHaveBeenCalledWith("ai health");
  });

  it("drops a load overtaken by a newer one", async () => {
    const slow = deferred<string>();
    const fast = deferred<string>();
    const answers: Record<string, Promise<string>> = { old: slow.promise, new: fast.promise };
    const { result, rerender } = renderHook(
      ({ q }) => useReportedLoad(KEY, "Search failed", () => answers[q], [q]),
      { initialProps: { q: "old" } },
    );
    await flush();
    rerender({ q: "new" });
    await flush();
    fast.resolve("new calls");
    await flush();
    slow.reject(new Error("old failure"));
    await flush();
    expect(result.current.data).toBe("new calls");
    expect(result.current.error).toBe("");
    expect(errors.report).not.toHaveBeenCalled();
  });

  it("polls, and a later answer clears a failure", async () => {
    const load = vi.fn().mockRejectedValueOnce(new Error("down")).mockResolvedValue("ok");
    const { result } = renderHook(() => useReportedLoad(KEY, "Health", load, [], { poll: 1000 }));
    await flush();
    expect(errors.report).toHaveBeenCalledTimes(1);
    await flush(1000);
    expect(load).toHaveBeenCalledTimes(2);
    expect(result.current.data).toBe("ok");
    expect(errors.dismiss).toHaveBeenCalledWith(KEY);
    await flush(1000);
    expect(load).toHaveBeenCalledTimes(3);
  });

  it("does not load while disabled", async () => {
    const load = vi.fn().mockResolvedValue("x");
    renderHook(() => useReportedLoad(KEY, "t", load, [], { enabled: false }));
    await flush(1000);
    expect(load).not.toHaveBeenCalled();
  });

  it("still reports after unmount, and Retry still loads (without showing data)", async () => {
    const pending = deferred<void>();
    const load = vi
      .fn()
      .mockImplementationOnce(async () => {
        await pending.promise;
        throw new Error("down");
      })
      .mockRejectedValueOnce(new Error("still down"))
      .mockResolvedValue("ok");
    const { unmount } = renderHook(() => useReportedLoad(KEY, "Save failed", load, []));
    await flush();
    unmount(); // the page closed while its load ran
    pending.resolve();
    await flush();
    expect(errors.report).toHaveBeenCalledTimes(1); // the toast outlives the component

    retryOf(0)();
    await flush();
    expect(load).toHaveBeenCalledTimes(2);
    expect(errors.report).toHaveBeenCalledTimes(2); // failed again: reported again, with Retry
    retryOf(1)();
    await flush();
    expect(load).toHaveBeenCalledTimes(3);
    expect(errors.dismiss).toHaveBeenLastCalledWith(KEY);
  });
});

describe("useReportedStep", () => {
  it("returns the step's value and clears its error", async () => {
    const { result } = renderHook(() => useReportedStep());
    await expect(result.current(KEY, "Delete failed", async () => 42)).resolves.toBe(42);
    expect(errors.dismiss).toHaveBeenCalledWith(KEY);
  });

  it("reports a failure with a Retry that runs the step again", async () => {
    const step = vi.fn().mockRejectedValueOnce(new Error("down")).mockResolvedValue("done");
    const { result } = renderHook(() => useReportedStep());
    await expect(result.current(KEY, "Delete failed", step)).resolves.toBeUndefined();
    expect(errors.report).toHaveBeenCalledWith(
      KEY,
      "Delete failed",
      expect.any(Error),
      expect.any(Function),
    );

    await expect(retryOf(0)()).resolves.toBe("done");
    expect(step).toHaveBeenCalledTimes(2);
    expect(errors.dismiss).toHaveBeenCalledWith(KEY);
  });

  it("a step a newer one overtook neither reports nor clears (OVERTAKEN, C68)", async () => {
    const { result } = renderHook(() => useReportedStep());
    await expect(result.current(KEY, "Search failed", async () => OVERTAKEN)).resolves.toBeUndefined();
    expect(errors.dismiss).not.toHaveBeenCalled();
    expect(errors.report).not.toHaveBeenCalled();
  });
});
