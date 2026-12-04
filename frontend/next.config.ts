import type { NextConfig } from "next";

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
  // backend receives paths without a trailing slash — that's why redirect_slashes=False
  // is set in main.py so FastAPI serves both /portfolio and /portfolio/ identically.
  async rewrites() {
    return [
      {
        source: "/api/v1/:path*",
        destination: "http://localhost:8000/api/v1/:path*",
      },
    ];
  },
};

export default nextConfig;
