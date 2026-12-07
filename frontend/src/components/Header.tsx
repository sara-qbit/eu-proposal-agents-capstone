"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import { LOGO_SVG } from "./logo";
import UsageBadge from "./UsageBadge";
import AccountBar from "./AccountBar";
import WorkspaceMenu from "./WorkspaceMenu";

const MENU = [
  { href: "/", label: "Overview" },
  { href: "/search", label: "Search Horizon Projects" },
  { href: "/eligibility", label: "Eligibility Criteria" },
  { href: "/planning", label: "Planning & Preparation" },
  { href: "/pager", label: "Pager-Proposal" },
  { href: "/four-page", label: "Four Page Proposal" },
  { href: "/startups", label: "EU Funding for Startups" },
];

const ACTIVE = {
  color: "#111827",
  fontWeight: 600,
  textDecoration: "none",
  padding: "8px 0 11px",
  borderBottom: "1.5px solid #111827",
} as const;
const IDLE = { color: "#374151", textDecoration: "none", padding: "8px 0 12px" } as const;

/** `signedIn`: show the menu, the usage, the Workspace menu and the account. Signed out, the
 *  Overview and the sign-in box are the only page. The logo is the same either way. */
export default function Header({ signedIn }: { signedIn: boolean }) {
  const path = usePathname();
  return (
    <header style={{ borderBottom: "1px solid #e5e7eb", display: "flex", flexDirection: "column" }}>
      <div
        style={{
          display: "flex",
          flexWrap: "wrap",
          alignItems: "center",
          gap: "16px",
          padding: "12px 40px",
        }}
      >
        <Link
          href="/"
          style={{
            display: "flex",
            alignItems: "center",
            gap: "8px",
            textDecoration: "none",
            color: "#111827",
          }}
        >
          <span style={{ display: "flex" }} dangerouslySetInnerHTML={{ __html: LOGO_SVG }} />
          <span style={{ fontSize: "21px", fontWeight: 600, letterSpacing: "-0.02em" }}>
            EU Proposal Funding Agents Supporters
          </span>
        </Link>
        <span style={{ marginLeft: "auto", display: "inline-flex", flexWrap: "wrap", alignItems: "center", gap: "10px" }}>  {/* prettier-ignore */}
          {signedIn && (
            <>
              <UsageBadge />
              <WorkspaceMenu />
              <AccountBar />
            </>
          )}
        </span>
      </div>
      {signedIn && (
      <nav
        aria-label="Main"
        style={{ display: "flex", flexWrap: "wrap", gap: "8px 24px", padding: "0 40px", fontSize: "15px" }}
      >
        {MENU.map((m) => {
          const active = m.href === "/" ? path === "/" : path.startsWith(m.href);
          return (
            <Link
              key={m.href}
              href={m.href}
              aria-current={active ? "page" : undefined}
              style={active ? ACTIVE : IDLE}
            >
              {m.label}
            </Link>
          );
        })}
      </nav>
      )}
    </header>
  );
}
