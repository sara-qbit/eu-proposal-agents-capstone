// Converted from the mockup by scripts/mockup_to_jsx.py (texts word for word), then adapted.
import React from "react";

import type { OnChange, OnClick, OnKey, Slot, ViewProps } from "./viewProps";

export type Pill = { on: boolean; off: boolean; toggle: () => void };
export type SearchResult = {
  score: number | "";
  hasScore: boolean;
  high: boolean;
  mid: boolean;
  progCode: string;
  type: string;
  hasCluster: boolean;
  cluster: string;
  clusterName: string;
  title: string;
  url: string;
  idLine: string;
  why: string;
  deadline: string;
  budget: string;
  ok: boolean;
  notOk: boolean;
  closed: boolean;
  issue: string;
  saved: boolean;
  unsaved: boolean;
  toggleSave: () => void;
  check: () => void;
};
export type SearchVals = {
  isSearch: boolean;
  savedSection: Slot;
  query: string;
  extra: string;
  cluster: string;
  onQuery: OnChange;
  onQueryKey: OnKey;
  onExtra: OnChange<HTMLTextAreaElement>;
  onCluster: OnChange<HTMLSelectElement>;
  programmes: (Pill & { name: string })[];
  typePills: (Pill & { label: string; full: string })[];
  onlyEligible: boolean;
  onOnlyEligible: OnChange;
  consortiumSummary: string;
  results: SearchResult[];
  empty: boolean;
  countLabel: string;
  subtitle: string;
  loading: boolean;
  notice: string;
  usageLabel: string;
  runSearch: () => void;
  reset: () => void;
  goElig: OnClick;
};

