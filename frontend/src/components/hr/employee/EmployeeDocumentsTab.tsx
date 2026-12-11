'use client'

import Select from '@/components/shared/Select'
import { useCallback, useEffect, useState } from 'react'
import { hrApi } from '@/lib/api'
import { hrRecordActionsApi } from '@/lib/hrRecordActionsApi'
import { UserDocument } from '@/types'
import { TEXT, BORDER, BRAND } from '@/lib/theme'
import { primaryBtnStyle, pillStyle } from '@/components/shared/ui'
import { FormSheet, SheetColumns, SheetSection, SheetIcon, Optional, Req, SHEET, sheetBtn, sheetInput, sheetLabel, sheetHint } from '@/components/shared/FormSheet'
import DateField from '@/components/erp/DateField'
import ConfirmDialog from '@/components/erp/ConfirmDialog'
import MessageDialog from '@/components/erp/MessageDialog'
import FileUploadField from '@/components/shared/FileUploadField'
import AttachmentPreviewDialog, { PreviewFile } from '@/components/shared/AttachmentPreview'
import { useCan } from '@/lib/permissions'
import { extractErrorMessages } from '@/lib/validation'
import { sectionStyle, linkActionStyle, dangerActionStyle, ErrorBanner, formatDate } from '@/components/hr/masters/masterUi'

const DOCUMENT_TYPES = [
  'ID Proof', 'PAN Card', 'Aadhaar Card', 'Passport', 'Driving Licence', 'Offer Letter', 'Appointment Letter',
  'Educational Certificate', 'Experience Letter', 'Relieving Letter', 'Previous Employment', 'Bank Details', 'Photograph',
  'Confirmation Letter', 'Increment / Promotion Letter', 'Warning / Disciplinary', 'Other',
]
// Papers from the employee's past employers (backend PREVIOUS_EMPLOYMENT_TYPE): company name required, period optional.
const PREVIOUS_EMPLOYMENT = 'Previous Employment'
const PREVIOUS_EMPLOYMENT_KINDS = [
  'Experience letter', 'Relieving letter', 'Payslips (last 3 months)', 'Offer / appointment letter', 'Form 16', 'Service certificate', 'Other',
]
// "HR Only" hides the file from the employee's own My HR page.
const CONFIDENTIALITY_LEVELS = ['Confidential', 'Internal', 'HR Only']

function emptyMeta() {
  return { document_type: 'ID Proof', document_name: '', document_number: '', issue_date: '', expiry_date: '', issuing_authority: '', confidentiality: 'Confidential', tags: '', remarks: '', previous_company: '', period_from: '', period_to: '' }
}

/** Only the fields that belong to the chosen type go to the server. */
function metaForUpload(meta: ReturnType<typeof emptyMeta>, prevKind: string): Record<string, string> {
  if (meta.document_type !== PREVIOUS_EMPLOYMENT) return { ...meta, previous_company: '', period_from: '', period_to: '' }
  return { ...meta, document_name: prevKind === 'Other' ? meta.document_name : prevKind, document_number: '', issuing_authority: '', expiry_date: '' }
}

function expiryInfo(expiry?: string | null): { label: string; hex: string } | null {
  if (!expiry) return null
  const today = new Date(); today.setHours(0, 0, 0, 0)
  const d = new Date(expiry + 'T00:00:00')
  const days = Math.round((d.getTime() - today.getTime()) / 86400000)
  if (days < 0) return { label: `Expired ${formatDate(expiry)}`, hex: '#DC2626' }
  if (days <= 30) return { label: `Expires in ${days} day${days === 1 ? '' : 's'}`, hex: '#EA580C' }
  return { label: `Valid till ${formatDate(expiry)}`, hex: '#16A34A' }
}

function formatSize(bytes?: number | null) {
  if (!bytes) return ''
  if (bytes < 1024 * 1024) return `${Math.max(1, Math.round(bytes / 1024))} KB`
  return `${(bytes / 1024 / 1024).toFixed(1)} MB`
}

/** Employee documents. `mode="hr"` (default) = HR view with upload/delete for
 * `userId`; `mode="self"` = the signed-in employee's own documents, read-only. */
