'use client'

// PO terms pages (owner, 2026-12-01): the two pages of the company PO (commercial terms; force majeure, cancellation,
// acceptance, general terms) that go behind the Tally PO Accounts uploaded. Starts from Procurement > Settings >
// PO terms pages; the PO's buyer (or the Purchase head / Accounts) changes any value for this PO only. "Save & download
// PDF" gives the Tally PO + these two pages as one file.
import { useEffect, useState } from 'react'
import { poTermsApi, type PoTermsState } from '@/lib/api'
import { extractErrorMessages } from '@/lib/validation'
import { downloadBlob } from '@/lib/reports/download'
import { formatDateTime } from '@/lib/format'
import { FormSheet, SheetColumns, SheetSection, SheetIcon, SheetError, SHEET, sheetBtn, sheetInput, sheetLabel, sheetHint } from '@/components/shared/FormSheet'

export default function PoTermsDialog({ poId, onClose, onSaved }: { poId: number; onClose: () => void; onSaved?: () => void }) {
  const [state, setState] = useState<PoTermsState | null>(null)
  const [fields, setFields] = useState<Record<string, string>>({})
  const [sections, setSections] = useState<Record<string, string>>({})
  const [busy, setBusy] = useState<'' | 'save' | 'pdf'>('')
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
        downloadBlob(await poTermsApi.pdf(poId), `${s.po_number.replace(/\//g, '-')} with terms.pdf`)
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

  const input = (key: string, value: string, long: boolean | undefined, set: (k: string, v: string) => void, label: string) => (
    <div key={key} style={{ minWidth: 0, gridColumn: long ? '1 / -1' : undefined }}>
      <label style={sheetLabel}>{label}</label>
      {long
        ? <textarea value={value} onChange={(e) => set(key, e.target.value)} rows={3} aria-label={label} style={{ ...sheetInput, minHeight: 64, resize: 'vertical' }} />
        : <input value={value} onChange={(e) => set(key, e.target.value)} aria-label={label} style={sheetInput} />}
    </div>
  )

  return (
    <FormSheet width={1160} icon="list" title="PO terms pages" subtitle={state ? `${state.po_number}${state.vendor_name ? ` · ${state.vendor_name}` : ''}` : 'Loading…'}
      onClose={close} busy={!!busy}
      footer={<>
        <button type="button" onClick={close} disabled={!!busy} style={sheetBtn('secondary', SHEET.INK, !!busy)}>Close</button>
        <button type="button" onClick={() => save(false)} disabled={!!busy || !state} style={sheetBtn('secondary', SHEET.BLUE, !!busy || !state)}>{busy === 'save' ? 'Saving…' : 'Save'}</button>
        <button type="button" data-tour="po-terms-save-pdf" onClick={() => save(true)} disabled={!!busy || !state} style={sheetBtn('primary', SHEET.BLUE, !!busy || !state)}>
          <SheetIcon name="check" size={16} />{busy === 'pdf' ? 'Preparing PDF…' : 'Save & download PDF'}
        </button>
      </>}>
      <SheetColumns
        left={<>
          <SheetError error={error} />
          {notice && <div role="status" style={{ padding: '10px 14px', marginBottom: 14, borderRadius: 10, background: 'rgba(22,163,74,0.08)', border: '1px solid rgba(22,163,74,0.25)', color: '#166534', fontSize: 13 }}>{notice}</div>}
          <SheetSection icon="list" title="Page 2 — Commercial terms and conditions">
            {!state ? <p style={sheetHint}>Loading…</p> : (
              <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 12 }}>
                {state.fields.map((f) => input(f.key, fields[f.key] ?? '', f.long, (k, v) => setFields((s) => ({ ...s, [k]: v })), f.label))}
              </div>
            )}
            <p style={sheetHint}>Starts from Procurement › Settings › PO terms pages. Changes here apply to this PO only. A blank field is left off the page. Write one item per line in long fields.</p>
          </SheetSection>
        </>}
        right={<>
          <SheetSection icon="list" title="Page 3 — Terms">
            {state?.sections.map((f) => (
              <div key={f.key} style={{ marginBottom: 12 }}>
                <label style={sheetLabel}>{f.label}</label>
                <textarea value={sections[f.key] ?? ''} onChange={(e) => setSections((s) => ({ ...s, [f.key]: e.target.value }))} rows={f.key === 'general_terms' ? 10 : 4}
                  aria-label={f.label} style={{ ...sheetInput, minHeight: 80, resize: 'vertical' }} />
              </div>
            ))}
            <p style={sheetHint}>One clause per line — each line is numbered on the page.</p>
          </SheetSection>
          {state && (
            <p style={{ ...sheetHint, margin: '0 0 0 4px' }}>
              {state.saved ? `Last saved by ${state.updated_by || '—'}${state.updated_at ? ` on ${formatDateTime(state.updated_at)}` : ''}.` : 'Not saved for this PO yet — showing the Settings template.'}
              {!state.has_document && ' The Tally PO is not uploaded yet: the PDF can be downloaded after Accounts upload it.'}
            </p>
          )}
        </>}
      />
    </FormSheet>
  )
}
