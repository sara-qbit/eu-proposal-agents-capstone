"use client";

// Search Horizon Projects: port of the mockup's search values (renderVals) onto the Search Agent API.

import { useRouter } from "next/navigation";
import { useCallback, useEffect, useLayoutEffect, useRef, useState } from "react";
import { api, formatUsage, type Call, type SearchResponse, type Workspace } from "@/lib/api";
import { ERROR_KEYS } from "@/lib/errorKeys";
import { useErrors } from "@/lib/errors";
import ReadOnlyArea from "@/components/ReadOnlyArea";
import SavedCalls from "@/components/SavedCalls";
import SavePageBar from "@/components/SavePageBar";
import { useReportedLoad } from "@/lib/useReportedLoad";
import { useWorkspace } from "@/lib/workspace";
import SearchView from "@/views/SearchView";

const PROGS = [
  { code: "H2020", name: "Horizon 2020 Framework Programme" },
  { code: "DIGITAL", name: "Digital Europe Programme" },
  { code: "CEF", name: "Connecting Europe Facility (CEF)" },
];
const FULL: Record<string, string> = {
  RIA: "Research & Innovation",
  IA: "Innovation Action",
  CSA: "Coordination & Support",
};
const CLUSTER_NAMES: Record<string, string> = {
  "1": "Health",
  "2": "Culture, Creativity & Inclusive Society",
  "3": "Civil Security for Society",
  "4": "Digital, Industry & Space",
  "5": "Climate, Energy & Mobility",
  "6": "Food, Bioeconomy & Environment",
};

