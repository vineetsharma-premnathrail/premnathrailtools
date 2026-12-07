'use client'

// How a purchase order's number is shown (owner, 2026-12-07: "Tally number everywhere").
// Once Accounts uploaded the Tally PO, its Tally number comes first and the portal number
// (PO-YYYY-NNNN) sits beside it in small muted text; before that only the portal number shows.
// Backend contract: next to every purchase-order `…po_number` key the API sends `…tally_po_number`
// (po_number -> tally_po_number, latest_po_number -> latest_tally_po_number), null when none.
// Only purchase orders — a customer's PO number on the sales side is a different document.

import { TEXT } from '@/lib/theme'

/** One-line text (dropdown options, titles, toasts, file names): "1234 (PO-2026-0015)" or "PO-2026-0015". */
export function poLabel(poNumber?: string | null, tallyPoNumber?: string | null): string {
  const t = (tallyPoNumber || '').trim()
  const n = (poNumber || '').trim()
  return t && n ? `${t} (${n})` : t || n
}

/** The one number where only one fits: the Tally number, else the portal number. */
export function poDisplay(poNumber?: string | null, tallyPoNumber?: string | null): string {
  return (tallyPoNumber || '').trim() || (poNumber || '').trim()
}

/** Tally number first, portal number small beside it. `stacked` puts the portal number on a second line (narrow table cells). */
export default function PoNo({ po, tally, stacked = false, fallback = '—' }: {
  po?: string | null
  tally?: string | null
  stacked?: boolean
  fallback?: string
}) {
  const t = (tally || '').trim()
  const n = (po || '').trim()
  if (!t && !n) return <>{fallback}</>
  if (!t) return <>{n}</>
  return (
    <span title={n ? `Tally PO ${t} · portal ${n}` : `Tally PO ${t}`}>
      {t}
      {n && (stacked
        ? <span style={{ display: 'block', fontSize: '0.82em', fontWeight: 400, color: TEXT.muted }}>{n}</span>
        : <span style={{ marginLeft: 6, fontSize: '0.82em', fontWeight: 400, color: TEXT.muted }}>{n}</span>)}
    </span>
  )
}
