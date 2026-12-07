"use client";

// 🧾 Financial Administration/Budget (ticket 14): the budget part of the proposal form, in its
// order: 1 General information, 2 Participants (with administrative data), 3 Budget for the
// proposal, 4 D. Other cost categories. The Planner 🗺️ computes every amount (budget.py);
// personnel, subcontracting and purchase costs come from the section 3 tables.

import type { Partner, PartnerBudget } from "@/lib/api";
import { useWorkspace } from "@/lib/workspace";
import FinView from "@/views/plan/FinView";
import { euro, type BudgetRow, type Money } from "./model";
import { usePlanning } from "./PlanningContext";

export const OTHER_COSTS = [
  { key: "d1", label: "D.1 Financial support to third parties" },
  { key: "d2", label: "D.2 Internally invoiced goods and services" },
  { key: "d3", label: "D.3 Transnational access to research infrastructures" },
  { key: "d4", label: "D.4 Virtual access to research infrastructures" },
  { key: "d5", label: "D.5 PCP/PPI procurement costs" },
  { key: "d6", label: "D.6 Euratom Cofund staff mobility costs" },
  { key: "d7", label: "D.7 ERC additional funding" },
  { key: "d8", label: "D.8 ERC additional funding (subcontracting, FSTP and internally invoiced goods and services)" },  // prettier-ignore
] as const;
type OtherKey = (typeof OTHER_COSTS)[number]["key"];
const ROLE = { beneficiary: "", affiliated: "Affiliated entity", associated: "Associated partner" };
const MONEY: (keyof Money)[] = ["a1", "b", "c1", "c2", "c3", "d", "e", "h", "l", "m", "o", "q", "r", "s", "own_contribution"];  // prettier-ignore
const TITLE_MAX = 200;

const amount = (value: string) => Math.max(0, Number(value) || 0);
/** An optional amount: empty means "calculated for you" (null). */
const optional = (value: string) => (value.trim() === "" ? null : amount(value));

export default function FinTab() {
  const { ws, planner } = usePlanning();
  const { update } = useWorkspace();
  const b = planner?.budget;
  const own = (id: number): PartnerBudget => ws.budget[String(id)] || {};
  const setOwn = (id: number, patch: PartnerBudget) =>
    update({ budget: { ...ws.budget, [String(id)]: { ...own(id), ...patch } } });
  const setPartner = (id: number, patch: Partial<Partner>) =>
    update({ partners: ws.partners.map((p) => (p.id === id ? { ...p, ...patch } : p)) });
  const input = (handler: (value: string) => void) => (e: React.ChangeEvent<HTMLInputElement | HTMLSelectElement | HTMLTextAreaElement>) => handler(e.target.value);  // prettier-ignore

  const fmt = (m: Money) => Object.fromEntries(MONEY.map((k) => [`${k}Fmt`, euro(m[k])]));
  const rows = (b?.rows || []).map((r: BudgetRow) => {
    const o = own(r.id);
    const partner = ws.partners.find((p) => p.id === r.id);
    return {
      ...r,
      ...fmt(r),
      noText: r.no ?? "",
      roleText: ROLE[r.role] || "",
      uText: r.crossed ? "" : `${r.u}%`,
      pmText: `${r.person_months.toLocaleString("en-US")} person-months`,
      type: partner?.type || "HE",
      onType: input((v) => setPartner(r.id, { type: v as Partner["type"] })),
      pic: o.pic || "",
      onPic: input((v) => setOwn(r.id, { pic: v })),
      onSme: (e: React.ChangeEvent<HTMLInputElement>) => setOwn(r.id, { sme: e.target.checked }),
      onNonprofit: (e: React.ChangeEvent<HTMLInputElement>) => setOwn(r.id, { nonprofit: e.target.checked }),  // prettier-ignore
      rateValue: o.rate || "",
      onRate: input((v) => setOwn(r.id, { rate: amount(v) })),
      requestedValue: o.requested ?? "",
      onRequested: input((v) => setOwn(r.id, { requested: optional(v) })),
      incomeValue: o.income || "",
      onIncome: input((v) => setOwn(r.id, { income: amount(v) })),
      contributionsValue: o.contributions || "",
      onContributions: input((v) => setOwn(r.id, { contributions: amount(v) })),
      ownValue: o.own ?? "",
      onOwn: input((v) => setOwn(r.id, { own: optional(v) })),
      others: OTHER_COSTS.map((c) => ({
        ...c,
        value: o.other?.[c.key as OtherKey] || "",
        onChange: input((v) => setOwn(r.id, { other: { ...o.other, [c.key]: amount(v) } })),
        fmt: euro(r.other[c.key] || 0),
      })),
    };
  });
  const totalOthers = OTHER_COSTS.map((c) => euro((b?.rows || []).reduce((sum, r) => sum + (r.other[c.key] || 0), 0)));  // prettier-ignore
  const g = b?.general;
  const v = {
    loading: !b,
    closed: !!b?.closed,
    open: !!b && !b.closed,
    indirect: b?.indirect ?? 25,
    topic: g?.topic || "Pick a specific call above",
    action: g?.action || "—",
    call: g?.call || "—",
    mga: g?.mga || "—",
    acronym: ws.acronym || "",
    onAcronym: input((v) => update({ acronym: v })),
    title: ws.title || "",
    onTitle: input((v) => update({ title: v.slice(0, TITLE_MAX) })),
    titleCount: `${(ws.title || "").length}/${TITLE_MAX}`,
    rows,
    total: b ? fmt(b.total) : {},
    totalOthers,
    otherCosts: OTHER_COSTS,
    totalCostsFmt: euro(b?.total.h || 0),
    totalEuFmt: euro(b?.total.m || 0),
    ownShareFmt: euro(b?.total.own_contribution || 0),
    budgetOk: b?.within_call ?? true,
    budgetOver: b ? !b.within_call : false,
    budgetMsg: b?.call_msg || "",
    warnings: b?.warnings || [],
  };
  return <FinView v={v} />;
}