export default function EmployeeDocumentsTab({ userId, mode = 'hr' }: { userId: number; mode?: 'hr' | 'self' }) {
  const isHrMode = mode === 'hr'
  const { canDelete, canFeature } = useCan()
  // HR › Employees › Documents feature (upload = create, download = export).
  const canUpload = isHrMode && canFeature('hr', 'employees', 'documents', 'create')
  const canOpen = !isHrMode || canFeature('hr', 'employees', 'documents', 'export')
  // Change a document's details without re-uploading (HR › Employees › Documents › Edit).
  const canEditDetails = isHrMode && canFeature('hr', 'employees', 'documents', 'edit')
  const [editing, setEditing] = useState<UserDocument | null>(null)
  const [docs, setDocs] = useState<UserDocument[]>([])
  const [loading, setLoading] = useState(true)
  const [loadError, setLoadError] = useState<string[]>([])
  const [showForm, setShowForm] = useState(false)
  const [file, setFile] = useState<File | null>(null)
  // Previous Employment: more files of the same kind (e.g. three payslips), each saved as its own document.
  const [moreFiles, setMoreFiles] = useState<File[]>([])
  const [prevKind, setPrevKind] = useState(PREVIOUS_EMPLOYMENT_KINDS[0])
  const [meta, setMeta] = useState(emptyMeta())
  const isPrevEmp = meta.document_type === PREVIOUS_EMPLOYMENT
  const [saving, setSaving] = useState(false)
  const [formErrors, setFormErrors] = useState<string[]>([])
  const [deleteTarget, setDeleteTarget] = useState<UserDocument | null>(null)
  const [actionErrors, setActionErrors] = useState<string[]>([])

  const load = useCallback(async () => {
    setLoading(true)
    try {
      setDocs(isHrMode ? await hrApi.listEmployeeDocuments(userId) : await hrApi.listMyDocuments())
      setLoadError([])
    } catch (err) {
      setLoadError(extractErrorMessages(err, "Couldn't load documents."))
    } finally {
      setLoading(false)
    }
  }, [isHrMode, userId])

  useEffect(() => { load() }, [load])

  const openEdit = (d: UserDocument) => {
    setEditing(d)
    setFile(null); setMoreFiles([]); setFormErrors([])
    setMeta({
      document_type: d.document_type, document_name: d.document_name, document_number: d.document_number || '',
      issue_date: d.issue_date || '', expiry_date: d.expiry_date || '', issuing_authority: d.issuing_authority || '',
      confidentiality: d.confidentiality || 'Confidential', tags: (d.tags || []).join(', '), remarks: d.remarks || '',
      previous_company: d.previous_company || '', period_from: d.period_from || '', period_to: d.period_to || '',
    })
    setPrevKind(PREVIOUS_EMPLOYMENT_KINDS.includes(d.document_name) ? d.document_name : 'Other')
    setShowForm(true)
  }

  const saveDetails = async () => {
    if (!editing) return
    const problems: string[] = []
    if (isPrevEmp) {
      if (!meta.previous_company.trim()) problems.push('Enter the previous company\'s name — the employer that issued this document.')
      if (prevKind === 'Other' && !meta.document_name.trim()) problems.push('Enter a document name (e.g. "Bonus letter").')
      if (meta.period_from && meta.period_to && meta.period_to < meta.period_from) problems.push('Period "To" is before "From". Check both dates.')
    } else if (!meta.document_name.trim()) problems.push('Enter a document name (e.g. "PAN card").')
    if (!isPrevEmp && meta.issue_date && meta.expiry_date && meta.expiry_date < meta.issue_date) problems.push('Expiry date is before the issue date. Check both dates.')
    if (problems.length) { setFormErrors(problems); return }
    const m = metaForUpload(meta, prevKind)
    const body: Record<string, unknown> = {
      document_type: m.document_type, document_name: m.document_name, document_number: m.document_number || null,
      issue_date: m.issue_date || null, expiry_date: m.expiry_date || null, issuing_authority: m.issuing_authority || null,
      confidentiality: m.confidentiality || null, remarks: m.remarks || null,
      tags: m.tags.split(',').map((t) => t.trim()).filter(Boolean),
      previous_company: m.previous_company || null, period_from: m.period_from || null, period_to: m.period_to || null,
    }
    setSaving(true); setFormErrors([])
    try {
      await hrRecordActionsApi.updateEmployeeDocument(userId, editing.id, body)
      cancelForm()
      load()
    } catch (err) {
      setFormErrors(extractErrorMessages(err, `Couldn't save the details of "${editing.document_name}".`))
    } finally {
      setSaving(false)
    }
  }

  const submit = async () => {
    const problems: string[] = []
    const all = [file, ...(isPrevEmp ? moreFiles : [])].filter((f): f is File => !!f)
    if (!file) problems.push('Choose the file to upload.')
    if (isPrevEmp) {
      if (!meta.previous_company.trim()) problems.push('Enter the previous company\'s name — the employer that issued this document.')
      if (prevKind === 'Other' && !meta.document_name.trim()) problems.push('Enter a document name (e.g. "Bonus letter").')
      if (meta.period_from && meta.period_to && meta.period_to < meta.period_from) problems.push('Period "To" is before "From". Check both dates.')
    } else if (!meta.document_name.trim()) problems.push('Enter a document name (e.g. "PAN card").')
    if (!isPrevEmp && meta.issue_date && meta.expiry_date && meta.expiry_date < meta.issue_date) problems.push('Expiry date is before the issue date. Check both dates.')
    all.filter((f) => f.size > 100 * 1024 * 1024).forEach((f) => problems.push(`"${f.name}" is ${(f.size / 1024 / 1024).toFixed(1)} MB; the limit is 100 MB. Compress or split it first.`))
    if (problems.length) { setFormErrors(problems); return }
    setSaving(true)
    setFormErrors([])
    const payload = metaForUpload(meta, prevKind)
    let done = 0
    try {
      // One document per file, in order; on a failure the files not yet saved stay in the form.
      for (const f of all) {
        await hrApi.uploadEmployeeDocument(userId, f, payload)
        done += 1
      }
      setFile(null)
      setMoreFiles([])
      setMeta(emptyMeta())
      setShowForm(false)
      load()
    } catch (err) {
      const left = all.slice(done)
      setFile(left[0] ?? null)
      setMoreFiles(left.slice(1))
      const reason = extractErrorMessages(err, `Couldn't upload "${all[done]?.name ?? 'the document'}".`)
      setFormErrors(done ? [`${done} of ${all.length} files were saved. "${all[done].name}" and the files after it were not:`, ...reason] : reason)
      if (done) load()
    } finally {
      setSaving(false)
    }
  }

  const cancelForm = () => { setShowForm(false); setEditing(null); setFile(null); setMoreFiles([]); setMeta(emptyMeta()); setFormErrors([]) }
  const pickType = (t: string) => {
    // Payslips and Form 16 carry salary details, so past-employer papers start as HR Only (HR can change it).
    setMeta({ ...meta, document_type: t, confidentiality: t === PREVIOUS_EMPLOYMENT ? 'HR Only' : meta.confidentiality })
    if (t !== PREVIOUS_EMPLOYMENT) setMoreFiles([])
  }

  // Open = the portal's in-app viewer (previous / next, Download), same as everywhere else.
  const [previewAt, setPreviewAt] = useState<number | null>(null)
  const openDoc = (d: UserDocument) => setPreviewAt(docs.findIndex((x) => x.id === d.id))
  const previewFiles: PreviewFile[] = docs.map((d) => ({ id: d.id, filename: d.filename, content_type: d.content_type, size: d.size }))
  const previewBlob = (f: PreviewFile) => (isHrMode ? hrApi.getEmployeeDocumentBlob(userId, f.id) : hrApi.getMyDocumentBlob(f.id))

  const doDelete = async () => {
    if (!deleteTarget) return
    const t = deleteTarget
    setDeleteTarget(null)
    try {
      await hrApi.deleteEmployeeDocument(userId, t.id)
      load()
    } catch (err) {
      setActionErrors(extractErrorMessages(err, "Couldn't delete the document."))
    }
  }

  return (
    <div style={sectionStyle}>
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start', gap: 12, marginBottom: 14, flexWrap: 'wrap' }}>
        <div>
          <h3 style={{ fontSize: 15, fontWeight: 700, color: TEXT.heading, margin: '0 0 4px' }}>{isHrMode ? 'Documents' : 'My Documents'}</h3>
          <p style={{ fontSize: 12.5, color: TEXT.muted, margin: 0 }}>
            {isHrMode
              ? 'ID proofs, letters and certificates, stored in SharePoint. Documents with an expiry date trigger reminders 30 and 7 days before, and on the day.'
              : 'Documents HR holds on your record. To add or replace one, send it to HR.'}
          </p>
        </div>
        {canUpload && (
          <button type="button" data-tour="hr-doc-upload-btn" style={primaryBtnStyle} onClick={() => { setShowForm(true); setFormErrors([]) }}>
            <span style={{ fontSize: 16, lineHeight: 1, marginRight: 6 }}>+</span>Upload Document
          </button>
        )}
      </div>

      <AttachmentPreviewDialog files={previewFiles} startIndex={previewAt} onClose={() => setPreviewAt(null)} getBlob={previewBlob}
        getPreviewUrl={() => Promise.reject(new Error('Shown from the file itself.'))} />
      <MessageDialog open={actionErrors.length > 0} variant="error" title="Document Error" message={actionErrors} onClose={() => setActionErrors([])} />
      <ConfirmDialog
        open={!!deleteTarget}
        title="Delete this document?"
        message={`"${deleteTarget?.document_name}" will be removed from the employee's record and from SharePoint. This cannot be undone.`}
        confirmLabel="Delete"
        danger
        onConfirm={doDelete}
        onCancel={() => setDeleteTarget(null)}
      />

      {(editing ? canEditDetails : canUpload) && showForm && (
        <FormSheet tour="hr-doc-form" icon={editing ? 'edit' : 'upload'} title={editing ? `Edit details · ${editing.document_name}` : 'Upload document'}
          subtitle={editing
            ? `The file (${editing.filename}) stays as it is.${editing.verification_status === 'verified' ? ' Changing the type, number, dates or issuing authority sends it back to HR\'s check.' : ''}`
            : 'Stored in SharePoint. Documents with an expiry date trigger reminders 30 and 7 days before, and on the day.'}
          onClose={cancelForm} busy={saving}
          footer={<>
            <button type="button" data-tour="hr-doc-cancel" style={sheetBtn('secondary', SHEET.INK, saving)} disabled={saving} onClick={cancelForm}>Cancel</button>
            {editing
              ? <button type="button" data-tour="hr-doc-save-details" style={sheetBtn('primary', SHEET.BLUE, saving)} disabled={saving} onClick={saveDetails}><SheetIcon name="check" size={16} />{saving ? 'Saving…' : 'Save changes'}</button>
              : <button type="button" data-tour="hr-doc-save" style={sheetBtn('primary', SHEET.BLUE, saving)} disabled={saving} onClick={submit}><SheetIcon name="upload" size={16} />{saving ? 'Uploading…' : 'Save Document'}</button>}
          </>}>
          <SheetColumns
            left={<>
              <ErrorBanner errors={formErrors} />
              <SheetSection icon="doc" title="Document">
                <div style={{ display: 'flex', gap: 12, flexWrap: 'wrap', marginBottom: 12 }}>
                  <div data-tour="hr-doc-type" style={{ flex: '0 1 220px', minWidth: 190 }}>
                    <label style={sheetLabel}>Document Type <Req /></label>
                    <Select style={sheetInput} value={meta.document_type} disabled={!!editing?.checklist_key} onChange={(e) => pickType(e.target.value)}>
                      {(DOCUMENT_TYPES.includes(meta.document_type) ? DOCUMENT_TYPES : [meta.document_type, ...DOCUMENT_TYPES]).map((t) => <option key={t} value={t}>{t}</option>)}
                    </Select>
                  </div>
                  {isPrevEmp && (
                    <div data-tour="hr-doc-prev-kind" style={{ flex: '0 1 220px', minWidth: 190 }}>
                      <label style={sheetLabel}>Document <Req /></label>
                      <Select style={sheetInput} value={prevKind} onChange={(e) => setPrevKind(e.target.value)}>
                        {PREVIOUS_EMPLOYMENT_KINDS.map((k) => <option key={k} value={k}>{k}</option>)}
                      </Select>
                    </div>
                  )}
                  {(!isPrevEmp || prevKind === 'Other') && (
                    <div data-tour="hr-doc-name" style={{ flex: '1 1 200px', maxWidth: 300 }}>
                      <label style={sheetLabel}>Document Name <Req /></label>
                      <input style={sheetInput} value={meta.document_name} onChange={(e) => setMeta({ ...meta, document_name: e.target.value })} placeholder={isPrevEmp ? 'Bonus letter' : 'PAN card'} />
                    </div>
                  )}
                </div>
                {!isPrevEmp && <div style={{ display: 'flex', gap: 12, flexWrap: 'wrap' }}>
                  <div data-tour="hr-doc-number" style={{ flex: '0 1 200px', minWidth: 170 }}>
                    <label style={sheetLabel}>Document Number</label>
                    <input style={sheetInput} value={meta.document_number} onChange={(e) => setMeta({ ...meta, document_number: e.target.value })} />
                  </div>
                  <div data-tour="hr-doc-authority" style={{ flex: '1 1 200px', maxWidth: 280 }}>
                    <label style={sheetLabel}>Issuing Authority</label>
                    <input style={sheetInput} value={meta.issuing_authority} onChange={(e) => setMeta({ ...meta, issuing_authority: e.target.value })} />
                  </div>
                </div>}
              </SheetSection>
              {isPrevEmp ? (
                <SheetSection icon="calendar" title="Previous company">
                  <div data-tour="hr-doc-prev-company" style={{ maxWidth: 360, marginBottom: 12 }}>
                    <label style={sheetLabel}>Company Name <Req /></label>
                    <input style={sheetInput} value={meta.previous_company} onChange={(e) => setMeta({ ...meta, previous_company: e.target.value })} placeholder="ABC Engineering Pvt Ltd" />
                  </div>
                  <div style={{ display: 'flex', gap: 12, flexWrap: 'wrap' }}>
                    <div data-tour="hr-doc-prev-from" style={{ flex: '0 1 160px', minWidth: 150 }}>
                      <label style={sheetLabel}>From <Optional /></label>
                      <DateField value={meta.period_from} onChange={(v) => setMeta({ ...meta, period_from: v })} />
                    </div>
                    <div data-tour="hr-doc-prev-to" style={{ flex: '0 1 160px', minWidth: 150 }}>
                      <label style={sheetLabel}>To <Optional /></label>
                      <DateField value={meta.period_to} onChange={(v) => setMeta({ ...meta, period_to: v })} />
                    </div>
                  </div>
                  <p style={sheetHint}>The period the document covers, e.g. the employment dates on an experience letter or the months of the payslips.</p>
                </SheetSection>
              ) : (
              <SheetSection icon="calendar" title="Validity">
                <div style={{ display: 'flex', gap: 12, flexWrap: 'wrap' }}>
                  <div data-tour="hr-doc-issue-date" style={{ flex: '0 1 160px', minWidth: 150 }}>
                    <label style={sheetLabel}>Issue Date</label>
                    <DateField value={meta.issue_date} onChange={(v) => setMeta({ ...meta, issue_date: v })} />
                  </div>
                  <div data-tour="hr-doc-expiry-date" style={{ flex: '0 1 160px', minWidth: 150 }}>
                    <label style={sheetLabel}>Expiry Date</label>
                    <DateField value={meta.expiry_date} onChange={(v) => setMeta({ ...meta, expiry_date: v })} />
                  </div>
                </div>
              </SheetSection>
              )}
            </>}
            right={<>
              {!editing && <SheetSection icon="clip" title="File">
                <div data-tour="hr-doc-file">
                  <label style={sheetLabel}>File <Req /></label>
                  <FileUploadField file={file} onChange={setFile} onRemove={() => setFile(null)} uploading={saving} accept="image/*,.pdf,.doc,.docx,.xls,.xlsx" />
                  {isPrevEmp && file && <>
                    {moreFiles.map((f, i) => (
                      <div key={`${f.name}-${i}`} style={{ marginTop: 8 }}>
                        <FileUploadField file={f} onChange={(nf) => setMoreFiles(moreFiles.map((x, j) => (j === i && nf ? nf : x)))}
                          onRemove={() => setMoreFiles(moreFiles.filter((_, j) => j !== i))} uploading={saving} accept="image/*,.pdf,.doc,.docx,.xls,.xlsx" />
                      </div>
                    ))}
                    <div data-tour="hr-doc-more-files" style={{ marginTop: 8 }}>
                      <FileUploadField file={null} onChange={(nf) => { if (nf) setMoreFiles([...moreFiles, nf]) }} disabled={saving} accept="image/*,.pdf,.doc,.docx,.xls,.xlsx" />
                    </div>
                  </>}
                  <p style={sheetHint}>
                    {isPrevEmp
                      ? 'Upload papers from the employee’s past employers: experience or relieving letter, last 3 payslips, offer or appointment letter, Form 16 or service certificate. You can add several files (e.g. three payslips); each is saved as its own document. Up to 100 MB each.'
                      : 'Up to 100 MB.'}
                  </p>
                </div>
              </SheetSection>}
              <SheetSection icon="shield" title="Visibility">
                <div data-tour="hr-doc-visibility">
                  <Select style={sheetInput} value={meta.confidentiality} onChange={(e) => setMeta({ ...meta, confidentiality: e.target.value })}>
                    {CONFIDENTIALITY_LEVELS.map((c) => <option key={c} value={c}>{c}</option>)}
                  </Select>
                  <p style={sheetHint}>&quot;HR Only&quot; documents are hidden from the employee&apos;s own My HR page.</p>
                </div>
              </SheetSection>
              <SheetSection icon="tag" title="Notes" extra={<Optional />}>
                <div data-tour="hr-doc-tags">
                  <label style={sheetLabel}>Tags (comma separated)</label>
                  <input style={sheetInput} value={meta.tags} onChange={(e) => setMeta({ ...meta, tags: e.target.value })} />
                </div>
                <div data-tour="hr-doc-remarks" style={{ marginTop: 12 }}>
                  <label style={sheetLabel}>Remarks</label>
                  <input style={sheetInput} value={meta.remarks} onChange={(e) => setMeta({ ...meta, remarks: e.target.value })} />
                </div>
              </SheetSection>
            </>}
          />
        </FormSheet>
      )}

      <ErrorBanner errors={loadError} />

      {loading ? (
        <p style={{ fontSize: 13, color: TEXT.muted, margin: 0 }}>Loading…</p>
      ) : docs.length === 0 ? (
        <p style={{ fontSize: 13, color: TEXT.muted, margin: 0 }}>{isHrMode ? 'No documents on this employee’s record yet.' : 'HR has not added any documents to your record yet.'}</p>
      ) : (
        <div data-tour="hr-doc-list" style={{ display: 'flex', flexDirection: 'column', gap: 8 }}>
          {docs.map((d) => {
            const exp = expiryInfo(d.expiry_date)
            return (
              <div key={d.id} style={{ padding: '12px 14px', borderRadius: 12, background: 'rgba(255,255,255,.55)', border: `1px solid ${BORDER.light}`, display: 'flex', justifyContent: 'space-between', gap: 12, alignItems: 'flex-start' }}>
                <div style={{ minWidth: 0 }}>
                  <div style={{ display: 'flex', alignItems: 'center', gap: 8, flexWrap: 'wrap', marginBottom: 3 }}>
                    <span style={{ fontSize: 13.5, fontWeight: 600, color: TEXT.heading }}>{d.document_name}</span>
                    <span style={pillStyle(BRAND.primaryActive)}>{d.document_type}</span>
                    {d.confidentiality && <span style={pillStyle('#475569')}>{d.confidentiality}</span>}
                    {exp && <span style={pillStyle(exp.hex)}>{exp.label}</span>}
                  </div>
                  <p style={{ fontSize: 12, color: TEXT.muted, margin: 0 }}>
                    {[d.previous_company ? `${d.previous_company}${d.period_from || d.period_to ? ` (${d.period_from ? formatDate(d.period_from) : '…'} – ${d.period_to ? formatDate(d.period_to) : '…'})` : ''}` : '',
                      d.filename, formatSize(d.size), d.document_number ? `No. ${d.document_number}` : '', d.issue_date ? `Issued ${formatDate(d.issue_date)}` : '', d.issuing_authority || '', `Added ${formatDate(d.created_at)}`].filter(Boolean).join(' · ')}
                  </p>
                  {d.remarks && <p style={{ fontSize: 12, color: TEXT.secondary, margin: '3px 0 0' }}>{d.remarks}</p>}
                </div>
                <div style={{ display: 'flex', gap: 14, flex: 'none' }}>
                  {canOpen && <button type="button" data-tour="hr-doc-open" style={linkActionStyle} onClick={() => openDoc(d)}>View</button>}
                  {canEditDetails && <button type="button" data-tour="hr-doc-edit" style={linkActionStyle} onClick={() => openEdit(d)}>Edit details</button>}
                  {isHrMode && canDelete('hr', 'employees', d.created_by_id ?? null) && canFeature('hr', 'employees', 'documents', 'delete') && <button type="button" data-tour="hr-doc-delete" style={dangerActionStyle} onClick={() => setDeleteTarget(d)}>Delete</button>}
                </div>
              </div>
            )
          })}
        </div>
      )}
    </div>
  )
}