export default function SearchPage() {
  const { ws, update, model, saveNow, readOnly } = useWorkspace();
  const { report, dismiss } = useErrors();
  const router = useRouter();
  const [result, setResult] = useState<SearchResponse | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const started = useRef(false);
  const requestId = useRef(0);
  // Retry runs the latest search (set after render, below)
  const runRef = useRef<(current: Workspace) => Promise<void>>(async () => undefined);

  const run = useCallback(
    async (current: Workspace) => {
      if (readOnly) return; // a search is an Action: viewers cannot run it (ticket 08)
      const id = ++requestId.current; // only the latest search may set the results
      setLoading(true);
      setError("");
      try {
        await saveNow(current, { search: current.search, partners: current.partners });
        const r = await api<SearchResponse>(`/api/workspaces/${current.id}/search`, {
          method: "POST",
          body: JSON.stringify({ model }),
        });
        if (id === requestId.current) {
          setResult(r);
          dismiss(ERROR_KEYS.search);
        }
      } catch (e) {
        if (id === requestId.current) {
          setError(e instanceof Error ? e.message : String(e));
          report(ERROR_KEYS.search, "The search did not finish", e, () => runRef.current(current));
        }
      } finally {
        if (id === requestId.current) setLoading(false);
      }
    },
    [model, report, dismiss, saveNow, readOnly],
  );
  useLayoutEffect(() => {
    runRef.current = run;
  });

  useEffect(() => {
    if (ws && !started.current) {
      started.current = true;
      run(ws);
    }
  }, [ws, run]);

  // Filters re-run the search (debounced) once results exist.
  const filterKey = ws
    ? JSON.stringify([ws.search.cluster, ws.search.types, ws.search.progs, ws.search.only_eligible])
    : "";
  const lastFilter = useRef("");
  useEffect(() => {
    if (!ws || !started.current) return;
    if (!lastFilter.current) {
      lastFilter.current = filterKey;
      return;
    }
    if (filterKey === lastFilter.current) return;
    lastFilter.current = filterKey;
    const t = setTimeout(() => run(ws), 400);
    return () => clearTimeout(t);
  }, [filterKey, ws, run]);

  // the saved list follows the saves (after they reach the backend)
  const savedKey = ws ? JSON.stringify(ws.saved) : "";
  const saved = useReportedLoad<Call[]>(
    ERROR_KEYS.savedCalls,
    "The saved calls could not be loaded",
    async () => {
      const w = ws!;
      await saveNow(w, { saved: w.saved });
      return api<Call[]>(`/api/workspaces/${w.id}/saved-calls`);
    },
    [ws?.id, savedKey],
    { delay: 300, enabled: !!ws },
  );

  if (!ws) return <main style={{ flex: 1, padding: "40px 32px" }}>Loading…</main>;

  /** Check a call on Eligibility Criteria; the Workspace keeps its call until Save there. */
  const proceed = (id: string) => router.push(`/eligibility?call=${encodeURIComponent(id)}`);
  const s = ws.search;
  const setSearch = (patch: Partial<Workspace["search"]>) =>
    update({ search: { ...s, ...patch } });
  const countries = Array.from(
    new Set(ws.partners.map((p) => (p.country || "").trim()).filter(Boolean)),
  );
  const cards = result?.cards || [];
  const anyFallback = !!result?.fallback;

  const results = cards.map((card) => {
    const c = card.call;
    const score = card.score;
    return {
      score: score ?? "",
      hasScore: score !== null && score !== undefined,
      high: score !== null && score >= 80,
      mid: score !== null && score < 80,
      progCode: c.programme,
      type: c.action_type || "—",
      hasCluster: !!c.cluster,
      cluster: c.cluster,
      clusterName: CLUSTER_NAMES[c.cluster] || "",
      title: c.title,
      url: c.url,
      idLine:
        (c.source === "example" ? "Example call" : c.id) +
        (c.status !== "Closed" ? ` · ${c.status}` : ""),
      why: card.why,
      deadline: c.deadline_text || "see topic",
      budget: c.budget_text || "Budget: see topic ·",
      ok: card.eligibility.ok,
      notOk: !card.eligibility.ok && !card.eligibility.closed,
      closed: card.eligibility.closed,
      issue: card.eligibility.issue,
      saved: card.saved || !!ws.saved[c.id],
      unsaved: !(card.saved || ws.saved[c.id]),
      toggleSave: () => update({ saved: { ...ws.saved, [c.id]: !ws.saved[c.id] } }),
      check: () => proceed(c.id),
    };
  });

  const v = {
    isSearch: true,
    savedSection: (
      <SavedCalls
        calls={(saved.data || []).filter((c) => ws.saved[c.id])}
        note={saved.loading ? "Loading the saved calls…" : saved.error}
        onProceed={proceed}
        onRemove={(id) => update({ saved: { ...ws.saved, [id]: false } })}
      />
    ),
    query: s.query,
    extra: s.extra,
    cluster: s.cluster,
    onQuery: (e: React.ChangeEvent<HTMLInputElement>) => setSearch({ query: e.target.value }),
    onQueryKey: (e: React.KeyboardEvent<HTMLInputElement>) => {
      if (e.key === "Enter") run(ws);
    },
    onExtra: (e: React.ChangeEvent<HTMLTextAreaElement>) => setSearch({ extra: e.target.value }),
    onCluster: (e: React.ChangeEvent<HTMLSelectElement>) => setSearch({ cluster: e.target.value }),
    programmes: PROGS.map((p) => {
      const on = !!s.progs[p.code];
      return {
        name: p.name,
        on,
        off: !on,
        toggle: () => setSearch({ progs: { ...s.progs, [p.code]: !on } }),
      };
    }),
    typePills: ["RIA", "IA", "CSA"].map((t) => ({
      label: t,
      full: FULL[t],
      on: !!s.types[t],
      off: !s.types[t],
      toggle: () => setSearch({ types: { ...s.types, [t]: !s.types[t] } }),
    })),
    onlyEligible: s.only_eligible,
    onOnlyEligible: (e: React.ChangeEvent<HTMLInputElement>) =>
      setSearch({ only_eligible: e.target.checked }),
    consortiumSummary:
      ws.partners.length +
      (ws.partners.length === 1 ? " partner" : " partners") +
      (countries.length ? " from " + countries.join(", ") : "") +
      ".",
    results,
    empty: !loading && !!result && results.length === 0,
    countLabel: loading && !result
      ? "Searching…"
      : results.length === 1
        ? "1 call matches"
        : `${results.length} calls match`,
    subtitle: anyFallback
      ? "Example calls (the EU Portal is not reachable) · ranked by match"
      : `Live calls from the EU Funding & Tenders Portal · ranked by match${
          result && result.total > results.length ? ` · top ${results.length} of ${result.total}` : ""
        }`,
    loading,
    notice: error || result?.notice || "",
    usageLabel: formatUsage(result?.usage),
    runSearch: () => run(ws),
    reset: () =>
      update({
        search: {
          query: "",
          extra: "",
          progs: {},
          cluster: "all",
          only_eligible: false,
          types: { RIA: true, IA: true, CSA: true },
        },
      }),
    goElig: (e?: React.MouseEvent) => {
      e?.preventDefault();
      router.push("/eligibility");
    },
  };
  return (
    <div style={{ display: "flex", flex: 1, flexDirection: "column" }}>
      <ReadOnlyArea>
        <SearchView v={v} />
      </ReadOnlyArea>
      <SavePageBar />
    </div>
  );
}
