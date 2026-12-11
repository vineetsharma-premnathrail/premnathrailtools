'use client'

import { useState } from 'react'
import Select from '@/components/shared/Select'
import DateField from '@/components/erp/DateField'
import { FormSheet, SheetSection, SheetIcon, Req, Optional, SHEET, sheetBtn, sheetInput, sheetLabel, sheetHint } from '@/components/shared/FormSheet'
import { extractErrorMessages } from '@/lib/validation'
import type { DocumentMetaPatch } from '@/lib/orgRecordActionsApi'

/** The describing fields of an uploaded document (company / plant / user). */
export interface DocumentMetaLike {
  document_type: string
  document_name: string
  document_number?: string | null
  issue_date?: string | null
  expiry_date?: string | null
  issuing_authority?: string | null
  description?: string | null
  confidentiality?: string | null
  tags?: string[] | null
  remarks?: string | null
  version?: string | null
  status?: string | null
  filename?: string
}

type Extra = 'description' | 'version' | 'status'
type Form = { document_type: string; document_name: string; document_number: string; issue_date: string; expiry_date: string; issuing_authority: string; description: string; confidentiality: string; tags: string; remarks: string; version: string; status: string }

const toForm = (d: DocumentMetaLike): Form => ({
  document_type: d.document_type || '', document_name: d.document_name || '', document_number: d.document_number || '',
  issue_date: (d.issue_date || '').slice(0, 10), expiry_date: (d.expiry_date || '').slice(0, 10), issuing_authority: d.issuing_authority || '',
  description: d.description || '', confidentiality: d.confidentiality || '', tags: (d.tags || []).join(', '), remarks: d.remarks || '',
  version: d.version || '', status: d.status || '',
})

/**
 * Edit a document's details without replacing the file (2026-12-10). Sends only the changed
 * fields. `locked` (e.g. "verified by HR") shows the lock; an admin may still save with a
 * written reason ("Reason for admin override"), a normal user cannot.
 */
