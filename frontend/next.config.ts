import type { NextConfig } from "next";

// Teams runs the portal inside an iframe (top-level site is teams.microsoft.com), so framing must be allowed
// from Teams' domains. No X-Frame-Options header is set - ALLOW-FROM is unsupported in Chromium (Teams
// desktop) and would silently block the iframe; framing is controlled exclusively by CSP frame-ancestors.
const FRAME_ANCESTORS = [
  "'self'",
  "https://teams.microsoft.com",
  "https://*.teams.microsoft.com",
  "https://teams.cloud.microsoft",
  "https://*.teams.cloud.microsoft",
].join(" ");

// Enforced Content-Security-Policy for the DEFAULT mode (cannot break Next or the Teams iframe). The nonce based
// script policy lives in src/proxy.ts (report-only by default, enforced when CSP_ENFORCE_SCRIPTS=true). In strict
// mode the proxy sends a policy that includes these same directives, so the two never conflict.
// KEEP IN SYNC with FRAME_ANCESTORS and the directives in src/proxy.ts. The proxy must not set a
// Content-Security-Policy header in default mode (it would hide the nonce from Next), so this one is not there.
const ENFORCED_CSP = [
  `frame-ancestors ${FRAME_ANCESTORS}`,
  "object-src 'self' blob:",
  "base-uri 'self'",
  "form-action 'self' https://login.microsoftonline.com",
].join("; ") + ";";

const nextConfig: NextConfig = {
  output: "standalone",
  // Do not announce "X-Powered-By: Next.js" (one less hint for scanners).
  poweredByHeader: false,
  reactStrictMode: true,
  devIndicators: false,
  images: {
    unoptimized: true,
  },
  experimental: {
    optimizePackageImports: ["@/"],
    // The /api/* rewrite below buffers request bodies; the default 10 MB cap
    // cut multipart uploads short ("Request body exceeded 10MB"). Files over
    // 20 MB no longer come through here at all — they go browser ->
    // SharePoint directly (src/lib/largeUpload.ts) — so this only has to fit
    // a batch of ordinary attachments.
    proxyClientMaxBodySize: "200mb",
    // Slow uploads over the proxy were being cut off mid-request (~100 s).
    proxyTimeout: 10 * 60 * 1000,
  },
  // Dev only: how long `next dev` keeps a compiled page before discarding it.
  // 25 s / 5 pages made every page recompile (~60 s) after a short pause.
  onDemandEntries: {
    maxInactiveAge: 60 * 60 * 1000,
    pagesBufferLength: 100,
  },
  // In production both apps run in the same container — the backend binds
  // only to 127.0.0.1:8000 (not exposed externally) and this server-side
  // rewrite forwards same-origin /api/* calls to it, so the browser only
  // ever talks to one origin (no CORS, no separate backend domain/build-arg
  // needed). In local dev this is a no-op unless the frontend code makes a
  // relative /api/* request instead of using NEXT_PUBLIC_API_URL directly.
  async rewrites() {
    return [
      { source: "/api/:path*", destination: "http://127.0.0.1:8000/api/:path*" },
      // eSSL biometric machines (ADMS push) - a new machine waits for HR approval.
      { source: "/iclock/:path*", destination: "http://127.0.0.1:8000/iclock/:path*" },
    ];
  },
  async headers() {
    return [
      {
        source: "/:path*",
        headers: [
          // Page URLs carry record ids (?id=124): other sites only ever see our origin.
          { key: "Referrer-Policy", value: "strict-origin-when-cross-origin" },
          { key: "X-Content-Type-Options", value: "nosniff" },
          { key: "Content-Security-Policy", value: ENFORCED_CSP },
          { key: "Strict-Transport-Security", value: "max-age=31536000; includeSubDomains" },
          // Camera (live photo capture) and location (phone Check in / Check out); same value as src/proxy.ts.
          { key: "Permissions-Policy", value: "camera=(self), microphone=(), geolocation=(self), payment=(), usb=()" },
        ],
      },
    ];
  },
};

export default nextConfig;
