"use client";

// Ticket 08: who is in the Workspace and their role. Every member sees the list; owners add
// members by the email of an existing account, change roles and remove members. Any member may
// leave. The backend keeps at least one owner and says so when a change would remove the last.
// Ticket 09: owners also make, see and revoke share links here.
// Ticket 10: the privacy settings (LangSmith tracing) and deleting the Workspace.

import { useState } from "react";
import PrivacySettings from "@/components/PrivacySettings";
import ShareLinks from "@/components/ShareLinks";
import { api, type MembersView, type Role } from "@/lib/api";
import { ERROR_KEYS } from "@/lib/errorKeys";
import { useReportedLoad, useReportedStep } from "@/lib/useReportedLoad";
import { useWorkspace } from "@/lib/workspace";

const ROLES: Role[] = ["owner", "editor", "viewer"];
const INPUT = { height: "40px", border: "1px solid #d1d5db", borderRadius: "10px", padding: "0 10px", font: "inherit", fontSize: "14px", color: "#111827" } as const;  // prettier-ignore
const BUTTON = { minHeight: "40px", padding: "0 14px", borderRadius: "10px", border: "1px solid #0b62e8", background: "#ffffff", font: "inherit", fontSize: "14px", fontWeight: 600, color: "#0b56cc", cursor: "pointer" } as const;  // prettier-ignore
const DANGER = { ...BUTTON, border: "1px solid #fecaca", color: "#b91c1c" } as const;

export default function MembersPage() {
  const { ws, saveAll } = useWorkspace();
  const attempt = useReportedStep();
  const [email, setEmail] = useState("");
  const [newRole, setNewRole] = useState<Role>("viewer");
  const [busy, setBusy] = useState(false);

  const path = ws ? `/api/workspaces/${ws.id}/members` : "";
  const view = useReportedLoad<MembersView>(
    ERROR_KEYS.members,
    "The members could not be loaded",
    () => api<MembersView>(path),
    [path],
    { enabled: !!ws },
  );
  if (!ws) return <main style={{ flex: 1, padding: "40px 32px" }}>Loading…</main>;
  const data = view.data;
  const isOwner = data?.role === "owner";

  /** One change; the list shows the backend's answer (or the error toast says why not). */
  const change = async (title: string, step: () => Promise<MembersView>) => {
    setBusy(true);
    const result = await attempt(ERROR_KEYS.membersEdit, title, step);
    if (result) view.setData(result);
    setBusy(false);
    return result;
  };
  const add = async (e: React.FormEvent) => {
    e.preventDefault();
    const body = JSON.stringify({ email: email.trim(), role: newRole });
    if (await change("The member could not be added", () => api<MembersView>(path, { method: "POST", body }))) setEmail("");  // prettier-ignore
  };
  const setRole = (userId: string, role: Role) =>
    change("The role could not be changed", () =>
      api<MembersView>(`${path}/${userId}`, { method: "PATCH", body: JSON.stringify({ role }) }),
    );
  const remove = (userId: string) =>
    change("The member could not be removed", () => api<MembersView>(`${path}/${userId}`, { method: "DELETE" }));  // prettier-ignore
  const leave = async () => {
    if (!data || !window.confirm(`Leave ${ws.name || "this Workspace"}? You lose access until an owner adds you again.`)) return;  // prettier-ignore
    await saveAll();
    if (await remove(data.you)) window.location.assign("/"); // opens another of your Workspaces
  };

  return (
    <main style={{ flex: 1, padding: "40px 32px 64px" }}>
      <div style={{ maxWidth: "760px", margin: "0 auto", display: "flex", flexDirection: "column", gap: "20px" }}>  {/* prettier-ignore */}
        <h1 style={{ margin: 0, fontSize: "32px", fontWeight: 600, letterSpacing: "-0.02em" }}>Members</h1>  {/* prettier-ignore */}
        <p style={{ margin: 0, fontSize: "15px", color: "#4b5563", lineHeight: 1.5 }}>
          Everyone in {ws.name || "this Workspace"}. A viewer reads; an editor also changes the Workspace and runs the agents; an owner also manages members.  {/* prettier-ignore */}
        </p>
        {!data && <p style={{ margin: 0, color: "#6b7280" }}>{view.loading ? "Loading members…" : view.error}</p>}  {/* prettier-ignore */}
        {data && (
          <table style={{ width: "100%", borderCollapse: "collapse", fontSize: "15px" }}>
            <thead>
              <tr style={{ textAlign: "left", color: "#6b7280", fontSize: "13px" }}>
                <th style={{ padding: "8px 0" }}>Email</th>
                <th style={{ padding: "8px 0" }}>Role</th>
                <th style={{ padding: "8px 0" }} aria-label="Actions" />
              </tr>
            </thead>
            <tbody>
              {data.members.map((m) => {
                const you = m.user_id === data.you;
                return (
                  <tr key={m.user_id} style={{ borderTop: "1px solid #e5e7eb" }}>
                    <td style={{ padding: "10px 0" }}>
                      {m.email}
                      {you && <span style={{ color: "#6b7280" }}> (you)</span>}
                    </td>
                    <td style={{ padding: "10px 0" }}>
                      {isOwner ? (
                        <select aria-label={`Role of ${m.email}`} value={m.role} disabled={busy} onChange={(e) => setRole(m.user_id, e.target.value as Role)} style={INPUT}>  {/* prettier-ignore */}
                          {ROLES.map((r) => (
                            <option key={r} value={r}>
                              {r}
                            </option>
                          ))}
                        </select>
                      ) : (
                        m.role
                      )}
                    </td>
                    <td style={{ padding: "10px 0", textAlign: "right" }}>
                      {you ? (
                        <button type="button" disabled={busy} onClick={leave} style={DANGER}>
                          Leave this Workspace
                        </button>
                      ) : (
                        isOwner && (
                          <button type="button" disabled={busy} onClick={() => remove(m.user_id)} aria-label={`Remove ${m.email}`} style={DANGER}>  {/* prettier-ignore */}
                            Remove
                          </button>
                        )
                      )}
                    </td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        )}
        {isOwner && (
          <form onSubmit={add} style={{ display: "flex", flexWrap: "wrap", gap: "8px", alignItems: "flex-end" }}>  {/* prettier-ignore */}
            <label style={{ display: "flex", flexDirection: "column", gap: "6px", flex: 1, minWidth: "220px", fontSize: "14px", color: "#374151" }}>  {/* prettier-ignore */}
              Email of an existing account
              <input type="email" required value={email} onChange={(e) => setEmail(e.target.value)} placeholder="partner@example.org" style={INPUT} />  {/* prettier-ignore */}
            </label>
            <label style={{ display: "flex", flexDirection: "column", gap: "6px", fontSize: "14px", color: "#374151" }}>  {/* prettier-ignore */}
              Role
              <select value={newRole} onChange={(e) => setNewRole(e.target.value as Role)} style={INPUT}>  {/* prettier-ignore */}
                {ROLES.map((r) => (
                  <option key={r} value={r}>
                    {r}
                  </option>
                ))}
              </select>
            </label>
            <button type="submit" disabled={busy} style={BUTTON}>
              Add member
            </button>
          </form>
        )}
        {isOwner && <ShareLinks workspaceId={ws.id} />}
        {data && <PrivacySettings workspaceId={ws.id} name={ws.name || "this Workspace"} isOwner={isOwner} />}  {/* prettier-ignore */}
      </div>
    </main>
  );
}
