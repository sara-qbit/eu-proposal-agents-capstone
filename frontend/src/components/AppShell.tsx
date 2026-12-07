"use client";

// Ticket 07: the app pages need a signed-in user; the Workspace loads only after sign-in (it
// belongs to the user). Signed out, every address shows the original Overview (pictures and
// texts as in Sprint 3) with the sign-in box beside it; the menu appears after sign-in.

import Header from "@/components/Header";
import { ReadOnlyBanner } from "@/components/ReadOnlyArea";
import SignInScreen from "@/components/SignInScreen";
import StatusBar from "@/components/StatusBar";
import OverviewView from "@/views/OverviewView";
import StartupsView from "@/views/StartupsView";
import { usePathname } from "next/navigation";
import { useAuth } from "@/lib/auth";
import { WorkspaceProvider } from "@/lib/workspace";

export default function AppShell({ children }: { children: React.ReactNode }) {
  const { status, error, retry } = useAuth();
  const path = usePathname();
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
      {status === "signed-out" && (
        <div style={{ display: "flex", flexWrap: "wrap", flex: 1, alignItems: "flex-start" }}>
          <main style={{ flex: "999 1 560px", minWidth: 0, padding: "16px 32px 64px" }}>
            {/* ticket 16: the startups overview is readable signed out; the profile needs sign-in */}
            {path.startsWith("/startups") ? <StartupsView signedIn={false} /> : <OverviewView v={{}} />}  {/* prettier-ignore */}
          </main>
          <aside aria-label="Sign in" style={{ flex: "1 1 360px", position: "sticky", top: 0 }}>
            <SignInScreen />
          </aside>
        </div>
      )}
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
