'use client'

// Every file on a requirement that R&D may see, in one searchable list:
//  * Business team (CRM) — the Technical Offer Request and client files shared with it
//  * Tasks — files attached to a task and the assignee's work / updates
//    (listed only for the head and that task's people)
//  * R&D — R&D's own documents, Technical Offer files and response files
// Every uploaded file carries ONE category, picked at upload (required) — Customer
// Specification, Drawing, Calculation … — and the list filters by it. Upload only:
// documents are not created in the portal. R&D files stay in R&D until someone clicks
// "Share with BD" (any time) — then they show under the record's Internal Documents in CRM.
// Opening needs the Download right, uploading needs Upload (R&D: set by the R&D head).

import Select from '@/components/shared/Select'
import FilterMenu from '@/components/shared/FilterMenu'
import { useEffect, useState } from 'react'
import { rndApi } from '@/lib/api'
import { RndMyAccess, RndWorkDocument } from '@/types'
import { TEXT, BORDER, GLASS, SHADOWS } from '@/lib/theme'
import { chipBtnStyle, inputStyle as sharedInputStyle, pillStyle, secondaryBtnStyle } from '@/components/shared/ui'
import { formatDateTime } from '@/lib/format'
import { extractErrorMessages } from '@/lib/validation'
import { useEscapeKey } from '@/hooks/useEscapeKey'
import { useFormDraft } from '@/lib/formDraft'
import DraftBanner from '@/components/shared/DraftBanner'
import FileViewDownload from '@/components/shared/FileViewDownload'
import ConfirmDialog from '@/components/erp/ConfirmDialog'
import { FormSheet, SheetSection, SheetIcon, FileDropZone, Req, SHEET, sheetBtn, sheetInput, sheetLabel, sheetHint } from '@/components/shared/FormSheet'
import { RND_DOC_CATEGORIES, RND_DOC_CATEGORY_LABELS } from '@/types/rndIntake'

const sectionStyle: React.CSSProperties = {
  borderRadius: 18, background: GLASS.card, backdropFilter: GLASS.blur, WebkitBackdropFilter: GLASS.blur,
  border: `1px solid ${GLASS.border}`, boxShadow: SHADOWS.glass(), padding: 20, marginBottom: 16,
}
// Shared 34px control scale; list filters keep their own width.
const inputStyle: React.CSSProperties = { ...sharedInputStyle, background: 'rgba(255,255,255,.7)' }

type Group = 'all' | 'crm' | 'task' | 'rnd'
type Doc = RndWorkDocument & { category_label?: string | null; can_change_category?: boolean; can_replace?: boolean; can_delete?: boolean; task_closed?: boolean }
const GROUP_LABELS: Record<string, string> = { crm: 'Business team (CRM)', task: 'Tasks', rnd: 'R&D' }
const GROUP_HEX: Record<string, string> = { crm: '#2563EB', task: '#7C3AED', rnd: '#16A34A' }

const fmtSize = (n?: number | null) => (n == null ? '' : n < 1024 * 1024 ? `${Math.max(1, Math.round(n / 1024))} KB` : `${(n / 1024 / 1024).toFixed(1)} MB`)

