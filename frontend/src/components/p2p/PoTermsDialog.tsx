'use client'

// PO terms pages (owner, 2026-12-01): the two pages of the company PO (commercial terms; force majeure, cancellation,
// acceptance, general terms) that go behind the Tally PO Accounts uploaded. Starts from the company's
// standard terms (kept in Procurement > Settings); the PO's buyer (or the Purchase head / Accounts) changes any value for this PO only. "Save & download
// PDF" gives the Tally PO + these two pages as one file.
//
// Buyer terms step (owner, 2026-12-02): Accounts' upload waits here. The buyer opens the dialog ("Add terms pages"), checks the
// values (Payment terms and Delivery are prefilled from the quote and the delivery days) and clicks "Save & send for approval":
// the terms lock and the PO goes to the approvers. Once sent, or for a viewer who may not edit, the fields are read-only and say why.
import { useEffect, useState } from 'react'
import { poTermsApi, type PoTermsField, type PoTermsState } from '@/lib/api'
import { extractErrorMessages } from '@/lib/validation'
import { downloadBlob } from '@/lib/reports/download'
import { formatDateTime } from '@/lib/format'
import { poDisplay, poLabel } from '@/components/p2p/PoNo'
import ConfirmDialog from '@/components/erp/ConfirmDialog'
import { FormSheet, SheetColumns, SheetSection, SheetIcon, SheetError, SHEET, sheetBtn, sheetInput, sheetLabel, sheetHint } from '@/components/shared/FormSheet'

