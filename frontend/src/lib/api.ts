// Thin client for the FastAPI backend. API keys stay in the backend (decision 3).
// Ticket 07: the browser calls its own origin (`/api/*`); Next.js proxies to the backend
// (next.config.ts), so the httpOnly session cookie is first-party.

const UNREACHABLE =
  "The app's backend is not reachable. Start it with `uv run python -m app` in backend/.";

/** Sent when the backend says the session is gone (signed out elsewhere, or expired). */
export const SIGNED_OUT_EVENT = "eu-agents:signed-out";
/** Sent when the backend refuses a Workspace request (ticket 09, C28): the role may have changed. */
export const FORBIDDEN_EVENT = "eu-agents:forbidden";
/** Ticket 09: the page a share link opens (`/join#<token>`). */
export const JOIN_PATH = "/join";

export class ApiError extends Error {
  constructor(
    public code: string,
    message: string,
    public field?: string,
  ) {
    super(message);
  }
}

/** The typed error of a failed response; the proxy answers 5xx without JSON when the backend is down. */
export async function responseError(resp: Response): Promise<ApiError> {
  let body: { error?: string; message?: string; field?: string } | null = null;
  try {
    body = await resp.json();
  } catch {
    body = null;
  }
  if (!body && resp.status >= 500) return new ApiError("network", UNREACHABLE);
  if (resp.status === 401 && body?.error === "not_signed_in" && typeof window !== "undefined") {
    window.dispatchEvent(new Event(SIGNED_OUT_EVENT));
  }
  if (resp.status === 403 && body?.error === "forbidden" && typeof window !== "undefined") {
    window.dispatchEvent(new Event(FORBIDDEN_EVENT));
  }
  return new ApiError(
    body?.error || "error",
    body?.message || "Something went wrong, please try again.",
    body?.field,
  );
}

export async function api<T>(path: string, init?: RequestInit): Promise<T> {
  let resp: Response;
  try {
    resp = await fetch(path, {
      ...init,
      headers: { "Content-Type": "application/json", ...(init?.headers || {}) },
    });
  } catch {
    throw new ApiError("network", UNREACHABLE);
  }
  if (!resp.ok) throw await responseError(resp);
  return (await resp.json().catch(() => ({}))) as T;
}

export type Partner = {
  id: number;
  name: string;
  country: string;
  status: "MS" | "AC" | "OTHER";
  type: "HE" | "RES" | "PUB" | "SME" | "COMP" | "NGO";
  gep: boolean;
  /** Ticket 14: a row of the form's budget table (affiliated entities sit under their beneficiary). */
  role?: "beneficiary" | "affiliated" | "associated";
  affiliated_to?: number | null;
  /** C81: what the partner contributes; every agent reads it. */
  skills?: string;
};

/** Ticket 14: one partner's own budget figures and administrative data. Personnel,
 * subcontracting and purchase costs come from the section 3 tables. */
export type PartnerBudget = {
  rate?: number;
  other?: Partial<Record<"d1" | "d2" | "d3" | "d4" | "d5" | "d6" | "d7" | "d8", number>>;
  requested?: number | null;
  income?: number;
  contributions?: number;
  own?: number | null;
  pic?: string;
  sme?: boolean | null;
  nonprofit?: boolean | null;
};

export type Workspace = {
  id: string;
  name: string;
  target: string;
  partners: Partner[];
  search: {
    query: string;
    extra: string;
    cluster: string;
    types: Record<string, boolean>;
    progs: Record<string, boolean>;
    only_eligible: boolean;
  };
  saved: Record<string, boolean>;
  trl_initial: number;
  trl_target: number;
  trl_set_by_user?: boolean;
  projects: { id: number; name: string; results: string }[];
  pubs: string;
  key_answers: Record<string, string>;
  duration: number;
  wps: { id: number; name: string; start: number; end: number; lead: number | null }[];
  steps_done: Record<string, boolean>;
  deadline_override: Record<string, string>;
  acronym: string;
  title: string;
  budget: Record<string, PartnerBudget>;
  agent_data: Record<string, unknown>;
};

/** Ticket 08: a viewer reads, an editor also writes and runs Actions, an owner also manages members. */
export type Role = "owner" | "editor" | "viewer";

/** One entry of the user's Workspace menu, most recently opened first. */
export type WorkspaceEntry = { id: string; name: string; role: Role };

export type Member = { user_id: string; email: string; role: Role };
/** The members screen: everyone in the Workspace, and the signed-in user's ID and role. */
export type MembersView = { you: string; role: Role; members: Member[] };
/** Ticket 10: whether the Workspace's agent runs are traced (redacted) in LangSmith. */
export type Privacy = { share_traces: boolean; tracing_available: boolean };

export type Call = {
  id: string;
  source: "portal" | "example";
  programme: string;
  action_type: string;
  cluster: string;
  title: string;
  deadline: string | null;
  deadline_text: string;
  status: "Forthcoming" | "Open" | "Closed";
  budget_text: string;
  budget_max: number | null;
  expected_outcome: string;
  scope: string;
  url: string;
  why: string;
};

export type Usage = { input_tokens: number; output_tokens: number; cost_usd: number };

export type CallCard = {
  call: Call;
  score: number | null;
  why: string;
  shared_keywords: string[];
  eligibility: { ok: boolean; closed: boolean; issue: string };
  saved: boolean;
};

export type SearchResponse = {
  cards: CallCard[];
  total: number;
  fallback: boolean;
  notice: string;
  usage: Usage;
};

export type Check = { status: "pass" | "fail" | "warn"; title: string; detail: string };

