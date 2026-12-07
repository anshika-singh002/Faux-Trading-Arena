import type { NextConfig } from "next";

// Where /api/v1 is forwarded. Read at build time; Docker sets it to the backend service.
const apiProxyUrl = process.env.API_PROXY_URL || "http://localhost:8000";

const nextConfig: NextConfig = {
  output: "standalone",      // required for Docker multi-stage build
  reactStrictMode: true,
  // Allow access from any LAN IP in development (e.g. 172.x.x.x, 192.168.x.x)
  allowedDevOrigins: ["172.25.225.37", "172.25.235.109"],
  images: {
    remotePatterns: [
      {
        protocol: "https",
        hostname: "**",
      },
    ],
  },
  // Proxy /api/v1/* to the FastAPI backend.
  // Next.js normalises away trailing slashes before the rewrite runs, so the
  // backend declares its collection routes both with and without the slash.
  async rewrites() {
    return [
      {
        source: "/api/v1/:path*",
        destination: `${apiProxyUrl}/api/v1/:path*`,
      },
    ];
  },
};

export default nextConfig;
