import type { NextConfig } from "next";

// Pages are rendered per request so the proxy can attach a fresh CSP nonce (see src/proxy.ts).
// The authenticated app is client-driven (data comes from the FastAPI backend), so static
// prerendering / cache components bring little benefit here; they are deliberately off.
const nextConfig: NextConfig = {
  allowedDevOrigins: ["192.168.29.32"],
  poweredByHeader: false,
  reactStrictMode: true,
  turbopack: {
    rules: {
      "*.css": { loaders: ["@tailwindcss/turbopack"], as: "*.css" },
    },
  },
  async headers() {
    return [
      {
        source: "/:path*",
        headers: [
          { key: "X-Content-Type-Options", value: "nosniff" },
          { key: "Referrer-Policy", value: "strict-origin-when-cross-origin" },
          { key: "X-Frame-Options", value: "DENY" },
          { key: "Permissions-Policy", value: "camera=(), microphone=(), geolocation=(), interest-cohort=()" },
          { key: "Strict-Transport-Security", value: "max-age=63072000; includeSubDomains; preload" },
        ],
      },
    ];
  },
};

export default nextConfig;
