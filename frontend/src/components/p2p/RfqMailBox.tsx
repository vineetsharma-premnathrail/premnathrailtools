'use client'

// The vendor email on the RFQ form, shown like a mail (owner, 2026-12-03): From, To (the vendors picked), CC,
// Subject and the opening message are shown and editable; the items table, the reply checklist and the terms stay
// fixed (vendors quote against them) and are seen in "Preview full email". The line files go as attachments.
// Nothing is saved here: the page sends subject / message with the vendors (rfqInvitesApi.set).

import { useEffect, useState } from 'react'
import { rfqInvitesApi, RfqMailPreview } from '@/lib/mmPurchasingApi'
import { FormSheet, SHEET, sheetBtn, sheetInput, sheetLabel, sheetHint } from '@/components/shared/FormSheet'
import { extractErrorMessages } from '@/lib/validation'

const row: React.CSSProperties = { display: 'flex', gap: 10, alignItems: 'baseline', padding: '6px 0', borderBottom: `1px solid ${SHEET.LINE}`, fontSize: 13 }
const key: React.CSSProperties = { width: 64, flex: 'none', fontSize: 12, fontWeight: 600, color: SHEET.MUTED }

const kb = (n: number | null | undefined) => (n == null ? '' : n >= 1024 * 1024 ? `${(n / 1024 / 1024).toFixed(1)} MB` : `${Math.max(1, Math.round(n / 1024))} KB`)

export default function RfqMailBox({ prId, lineIds, vendorIds, ccIds, quoteDueDate, inviteMessage, subject, onSubject, intro, onIntro, disabled }: {
  prId: string
  lineIds: number[]
  vendorIds: number[]
  ccIds: number[]
  quoteDueDate: string
  inviteMessage: string
  /** '' = the standard subject / message (kept in step with the quote-by date). */
  subject: string
  onSubject: (v: string) => void
  intro: string
  onIntro: (v: string) => void
  disabled?: boolean
}) {
  const [preview, setPreview] = useState<RfqMailPreview | null>(null)
  const [error, setError] = useState('')
  const [showFull, setShowFull] = useState(false)
  const depKey = JSON.stringify([prId, lineIds, vendorIds, ccIds, quoteDueDate, inviteMessage, subject, intro])

  useEffect(() => {
    if (!prId || !lineIds.length) return  // nothing to show; the render says what to pick
    const t = setTimeout(() => {
      rfqInvitesApi.mailPreview({
        p2p_request_id: Number(prId), pr_item_ids: lineIds, vendor_ids: vendorIds, cc_user_ids: ccIds,
        quote_due_date: quoteDueDate || null, invite_message: inviteMessage.trim() || null,
        mail_subject: subject.trim() || null, mail_intro: intro.trim() || null,
      }).then((p) => { setPreview(p); setError('') })
        .catch((e) => setError(extractErrorMessages(e, 'Could not build the email preview - reload the page.').join(' ')))
    }, 400)
    return () => clearTimeout(t)
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [depKey])

  if (!prId || !lineIds.length) return <p style={sheetHint}>Pick the requisition and tick its lines - the email to the vendors shows here.</p>

  return (
    <div data-tour="rfq-mail-box" style={{ border: `1px solid ${SHEET.LINE}`, borderRadius: 12, padding: '8px 14px 12px', background: '#fff' }}>
      {error && <p role="alert" style={{ fontSize: 12.5, color: '#b91c1c', margin: '6px 0' }}>{error}</p>}
      <div style={row}><span style={key}>From</span><span>{preview ? `${preview.from.name} <${preview.from.email}>` : '…'}</span></div>
      <div style={row}>
        <span style={key}>To</span>
        <span style={{ minWidth: 0 }}>
          {!preview ? '…' : preview.to.length === 0 ? <span style={{ color: SHEET.MUTED }}>No vendor picked yet</span>
            : preview.to.map((v) => <span key={v.name} style={{ display: 'inline-block', marginRight: 10 }}>{v.name}{v.email ? '' : <b style={{ color: '#b91c1c' }}> (no email)</b>}</span>)}
          {preview && preview.to.length > 1 && <span style={{ display: 'block', fontSize: 11.5, color: SHEET.MUTED }}>Each vendor gets their own email - they don&apos;t see each other.</span>}
        </span>
      </div>
      <div style={row}><span style={key}>CC</span><span>{!preview ? '…' : preview.cc.length ? preview.cc.map((c) => c.name).join(', ') : <span style={{ color: SHEET.MUTED }}>Nobody (pick people under CC)</span>}</span></div>

      <label style={{ ...sheetLabel, marginTop: 10 }}>Subject</label>
      <input style={sheetInput} value={subject} disabled={disabled} maxLength={240} onChange={(e) => onSubject(e.target.value)}
        placeholder={preview?.default_subject || 'Request for Quotation'} aria-label="Email subject" />
      <p style={sheetHint}>Blank = the standard subject. The RFQ number is added when it is sent.</p>

      <label style={{ ...sheetLabel, marginTop: 10 }}>Message</label>
      <textarea style={{ ...sheetInput, minHeight: 80, resize: 'vertical', padding: '8px 12px' }} value={intro} disabled={disabled} maxLength={5000}
        onChange={(e) => onIntro(e.target.value)} placeholder={preview?.default_intro || ''} aria-label="Email message" />
      <p style={sheetHint}>Opening lines under &quot;Dear &lt;vendor contact&gt;&quot;. Blank = the standard text. The items, quantities and what to include in the reply are always added below it.</p>

      <div style={{ marginTop: 10 }}>
        <span style={sheetLabel}>Attachments</span>
        {!preview ? <p style={sheetHint}>…</p> : preview.files.length === 0
          ? <p style={sheetHint}>No files on these lines.</p>
          : <ul style={{ margin: '4px 0 0', paddingLeft: 18, fontSize: 12.5 }}>{preview.files.map((f, i) => <li key={i}>{f.name} <span style={{ color: SHEET.MUTED }}>{kb(f.size)}</span></li>)}</ul>}
        {preview?.files_over_limit && <p style={{ ...sheetHint, color: '#b45309' }}>Together these files are over 3 MB - the ones that don&apos;t fit are left out and named in the RFQ history; send them to the vendors separately.</p>}
      </div>

      <button type="button" onClick={() => setShowFull(true)} disabled={!preview} style={{ ...sheetBtn('secondary', SHEET.INK, !preview), marginTop: 12 }}>Preview full email</button>

      {showFull && preview && (
        <FormSheet width={760} icon="doc" title="Email to the vendors" subtitle={preview.subject} onClose={() => setShowFull(false)} busy={false}
          footer={<button type="button" onClick={() => setShowFull(false)} style={sheetBtn('secondary', SHEET.INK, false)}>Close</button>}
          onSubmit={() => setShowFull(false)}>
          <div style={{ padding: '16px 20px' }}>
            <p style={sheetHint}>As the first vendor will see it (each vendor&apos;s copy has their own contact name and terms). The company logo shows in the real email.</p>
            <iframe title="Email preview" sandbox="" srcDoc={preview.html} style={{ width: '100%', height: 560, border: `1px solid ${SHEET.LINE}`, borderRadius: 10, background: '#f1f5f9' }} />
          </div>
        </FormSheet>
      )}
    </div>
  )
}
