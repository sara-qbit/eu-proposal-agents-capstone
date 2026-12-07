import type { NextConfig } from "next";

// Ticket 07: the browser calls the backend through this proxy (`/api/*`), so the session cookie
// is first-party (httpOnly, SameSite=Lax) and never crosses origins. BACKEND_URL is read on the
// server only; the browser never learns the backend's address.
const BACKEND_URL = process.env.BACKEND_URL || "http://127.0.0.1:8000";

const nextConfig: NextConfig = {
  // Ticket 17: Find matches (and Search on a cold cache) can take over a minute; the proxy's
  // default of 30 s cut it off and the page showed "backend not reachable" for a run that worked.
  experimental: { proxyTimeout: 180_000 },
  async rewrites() {
    return [{ source: "/api/:path*", destination: `${BACKEND_URL}/api/:path*` }];
  },
};

export default nextConfig;
