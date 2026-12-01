'use client'

// Back to quotes (2026-11-26): before a vendor is sent to Accounts the buyer can clear the awards and
// choose again. No approval is needed. A vendor already with Accounts cannot be taken back here; that is
// "Ask to reopen". The server checks again and its message is shown as written.

import { useEffect, useState } from 'react'
import { rfqApi } from '@/lib/api'
import { RFQ, SendToAccountsVendor } from '@/types'
import { FormSheet, SheetSection, SheetIcon, SheetError, Req, SHEET, sheetBtn, sheetInput, sheetLabel, sheetHint } from '@/components/shared/FormSheet'
import { extractErrorMessages } from '@/lib/validation'

export default function BackToQuotesDialog({ rfq, onClose, onDone }: {
  rfq: RFQ
  onClose: () => void
  onDone: (rfq: RFQ) => void
}) {
  const [vendors, setVendors] = useState<SendToAccountsVendor[] | null>(null)
  const [picked, setPicked] = useState<number[]>([])
  const [reason, setReason] = useState('')
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState<string | string[]>('')

  useEffect(() => {
    let alive = true
    rfqApi.getSendToAccountsPreview(rfq.id)
      .then((p) => {
        if (!alive) return
        // Only vendors holding an award that is not with Accounts yet can be taken back here.
        const list = p.vendors.filter((v) => !v.already_sent && v.lines.some((l) => l.awarded_qty > 0)).sort((a, b) => a.vendor_name.localeCompare(b.vendor_name))
        setVendors(list)
        setPicked(list.map((v) => v.vendor_quotation_id))
      })
      .catch((err) => { if (alive) { setVendors([]); setError(extractErrorMessages(err, 'Could not load the awarded vendors of this RFQ. Reload the page and try again.')) } })
    return () => { alive = false }
  }, [rfq.id])

  const close = () => { if (!busy) onClose() }
  const reasonOk = reason.trim().length >= 5
  const can = !busy && picked.length > 0 && reasonOk

  const save = async () => {
    if (!reasonOk) { setError('Write the reason (at least 5 characters) — it is kept in the history of the RFQ and the requisition.'); return }
    if (!picked.length) { setError('Tick at least one vendor to take back to quotes.'); return }
    setBusy(true); setError('')
    try {
      onDone(await rfqApi.backToQuotes(rfq.id, { reason: reason.trim(), vendor_quotation_ids: picked }))
    } catch (err) {
      setError(extractErrorMessages(err, 'Could not clear the awards. Try again.'))
      setBusy(false)
    }
  }

  return (
    <FormSheet width={600} icon="undo" iconColor="#d97706" title="Back to quotes" tour="rfq-back-to-quotes-sheet"
      subtitle={`${rfq.rfq_number} — clears the awards so you can choose the vendors again. No approval is needed.`}
      onClose={close} busy={busy}
      footer={<>
        <button type="button" onClick={close} disabled={busy} style={sheetBtn('secondary', SHEET.INK, busy)}>Cancel</button>
        <button type="button" data-tour="rfq-back-to-quotes-submit" onClick={save} disabled={!can} style={sheetBtn('primary', '#d97706', !can)}>
          <SheetIcon name="undo" size={16} />{busy ? 'Clearing…' : 'Clear awards'}
        </button>
      </>}>
      <div style={{ padding: '20px 24px' }}>
        <SheetError error={error} />
        <SheetSection icon="building" title="Vendors to take back">
          {vendors === null && <p style={{ fontSize: 13, color: SHEET.MUTED, margin: 0 }}>Loading…</p>}
          {vendors !== null && vendors.length === 0 && !error && (
            <p style={{ fontSize: 13, color: SHEET.MUTED, margin: 0 }}>No vendor holds an award that can be cleared here. A vendor already sent to Accounts is taken back with Ask to reopen.</p>
          )}
          <div style={{ display: 'flex', flexDirection: 'column', gap: 6 }}>
            {(vendors || []).map((v) => (
              <label key={v.vendor_quotation_id} style={{ display: 'flex', alignItems: 'center', gap: 10, padding: '8px 10px', borderRadius: 10, border: `1px solid ${SHEET.LINE}`, cursor: 'pointer' }}>
                <input type="checkbox" checked={picked.includes(v.vendor_quotation_id)} disabled={busy}
                  onChange={() => setPicked((p) => (p.includes(v.vendor_quotation_id) ? p.filter((x) => x !== v.vendor_quotation_id) : [...p, v.vendor_quotation_id]))} />
                <span style={{ fontSize: 13.5, fontWeight: 600, color: SHEET.INK }}>{v.vendor_name}
                  <span style={{ fontWeight: 400, color: SHEET.MUTED, fontSize: 12 }}> · {v.lines.filter((l) => l.awarded_qty > 0).length} awarded line{v.lines.filter((l) => l.awarded_qty > 0).length === 1 ? '' : 's'}</span>
                </span>
              </label>
            ))}
          </div>
          <p style={sheetHint}>A line already on a PO cannot be taken back here; the server will say which one.</p>
        </SheetSection>
        <SheetSection icon="chat" title="Reason">
          <label htmlFor="back-to-quotes-reason" style={sheetLabel}>Why are you going back? <Req /></label>
          <textarea id="back-to-quotes-reason" value={reason} onChange={(e) => setReason(e.target.value)} rows={3} disabled={busy} style={{ ...sheetInput, height: 'auto', resize: 'vertical' }}
            placeholder="e.g. Vendor revised the rate; choosing the second-lowest instead" />
        </SheetSection>
      </div>
    </FormSheet>
  )
}
