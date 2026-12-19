"use client";

// Eligibility Criteria: the Eligibility-Checker Agent ✅ (rule-based) via the backend.
// The call being checked (from "Proceed" on Search, or chosen here) becomes the Workspace's call
// only when the user clicks Save at the bottom, with the Workspace's name (user request).

import { useRouter } from "next/navigation";
import { useEffect, useState } from "react";
import { api, loadCall, type Partner, type Workspace } from "@/lib/api";
import { ERROR_KEYS } from "@/lib/errorKeys";
import { useReportedLoad, useReportedStep } from "@/lib/useReportedLoad";
import ReadOnlyArea from "@/components/ReadOnlyArea";
import SaveCallBar from "@/components/SaveCallBar";
import { partnerLabel, shortPartnerLabel, useWorkspace } from "@/lib/workspace";
import EligView from "@/views/EligView";
import { renumberEffort, type WorkPlanData } from "@/components/WorkPlanPanel";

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

  const key = ws ? JSON.stringify([target, ws.partners]) : "";
  const check = useReportedLoad(
    ERROR_KEYS.eligibility,
    "The eligibility check did not finish",
    async () => {
      const w = ws!;
      await saveNow(w, { partners: w.partners });
      return loadCall(w.id, model, target);
    },
    [key, model],
    { delay: 350, enabled: !!ws },
  );
  const data = check.data?.elig ?? null;
  const options = check.data?.options ?? [];
  const { loading } = check;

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
    unnamed: shortPartnerLabel(partners.map((x) => (x.id === p.id ? { ...x, name: "" } : x)), i), // C67
    needsGep: GEP_TYPES.has(p.type) && p.status !== "OTHER",
    onName: (e: React.ChangeEvent<HTMLInputElement>) => upd(p.id, "name", e.target.value),
    onCountry: (e: React.ChangeEvent<HTMLInputElement>) => upd(p.id, "country", e.target.value),
    onStatus: (e: React.ChangeEvent<HTMLSelectElement>) => upd(p.id, "status", e.target.value),
    onType: (e: React.ChangeEvent<HTMLSelectElement>) => upd(p.id, "type", e.target.value),
    onGep: (e: React.ChangeEvent<HTMLInputElement>) => upd(p.id, "gep", e.target.checked),
    skills: p.skills || "",
    onSkills: (e: React.ChangeEvent<HTMLTextAreaElement>) => upd(p.id, "skills", e.target.value),
    role: p.role || "beneficiary",
    isAffiliated: p.role === "affiliated",
    affiliatedTo: p.affiliated_to ?? ("" as const),
    beneficiaries: partners
      .map((x, j) => ({ id: x.id, label: partnerLabel(partners, j), role: x.role || "beneficiary" }))
      .filter((x) => x.id !== p.id && x.role === "beneficiary"),
    onRole: (e: React.ChangeEvent<HTMLSelectElement>) => {
      const role = e.target.value as Partner["role"];
      setPartners(partners.map((x) => (x.id === p.id ? { ...x, role, affiliated_to: role === "affiliated" ? x.affiliated_to ?? null : null } : x)));  // prettier-ignore
    },
    onAffiliatedTo: (e: React.ChangeEvent<HTMLSelectElement>) =>
      upd(p.id, "affiliated_to", e.target.value ? Number(e.target.value) : null),
    remove: () => {
      const rest = partners.filter((x) => x.id !== p.id);
      setPartners(rest);
      // C42: staff effort (3.1f) follows each partner to its new number, as the backend does
      // when it saves the partners; the removed partner's effort is set aside there
      const plan = ws.agent_data.work_plan as WorkPlanData | undefined;
      if (plan?.effort) {
        const effort = renumberEffort(plan.effort, partners.map((x) => x.id), rest.map((x) => x.id));  // prettier-ignore
        setLocal((w) => w && { ...w, partners: rest, agent_data: { ...w.agent_data, work_plan: { ...plan, effort } } });  // prettier-ignore
      }
    },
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
    targetMeta: data?.meta || "", // C20: an error shows once, in its toast (with Retry)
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
