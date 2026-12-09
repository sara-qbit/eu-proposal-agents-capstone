"use client";

// Ticket 09: an owner invites people with a share link: one role (viewer or editor) in this
// Workspace, until it expires (the lengths the backend offers, C34) or is revoked. The link is shown once, right
// after it is made; the backend keeps only a hash of it. The token travels after `#`, so it
// never reaches a server log or a Referer header.

import { useEffect, useState } from "react";
import { api, JOIN_PATH, type CreatedShareLink, type ShareLink, type ShareOptions } from "@/lib/api";
import { ERROR_KEYS } from "@/lib/errorKeys";
import { useErrors } from "@/lib/errors";
import { useReportedLoad, useReportedStep } from "@/lib/useReportedLoad";

const INPUT = { height: "40px", border: "1px solid #d1d5db", borderRadius: "10px", padding: "0 10px", font: "inherit", fontSize: "14px", color: "#111827" } as const;  // prettier-ignore
const BUTTON = { minHeight: "40px", padding: "0 14px", borderRadius: "10px", border: "1px solid #0b62e8", background: "#ffffff", font: "inherit", fontSize: "14px", fontWeight: 600, color: "#0b56cc", cursor: "pointer" } as const;  // prettier-ignore
const DANGER = { ...BUTTON, border: "1px solid #fecaca", color: "#b91c1c" } as const;
const LABEL = { display: "flex", flexDirection: "column", gap: "6px", fontSize: "14px", color: "#374151" } as const;  // prettier-ignore

const date = (iso: string) =>
  new Date(iso).toLocaleString(undefined, { day: "numeric", month: "short", year: "numeric", hour: "2-digit", minute: "2-digit" });  // prettier-ignore

/** Whether a link still works, and how to say so. */
function status(link: ShareLink): { active: boolean; label: string } {
  if (link.revoked) return { active: false, label: "revoked" };
  if (new Date(link.expires_at) <= new Date()) return { active: false, label: "expired" };
  return { active: true, label: `active until ${date(link.expires_at)}` };
}

