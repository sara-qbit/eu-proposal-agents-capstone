"use client";

// Ticket 10: privacy. Every member sees whether the Workspace's agent runs are traced in
// LangSmith; only an owner changes it (off by default) or deletes the Workspace with all its data.

import { useState } from "react";
import { api, type Privacy } from "@/lib/api";
import { ERROR_KEYS } from "@/lib/errorKeys";
import { useReportedLoad, useReportedStep } from "@/lib/useReportedLoad";
import { forgetWorkspaceLocally } from "@/lib/workspace";

const DANGER = {
  minHeight: "40px",
  padding: "0 14px",
  borderRadius: "10px",
  border: "1px solid #b91c1c",
  background: "#ffffff",
  font: "inherit",
  fontSize: "14px",
  fontWeight: 600,
  color: "#b91c1c",
  cursor: "pointer",
} as const;
const NOTE = {
  margin: 0,
  fontSize: "14px",
  color: "#4b5563",
  lineHeight: 1.5,
} as const;
const H2 = { margin: 0, fontSize: "20px", fontWeight: 600 } as const;
const SECTION = {
  display: "flex",
  flexDirection: "column",
  gap: "10px",
} as const;

type Props = { workspaceId: string; name: string; isOwner: boolean };

export default function PrivacySettings({ workspaceId, name, isOwner }: Props) {
  const attempt = useReportedStep();
  const [busy, setBusy] = useState(false);
  const path = `/api/workspaces/${workspaceId}/privacy`;
  const privacy = useReportedLoad<Privacy>(
    ERROR_KEYS.privacy,
    "The privacy settings could not be loaded",
    () => api<Privacy>(path),
    [path],
  );

  const setShared = async (share_traces: boolean) => {
    setBusy(true);
    const body = JSON.stringify({ share_traces });
    const result = await attempt(
      ERROR_KEYS.privacyEdit,
      "The tracing setting could not be changed",
      () => api<Privacy>(path, { method: "PUT", body }),
    );
    if (result) privacy.setData(result);
    setBusy(false);
  };

  const remove = async () => {
    const question =
      `Delete ${name} and all its data? Members, share links, agent results, memories, ` +
      "chats and drafts are deleted for everyone. This cannot be undone.";
    if (!window.confirm(question)) return;
    setBusy(true);
    const done = await attempt(
      ERROR_KEYS.deleteWorkspace,
      "The Workspace could not be deleted",
      () =>
        api<{ ok: boolean }>(`/api/workspaces/${workspaceId}`, {
          method: "DELETE",
        }),
    );
    if (done) {
      forgetWorkspaceLocally(workspaceId);
      window.location.assign("/"); // opens another of your Workspaces
      return;
    }
    setBusy(false);
  };

  const data = privacy.data;
  return (
    <>
      <section style={SECTION}>
        <h2 style={H2}>Privacy</h2>
        <label
          style={{
            display: "flex",
            alignItems: "center",
            gap: "10px",
            fontSize: "15px",
            fontWeight: 600,
          }}
        >
          <input
            type="checkbox"
            checked={!!data?.share_traces}
            disabled={!isOwner || !data || busy}
            onChange={(e) => setShared(e.target.checked)}
          />
          Share traces with LangSmith
        </label>
        {!data && (
          <p style={NOTE}>
            {privacy.loading ? "Loading the privacy settings…" : privacy.error}
          </p>
        )}
        <p style={NOTE}>
          Off by default. When on, each agent run is traced so problems can be
          diagnosed: the model, tokens, cost, time and the tools used. Proposal
          texts, the idea, consortium and partner data and budget figures are
          replaced with “[redacted]” before anything is sent.
          {!isOwner && " Only an owner can change this."}
        </p>
        {data && !data.tracing_available && (
          <p style={NOTE}>
            LangSmith is not set up on this server, so no trace is sent either
            way.
          </p>
        )}
      </section>
      {isOwner && (
        <section style={{ ...SECTION, alignItems: "flex-start" }}>
          <h2 style={H2}>Delete this Workspace</h2>
          <p style={NOTE}>
            Deletes {name} and all its data for every member: members, share
            links, agent results, memories, chats, drafts and its documents in
            the knowledge base.
          </p>
          <button type="button" disabled={busy} onClick={remove} style={DANGER}>
            Delete this Workspace
          </button>
        </section>
      )}
    </>
  );
}
