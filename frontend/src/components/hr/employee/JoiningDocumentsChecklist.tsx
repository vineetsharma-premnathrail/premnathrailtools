'use client'

import SearchableSelect from '@/components/erp/SearchableSelect'
import { Suspense, useEffect, useRef, useState } from 'react'
import { useSearchParams } from 'next/navigation'
import { hrApi } from '@/lib/api'
import { HrFormRules, HrRuleCondition, UserDocument } from '@/types'
import { TEXT, BORDER } from '@/lib/theme'
import { Req, sheetBtn, sheetInput, sheetLabel, sheetHint } from '@/components/shared/FormSheet'
import ConfirmDialog from '@/components/erp/ConfirmDialog'
import PromptDialog from '@/components/erp/PromptDialog'
import { openAttachmentBlob } from '@/hooks/useAttachmentBlobUrl'
import AttachmentPreviewDialog, { PreviewFile } from '@/components/shared/AttachmentPreview'
import { useCan } from '@/lib/permissions'
import { extractErrorMessages } from '@/lib/validation'
import { ErrorBanner, StatusPill, linkActionStyle, dangerActionStyle, formatDate, VERIFICATION_HEX } from '@/components/hr/masters/masterUi'
import { RowCount } from '@/components/shared/ui'
import DateField from '@/components/erp/DateField'

/** Who the documents belong to: a portal account, an HR record without one,
 *  or nothing yet (a new record — files are staged and uploaded after save). */
export type DocumentOwner = { kind: 'user'; id: number } | { kind: 'worker'; id: number } | null
/** A document picked on a new record, uploaded right after the record is saved. */
export type StagedDocument = { key: string; file: File; document_number: string; issue_date: string; expiry_date: string; remarks: string
  /** Only for the Previous Employment type: the past employer (required) and the period the paper covers. */
  previous_company?: string; period_from?: string; period_to?: string }

/** Checklist type for a past employer's papers (backend workforce_rules.DOCUMENTS). */
const PREVIOUS_EMPLOYMENT_KEY = 'previous_employment'

const ACCEPT = 'image/*,.pdf,.doc,.docx'
const MAX_BYTES = 100 * 1024 * 1024

function matches(cond: HrRuleCondition, ctx: Record<string, unknown>): boolean {
  if (cond === null) return true
  return cond.some((clause) => Object.entries(clause).every(([k, vals]) => (vals as unknown[]).includes(ctx[k])))
}
function sizeLabel(bytes?: number | null): string {
  if (!bytes) return ''
  return bytes < 1024 * 1024 ? `${Math.round(bytes / 1024)} KB` : `${(bytes / 1024 / 1024).toFixed(1)} MB`
}

/** Upload one document (a staged one after save, or straight from the panel). */
export async function uploadChecklistFile(owner: Exclude<DocumentOwner, null>, doc: StagedDocument) {
  const meta: Record<string, string> = { checklist_key: doc.key, document_number: doc.document_number, issue_date: doc.issue_date, expiry_date: doc.expiry_date, remarks: doc.remarks, confidentiality: 'Confidential' }
  if (doc.key === PREVIOUS_EMPLOYMENT_KEY) {
    meta.previous_company = (doc.previous_company || '').trim()
    if (doc.period_from) meta.period_from = doc.period_from
    if (doc.period_to) meta.period_to = doc.period_to
  }
  return owner.kind === 'user' ? hrApi.uploadEmployeeDocument(owner.id, doc.file, meta) : hrApi.uploadWorkerDocument(owner.id, doc.file, meta)
}

function FailedUploads() {
  const failed = useSearchParams().get('docs_failed')
  if (!failed) return null
  return <ErrorBanner errors={[`The record was saved, but these documents didn't upload: ${failed}. Upload them again from Documents (Edit record).`]} />
}

/** After "Create Employee", names any picked documents whose upload failed (?docs_failed=…). */
export function UploadFailedNotice() {
  return <Suspense fallback={null}><FailedUploads /></Suspense>
}

const emptyDraft = (key = ''): Omit<StagedDocument, 'file'> & { file: File | null } => ({ key, file: null, document_number: '', issue_date: '', expiry_date: '', remarks: '', previous_company: '', period_from: '', period_to: '' })

/** Employee documents: which are required (by worker category / employment
 *  type), upload (type + file only — no reference number or dates, owner 2026-12-04), and HR verification
 *  (Verified / Rejected with remarks). A required document counts once a file
 *  of that type is uploaded AND verified. */
