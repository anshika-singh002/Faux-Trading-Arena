import type { NextConfig } from "next";

const nextConfig: NextConfig = {
  output: "standalone",      // required for Docker multi-stage build
  reactStrictMode: true,
  images: {
    remotePatterns: [
      {
        protocol: "https",
        hostname: "**",
      },
    ],
  },
  // Proxy all /api/v1/* requests to the FastAPI backend.
  // The browser always calls its own host — works on localhost, LAN IP, or any machine.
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
