"use client";

// Ticket 07: sign in or create an account, in the app's design (the Overview's writing robot).
// Shown on every app page while signed out. An old `?ws=` link lands here with its own notice;
// so does a share link (ticket 09), which joins its Workspace once the user is signed in.

import { useEffect, useState } from "react";
import { api, JOIN_PATH } from "@/lib/api";
import { useAuth } from "@/lib/auth";
import { describeError } from "@/lib/errors";

const INPUT = { border: "1px solid #d1d5db", borderRadius: "10px", padding: "10px 12px", font: "inherit", fontSize: "15px", color: "#111827", background: "#ffffff" } as const;  // prettier-ignore
const LABEL = { display: "flex", flexDirection: "column", gap: "6px", fontSize: "14px", fontWeight: 600, color: "#374151" } as const;  // prettier-ignore
const LINK = { border: "none", background: "none", padding: 0, font: "inherit", color: "#0b56cc", textDecoration: "underline", cursor: "pointer" } as const;  // prettier-ignore

const ROBOT = (
  <svg width="80" height="60" viewBox="0 0 80 60" aria-hidden="true" style={{ flex: "none" }}>
    <rect x="48" y="46" width="28" height="13" rx="2" fill="#ffffff" stroke="#d1d5db" strokeWidth="1.2" />
    <path className="wb-ink1" d="M53 50.5 H72" stroke="#0b62e8" strokeWidth="1.4" strokeLinecap="round" fill="none" />
    <path className="wb-ink2" d="M53 54.5 H67" stroke="#0b62e8" strokeWidth="1.4" strokeLinecap="round" fill="none" />
    <g className="wb-bot">
      <line x1="26" y1="6" x2="26" y2="12" stroke="#111827" strokeWidth="2" strokeLinecap="round" />
      <circle cx="26" cy="4.5" r="2.5" fill="#0b62e8" />
      <rect x="12" y="12" width="28" height="22" rx="7" fill="#111827" />
      <path d="M17 22 Q19.5 18.5 22 22" stroke="#ffffff" strokeWidth="2" fill="none" strokeLinecap="round" />
      <path d="M30 22 Q32.5 18.5 35 22" stroke="#ffffff" strokeWidth="2" fill="none" strokeLinecap="round" />
      <path className="wb-laugh" d="M19.5 26.5 Q26 34 32.5 26.5 Z" fill="#ffffff" />
      <rect x="16" y="35" width="20" height="16" rx="5" fill="#111827" />
      <line x1="16" y1="40" x2="10" y2="47" stroke="#111827" strokeWidth="3" strokeLinecap="round" />
      <g className="wb-arm">
        <line x1="36" y1="40" x2="47" y2="45" stroke="#111827" strokeWidth="3" strokeLinecap="round" />
        <line x1="45" y1="38" x2="51" y2="50" stroke="#f59e0b" strokeWidth="3" strokeLinecap="round" />
        <line x1="51" y1="50" x2="52.2" y2="52.5" stroke="#111827" strokeWidth="2" strokeLinecap="round" />
        <circle cx="47" cy="45" r="2.6" fill="#111827" />
      </g>
    </g>
  </svg>
);

