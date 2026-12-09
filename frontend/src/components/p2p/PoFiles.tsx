'use client'

// The PO's own files, as two rows with View and Download (owner, 2026-12-09): "PO" (the uploaded Tally PO) and "PO + terms"
// (the same PO with its two terms pages). Once the PO is approved both carry the company stamp and the approving Director's
// signature - the server draws them (p2p/po_terms.final_pdf). Used on the PO's Documents tab and on the GRN form ("approved copy").
// `getBlob` decides which endpoint, so each screen keeps its own permission (Procurement PO tab vs Store GRN).
import { useState } from 'react'
import { downloadBlob } from '@/lib/reports/download'
import { extractErrorMessages } from '@/lib/validation'
import { TEXT } from '@/lib/theme'
import { smallSecondaryBtnStyle } from '@/components/shared/ui'
import AttachmentPreviewDialog from '@/components/shared/AttachmentPreview'

export default function PoFiles({ fileBase, getBlob, approved, compact = false, single = false }: {
  /** File name without extension, e.g. "PO-PI-26-27-49-02". */
  fileBase: string
  getBlob: (withTerms: boolean) => Promise<Blob>
  /** Shown as a note: approved copies carry the stamp and signature. */
  approved?: boolean
  /** One line of buttons (GRN form) instead of a list with a heading (Documents tab). */
  compact?: boolean
  /** Just one "View PO" button (the Tally PO alone) — for a table row, e.g. Store › GRN pending POs. */
  single?: boolean
}) {
  const [viewing, setViewing] = useState<boolean | null>(null) // null = closed, else withTerms
  const [busy, setBusy] = useState<boolean | null>(null)
  const [error, setError] = useState('')
  const name = (withTerms: boolean) => `${fileBase}${withTerms ? ' with terms' : ''}.pdf`

  const download = async (withTerms: boolean) => {
    setBusy(withTerms); setError('')
    try { downloadBlob(await getBlob(withTerms), name(withTerms)) }
    catch (err) { setError(extractErrorMessages(err, 'Could not prepare the PO file.').join(' ')) }
    finally { setBusy(null) }
  }

  const rows: { withTerms: boolean; label: string; hint: string }[] = [
    { withTerms: false, label: 'PO', hint: 'The Tally PO alone' },
    { withTerms: true, label: 'PO + terms', hint: 'The Tally PO with its two terms pages - the copy the vendor gets' },
  ]

  const viewer = (
    <AttachmentPreviewDialog
      files={viewing === null ? [] : [{ id: viewing ? 2 : 1, filename: name(viewing), content_type: 'application/pdf' }]}
      startIndex={viewing === null ? null : 0} onClose={() => setViewing(null)}
      getBlob={() => getBlob(!!viewing)} getPreviewUrl={() => Promise.reject(new Error('PDF is shown in the viewer'))} />
  )

  if (single) {
    // Inside a clickable table row: the click must not open the row as well.
    return (
      <span onClick={(e) => e.stopPropagation()} style={{ display: 'inline-flex', gap: 6, alignItems: 'center' }}>
        <button type="button" onClick={() => { setError(''); setViewing(false) }} style={smallSecondaryBtnStyle} title="The approved PO - check what was ordered">
          View PO
        </button>
        {error && <span role="alert" style={{ fontSize: 12, color: '#b91c1c' }}>{error}</span>}
        {viewer}
      </span>
    )
  }

  if (compact) {
    return (
      <div data-tour="po-files" style={{ display: 'flex', gap: 6, alignItems: 'center', flexWrap: 'wrap' }}>
        {rows.map((r) => (
          <button key={r.label} type="button" onClick={() => { setError(''); setViewing(r.withTerms) }} style={smallSecondaryBtnStyle} title={r.hint}>
            View {r.label}
          </button>
        ))}
        {error && <span role="alert" style={{ fontSize: 12, color: '#b91c1c' }}>{error}</span>}
        {viewer}
      </div>
    )
  }

  return (
    <div data-tour="po-files" style={{ marginBottom: 16 }}>
      <div style={{ fontSize: 11, fontWeight: 700, letterSpacing: '.04em', textTransform: 'uppercase', color: TEXT.muted, marginBottom: 6 }}>PO files</div>
      {rows.map((r) => (
        <div key={r.label} style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', gap: 10, padding: '8px 0', borderBottom: '1px solid rgba(0,0,0,0.06)' }}>
          <div style={{ minWidth: 0 }}>
            <div style={{ fontSize: 13, fontWeight: 600, color: TEXT.heading }}>{r.label}</div>
            <div style={{ fontSize: 12, color: TEXT.muted }}>{r.hint}</div>
          </div>
          <div style={{ display: 'flex', gap: 6, flex: 'none' }}>
            <button type="button" onClick={() => { setError(''); setViewing(r.withTerms) }} style={smallSecondaryBtnStyle}>View</button>
            <button type="button" disabled={busy !== null} onClick={() => download(r.withTerms)} style={{ ...smallSecondaryBtnStyle, opacity: busy !== null ? 0.55 : 1 }}>
              {busy === r.withTerms ? 'Preparing…' : 'Download'}
            </button>
          </div>
        </div>
      ))}
      <p style={{ fontSize: 12, color: TEXT.muted, margin: '6px 0 0' }}>
        {approved ? 'Approved: both files carry the company stamp and the approving signature.' : 'Not approved yet: the stamp and signature are added after the final approval.'}
      </p>
      {error && <p role="alert" style={{ fontSize: 12, color: '#b91c1c', margin: '6px 0 0' }}>{error}</p>}
      {viewer}
    </div>
  )
}