export default function SearchView({ v }: ViewProps<SearchVals>) {
  return (
    <>
  {v.isSearch && (<>
  <main style={{flex: "1", padding: "40px 32px 64px"}}>
    <div style={{maxWidth: "1120px", margin: "0 auto"}}>
      <h1 style={{margin: "0", fontSize: "36px", fontWeight: "600", letterSpacing: "-0.02em", lineHeight: "1.2", display: "flex", alignItems: "center", gap: "14px"}}>
        <svg width="76" height="60" viewBox="0 0 76 60" aria-hidden="true" style={{flex: "none"}}>
          <path className="sc-beam" d="M52 14 L76 2 L76 30 Z" fill="#fde68a"></path>
          <g className="sc-bot">
            <line x1="22" y1="6" x2="22" y2="12" stroke="#111827" strokeWidth="2" strokeLinecap="round"></line>
            <circle cx="22" cy="4.5" r="2.5" fill="#0b62e8"></circle>
            <rect x="8" y="12" width="28" height="22" rx="7" fill="#111827"></rect>
            <circle cx="16" cy="22" r="2.4" fill="#ffffff"></circle>
            <circle cx="28" cy="22" r="3.4" fill="none" stroke="#ffffff" strokeWidth="1.6"></circle>
            <circle cx="28" cy="22" r="1.4" fill="#ffffff"></circle>
            <path d="M16 28.5 Q22 31.5 28 28.5" stroke="#ffffff" strokeWidth="1.6" fill="none" strokeLinecap="round"></path>
            <rect x="12" y="35" width="20" height="16" rx="5" fill="#111827"></rect>
            <line x1="12" y1="40" x2="6" y2="47" stroke="#111827" strokeWidth="3" strokeLinecap="round"></line>
            <g className="sc-scope">
              <line x1="32" y1="40" x2="38" y2="32" stroke="#111827" strokeWidth="3" strokeLinecap="round"></line>
              <rect x="34" y="20" width="20" height="7" rx="2" fill="#0b62e8" transform="rotate(-28 44 23.5)"></rect>
              <rect x="50" y="13" width="5" height="9" rx="1.5" fill="#fbbf24" transform="rotate(-28 52.5 17.5)"></rect>
            </g>
          </g>
        </svg>
        Search Horizon Projects
      </h1>
      <p style={{margin: "12px 0 0", fontSize: "16px", lineHeight: "1.6", color: "#4b5563", maxWidth: "640px"}}>Describe your idea and the Search Agent 🔭 scans Horizon Europe calls for the best fit, ranked by how well they match.</p>

      <div style={{marginTop: "28px", display: "flex", flexDirection: "column", gap: "12px", background: "#f6f7f9", border: "1px solid #eceef1", borderRadius: "16px", padding: "12px"}}>
       <div style={{display: "flex", flexWrap: "wrap", gap: "12px", alignItems: "center"}}>
        <label style={{flex: "1 1 320px", display: "flex", alignItems: "center", gap: "10px", background: "#ffffff", border: "1px solid #e5e7eb", borderRadius: "12px", padding: "0 14px", minHeight: "48px", color: "#6b7280"}}>
          <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" aria-hidden="true"><circle cx="11" cy="11" r="7"></circle><path d="m20 20-3.5-3.5"></path></svg>
          <span style={{position: "absolute", width: "1px", height: "1px", overflow: "hidden", clip: "rect(0 0 0 0)"}}>Describe your project idea</span>
          <input id="sc-query" type="search" value={v.query} onChange={v.onQuery} onKeyDown={v.onQueryKey} placeholder="Describe your project idea, e.g. AI for energy grids" style={{flex: "1", minWidth: "0", border: "none", background: "transparent", font: "inherit", fontSize: "16px", color: "#111827", outline: "none"}} />
        </label>
        <button type="button" onClick={v.runSearch} disabled={v.loading} style={{display: "inline-flex", alignItems: "center", justifyContent: "center", gap: "8px", height: "48px", padding: "0 20px", borderRadius: "12px", background: "#0b62e8", color: "#ffffff", fontSize: "15px", fontWeight: "600", border: "none", cursor: "pointer"}}>Search with Search Agent <span aria-hidden="true">🔭</span></button>
       </div>
       <div style={{background: "#ffffff", border: "1px solid #e5e7eb", borderRadius: "12px", padding: "12px 14px"}}>
        <label htmlFor="sc-extra" style={{display: "flex", alignItems: "center", gap: "8px", fontSize: "14px", fontWeight: "600", color: "#111827"}}><span aria-hidden="true">🧠</span> Other key search and expertise</label>
        <textarea id="sc-extra" rows={2} value={v.extra} onChange={v.onExtra} placeholder="Add more keywords or your team’s expertise, separated by commas, e.g. machine learning, smart grids, life-cycle assessment" style={{marginTop: "8px", width: "100%", boxSizing: "border-box", resize: "vertical", border: "1px solid #e5e7eb", borderRadius: "10px", padding: "10px 12px", font: "inherit", fontSize: "15px", lineHeight: "1.5", color: "#111827", background: "#fafafa"}}></textarea>
        <p style={{margin: "6px 0 0", fontSize: "13px", color: "#4b5563"}}>The Search Agent also uses these keywords and skills when matching calls.</p>
       </div>
      </div>

      <div style={{marginTop: "28px", display: "flex", flexWrap: "wrap", gap: "28px", alignItems: "flex-start"}}>
        <aside aria-label="Filters" style={{flex: "1 1 240px", maxWidth: "300px", display: "flex", flexDirection: "column", gap: "24px"}}>
          <div>
            <p id="sc-funding-label" style={{margin: "0", fontSize: "13px", fontWeight: "600", letterSpacing: "0.04em", textTransform: "uppercase", color: "#374151"}}>Funding Type</p>
            <div role="group" aria-labelledby="sc-funding-label" style={{marginTop: "8px", display: "flex", flexDirection: "column", border: "1px solid #e5e7eb", borderRadius: "10px", overflow: "hidden"}}>
              {(v.programmes || []).map((p, p_i) => (<React.Fragment key={p_i}>
                {p.on && (<>
                  <button type="button" aria-pressed="true" onClick={p.toggle} style={{display: "flex", alignItems: "center", gap: "10px", width: "100%", minHeight: "44px", padding: "8px 10px", border: "none", borderBottom: "1px solid #f1f2f4", background: "#eff6ff", font: "inherit", fontSize: "14px", lineHeight: "1.35", color: "#111827", textAlign: "left", cursor: "pointer"}}>
                    <span style={{flex: "none", display: "inline-flex", alignItems: "center", justifyContent: "center", width: "16px", height: "16px", borderRadius: "4px", background: "#0b62e8", color: "#ffffff", fontSize: "11px"}}>✓</span>
                    <span style={{flex: "1", minWidth: "0"}}>{p.name}</span>
                  </button>
                </>)}
                {p.off && (<>
                  <button type="button" aria-pressed="false" onClick={p.toggle} style={{display: "flex", alignItems: "center", gap: "10px", width: "100%", minHeight: "44px", padding: "8px 10px", border: "none", borderBottom: "1px solid #f1f2f4", background: "#ffffff", font: "inherit", fontSize: "14px", lineHeight: "1.35", color: "#111827", textAlign: "left", cursor: "pointer"}}>
                    <span style={{flex: "none", width: "16px", height: "16px", borderRadius: "4px", border: "1.5px solid #9ca3af", boxSizing: "border-box"}}></span>
                    <span style={{flex: "1", minWidth: "0"}}>{p.name}</span>
                  </button>
                </>)}
              </React.Fragment>))}
            </div>
          </div>
          <div>
            <label htmlFor="sc-cluster" style={{display: "block", fontSize: "13px", fontWeight: "600", letterSpacing: "0.04em", textTransform: "uppercase", color: "#374151"}}>Cluster</label>
            <select id="sc-cluster" value={v.cluster} onChange={v.onCluster} style={{marginTop: "8px", width: "100%", height: "44px", border: "1px solid #d1d5db", borderRadius: "10px", padding: "0 10px", font: "inherit", fontSize: "15px", color: "#111827", background: "#ffffff"}}>
              <option value="all">All clusters</option>
              <option value="1">1 · Health</option>
              <option value="2">2 · Culture, Creativity &amp; Inclusive Society</option>
              <option value="3">3 · Civil Security for Society</option>
              <option value="4">4 · Digital, Industry &amp; Space</option>
              <option value="5">5 · Climate, Energy &amp; Mobility</option>
              <option value="6">6 · Food, Bioeconomy &amp; Environment</option>
            </select>
          </div>
          <div>
            <p style={{margin: "0", fontSize: "13px", fontWeight: "600", letterSpacing: "0.04em", textTransform: "uppercase", color: "#374151"}}>Action type</p>
            <div style={{marginTop: "8px", display: "flex", flexDirection: "column", gap: "8px"}}>
              {(v.typePills || []).map((t, t_i) => (<React.Fragment key={t_i}>
                {t.on && (<>
                  <button type="button" aria-pressed="true" onClick={t.toggle} style={{display: "flex", alignItems: "center", gap: "10px", minHeight: "44px", padding: "0 12px", borderRadius: "10px", border: "1.5px solid #0b62e8", background: "#eff6ff", font: "inherit", fontSize: "15px", color: "#111827", textAlign: "left", cursor: "pointer"}}>
                    <span style={{display: "inline-flex", alignItems: "center", justifyContent: "center", width: "18px", height: "18px", borderRadius: "5px", background: "#0b62e8", color: "#ffffff", fontSize: "12px"}}>✓</span>
                    <strong>{t.label}</strong> <span style={{color: "#4b5563", fontSize: "14px"}}>{t.full}</span>
                  </button>
                </>)}
                {t.off && (<>
                  <button type="button" aria-pressed="false" onClick={t.toggle} style={{display: "flex", alignItems: "center", gap: "10px", minHeight: "44px", padding: "0 12px", borderRadius: "10px", border: "1.5px solid #e5e7eb", background: "#ffffff", font: "inherit", fontSize: "15px", color: "#374151", textAlign: "left", cursor: "pointer"}}>
                    <span style={{width: "18px", height: "18px", borderRadius: "5px", border: "1.5px solid #9ca3af", boxSizing: "border-box"}}></span>
                    <strong>{t.label}</strong> <span style={{color: "#6b7280", fontSize: "14px"}}>{t.full}</span>
                  </button>
                </>)}
              </React.Fragment>))}
            </div>
          </div>
          <div style={{border: "1px solid #d4e3fb", background: "#f5f9ff", borderRadius: "14px", padding: "14px"}}>
            <p style={{margin: "0", fontSize: "13px", fontWeight: "600", letterSpacing: "0.04em", textTransform: "uppercase", color: "#0b56cc"}}>Your consortium</p>
            <p style={{margin: "6px 0 0", fontSize: "14px", lineHeight: "1.5", color: "#374151"}}>{v.consortiumSummary}</p>
            <button type="button" onClick={v.goElig} style={{marginTop: "8px", minHeight: "36px", padding: "0 12px", borderRadius: "8px", border: "1px solid #0b62e8", background: "#ffffff", font: "inherit", fontSize: "14px", fontWeight: "600", color: "#0b56cc", cursor: "pointer"}}>Edit partners</button>
            <label style={{marginTop: "12px", display: "flex", alignItems: "flex-start", gap: "10px", fontSize: "14px", lineHeight: "1.4", color: "#111827", cursor: "pointer"}}>
              <input type="checkbox" checked={v.onlyEligible} onChange={v.onOnlyEligible} style={{flex: "none", marginTop: "2px", width: "18px", height: "18px", accentColor: "#0b62e8"}} />
              Only show calls my consortium qualifies for
            </label>
          </div>
          <button type="button" onClick={v.reset} style={{alignSelf: "flex-start", minHeight: "40px", padding: "0 4px", background: "none", border: "none", font: "inherit", fontSize: "14px", color: "#0b56cc", textDecoration: "underline", textUnderlineOffset: "3px", cursor: "pointer"}}>Clear all filters</button>
        </aside>

        <section id="results" aria-label="Matching calls" style={{flex: "999 1 560px", minWidth: "0"}}>
          {v.savedSection}
          <div style={{display: "flex", flexWrap: "wrap", justifyContent: "space-between", alignItems: "baseline", gap: "8px"}}>
            <h2 style={{margin: "0", fontSize: "20px", fontWeight: "600"}} aria-live="polite">{v.countLabel}</h2>
            <span style={{fontSize: "13px", color: "#6b7280"}}>{v.subtitle}</span>
          </div>


          {v.loading && (<p role="status" style={{margin: "12px 0 0", fontSize: "14px", color: "#0b56cc"}}>🔭 The Search Agent is scanning the EU Funding &amp; Tenders Portal…</p>)}
          {v.notice && (<p role="status" style={{margin: "12px 0 0", fontSize: "14px", lineHeight: "1.5", color: "#b45309", background: "#fffbeb", border: "1px solid #fcd34d", borderRadius: "10px", padding: "8px 12px"}}>{v.notice}</p>)}
          {v.usageLabel && (<p style={{margin: "8px 0 0", fontSize: "12px", color: "#6b7280"}}>{v.usageLabel}</p>)}
          {v.empty && (<>
            <div style={{marginTop: "16px", border: "1px dashed #d1d5db", borderRadius: "16px", padding: "32px", textAlign: "center", color: "#4b5563"}}>
              <p style={{margin: "0", fontSize: "16px"}}>The Search Agent couldn’t find a call for that. Try other words or clear the filters.</p>
            </div>
          </>)}

          <div style={{marginTop: "16px", display: "flex", flexDirection: "column", gap: "14px"}}>
            {(v.results || []).map((c, c_i) => (<React.Fragment key={c_i}>
              <article style={{border: "1px solid #e5e7eb", borderRadius: "16px", padding: "20px", display: "flex", flexWrap: "wrap", gap: "18px", alignItems: "flex-start", background: "#ffffff"}}>
                <div style={{flex: "none", width: "72px", display: "flex", flexDirection: "column", alignItems: "center", gap: "2px"}}>
                  {c.high && (<>
                    <span style={{display: "flex", alignItems: "center", justifyContent: "center", width: "60px", height: "60px", borderRadius: "999px", border: "5px solid #16a34a", boxSizing: "border-box", fontSize: "17px", fontWeight: "700", color: "#15803d"}}>{c.score}%</span>
                  </>)}
                  {c.mid && (<>
                    <span style={{display: "flex", alignItems: "center", justifyContent: "center", width: "60px", height: "60px", borderRadius: "999px", border: "5px solid #f59e0b", boxSizing: "border-box", fontSize: "17px", fontWeight: "700", color: "#b45309"}}>{c.score}%</span>
                  </>)}
                  {c.hasScore && (<span style={{fontSize: "12px", color: "#6b7280"}}>match</span>)}
                </div>
                <div style={{flex: "1 1 300px", minWidth: "0"}}>
                  <div style={{display: "flex", flexWrap: "wrap", gap: "6px"}}>
                    <span style={{fontSize: "12px", fontWeight: "700", padding: "3px 8px", borderRadius: "999px", background: "#111827", color: "#ffffff"}}>{c.progCode}</span>
                    <span style={{fontSize: "12px", fontWeight: "600", padding: "3px 8px", borderRadius: "999px", background: "#eff6ff", color: "#0b56cc"}}>{c.type}</span>
                    {c.hasCluster && (<>
                      <span style={{fontSize: "12px", fontWeight: "500", padding: "3px 8px", borderRadius: "999px", background: "#f3f4f6", color: "#374151"}}>Cluster {c.cluster} · {c.clusterName}</span>
                    </>)}
                  </div>
                  <h3 style={{margin: "10px 0 0", fontSize: "18px", fontWeight: "600", lineHeight: "1.35"}}>{c.url ? (<a href={c.url} target="_blank" rel="noopener noreferrer" style={{color: "#111827", textDecoration: "none"}}>{c.title}</a>) : c.title}</h3>
                  <p style={{margin: "2px 0 0", fontSize: "12px", color: "#6b7280"}}>{c.idLine}</p>
                  <p style={{margin: "6px 0 0", fontSize: "15px", lineHeight: "1.55", color: "#4b5563"}}>{c.why}</p>
                  <div style={{marginTop: "12px", display: "flex", flexWrap: "wrap", gap: "8px 20px", fontSize: "14px", color: "#374151"}}>
                    <span><span aria-hidden="true">📅</span> Deadline {c.deadline}</span>
                    <span><span aria-hidden="true">💶</span> {c.budget} per project</span>
                  </div>
                  <div style={{marginTop: "10px"}}>
                    {c.ok && (<><span style={{display: "inline-flex", alignItems: "center", gap: "6px", fontSize: "13px", fontWeight: "600", padding: "4px 10px", borderRadius: "999px", background: "#dcfce7", color: "#166534"}}>✅ Your consortium qualifies</span></>)}
                    {c.notOk && (<><span style={{display: "inline-flex", alignItems: "center", gap: "6px", fontSize: "13px", fontWeight: "600", padding: "4px 10px", borderRadius: "999px", background: "#fee2e2", color: "#991b1b"}}>⚠️ Consortium doesn’t qualify yet · {c.issue}</span></>)}
                    {c.closed && (<><span style={{display: "inline-flex", alignItems: "center", gap: "6px", fontSize: "13px", fontWeight: "600", padding: "4px 10px", borderRadius: "999px", background: "#f3f4f6", color: "#374151"}}>🔒 Closed call · for learning only</span></>)}
                  </div>
                </div>
                <div style={{flex: "0 1 auto", display: "flex", flexWrap: "wrap", gap: "8px", alignItems: "center", marginLeft: "auto"}}>
                  {c.saved && (<>
                    <button type="button" aria-pressed="true" onClick={c.toggleSave} style={{minHeight: "40px", padding: "0 14px", borderRadius: "10px", border: "1px solid #fcd34d", background: "#fffbeb", font: "inherit", fontSize: "14px", color: "#92400e", cursor: "pointer"}}>★ Saved</button>
                  </>)}
                  {c.unsaved && (<>
                    <button type="button" aria-pressed="false" onClick={c.toggleSave} style={{minHeight: "40px", padding: "0 14px", borderRadius: "10px", border: "1px solid #e5e7eb", background: "#ffffff", font: "inherit", fontSize: "14px", color: "#374151", cursor: "pointer"}}>☆ Save</button>
                  </>)}
                  <button type="button" onClick={c.check} style={{display: "inline-flex", alignItems: "center", minHeight: "40px", padding: "0 14px", borderRadius: "10px", border: "none", background: "#111827", color: "#ffffff", font: "inherit", fontSize: "14px", fontWeight: "500", cursor: "pointer"}}>Proceed</button>
                </div>
              </article>
            </React.Fragment>))}
          </div>
        </section>
      </div>
    </div>
  </main>
  </>)}
    </>
  );
}
