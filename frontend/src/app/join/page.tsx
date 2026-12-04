"use client";

// Ticket 09: opening a share link (`/join#<token>`) while signed in joins its Workspace with the
// link's role, then opens it. Signed out, the sign-in screen shows first and the link waits in
// the address. The token travels after `#`, so it never reaches a server log or a Referer header;
// it leaves the address bar as soon as it is read. No Workspace is open on this page, so there
// are no edits to save first.

import Link from "next/link";
import { useCallback, useEffect, useRef, useState } from "react";
import { api, type Joined } from "@/lib/api";
import { describeError } from "@/lib/errors";

const BUTTON = { minHeight: "40px", padding: "0 14px", borderRadius: "10px", border: "1px solid #0b62e8", background: "#ffffff", font: "inherit", fontSize: "14px", fontWeight: 600, color: "#0b56cc", cursor: "pointer" } as const;  // prettier-ignore

export default function JoinPage() {
  const token = useRef<string | null>(null);
  const [error, setError] = useState<{ message: string; canRetry: boolean } | null>(null);

  const join = useCallback(async () => {
    setError(null);
    if (!token.current) {
      setError({ message: "This page opens a share link. Ask a Workspace owner to send you one.", canRetry: false });  // prettier-ignore
      return;
    }
    try {
      const body = JSON.stringify({ token: token.current });
      const joined = await api<Joined>("/api/share-links/join", { method: "POST", body });
      await api(`/api/workspaces/${joined.workspace_id}`); // marks it as the latest opened
      window.location.assign("/"); // which opens it
    } catch (e) {
      const err = describeError(e);
      setError({ message: err.message, canRetry: err.code !== "forbidden" });
    }
  }, []);

  useEffect(() => {
    // read once (the effect runs twice in development); then drop the token from the address
    token.current ??= window.location.hash.slice(1); // URL-safe characters: nothing to decode
    if (window.location.hash) window.history.replaceState(null, "", window.location.pathname);
    join();
  }, [join]);

  return (
    <main style={{ flex: 1, padding: "40px 32px 64px" }}>
      <div style={{ maxWidth: "560px", margin: "0 auto", display: "flex", flexDirection: "column", gap: "16px" }}>  {/* prettier-ignore */}
        <h1 style={{ margin: 0, fontSize: "32px", fontWeight: 600, letterSpacing: "-0.02em" }}>Join a shared Workspace</h1>  {/* prettier-ignore */}
        {!error && <p style={{ margin: 0, color: "#4b5563" }}>Joining…</p>}
        {error && (
          <>
            <p role="alert" style={{ margin: 0, padding: "12px 14px", borderRadius: "12px", background: "#fef2f2", border: "1px solid #fecaca", color: "#b91c1c", fontSize: "15px", lineHeight: 1.5 }}>  {/* prettier-ignore */}
              {error.message}
            </p>
            <div style={{ display: "flex", gap: "8px" }}>
              {error.canRetry && (
                <button type="button" onClick={join} style={BUTTON}>
                  Retry
                </button>
              )}
              <Link href="/" style={{ ...BUTTON, display: "inline-flex", alignItems: "center", textDecoration: "none" }}>  {/* prettier-ignore */}
                Open my Workspaces
              </Link>
            </div>
          </>
        )}
      </div>
    </main>
  );
}
