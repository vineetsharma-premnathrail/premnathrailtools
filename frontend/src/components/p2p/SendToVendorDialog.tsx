'use client'

// Send to vendor (owner, 2026-12-01): shows the draft mail first - to the vendor's contact emails, cc the buyer, with the
// Tally PO + terms pages as one PDF attached - and the buyer may change anything before Send. Only for an approved PO;
// the mail goes from the buyer's own mailbox and is recorded in the requisition history.
import { useEffect, useState } from 'react'
import { poTermsApi, type PoVendorMailDraft } from '@/lib/api'
import { extractErrorMessages, isValidEmail } from '@/lib/validation'
import { downloadBlob } from '@/lib/reports/download'
import { formatDateTime } from '@/lib/format'
import { FormSheet, SheetSection, SheetIcon, SheetError, SheetField, SHEET, sheetBtn, sheetInput, sheetHint } from '@/components/shared/FormSheet'

const split = (s: string) => s.split(/[,;\s]+/).map((x) => x.trim()).filter(Boolean)

export default function SendToVendorDialog({ poId, poNumber, onClose, onSent }: { poId: number; poNumber: string; onClose: () => void; onSent: () => void }) {
  const [draft, setDraft] = useState<PoVendorMailDraft | null>(null)
  const [to, setTo] = useState('')
  const [cc, setCc] = useState('')
  const [subject, setSubject] = useState('')
  const [body, setBody] = useState('')
  const [busy, setBusy] = useState<'' | 'send' | 'pdf'>('')
  const [error, setError] = useState('')

  useEffect(() => {
    let alive = true
    poTermsApi.mailDraft(poId)
      .then((d) => { if (!alive) return; setDraft(d); setTo(d.to.join(', ')); setCc(d.cc.join(', ')); setSubject(d.subject); setBody(d.body) })
      .catch((err) => { if (alive) setError(extractErrorMessages(err, 'Could not prepare the mail.').join(' ')) })
    return () => { alive = false }
  }, [poId])

  const close = () => { if (!busy) onClose() }
  const preview = async () => {
    setBusy('pdf'); setError('')
    try { downloadBlob(await poTermsApi.pdf(poId), draft?.attachment || `${poNumber.replace(/\//g, '-')} with terms.pdf`) }
    catch (err) { setError(extractErrorMessages(err, 'Could not prepare the PDF.').join(' ')) }
    finally { setBusy('') }
  }
  const send = async () => {
    const toList = split(to)
    const ccList = split(cc)
    const bad = [...toList, ...ccList].find((x) => !isValidEmail(x))
    if (!toList.length) { setError('Add at least one vendor email in To. If the vendor has none, add it on the vendor (Procurement › Vendors › Edit › Contact persons).'); return }
    if (bad) { setError(`'${bad}' is not a valid email address — correct it (name@company.com) or remove it.`); return }
    if (!subject.trim() || !body.trim()) { setError('Write a subject and a message before sending.'); return }
    setBusy('send'); setError('')
    try {
      await poTermsApi.sendMail(poId, { to: toList, cc: ccList, subject: subject.trim(), body: body.trim() })
      onSent()
    } catch (err) {
      setError(extractErrorMessages(err, 'The mail could not be sent.').join(' '))
      setBusy('')
    }
  }

  const blocked = draft && (!draft.approved ? 'This PO is not approved yet — it can be sent to the vendor only after its final approval.'
    : !draft.has_document ? 'Accounts have not uploaded the Tally PO yet.' : '')

  return (
    <FormSheet width={760} icon="clip" title="Send PO to vendor" subtitle={poNumber} onClose={close} busy={!!busy} onSubmit={send}
      footer={<>
        <button type="button" onClick={close} disabled={!!busy} style={sheetBtn('secondary', SHEET.INK, !!busy)}>Cancel</button>
        <button type="submit" data-tour="po-send-vendor-send" disabled={!!busy || !draft || !!blocked} title={blocked || undefined}
          style={sheetBtn('primary', SHEET.BLUE, !!busy || !draft || !!blocked)}><SheetIcon name="check" size={16} />{busy === 'send' ? 'Sending…' : 'Send'}</button>
      </>}>
      <div style={{ padding: '20px 24px' }}>
        <SheetError error={error || (blocked ? blocked : '')} />
        {draft?.sent_to_vendor_at && (
          <p style={{ ...sheetHint, margin: '0 0 12px', color: '#92400e' }}>Already sent on {formatDateTime(draft.sent_to_vendor_at)} — sending again mails the vendor a second time.</p>
        )}
        <SheetSection icon="user" title="Mail">
          <SheetField label="To" required hint="The vendor's contact emails (Procurement › Vendors). Separate addresses with commas.">
            <input value={to} onChange={(e) => setTo(e.target.value)} aria-label="To" style={sheetInput} />
          </SheetField>
          <SheetField label="Cc" style={{ marginTop: 12 }}>
            <input value={cc} onChange={(e) => setCc(e.target.value)} aria-label="Cc" style={sheetInput} />
          </SheetField>
          <SheetField label="Subject" required style={{ marginTop: 12 }}>
            <input value={subject} onChange={(e) => setSubject(e.target.value)} aria-label="Subject" style={sheetInput} />
          </SheetField>
          <SheetField label="Message" required style={{ marginTop: 12 }} hint="Sent from your own mailbox; the vendor's reply comes to you.">
            <textarea value={body} onChange={(e) => setBody(e.target.value)} rows={12} aria-label="Message" style={{ ...sheetInput, minHeight: 220, resize: 'vertical' }} />
          </SheetField>
        </SheetSection>
        <SheetSection icon="clip" title="Attachment">
          <div style={{ display: 'flex', alignItems: 'center', gap: 10, flexWrap: 'wrap', fontSize: 13 }}>
            <span>{draft?.attachment || '…'}</span>
            <button type="button" onClick={preview} disabled={!!busy || !draft?.has_document} style={sheetBtn('secondary', SHEET.BLUE, !!busy || !draft?.has_document)}>
              {busy === 'pdf' ? 'Preparing…' : 'Download to check'}
            </button>
          </div>
          <p style={sheetHint}>The Tally PO followed by the two terms pages, as one PDF.</p>
        </SheetSection>
      </div>
    </FormSheet>
  )
}
