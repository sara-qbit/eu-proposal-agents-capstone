import type { NextConfig } from "next";

// Ticket 07: the browser calls the backend through this proxy (`/api/*`), so the session cookie
// is first-party (httpOnly, SameSite=Lax) and never crosses origins. BACKEND_URL is read on the
// server only; the browser never learns the backend's address.
const BACKEND_URL = process.env.BACKEND_URL || "http://127.0.0.1:8000";

const nextConfig: NextConfig = {
  async rewrites() {
    return [{ source: "/api/:path*", destination: `${BACKEND_URL}/api/:path*` }];
  },
};

export default nextConfig;