export default function JoiningDocumentsChecklist({ rules, ctx, owner, staged, onStage, onChanged, refreshKey }: {
  rules: HrFormRules
  /** Record values the required-document rules look at (worker_type, employment_type, has_login…). */
  ctx: Record<string, unknown>
  owner: DocumentOwner
  staged: StagedDocument[]
  onStage: (docs: StagedDocument[]) => void
  onChanged?: () => void
  /** Bumped by the parent when a document was added elsewhere on the form (the photo at the top). */
  refreshKey?: number
}) {
  const { can, canFeature } = useCan()
  // HR › Employees › Documents feature (Organization › Role & Permissions)
  const docFeature = (a: 'view' | 'create' | 'approve' | 'delete' | 'export') => canFeature('hr', 'employees', 'documents', a)
  const seeDocs = docFeature('view')
  const [docs, setDocs] = useState<UserDocument[]>([])
  const [reloadTick, setReloadTick] = useState(0)
  const [draft, setDraft] = useState(emptyDraft())
  const [busy, setBusy] = useState(false)
  const [errors, setErrors] = useState<string[]>([])
  const [toDelete, setToDelete] = useState<UserDocument | null>(null)
  const [toReject, setToReject] = useState<UserDocument | null>(null)
  const fileRef = useRef<HTMLInputElement>(null)
  const load = () => setReloadTick((t) => t + 1)

  useEffect(() => {
    if (!owner || !seeDocs) return
    let live = true
    ;(owner.kind === 'user' ? hrApi.listEmployeeDocuments(owner.id) : hrApi.listWorkerDocuments(owner.id))
      .then((list) => { if (live) setDocs(list) })
      .catch((err) => { if (live) setErrors(extractErrorMessages(err, "Couldn't load the uploaded documents.")) })
    return () => { live = false }
  }, [owner, reloadTick, seeDocs, refreshKey])

  const required = Object.entries(rules.required_documents).filter(([, cond]) => matches(cond, ctx)).map(([k]) => k)
  const typed = docs.filter((d) => d.checklist_key)
  const canUpload = can('hr', 'employees', owner ? 'edit' : 'create') && docFeature('create')
  const canVerify = !!owner && docFeature('approve')

  const add = async () => {
    const problems: string[] = []
    if (!draft.key) problems.push('Pick the document type.')
    if (!draft.file) problems.push('Choose the file to upload.')
    if (draft.file && draft.file.size > MAX_BYTES) problems.push(`'${draft.file.name}' is ${(draft.file.size / 1024 / 1024).toFixed(1)} MB; the limit is 100 MB. Compress or split it.`)
    if (draft.key === PREVIOUS_EMPLOYMENT_KEY) {
      if (!(draft.previous_company || '').trim()) problems.push("Enter the previous company's name — the employer that issued this document.")
      if (draft.period_from && draft.period_to && draft.period_to < draft.period_from) problems.push('Period "To" is before "From". Check both dates.')
    }
    if (problems.length) { setErrors(problems); return }
    const doc = { ...draft, file: draft.file as File }
    setErrors([])
    if (!owner) { onStage([...staged, doc]); setDraft(emptyDraft()); if (fileRef.current) fileRef.current.value = ''; return }
    setBusy(true)
    try {
      await uploadChecklistFile(owner, doc)
      setDraft(emptyDraft())
      if (fileRef.current) fileRef.current.value = ''
      load()
      onChanged?.()
    } catch (err) {
      setErrors(extractErrorMessages(err, `Couldn't upload '${doc.file.name}'.`))
    } finally { setBusy(false) }
  }

  const verify = async (d: UserDocument, status: 'verified' | 'rejected' | 'pending', remarks?: string) => {
    if (!owner) return
    setBusy(true)
    setErrors([])
    try {
      await (owner.kind === 'user' ? hrApi.verifyEmployeeDocument(owner.id, d.id, { status, remarks }) : hrApi.verifyWorkerDocument(owner.id, d.id, { status, remarks }))
      load()
      onChanged?.()
    } catch (err) {
      setErrors(extractErrorMessages(err, `Couldn't update '${d.document_name}'.`))
    } finally { setBusy(false) }
  }

  // View = the portal's in-app viewer (same popup as everywhere else), with previous / next and Download.
  // Saved files carry their document id; files picked before saving use -(index + 1).
  const [previewAt, setPreviewAt] = useState<number | null>(null)
  const view = (d: UserDocument) => setPreviewAt(typed.findIndex((x) => x.id === d.id))

  // View / Download / Replace — for saved files and for files picked before the record is saved.
  const fetchSaved = (d: UserDocument) => () => (owner!.kind === 'user' ? hrApi.getEmployeeDocumentBlob(owner!.id, d.id) : hrApi.getWorkerDocumentBlob(owner!.id, d.id))
  const download = (d: UserDocument) => {
    if (!owner) return
    openAttachmentBlob(fetchSaved(d), d.filename).catch((err) => setErrors(extractErrorMessages(err, `Couldn't download '${d.filename}'.`)))
  }
  const openStaged = (doc: StagedDocument, save: boolean) => {
    if (!save) { setPreviewAt(staged.indexOf(doc)); return }
    openAttachmentBlob(() => Promise.resolve(doc.file as Blob), doc.file.name).catch(() => setErrors([`Couldn't open '${doc.file.name}'. Pick the file again.`]))
  }
  const previewFiles: PreviewFile[] = owner
    ? typed.map((d) => ({ id: d.id, filename: d.filename, content_type: d.content_type, size: d.size }))
    : staged.map((d, i) => ({ id: -(i + 1), filename: d.file.name, content_type: d.file.type, size: d.file.size }))
  const previewBlob = (f: PreviewFile): Promise<Blob> => {
    if (f.id < 0) return Promise.resolve(staged[-f.id - 1].file as Blob)
    return owner!.kind === 'user' ? hrApi.getEmployeeDocumentBlob(owner!.id, f.id) : hrApi.getWorkerDocumentBlob(owner!.id, f.id)
  }
  const replaceRef = useRef<HTMLInputElement>(null)
  const [replacing, setReplacing] = useState<{ saved?: UserDocument; staged?: number } | null>(null)
  const pickReplacement = (target: { saved?: UserDocument; staged?: number }) => { setReplacing(target); replaceRef.current?.click() }
  const onReplacement = async (file: File | null) => {
    const target = replacing
    setReplacing(null)
    if (replaceRef.current) replaceRef.current.value = ''
    if (!file || !target) return
    if (file.size > MAX_BYTES) { setErrors([`'${file.name}' is ${(file.size / 1024 / 1024).toFixed(1)} MB; the limit is 100 MB. Compress or split it.`]); return }
    setErrors([])
    if (target.staged !== undefined) { onStage(staged.map((d, i) => (i === target.staged ? { ...d, file } : d))); return }
    const d = target.saved
    if (!d || !owner) return
    setBusy(true)
    try {
      await (owner.kind === 'user' ? hrApi.replaceEmployeeDocument(owner.id, d.id, file) : hrApi.replaceWorkerDocument(owner.id, d.id, file))
      load()
      onChanged?.()
    } catch (err) {
      setErrors(extractErrorMessages(err, `Couldn't replace '${d.filename}' with '${file.name}'.`))
    } finally { setBusy(false) }
  }

  const remove = async () => {
    const d = toDelete
    setToDelete(null)
    if (!d || !owner) return
    try {
      await (owner.kind === 'user' ? hrApi.deleteEmployeeDocument(owner.id, d.id) : hrApi.deleteWorkerDocument(owner.id, d.id))
      load()
      onChanged?.()
    } catch (err) {
      setErrors(extractErrorMessages(err, `Couldn't delete '${d.filename}'.`))
    }
  }

  const typeOptions = [...required, ...Object.keys(rules.documents).filter((k) => !required.includes(k))]
  const field = (label: string, node: React.ReactNode, style: React.CSSProperties) => <div style={style}><label style={sheetLabel}>{label.endsWith(' *') ? <>{label.slice(0, -2)} <Req /></> : label}</label>{node}</div>

  return (
    <div>
      <ErrorBanner errors={errors} />

      {canUpload && (
        <div style={{ border: `1px dashed ${BORDER.normal}`, borderRadius: 12, padding: 12, marginBottom: 14 }}>
          <div style={{ display: 'flex', gap: 12, flexWrap: 'wrap', alignItems: 'flex-end' }}>
            {field('Document Type *', (
              <SearchableSelect typeIn value={draft.key} onChange={(v) => setDraft({ ...draft, key: v })} placeholder="— Select —"
                options={[{ value: '', label: '— Select —' }, ...typeOptions.map((k) => ({ value: k, label: rules.documents[k] }))]} />
            ), { flex: '1 1 210px', maxWidth: 280 })}
            {field('File *', <input ref={fileRef} type="file" accept={ACCEPT} style={{ ...sheetInput, padding: 7 }} onChange={(e) => setDraft({ ...draft, file: e.target.files?.[0] || null })} />, { flex: '1 1 220px', maxWidth: 320 })}
            {field('Remarks', <input style={sheetInput} value={draft.remarks} onChange={(e) => setDraft({ ...draft, remarks: e.target.value })} />, { flex: '1 1 180px', maxWidth: 300 })}
            <button type="button" disabled={busy} onClick={add} style={{ ...sheetBtn('primary', '#2563EB', busy), padding: '10px 16px' }}>{busy ? 'Uploading…' : owner ? 'Upload' : '+ Add'}</button>
          </div>
          {draft.key === PREVIOUS_EMPLOYMENT_KEY && (
            <div style={{ display: 'flex', gap: 12, flexWrap: 'wrap', alignItems: 'flex-end', marginTop: 10 }}>
              {field('Previous Company *', <input style={sheetInput} value={draft.previous_company || ''} onChange={(e) => setDraft({ ...draft, previous_company: e.target.value })} placeholder="ABC Engineering Pvt Ltd" />, { flex: '1 1 220px', maxWidth: 320 })}
              {field('From', <DateField value={draft.period_from || ''} onChange={(v) => setDraft({ ...draft, period_from: v })} />, { flex: '0 1 160px', minWidth: 150 })}
              {field('To', <DateField value={draft.period_to || ''} onChange={(v) => setDraft({ ...draft, period_to: v })} />, { flex: '0 1 160px', minWidth: 150 })}
            </div>
          )}
          {draft.key && rules.document_help?.[draft.key] && <p style={{ ...sheetHint, margin: '6px 0 0' }}>{rules.document_help[draft.key]}</p>}
          {draft.key && rules.sensitive_documents.includes(draft.key) && <p style={{ ...sheetHint, margin: '6px 0 0' }}>Statutory / identity document — stored as HR Only (not shown on the employee&apos;s own My HR page).</p>}
        </div>
      )}

      <input ref={replaceRef} type="file" accept={ACCEPT} style={{ display: 'none' }} onChange={(e) => onReplacement(e.target.files?.[0] || null)} />
      {!owner && staged.length > 0 && (
        <div style={{ border: `1px solid ${BORDER.normal}`, borderRadius: 12, overflowX: 'auto', marginBottom: 10 }}>
          <table style={{ width: '100%', borderCollapse: 'collapse', minWidth: 640, fontSize: 12.5 }}>
            <thead>
              <tr style={{ background: '#fdf1e6' }}>
                {['Type', 'File', 'Status', ''].map((h, hi) => <th key={h} style={{ textAlign: 'left', padding: '8px 10px', fontSize: 11.5, color: TEXT.secondary, fontWeight: 700 }}>{h}{hi === 0 && <RowCount count={staged.length} />}</th>)}
              </tr>
            </thead>
            <tbody>
              {staged.map((d, i) => (
                <tr key={`${d.key}-${i}`} style={{ borderTop: `1px solid ${BORDER.normal}` }}>
                  <td style={{ padding: '8px 10px', fontWeight: 600, color: TEXT.heading }}>{rules.documents[d.key] || d.key}</td>
                  <td style={{ padding: '8px 10px', maxWidth: 240 }}>
                    <span style={{ wordBreak: 'break-all' }}>{d.file.name}</span>
                    <div style={{ color: TEXT.muted }}>{sizeLabel(d.file.size)}</div>
                  </td>
                  <td style={{ padding: '8px 10px' }}><StatusPill label="Uploads on save" hex="#2563EB" /></td>
                  <td style={{ padding: '8px 10px', whiteSpace: 'nowrap', textAlign: 'right' }}>
                    <span style={{ ...linkActionStyle, cursor: 'pointer', marginRight: 10 }} onClick={() => openStaged(d, false)}>View</span>
                    <span style={{ ...linkActionStyle, cursor: 'pointer', marginRight: 10 }} onClick={() => openStaged(d, true)}>Download</span>
                    <span style={{ ...linkActionStyle, cursor: 'pointer', marginRight: 10 }} onClick={() => pickReplacement({ staged: i })}>Replace</span>
                    <span style={{ ...dangerActionStyle, cursor: 'pointer' }} onClick={() => onStage(staged.filter((_, j) => j !== i))}>Remove</span>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
      {owner && (
        typed.length === 0
          ? <p style={{ fontSize: 12.5, color: TEXT.muted, margin: 0 }}>No documents uploaded yet.</p>
          : (
            <div style={{ border: `1px solid ${BORDER.normal}`, borderRadius: 12, overflowX: 'auto' }}>
              <table style={{ width: '100%', borderCollapse: 'collapse', minWidth: 760, fontSize: 12.5 }}>
                <thead>
                  <tr style={{ background: '#fdf1e6' }}>
                    {['Type', 'File', 'Verification', ''].map((h, hi) => <th key={h} style={{ textAlign: 'left', padding: '8px 10px', fontSize: 11.5, color: TEXT.secondary, fontWeight: 700 }}>{h}{hi === 0 && <RowCount count={typed.length} />}</th>)}
                  </tr>
                </thead>
                <tbody>
                  {typed.map((d) => {
                    const st = d.verification_status || 'pending'
                    return (
                      <tr key={d.id} style={{ borderTop: `1px solid ${BORDER.normal}` }}>
                        <td style={{ padding: '8px 10px', fontWeight: 600, color: TEXT.heading }}>{rules.documents[d.checklist_key || ''] || d.document_type}</td>
                        <td style={{ padding: '8px 10px', maxWidth: 220 }}>
                          <span style={{ wordBreak: 'break-all' }}>{d.filename}</span>
                          <div style={{ color: TEXT.muted }}>{sizeLabel(d.size)}</div>
                          {d.previous_company && <div style={{ color: TEXT.secondary }}>{d.previous_company}{d.period_from || d.period_to ? ` (${d.period_from ? formatDate(d.period_from) : '…'} – ${d.period_to ? formatDate(d.period_to) : '…'})` : ''}</div>}
                        </td>
                        <td style={{ padding: '8px 10px' }}>
                          <StatusPill label={rules.verification_statuses[st] || st} hex={VERIFICATION_HEX[st] || '#64748B'} />
                          {d.verified_by_name && st !== 'pending' && <div style={{ color: TEXT.muted, marginTop: 3 }}>{d.verified_by_name} · {formatDate(d.verified_at)}</div>}
                          {d.remarks && <div style={{ color: st === 'rejected' ? '#DC2626' : TEXT.muted, marginTop: 3 }}>{d.remarks}</div>}
                        </td>
                        <td style={{ padding: '8px 10px', whiteSpace: 'nowrap', textAlign: 'right' }}>
                          {docFeature('export') && <span style={{ ...linkActionStyle, cursor: 'pointer', marginRight: 10 }} onClick={() => view(d)}>View</span>}
                          {docFeature('export') && <span style={{ ...linkActionStyle, cursor: 'pointer', marginRight: 10 }} onClick={() => download(d)}>Download</span>}
                          {canUpload && <span style={{ ...linkActionStyle, cursor: 'pointer', marginRight: 10 }} title="Upload a new file in place of this one — it is verified again" onClick={() => !busy && pickReplacement({ saved: d })}>Replace</span>}
                          {canVerify && st !== 'verified' && <span style={{ ...linkActionStyle, cursor: 'pointer', marginRight: 10 }} onClick={() => !busy && verify(d, 'verified')}>Verify</span>}
                          {canVerify && st !== 'rejected' && <span style={{ ...dangerActionStyle, cursor: 'pointer', marginRight: 10 }} onClick={() => !busy && setToReject(d)}>Reject</span>}
                          {docFeature('delete') && <span style={{ ...dangerActionStyle, cursor: 'pointer' }} onClick={() => setToDelete(d)}>Delete</span>}
                        </td>
                      </tr>
                    )
                  })}
                </tbody>
              </table>
            </div>
          )
      )}
      <p style={{ ...sheetHint, margin: '8px 0 0' }}>
        Pick the document type and upload the file; HR verifies it. View, Download or Replace any file from its row. PDF, Word or photo, up to 100 MB each; several files per type are allowed.
      </p>

      <AttachmentPreviewDialog files={previewFiles} startIndex={previewAt} onClose={() => setPreviewAt(null)} getBlob={previewBlob}
        getPreviewUrl={() => Promise.reject(new Error('Shown from the file itself.'))} />
      <PromptDialog
        open={!!toReject}
        title="Reject document"
        message={toReject ? `Why is '${toReject.filename}' (${rules.documents[toReject.checklist_key || ''] || toReject.document_type}) rejected? The remark is kept on the document so it can be fixed and uploaded again.` : ''}
        confirmLabel="Reject"
        danger
        requireValue
        onConfirm={(v) => { const d = toReject; setToReject(null); if (d) verify(d, 'rejected', v) }}
        onCancel={() => setToReject(null)}
      />
      <ConfirmDialog
        open={!!toDelete}
        title="Delete document?"
        message={toDelete ? `Delete '${toDelete.filename}' (${rules.documents[toDelete.checklist_key || ''] || toDelete.document_type})? The file is removed from SharePoint too.` : ''}
        onConfirm={remove}
        onCancel={() => setToDelete(null)}
      />
    </div>
  )
}
