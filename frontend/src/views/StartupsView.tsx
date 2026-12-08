"use client";

// Ticket 16: EU Funding for Startups. The overview speaks to startups directly; the Startup
// Profile is saved to the signed-in user's account (apart from Workspaces), and the backend's
// pure rules answer "eligibility at a glance" (EU SME definition, funding rate per action type,
// Member State / Associated Country / Widening country, register a PIC first).
// Signed out, the overview is readable and the profile asks to sign in (the sign-in box is beside).

import { useEffect, useRef, useState } from "react";
import { api, ApiError, type Glance, type Matches, type MatchedCall, type MatchesView, type Outreach, type PMOrganisation, type ProfileView, type Shortlist, type SmeContribution, type StartupCountry, type StartupProfile } from "@/lib/api";  // prettier-ignore
import { ERROR_KEYS } from "@/lib/errorKeys";
import { useReportedLoad, useReportedStep } from "@/lib/useReportedLoad";
import { useWorkspace } from "@/lib/workspace";

const H2 = { margin: "0", fontSize: "24px", fontWeight: 600, letterSpacing: "-0.01em", color: "#111827" } as const;  // prettier-ignore
const CARD = { border: "1px solid #e5e7eb", borderRadius: "16px", padding: "20px 22px", background: "#ffffff" } as const;  // prettier-ignore
const INPUT = { border: "1px solid #d1d5db", borderRadius: "10px", padding: "9px 12px", font: "inherit", fontSize: "15px", color: "#111827", background: "#ffffff" } as const;  // prettier-ignore
const LABEL = { display: "flex", flexDirection: "column", gap: "6px", fontSize: "14px", fontWeight: 600, color: "#374151" } as const;  // prettier-ignore
const HELP = { fontWeight: 400, fontSize: "13px", color: "#6b7280" } as const;
const H3 = { margin: "20px 0 0", fontSize: "18px", fontWeight: 600, color: "#111827" } as const;
const BUTTON = { minHeight: "44px", padding: "0 20px", borderRadius: "12px", border: "none", background: "#0b62e8", color: "#ffffff", font: "inherit", fontSize: "15px", fontWeight: 600, cursor: "pointer" } as const;  // prettier-ignore

const ROLES: { id: StartupProfile["roles"][number]; label: string; help: string }[] = [
  { id: "technology", label: "Technology provider", help: "You build the technology the project develops or uses." },  // prettier-ignore
  { id: "pilot", label: "Pilot or demonstration site", help: "You test or show the results in real conditions." },  // prettier-ignore
  { id: "data", label: "Data provider", help: "You bring data sets, sensors or access to data." },
  { id: "exploitation", label: "Exploitation or market partner", help: "You take the results to customers and markets." },  // prettier-ignore
];

const TIMES: { id: StartupProfile["available_time"]; label: string }[] = [
  { id: "", label: "Choose…" },
  { id: "days", label: "A few days a month" },
  { id: "quarter", label: "About a quarter of one person" },
  { id: "half", label: "About half of one person" },
  { id: "full", label: "One person or more" },
];

const SME_LABEL: Record<Glance["sme"]["size"], string> = {
  micro: "SME: micro enterprise",
  small: "SME: small enterprise",
  medium: "SME: medium-sized enterprise",
  not_sme: "Not an SME",
  check: "SME status to confirm",
};
const STATUS_LABEL = { MS: "EU Member State", AC: "Associated Country", OTHER: "Other country" };

const PARTICIPANT_REGISTER =
  "https://ec.europa.eu/info/funding-tenders/opportunities/portal/screen/how-to-participate/participant-register";  // prettier-ignore
const COUNTRY_LIST =
  "https://ec.europa.eu/info/funding-tenders/opportunities/docs/2021-2027/common/guidance/list-3rd-country-participation_horizon-euratom_en.pdf";  // prettier-ignore
const SME_DEFINITION = "https://single-market-economy.ec.europa.eu/smes/sme-fundamentals/sme-definition_en";  // prettier-ignore
const OTHER = "__other";

/** The form keeps what the user types; numbers become numbers (or empty) when saved. */
type Form = Omit<StartupProfile, "keywords" | "team_size" | "founded" | "trl" | "turnover" | "balance_sheet"> & {  // prettier-ignore
  keywords: string;
  team_size: string;
  founded: string;
  trl: string;
  turnover: string;
  balance_sheet: string;
};

const EMPTY: Form = {
  name: "", expertise: "", keywords: "", country: "", team_size: "", founded: "", trl: "", roles: [],  // prettier-ignore
  past_grants: "", available_time: "", turnover: "", balance_sheet: "",  // prettier-ignore
};

const KEYWORDS_MAX = 15;
const KEYWORD_MAX = 60;

const numberToField = (n: number | null | undefined) => (n === null || n === undefined ? "" : String(n));  // prettier-ignore

/** A whole number typed in a field: "900000", "900 000", "900.000" or "900,000"; empty is null.
 *  Anything else (such as "1,5" or "12abc") is refused with the field's own message, never
 *  saved as a different amount or as empty. */
