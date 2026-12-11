'use client'

// The approved PO beside the Record Goods Receipt form (owner, 2026-12-10): the store checks what was ordered - items, quantities,
// rates - against what arrived, without opening another window. "PO" = the approved Tally PO alone, "PO + terms" with its terms pages.
import { useEffect, useState } from 'react'
import { goodsReceiptsApi } from '@/lib/api'
import { extractErrorMessages } from '@/lib/validation'
import { SHEET } from '@/components/shared/FormSheet'

const seg = (on: boolean): React.CSSProperties => ({
  padding: '4px 12px', fontSize: 12, fontWeight: 600, borderRadius: 999, cursor: 'pointer',
  border: `1px solid ${on ? '#FF7A45' : SHEET.LINE}`, background: on ? 'rgba(255,122,69,0.10)' : '#fff', color: on ? '#C2410C' : SHEET.INK,
})

export default function GrnPoPreview({ poId, hasDocument }: { poId: number; hasDocument: boolean }) {
  const [withTerms, setWithTerms] = useState(false)
  // The result is kept with the key it was loaded for: a stale one (another PO / view) reads as loading.
  const key = `${poId}:${withTerms}`
  const [result, setResult] = useState<{ key: string; url: string; error: string }>({ key: '', url: '', error: '' })

  useEffect(() => {
    if (!hasDocument) return
    let live = true
    let made = ''
    goodsReceiptsApi.pendingPoDocument(poId, withTerms)
      .then((blob: Blob) => {
        if (!live) return
        made = URL.createObjectURL(new Blob([blob], { type: 'application/pdf' }))
        setResult({ key: `${poId}:${withTerms}`, url: made, error: '' })
      })
      .catch((e) => { if (live) setResult({ key: `${poId}:${withTerms}`, url: '', error: extractErrorMessages(e, 'The PO could not be loaded.').join(' ') }) })
    return () => { live = false; if (made) URL.revokeObjectURL(made) }
  }, [poId, withTerms, hasDocument])

  const current = result.key === key
  const loading = !current
  const url = current ? result.url : ''
  const error = current ? result.error : ''

  if (!hasDocument) {
    return <p style={{ fontSize: 12.5, color: SHEET.MUTED, margin: 0 }}>This PO has no uploaded PO file to preview. Check the items and quantities in the Line Items below.</p>
  }
  return (
    <div data-tour="store-grn-form-po-preview">
      <div role="radiogroup" aria-label="PO preview" style={{ display: 'flex', gap: 6, marginBottom: 8 }}>
        <button type="button" role="radio" aria-checked={!withTerms} onClick={() => setWithTerms(false)} style={seg(!withTerms)}>PO</button>
        <button type="button" role="radio" aria-checked={withTerms} onClick={() => setWithTerms(true)} style={seg(withTerms)}>PO + terms</button>
      </div>
      {loading && <p role="status" style={{ fontSize: 12.5, color: SHEET.MUTED, margin: 0 }}>Loading the PO…</p>}
      {error && <p role="alert" style={{ fontSize: 12.5, color: '#b91c1c', margin: 0 }}>{error} Try again, or open it with View PO.</p>}
      {url && (
        <iframe title="Approved PO preview" src={url}
          style={{ width: '100%', height: 560, border: `1px solid ${SHEET.LINE}`, borderRadius: 10, background: '#fff' }} />
      )}
    </div>
  )
}
