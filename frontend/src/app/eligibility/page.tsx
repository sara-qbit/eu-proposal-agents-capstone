"use client";

// Eligibility Criteria: the Eligibility-Checker Agent ✅ (rule-based) via the backend.

import { useRouter } from "next/navigation";
import { api, type EligibilityResponse, type Partner } from "@/lib/api";
import { ERROR_KEYS } from "@/lib/errorKeys";
import { useReportedLoad } from "@/lib/useReportedLoad";
import ReadOnlyArea from "@/components/ReadOnlyArea";
import { partnerLabel, useWorkspace } from "@/lib/workspace";
import EligView from "@/views/EligView";

const GEP_TYPES = new Set(["HE", "RES", "PUB"]);

export default function EligibilityPage() {
  const { ws, update, model, saveNow } = useWorkspace();
  const router = useRouter();

  const key = ws ? JSON.stringify([ws.target, ws.partners]) : "";
  const check = useReportedLoad(
    ERROR_KEYS.eligibility,
    "The eligibility check did not finish",
    async () => {
      const w = ws!;
      await saveNow(w, { target: w.target, partners: w.partners });
      const [elig, opts] = await Promise.all([
        api<EligibilityResponse>(`/api/workspaces/${w.id}/eligibility?model=${encodeURIComponent(model)}`),  // prettier-ignore
        api<{ id: string; label: string }[]>(`/api/workspaces/${w.id}/targets`),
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

  const result = data?.result;
  const callOptions = options.filter((o) => !o.id.startsWith("gen-"));
  const v = {
    isElig: true,
    target: ws.target,
    callOptions,
    onTarget: (e: React.ChangeEvent<HTMLSelectElement>) => update({ target: e.target.value }),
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
