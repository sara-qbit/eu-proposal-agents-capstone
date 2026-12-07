import StartupsView from "@/views/StartupsView";

// Ticket 16: EU Funding for Startups (signed in; signed out, AppShell shows the same overview).
export default function StartupsPage() {
  return (
    <main style={{ flex: 1, minWidth: 0, padding: "24px 32px 64px" }}>
      <StartupsView signedIn />
    </main>
  );
}
