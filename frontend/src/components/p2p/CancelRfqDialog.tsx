'use client'

// Cancel a sent RFQ (2026-12-10): a reason (kept on the RFQ and the requisition history); its lines are free for a new
// RFQ. Once awards are saved or a vendor is with Accounts only an admin may still cancel, with a second written reason
// ("Reason for admin override", audited) - the awards are cleared and the vendors taken back. Refused once a PO exists.
import { useState } from 'react'
import { p2pRecordActionsApi } from '@/lib/p2pRecordActionsApi'
import { extractErrorMessages } from '@/lib/validation'
import { FormSheet, SheetSection, SheetError, SheetField, SHEET, sheetBtn, sheetInput } from '@/components/shared/FormSheet'

export default function CancelRfqDialog({ rfq, adminOverride, onClose, onDone }: {
  rfq: { id: number; rfq_number: string }
  /** Awards saved / a vendor with Accounts: the admin must also give an override reason. */
  adminOverride: boolean
  onClose: () => void
  onDone: () => void
}) {
  const [reason, setReason] = useState('')
  const [override, setOverride] = useState('')
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState<string | string[]>('')
  const close = () => { if (!busy) onClose() }

  const save = async () => {
    if (reason.trim().length < 5) { setError('Write why the RFQ is cancelled (at least 5 characters).'); return }
    if (adminOverride && override.trim().length < 10) { setError('Write the reason for the admin override (at least 10 characters) — it is recorded in the audit log.'); return }
    setBusy(true); setError('')
    try {
      await p2pRecordActionsApi.cancelRfq(rfq.id, { reason: reason.trim(), override_reason: adminOverride ? override.trim() : null })
      onDone()
    } catch (err) {
      setError(extractErrorMessages(err, `Could not cancel RFQ ${rfq.rfq_number}.`))
      setBusy(false)
    }
  }

  return (
    <FormSheet width={580} icon="alert" iconColor="#DC2626" title={adminOverride ? 'Cancel RFQ (admin)' : 'Cancel RFQ'}
      subtitle={`${rfq.rfq_number} — no more quotes or awards on it; its requisition lines can go on a new RFQ. Vendors are not emailed.`}
      onClose={close} busy={busy} onSubmit={save}
      footer={<>
        <button type="button" onClick={close} disabled={busy} style={sheetBtn('secondary', SHEET.INK, busy)}>Keep RFQ</button>
        <button type="submit" data-tour="rfq-cancel-save" disabled={busy} style={sheetBtn('primary', '#DC2626', busy)}>{busy ? 'Cancelling…' : 'Cancel RFQ'}</button>
      </>}>
      <div style={{ padding: '20px 24px' }}>
        <SheetError error={error} />
        <SheetSection icon="alert" title="Why">
          <SheetField label="Reason" required hint="At least 5 characters. Kept on the RFQ and the requisition history; the purchaser is told.">
            <textarea value={reason} onChange={(e) => setReason(e.target.value)} rows={3} placeholder="e.g. Requirement changed — a new specification is coming"
              style={{ ...sheetInput, minHeight: 72, resize: 'vertical' }} />
          </SheetField>
          {adminOverride && (
            <SheetField label="Reason for admin override" required style={{ marginTop: 14 }}
              hint="Awards are saved (or a vendor is with Accounts), so a normal user can't cancel. The awards are cleared and the vendors taken back. At least 10 characters, recorded in the audit log.">
              <textarea value={override} onChange={(e) => setOverride(e.target.value)} rows={2}
                style={{ ...sheetInput, minHeight: 56, resize: 'vertical' }} />
            </SheetField>
          )}
        </SheetSection>
      </div>
    </FormSheet>
  )
}
