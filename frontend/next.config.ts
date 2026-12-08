import type { NextConfig } from "next";

// Ticket 07: the browser calls the backend through this proxy (`/api/*`), so the session cookie
// is first-party (httpOnly, SameSite=Lax) and never crosses origins. BACKEND_URL is read on the
// server only; the browser never learns the backend's address.
const BACKEND_URL = process.env.BACKEND_URL || "http://127.0.0.1:8000";

const nextConfig: NextConfig = {
  // Ticket 25: the Docker image runs the self-contained server (`node server.js`); set only by
  // frontend/Dockerfile, so `npm run dev` and `npm start` stay as they were.
  output: process.env.NEXT_OUTPUT === "standalone" ? "standalone" : undefined,
  // Ticket 17: Find matches (and Search on a cold cache) can take over a minute; the proxy's
  // default of 30 s cut it off and the page showed "backend not reachable" for a run that worked.
  experimental: { proxyTimeout: 180_000 },
  async rewrites() {
    return [{ source: "/api/:path*", destination: `${BACKEND_URL}/api/:path*` }];
  },
};

export default nextConfig;
