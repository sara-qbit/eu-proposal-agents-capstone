"use client";

// 📚 Project list (v1.5): what the consortium must take into account for the selected call.
// From the call (its brief): Expected Outcomes, Scope, required activities, the projects and
// initiatives it names, regulations. Plus the consortium's own list: funded projects, CORDIS
// projects, other projects and regulations or acts related to the call. Agents read all of it.

import { useCallback, useEffect, useState } from "react";
import { api } from "@/lib/api";
import { useErrors } from "@/lib/errors";

type Kind = "funded" | "cordis" | "project" | "regulation";
type Item = { id: string; kind: Kind; name: string; note: string; added_by: "user" | "agent" };
type Brief = {
  expected_outcomes: string[];
  scope_items: string[];
  required_activities: string[];
  linked_items: { name: string; kind: string; how_to_relate: string }[];
  regulations: { name: string; why: string }[];
  cross_cutting: string[];
};

const KINDS: [Kind, string][] = [
  ["funded", "Funded project"],
  ["cordis", "CORDIS project"],
  ["project", "Other project or initiative"],
  ["regulation", "Regulation or act"],
];
const LABEL = Object.fromEntries(KINDS) as Record<Kind, string>;

const card: React.CSSProperties = { marginTop: "16px", border: "1px solid #e5e7eb", borderRadius: "16px", padding: "18px", background: "#ffffff" };  // prettier-ignore
const h3: React.CSSProperties = { margin: "12px 0 4px", fontSize: "15px", fontWeight: 600 };
const field: React.CSSProperties = { height: "40px", border: "1px solid #d1d5db", borderRadius: "10px", padding: "0 10px", font: "inherit", fontSize: "15px", boxSizing: "border-box" };  // prettier-ignore
const small: React.CSSProperties = { minHeight: "32px", padding: "0 10px", borderRadius: "8px", border: "1px solid #c7d2fe", background: "#eef2ff", color: "#3730a3", font: "inherit", fontSize: "13px", fontWeight: 600, cursor: "pointer" };  // prettier-ignore

function Numbered({ title, items, prefix }: { title: string; items: string[]; prefix: string }) {
  if (!items.length) return null;
  return (
    <>
      <h3 style={h3}>{title}</h3>
      <ol style={{ margin: 0, paddingLeft: 0, listStyle: "none", fontSize: "14px", lineHeight: 1.6 }}>
        {items.map((x, i) => <li key={i}><strong>{prefix}{i + 1}</strong> {x}</li>)}
      </ol>
    </>
  );
}

