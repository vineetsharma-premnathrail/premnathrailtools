import type { Metadata } from 'next'
import { Inter } from 'next/font/google'
import { headers } from 'next/headers'
import '@/styles/globals.css'

const inter = Inter({ subsets: ['latin'] })

export const metadata: Metadata = {
  title: 'Premnathrail Portal',
  description: 'CRM, ERP, and R&D tools for railway engineering',
}

export default async function RootLayout({
  children,
}: {
  children: React.ReactNode
}) {
  // Per-request CSP nonce set by src/proxy.ts. Reading request headers makes pages render per request
  // (required for nonces). Next adds the same nonce to its own scripts by itself.
  const nonce = (await headers()).get('x-nonce') ?? undefined
  return (
    <html lang="en" data-scroll-behavior="smooth">
      <body className={inter.className} suppressHydrationWarning>
        {children}
        <script nonce={nonce} dangerouslySetInnerHTML={{__html: `
          // Remove Next.js dev UI
          const removeNextDevUI = () => {
            const logo = document.getElementById('next-logo');
            if (logo) logo.remove();
            const ui = document.querySelector('[data-testid="next-dev-ui"]');
            if (ui) ui.remove();
          };
          removeNextDevUI();
          if (document.readyState === 'loading') {
            document.addEventListener('DOMContentLoaded', removeNextDevUI);
          }
        `}} />
      </body>
    </html>
  )
}
