'use client'

// Accounts: upload a corrected Tally PO (owner, 2026-12-02). An approver returned the PO for a mistake in the Tally PO (wrong price,
// quantity, ...). The PO number stays; Accounts fix the lines first if needed, then upload the corrected Tally PO number + PDF here.
// After the upload the PO goes to the buyer again for the terms pages (the server sets it to wait for the buyer).
import { useEffect, useState } from 'react'
import { approvalsApi, rfqApi } from '@/lib/api'
import { extractErrorMessages } from '@/lib/validation'
import { formatDateTime } from '@/lib/format'
import { FormSheet, SheetIcon, SheetError, Req, SHEET, sheetBtn, sheetInput, sheetLabel, sheetHint, FileDropZone } from '@/components/shared/FormSheet'

/** Who returned the PO, why and when - from its latest approval request (best effort: nothing shown when it cannot be loaded). */
async function loadReturnNote(poId: number): Promise<string> {
  const a = await approvalsApi.entity('p2p_purchase_order', poId)
  const requests = [...(a.current ? [a.current] : []), ...a.history]
  for (const r of requests) {
    const returned = r.steps.filter((s) => s.status === 'returned').sort((x, y) => (y.decided_at || '').localeCompare(x.decided_at || ''))[0]
    if (!returned && !r.return_reason_label && !r.return_reason) continue
    const parts: string[] = []
    const who = returned?.decided_by_name || returned?.approver_name
    if (r.return_reason_label || r.return_reason) parts.push(`Reason: ${r.return_reason_label || r.return_reason}`)
    if (returned?.comment) parts.push(`"${returned.comment}"`)
    if (!parts.length) continue
    return `${parts.join(' - ')}${who ? ` (returned by ${who}${returned?.decided_at ? ` on ${formatDateTime(returned.decided_at)}` : ''})` : ''}`
  }
  return ''
}

export default function ReuploadTallyPoDialog({ poId, rfqId, poNumber, currentTallyNo, onClose, onDone }: {
  poId: number; rfqId: number; poNumber: string; currentTallyNo?: string | null
  onClose: () => void; onDone: () => void
}) {
  const [tallyNo, setTallyNo] = useState(currentTallyNo || '')
  const [files, setFiles] = useState<File[]>([])
  const [returnNote, setReturnNote] = useState('')
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState<string | string[]>('')

  useEffect(() => {
    let live = true
    loadReturnNote(poId).then((t) => { if (live) setReturnNote(t) }).catch(() => { /* optional context; the upload works without it */ })
    return () => { live = false }
  }, [poId])

  const close = () => { if (!busy) onClose() }
  const upload = async () => {
    const problems: string[] = []
    if (!tallyNo.trim()) problems.push('Enter the Tally PO number - the voucher number of the corrected PO in Tally.')
    if (!files.length) problems.push('Attach the corrected Tally PO print as a PDF (print it from Tally to PDF).')
    if (problems.length) { setError(problems); return }
    setBusy(true); setError('')
    try {
      await rfqApi.uploadTallyPo(rfqId, poId, tallyNo.trim(), files[0])
      onDone()
    } catch (err) {
      setError(extractErrorMessages(err, 'Could not upload the corrected Tally PO. Check the number and the PDF, then try again.'))
      setBusy(false)
    }
  }

  return (
    <FormSheet width={520} icon="upload" title={`Upload corrected Tally PO - ${poNumber}`} tour="po-reupload-sheet" onSubmit={upload}
      subtitle="An approver returned this PO because of a mistake in the Tally PO."
      onClose={close} busy={busy}
      footer={<>
        <button type="button" onClick={close} disabled={busy} style={sheetBtn('secondary', SHEET.INK, busy)}>Cancel</button>
        <button type="submit" disabled={busy} data-tour="po-reupload-submit" style={sheetBtn('primary', SHEET.BLUE, busy)}>
          <SheetIcon name="upload" size={16} />{busy ? 'Uploading…' : 'Upload & send to purchaser'}
        </button>
      </>}>
      <div style={{ padding: '20px 24px' }}>
        <SheetError error={error} />
        {returnNote && (
          <div role="status" data-tour="po-reupload-reason" style={{ padding: '10px 14px', marginBottom: 14, borderRadius: 10, background: 'rgba(245,158,11,0.10)', border: '1px solid rgba(245,158,11,0.35)', color: '#92400e', fontSize: 13 }}>
            <b>Returned.</b> {returnNote}
          </div>
        )}
        <label htmlFor="po-reupload-tally-no" style={sheetLabel}>Tally PO no. <Req /></label>
        <input id="po-reupload-tally-no" value={tallyNo} onChange={(e) => setTallyNo(e.target.value)} maxLength={100} disabled={busy}
          placeholder="e.g. PO/0042/26-27" style={sheetInput} data-tour="po-reupload-number" />
        <div style={{ marginTop: 12 }}>
          <label style={sheetLabel}>Corrected Tally PO print (PDF) <Req /></label>
          <FileDropZone files={files} onChange={setFiles} accept=".pdf,application/pdf" max={1} hint="PDF only · up to 15 MB" tour="po-reupload-file" />
        </div>
        <p style={sheetHint}>Fix wrong prices or quantities on the PO lines first if needed; the PO number stays the same. After upload the PO goes to the purchaser for the terms pages.</p>
      </div>
    </FormSheet>
  )
}