export default function DocumentMetaSheet({ doc, types, confidentialityLevels, extras = [], statuses, locked, isAdmin, onSave, onClose }: {
  doc: DocumentMetaLike
  types: string[]
  confidentialityLevels: string[]
  extras?: Extra[]
  statuses?: string[]
  locked?: string
  isAdmin?: boolean
  onSave: (patch: DocumentMetaPatch) => Promise<void>
  onClose: () => void
}) {
  const start = toForm(doc)
  const [f, setF] = useState<Form>(start)
  const [reason, setReason] = useState('')
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')
  const set = (k: keyof Form, v: string) => setF((x) => ({ ...x, [k]: v }))
  const blocked = !!locked && !isAdmin
  const typeOptions = types.includes(f.document_type) || !f.document_type ? types : [f.document_type, ...types]
  const levelOptions = confidentialityLevels.includes(f.confidentiality) || !f.confidentiality ? confidentialityLevels : [f.confidentiality, ...confidentialityLevels]

  const save = async () => {
    if (!f.document_name.trim()) { setError('Document name is required.'); return }
    if (f.issue_date && f.expiry_date && f.expiry_date < f.issue_date) { setError('The expiry date is before the issue date — correct one of the two dates.'); return }
    const patch: DocumentMetaPatch = {}
    const keys: (keyof Form)[] = ['document_type', 'document_name', 'document_number', 'issue_date', 'expiry_date', 'issuing_authority', 'confidentiality', 'remarks', ...extras]
    for (const k of keys) {
      if (f[k].trim() !== start[k].trim()) (patch as Record<string, unknown>)[k] = f[k].trim() || null
    }
    if (f.tags !== start.tags) patch.tags = f.tags.split(',').map((t) => t.trim()).filter(Boolean)
    if (!Object.keys(patch).length) { onClose(); return }
    if (locked) {
      if (reason.trim().length < 10) { setError('Write the reason for the admin override (at least 10 characters) — it is recorded in the audit log.'); return }
      patch.override_reason = reason.trim()
    }
    setBusy(true); setError('')
    try {
      await onSave(patch)
      onClose()
    } catch (err) {
      setError(extractErrorMessages(err, 'Could not save the document details. Reload the page and try again.').join(' '))
    } finally {
      setBusy(false)
    }
  }

  const field = (label: string, node: React.ReactNode, basis = 220, req = false, optional = false) => (
    <div style={{ flex: `1 1 ${basis}px`, minWidth: Math.min(basis, 160), maxWidth: basis * 1.6 }}>
      <label style={sheetLabel}>{label} {req && <Req />}{optional && <Optional />}</label>
      {node}
    </div>
  )
  const row: React.CSSProperties = { display: 'flex', flexWrap: 'wrap', gap: 12, marginBottom: 14 }

  return (
    <FormSheet width={640} icon="doc" title={locked && isAdmin ? 'Edit document details (admin)' : 'Edit document details'} subtitle={doc.filename || doc.document_name}
      onClose={onClose} busy={busy}
      footer={<>
        <button type="button" onClick={onClose} disabled={busy} style={sheetBtn('secondary', SHEET.INK, busy)}>Cancel</button>
        <button type="button" onClick={save} disabled={busy || blocked} style={sheetBtn('primary', SHEET.BLUE, busy || blocked)}>
          <SheetIcon name="check" size={16} />{busy ? 'Saving…' : 'Save'}
        </button>
      </>}>
      <div style={{ padding: '20px 24px' }}>
        {locked && (
          <div role="status" style={{ padding: '10px 14px', marginBottom: 16, borderRadius: 10, background: '#fff7ed', border: '1px solid #fed7aa', color: '#9a3412', fontSize: 12.5 }}>
            {locked} {isAdmin ? 'As an admin you can still change it, with a reason.' : 'Only a portal admin can change it.'}
          </div>
        )}
        {error && (
          <div role="alert" style={{ padding: '10px 14px', marginBottom: 16, borderRadius: 10, background: 'rgba(220,38,38,0.08)', border: '1px solid rgba(220,38,38,0.2)', color: '#b91c1c', fontSize: 13 }}>
            {error}
          </div>
        )}
        <SheetSection icon="doc" title="Document">
          <div style={row}>
            {field('Document type', <Select style={sheetInput} value={f.document_type} onChange={(e) => set('document_type', e.target.value)} disabled={blocked}>
              {typeOptions.map((t) => <option key={t} value={t}>{t}</option>)}
            </Select>, 170, true)}
            {field('Document name', <input style={sheetInput} value={f.document_name} onChange={(e) => set('document_name', e.target.value)} disabled={blocked} />, 260, true)}
            {field('Document number', <input style={sheetInput} value={f.document_number} onChange={(e) => set('document_number', e.target.value)} disabled={blocked} />, 180, false, true)}
          </div>
          <div style={row}>
            {field('Issue date', <DateField value={f.issue_date} onChange={(v) => set('issue_date', v)} />, 170, false, true)}
            {field('Expiry date', <DateField value={f.expiry_date} onChange={(v) => set('expiry_date', v)} />, 170, false, true)}
            {field('Issuing authority', <input style={sheetInput} value={f.issuing_authority} onChange={(e) => set('issuing_authority', e.target.value)} disabled={blocked} />, 220, false, true)}
          </div>
          <div style={row}>
            {field('Confidentiality', <Select style={sheetInput} value={f.confidentiality} onChange={(e) => set('confidentiality', e.target.value)} disabled={blocked}>
              <option value="">— Not set —</option>
              {levelOptions.map((c) => <option key={c} value={c}>{c}</option>)}
            </Select>, 160, false, true)}
            {extras.includes('version') && field('Version', <input style={sheetInput} value={f.version} onChange={(e) => set('version', e.target.value)} disabled={blocked} />, 120, false, true)}
            {extras.includes('status') && field('Status', statuses?.length
              ? <Select style={sheetInput} value={f.status} onChange={(e) => set('status', e.target.value)} disabled={blocked}>
                  <option value="">— Not set —</option>
                  {(statuses.includes(f.status) || !f.status ? statuses : [f.status, ...statuses]).map((x) => <option key={x} value={x}>{x}</option>)}
                </Select>
              : <input style={sheetInput} value={f.status} onChange={(e) => set('status', e.target.value)} disabled={blocked} />, 150, false, true)}
            {field('Tags (comma separated)', <input style={sheetInput} value={f.tags} onChange={(e) => set('tags', e.target.value)} disabled={blocked} />, 240, false, true)}
          </div>
          {extras.includes('description') && <div style={row}>{field('Description', <input style={sheetInput} value={f.description} onChange={(e) => set('description', e.target.value)} disabled={blocked} />, 400, false, true)}</div>}
          <div style={{ ...row, marginBottom: 0 }}>{field('Remarks', <input style={sheetInput} value={f.remarks} onChange={(e) => set('remarks', e.target.value)} disabled={blocked} />, 400, false, true)}</div>
          <p style={sheetHint}>The file itself stays. To replace the file, upload the new one and delete the old.</p>
        </SheetSection>
        {locked && isAdmin && (
          <SheetSection icon="shield" title="Admin override">
            <label style={sheetLabel}>Reason for admin override <Req /></label>
            <textarea style={{ ...sheetInput, minHeight: 64, resize: 'vertical' }} value={reason} onChange={(e) => setReason(e.target.value)} placeholder="Why this locked document must change (at least 10 characters)" />
            <p style={sheetHint}>Recorded in the audit log with the old and new values.</p>
          </SheetSection>
        )}
      </div>
    </FormSheet>
  )
}
