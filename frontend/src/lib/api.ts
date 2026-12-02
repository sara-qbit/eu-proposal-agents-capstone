// Thin client for the FastAPI backend. API keys stay in the backend (decision 3).

export const API_URL = process.env.NEXT_PUBLIC_API_URL || "http://127.0.0.1:8000";

export class ApiError extends Error {
  constructor(
    public code: string,
    message: string,
    public field?: string,
  ) {
    super(message);
  }
}

export async function api<T>(path: string, init?: RequestInit): Promise<T> {
  let resp: Response;
  try {
    resp = await fetch(`${API_URL}${path}`, {
      ...init,
      headers: { "Content-Type": "application/json", ...(init?.headers || {}) },
    });
  } catch {
    throw new ApiError(
      "network",
      "The app's backend is not reachable. Start it with `uv run python -m app` in backend/.",
    );
  }
  const body = await resp.json().catch(() => ({}));
  if (!resp.ok) {
    throw new ApiError(
      body.error || "error",
      body.message || "Something went wrong, please try again.",
      body.field,
    );
  }
  return body as T;
}

export type Partner = {
  id: number;
  name: string;
  country: string;
  status: "MS" | "AC" | "OTHER";
  type: "HE" | "RES" | "PUB" | "SME" | "COMP" | "NGO";
  gep: boolean;
};

export type Workspace = {
  id: string;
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
  costs: Record<string, { personnel: number; other: number; sub: number }>;
  agent_data: Record<string, unknown>;
};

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

export function formatUsage(u: Usage | undefined): string {
  if (!u || !u.input_tokens) return "";
  const tokens = (u.input_tokens + u.output_tokens).toLocaleString("en-US");
  return `${tokens} tokens · $${u.cost_usd.toFixed(4)}`;
}
