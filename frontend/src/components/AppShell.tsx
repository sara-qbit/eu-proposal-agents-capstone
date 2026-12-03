"use client";

// Ticket 07: every app page needs a signed-in user. Signed out, the sign-in screen replaces the
// page; the Workspace loads only after sign-in (it belongs to the user).

import Header from "@/components/Header";
import { ReadOnlyBanner } from "@/components/ReadOnlyArea";
import SignInScreen from "@/components/SignInScreen";
import StatusBar from "@/components/StatusBar";
import { useAuth } from "@/lib/auth";
import { WorkspaceProvider } from "@/lib/workspace";

export default function AppShell({ children }: { children: React.ReactNode }) {
  const { status, error, retry } = useAuth();
  if (status === "signed-in") {
    return (
      <WorkspaceProvider>
        <Header signedIn />
        <StatusBar />
        <ReadOnlyBanner />
        {children}
      </WorkspaceProvider>
    );
  }
  return (
    <>
      <Header signedIn={false} />
      {status === "signed-out" && <SignInScreen />}
      {status === "unreachable" && (
        <p role="alert" style={{ margin: 0, padding: "10px 40px", background: "#fef2f2", color: "#b91c1c", fontSize: "14px", borderBottom: "1px solid #fecaca" }}>  {/* prettier-ignore */}
          {error}{" "}
          <button type="button" onClick={retry} style={{ border: "none", background: "none", padding: 0, font: "inherit", color: "#b91c1c", textDecoration: "underline", cursor: "pointer" }}>  {/* prettier-ignore */}
            Retry
          </button>
        </p>
      )}
    </>
  );
}