export default function ShareLinks({ workspaceId }: { workspaceId: string }) {
  const attempt = useReportedStep();
  const { report, dismiss } = useErrors();
  const [role, setRole] = useState<ShareLink["role"]>("viewer");
  const [picked, setPicked] = useState<number | null>(null); // null: the backend's default
  const offered = useReportedLoad<ShareOptions>(
    ERROR_KEYS.shareOptions,
    "The share link lengths could not be loaded",
    () => api<ShareOptions>("/api/share-links/options"),
    [],
  ).data;
  const days = picked ?? offered?.default ?? null;
  const [created, setCreated] = useState<{ url: string; role: string } | null>(null);
  const [copied, setCopied] = useState(false);
  const [busy, setBusy] = useState(false);
  // C33 (ticket 26): a guest without an account also needs the invite code to register
  const [inviteRequired, setInviteRequired] = useState(false);
  useEffect(() => {
    api<{ invite_required: boolean }>("/api/auth/config")
      .then((c) => setInviteRequired(c.invite_required))
      .catch(() => setInviteRequired(false)); // only a reminder: no error to show
  }, []);

  const path = `/api/workspaces/${workspaceId}/share-links`;
  const links = useReportedLoad<ShareLink[]>(
    ERROR_KEYS.shareLinks,
    "The share links could not be loaded",
    () => api<ShareLink[]>(path),
    [path],
  );

  const create = async (e: React.FormEvent) => {
    e.preventDefault();
    setBusy(true);
    try {
      const body = JSON.stringify({ role, days });
      const link = await api<CreatedShareLink>(path, { method: "POST", body });
      dismiss(ERROR_KEYS.shareLinksEdit);
      setCreated({ url: `${window.location.origin}${JOIN_PATH}#${link.token}`, role: link.role });
      setCopied(false);
      const { token: _shownOnce, ...listed } = link; // eslint-disable-line @typescript-eslint/no-unused-vars
      links.setData([listed, ...(links.data || [])]);
    } catch (err) {
      // no Retry: a retried link would be made where nobody sees it; the button makes a new one
      report(ERROR_KEYS.shareLinksEdit, "The share link could not be created", err);
    } finally {
      setBusy(false);
    }
  };
  const revoke = async (id: string) => {
    setBusy(true);
    const list = await attempt(ERROR_KEYS.shareLinksEdit, "The share link could not be revoked", () =>
      api<ShareLink[]>(`${path}/${id}`, { method: "DELETE" }),
    );
    if (list) links.setData(list);
    setBusy(false);
  };
  const copy = async () => {
    if (!created) return;
    const ok = await attempt(ERROR_KEYS.shareLinksEdit, "The link could not be copied; select it and copy it by hand", () =>
      navigator.clipboard.writeText(created.url).then(() => true),
    );
    setCopied(ok === true);
  };

  return (
    <section style={{ display: "flex", flexDirection: "column", gap: "12px", paddingTop: "12px", borderTop: "1px solid #e5e7eb" }}>  {/* prettier-ignore */}
      <h2 style={{ margin: 0, fontSize: "20px", fontWeight: 600 }}>Share links</h2>
      <p style={{ margin: 0, fontSize: "15px", color: "#4b5563", lineHeight: 1.5 }}>
        Invite partners with a link, also before they have an account. Whoever opens it while signed in joins with its role until it expires or you revoke it. Anyone holding the link can use it, so send it only to the people you mean.  {/* prettier-ignore */}
      </p>
      {inviteRequired && (
        <p style={{ margin: 0, fontSize: "15px", color: "#4b5563", lineHeight: 1.5 }}>
          Creating an account on this site needs an invite code: send it together with the link to partners who have no account yet.  {/* prettier-ignore */}
        </p>
      )}
      <form onSubmit={create} style={{ display: "flex", flexWrap: "wrap", gap: "8px", alignItems: "flex-end" }}>  {/* prettier-ignore */}
        <label style={LABEL}>
          Role
          <select aria-label="Share link role" value={role} onChange={(e) => setRole(e.target.value as ShareLink["role"])} style={INPUT}>  {/* prettier-ignore */}
            <option value="viewer">viewer</option>
            <option value="editor">editor</option>
          </select>
        </label>
        <label style={LABEL}>
          Expires after
          <select aria-label="Share link expiry" value={days ?? ""} onChange={(e) => setPicked(Number(e.target.value))} style={INPUT}>  {/* prettier-ignore */}
            {(offered?.days ?? []).map((d) => (
              <option key={d} value={d}>
                {d === 1 ? "1 day" : `${d} days`}
              </option>
            ))}
          </select>
        </label>
        <button type="submit" disabled={busy || days === null} style={BUTTON}>
          Create share link
        </button>
      </form>
      {created && (
        <div role="status" style={{ display: "flex", flexDirection: "column", gap: "8px", padding: "12px", borderRadius: "12px", background: "#eff6ff", border: "1px solid #c7d2fe" }}>  {/* prettier-ignore */}
          <span style={{ fontSize: "14px", color: "#1e3a8a" }}>
            New {created.role} link. Copy it now: it is shown only once.
          </span>
          <div style={{ display: "flex", gap: "8px" }}>
            <input aria-label="New share link" readOnly value={created.url} onFocus={(e) => e.target.select()} style={{ ...INPUT, flex: 1, minWidth: 0 }} />  {/* prettier-ignore */}
            <button type="button" onClick={copy} style={BUTTON}>
              {copied ? "Copied" : "Copy link"}
            </button>
          </div>
        </div>
      )}
      {!links.data && <p style={{ margin: 0, color: "#6b7280" }}>{links.loading ? "Loading share links…" : links.error}</p>}  {/* prettier-ignore */}
      {links.data && !links.data.length && <p style={{ margin: 0, color: "#6b7280" }}>No share links yet.</p>}  {/* prettier-ignore */}
      {links.data && links.data.length > 0 && (
        <table style={{ width: "100%", borderCollapse: "collapse", fontSize: "15px" }}>
          <thead>
            <tr style={{ textAlign: "left", color: "#6b7280", fontSize: "13px" }}>
              <th style={{ padding: "8px 0" }}>Role</th>
              <th style={{ padding: "8px 0" }}>Status</th>
              <th style={{ padding: "8px 0" }}>Created</th>
              <th style={{ padding: "8px 0" }} aria-label="Actions" />
            </tr>
          </thead>
          <tbody>
            {links.data.map((link) => {
              const s = status(link);
              return (
                <tr key={link.id} aria-label={`${link.role} link, ${s.label}`} style={{ borderTop: "1px solid #e5e7eb" }}>  {/* prettier-ignore */}
                  <td style={{ padding: "10px 0" }}>{link.role}</td>
                  <td style={{ padding: "10px 0", color: s.active ? "#047857" : "#6b7280" }}>{s.label}</td>  {/* prettier-ignore */}
                  <td style={{ padding: "10px 0", color: "#6b7280", fontSize: "14px" }}>
                    {date(link.created_at)}
                    {link.created_by && ` by ${link.created_by}`}
                  </td>
                  <td style={{ padding: "10px 0", textAlign: "right" }}>
                    {s.active && (
                      <button type="button" disabled={busy} onClick={() => revoke(link.id)} aria-label={`Revoke ${link.role} link`} style={DANGER}>  {/* prettier-ignore */}
                        Revoke
                      </button>
                    )}
                  </td>
                </tr>
              );
            })}
          </tbody>
        </table>
      )}
    </section>
  );
}
