'use client'

// New delivery date for an overdue PO (owner, 2026-12-01): the PO's buyer (or the Purchase head) types the date the
// vendor now promises and why. No approval; the change and the reason go into the requisition history and the
// requester is told. Opened from the PO box on the requisition's Procurement tab.
import { useState } from 'react'
import { p2pApi } from '@/lib/api'
import { extractErrorMessages } from '@/lib/validation'
import { formatDate } from '@/lib/format'
import DateField from '@/components/erp/DateField'
import { poLabel } from '@/components/p2p/PoNo'
import { FormSheet, SheetSection, SheetError, SheetField, SHEET, sheetBtn, sheetInput } from '@/components/shared/FormSheet'

export interface ChangeDeliveryPo { po_id: number; po_number: string; tally_po_number?: string | null; expected_delivery: string | null; late_days?: number }

const todayIso = () => { const d = new Date(); return `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, '0')}-${String(d.getDate()).padStart(2, '0')}` }

export default function ChangeDeliveryDialog({ prId, po, onClose, onDone }: { prId: number; po: ChangeDeliveryPo; onClose: () => void; onDone: () => void }) {
  const [date, setDate] = useState('')
  const [reason, setReason] = useState('')
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')
  const close = () => { if (!busy) onClose() }

  const save = async () => {
    if (!date) { setError('Pick the new delivery date — the date the vendor now promises.'); return }
    if (date < todayIso()) { setError('The new delivery date is in the past. Pick today or a later date.'); return }
    if (reason.trim().length < 5) { setError('Write why the date changed (at least 5 characters), e.g. "Vendor delayed dispatch". The requester is told the reason.'); return }
    setBusy(true); setError('')
    try {
      await p2pApi.changePoDeliveryDate(prId, po.po_id, { expected_delivery: date, reason: reason.trim() })
      onDone()
    } catch (err) {
      setError(extractErrorMessages(err, 'Could not change the delivery date.').join(' '))
      setBusy(false)
    }
  }

  return (
    <FormSheet width={560} icon="calendar" title="Change delivery date" subtitle={poLabel(po.po_number, po.tally_po_number)} onClose={close} busy={busy} onSubmit={save}
      footer={<>
        <button type="button" onClick={close} disabled={busy} style={sheetBtn('secondary', SHEET.INK, busy)}>Cancel</button>
        <button type="submit" data-tour="po-redate-save" disabled={busy} style={sheetBtn('primary', SHEET.BLUE, busy)}>{busy ? 'Saving…' : 'Save new date'}</button>
      </>}>
      <div style={{ padding: '20px 24px' }}>
        <SheetError error={error} />
        <SheetSection icon="calendar" title="Delivery date">
          <p style={{ fontSize: 13, color: '#92400e', margin: '0 0 14px' }}>
            {(po.late_days ?? 0) > 0
              ? <>Was due {po.expected_delivery ? formatDate(po.expected_delivery) : '—'} — late by {po.late_days} day{po.late_days === 1 ? '' : 's'}.</>
              : <>Due {po.expected_delivery ? formatDate(po.expected_delivery) : '—'}.</>}
          </p>
          <SheetField label="New delivery date" required hint="The date the vendor now promises. The late tag counts from this date.">
            <DateField value={date} onChange={setDate} placeholder="Pick a date" style={{ maxWidth: 200 }} />
          </SheetField>
          <SheetField label="Reason" required style={{ marginTop: 14 }} hint="At least 5 characters. Saved in the requisition history and sent to the requester.">
            <textarea value={reason} onChange={(e) => setReason(e.target.value)} rows={3} placeholder="e.g. Vendor delayed dispatch — material arriving from their supplier next week"
              style={{ ...sheetInput, minHeight: 72, resize: 'vertical' }} />
          </SheetField>
        </SheetSection>
      </div>
    </FormSheet>
  )
}
