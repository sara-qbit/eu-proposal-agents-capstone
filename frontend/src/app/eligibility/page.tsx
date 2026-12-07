"use client";

// Eligibility Criteria: the Eligibility-Checker Agent ✅ (rule-based) via the backend.
// The call being checked (from "Proceed" on Search, or chosen here) becomes the Workspace's call
// only when the user clicks Save at the bottom, with the Workspace's name (user request).

import { useRouter } from "next/navigation";
import { useEffect, useState } from "react";
import { api, type EligibilityResponse, type Partner, type Workspace } from "@/lib/api";
import { ERROR_KEYS } from "@/lib/errorKeys";
import { useReportedLoad, useReportedStep } from "@/lib/useReportedLoad";
import ReadOnlyArea from "@/components/ReadOnlyArea";
import SaveCallBar from "@/components/SaveCallBar";
import { partnerLabel, useWorkspace } from "@/lib/workspace";
import EligView from "@/views/EligView";

const GEP_TYPES = new Set(["HE", "RES", "PUB"]);

export default function EligibilityPage() {
  const { ws, update, model, saveNow, setLocal } = useWorkspace();
  const router = useRouter();
  const attempt = useReportedStep();
  const [chosen, setChosen] = useState<string | null>(null); // null: the Workspace's call
  const [saving, setSaving] = useState(false);
  useEffect(() => {
    const call = new URLSearchParams(window.location.search).get("call");
    if (call) setChosen(call); // read the address once, after the first render
  }, []);
  const target = chosen ?? ws?.target ?? "";
  const ask = `call=${encodeURIComponent(target)}`;

  const key = ws ? JSON.stringify([target, ws.partners]) : "";
  const check = useReportedLoad(
    ERROR_KEYS.eligibility,
    "The eligibility check did not finish",
    async () => {
      const w = ws!;
      await saveNow(w, { partners: w.partners });
      const [elig, opts] = await Promise.all([
        api<EligibilityResponse>(`/api/workspaces/${w.id}/eligibility?model=${encodeURIComponent(model)}&${ask}`),  // prettier-ignore
        api<{ id: string; label: string }[]>(`/api/workspaces/${w.id}/targets?${ask}`),
      ]);
      return { elig, opts };
    },
    [key, model],
    { delay: 350, enabled: !!ws },
  );
  const data = check.data?.elig ?? null;
  const options = check.data?.opts ?? [];
  const { loading, error } = check;

  if (!ws) return <main style={{ flex: 1, padding: "40px 32px" }}>Loading…</main>;

  const partners = ws.partners;
  const setPartners = (list: Partner[]) => update({ partners: list });
  const upd = (id: number, field: keyof Partner, value: unknown) =>
    setPartners(partners.map((p) => (p.id === id ? { ...p, [field]: value } : p)));
  const nextId = partners.reduce((m, p) => Math.max(m, p.id), 0) + 1;

  const rows = partners.map((p, i) => ({
    ...p,
    num: i + 1,
    label: partnerLabel(partners, i),
    needsGep: GEP_TYPES.has(p.type) && p.status !== "OTHER",
    onName: (e: React.ChangeEvent<HTMLInputElement>) => upd(p.id, "name", e.target.value),
    onCountry: (e: React.ChangeEvent<HTMLInputElement>) => upd(p.id, "country", e.target.value),
    onStatus: (e: React.ChangeEvent<HTMLSelectElement>) => upd(p.id, "status", e.target.value),
    onType: (e: React.ChangeEvent<HTMLSelectElement>) => upd(p.id, "type", e.target.value),
    onGep: (e: React.ChangeEvent<HTMLInputElement>) => upd(p.id, "gep", e.target.checked),
    remove: () => setPartners(partners.filter((x) => x.id !== p.id)),
  }));

  const save = async (name: string) => {
    setSaving(true);
    const fresh = await attempt(ERROR_KEYS.saveCall, "The call could not be saved", async () => {
      await saveNow(ws, { target, name });
      return api<Workspace>(`/api/workspaces/${ws.id}`); // the call's own agent results
    });
    if (fresh) {
      setLocal(fresh);
      setChosen(null);
    }
    setSaving(false);
  };

  const result = data?.result;
  const callOptions = options.filter((o) => !o.id.startsWith("gen-"));
  const v = {
    isElig: true,
    target,
    callOptions,
    onTarget: (e: React.ChangeEvent<HTMLSelectElement>) => setChosen(e.target.value),
    saveSection: (
      <SaveCallBar
        key={ws.name}
        workspaceName={ws.name}
        callTitle={data?.target_id === target ? data.title : ""}
        saved={target === ws.target}
        busy={saving}
        onSave={save}
      />
    ),
    targetTitle: data?.title || (loading ? "Reading the call…" : ""),
    targetMeta: error || data?.meta || "",
    modelNotice: data?.model_notice || "",
    targetUrl: data?.call?.url || "",
    targetExample: data?.call?.source === "example",
    conditions: (data?.conditions || []).map((t) => ({ text: t })),
    partners: rows,
    addPartner: () =>
      setPartners([
        ...partners,
        { id: nextId, name: "", country: "", status: "MS", type: "SME", gep: false },
      ]),
    checks: (result?.checks || []).map((c) => ({
      title: c.title,
      detail: c.detail,
      pass: c.status === "pass",
      fail: c.status === "fail",
      warn: c.status === "warn",
    })),
    allPass: !!result?.ok,
    notPass: !!result && !result.ok && !result.closed,
    targetClosed: !!result?.closed,
    goSearch: (e?: React.MouseEvent) => {
      e?.preventDefault();
      router.push("/search");
    },
  };
  return (
    <div style={{ display: "flex", flex: 1, flexDirection: "column" }}>
      <ReadOnlyArea>
        <EligView v={v} />
      </ReadOnlyArea>
    </div>
  );
}