export default function PoTermsDialog({ poId, onClose, onSaved }: { poId: number; onClose: () => void; onSaved?: () => void }) {
  const [state, setState] = useState<PoTermsState | null>(null)
  const [fields, setFields] = useState<Record<string, string>>({})
  const [sections, setSections] = useState<Record<string, string>>({})
  const [busy, setBusy] = useState<'' | 'save' | 'pdf' | 'submit'>('')
  const [confirmSend, setConfirmSend] = useState(false)
  const [error, setError] = useState('')
  const [notice, setNotice] = useState('')

  useEffect(() => {
    let alive = true
    poTermsApi.get(poId)
      .then((s) => {
        if (!alive) return
        setState(s)
        setFields(Object.fromEntries(s.fields.map((f) => [f.key, f.value])))
        setSections(Object.fromEntries(s.sections.map((f) => [f.key, f.value])))
      })
      .catch((err) => { if (alive) setError(extractErrorMessages(err, 'Could not open the terms pages of this PO.').join(' ')) })
    return () => { alive = false }
  }, [poId])

  const close = () => { if (!busy) onClose() }
  const save = async (thenPdf: boolean) => {
    setBusy(thenPdf ? 'pdf' : 'save'); setError(''); setNotice('')
    try {
      const s = await poTermsApi.save(poId, { fields, sections })
      setState(s)
      onSaved?.()
      if (thenPdf) {
        if (!s.has_document) { setNotice('Saved. The PDF can be downloaded once Accounts upload the Tally PO.'); return }
        downloadBlob(await poTermsApi.pdf(poId), `${poDisplay(s.po_number, s.tally_po_number).replace(/\//g, '-')} with terms.pdf`)
        setNotice('Saved. The PDF (Tally PO + terms pages) was downloaded.')
      } else {
        setNotice('Saved.')
      }
    } catch (err) {
      setError(extractErrorMessages(err, 'Could not save the terms pages.').join(' '))
    } finally {
      setBusy('')
    }
  }

  // Server decides (can_edit / can_submit); an older server that does not send them leaves the dialog editable as before.
  const canEdit = state ? state.can_edit !== false : false
  const canSubmit = !!state?.can_submit
  const lockedReason = state && !canEdit ? (state.locked_reason || 'The terms of this PO can no longer be changed.') : ''
  const roStyle = canEdit ? {} : { background: '#f8f8f6' }

  const submit = async () => {
    setConfirmSend(false)
    setBusy('submit'); setError(''); setNotice('')
    try {
      const s = await poTermsApi.submit(poId, { fields, sections })
      setState(s)
      onSaved?.()
      onClose()
    } catch (err) {
      setError(extractErrorMessages(err, 'Could not save the terms pages and send the PO for approval.').join(' '))
    } finally {
      setBusy('')
    }
  }

  const downloadOnly = async () => {
    if (!state) return
    setBusy('pdf'); setError(''); setNotice('')
    try {
      downloadBlob(await poTermsApi.pdf(poId), `${poDisplay(state.po_number, state.tally_po_number).replace(/\//g, '-')} with terms.pdf`)
      setNotice('The PDF (Tally PO + terms pages) was downloaded.')
    } catch (err) {
      setError(extractErrorMessages(err, 'Could not prepare the PDF.').join(' '))
    } finally {
      setBusy('')
    }
  }

  // Page 2 = commercial terms (all fields + the page-2 sections), page 3 = general terms. An older server without `page`: only general terms is page 3.
  const sectionPage = (s: { key: string; page?: number }) => s.page ?? (s.key === 'general_terms' ? 3 : 2)
  const page2Sections = (state?.sections || []).filter((s) => sectionPage(s) === 2)
  const page3Sections = (state?.sections || []).filter((s) => sectionPage(s) === 3)
  const sectionBox = (f: PoTermsField) => (
    <div key={f.key} style={{ marginBottom: 12 }}>
      <label style={sheetLabel}>{f.label}</label>
      <textarea value={sections[f.key] ?? ''} onChange={(e) => setSections((s) => ({ ...s, [f.key]: e.target.value }))} readOnly={!canEdit} rows={f.key === 'general_terms' ? 10 : 4}
        aria-label={f.label} style={{ ...sheetInput, minHeight: 80, resize: 'vertical', ...roStyle }} />
      {f.numbered && <p style={{ ...sheetHint, marginTop: 4 }}>One clause per line - each line is numbered 01., 02. on the page</p>}
    </div>
  )

  const input = (key: string, value: string, long: boolean | undefined, set: (k: string, v: string) => void, label: string) => (
    <div key={key} style={{ minWidth: 0, gridColumn: long ? '1 / -1' : undefined }}>
      <label style={sheetLabel}>{label}</label>
      {long
        ? <textarea value={value} onChange={(e) => set(key, e.target.value)} readOnly={!canEdit} rows={3} aria-label={label} style={{ ...sheetInput, minHeight: 64, resize: 'vertical', ...roStyle }} />
        : <input value={value} onChange={(e) => set(key, e.target.value)} readOnly={!canEdit} aria-label={label} style={{ ...sheetInput, ...roStyle }} />}
    </div>
  )

  return (
    <FormSheet width={1160} icon="list" title={canSubmit ? 'Add terms pages' : 'PO terms pages'} subtitle={state ? `${poLabel(state.po_number, state.tally_po_number)}${state.vendor_name ? ` · ${state.vendor_name}` : ''}` : 'Loading…'}
      onClose={close} busy={!!busy}
      footer={<>
        <button type="button" onClick={close} disabled={!!busy} style={sheetBtn('secondary', SHEET.INK, !!busy)}>{canEdit ? 'Cancel' : 'Close'}</button>
        {state && !canEdit && state.has_document && (
          <button type="button" onClick={downloadOnly} disabled={!!busy} style={sheetBtn('secondary', SHEET.BLUE, !!busy)}>{busy === 'pdf' ? 'Preparing PDF…' : 'Download PDF'}</button>
        )}
        {canEdit && (
          <button type="button" onClick={() => save(false)} disabled={!!busy || !state} style={sheetBtn('secondary', SHEET.BLUE, !!busy || !state)}>{busy === 'save' ? 'Saving…' : canSubmit ? 'Save (not sent yet)' : 'Save'}</button>
        )}
        {canEdit && !canSubmit && (
          <button type="button" data-tour="po-terms-save-pdf" onClick={() => save(true)} disabled={!!busy || !state} style={sheetBtn('primary', SHEET.BLUE, !!busy || !state)}>
            <SheetIcon name="check" size={16} />{busy === 'pdf' ? 'Preparing PDF…' : 'Save & download PDF'}
          </button>
        )}
        {canSubmit && (
          <button type="button" data-tour="po-terms-submit" onClick={() => setConfirmSend(true)} disabled={!!busy || !state} style={sheetBtn('primary', SHEET.BLUE, !!busy || !state)}>
            <SheetIcon name="check" size={16} />{busy === 'submit' ? 'Sending…' : 'Save & send for approval'}
          </button>
        )}
      </>}>
      <ConfirmDialog open={confirmSend} danger={false} title="Save the terms and send the PO for approval?"
        message="The terms lock once sent; the PO then goes to the approvers."
        confirmLabel="Save & send" onConfirm={submit} onCancel={() => setConfirmSend(false)} />
      <SheetColumns
        left={<>
          <SheetError error={error} />
          {lockedReason && <div role="status" data-tour="po-terms-locked" style={{ padding: '10px 14px', marginBottom: 14, borderRadius: 10, background: 'rgba(245,158,11,0.10)', border: '1px solid rgba(245,158,11,0.35)', color: '#92400e', fontSize: 13 }}>{lockedReason}</div>}
          {canSubmit && <div role="status" style={{ padding: '10px 14px', marginBottom: 14, borderRadius: 10, background: 'rgba(37,99,235,0.07)', border: '1px solid rgba(37,99,235,0.2)', color: '#1e3a8a', fontSize: 13 }}>Accounts uploaded the Tally PO. Check the two terms pages, then Save &amp; send for approval - the terms lock once sent. Payment terms and Delivery are filled from the vendor&apos;s quote and the delivery days; change them if needed.</div>}
          {notice && <div role="status" style={{ padding: '10px 14px', marginBottom: 14, borderRadius: 10, background: 'rgba(22,163,74,0.08)', border: '1px solid rgba(22,163,74,0.25)', color: '#166534', fontSize: 13 }}>{notice}</div>}
          <SheetSection icon="list" title="Page 2 — Commercial Terms and Conditions">
            {!state ? <p style={sheetHint}>Loading…</p> : (
              <>
                <div data-tour="po-terms-page2-fields" style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 12, marginBottom: 12 }}>
                  {state.fields.map((f) => input(f.key, fields[f.key] ?? '', f.long, (k, v) => setFields((s) => ({ ...s, [k]: v })), f.label))}
                </div>
                {page2Sections.map(sectionBox)}
              </>
            )}
            {canEdit && <p style={sheetHint}>Starts from the company&apos;s standard PO terms. Changes here apply to this PO only. A blank field is left off the page. Write one item per line in long fields.</p>}
          </SheetSection>
        </>}
        right={<>
          <SheetSection icon="list" title="Page 3 — General Terms">
            {!state ? <p style={sheetHint}>Loading…</p> : page3Sections.map(sectionBox)}
          </SheetSection>
          {state && (
            <p style={{ ...sheetHint, margin: '0 0 0 4px' }}>
              {state.terms_submitted_at ? `Sent for approval${state.terms_submitted_by_name ? ` by ${state.terms_submitted_by_name}` : ''} on ${formatDateTime(state.terms_submitted_at)}. ` : ''}{state.saved ? `Last saved by ${state.updated_by || '—'}${state.updated_at ? ` on ${formatDateTime(state.updated_at)}` : ''}.` : 'Not saved for this PO yet — showing the company&apos;s standard terms.'}
              {!state.has_document && ' The Tally PO is not uploaded yet: the PDF can be downloaded after Accounts upload it.'}
            </p>
          )}
        </>}
      />
    </FormSheet>
  )
}
