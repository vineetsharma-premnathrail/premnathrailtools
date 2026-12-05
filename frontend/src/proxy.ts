import { NextRequest, NextResponse } from 'next/server'

// ---------------------------------------------------------------------------
// Security headers for every PAGE request (not /api/*, not static files or images).
// This file is the single source of truth for the Content-Security-Policy; next.config.ts
// no longer sets a CSP, so there are never two competing CSP headers.
//
// Strict script policy (nonce based) - switch, OFF by default:
//   CSP_ENFORCE_SCRIPTS=true  -> script-src 'self' 'nonce-<n>' 'strict-dynamic' is ENFORCED
//   anything else (default)   -> the same policy is sent as Content-Security-Policy-Report-Only
//                                (nothing blocked; violations only show in the browser console)
// It is a server environment variable read per request: no rebuild is needed to turn it on or off,
// only a restart / redeploy of the container. How to test it: docs/agent-runs/2026-11-25-security-fixes/ops-actions.md,
// section "CSP strict scripts".
//
// How the nonce reaches the scripts: this proxy puts the nonce into the policy and into the request header
// (Content-Security-Policy[-Report-Only] + x-nonce). While rendering the page Next.js reads the nonce from that
// request header and adds it to its own framework/bundle scripts; src/app/layout.tsx reads x-nonce for its one
// inline script. The Teams JS SDK is an npm package inside our own bundles (no script from a CDN), so no
// extra host is needed; with 'strict-dynamic' scripts loaded by our nonced scripts are trusted.
// style-src stays permissive on purpose: the app uses inline styles everywhere.
// ---------------------------------------------------------------------------

// Teams runs the portal inside an iframe (top-level site is teams.microsoft.com), so framing must be allowed
// from Teams' domains. No X-Frame-Options header is set - ALLOW-FROM is unsupported in Chromium (Teams
// desktop) and would silently block the iframe; framing is controlled exclusively by frame-ancestors.
const FRAME_ANCESTORS = [
  "'self'",
  'https://teams.microsoft.com',
  'https://*.teams.microsoft.com',
  'https://teams.cloud.microsoft',
  'https://*.teams.cloud.microsoft',
].join(' ')

// Always enforced directives (frame-ancestors, object-src, base-uri, form-action) cannot break Next or the Teams
// iframe. In default mode next.config.ts sends them (ENFORCED_CSP there) - KEEP FRAME_ANCESTORS and the other
// three directives IN SYNC between the two files. In strict mode they are part of the policy built below.

function scriptPolicy(nonce: string, isDev: boolean): string {
  return [
    "default-src 'self'",
    // React needs eval in development only (debug stacks); never in production.
    `script-src 'self' 'nonce-${nonce}' 'strict-dynamic'${isDev ? " 'unsafe-eval'" : ''}`,
    "style-src 'self' 'unsafe-inline'",
    "img-src 'self' data: blob: https:",
    "font-src 'self' data:",
    // Dev server hot reload uses a websocket.
    `connect-src 'self' blob: data: https:${isDev ? ' ws: wss: http://localhost:*' : ''}`,
    "media-src 'self' blob: https:",
    // blob: = in-page PDF/document previews.
    "frame-src 'self' blob: https:",
    "worker-src 'self' blob:",
    "object-src 'self' blob:",
    "base-uri 'self'",
    "form-action 'self' https://login.microsoftonline.com",
  ].join('; ') + ';'
}

// Browsers ignore HSTS over plain http (local dev), so it is always sent.
// Permissions-Policy: the app uses the camera (live photo capture, components/CameraCapture.tsx) and the
// location (phone Check in / Check out, dashboard/hr/me/attendance), both limited to the portal itself;
// microphone/payment/usb are not used anywhere. geolocation=() here blocks phone punches outright.
const STATIC_SECURITY_HEADERS: Record<string, string> = {
  'Strict-Transport-Security': 'max-age=31536000; includeSubDomains',
  'X-Content-Type-Options': 'nosniff',
  'Permissions-Policy': 'camera=(self), microphone=(), geolocation=(self), payment=(), usb=()',
  'Referrer-Policy': 'strict-origin-when-cross-origin',
}

export function proxy(request: NextRequest) {
  const nonce = Buffer.from(crypto.randomUUID()).toString('base64')
  const isDev = process.env.NODE_ENV === 'development'
  const enforceScripts = process.env.CSP_ENFORCE_SCRIPTS === 'true'

  const strict = scriptPolicy(nonce, isDev)

  // Request headers: Next reads the nonce from Content-Security-Policy (or, if absent,
  // Content-Security-Policy-Report-Only). Never trust a CSP header sent by the client.
  const requestHeaders = new Headers(request.headers)
  requestHeaders.delete('content-security-policy')
  requestHeaders.delete('content-security-policy-report-only')
  requestHeaders.set('x-nonce', nonce)
  requestHeaders.set(enforceScripts ? 'Content-Security-Policy' : 'Content-Security-Policy-Report-Only', strict)

  const response = NextResponse.next({ request: { headers: requestHeaders } })

  if (enforceScripts) {
    // Strict policy already contains the always-enforced directives; add frame-ancestors (not in it).
    response.headers.set('Content-Security-Policy', `${strict} frame-ancestors ${FRAME_ANCESTORS};`)
    response.headers.delete('Content-Security-Policy-Report-Only')
  } else {
    // Default mode: do NOT set Content-Security-Policy here. Next copies every header this proxy puts on the
    // response onto the request too and reads the nonce from Content-Security-Policy first; a nonce-less
    // enforced header would hide the nonce and Next's own scripts would get none. The always-enforced
    // directives (frame-ancestors etc.) are sent by next.config.ts in this mode (same string as below).
    response.headers.set('Content-Security-Policy-Report-Only', strict)
  }
  for (const [k, v] of Object.entries(STATIC_SECURITY_HEADERS)) response.headers.set(k, v)
  return response
}

export const config = {
  matcher: [
    {
      // Pages only: skip /api, Next static/image files, favicon and plain files by extension.
      source:
        '/((?!api/|_next/static|_next/image|favicon.ico|.*\\.(?:svg|png|jpg|jpeg|gif|webp|ico|woff|woff2|js|css|map|json|txt|xml|pdf|apk|exe|zip)$).*)',
      missing: [
        { type: 'header', key: 'next-router-prefetch' },
        { type: 'header', key: 'purpose', value: 'prefetch' },
      ],
    },
  ],
}
