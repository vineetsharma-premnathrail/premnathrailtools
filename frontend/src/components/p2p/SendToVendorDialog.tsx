'use client'

// Send to vendor (owner, 2026-12-01): shows the draft mail first - to the vendor's contact emails, cc the buyer, with the
// Tally PO + terms pages as one PDF attached - and the buyer may change anything before Send. Only for an approved PO;
// the mail goes from the buyer's own mailbox and is recorded in the requisition history.
import { useEffect, useState } from 'react'
import { p2pApi, poTermsApi, usersApi, type PoVendorMailDraft } from '@/lib/api'
import FileViewDownload from '@/components/shared/FileViewDownload'
import { DirectoryUser } from '@/types'
import SearchableSelect from '@/components/erp/SearchableSelect'
import { extractErrorMessages, isValidEmail } from '@/lib/validation'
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
  // CC people of any department, picked by name (owner, 2026-12-03); their emails go into Cc.
  const [people, setPeople] = useState<DirectoryUser[]>([])
  // Requisition line files ticked to go with the PO (all ticked at first).
  const [fileIds, setFileIds] = useState<number[]>([])

  useEffect(() => {
    usersApi.directory().then((all) => setPeople([...all].sort((a, b) => (a.department || '').localeCompare(b.department || '') || a.name.localeCompare(b.name)))).catch(() => setPeople([]))
  }, [])

  useEffect(() => {
    let alive = true
    poTermsApi.mailDraft(poId)
      .then((d) => { if (!alive) return; setDraft(d); setTo(d.to.join(', ')); setCc(d.cc.join(', ')); setSubject(d.subject); setBody(d.body); setFileIds((d.line_files || []).map((f) => f.id)) })
      .catch((err) => { if (alive) setError(extractErrorMessages(err, 'Could not prepare the mail.').join(' ')) })
    return () => { alive = false }
  }, [poId])

  const close = () => { if (!busy) onClose() }
  const send = async () => {
    const toList = split(to)
    const ccList = split(cc)
    const bad = [...toList, ...ccList].find((x) => !isValidEmail(x))
    if (!toList.length) { setError('Add at least one vendor email in To. If the vendor has none, add it on the vendor (Procurement › Vendors › Edit › Contact persons).'); return }
    if (bad) { setError(`'${bad}' is not a valid email address — correct it (name@company.com) or remove it.`); return }
    if (!subject.trim() || !body.trim()) { setError('Write a subject and a message before sending.'); return }
    setBusy('send'); setError('')
    try {
      await poTermsApi.sendMail(poId, { to: toList, cc: ccList, subject: subject.trim(), body: body.trim(), line_file_ids: fileIds })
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
          <SheetField label="To" required hint="Pick the vendor's saved contacts (Procurement › Vendors), or type more email addresses separated by commas.">
            <div>
              {!!draft?.vendor_contacts?.length && (
                <div style={{ marginBottom: 6 }}>
                  <SearchableSelect value="" ariaLabel="Add a vendor contact to To"
                    onChange={(v) => { if (v && !split(to).some((e) => e.toLowerCase() === v.toLowerCase())) setTo((cur) => [...split(cur), v].join(', ')) }}
                    options={draft.vendor_contacts.filter((c) => !split(to).some((e) => e.toLowerCase() === c.email.toLowerCase()))
                      .map((c) => ({ value: c.email, label: c.name, description: c.email }))}
                    placeholder={draft.vendor_contacts.every((c) => split(to).some((e) => e.toLowerCase() === c.email.toLowerCase()))
                      ? 'All saved vendor contacts are added' : 'Add a saved vendor contact…'} />
                </div>
              )}
              <input value={to} onChange={(e) => setTo(e.target.value)} aria-label="To" style={sheetInput} />
            </div>
          </SheetField>
          <SheetField label="Cc" style={{ marginTop: 12 }} hint="Pick people by name, or type email addresses separated by commas.">
            <div>
            <div style={{ marginBottom: 6 }}>
              <SearchableSelect value="" ariaLabel="Add a person to Cc"
                onChange={(v) => { const u = people.find((x) => String(x.id) === v); if (u?.email && !split(cc).some((e) => e.toLowerCase() === u.email.toLowerCase())) setCc((cur) => [...split(cur), u.email].join(', ')) }}
                options={people.filter((u) => u.email && !split(cc).some((e) => e.toLowerCase() === u.email.toLowerCase()))
                  .map((u) => ({ value: String(u.id), label: u.name, description: [u.designation, u.department].filter(Boolean).join(' · ') || undefined, group: u.department || 'No department' }))}
                placeholder="Search a person of any department…" />
            </div>
            <input value={cc} onChange={(e) => setCc(e.target.value)} aria-label="Cc" style={sheetInput} />
            </div>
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
            {draft?.has_document && (
              <FileViewDownload hideName file={{ id: poId, filename: draft.attachment, content_type: 'application/pdf' }} getBlob={() => poTermsApi.pdf(poId)} />
            )}
          </div>
          <p style={sheetHint}>The Tally PO followed by the two terms pages, as one PDF.</p>
          {!!draft?.line_files?.length && (
            <div style={{ marginTop: 12 }}>
              <span style={{ fontSize: 12.5, fontWeight: 600, color: SHEET.INK }}>Requisition line files</span>
              {draft.line_files.map((f) => (
                <label key={f.id} style={{ display: 'flex', alignItems: 'center', gap: 8, fontSize: 13, marginTop: 6, cursor: 'pointer' }}>
                  <input type="checkbox" checked={fileIds.includes(f.id)} onChange={(e) => setFileIds((cur) => (e.target.checked ? [...cur, f.id] : cur.filter((x) => x !== f.id)))} />
                  <span style={{ flex: 1, minWidth: 0 }}>{f.name}{f.size ? <span style={{ color: SHEET.MUTED }}> · {f.size >= 1048576 ? `${(f.size / 1048576).toFixed(1)} MB` : `${Math.max(1, Math.round(f.size / 1024))} KB`}</span> : null}</span>
                  {draft.p2p_request_id != null && (
                    <span onClick={(e) => e.preventDefault()}>
                      <FileViewDownload compact hideName file={{ id: f.id, filename: f.name, size: f.size }}
                        getBlob={() => p2pApi.getAttachmentBlob(draft.p2p_request_id as number, f.id)}
                        getPreviewUrl={() => p2pApi.previewAttachment(draft.p2p_request_id as number, f.id)} />
                    </span>
                  )}
                </label>
              ))}
              <p style={sheetHint}>Drawings / specs on the PO&apos;s lines. Ticked files go with the PO; the mail carries about 3 MB in all - what doesn&apos;t fit is named in the history to send separately.</p>
            </div>
          )}
        </SheetSection>
      </div>
    </FormSheet>
  )
}
