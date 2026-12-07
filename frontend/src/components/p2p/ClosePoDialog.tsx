'use client'

// Close PO (2026-11-26): Accounts closes a PO that will not be received in full. What has not been received
// (accepted by the store) is written off for good, the PO becomes Received/closed, and the requisition line is
// NOT opened again - taking a vendor back is the reopen flow. The balance per line comes from Accounts
// detail (ordered less received); the server computes the final figures and lists them after. The value
// written off is recorded on the PO.

import { useState } from 'react'
import { poDeskApi } from '@/lib/api'
import { PoDeskHandoffDetail, P2PPurchaseOrderItem } from '@/types'
import { FormSheet, SheetSection, SheetError, Req, SHEET, sheetBtn, sheetInput, sheetLabel, sheetHint } from '@/components/shared/FormSheet'
import { RowCount } from '@/components/shared/ui'
import { poLabel } from '@/components/p2p/PoNo'
import { extractErrorMessages } from '@/lib/validation'

type DeskPo = PoDeskHandoffDetail['purchase_orders'][number]

const th: React.CSSProperties = { textAlign: 'left', padding: '7px 10px', fontSize: 11, fontWeight: 600, textTransform: 'uppercase', color: SHEET.MUTED, background: SHEET.SOFT, whiteSpace: 'nowrap' }
const td: React.CSSProperties = { padding: '6px 10px', fontSize: 13, color: SHEET.INK, borderTop: `1px solid ${SHEET.LINE}`, verticalAlign: 'middle' }
const fmt = (n: number) => Number(n.toFixed(3)).toLocaleString('en-IN')
const money = (n: number) => `₹${n.toLocaleString('en-IN', { minimumFractionDigits: 2, maximumFractionDigits: 2 })}`

export default function ClosePoDialog({ po, onClose, onDone }: {
  po: DeskPo
  onClose: () => void
  onDone: (writtenOff: { item_name: string; qty: number; unit: string | null }[]) => void
}) {
  const [reason, setReason] = useState('')
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState<string | string[]>('')

  // The desk detail adds received_qty to each PO item (intersection typing hides it from .map, so state it here).
  const items = po.items as (P2PPurchaseOrderItem & { received_qty?: number })[]
  const known = items.some((i) => i.received_qty !== undefined)
  const rows = items.map((i) => {
    const received = i.received_qty ?? 0
    const bal = Math.max(0, i.quantity - received - (i.closed_short_qty || 0))
    const value = i.unit_price != null ? bal * i.unit_price * (1 + (i.tax_rate ?? 0) / 100) : null
    return { i, received, bal, value }
  })
  const anyBalance = rows.some((r) => r.bal > 1e-6)
  const anyValue = rows.some((r) => r.value != null)
  const totalValue = rows.reduce((s, r) => s + (r.value || 0), 0)
  const minLen = anyBalance || !known ? 10 : 5
  const reasonOk = reason.trim().length >= minLen
  const close = () => { if (!busy) onClose() }

  const submit = async () => {
    if (!reasonOk) { setError(`Write the reason (at least ${minLen} characters) — it stays on the PO and the requisition history${anyBalance ? ', next to the quantity written off' : ''}.`); return }
    setBusy(true); setError('')
    try {
      const res = await poDeskApi.closePO(po.id, reason.trim())
      onDone(res.written_off || [])
    } catch (err) {
      setError(extractErrorMessages(err, 'Could not close the PO. Check the reason and try again.'))
      setBusy(false)
    }
  }

  return (
    <FormSheet width={700} icon="check" iconColor="#dc2626" title={`Close PO ${poLabel(po.po_number, po.tally_po_number)}`} tour="po-sent-close-sheet"
      subtitle="The quantity not received is written off. The requisition line is not opened again."
      onClose={close} busy={busy}
      footer={<>
        <button type="button" onClick={close} disabled={busy} style={sheetBtn('secondary', SHEET.INK, busy)}>Cancel</button>
        <button type="button" data-tour="po-sent-close-submit" onClick={submit} disabled={busy || !reasonOk} style={sheetBtn('primary', '#dc2626', busy || !reasonOk)}>
          {busy ? 'Closing…' : 'Close PO'}
        </button>
      </>}>
      <div style={{ padding: '20px 24px' }}>
        <SheetError error={error} />
        <SheetSection icon="list" title="What stays unreceived">
          <div style={{ overflow: 'auto', border: `1px solid ${SHEET.LINE}`, borderRadius: 10 }}>
            <table style={{ width: '100%', borderCollapse: 'collapse', minWidth: 520 }}>
              <thead><tr>
                <th style={th}>Item<RowCount count={rows.length} /></th>
                <th style={{ ...th, textAlign: 'right' }}>Ordered</th>
                <th style={{ ...th, textAlign: 'right' }}>Received</th>
                <th style={{ ...th, textAlign: 'right' }}>Written off</th>
                {anyValue && <th style={{ ...th, textAlign: 'right' }}>Value (incl. tax)</th>}
              </tr></thead>
              <tbody>
                {rows.map(({ i, received, bal, value }) => (
                  <tr key={i.id}>
                    <td style={td}>{i.item_code ? `${i.item_code} — ` : ''}{i.item_name}</td>
                    <td style={{ ...td, textAlign: 'right', whiteSpace: 'nowrap' }}>{fmt(i.quantity)} {i.unit || ''}</td>
                    <td style={{ ...td, textAlign: 'right', whiteSpace: 'nowrap' }}>{known ? fmt(received) : '—'}</td>
                    <td style={{ ...td, textAlign: 'right', whiteSpace: 'nowrap', fontWeight: 700, color: known && bal > 1e-6 ? '#b91c1c' : SHEET.MUTED }}>{known ? fmt(bal) : '—'}</td>
                    {anyValue && <td style={{ ...td, textAlign: 'right', whiteSpace: 'nowrap' }}>{known && value != null ? money(value) : '—'}</td>}
                  </tr>
                ))}
                {known && anyValue && (
                  <tr><td colSpan={4} style={{ ...td, textAlign: 'right', fontWeight: 700 }}>Written-off value</td><td style={{ ...td, textAlign: 'right', fontWeight: 700, whiteSpace: 'nowrap' }}>{money(totalValue)}</td></tr>
                )}
              </tbody>
            </table>
          </div>
          {!known && <p style={{ ...sheetHint, color: '#92400e' }}>The received quantities were not sent with this entry. The server works out the exact balance when you close and lists it afterwards.</p>}
          {known && !anyBalance && <p style={{ ...sheetHint, color: '#92400e' }}>Everything ordered shows as received, so nothing would be written off. If the PO is already complete it does not need closing.</p>}
          <p style={sheetHint}>The quantity and value written off are recorded on the PO and in the requisition history. This cannot be undone. It is refused while a delivery waits for its quality check, an amendment is pending or a service entry is open: finish those first.</p>
        </SheetSection>
        <SheetSection icon="chat" title="Reason">
          <label htmlFor="close-po-reason" style={sheetLabel}>Why is this PO closed short? <Req /></label>
          <textarea id="close-po-reason" value={reason} onChange={(e) => setReason(e.target.value)} rows={3} disabled={busy} style={{ ...sheetInput, height: 'auto', resize: 'vertical' }}
            placeholder="e.g. Vendor cannot supply the balance; cancelled by agreement" />
          <p style={sheetHint}>At least {minLen} characters{anyBalance ? ' because a balance is being written off' : ''}.</p>
        </SheetSection>
      </div>
    </FormSheet>
  )
}