export default function RequirementDocumentsTab({ source, recordId, access }: { source: 'inquiry' | 'tender'; recordId: number; access: RndMyAccess }) {
  const [docs, setDocs] = useState<Doc[] | null>(null)
  const [error, setError] = useState<string | string[]>('')
  const [uploading, setUploading] = useState(false)
  const [search, setSearch] = useState('')
  const [group, setGroup] = useState<Group>('all')
  const [categoryFilter, setCategoryFilter] = useState('')
  const [changing, setChanging] = useState<number | null>(null)
  const [sharing, setSharing] = useState<number | null>(null)
  const [replacing, setReplacing] = useState<number | null>(null)
  const [deleting, setDeleting] = useState<number | null>(null)
  const [confirmDelete, setConfirmDelete] = useState<Doc | null>(null)
  const [uploadOpen, setUploadOpen] = useState(false)
  const [files, setFiles] = useState<File[]>([])
  const [category, setCategory] = useState('')
  const [uploadError, setUploadError] = useState<string | string[]>('')
  useEscapeKey(uploadOpen && !uploading, () => setUploadOpen(false))
  const draft = useFormDraft(uploadOpen ? `rnd-doc-upload-${source}-${recordId}` : null, { category, files },
    (d) => { setCategory(d.category || '') })

  const load = () => rndApi.listAllRequirementDocuments(source, recordId)
    .then((d) => setDocs(d as Doc[]))
    .catch((err) => { setDocs([]); setError(extractErrorMessages(err, 'Could not load the documents.')) })
  useEffect(() => { load() }, [source, recordId]) // eslint-disable-line react-hooks/exhaustive-deps

  const upload = async () => {
    if (!category) { setUploadError('Pick a category — it decides how the file is filed (e.g. Drawing, Calculation, Customer Specification).'); return }
    if (!files.length) { setUploadError('Choose at least one file to upload.'); return }
    setUploading(true)
    setUploadError('')
    try {
      await rndApi.uploadWorkDocuments(source, recordId, files, { category })
      draft.clear()
      load()
      setFiles([])
      setCategory('')
      setUploadOpen(false)
    } catch (err) {
      setUploadError(extractErrorMessages(err, 'Upload failed. Check the files and try again.'))
    } finally {
      setUploading(false)
    }
  }

  const changeCategory = async (d: Doc, next: string) => {
    if (!next || next === d.category) return
    setChanging(d.id)
    setError('')
    try {
      await rndApi.setDocumentCategory(d.id, next)
      await load()
    } catch (err) {
      setError(extractErrorMessages(err, `Could not change the category of "${d.name}".`))
    } finally {
      setChanging(null)
    }
  }

  const toggleShare = async (d: Doc) => {
    setSharing(d.id)
    setError('')
    try {
      if (d.shared_with_bd) await rndApi.unshareDocumentWithBd(d.id)
      else await rndApi.shareDocumentWithBd(d.id)
      await load()
    } catch (err) {
      setError(extractErrorMessages(err, d.shared_with_bd ? `Could not stop sharing "${d.name}" with the BD team.` : `Could not share "${d.name}" with the BD team.`))
    } finally {
      setSharing(null)
    }
  }

  const replaceFile = async (d: Doc, file: File) => {
    setReplacing(d.id)
    setError('')
    try {
      await rndApi.replaceRequirementDocument(d.id, file)
      await load()
    } catch (err) {
      setError(extractErrorMessages(err, `Could not replace "${d.name}". Check the file and try again.`))
    } finally {
      setReplacing(null)
    }
  }

  const deleteFile = async (d: Doc) => {
    setDeleting(d.id)
    setError('')
    try {
      await rndApi.deleteRequirementDocument(d.id)
      await load()
    } catch (err) {
      setError(extractErrorMessages(err, `Could not delete "${d.name}". Refresh the page and try again.`))
    } finally {
      setDeleting(null)
    }
  }

  const all = docs || []
  const q = search.trim().toLowerCase()
  const shown = all.filter((d) =>
    (group === 'all' || d.group === group) &&
    (!categoryFilter || d.category === categoryFilter) &&
    (!q || [d.name, d.uploaded_by, d.context, d.category ? RND_DOC_CATEGORY_LABELS[d.category] : '', d.group ? GROUP_LABELS[d.group] : ''].some((v) => (v || '').toLowerCase().includes(q))),
  )
  const count = (g: Group) => (g === 'all' ? all.length : all.filter((d) => d.group === g).length)

  return (
    <div data-tour="rnd-req-documents" style={sectionStyle}>
      <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', gap: 10, flexWrap: 'wrap', margin: '0 0 6px' }}>
        <p style={{ fontSize: 12, fontWeight: 600, letterSpacing: '.05em', textTransform: 'uppercase', color: TEXT.secondary, margin: 0 }}>Documents</p>
        {access.upload && (
          <button data-tour="rnd-req-doc-upload" type="button" onClick={() => { setUploadError(''); setUploadOpen(true) }} style={sheetBtn('primary')}>
            <SheetIcon name="upload" size={15} />Upload documents
          </button>
        )}
      </div>
      <p style={{ fontSize: 12.5, color: TEXT.muted, margin: '0 0 14px' }}>
        Everything on this requirement in one place — files from the business team, task files and the documents R&amp;D uploaded. Each uploaded file has one category. {access.share_bd
          ? <>R&amp;D files stay in R&amp;D until you click <strong>Share with BD</strong> — you can share at any time, before or after the response.</>
          : <>R&amp;D files stay in R&amp;D until the R&amp;D head (or someone given <strong>Share with BD</strong>) shares them with the BD team.</>}
      </p>
      {error && (
        <div style={{ padding: '10px 14px', marginBottom: 12, borderRadius: 10, background: 'rgba(220,38,38,0.08)', border: '1px solid rgba(220,38,38,0.2)', color: '#b91c1c', fontSize: 13 }}>
          {Array.isArray(error) ? error.join(' ') : error}
        </div>
      )}

      <div style={{ display: 'flex', gap: 10, flexWrap: 'wrap', alignItems: 'center', marginBottom: 12 }}>
        <input
          data-tour="rnd-req-doc-search"
          style={{ ...inputStyle, flex: '1 1 260px', maxWidth: 380 }}
          value={search}
          onChange={(e) => setSearch(e.target.value)}
          placeholder="Search file name, uploaded by, task…"
        />
        <FilterMenu
          tourId="rnd-req-doc-category-filter"
          fields={[{ key: 'category', label: 'Category', value: categoryFilter, allLabel: 'All categories', options: [...RND_DOC_CATEGORIES, { value: 'technical_offer', label: 'Technical Offer' }].map((c) => ({ value: c.value, label: c.label })) }]}
          onChange={(_k, v) => setCategoryFilter(v)}
          onClear={() => setCategoryFilter('')}
        />
        <div data-tour="rnd-req-doc-groups" style={{ display: 'flex', gap: 6, flexWrap: 'wrap' }}>
          {(['all', 'crm', 'task', 'rnd'] as Group[]).map((g) => (
            <button key={g} type="button" onClick={() => setGroup(g)} style={chipBtnStyle(group === g)}>
              {g === 'all' ? 'All' : GROUP_LABELS[g]} ({count(g)})
            </button>
          ))}
        </div>
      </div>

      {docs === null ? (
        <p style={{ fontSize: 13, color: TEXT.muted }}>Loading…</p>
      ) : shown.length === 0 ? (
        <p style={{ fontSize: 13, color: TEXT.muted, marginBottom: 14 }}>
          {all.length === 0 ? 'None yet.' : 'No documents match — clear the search or pick another filter.'}
        </p>
      ) : (
        <div style={{ display: 'flex', flexDirection: 'column', gap: 8, marginBottom: 14, maxHeight: 520, overflowY: 'auto' }}>
          {shown.map((d) => {
            const hex = GROUP_HEX[d.group || 'rnd'] || '#78716c'
            const catLabel = d.category_label || (d.category ? RND_DOC_CATEGORY_LABELS[d.category] : null)
            return (
              <div key={d.id} style={{ display: 'flex', alignItems: 'center', gap: 12, padding: '10px 14px', borderRadius: 10, border: `1px solid ${BORDER.light}`, background: 'rgba(255,255,255,0.55)', flexWrap: 'wrap' }}>
                <span style={pillStyle(hex)}>{d.group ? GROUP_LABELS[d.group] || d.group : 'R&D'}</span>
                {d.can_change_category ? (
                  <Select aria-label={`Category of ${d.name}`} disabled={changing === d.id} value={d.category || ''} style={{ ...inputStyle, width: 'auto', flex: '0 0 200px' }} onChange={(e) => changeCategory(d, e.target.value)}>
                    {!d.category && <option value="">No category</option>}
                    {RND_DOC_CATEGORIES.map((c) => <option key={c.value} value={c.value}>{c.label}</option>)}
                  </Select>
                ) : catLabel ? <span style={pillStyle('#475569')}>{catLabel}</span> : null}
                <div style={{ flex: '1 1 260px', minWidth: 0 }}>
                  <span style={{ fontSize: 13, fontWeight: 600, color: TEXT.body, wordBreak: 'break-word' }}
                    title={access.download ? undefined : "You don't have the Download right on this requirement"}>{d.name}</span>
                  <p style={{ fontSize: 11.5, color: TEXT.muted, margin: '2px 0 0' }}>
                    {[d.context, d.file_size ? fmtSize(d.file_size) : null].filter(Boolean).join(' · ')}
                  </p>
                </div>
                <span style={{ fontSize: 11.5, color: TEXT.muted, whiteSpace: 'nowrap' }}>{d.uploaded_by || '—'} · {formatDateTime(d.uploaded_at)}</span>
                {d.group !== 'crm' && access.download && (d.shared_with_bd ? (
                  d.can_unshare_bd ? (
                    <button type="button" disabled={sharing === d.id} onClick={() => toggleShare(d)} title="Shared with the BD team — click to stop sharing"
                      style={{ ...secondaryBtnStyle, color: '#15803d', ...(sharing === d.id ? { opacity: 0.6, cursor: 'wait' } : {}) }}>
                      <SheetIcon name="check" size={14} />{sharing === d.id ? 'Updating…' : 'Shared with BD'}
                    </button>
                  ) : <span style={pillStyle('#15803d')} title="Visible to the BD team in CRM (Internal Documents)">Shared with BD</span>
                ) : access.share_bd && (
                  <button data-tour="rnd-req-doc-share-bd" type="button" disabled={sharing === d.id} onClick={() => toggleShare(d)}
                    title="Show this file to the BD team in CRM (Internal Documents)"
                    style={{ ...secondaryBtnStyle, ...(sharing === d.id ? { opacity: 0.6, cursor: 'wait' } : {}) }}>
                    <SheetIcon name="send" size={14} />{sharing === d.id ? 'Sharing…' : 'Share with BD'}
                  </button>
                ))}
                {d.can_replace && (d.group === 'task' || access.upload) && (
                  <label data-tour="rnd-req-doc-replace" title="Put a new file in place of this one — category and Share with BD stay as they are"
                    aria-disabled={replacing === d.id}
                    style={{ ...secondaryBtnStyle, ...(replacing === d.id ? { opacity: 0.6, cursor: 'wait' } : { cursor: 'pointer' }) }}>
                    <SheetIcon name="upload" size={14} />{replacing === d.id ? 'Replacing…' : 'Replace'}
                    <input type="file" hidden disabled={replacing === d.id} onChange={(e) => {
                      const f = e.target.files?.[0]
                      e.target.value = ''
                      if (f) replaceFile(d, f)
                    }} />
                  </label>
                )}
                {d.can_delete && (d.group === 'task' || access.upload) && (
                  <button type="button" data-tour="rnd-req-doc-delete" disabled={deleting === d.id} onClick={() => setConfirmDelete(d)}
                    aria-label={`Delete ${d.name}`} title="Delete this file"
                    style={{ ...secondaryBtnStyle, color: '#b91c1c', ...(deleting === d.id ? { opacity: 0.6, cursor: 'wait' } : {}) }}>
                    <SheetIcon name="trash" size={14} />{deleting === d.id ? 'Deleting…' : 'Delete'}
                  </button>
                )}
                {d.task_closed && (
                  <span style={{ fontSize: 11.5, color: TEXT.muted }} title="The task is completed — reopen it to replace or delete its files">Task completed</span>
                )}
                {access.download && (
                  <FileViewDownload hideName file={{ id: d.id, filename: d.name, size: d.file_size }}
                    getBlob={() => rndApi.getWorkDocumentBlob(d.id)} getPreviewUrl={() => rndApi.previewWorkDocument(d.id)} />
                )}
              </div>
            )
          })}
        </div>
      )}
      {!access.download && all.length > 0 && (
        <p style={{ fontSize: 12, color: TEXT.muted, margin: '0 0 12px' }}>You can see the list but not open files — ask the R&amp;D head for the Download right.</p>
      )}
      <ConfirmDialog open={!!confirmDelete} title="Delete file" danger confirmLabel="Delete"
        message={confirmDelete ? `Delete “${confirmDelete.name}” from this requirement? It can't be brought back from here.` : ''}
        onCancel={() => setConfirmDelete(null)}
        onConfirm={() => { const d = confirmDelete; setConfirmDelete(null); if (d) deleteFile(d) }} />
      {access.upload && uploadOpen && (
        <FormSheet tour="rnd-req-doc-upload-form" width={580} icon="upload" title="Upload Documents" subtitle="Added to this requirement's documents — shown in CRM only after you click Share with BD."
          onClose={() => setUploadOpen(false)} busy={uploading}
          footer={<>
            <button type="button" onClick={() => setUploadOpen(false)} disabled={uploading} style={sheetBtn('secondary', SHEET.INK, uploading)}>Cancel</button>
            <button type="button" onClick={upload} disabled={uploading} style={sheetBtn('primary', SHEET.BLUE, uploading)}>
              <SheetIcon name="upload" size={16} />{uploading ? 'Uploading…' : `Upload${files.length > 1 ? ` ${files.length} files` : ''}`}
            </button>
          </>}>
          <div style={{ padding: '20px 24px' }}>
            {uploadError && (
              <div style={{ padding: '10px 14px', marginBottom: 16, borderRadius: 10, background: 'rgba(220,38,38,0.08)', border: '1px solid rgba(220,38,38,0.2)', color: '#b91c1c', fontSize: 13 }}>
                {Array.isArray(uploadError) ? uploadError.join(' ') : uploadError}
              </div>
            )}
            <DraftBanner draft={draft} />
            <SheetSection icon="tag" title="Category">
              <label style={sheetLabel}>Category <Req /></label>
              <Select data-tour="rnd-req-doc-category" style={sheetInput} value={category} onChange={(e) => setCategory(e.target.value)}>
                <option value="">Select category…</option>
                {RND_DOC_CATEGORIES.map((c) => <option key={c.value} value={c.value}>{c.label}</option>)}
              </Select>
              <p style={sheetHint}>One category for the files in this upload. Technical Offers are uploaded from the Technical Offers tab.</p>
            </SheetSection>
            <SheetSection icon="clip" title="Files">
              <label style={sheetLabel}>Files <Req /></label>
              <FileDropZone files={files} onChange={setFiles} />
            </SheetSection>
          </div>
        </FormSheet>
      )}
    </div>
  )
}
