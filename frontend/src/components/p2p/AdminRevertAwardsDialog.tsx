'use client'

// Revert awards (owner, 2026-12-04): ADMIN ONLY, at any stage and without approval - also after Send to Accounts
// or after a PO was made. The vendors' live POs are cancelled, they are taken back from Accounts and their awards are
// cleared, so the RFQ's purchaser can record quotes, add a new vendor and award again. A PO with goods received or a bill
// still blocks; the server says which one and what to do.

import { useEffect, useState } from 'react'
import { rfqApi } from '@/lib/api'
import { RFQ, SendToAccountsVendor } from '@/types'
import { FormSheet, SheetSection, SheetIcon, SheetError, Req, SHEET, sheetBtn, sheetInput, sheetLabel, sheetHint } from '@/components/shared/FormSheet'
import { extractErrorMessages } from '@/lib/validation'

const MIN_REASON = 10

export default function AdminRevertAwardsDialog({ rfq, onClose, onDone }: {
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
        const list = p.vendors.filter((v) => !!v.already_sent || v.lines.some((l) => l.awarded_qty > 0)).sort((a, b) => a.vendor_name.localeCompare(b.vendor_name))
        setVendors(list)
        setPicked(list.map((v) => v.vendor_quotation_id))
      })
      .catch((err) => { if (alive) { setVendors([]); setError(extractErrorMessages(err, 'Could not load the awarded vendors of this RFQ. Reload the page and try again.')) } })
    return () => { alive = false }
  }, [rfq.id])

  const close = () => { if (!busy) onClose() }
  const reasonOk = reason.trim().length >= MIN_REASON
  const can = !busy && picked.length > 0 && reasonOk
  const anySent = (vendors || []).some((v) => picked.includes(v.vendor_quotation_id) && !!v.already_sent)

  const save = async () => {
    if (!reasonOk) { setError(`Write the reason (at least ${MIN_REASON} characters) — the purchaser and Accounts read it, and it is kept on the RFQ's history.`); return }
    if (!picked.length) { setError('Tick at least one vendor whose award is reverted.'); return }
    setBusy(true); setError('')
    try {
      onDone(await rfqApi.adminRevertAwards(rfq.id, { reason: reason.trim(), vendor_quotation_ids: picked }))
    } catch (err) {
      setError(extractErrorMessages(err, 'Could not revert the awards. Try again.'))
      setBusy(false)
    }
  }

  return (
    <FormSheet width={620} icon="undo" iconColor="#b91c1c" title="Revert awards (admin)" tour="rfq-admin-revert-sheet"
      subtitle={`${rfq.rfq_number} — clears the awards at any stage, without approval. ${rfq.buyer_name || 'The purchaser'} can then record quotes, add a new vendor and award again.`}
      onClose={close} busy={busy}
      footer={<>
        <button type="button" onClick={close} disabled={busy} style={sheetBtn('secondary', SHEET.INK, busy)}>Cancel</button>
        <button type="button" data-tour="rfq-admin-revert-submit" onClick={save} disabled={!can} style={sheetBtn('primary', '#b91c1c', !can)}>
          <SheetIcon name="undo" size={16} />{busy ? 'Reverting…' : 'Revert awards'}
        </button>
      </>}>
      <div style={{ padding: '20px 24px' }}>
        <SheetError error={error} />
        <SheetSection icon="building" title="Vendors to revert">
          {vendors === null && <p style={{ fontSize: 13, color: SHEET.MUTED, margin: 0 }}>Loading…</p>}
          {vendors !== null && vendors.length === 0 && !error && (
            <p style={{ fontSize: 13, color: SHEET.MUTED, margin: 0 }}>Nothing is awarded on this RFQ, so there is nothing to revert.</p>
          )}
          <div style={{ display: 'flex', flexDirection: 'column', gap: 6 }}>
            {(vendors || []).map((v) => {
              const n = v.lines.filter((l) => l.awarded_qty > 0).length
              return (
                <label key={v.vendor_quotation_id} style={{ display: 'flex', alignItems: 'center', gap: 10, padding: '8px 10px', borderRadius: 10, border: `1px solid ${SHEET.LINE}`, cursor: 'pointer' }}>
                  <input type="checkbox" checked={picked.includes(v.vendor_quotation_id)} disabled={busy}
                    onChange={() => setPicked((p) => (p.includes(v.vendor_quotation_id) ? p.filter((x) => x !== v.vendor_quotation_id) : [...p, v.vendor_quotation_id]))} />
                  <span style={{ fontSize: 13.5, fontWeight: 600, color: SHEET.INK }}>{v.vendor_name}
                    <span style={{ fontWeight: 400, color: SHEET.MUTED, fontSize: 12 }}> · {n} awarded line{n === 1 ? '' : 's'}{v.already_sent ? ' · with Accounts' : ''}</span>
                  </span>
                </label>
              )
            })}
          </div>
          {anySent && (
            <p style={{ ...sheetHint, color: '#b91c1c' }}>
              A vendor with Accounts is taken back and any PO made for it is cancelled (also an approved one — the Partners are told). Cancel the Tally PO in Tally too.
            </p>
          )}
          <p style={sheetHint}>A PO with goods received, a vendor bill, a payment or a bank guarantee can&apos;t be cancelled this way; the server will say which one — Accounts short-close it instead.</p>
        </SheetSection>
        <SheetSection icon="chat" title="Reason">
          <label htmlFor="admin-revert-reason" style={sheetLabel}>Why are the awards reverted? <Req /></label>
          <textarea id="admin-revert-reason" value={reason} onChange={(e) => setReason(e.target.value)} rows={3} disabled={busy} style={{ ...sheetInput, height: 'auto', resize: 'vertical' }}
            placeholder="e.g. Wrong vendor awarded by mistake; purchaser to choose again" />
        </SheetSection>
      </div>
    </FormSheet>
  )
}
