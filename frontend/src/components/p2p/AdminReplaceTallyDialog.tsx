'use client'

// Admin only (owner, 2026-12-10): Accounts uploaded the wrong Tally PO and the PO is already approved. The admin replaces the Tally PO
// number + PDF with remarks. The PO number, lines, approval and receipts stay; the old file stays on the requisition's history; the
// purchaser, Accounts and the approvers are told. If the PO had gone to the vendor, the purchaser sends the corrected one again.
import { useState } from 'react'
import { poTermsApi } from '@/lib/api'
import { extractErrorMessages } from '@/lib/validation'
import { FormSheet, SheetIcon, SheetError, Req, SHEET, sheetBtn, sheetInput, sheetLabel, sheetHint, FileDropZone } from '@/components/shared/FormSheet'

const MIN_REMARKS = 10

export default function AdminReplaceTallyDialog({ poId, poNumber, currentTallyNo, onClose, onDone }: {
  poId: number; poNumber: string; currentTallyNo?: string | null
  onClose: () => void; onDone: (wasSentToVendor: boolean) => void
}) {
  const [tallyNo, setTallyNo] = useState(currentTallyNo || '')
  const [remarks, setRemarks] = useState('')
  const [files, setFiles] = useState<File[]>([])
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState<string | string[]>('')

  const close = () => { if (!busy) onClose() }
  const save = async () => {
    const problems: string[] = []
    if (!tallyNo.trim()) problems.push('Enter the Tally PO number - the voucher number of the correct PO in Tally.')
    if (!files.length) problems.push('Attach the correct Tally PO print as a PDF (print it from Tally to PDF).')
    if (remarks.trim().length < MIN_REMARKS) problems.push(`Write the remarks - what was wrong with the uploaded Tally PO (at least ${MIN_REMARKS} characters).`)
    if (problems.length) { setError(problems); return }
    setBusy(true); setError('')
    try {
      const res = await poTermsApi.adminReplaceTally(poId, tallyNo.trim(), remarks.trim(), files[0])
      onDone(!!res.was_sent_to_vendor)
    } catch (err) {
      setError(extractErrorMessages(err, 'Could not replace the Tally PO. Check the number, the PDF and the remarks, then try again.'))
      setBusy(false)
    }
  }

  return (
    <FormSheet width={520} icon="upload" title={`Replace Tally PO - ${poNumber}`} tour="po-admin-replace-sheet" onSubmit={save}
      subtitle="Admin only - the PO is approved, but the uploaded Tally PO is wrong."
      onClose={close} busy={busy}
      footer={<>
        <button type="button" onClick={close} disabled={busy} style={sheetBtn('secondary', SHEET.INK, busy)}>Cancel</button>
        <button type="submit" disabled={busy} data-tour="po-admin-replace-submit" style={sheetBtn('primary', SHEET.BLUE, busy)}>
          <SheetIcon name="upload" size={16} />{busy ? 'Replacing…' : 'Replace Tally PO'}
        </button>
      </>}>
      <div style={{ padding: '20px 24px' }}>
        <SheetError error={error} />
        <label htmlFor="po-admin-replace-tally-no" style={sheetLabel}>Tally PO no. <Req /></label>
        <input id="po-admin-replace-tally-no" value={tallyNo} onChange={(e) => setTallyNo(e.target.value)} maxLength={100} disabled={busy}
          placeholder="e.g. PO/0042/26-27" style={sheetInput} />
        <div style={{ marginTop: 12 }}>
          <label style={sheetLabel}>Correct Tally PO print (PDF) <Req /></label>
          <FileDropZone files={files} onChange={setFiles} accept=".pdf,application/pdf" max={1} hint="PDF only · up to 15 MB" tour="po-admin-replace-file" />
        </div>
        <div style={{ marginTop: 12 }}>
          <label htmlFor="po-admin-replace-remarks" style={sheetLabel}>Remarks <Req /></label>
          <textarea id="po-admin-replace-remarks" value={remarks} onChange={(e) => setRemarks(e.target.value)} maxLength={1000} rows={3} disabled={busy}
            placeholder="What was wrong with the uploaded Tally PO" style={{ ...sheetInput, height: 'auto', minHeight: 72, resize: 'vertical', paddingTop: 8 }} />
        </div>
        <p style={sheetHint}>The PO number, lines, approval and receipts stay the same; only the Tally PO is replaced. The old file stays on the requisition&apos;s history. The purchaser, Accounts and the approvers are told with your remarks. If the PO was already sent to the vendor, the purchaser sends the corrected PO again.</p>
      </div>
    </FormSheet>
  )
}
