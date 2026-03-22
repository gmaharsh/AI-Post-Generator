import type { NextConfig } from "next";

const nextConfig: NextConfig = {
  // Allow local network devices (e.g. phone, tablet) to access dev server
  allowedDevOrigins: ["10.0.0.42", "192.168.*", "localhost"],
};

export default nextConfig;
