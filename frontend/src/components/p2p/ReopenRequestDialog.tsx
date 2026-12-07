'use client'

// Ask to reopen (2026-11-26): take a vendor back from Accounts after Send to Accounts, even after its PO was
// uploaded. The PO is CANCELLED, the awards are cleared and the RFQ goes back to vendor selection. It needs the
// approval of Accounts and of the RFQ's buyer (a person who is both asks for their own side). Once goods are
// received or a bill is booked on the PO this is impossible: the PO is closed short instead.

import { useState } from 'react'
import { rfqApi } from '@/lib/api'
import { FormSheet, SheetSection, SheetIcon, SheetError, Req, SHEET, sheetBtn, sheetInput, sheetLabel, sheetHint } from '@/components/shared/FormSheet'
import { extractErrorMessages } from '@/lib/validation'

/** po_numbers are display labels (Tally number first, portal number in brackets): build them with poLabel(). */
export interface ReopenVendor { vendor_quotation_id: number; vendor_name: string; po_numbers?: string[] }

export default function ReopenRequestDialog({ rfqId, rfqNumber, vendors, onClose, onDone }: {
  rfqId: number
  rfqNumber: string
  /** Vendors with a live handoff (not taken back yet). */
  vendors: ReopenVendor[]
  onClose: () => void
  onDone: () => void
}) {
  const [picked, setPicked] = useState<number[]>(vendors.length === 1 ? [vendors[0].vendor_quotation_id] : [])
  const [reason, setReason] = useState('')
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState<string | string[]>('')
  const close = () => { if (!busy) onClose() }
  const reasonOk = reason.trim().length >= 10
  // The button is always clickable (owner, 2026-12-03): a click on an incomplete form says what is missing,
  // instead of a faded button that never explains itself.
  const can = !busy
  const withPo = vendors.filter((v) => picked.includes(v.vendor_quotation_id) && (v.po_numbers || []).length > 0)
  const anyPo = vendors.some((v) => (v.po_numbers || []).length > 0)

  const submit = async () => {
    if (!picked.length) { setError('Tick at least one vendor to take back.'); return }
    if (!reasonOk) { setError('Write the reason (at least 10 characters) — the approvers read it before they decide.'); return }
    setBusy(true); setError('')
    try {
      await rfqApi.createReopenRequest(rfqId, { vendor_quotation_ids: picked, reason: reason.trim() })
      onDone()
    } catch (err) {
      setError(extractErrorMessages(err, 'Could not send the request to reopen. Check the details and try again.'))
      setBusy(false)
    }
  }

  return (
    <FormSheet width={620} icon="undo" iconColor="#dc2626" title="Ask to reopen" tour="rfq-reopen-sheet"
      subtitle={`${rfqNumber} — take a vendor back from Accounts.`}
      onClose={close} busy={busy}
      footer={<>
        <button type="button" onClick={close} disabled={busy} style={sheetBtn('secondary', SHEET.INK, busy)}>Cancel</button>
        <button type="button" data-tour="rfq-reopen-submit" onClick={submit} disabled={!can} style={sheetBtn('primary', '#dc2626', !can)}>
          <SheetIcon name="send" size={16} />{busy ? 'Sending…' : 'Send request'}
        </button>
      </>}>
      <div style={{ padding: '20px 24px' }}>
        <SheetError error={error} />
        <div style={{ padding: '10px 12px', marginBottom: 16, borderRadius: 10, background: '#fffbeb', border: '1px solid rgba(217,119,6,0.3)', fontSize: 12.5, color: '#92400e' }}>
          {anyPo ? <>
            <b>What happens if it is approved:</b> the vendor&apos;s PO is <b>cancelled</b> (cancel it in Tally too), the awards are cleared and the RFQ goes back to vendor selection.
            It needs the approval of the <b>Accounts</b> and of the <b>RFQ&apos;s purchaser</b>. If goods were already received or a bill was booked on the PO, it cannot be taken back — Accounts close the PO short instead.
          </> : <>
            <b>What happens if it is approved:</b> Accounts stop making the PO (none is uploaded yet), the awards are cleared and the RFQ goes back to vendor selection.
            It needs the approval of the <b>Accounts</b> and of the <b>RFQ&apos;s purchaser</b>.
          </>}
        </div>
        <SheetSection icon="building" title="Vendors to take back">
          {vendors.length === 0 && <p style={{ fontSize: 13, color: SHEET.MUTED, margin: 0 }}>No vendor is with Accounts on this RFQ.</p>}
          <div style={{ display: 'flex', flexDirection: 'column', gap: 6 }}>
            {vendors.map((v) => (
              <label key={v.vendor_quotation_id} style={{ display: 'flex', alignItems: 'center', gap: 10, padding: '8px 10px', borderRadius: 10, border: `1px solid ${SHEET.LINE}`, cursor: 'pointer' }}>
                <input type="checkbox" checked={picked.includes(v.vendor_quotation_id)} disabled={busy}
                  onChange={() => setPicked((p) => (p.includes(v.vendor_quotation_id) ? p.filter((x) => x !== v.vendor_quotation_id) : [...p, v.vendor_quotation_id]))} />
                <span style={{ fontSize: 13.5, fontWeight: 600, color: SHEET.INK }}>{v.vendor_name}
                  {(v.po_numbers || []).length > 0 && <span style={{ fontWeight: 400, color: SHEET.MUTED, fontSize: 12 }}> · PO {(v.po_numbers || []).join(', ')}</span>}
                </span>
              </label>
            ))}
          </div>
          {withPo.length > 0 && <p style={{ ...sheetHint, color: '#92400e' }}>{withPo.map((v) => v.vendor_name).join(', ')} already {withPo.length === 1 ? 'has' : 'have'} a PO — it will be cancelled if the request is approved.</p>}
        </SheetSection>
        <SheetSection icon="chat" title="Reason">
          <label htmlFor="reopen-reason" style={sheetLabel}>Why should this vendor be taken back? <Req /></label>
          <textarea id="reopen-reason" value={reason} onChange={(e) => setReason(e.target.value)} rows={3} disabled={busy} style={{ ...sheetInput, height: 'auto', resize: 'vertical' }}
            placeholder="e.g. Vendor withdrew the quote / wrong item awarded" />
          <p style={{ ...sheetHint, color: reason.trim() && !reasonOk ? '#b45309' : SHEET.MUTED }}>
            {reasonOk ? 'The approvers read this before they decide.' : `At least 10 characters - ${10 - reason.trim().length} more to go. The approvers read it before they decide.`}
          </p>
        </SheetSection>
      </div>
    </FormSheet>
  )
}
