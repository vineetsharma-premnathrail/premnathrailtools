import type { NextConfig } from "next";

// Teams runs the portal inside an iframe (top-level site is teams.microsoft.com),
// so the frontend must explicitly allow framing from Teams' domains. No
// X-Frame-Options header is set — ALLOW-FROM is unsupported in Chromium
// (Teams desktop) and would silently block the iframe; framing is controlled
// exclusively by CSP frame-ancestors.
const FRAME_ANCESTORS = [
  "'self'",
  "https://teams.microsoft.com",
  "https://*.teams.microsoft.com",
  "https://teams.cloud.microsoft",
  "https://*.teams.cloud.microsoft",
].join(" ");

// ENFORCED now (low risk, cannot break Next or the Teams iframe):
//   object-src 'self' blob: - <object>/<embed> only for our own files (PDF previews use blob: URLs)
//   base-uri 'self'    - an injected <base> tag cannot re-point relative URLs
//   form-action        - forms may post only to the portal or the Microsoft sign-in page
//   frame-ancestors    - unchanged: the portal and Teams may frame it
const ENFORCED_CSP = [
  `frame-ancestors ${FRAME_ANCESTORS}`,
  "object-src 'self' blob:",
  "base-uri 'self'",
  "form-action 'self' https://login.microsoftonline.com",
].join("; ") + ";";

// REPORT-ONLY (nothing is blocked; violations show in the browser console): the policy we want to enforce
// later. script-src still has 'unsafe-inline' because Next.js inlines its bootstrap scripts.
// NEXT STEP to enforce script-src: add a per-request nonce (proxy.ts / middleware sets the nonce in the CSP
// header and Next adds it to its scripts), drop 'unsafe-inline' from script-src, and test live inside
// Teams (desktop, web, mobile) because Teams loads its own SDK script. Only then move this header to
// Content-Security-Policy. Do not enforce it before that live test.
const REPORT_ONLY_CSP = [
  "default-src 'self'",
  "script-src 'self' 'unsafe-inline' https://res.cdn.office.net",
  "style-src 'self' 'unsafe-inline'",
  "img-src 'self' data: blob: https:",
  "font-src 'self' data:",
  "connect-src 'self' https:",
  "media-src 'self' blob: https:",
  "frame-src 'self' https:",
  "worker-src 'self' blob:",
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
    ];
  },
  async headers() {
    return [
      {
        source: "/:path*",
        headers: [
          { key: "Content-Security-Policy", value: ENFORCED_CSP },
          { key: "Content-Security-Policy-Report-Only", value: REPORT_ONLY_CSP },
          // Page URLs carry record ids (?id=124): other sites only ever see our origin.
          { key: "Referrer-Policy", value: "strict-origin-when-cross-origin" },
          { key: "X-Content-Type-Options", value: "nosniff" },
          { key: "Strict-Transport-Security", value: "max-age=31536000; includeSubDomains" },
        ],
      },
    ];
  },
};

export default nextConfig;
