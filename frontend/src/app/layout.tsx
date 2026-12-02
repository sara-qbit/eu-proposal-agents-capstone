import type { Metadata } from "next";
import Header from "@/components/Header";
import StatusBar from "@/components/StatusBar";
import { ErrorProvider } from "@/lib/errors";
import { WorkspaceProvider } from "@/lib/workspace";
import "./globals.css";

export const metadata: Metadata = {
  title: "EU Proposal Funding Agents Supporters",
  description:
    "AI agents that find EU funding calls, check eligibility and help write Pager and Four Page proposals.",
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en">
      <body>
        <ErrorProvider>
        <WorkspaceProvider>
          <div
            style={{
              fontFamily: "Inter, system-ui, -apple-system, Segoe UI, sans-serif",
              color: "#111827",
              background: "#ffffff",
              minHeight: "100vh",
              display: "flex",
              flexDirection: "column",
            }}
          >
            <Header />
            <StatusBar />
            {children}
          </div>
        </WorkspaceProvider>
        </ErrorProvider>
      </body>
    </html>
  );
}