export default function ProjectListPanel({
  wsId,
  target,
  isCall,
  model,
  funded,
}: {
  wsId: string;
  target: string;
  isCall: boolean;
  model: string;
  funded: { name: string; results: string }[];
}) {
  const { report, dismiss } = useErrors();
  const [items, setItems] = useState<Item[]>([]);
  const [briefReload, setBriefReload] = useState(0); // Retry of a failed brief reruns the effect
  const [brief, setBrief] = useState<Brief | null>(null);
  const [briefNotice, setBriefNotice] = useState("");
  const [briefState, setBriefState] = useState<"idle" | "loading" | "error">("idle");
  const [form, setForm] = useState<{ kind: Kind; name: string; note: string }>({ kind: "regulation", name: "", note: "" });  // prettier-ignore
  const base = `/api/workspaces/${wsId}/project-list`;

  const loadItems = useCallback(() => {
    api<Item[]>(base)
      .then((list) => {
        setItems(list);
        dismiss("project-list");
      })
      .catch((e) => report("project-list", "The project list could not be loaded", e, loadItems));
  }, [base, report, dismiss]);

  useEffect(() => {
    loadItems();
    setBrief(null);
    setBriefNotice("");
    if (!isCall) return;
    setBriefState("loading");
    api<{ brief: Brief | null; model_notice?: string }>(`/api/workspaces/${wsId}/call-brief?model=${encodeURIComponent(model)}`)  // prettier-ignore
      .then((r) => {
        setBrief(r.brief);
        setBriefNotice(r.model_notice || "");
        setBriefState("idle");
        dismiss("call-brief");
      })
      .catch((e) => {
        setBriefState("error");
        report("call-brief", "The call could not be read", e, () => setBriefReload((n) => n + 1));
      });
  }, [wsId, target, isCall, model, loadItems, briefReload, report, dismiss]);

  const change = async (path: string, init: RequestInit, retry: () => unknown) => {
    try {
      setItems(await api<Item[]>(path, init));
      dismiss("project-list-edit");
    } catch (e) {
      report("project-list-edit", "Your project list change is not saved", e, retry);
    }
  };
  const add = async (kind: Kind, name: string, note: string): Promise<void> => {
    if (!name.trim()) return;
    await change(base, { method: "POST", body: JSON.stringify({ kind, name: name.trim(), note: note.trim() }) }, () => add(kind, name, note));  // prettier-ignore
  };
  const remove = async (id: string): Promise<void> =>
    change(`${base}/${id}`, { method: "DELETE" }, () => remove(id));
  const listed = new Set(items.map((i) => i.name.toLowerCase()));

  return (
    <div style={{ maxWidth: "1120px", width: "100%", margin: "0 auto", padding: "0 32px 32px", boxSizing: "border-box" }}>  {/* prettier-ignore */}
      <h2 style={{ margin: "28px 0 0", fontSize: "20px", fontWeight: 600 }}>📚 Project list</h2>
      <p style={{ margin: "4px 0 0", fontSize: "14px", lineHeight: 1.5, color: "#4b5563" }}>
        Everything the consortium must take into account for this call: what the call asks for, the
        projects and initiatives it names, the regulations related to its subject, your funded projects and
        related EU projects. The ⚛️🤖 and 🧭🤖 agents read this list and can add to it when you ask
        them.
      </p>

      <section aria-label="From the selected call" style={card}>
        <h3 style={{ ...h3, marginTop: 0 }}>From the selected call</h3>
        {!isCall && <p style={{ margin: 0, fontSize: "14px", color: "#4b5563" }}>Select a specific call to see what it asks for.</p>}  {/* prettier-ignore */}
        {isCall && briefState === "loading" && <p role="status" style={{ margin: 0, fontSize: "14px", color: "#4b5563" }}>📄 Reading the call… (first time only, about 20 seconds)</p>}  {/* prettier-ignore */}
        {isCall && briefState === "error" && <p role="alert" style={{ margin: 0, fontSize: "14px", color: "#b91c1c" }}>The call could not be read. Try again later.</p>}  {/* prettier-ignore */}
        {briefNotice && <p role="status" style={{ margin: "0 0 8px", fontSize: "14px", color: "#b45309" }}>⚠️ {briefNotice}</p>}  {/* prettier-ignore */}
        {brief && (
          <>
            <Numbered title="Expected Outcomes" items={brief.expected_outcomes} prefix="EO" />
            <Numbered title="Scope" items={brief.scope_items} prefix="S" />
            {brief.required_activities.length > 0 && (
              <>
                <h3 style={h3}>Activities the call requires</h3>
                <ul style={{ margin: 0, paddingLeft: "20px", fontSize: "14px", lineHeight: 1.6 }}>
                  {brief.required_activities.map((x, i) => <li key={i}>{x}</li>)}
                </ul>
              </>
            )}
            {[
              { title: "Projects and initiatives the call names", rows: brief.linked_items.map((x) => ({ name: x.name, note: x.how_to_relate, kind: "project" as Kind })) },  // prettier-ignore
              { title: "Regulations to respect", rows: brief.regulations.map((x) => ({ name: x.name, note: x.why, kind: "regulation" as Kind })) },  // prettier-ignore
            ].map((g) => g.rows.length > 0 && (
              <div key={g.title}>
                <h3 style={h3}>{g.title}</h3>
                <ul style={{ margin: 0, padding: 0, listStyle: "none", fontSize: "14px", lineHeight: 1.6 }}>
                  {g.rows.map((r, i) => (
                    <li key={i} style={{ display: "flex", gap: "10px", alignItems: "baseline", padding: "3px 0" }}>  {/* prettier-ignore */}
                      <span style={{ flex: 1 }}><strong>{r.name}</strong>: {r.note}</span>
                      {listed.has(r.name.toLowerCase()) ? (
                        <span style={{ fontSize: "13px", color: "#15803d" }}>✓ in your list</span>
                      ) : (
                        <button type="button" style={small} onClick={() => add(r.kind, r.name, r.note)}>+ Add to list</button>  // prettier-ignore
                      )}
                    </li>
                  ))}
                </ul>
              </div>
            ))}
            {brief.cross_cutting.length > 0 && (
              <>
                <h3 style={h3}>Cross-cutting expectations</h3>
                <ul style={{ margin: 0, paddingLeft: "20px", fontSize: "14px", lineHeight: 1.6 }}>
                  {brief.cross_cutting.map((x, i) => <li key={i}>{x}</li>)}
                </ul>
              </>
            )}
          </>
        )}
      </section>

      <section aria-label="Your project list" style={card}>
        <h3 style={{ ...h3, marginTop: 0 }}>Your list for this call</h3>
        {funded.filter((f) => f.name).length > 0 && (
          <p style={{ margin: "0 0 8px", fontSize: "14px", color: "#4b5563" }}>
            Your funded projects (edit them in 💡 Best Idea): {funded.filter((f) => f.name).map((f) => f.name).join(", ")}.  {/* prettier-ignore */}
          </p>
        )}
        {items.length === 0 ? (
          <p style={{ margin: 0, fontSize: "14px", color: "#4b5563" }}>Nothing yet. Add projects, initiatives or regulations below, or ask an agent: “Add the regulations this call must follow to our project list.”</p>  // prettier-ignore
        ) : (
          <ul style={{ margin: 0, padding: 0, listStyle: "none" }}>
            {items.map((it) => (
              <li key={it.id} style={{ display: "flex", gap: "10px", alignItems: "baseline", padding: "8px 0", borderTop: "1px solid #f3f4f6", fontSize: "14px", lineHeight: 1.5 }}>  {/* prettier-ignore */}
                <span style={{ flex: "none", fontSize: "12px", fontWeight: 700, color: "#3730a3", background: "#eef2ff", borderRadius: "999px", padding: "2px 8px" }}>{LABEL[it.kind]}</span>  {/* prettier-ignore */}
                <span style={{ flex: 1 }}>
                  <strong>{it.name}</strong>
                  {it.note && <span style={{ color: "#4b5563" }}>: {it.note}</span>}
                  {it.added_by === "agent" && <span style={{ color: "#6b7280" }}> · added by an agent 🤖</span>}  {/* prettier-ignore */}
                </span>
                <button type="button" aria-label={`Remove ${it.name}`} onClick={() => remove(it.id)} style={{ ...small, background: "#ffffff", color: "#b91c1c", borderColor: "#fecaca" }}>Remove</button>  {/* prettier-ignore */}
              </li>
            ))}
          </ul>
        )}
        <form
          onSubmit={(e) => {
            e.preventDefault();
            add(form.kind, form.name, form.note).then(() => setForm({ ...form, name: "", note: "" }));
          }}
          style={{ marginTop: "14px", display: "flex", flexWrap: "wrap", gap: "8px", alignItems: "flex-end" }}  // prettier-ignore
        >
          <label style={{ display: "flex", flexDirection: "column", gap: "4px", fontSize: "13px", fontWeight: 600 }}>  {/* prettier-ignore */}
            Type
            <select value={form.kind} onChange={(e) => setForm({ ...form, kind: e.target.value as Kind })} style={field}>  {/* prettier-ignore */}
              {KINDS.map(([k, l]) => <option key={k} value={k}>{l}</option>)}
            </select>
          </label>
          <label style={{ flex: "1 1 200px", display: "flex", flexDirection: "column", gap: "4px", fontSize: "13px", fontWeight: 600 }}>  {/* prettier-ignore */}
            Name
            <input value={form.name} onChange={(e) => setForm({ ...form, name: e.target.value })} placeholder="e.g. a regulation, act or standard related to this call" style={field} />  {/* prettier-ignore */}
          </label>
          <label style={{ flex: "2 1 260px", display: "flex", flexDirection: "column", gap: "4px", fontSize: "13px", fontWeight: 600 }}>  {/* prettier-ignore */}
            How we take it into account
            <input value={form.note} onChange={(e) => setForm({ ...form, note: e.target.value })} placeholder="e.g. our model is high-risk medical AI: plan conformity steps" style={field} />  {/* prettier-ignore */}
          </label>
          <button type="submit" disabled={!form.name.trim()} style={{ ...field, border: "none", background: "#0b62e8", color: "#ffffff", fontWeight: 600, cursor: "pointer", padding: "0 16px" }}>Add</button>  {/* prettier-ignore */}
        </form>
      </section>
    </div>
  );
}