export default function SignInScreen() {
  const { signIn, register } = useAuth();
  const [mode, setMode] = useState<"sign-in" | "register">("sign-in");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [invite, setInvite] = useState("");
  const [inviteRequired, setInviteRequired] = useState(false);
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const [oldLink, setOldLink] = useState(false);
  const [shareLink, setShareLink] = useState(false);

  useEffect(() => {
    setOldLink(new URLSearchParams(window.location.search).has("ws"));
    setShareLink(window.location.pathname === JOIN_PATH);
    api<{ invite_required: boolean }>("/api/auth/config")
      .then((c) => setInviteRequired(c.invite_required))
      .catch(() => setInviteRequired(true)); // unknown: show the field; the backend decides
  }, []);

  const registering = mode === "register";
  const submit = async (e: React.FormEvent) => {
    e.preventDefault();
    setBusy(true);
    setError("");
    try {
      if (registering) await register(email, password, invite);
      else await signIn(email, password);
    } catch (err) {
      setError(describeError(err).message);
      setBusy(false);
    }
  };
  const switchTo = (m: typeof mode) => {
    setMode(m);
    setError("");
  };

  return (
    <section style={{ padding: "40px 32px 64px" }}>
      <div style={{ maxWidth: "420px", margin: "0 auto" }}>
        {oldLink && (
          <p role="status" style={{ margin: "0 0 20px", padding: "12px 14px", borderRadius: "12px", background: "#fffbeb", border: "1px solid #fde68a", color: "#92400e", fontSize: "14px", lineHeight: 1.5 }}>  {/* prettier-ignore */}
            Workspace links no longer open a Workspace. Please sign in. The owner can add you as a
            member.
          </p>
        )}
        {shareLink && (
          <p role="status" style={{ margin: "0 0 20px", padding: "12px 14px", borderRadius: "12px", background: "#eff6ff", border: "1px solid #c7d2fe", color: "#1e3a8a", fontSize: "14px", lineHeight: 1.5 }}>  {/* prettier-ignore */}
            You were invited to a shared Workspace. Sign in, or create an account, to join it.
          </p>
        )}
        <h1 style={{ margin: 0, fontSize: "32px", fontWeight: 600, letterSpacing: "-0.02em", display: "flex", alignItems: "center", gap: "14px" }}>  {/* prettier-ignore */}
          {ROBOT}
          {registering ? "Create an account" : "Sign in"}
        </h1>
        {!registering && (
          <p style={{ margin: "8px 0 0", color: "#4b5563" }}>Sign in to open your Workspaces.</p>
        )}
        <form onSubmit={submit} style={{ marginTop: "24px", display: "flex", flexDirection: "column", gap: "16px" }}>  {/* prettier-ignore */}
          <label style={LABEL}>
            Email
            <input type="email" autoComplete="email" required value={email} onChange={(e) => setEmail(e.target.value)} style={INPUT} />  {/* prettier-ignore */}
          </label>
          <label style={LABEL}>
            {registering ? "Password (at least 12 characters)" : "Password"}
            <input type="password" autoComplete={registering ? "new-password" : "current-password"} required minLength={registering ? 12 : undefined} value={password} onChange={(e) => setPassword(e.target.value)} style={INPUT} />  {/* prettier-ignore */}
          </label>
          {registering && inviteRequired && (
            <label style={LABEL}>
              Invite code
              <input type="text" autoComplete="off" required value={invite} onChange={(e) => setInvite(e.target.value)} style={INPUT} />  {/* prettier-ignore */}
              <span style={{ fontWeight: 400, fontSize: "13px", color: "#6b7280" }}>
                {shareLink
                  ? "Ask the Workspace owner who sent you this link for the invite code."
                  : "Ask the demo operator for the invite code."}
              </span>
            </label>
          )}
          {error && (
            <p role="alert" style={{ margin: 0, color: "#b91c1c", fontSize: "14px" }}>
              {error}
            </p>
          )}
          <button type="submit" disabled={busy} style={{ minHeight: "48px", borderRadius: "14px", border: "none", background: "#0b62e8", font: "inherit", fontSize: "16px", fontWeight: 700, color: "#ffffff", cursor: busy ? "wait" : "pointer", opacity: busy ? 0.7 : 1 }}>  {/* prettier-ignore */}
            {registering ? "Create account" : "Sign in"}
          </button>
        </form>
        <p style={{ marginTop: "20px", fontSize: "14px", color: "#4b5563" }}>
          {registering ? (
            <>
              Already have an account?{" "}
              <button type="button" onClick={() => switchTo("sign-in")} style={LINK}>
                Sign in
              </button>
            </>
          ) : (
            <>
              No account yet?{" "}
              <button type="button" onClick={() => switchTo("register")} style={LINK}>
                Create one
              </button>
            </>
          )}
        </p>
      </div>
    </section>
  );
}
