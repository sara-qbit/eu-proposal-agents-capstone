"use client";

// 🧾 Financial Administration/Budget (ticket 14): the budget part of the proposal form, in its
// order: 1 General information, 2 Participants (with administrative data), 3 Budget for the
// proposal, 4 D. Other cost categories. The Planner 🗺️ computes every amount (budget.py);
// personnel, subcontracting and purchase costs come from the section 3 tables.
// 5 Budget justification (ticket 15): the 🧭🤖 Project Manager Agent explains each main cost item
// (a partner's cost category); the amounts are the budget's own, the texts stay editable.

import { useState } from "react";
import type { Partner, PartnerBudget } from "@/lib/api";
import { useWorkspace } from "@/lib/workspace";
import FinView, { type MoneyFmt } from "@/views/plan/FinView";
import { euro, type BudgetRow, type CostItem, type Justification, type Money } from "./model";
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
  const { ws, planner, agent, applyResult, data, editAgentData, saveLatest } = usePlanning();
  const { update, saveAll } = useWorkspace();
  const b = planner?.budget;
  const own = (id: number): PartnerBudget => ws.budget[String(id)] || {};
  const setOwn = (id: number, patch: PartnerBudget) =>
    update({ budget: { ...ws.budget, [String(id)]: { ...own(id), ...patch } } });
  const setPartner = (id: number, patch: Partial<Partner>) =>
    update({ partners: ws.partners.map((p) => (p.id === id ? { ...p, ...patch } : p)) });
  const input = (handler: (value: string) => void) => (e: React.ChangeEvent<HTMLInputElement | HTMLSelectElement | HTMLTextAreaElement>) => handler(e.target.value);  // prettier-ignore

  // C81: the 🧭🤖 PM's estimated monthly rates, by partner id; they fill only empty rates
  const estimates = (data.budget_estimate as Record<string, { rate: number; reason: string }> | undefined) || {};  // prettier-ignore
  const estimating = agent.busy === "budget_estimate";
  const [lastRun, setLastRun] = useState(""); // which button the agent's status line belongs to
  const estimate = () => {
    setLastRun("estimate");
    return agent.run(
      "budget_estimate",
      {},
      {
        onResult: (r) => {
          applyResult({ budget_estimate: r.budget_estimate });
          const found = (r.budget_estimate || {}) as Record<string, { rate: number }>;
          const next = { ...ws.budget };
          for (const [id, e] of Object.entries(found)) {
            if (!next[id]?.rate) next[id] = { ...next[id], rate: e.rate }; // the user's own rate stays
          }
          update({ budget: next });
        },
      },
      async () => {
        await saveLatest((w) => ({ budget: w.budget, partners: w.partners, wps: w.wps, duration: w.duration }))();  // prettier-ignore
        if (!(await saveAll())) throw new Error("Some table edits are not saved yet.");
      },
    );
  };
  const fmt = (m: Money) => Object.fromEntries(MONEY.map((k) => [`${k}Fmt`, euro(m[k])])) as MoneyFmt; // every column of MONEY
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
      rateReason: estimates[String(r.id)]?.reason || "",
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
  // --- 5 Budget justification: one row per main cost item, matched by partner and category
  const items = b?.items || [];
  const justified = (data.budget_justification as Justification[] | undefined) || [];
  const same = (r: Justification, i: CostItem) => r.partner === i.partner && r.category === i.category;  // prettier-ignore
  const savedFor = (i: CostItem) => justified.find((r) => same(r, i));
  const setJustification = (item: CostItem, patch: Partial<Justification>) => {
    const next = { partner: item.partner, category: item.category, wps: item.wps, justification: "", ...savedFor(item), ...patch };  // prettier-ignore
    // budget order; a text whose cost is gone for now (e.g. a rate cleared) is kept, not shown
    const shown = items.map((i) => (i === item ? next : savedFor(i))).filter((r): r is Justification => !!r);  // prettier-ignore
    const hidden = justified.filter((r) => !items.some((i) => same(r, i)));
    editAgentData({ budget_justification: [...shown, ...hidden] });
  };
  const codes = ws.wps.map((_, i) => `WP${i + 1}`);
  const justification = items.map((item) => {
    const row = savedFor(item);
    const wps = row ? row.wps : item.wps;
    const what = `${item.label} of ${item.name}`;
    return {
      key: `${item.partner}-${item.category}`,
      name: item.name,
      label: item.label,
      amountFmt: euro(item.amount),
      text: row?.justification || "",
      textLabel: `Justification of ${what}`,
      onText: input((v) => setJustification(item, { justification: v })),
      wps: codes.map((code) => ({
        code,
        on: wps.includes(code),
        label: `${code} for ${what}`,
        toggle: () => setJustification(item, { wps: wps.includes(code) ? wps.filter((w) => w !== code) : codes.filter((c) => c === code || wps.includes(c)) }),  // prettier-ignore
      })),
    };
  });
  const drafting = agent.busy === "budget_justification";
  const draftJustification = () => {
    setLastRun("justification");
    return agent.run(
      "budget_justification",
      {},
      { onResult: (r) => applyResult({ budget_justification: r.budget_justification }) },
      async () => {
        await saveLatest((w) => ({ budget: w.budget, partners: w.partners, wps: w.wps, duration: w.duration }))();  // prettier-ignore
        // the agent reads the section 3 tables: never let it justify an older version of them
        if (!(await saveAll())) throw new Error("Some table edits are not saved yet.");
      },
    );
  };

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
    justification,
    hasCosts: items.length > 0,
    draftJustification,
    estimate,
    estimateDisabled: estimating || !!agent.busy,
    estimateLabel: estimating ? "🧭🤖 Working…" : "🧭🤖 Estimate the monthly rates",
    draftDisabled: drafting || !items.length,
    draftLabel: drafting ? "🧭🤖 Working…" : justified.length ? "🧾 Draft the budget justification again" : "🧾 Draft budget justification",  // prettier-ignore
    agentStatus: lastRun === "estimate" ? "" : agent.status,
    estimateStatus: lastRun === "estimate" ? agent.status : "",
  };
  return <FinView v={v} />;
}
