// Planning & Preparation: shared types and the deterministic rules ported from the mockup
// (key questions, TRL bands, the TRL line). Used by the tabs in this folder.

import type { Partner, Workspace } from "@/lib/api";

export type Planner = {
  trl?: { source: "call" | "user" | "none"; start: number | null; target: number | null; quote: string; call_range: [number, number] | null; annex_b: Record<string, string> };  // prettier-ignore
  tips: string[];
  impact_tips: string[];
  steps: { title: string; detail: string; done: boolean; when: string; late: boolean }[];
  prep_done: number;
  prep_total: number;
  prep_hint: string;
  deadline_iso: string;
  days_left_label: string;
  deadline_note: string;
  funding: Record<string, string | number | boolean>;
  budget: Budget;
  total_costs: number;
  total_eu: number;
  budget_ok: boolean;
  budget_msg: string;
};

/** The form's money columns (ticket 14): A personnel (a1) ... E indirect (e), total eligible
 * costs (h), maximum (l) and requested (m) EU contribution, income (o, q, r) and total income (s). */
export type Money = {
  a1: number; b: number; c1: number; c2: number; c3: number; d: number; e: number; h: number;
  l: number; m: number; o: number; q: number; r: number; s: number; own_contribution: number;
};  // prettier-ignore
export type BudgetRow = Money & {
  id: number;
  no: number | null;
  name: string;
  legal_name: string;
  country: string;
  role: NonNullable<Partner["role"]>;
  crossed: boolean;
  person_months: number;
  rate: number;
  other: Record<string, number>;
  u: number;
  nonprofit: boolean;
  sme: boolean;
  pic: string;
};
/** A main cost item (ticket 15): one partner's amount in one cost category of the form. */
export type CostItem = { partner: number; name: string; category: string; label: string; amount: number; wps: string[] };  // prettier-ignore
/** The saved justification of a cost item; its amount is always read from the budget. */
export type Justification = { partner: number; category: string; wps: string[]; justification: string };  // prettier-ignore
export type Budget = {
  general: { topic: string; action: string; call: string; mga: string };
  closed: boolean;
  indirect: number;
  rows: BudgetRow[];
  items: CostItem[];
  total: Money;
  cap: number | null;
  within_call: boolean;
  call_msg: string;
  warnings: string[];
};

export type Idea = {
  title: string;
  summary: string;
  builds_on: string;
  beyond: string;
  excellence: string;
  publications: string[];
  citations: string[];
  unverified_citations?: string[]; // cited papers not found in OpenAlex (ticket 24)
};
type RolePlan = { role: string; org_type: string; why: string; skills: string[] };
export type SeaPartners = {
  scope_summary: string;
  expertise: { skill: string; why: string; core: boolean }[];
  core_partners: RolePlan[];
  minimum_optimum: number;
};
export type PmPartners = {
  manageable_maximum: number;
  optional_partners: { role: string; org_type: string; reason: string }[];
  suggestions: { role: string; organisations: { name: string; country: string; type: string; evidence: string }[] }[];  // prettier-ignore
  notes: string[];
};
// "notice": the fallback model wrote the answer above it
export type Msg = { role: "user" | "agent" | "notice"; text: string };

export const COLORS = ["#0b62e8", "#15803d", "#b45309", "#7e22ce", "#0e7490", "#be185d"];
export const KQ = [
  { key: "why", q: "Why bother?", hint: "What problem are you trying to solve?" },
  { key: "eu", q: "Is it a European priority?", hint: "Could it be solved at national level?" },
  { key: "avail", q: "Is the solution already available?", hint: "Product, service, technology transfer" },  // prettier-ignore
  { key: "now", q: "Why now?", hint: "What would happen if this research was not completed now?", killer: true },  // prettier-ignore
  { key: "you", q: "Why you?", hint: "Do you have the best consortium to do this work?" },
];
type Band = { name: string; min: number; max: number; skill: string; text: string };
const BANDS: Record<string, Band> = {
  low: { name: "Fundamental research", min: 3, max: 6, skill: "Fundamental research", text: "The project ends at an early TRL, so strong scientific partners and complementary disciplines matter most. Industry mainly steers future use." },  // prettier-ignore
  mid: { name: "Validation and demonstration", min: 4, max: 9, skill: "Prototyping and validation", text: "The project takes results from the lab to a relevant environment, so you need technology developers, testers and real users." },  // prettier-ignore
  high: { name: "Deployment and market", min: 5, max: 12, skill: "Industrialisation and deployment", text: "The project ends close to market, so industry and real operators lead, with several pilots to prove replication." },  // prettier-ignore
};

export function euro(n: number) {
  return "€" + Math.round(n).toLocaleString("en-US");
}

export type Trl = ReturnType<typeof trlOf>;

/** v1.6: the TRL comes from the call (planner.trl); never a silent default. */
export function trlOf(planner: Planner | null, ws: Workspace) {
  const info = planner?.trl;
  const source = info?.source ?? (ws.trl_set_by_user ? "user" : "none");
  const start = info?.start ?? ws.trl_initial;
  const target = info?.target ?? ws.trl_target;
  const label =
    source === "none" ? "TRL not stated by the call"
      : source === "call" ? `TRL ${info?.start ? `${start} → ` : ""}${target} (from the call)`
        : `TRL ${start} → ${target} (your own estimate)`;  // prettier-ignore
  const annex = (n: number | null | undefined) => (n && info?.annex_b?.[String(n)]) || "";
  const note =
    source === "call"
      ? `From the call: “${info?.quote}” TRL ${target} = ${annex(target)} (General Annex B).`
      : source === "user"
        ? "This call does not state a TRL. The values below are your own estimate; the agents present them as your choice."  // prettier-ignore
        : "This call does not state a TRL, so the agents will not use one. Set your own estimate below only if it helps your project.";  // prettier-ignore
  const band = source === "none" ? BANDS.mid : target <= 3 ? BANDS.low : target <= 6 ? BANDS.mid : BANDS.high;
  return { source, start, target, label, note, band };
}