export type EligibilityResponse = {
  target_id: string;
  title: string;
  meta: string;
  conditions: string[];
  call: Call | null;
  result: { checks: Check[]; ok: boolean; closed: boolean; issue: string };
  usage: Usage;
  model_notice?: string; // the fallback model read the call's conditions
};

/** A call the Workspace can select (the targets list). */
export type CallOption = { id: string; label: string };

/** C11: the call with its eligibility check and the list of calls to choose from. `call` checks
 * another call than the Workspace's own (the Eligibility page before Save). The caller saves the
 * edits the check depends on first. */
export async function loadCall(wsId: string, model: string, call?: string) {
  const ask = call === undefined ? "" : `call=${encodeURIComponent(call)}`;
  const [elig, options] = await Promise.all([
    api<EligibilityResponse>(`/api/workspaces/${wsId}/eligibility?model=${encodeURIComponent(model)}${ask ? "&" + ask : ""}`),  // prettier-ignore
    api<CallOption[]>(`/api/workspaces/${wsId}/targets${ask ? "?" + ask : ""}`),
  ]);
  return { elig, options };
}

export function formatUsage(u: Usage | undefined): string {
  if (!u || !u.input_tokens) return "";
  const tokens = (u.input_tokens + u.output_tokens).toLocaleString("en-US");
  return `${tokens} tokens · $${u.cost_usd.toFixed(4)}`;
}

/** Ticket 09: a share link as owners see it (the token itself is shown only once, on creation). */
export type ShareLink = {
  id: string;
  role: "editor" | "viewer";
  expires_at: string;
  revoked: boolean;
  created_by: string;
  created_at: string;
};
export type CreatedShareLink = ShareLink & { token: string };
export type Joined = { workspace_id: string; role: Role };

/** Ticket 16: what a startup tells the app about itself (saved per account, apart from Workspaces). */
export type StartupProfile = {
  name: string;
  expertise: string;
  keywords: string[];
  country: string;
  team_size: number | null;
  founded: number | null;
  trl: number | null;
  roles: ("technology" | "pilot" | "data" | "exploitation")[];
  past_grants: string;
  available_time: "" | "days" | "quarter" | "half" | "full";
  turnover: number | null;
  balance_sheet: number | null;
};

export type StartupCountry = { country: string; status: "MS" | "AC" | "OTHER"; widening: boolean; text: string };  // prettier-ignore

/** Eligibility at a glance: pure rules computed by the backend from the saved profile. */
export type Glance = {
  sme: { size: "micro" | "small" | "medium" | "not_sme" | "check"; text: string };
  country: StartupCountry | null;
  rates: { action_type: string; label: string; rate: number }[];
  first_steps: string[];
};

/** Ticket 17: "Find matches": open and forthcoming calls, and PM Organisations from CORDIS Projects. */
export type MatchedCall = {
  id: string;
  title: string;
  programme: string;
  action_type: string;
  status: "Open" | "Forthcoming" | "Closed";
  deadline: string;
  deadline_text: string;
  budget_text: string;
  budget_max: number | null;
  url: string;
  score: number;
  why: string;
  role: string;
  scope_items: string[];
};
export type PMOrganisation = {
  name: string;
  country: string;
  website: string;
  projects: { id: string; title: string; year: number | null; scheme: string; url: string }[];
  latest_year: number | null;
  disclaimer: string;
};
/** Ticket 19: what each SME partner received in the matching consortium CORDIS Projects (CORDIS open data). */
export type SmeContribution = { median: number | null; low: number | null; high: number | null; participations: number; projects: number; searched: number; note: string };  // prettier-ignore
export type Matches = { calls: MatchedCall[]; organisations: PMOrganisation[]; sme_contribution?: SmeContribution | null; notices: string[]; found_at: string; model_notice: string };  // prettier-ignore

/** Ticket 18: "Draft outreach": a pitch email per chosen PM Organisation and a Capability Statement for one call. */
export type PitchEmail = { organisation: string; subject: string; body: string; text: string };
export type CapabilityStatement = {
  headline: string;
  summary: string;
  capabilities: string[];
  role: string;
  track_record: string;
  why_this_call: string;
  call: string;
  key_facts: string[];
  text: string;
};
export type Outreach = { call_id: string; call_title: string; statement: CapabilityStatement; emails: PitchEmail[]; notices: string[]; drafted_at: string; model_notice: string };  // prettier-ignore

/** Ticket 20: calls and PM Organisations saved per account (copies, kept after newer matches). */
export type Shortlist = { calls: MatchedCall[]; organisations: PMOrganisation[] };
/** The new matches with the IDs of their calls first seen since the last visit. */
export type MatchesView = Matches & { new_calls: string[] };

/** C53, C59: the Startup Profile's limits and labels, the outreach limit and the disclaimer. */
export type StartupOptions = {
  countries: StartupCountry[];
  limits: { name: number; expertise: number; keyword: number; keywords: number; country: number; grants: number };  // prettier-ignore
  roles: { id: StartupProfile["roles"][number]; label: string; help: string }[];
  times: { id: StartupProfile["available_time"]; label: string }[];
  sme_labels: Record<Glance["sme"]["size"], string>;
  status_labels: Record<StartupCountry["status"], string>;
  outreach_max: number;
  disclaimer: string;
};
/** C34: the share-link lengths the backend accepts, and the default. */
export type ShareOptions = { days: number[]; default: number };

export type ProfileView = { profile: StartupProfile | null; glance: Glance | null; matches?: Matches | null; outreach?: Outreach | null; shortlist: Shortlist; new_calls: string[] };  // prettier-ignore