function parseWholeNumber(value: string, field: keyof Form, message: string): number | null {
  const s = value.replace(/[\s€']/g, "");
  if (s === "") return null;
  if (/^\d+$/.test(s)) return Number(s);
  if (/^\d{1,3}([.,]\d{3})+$/.test(s)) return Number(s.replace(/[.,]/g, ""));
  throw new ApiError("user_input_error", message, field);
}

function toForm(p: StartupProfile): Form {
  return {
    ...p,
    keywords: p.keywords.join(", "),
    team_size: numberToField(p.team_size),
    founded: numberToField(p.founded),
    trl: numberToField(p.trl),
    turnover: numberToField(p.turnover),
    balance_sheet: numberToField(p.balance_sheet),
  };
}

/** The profile to save, or an ApiError naming the first field the browser can already refuse. */
function toProfile(f: Form): StartupProfile {
  const keywords = f.keywords.split(",").map((k) => k.trim()).filter(Boolean);
  const long = keywords.find((k) => k.length > KEYWORD_MAX);
  if (long) throw new ApiError("user_input_error", `The keyword "${long.slice(0, 30)}…" is longer than ${KEYWORD_MAX} characters.`, "keywords");  // prettier-ignore
  if (keywords.length > KEYWORDS_MAX) throw new ApiError("user_input_error", `Give at most ${KEYWORDS_MAX} domain keywords.`, "keywords");  // prettier-ignore
  const money = "an amount in euro as a whole number, such as 900000.";
  return {
    ...f,
    keywords,
    team_size: parseWholeNumber(f.team_size, "team_size", "The team size is a whole number of people, at least 1."),  // prettier-ignore
    founded: parseWholeNumber(f.founded, "founded", "The founding year is a year from the past, such as 2021."),  // prettier-ignore
    trl: parseWholeNumber(f.trl, "trl", "The technology readiness level is a number from 1 to 9."),  // prettier-ignore
    turnover: parseWholeNumber(f.turnover, "turnover", `The turnover is ${money}`),
    balance_sheet: parseWholeNumber(f.balance_sheet, "balance_sheet", `The balance-sheet total is ${money}`),  // prettier-ignore
  };
}

export default function StartupsView({ signedIn }: { signedIn: boolean }) {
  return (
    <article style={{ maxWidth: "820px", margin: "0 auto", fontSize: "16px", lineHeight: 1.65, color: "#1f2937", display: "flex", flexDirection: "column", gap: "32px" }}>  {/* prettier-ignore */}
      <Overview />
      {signedIn ? (
        <ProfileSection />
      ) : (
        <section aria-label="Startup Profile" style={CARD}>
          <h2 style={H2}>Your Startup Profile</h2>
          <p style={{ margin: "8px 0 0" }}>
            Sign in or create an account (on the right) to fill in your Startup Profile. It is saved to your account, so you can come back without typing everything again.  {/* prettier-ignore */}
          </p>
        </section>
      )}
      <RoutesGuide />
      <Faq />
    </article>
  );
}

function Overview() {
  return (
    <>
      <section aria-label="EU Funding for Startups" style={{ position: "relative", borderRadius: "20px", overflow: "hidden", background: "#0b1f4d", color: "#ffffff" }}>  {/* prettier-ignore */}
        <svg viewBox="0 0 800 300" preserveAspectRatio="xMaxYMax slice" aria-hidden="true" style={{ position: "absolute", inset: 0, width: "100%", height: "100%" }}>  {/* prettier-ignore */}
          <rect width="800" height="300" fill="#0b1f4d" />
          <circle className="hz-sun" cx="720" cy="250" r="60" fill="#fbbf24" />
          <path d="M0 255 Q200 228 400 246 T800 242 V300 H0 Z" fill="#0a1a3f" />
          <g className="hz-walk">
            <g transform="translate(680 240) scale(1.8)">
              <g className="hz-step">
                <line x1="7" y1="-24" x2="7" y2="-20" stroke="#e0e7ff" strokeWidth="1.4" />
                <circle cx="7" cy="-25" r="1.7" fill="#fbbf24" />
                <rect x="0" y="-20" width="14" height="11" rx="3" fill="#e0e7ff" />
                <circle cx="4.5" cy="-14.5" r="1.4" fill="#0b1f4d" />
                <circle cx="9.5" cy="-14.5" r="1.4" fill="#0b1f4d" />
                <rect x="2" y="-8" width="10" height="8" rx="2" fill="#e0e7ff" />
                <rect x="13" y="-11" width="8" height="10" rx="1" fill="#fbbf24" transform="rotate(12 17 -6)" />  {/* prettier-ignore */}
              </g>
            </g>
          </g>
        </svg>
        <div style={{ position: "relative", padding: "32px 32px 40px", maxWidth: "560px" }}>
          <p style={{ margin: 0, fontSize: "13px", fontWeight: 600, letterSpacing: "0.08em", textTransform: "uppercase", color: "#fcd34d" }}>EU Funding for Startups</p>  {/* prettier-ignore */}
          <h1 style={{ margin: "12px 0 0", fontSize: "30px", lineHeight: 1.2, fontWeight: 700, letterSpacing: "-0.02em" }}>  {/* prettier-ignore */}
            Are you a startup with deep expertise and skills in a specialised domain, and would you like to be part of a consortium in an EU-funded project?  {/* prettier-ignore */}
          </h1>
          <p style={{ margin: "14px 0 0", fontSize: "16px", color: "#dbe4ff" }}>
            Many EU projects need exactly the expertise startups have. This page shows you whether you are eligible, which calls fit you and which organisations prepare proposals you could join.  {/* prettier-ignore */}
          </p>
        </div>
      </section>

      <section aria-labelledby="why-startups">
        <h2 id="why-startups" style={H2}>Why consortia need startups</h2>
        <p style={{ margin: "8px 0 0" }}>
          EU research and innovation projects are built by consortia: universities, research organisations, companies and public bodies from several countries. Evaluators look for partners who turn research into products, run pilots in real conditions and bring the results to market. A specialised startup often does this better and faster than a large company, so coordinators look for startups that fill a gap in their consortium.  {/* prettier-ignore */}
        </p>
      </section>

      <div style={{ display: "grid", gridTemplateColumns: "repeat(auto-fit, minmax(280px, 1fr))", gap: "16px" }}>  {/* prettier-ignore */}
        <section aria-labelledby="gains" style={CARD}>
          <h2 id="gains" style={{ ...H2, fontSize: "19px" }}>What you gain</h2>
          <ul style={{ margin: "8px 0 0", paddingLeft: "20px" }}>
            <li>Funding of up to 100% of your eligible costs in research actions (70% in innovation actions).</li>  {/* prettier-ignore */}
            <li>International partners: universities, research centres and companies across Europe.</li>  {/* prettier-ignore */}
            <li>Credibility: being chosen for an EU-funded project is a strong reference for investors.</li>  {/* prettier-ignore */}
            <li>First customers among the Lead Users who test your technology in the project.</li>
          </ul>
        </section>
        <section aria-labelledby="costs" style={CARD}>
          <h2 id="costs" style={{ ...H2, fontSize: "19px" }}>What it costs you</h2>
          <ul style={{ margin: "8px 0 0", paddingLeft: "20px" }}>
            <li>Time: helping to write the proposal, then working on the project for usually 3 to 4 years.</li>  {/* prettier-ignore */}
            <li>Reporting: timesheets, cost reports and deliverables, on the EU&apos;s schedule.</li>
            <li>Waiting: proposals are evaluated for about 5 months before a project starts.</li>
          </ul>
        </section>
      </div>

      <section aria-labelledby="steps">
        <h2 id="steps" style={H2}>Three steps on this page</h2>
        <ol style={{ margin: "8px 0 0", paddingLeft: "22px" }}>
          <li><strong>Tell us about your startup</strong> in the Startup Profile below.</li>
          <li><strong>See where you stand</strong>: eligibility at a glance (SME status, funding rate, your country).</li>  {/* prettier-ignore */}
          <li><strong>Find where you are wanted</strong>: open calls that fit you and the organisations that prepare proposals in your field.</li>  {/* prettier-ignore */}
        </ol>
      </section>
    </>
  );
}

function ProfileSection() {
  const attempt = useReportedStep();
  const [form, setForm] = useState<Form>(EMPTY);
  const [otherCountry, setOtherCountry] = useState(false);
  const [glance, setGlance] = useState<Glance | null>(null);
  const [busy, setBusy] = useState(false);
  const [saved, setSaved] = useState(false);
  const [matches, setMatches] = useState<Matches | null>(null);
  const [outreach, setOutreach] = useState<Outreach | null>(null);
  const [shortlist, setShortlist] = useState<Shortlist>({ calls: [], organisations: [] });
  const [newCalls, setNewCalls] = useState<string[]>([]);

  const countries = useReportedLoad<StartupCountry[]>(
    ERROR_KEYS.startupCountries,
    "The country list could not be loaded",
    () => api<StartupCountry[]>("/api/startups/countries"),
    [],
  );
  // ticket 20: opening the page is a visit (a new one after an hour away), which decides the
  // "new since your last visit" badges
  const profileLoad = useReportedLoad<ProfileView>(
    ERROR_KEYS.startupProfile,
    "Your Startup Profile could not be loaded",
    () => api<ProfileView>("/api/startups/visit", { method: "POST" }),
    [],
  );
  const countryList = countries.data;
  const view = profileLoad.data;
  // a (re)load fills the form only until the user edits it: a Retry never overwrites edits
  const edited = useRef(false);
  useEffect(() => {
    if (!view || edited.current) return;
    if (view.profile) setForm(toForm(view.profile));
    setGlance(view.glance);
    setMatches(view.matches ?? null);
    setOutreach(view.outreach ?? null);
    setShortlist(view.shortlist);
    setNewCalls(view.new_calls);
  }, [view]);
  // a saved country that is not in the list was typed in "Another country": show that field
  const savedCountry = view?.profile?.country || "";
  useEffect(() => {
    if (countryList && savedCountry && !edited.current) setOtherCountry(!countryList.some((c) => c.country === savedCountry));  // prettier-ignore
  }, [countryList, savedCountry]);

  const set = <K extends keyof Form>(key: K, value: Form[K]) => {
    edited.current = true;
    setForm((f) => ({ ...f, [key]: value }));
    setSaved(false);
  };
  const toggleRole = (id: StartupProfile["roles"][number]) =>
    set("roles", form.roles.includes(id) ? form.roles.filter((r) => r !== id) : [...form.roles, id]);  // prettier-ignore

  const save = async (e: React.FormEvent) => {
    e.preventDefault();
    setBusy(true);
    const result = await attempt(ERROR_KEYS.startupProfileSave, "Your Startup Profile could not be saved", async () =>  // prettier-ignore
      api<ProfileView>("/api/startups/profile", { method: "PUT", body: JSON.stringify(toProfile(form)) }),  // prettier-ignore
    );
    setBusy(false);
    if (!result) return;
    if (result.profile) setForm(toForm(result.profile));
    setGlance(result.glance);
    setSaved(true);
  };

  const mark = async (kind: "call" | "organisation", key: string, saved: boolean) => {
    const result = await attempt(ERROR_KEYS.startupShortlist, "Your shortlist could not be saved", () =>  // prettier-ignore
      api<Shortlist>("/api/startups/shortlist", { method: "POST", body: JSON.stringify({ kind, key, saved }) }),  // prettier-ignore
    );
    if (result) setShortlist(result);
  };
  const follow: FollowUp = { shortlist, newCalls, mark };
  const found = (m: MatchesView) => {
    setMatches(m);
    setNewCalls(m.new_calls);
  };

  if (!view) {
    return (
      <section aria-label="Startup Profile" style={CARD}>
        <h2 style={H2}>Your Startup Profile</h2>
        <p style={{ margin: "8px 0 0", color: "#6b7280" }}>{profileLoad.loading ? "Loading your Startup Profile…" : profileLoad.error}</p>  {/* prettier-ignore */}
      </section>
    );
  }

  const memberStates = (countryList || []).filter((c) => c.status === "MS");
  const associated = (countryList || []).filter((c) => c.status === "AC");
  return (
    <>
      <section aria-labelledby="profile" style={CARD}>
        <h2 id="profile" style={H2}>Your Startup Profile</h2>
        <p style={{ margin: "6px 0 0", fontSize: "15px", color: "#4b5563" }}>
          A short guided form. It is saved to your account only, apart from your Workspaces. The more you tell, the better the matches.  {/* prettier-ignore */}
        </p>
        <form onSubmit={save} style={{ display: "flex", flexDirection: "column", gap: "16px", marginTop: "16px" }}>  {/* prettier-ignore */}
          <label style={LABEL}>
            Startup name <span style={HELP}>Optional. Shown only to you.</span>
            <input style={INPUT} value={form.name} maxLength={120} onChange={(e) => set("name", e.target.value)} />  {/* prettier-ignore */}
          </label>
          <label style={LABEL}>
            Your expertise
            <span style={HELP}>What your startup is best at, in a few sentences: technology, methods, what you have built.</span>  {/* prettier-ignore */}
            <textarea style={{ ...INPUT, minHeight: "96px", resize: "vertical" }} value={form.expertise} maxLength={2000} onChange={(e) => set("expertise", e.target.value)} placeholder="e.g. We build low-power quantum magnetometers for medical imaging and have run two hospital pilots." />  {/* prettier-ignore */}
          </label>
          <label style={LABEL}>
            Domain keywords
            <span style={HELP}>Separated by commas, at most 15.</span>
            <input style={INPUT} value={form.keywords} onChange={(e) => set("keywords", e.target.value)} placeholder="e.g. quantum sensing, medical imaging, MRI" />  {/* prettier-ignore */}
          </label>
          <div style={{ display: "grid", gridTemplateColumns: "repeat(auto-fit, minmax(220px, 1fr))", gap: "16px" }}>  {/* prettier-ignore */}
            <label style={LABEL}>
              Country
              <select
                aria-label="Country"
                style={INPUT}
                value={otherCountry ? OTHER : form.country}
                onChange={(e) => {
                  const other = e.target.value === OTHER;
                  setOtherCountry(other);
                  set("country", other ? "" : e.target.value);
                }}
              >
                <option value="">Choose…</option>
                <optgroup label="EU Member States">
                  {memberStates.map((c) => <option key={c.country} value={c.country}>{c.country}</option>)}  {/* prettier-ignore */}
                </optgroup>
                <optgroup label="Associated to Horizon Europe">
                  {associated.map((c) => <option key={c.country} value={c.country}>{c.country}</option>)}  {/* prettier-ignore */}
                </optgroup>
                <option value={OTHER}>Another country</option>
              </select>
            </label>
            {otherCountry && (
              <label style={LABEL}>
                Your country
                <input style={INPUT} value={form.country} maxLength={60} onChange={(e) => set("country", e.target.value)} />  {/* prettier-ignore */}
              </label>
            )}
            <label style={LABEL}>
              Team size <span style={HELP}>People, including founders. The EU counts staff in annual work units: part-time and seasonal staff count as fractions (see the FAQ below).</span>
              <input style={INPUT} type="number" min={1} value={form.team_size} onChange={(e) => set("team_size", e.target.value)} />  {/* prettier-ignore */}
            </label>
            <label style={LABEL}>
              Founding year
              <input style={INPUT} type="number" min={1800} value={form.founded} onChange={(e) => set("founded", e.target.value)} placeholder="e.g. 2021" />  {/* prettier-ignore */}
            </label>
            <label style={LABEL}>
              Technology readiness (TRL) <span style={HELP}>Optional, 1 to 9.</span>
              <select style={INPUT} value={form.trl} onChange={(e) => set("trl", e.target.value)}>
                <option value="">Not sure</option>
                {[1, 2, 3, 4, 5, 6, 7, 8, 9].map((n) => <option key={n} value={String(n)}>TRL {n}</option>)}  {/* prettier-ignore */}
              </select>
            </label>
            <label style={LABEL}>
              Annual turnover (€) <span style={HELP}>Optional, for the SME check.</span>
              <input style={INPUT} inputMode="numeric" value={form.turnover} onChange={(e) => set("turnover", e.target.value)} placeholder="e.g. 900000" />  {/* prettier-ignore */}
            </label>
            <label style={LABEL}>
              Balance-sheet total (€) <span style={HELP}>Optional, for the SME check.</span>
              <input style={INPUT} inputMode="numeric" value={form.balance_sheet} onChange={(e) => set("balance_sheet", e.target.value)} />  {/* prettier-ignore */}
            </label>
          </div>
          <fieldset style={{ border: "none", padding: 0, margin: 0 }}>
            <legend style={{ fontSize: "14px", fontWeight: 600, color: "#374151", padding: 0 }}>Roles you could take in a project</legend>  {/* prettier-ignore */}
            <div style={{ display: "grid", gridTemplateColumns: "repeat(auto-fit, minmax(240px, 1fr))", gap: "8px 16px", marginTop: "8px" }}>  {/* prettier-ignore */}
              {ROLES.map((r) => (
                <label key={r.id} style={{ display: "flex", gap: "8px", alignItems: "flex-start", fontSize: "14px" }}>  {/* prettier-ignore */}
                  <input type="checkbox" checked={form.roles.includes(r.id)} onChange={() => toggleRole(r.id)} style={{ marginTop: "4px" }} />  {/* prettier-ignore */}
                  <span><strong style={{ fontWeight: 600 }}>{r.label}</strong><br /><span style={HELP}>{r.help}</span></span>  {/* prettier-ignore */}
                </label>
              ))}
            </div>
          </fieldset>
          <label style={LABEL}>
            Past grants <span style={HELP}>Optional: EU, national or regional grants you received.</span>  {/* prettier-ignore */}
            <input style={INPUT} value={form.past_grants} maxLength={1000} onChange={(e) => set("past_grants", e.target.value)} placeholder="e.g. EIC Pathfinder 2023, national innovation voucher" />  {/* prettier-ignore */}
          </label>
          <label style={LABEL}>
            Available time for a project
            <select style={INPUT} value={form.available_time} onChange={(e) => set("available_time", e.target.value as Form["available_time"])}>  {/* prettier-ignore */}
              {TIMES.map((t) => <option key={t.id} value={t.id}>{t.label}</option>)}
            </select>
          </label>
          <div style={{ display: "flex", alignItems: "center", gap: "12px" }}>
            <button type="submit" style={{ ...BUTTON, opacity: busy ? 0.6 : 1 }} disabled={busy}>
              {busy ? "Saving…" : "Save profile"}
            </button>
            {saved && <span role="status" style={{ fontSize: "14px", color: "#047857" }}>Saved to your account.</span>}  {/* prettier-ignore */}
          </div>
        </form>
      </section>
      <GlanceBox glance={glance} />
      <MatchesSection matches={matches} onFound={found} canSearch={!!glance} follow={follow} />
      <ShortlistSection follow={follow} />
      <OutreachSection key={matches?.found_at ?? ""} matches={matches} outreach={outreach} onDrafted={setOutreach} />
    </>
  );
}

function GlanceBox({ glance }: { glance: Glance | null }) {
  return (
    <section aria-labelledby="glance" style={{ ...CARD, background: "#f8fafc" }}>
      <h2 id="glance" style={H2}>Eligibility at a glance</h2>
      {!glance ? (
        <p style={{ margin: "8px 0 0", color: "#6b7280" }}>Save your Startup Profile to see your SME status, your funding rate and your country&apos;s status.</p>  /* prettier-ignore */
      ) : (
        <div style={{ display: "flex", flexDirection: "column", gap: "14px", marginTop: "10px" }}>
          <div>
            <strong>{SME_LABEL[glance.sme.size]}</strong>
            <p style={{ margin: "2px 0 0" }}>
              {glance.sme.text}{" "}
              <a href={SME_DEFINITION} target="_blank" rel="noreferrer" style={{ color: "#0b56cc" }}>The EU SME definition</a>  {/* prettier-ignore */}
            </p>
          </div>
          <div>
            <strong>{glance.country ? `${STATUS_LABEL[glance.country.status]}${glance.country.widening ? " · Widening country" : ""}` : "Country"}</strong>  {/* prettier-ignore */}
            <p style={{ margin: "2px 0 0" }}>
              {glance.country ? glance.country.text : "Choose your country to see its status."}{" "}
              <a href={COUNTRY_LIST} target="_blank" rel="noreferrer" style={{ color: "#0b56cc" }}>The Portal&apos;s current list of associated countries</a>  {/* prettier-ignore */}
            </p>
          </div>
          <div>
            <strong>Your funding rate in Horizon Europe</strong>
            <table style={{ marginTop: "4px", borderCollapse: "collapse", fontSize: "15px" }}>
              <tbody>
                {glance.rates.map((r) => (
                  <tr key={r.action_type}>
                    <td style={{ padding: "2px 16px 2px 0" }}>{r.label} ({r.action_type})</td>
                    <td style={{ padding: "2px 0", fontWeight: 600 }}>{r.rate}% of your eligible costs</td>
                  </tr>
                ))}
              </tbody>
            </table>
            <p style={{ margin: "4px 0 0", fontSize: "14px", color: "#4b5563" }}>A startup is a for-profit company. Other programmes (Digital Europe, CEF) set their own rates in each call.</p>  {/* prettier-ignore */}
          </div>
          <div>
            <strong>What to do first</strong>
            <ol style={{ margin: "4px 0 0", paddingLeft: "22px" }}>
              {glance.first_steps.map((s) => <li key={s}>{s}</li>)}
            </ol>
            <a href={PARTICIPANT_REGISTER} target="_blank" rel="noreferrer" style={{ color: "#0b56cc", fontSize: "15px" }}>Open the Participant Register</a>  {/* prettier-ignore */}
          </div>
        </div>
      )}
    </section>
  );
}

// Ticket 17: "Find matches" ranks open and forthcoming calls by the saved profile, and finds the
// organisations that coordinated matching CORDIS Projects (PM Organisations). Discovery only:
// the startup contacts organisations itself, outside the app.

const DAY = 24 * 60 * 60 * 1000;

function countdown(call: MatchedCall): string {
  if (!call.deadline) return "Deadline not given";
  const ms = new Date(call.deadline + "T23:59:59").getTime() - Date.now();
  const days = Math.ceil(ms / DAY);
  // a passed deadline is closed: a shortlisted copy can outlive its call
  const left = ms < 0 ? "closed" : days <= 0 ? "closes today" : days === 1 ? "1 day left" : `${days} days left`;  // prettier-ignore
  return `Deadline ${call.deadline_text || call.deadline} · ${left}`;
}

function budget(call: MatchedCall): string {
  return call.budget_text ? `${call.budget_text} EU contribution per project` : "Budget per project: see the call";  // prettier-ignore
}

function MatchesSection({ matches, onFound, canSearch, follow }: { matches: Matches | null; onFound: (m: MatchesView) => void; canSearch: boolean; follow: FollowUp }) {  // prettier-ignore
  const attempt = useReportedStep();
  const { model } = useWorkspace();
  const [busy, setBusy] = useState(false);
  const find = async () => {
    setBusy(true);
    const result = await attempt(ERROR_KEYS.startupMatches, "Your matches could not be found", () =>  // prettier-ignore
      api<MatchesView>("/api/startups/matches", { method: "POST", body: JSON.stringify({ model }) }),
    );
    setBusy(false);
    if (result) onFound(result);
  };
  const notices = matches ? [...matches.notices, ...(matches.model_notice ? [matches.model_notice] : [])] : [];  // prettier-ignore
  return (
    <>
      <section aria-labelledby="matching-calls" style={CARD}>
        <h2 id="matching-calls" style={H2}>Best matching calls</h2>
        <p style={{ margin: "6px 0 0", fontSize: "15px", color: "#4b5563" }}>
          Open and forthcoming EU calls ranked by how well they fit your Startup Profile, and the organisations that coordinate EU projects in your field. Closed calls are never shown.  {/* prettier-ignore */}
        </p>
        <div style={{ display: "flex", alignItems: "center", gap: "12px", marginTop: "14px", flexWrap: "wrap" }}>  {/* prettier-ignore */}
          <button type="button" style={{ ...BUTTON, opacity: busy || !canSearch ? 0.6 : 1 }} disabled={busy || !canSearch} onClick={find}>  {/* prettier-ignore */}
            {busy ? "Finding matches…" : matches ? "Find matches again" : "Find matches"}
          </button>
          {!canSearch && <span style={HELP}>Save your Startup Profile first.</span>}
          {busy && <span role="status" style={HELP}>🔭 Searching the EU Portal and CORDIS Projects. This can take a minute.</span>}  {/* prettier-ignore */}
        </div>
        {matches && (
          <>
            {notices.map((n) => (
              <p key={n} role="note" style={{ margin: "12px 0 0", padding: "8px 12px", borderRadius: "10px", background: "#fffbeb", color: "#92400e", fontSize: "14px" }}>{n}</p>  /* prettier-ignore */
            ))}
            <p style={{ ...HELP, margin: "12px 0 0" }}>Found on {new Date(matches.found_at).toLocaleString()}. Find matches again after you change your profile.</p>  {/* prettier-ignore */}
            {matches.calls.length === 0 ? (
              <p style={{ margin: "12px 0 0", color: "#6b7280" }}>No open call matches your profile yet. Add domain keywords or describe your expertise in more detail.</p>  /* prettier-ignore */
            ) : (
              <ol aria-label="Matching calls" style={{ listStyle: "none", padding: 0, margin: "12px 0 0", display: "flex", flexDirection: "column", gap: "12px" }}>  {/* prettier-ignore */}
                {matches.calls.map((c) => <CallCard key={c.id} call={c} follow={follow} />)}
              </ol>
            )}
            {matches.sme_contribution && <SmeContributionBox sme={matches.sme_contribution} />}
          </>
        )}
      </section>
      {matches && <OrganisationsSection organisations={matches.organisations} follow={follow} />}
    </>
  );
}

// Ticket 19: the typical EU contribution an SME partner received in the CORDIS Projects that
// match the profile (the same projects as the PM Organisations' evidence), from the CORDIS open data.

const EUR = new Intl.NumberFormat("en-GB", { style: "currency", currency: "EUR", maximumFractionDigits: 0 });  // prettier-ignore

function SmeContributionBox({ sme }: { sme: SmeContribution }) {
  return (
    <div role="region" aria-label="Typical EU contribution for an SME partner" style={{ marginTop: "16px", border: "1px solid #e5e7eb", borderRadius: "12px", padding: "14px 16px", background: "#f0fdf4" }}>  {/* prettier-ignore */}
      <strong>What participation could be worth</strong>
      {sme.median === null ? (
        <p style={{ margin: "4px 0 0", color: "#6b7280" }}>{sme.note}</p>
      ) : (
        <>
          <p style={{ margin: "4px 0 0" }}>
            An SME partner typically received <strong>{EUR.format(sme.median)}</strong> of EU funding in the CORDIS Projects that match your profile{sme.low !== null && sme.high !== null && sme.participations > 1 ? <>; half of them received between {EUR.format(sme.low)} and {EUR.format(sme.high)}</> : null}.  {/* prettier-ignore */}
          </p>
          <p style={{ margin: "4px 0 0", fontSize: "14px", color: "#4b5563" }}>
            From {sme.participations} SME {sme.participations === 1 ? "partner" : "partners"} in {sme.projects} of {sme.searched} matching CORDIS Projects (the EU contribution for the whole project, usually 3 to 4 years). Source: CORDIS open data.  {/* prettier-ignore */}
          </p>
        </>
      )}
    </div>
  );
}

function CallCard({ call, follow }: { call: MatchedCall; follow: FollowUp }) {
  const saved = follow.shortlist.calls.some((c) => c.id === call.id);
  return (
    <li style={{ border: "1px solid #e5e7eb", borderRadius: "12px", padding: "14px 16px" }}>
      {follow.newCalls.includes(call.id) && <NewBadge />}
      <div style={{ display: "flex", justifyContent: "space-between", gap: "12px", alignItems: "baseline" }}>  {/* prettier-ignore */}
        <a href={call.url} target="_blank" rel="noreferrer" style={{ color: "#0b56cc", fontWeight: 600 }}>{call.title}</a>  {/* prettier-ignore */}
        <span style={{ fontSize: "13px", fontWeight: 600, color: "#047857", whiteSpace: "nowrap" }}>Fit {call.score}%</span>  {/* prettier-ignore */}
      </div>
      <p style={{ margin: "4px 0 0", fontSize: "13px", color: "#6b7280" }}>
        {call.id} · {call.programme}{call.action_type ? ` · ${call.action_type}` : ""} · {call.status}
      </p>
      <p style={{ margin: "4px 0 0", fontSize: "14px", fontWeight: 600, color: "#374151" }}>{countdown(call)} · {budget(call)}</p>  {/* prettier-ignore */}
      {call.why && <p style={{ margin: "8px 0 0" }}><strong>Why it fits:</strong> {call.why}</p>}
      {call.role && <p style={{ margin: "4px 0 0" }}><strong>Your role:</strong> {call.role}</p>}
      {call.scope_items.length > 0 && (
        <div style={{ marginTop: "4px" }}>
          <strong>Scope items your expertise answers:</strong>
          <ul style={{ margin: "2px 0 0", paddingLeft: "20px" }}>
            {call.scope_items.map((i) => <li key={i}>{i}</li>)}
          </ul>
        </div>
      )}
      <div style={{ display: "flex", gap: "8px", marginTop: "10px", flexWrap: "wrap" }}>
        <ShortlistButton saved={saved} onClick={() => follow.mark("call", call.id, !saved)} />
        <OpenWorkspaceButton callId={call.id} />
      </div>
    </li>
  );
}

function OrganisationsSection({ organisations, follow }: { organisations: PMOrganisation[]; follow: FollowUp }) {  // prettier-ignore
  const isSaved = (name: string) => follow.shortlist.organisations.some((s) => s.name === name);
  return (
    <section aria-labelledby="pm-organisations" style={CARD}>
      <h2 id="pm-organisations" style={H2}>PM Organisations</h2>
      <p style={{ margin: "6px 0 0", fontSize: "15px", color: "#4b5563" }}>
        Organisations that coordinated EU projects (CORDIS Projects) matching your expertise, ranked by how many they coordinated and how recently. They prepare proposals you could join: contact them yourself through their public pages.  {/* prettier-ignore */}
      </p>
      {organisations.length === 0 ? (
        <p style={{ margin: "12px 0 0", color: "#6b7280" }}>No matching CORDIS Projects were found for your profile. Try other domain keywords.</p>  /* prettier-ignore */
      ) : (
        <ol aria-label="PM Organisations" style={{ listStyle: "none", padding: 0, margin: "12px 0 0", display: "flex", flexDirection: "column", gap: "12px" }}>  {/* prettier-ignore */}
          {organisations.map((o) => (
            <li key={o.name} style={{ border: "1px solid #e5e7eb", borderRadius: "12px", padding: "14px 16px" }}>  {/* prettier-ignore */}
              <strong>{o.name}</strong>{o.country ? ` (${o.country})` : ""}
              <p style={{ margin: "2px 0 0", fontSize: "14px", color: "#374151" }}>
                Coordinated {o.projects.length} matching CORDIS {o.projects.length === 1 ? "Project" : "Projects"}{o.latest_year ? `, the latest started in ${o.latest_year}` : ""}.  {/* prettier-ignore */}
                {o.website && <> <a href={o.website} target="_blank" rel="noreferrer" style={{ color: "#0b56cc" }}>Website</a></>}  {/* prettier-ignore */}
              </p>
              <ul style={{ margin: "4px 0 0", paddingLeft: "20px", fontSize: "14px" }}>
                {o.projects.map((p) => (
                  <li key={p.id}>
                    {p.url ? <a href={p.url} target="_blank" rel="noreferrer" style={{ color: "#0b56cc" }}>{p.title}</a> : p.title}  {/* prettier-ignore */}
                    {p.year ? ` (${p.year}${p.scheme ? `, ${p.scheme}` : ""})` : ""}
                  </li>
                ))}
              </ul>
              <p style={{ margin: "6px 0 0", fontSize: "13px", color: "#6b7280" }}>{o.disclaimer}</p>
              <div style={{ marginTop: "10px" }}>
                <ShortlistButton saved={isSaved(o.name)} onClick={() => follow.mark("organisation", o.name, !isSaved(o.name))} />  {/* prettier-ignore */}
              </div>
            </li>
          ))}
        </ol>
      )}
    </section>
  );
}

// Ticket 20: the follow-up. A shortlist saved per account (copies of calls and PM Organisations,
// kept after newer matches until removed), a "new since your last visit" badge on matching calls,
// and "Open a Workspace from this call": a new Workspace in the consortium app with the startup as
// partner 1 and the call selected, opened on the Eligibility page.

type FollowUp = {
  shortlist: Shortlist;
  newCalls: string[];
  mark: (kind: "call" | "organisation", key: string, saved: boolean) => Promise<void>;
};

function NewBadge() {
  return (
    <span style={{ display: "inline-block", marginBottom: "6px", fontSize: "12px", fontWeight: 700, padding: "2px 10px", borderRadius: "999px", background: "#dbeafe", color: "#1e40af" }}>New since your last visit</span>  // prettier-ignore
  );
}

function ShortlistButton({ saved, onClick }: { saved: boolean; onClick: () => void }) {
  return (
    <button type="button" aria-pressed={saved} style={SMALL_BUTTON} onClick={onClick}>
      {saved ? "★ On your shortlist" : "☆ Save to shortlist"}
    </button>
  );
}

function OpenWorkspaceButton({ callId }: { callId: string }) {
  const attempt = useReportedStep();
  const { saveAll } = useWorkspace();
  const [busy, setBusy] = useState(false);
  const open = async () => {
    setBusy(true);
    const ws = await attempt(ERROR_KEYS.startupWorkspace, "The Workspace could not be opened", async () => {  // prettier-ignore
      await saveAll(); // edits still on their way in the current Workspace are sent first
      return api<{ id: string }>("/api/startups/workspace", { method: "POST", body: JSON.stringify({ call_id: callId }) });  // prettier-ignore
    });
    if (ws) window.location.assign("/eligibility"); // the newest Workspace opens, with this call
    else setBusy(false);
  };
  return (
    <button type="button" style={{ ...SMALL_BUTTON, opacity: busy ? 0.6 : 1 }} disabled={busy} onClick={open}>  {/* prettier-ignore */}
      {busy ? "Opening the Workspace…" : "Open a Workspace from this call"}
    </button>
  );
}

function ShortlistSection({ follow }: { follow: FollowUp }) {
  const { calls, organisations } = follow.shortlist;
  return (
    <section aria-labelledby="shortlist" style={CARD}>
      <h2 id="shortlist" style={H2}>Your shortlist</h2>
      <p style={{ margin: "6px 0 0", fontSize: "15px", color: "#4b5563" }}>
        The calls and PM Organisations you saved to follow up. They stay here as you saved them, even after you find matches again, until you remove them.  {/* prettier-ignore */}
      </p>
      {calls.length === 0 && organisations.length === 0 ? (
        <p style={{ margin: "12px 0 0", color: "#6b7280" }}>Nothing saved yet. Use “Save to shortlist” on a matching call or PM Organisation.</p>  /* prettier-ignore */
      ) : (
        <ul aria-label="Your shortlist" style={{ listStyle: "none", padding: 0, margin: "12px 0 0", display: "flex", flexDirection: "column", gap: "10px" }}>  {/* prettier-ignore */}
          {calls.map((c) => (
            <li key={c.id} style={{ border: "1px solid #e5e7eb", borderRadius: "12px", padding: "12px 16px" }}>  {/* prettier-ignore */}
              <a href={c.url} target="_blank" rel="noreferrer" style={{ color: "#0b56cc", fontWeight: 600 }}>{c.title}</a>  {/* prettier-ignore */}
              <p style={{ margin: "2px 0 0", fontSize: "13px", color: "#6b7280" }}>Call · {c.id} · {c.programme} · {countdown(c)}</p>  {/* prettier-ignore */}
              {c.why && <p style={{ margin: "4px 0 0", fontSize: "14px" }}><strong>Why it fits:</strong> {c.why}</p>}  {/* prettier-ignore */}
              {c.role && <p style={{ margin: "2px 0 0", fontSize: "14px" }}><strong>Your role:</strong> {c.role}</p>}  {/* prettier-ignore */}
              <div style={{ display: "flex", gap: "8px", marginTop: "8px", flexWrap: "wrap" }}>
                <OpenWorkspaceButton callId={c.id} />
                <button type="button" style={SMALL_BUTTON} onClick={() => follow.mark("call", c.id, false)}>Remove</button>  {/* prettier-ignore */}
              </div>
            </li>
          ))}
          {organisations.map((o) => (
            <li key={o.name} style={{ border: "1px solid #e5e7eb", borderRadius: "12px", padding: "12px 16px" }}>  {/* prettier-ignore */}
              <strong>{o.name}</strong>{o.country ? ` (${o.country})` : ""}
              <p style={{ margin: "2px 0 0", fontSize: "13px", color: "#6b7280" }}>
                PM Organisation · coordinated {o.projects.length} matching CORDIS {o.projects.length === 1 ? "Project" : "Projects"}.  {/* prettier-ignore */}
                {o.website && <> <a href={o.website} target="_blank" rel="noreferrer" style={{ color: "#0b56cc" }}>Website</a></>}  {/* prettier-ignore */}
              </p>
              <ul style={{ margin: "4px 0 0", paddingLeft: "20px", fontSize: "14px" }}>
                {o.projects.map((p) => (
                  <li key={p.id}>
                    {p.url ? <a href={p.url} target="_blank" rel="noreferrer" style={{ color: "#0b56cc" }}>{p.title}</a> : p.title}  {/* prettier-ignore */}
                    {p.year ? ` (${p.year}${p.scheme ? `, ${p.scheme}` : ""})` : ""}
                  </li>
                ))}
              </ul>
              <p style={{ margin: "4px 0 0", fontSize: "13px", color: "#6b7280" }}>{o.disclaimer}</p>
              <button type="button" style={{ ...SMALL_BUTTON, marginTop: "8px" }} onClick={() => follow.mark("organisation", o.name, false)}>Remove</button>  {/* prettier-ignore */}
            </li>
          ))}
        </ul>
      )}
    </section>
  );
}

// Ticket 18: "Get ready to reach out". For one matching call and up to 5 PM Organisations, the
// "Draft outreach" Action writes a pitch email per organisation and a one-page Capability
// Statement from the profile. The startup copies them and sends them itself: nothing is sent from
// here. The checklist says what PM Organisations ask partners for.

const MAX_ORGANISATIONS = 5;
const DISCLAIMER = "Suggestions only: this organisation is not affiliated with this website and has not asked to be listed.";  // prettier-ignore
const SMALL_BUTTON = { minHeight: "36px", padding: "0 14px", borderRadius: "10px", border: "1px solid #0b62e8", background: "#ffffff", color: "#0b56cc", font: "inherit", fontSize: "14px", fontWeight: 600, cursor: "pointer" } as const;  // prettier-ignore

const CHECKLIST: { item: string; help: string }[] = [
  { item: "Your PIC number", help: "The Participant Identification Code from the EU Participant Register. Coordinators need it to add you to the proposal." },  // prettier-ignore
  { item: "Legal and financial data", help: "Legal name, registration and VAT numbers, address, legal form, your last approved accounts (turnover, balance-sheet total) and your SME status." },  // prettier-ignore
  { item: "Team CVs", help: "Short CVs of the people who would work on the project: their role and their relevant experience, publications or products." },  // prettier-ignore
  { item: "Time commitment", help: "How many person-months a year you can put in, who would do the work, and your monthly personnel cost for the budget." },  // prettier-ignore
  { item: "References", help: "Past projects, pilots, customers or grants that prove you can deliver your part." },  // prettier-ignore
];

function OutreachSection({ matches, outreach, onDrafted }: { matches: Matches | null; outreach: Outreach | null; onDrafted: (o: Outreach) => void }) {  // prettier-ignore
  const attempt = useReportedStep();
  const { model } = useWorkspace();
  const calls = matches?.calls ?? [];
  const organisations = matches?.organisations ?? [];
  const [callId, setCallId] = useState("");
  const [chosen, setChosen] = useState<string[] | null>(null);
  const [busy, setBusy] = useState(false);
  // defaults follow the latest matches: the best call, the top 3 organisations
  const call = calls.some((c) => c.id === callId) ? callId : (calls[0]?.id ?? "");
  const ticked = (chosen ?? organisations.slice(0, 3).map((o) => o.name)).filter((n) => organisations.some((o) => o.name === n));  // prettier-ignore
  const toggle = (name: string) => setChosen(ticked.includes(name) ? ticked.filter((n) => n !== name) : [...ticked, name]);  // prettier-ignore
  const canDraft = !!call && ticked.length > 0 && ticked.length <= MAX_ORGANISATIONS;
  const draft = async () => {
    setBusy(true);
    const result = await attempt(ERROR_KEYS.startupOutreach, "Your outreach could not be drafted", () =>  // prettier-ignore
      api<Outreach>("/api/startups/outreach", { method: "POST", body: JSON.stringify({ call_id: call, organisations: ticked, model }) }),  // prettier-ignore
    );
    setBusy(false);
    if (result) onDrafted(result);
  };
  const notices = outreach ? [...outreach.notices, ...(outreach.model_notice ? [outreach.model_notice] : [])] : [];  // prettier-ignore
  return (
    <section aria-labelledby="reach-out" style={CARD}>
      <h2 id="reach-out" style={H2}>Get ready to reach out</h2>
      <p style={{ margin: "6px 0 0", fontSize: "15px", color: "#4b5563" }}>
        Draft a pitch email to the PM Organisations you choose and a one-page Capability Statement for one of your matching calls. Copy them and send them yourself: this page never contacts anyone for you.  {/* prettier-ignore */}
      </p>
      {calls.length === 0 || organisations.length === 0 ? (
        <p style={{ margin: "12px 0 0", color: "#6b7280" }}>Find matches first: the outreach is drafted for one of your matching calls and its PM Organisations.</p>  /* prettier-ignore */
      ) : (
        <div style={{ display: "flex", flexDirection: "column", gap: "14px", marginTop: "14px" }}>
          <label style={LABEL}>
            Call to pitch for
            <select style={INPUT} value={call} onChange={(e) => setCallId(e.target.value)}>
              {calls.map((c) => <option key={c.id} value={c.id}>{c.title} ({c.id})</option>)}  {/* prettier-ignore */}
            </select>
          </label>
          <fieldset style={{ border: "none", padding: 0, margin: 0 }}>
            <legend style={{ fontSize: "14px", fontWeight: 600, color: "#374151", padding: 0 }}>
              PM Organisations to write to <span style={HELP}>At most {MAX_ORGANISATIONS} per draft.</span>  {/* prettier-ignore */}
            </legend>
            <div style={{ display: "flex", flexDirection: "column", gap: "4px", marginTop: "6px" }}>
              {organisations.map((o) => (
                <label key={o.name} style={{ display: "flex", gap: "8px", alignItems: "center", fontSize: "14px" }}>  {/* prettier-ignore */}
                  <input type="checkbox" checked={ticked.includes(o.name)} disabled={!ticked.includes(o.name) && ticked.length >= MAX_ORGANISATIONS} onChange={() => toggle(o.name)} />  {/* prettier-ignore */}
                  {o.name}{o.country ? ` (${o.country})` : ""}
                </label>
              ))}
            </div>
            <p style={{ ...HELP, margin: "6px 0 0" }}>{DISCLAIMER}</p>
          </fieldset>
          <div style={{ display: "flex", alignItems: "center", gap: "12px", flexWrap: "wrap" }}>
            <button type="button" style={{ ...BUTTON, opacity: busy || !canDraft ? 0.6 : 1 }} disabled={busy || !canDraft} onClick={draft}>  {/* prettier-ignore */}
              {busy ? "Drafting…" : outreach ? "Draft outreach again" : "Draft outreach"}
            </button>
            {ticked.length === 0 && <span style={HELP}>Tick at least one PM Organisation.</span>}
            {busy && <span role="status" style={HELP}>🔭 Writing your emails and Capability Statement. This can take a minute.</span>}  {/* prettier-ignore */}
          </div>
        </div>
      )}
      {outreach && (
        <div style={{ display: "flex", flexDirection: "column", gap: "14px", marginTop: "16px" }}>
          {notices.map((n) => (
            <p key={n} role="note" style={{ margin: 0, padding: "8px 12px", borderRadius: "10px", background: "#fffbeb", color: "#92400e", fontSize: "14px" }}>{n}</p>  /* prettier-ignore */
          ))}
          <p role="note" style={{ margin: 0, alignSelf: "flex-start", fontSize: "12px", fontWeight: 700, padding: "4px 10px", borderRadius: "999px", background: "#fef3c7", color: "#92400e" }}>⚠️ AI-generated draft, check before sending</p>  {/* prettier-ignore */}
          <p style={{ ...HELP, margin: 0 }}>Drafted on {new Date(outreach.drafted_at).toLocaleString()} for {outreach.call_title} ({outreach.call_id}). Draft outreach again after you change your profile.</p>  {/* prettier-ignore */}
          {calls.length > 0 && !calls.some((c) => c.id === outreach.call_id) && (
            <p role="note" style={{ margin: 0, padding: "8px 12px", borderRadius: "10px", background: "#fffbeb", color: "#92400e", fontSize: "14px" }}>These drafts are for a call that is no longer among your matches.</p>  /* prettier-ignore */
          )}
          <StatementCard outreach={outreach} />
          <ol aria-label="Pitch emails" style={{ listStyle: "none", padding: 0, margin: 0, display: "flex", flexDirection: "column", gap: "12px" }}>  {/* prettier-ignore */}
            {outreach.emails.map((e) => (
              <li key={e.organisation} style={{ border: "1px solid #e5e7eb", borderRadius: "12px", padding: "14px 16px" }}>  {/* prettier-ignore */}
                <div style={{ display: "flex", justifyContent: "space-between", gap: "12px", alignItems: "center" }}>  {/* prettier-ignore */}
                  <strong>Email to {e.organisation}</strong>
                  <CopyButton text={e.text} label={`Copy email to ${e.organisation}`} />
                </div>
                <p style={{ margin: "6px 0 0", fontSize: "14px" }}><strong>Subject:</strong> {e.subject}</p>
                <p style={{ margin: "6px 0 0", whiteSpace: "pre-wrap", fontSize: "15px" }}>{e.body}</p>
                <p style={{ margin: "6px 0 0", fontSize: "13px", color: "#6b7280" }}>{DISCLAIMER}</p>
              </li>
            ))}
          </ol>
        </div>
      )}
      <h3 style={H3}>What PM Organisations will ask you</h3>  {/* prettier-ignore */}
      <p style={{ margin: "4px 0 0", fontSize: "15px", color: "#4b5563" }}>Have these ready before they reply, so you can join the proposal quickly.</p>  {/* prettier-ignore */}
      <ul aria-label="What PM Organisations will ask you" style={{ margin: "8px 0 0", paddingLeft: "20px" }}>  {/* prettier-ignore */}
        {CHECKLIST.map((c) => (
          <li key={c.item} style={{ marginTop: "4px" }}><strong>{c.item}:</strong> {c.help}</li>
        ))}
      </ul>
      <a href={PARTICIPANT_REGISTER} target="_blank" rel="noreferrer" style={{ color: "#0b56cc", fontSize: "15px" }}>Register your PIC in the Participant Register</a>  {/* prettier-ignore */}
    </section>
  );
}

function StatementCard({ outreach }: { outreach: Outreach }) {
  const s = outreach.statement;
  return (
    <article aria-label="Capability Statement" style={{ border: "1px solid #e5e7eb", borderRadius: "12px", padding: "14px 16px", background: "#f8fafc" }}>  {/* prettier-ignore */}
      <div style={{ display: "flex", justifyContent: "space-between", gap: "12px", alignItems: "center" }}>  {/* prettier-ignore */}
        <strong>Capability Statement</strong>
        <CopyButton text={s.text} label="Copy Capability Statement" />
      </div>
      <h3 style={{ ...H3, margin: "8px 0 0" }}>{s.headline}</h3>  {/* prettier-ignore */}
      <p style={{ margin: "2px 0 0", fontSize: "14px", color: "#4b5563" }}>For the call {s.call}</p>
      <p style={{ margin: "8px 0 0" }}>{s.summary}</p>
      <strong style={{ display: "block", marginTop: "8px" }}>Core capabilities</strong>
      <ul style={{ margin: "2px 0 0", paddingLeft: "20px" }}>{s.capabilities.map((c) => <li key={c}>{c}</li>)}</ul>  {/* prettier-ignore */}
      <p style={{ margin: "8px 0 0" }}><strong>Our role in the project:</strong> {s.role}</p>
      <p style={{ margin: "4px 0 0" }}><strong>Why this call:</strong> {s.why_this_call}</p>
      {s.track_record && <p style={{ margin: "4px 0 0" }}><strong>Track record:</strong> {s.track_record}</p>}  {/* prettier-ignore */}
      <strong style={{ display: "block", marginTop: "8px" }}>Key facts</strong>
      <ul style={{ margin: "2px 0 0", paddingLeft: "20px" }}>{s.key_facts.map((f) => <li key={f}>{f}</li>)}</ul>  {/* prettier-ignore */}
    </article>
  );
}

function CopyButton({ text, label }: { text: string; label: string }) {
  const attempt = useReportedStep();
  const [copied, setCopied] = useState(false);
  const copy = async () => {
    const ok = await attempt(ERROR_KEYS.startupCopy, "The text could not be copied; select it and copy it by hand", () =>  // prettier-ignore
      navigator.clipboard.writeText(text).then(() => true),
    );
    setCopied(ok === true);
  };
  return (
    <span style={{ display: "flex", alignItems: "center", gap: "8px" }}>
      {copied && <span role="status" style={{ fontSize: "13px", color: "#047857" }}>Copied.</span>}
      <button type="button" aria-label={label} style={SMALL_BUTTON} onClick={copy}>Copy</button>
    </span>
  );
}

// Ticket 19: a short guide to the EU routes built for startups, and the questions startups ask
// before they join a consortium. Static texts with official links; readable signed out too.

const ROUTES: { name: string; text: string; url: string; link: string }[] = [
  { name: "EIC Accelerator", text: "For a single startup or SME with a breakthrough innovation close to market: a grant of up to €2.5 million, with an optional equity investment from the EIC Fund. You apply on your own, without a consortium.", url: "https://eic.ec.europa.eu/eic-funding-opportunities/eic-accelerator_en", link: "EIC Accelerator" },  // prettier-ignore
  { name: "EIC Pathfinder", text: "For early-stage research towards radically new technologies, usually in a small consortium. Startups can join or lead one.", url: "https://eic.ec.europa.eu/eic-funding-opportunities/eic-pathfinder_en", link: "EIC Pathfinder" },  // prettier-ignore
  { name: "Cascade funding open calls", text: "Running EU projects pass part of their budget on to third parties through their own open calls, typically up to €60,000 per startup, with a short application and no consortium to build.", url: "https://ec.europa.eu/info/funding-tenders/opportunities/portal/screen/opportunities/competitive-calls-cs", link: "Calls for funding in cascade on the EU Funding & Tenders Portal" },  // prettier-ignore
  { name: "EIT communities", text: "The European Institute of Innovation and Technology runs Innovation Communities by theme (digital, health, climate, energy, food, manufacturing, mobility, raw materials, culture and creativity) with accelerator programmes, funding and partner networks.", url: "https://eit.europa.eu/", link: "European Institute of Innovation and Technology (EIT)" },  // prettier-ignore
  { name: "European Digital Innovation Hubs", text: "Over 200 hubs across Europe help companies with digital technologies: test before invest, training, help to find investment and contacts in their innovation ecosystem, free or at reduced cost for SMEs.", url: "https://european-digital-innovation-hubs.ec.europa.eu/", link: "Find a European Digital Innovation Hub" },  // prettier-ignore
];

function RoutesGuide() {
  return (
    <section aria-labelledby="other-routes" style={CARD}>
      <h2 id="other-routes" style={H2}>Other EU routes for startups</h2>
      <p style={{ margin: "6px 0 0", fontSize: "15px", color: "#4b5563" }}>
        Joining a consortium is one door. These routes are built for startups too, so you see every door.  {/* prettier-ignore */}
      </p>
      <ul aria-label="Other EU routes for startups" style={{ listStyle: "none", padding: 0, margin: "12px 0 0", display: "flex", flexDirection: "column", gap: "12px" }}>  {/* prettier-ignore */}
        {ROUTES.map((r) => (
          <li key={r.name} style={{ border: "1px solid #e5e7eb", borderRadius: "12px", padding: "14px 16px" }}>  {/* prettier-ignore */}
            <strong>{r.name}</strong>
            <p style={{ margin: "4px 0 0" }}>{r.text}</p>
            <a href={r.url} target="_blank" rel="noreferrer" style={{ color: "#0b56cc", fontSize: "15px" }}>{r.link}</a>  {/* prettier-ignore */}
          </li>
        ))}
      </ul>
    </section>
  );
}

const FAQ: { q: string; a: string; url: string; link: string }[] = [
  { q: "Who owns the IP?", a: "The results belong to the partner that creates them; results created together are owned jointly. What you bring in (your background IP) stays yours: partners get access to it only as far as they need it for the project, and the Consortium Agreement sets the conditions. List your background IP before you sign.", url: "https://intellectual-property-helpdesk.ec.europa.eu/", link: "European IP Helpdesk" },  // prettier-ignore
  { q: "What is the Consortium Agreement?", a: "A contract among the partners, usually signed before the Grant Agreement with the EU. It sets how the project is governed, how the money is shared, who owns what and who may use which results. Most consortia start from a model such as DESCA; read it carefully, and ask for changes before you sign.", url: "https://www.desca-agreement.eu/", link: "The DESCA model Consortium Agreement" },  // prettier-ignore
  { q: "When do payments arrive?", a: "The coordinator receives a pre-financing within 30 days after the Grant Agreement enters into force and passes your share on as the Consortium Agreement says. 5% of the grant is kept in the Mutual Insurance Mechanism and is normally returned at the end. Interim payments follow each reporting period (often 18 months), within 90 days of the report; the balance comes after the final report.", url: "https://ec.europa.eu/info/funding-tenders/opportunities/docs/2021-2027/common/guidance/aga_en.pdf", link: "Annotated Grant Agreement (EU Funding & Tenders Portal)" },  // prettier-ignore
  { q: "How much reporting is there?", a: "At the end of each reporting period you submit a financial statement and your part of the technical report in the Portal, and you deliver your deliverables on time. Keep timesheets and invoices for every cost you claim. If you claim €430,000 or more, you also need a Certificate on the Financial Statements from an auditor. The coordinator may ask for short internal reports in between.", url: "https://ec.europa.eu/info/funding-tenders/opportunities/docs/2021-2027/common/guidance/om_en.pdf", link: "The Funding & Tenders Online Manual" },  // prettier-ignore
  { q: "How is my team size counted for the SME definition?", a: "The EU counts staff in annual work units (AWU): one person working full-time for the whole year is 1 AWU; part-time and seasonal staff, and people who worked only part of the year, count as fractions. Employees, owner-managers and partners working regularly in the company count; apprentices, students in vocational training and staff on maternity or parental leave do not. An SME has fewer than 250 AWU and a turnover of at most €50 million or a balance-sheet total of at most €43 million.", url: SME_DEFINITION, link: "The EU SME definition" },  // prettier-ignore
];

function Faq() {
  return (
    <section aria-labelledby="faq" style={CARD}>
      <h2 id="faq" style={H2}>Questions startups ask</h2>
      <div style={{ display: "flex", flexDirection: "column", gap: "8px", marginTop: "12px" }}>
        {FAQ.map((f) => (
          <details key={f.q} style={{ border: "1px solid #e5e7eb", borderRadius: "12px", padding: "10px 16px" }}>  {/* prettier-ignore */}
            <summary style={{ cursor: "pointer", fontWeight: 600 }}>{f.q}</summary>
            <p style={{ margin: "8px 0 0" }}>{f.a}</p>
            <a href={f.url} target="_blank" rel="noreferrer" style={{ color: "#0b56cc", fontSize: "15px" }}>{f.link}</a>  {/* prettier-ignore */}
          </details>
        ))}
      </div>
    </section>
  );
}
