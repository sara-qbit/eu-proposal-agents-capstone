import type { Metadata } from "next";
import AppShell from "@/components/AppShell";
import AutoGrowTextareas from "@/components/AutoGrowTextareas";
import { AuthProvider } from "@/lib/auth";
import { ErrorProvider } from "@/lib/errors";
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
        <AuthProvider>
          <AutoGrowTextareas />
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
            <AppShell>{children}</AppShell>
          </div>
        </AuthProvider>
        </ErrorProvider>
      </body>
    </html>
  );
}
