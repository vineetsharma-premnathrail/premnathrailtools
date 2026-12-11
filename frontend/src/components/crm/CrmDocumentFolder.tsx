'use client'

import Select from '@/components/shared/Select'
import { useEffect, useState } from 'react'
import { ArrowSquareOut, MagnifyingGlass } from '@phosphor-icons/react'
import { crmApi } from '@/lib/api'
import { formatDateTime } from '@/lib/format'
import { extractErrorMessages } from '@/lib/validation'
import { CrmDocument } from '@/types'
import { inputStyle } from '@/components/crm/ui'
import { FormSheet, SheetSection, SheetIcon, FileDropZone, SHEET, sheetBtn, sheetInput, sheetHint, SheetError } from '@/components/shared/FormSheet'
import { pillStyle, smallSecondaryBtnStyle, smallDangerBtnStyle } from '@/components/shared/ui'
import ConfirmDialog from '@/components/erp/ConfirmDialog'
import { useAuth } from '@/hooks/useAuth'
import { useCan } from '@/lib/permissions'
import { crmRecordActionsApi } from '@/lib/crmRecordActionsApi'

/** A document the system generates from a record (e.g. a quotation PDF) —
 * listed with the uploaded files but opened live and never deleted from here. */
export type GeneratedDoc = { key: string; name: string; category: string; createdAt?: string; open: () => void }

// rnd: 'shared' = R&D has it, 'can' = one-click Share with R&D, 'from' = a file R&D shared with BD.
type Row = { key: string; name: string; category: string; createdAt?: string; by?: string; size?: number; generated?: boolean; open: () => void; docId?: number; rnd?: 'shared' | 'can' | 'from'; doc?: CrmDocument }

// related_sub_module values of files that belong to R&D (shown here only once R&D shares them).
const RND_SUB_MODULES = new Set(['rnd_task', 'rnd_requirement', 'technical_offer', 'rnd_request'])

/** Fixed panel height: the file list scrolls inside it once it is full, so
 * Client and Internal stay the same size however many files each holds. */
const PANEL_HEIGHT = 460

/** Used when the categories list is empty or can't be loaded. */
const FALLBACK_CATEGORY = 'Other'

/** Search box shown above both folders of a Documents tab; its text filters
 * both lists (name, category, uploader, date). */
export function DocumentSearch({ value, onChange }: { value: string; onChange: (v: string) => void }) {
  return (
    <div style={{ flex: '0 0 100%' }}>
      <div style={{ position: 'relative', maxWidth: 420 }}>
      <MagnifyingGlass size={15} color="#a8a29e" style={{ position: 'absolute', left: 12, top: '50%', transform: 'translateY(-50%)', pointerEvents: 'none' }} />
      <input
        type="search"
        value={value}
        onChange={(e) => onChange(e.target.value)}
        placeholder="Search documents by name, category, uploader or date…"
        aria-label="Search documents"
        style={{ ...inputStyle, paddingLeft: 34 }}
      />
      </div>
    </div>
  )
}

/** One folder (Client / Internal) of an inquiry's or tender's Documents tab:
 * newest-first file list with type, category, uploader and created date,
 * plus a drag-and-drop upload zone. Shared by Inquiry and Tender panels. */
export default function CrmDocumentFolder({ tourId, title, folderType, docs, generated = [], related, canModify, onUploaded, setError, query = '', sentToRnd = false }: {
  tourId?: string
  title: string
  folderType: 'client' | 'internal'
  docs: CrmDocument[]
  generated?: GeneratedDoc[]
  related: { module: 'inquiry' | 'tender'; id: number; universalId: string; orgId: number }
  canModify: boolean
  onUploaded: () => void
  setError: (v: string | string[]) => void
  query?: string
  /** The record was sent to R&D: BD files get a one-click "Share with R&D" (any time after). */
  sentToRnd?: boolean
}) {
  // Category choices come from CRM › Settings › Lists › Document Categories.
  const [categories, setCategories] = useState<string[]>([])
  const [docCategory, setDocCategory] = useState(FALLBACK_CATEGORY)
  const [uploading, setUploading] = useState(false)
  const [showUpload, setShowUpload] = useState(false)
  const [files, setFiles] = useState<File[]>([])
  const [uploadError, setUploadError] = useState<string | string[]>('')
  const [sharing, setSharing] = useState<number | null>(null)
  const { user } = useAuth()
  const { canFeature } = useCan()
  // Re-file (category / folder / note): Documents › Edit + the record in the user's Edit scope (canModify).
  // Delete: Documents › Delete, own uploads only unless admin (the server checks the same).
  const canEditDocs = canModify && canFeature('crm', 'inquiries_tenders', 'documents', 'edit')
  const canDeleteDoc = (d: CrmDocument) => canFeature('crm', 'inquiries_tenders', 'documents', 'delete')
    && (user?.role === 'admin' || d.created_by_id == null || d.created_by_id === user?.id)
  const [editingDoc, setEditingDoc] = useState<CrmDocument | null>(null)
  const [editForm, setEditForm] = useState({ doc_category: '', folder_type: 'client' as 'client' | 'internal', description: '' })
  const [savingEdit, setSavingEdit] = useState(false)
  const [editError, setEditError] = useState<string | string[]>('')
  const [deletingDoc, setDeletingDoc] = useState<CrmDocument | null>(null)
  const startEditDoc = (d: CrmDocument) => {
    setEditForm({ doc_category: d.doc_category || FALLBACK_CATEGORY, folder_type: d.folder_type === 'internal' ? 'internal' : 'client', description: d.description || '' })
    setEditError('')
    setEditingDoc(d)
    if (!categories.length) crmApi.listDocumentCategories().then((rows) => setCategories(rows.map((r) => r.label))).catch(() => {})
  }
  const saveEditDoc = async () => {
    if (!editingDoc) return
    setSavingEdit(true)
    setEditError('')
    try {
      await crmRecordActionsApi.updateDocument(editingDoc.id, { doc_category: editForm.doc_category, folder_type: editForm.folder_type, description: editForm.description.trim() || null })
      setEditingDoc(null)
      onUploaded()
    } catch (err) {
      setEditError(extractErrorMessages(err, `Could not save the details of ${editingDoc.file_name}. Reload the page and try again.`))
    } finally {
      setSavingEdit(false)
    }
  }
  const deleteDoc = async (d: CrmDocument) => {
    setDeletingDoc(null)
    try {
      await crmRecordActionsApi.deleteDocument(d.id)
      onUploaded()
    } catch (err) {
      setError(extractErrorMessages(err, `Could not delete ${d.file_name}. Reload the page and try again.`))
    }
  }
  const closeUpload = () => { if (!uploading) { setShowUpload(false); setFiles([]); setUploadError('') } }

  useEffect(() => {
    if (!canModify) return
    crmApi.listDocumentCategories()
      .then((rows) => {
        // Alphabetical, with the catch-all "Other" last. The first pick is the category marked default in
        // CRM › Settings › Lists (Set as default), else "Other".
        const labels = rows.map((r) => r.label)
          .sort((a, b) => (a === FALLBACK_CATEGORY ? 1 : b === FALLBACK_CATEGORY ? -1 : a.localeCompare(b)))
        setCategories(labels)
        const preset = (rows as { label: string; is_default?: boolean }[]).find((r) => r.is_default)?.label
        setDocCategory(preset || (labels.includes(FALLBACK_CATEGORY) || labels.length === 0 ? FALLBACK_CATEGORY : labels[0]))
      })
      .catch((err) => setError(extractErrorMessages(err, 'Could not load the document categories, so uploads will be filed as "Other". Reload the page to try again.')))
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [canModify])

  const handleUpload = async () => {
    if (files.length === 0) { setUploadError('Pick at least one file to upload — drag it onto the box or click to browse.'); return }
    setUploading(true)
    setUploadError('')
    try {
      await crmApi.uploadDocuments(
        { related_module: related.module, related_id: related.id, folder_type: folderType, doc_category: docCategory, universal_id: related.universalId, org_id: related.orgId },
        files
      )
      setShowUpload(false)
      setFiles([])
      onUploaded()
    } catch (err) {
      setUploadError(extractErrorMessages(err, `Upload to ${title} failed. Check the file is under the size limit and that you can edit this ${related.module}, then try again.`))
    } finally {
      setUploading(false)
    }
  }

  const shareWithRnd = async (docId: number, name: string) => {
    setSharing(docId)
    try {
      await crmApi.shareDocumentWithRnd(docId)
      onUploaded()
    } catch (err) {
      setError(extractErrorMessages(err, `Could not share ${name} with R&D. Reload the page and try again.`))
    } finally {
      setSharing(null)
    }
  }

  const rows: Row[] = [
    ...generated.map((g) => ({ key: g.key, name: g.name, category: g.category, createdAt: g.createdAt, generated: true, open: g.open })),
    ...docs.map((d) => {
      const fromRnd = !!d.shared_with_bd_at || d.folder_type === 'rnd' || RND_SUB_MODULES.has(d.related_sub_module || '')
      return {
      key: `doc-${d.id}`,
      docId: d.id,
      doc: fromRnd ? undefined : d,  // R&D's files are not re-filed or deleted from here
      rnd: (fromRnd ? 'from' : d.shared_via_tor ? 'shared' : sentToRnd && canModify ? 'can' : undefined) as Row['rnd'],
      name: d.file_name,
      category: d.doc_category === 'rnd_response' ? 'R&D Response' : fromRnd ? 'Shared by R&D' : (d.doc_category || 'Other'),
      createdAt: d.created_at,
      by: d.uploaded_by_name,
      size: d.file_size,
      open: async () => {
        try {
          await crmApi.openDocument(d)
        } catch (err) {
          setError(extractErrorMessages(err, `Could not open ${d.file_name}. It may have been moved on SharePoint; reload the page and try again.`))
        }
      },
    }
    }),
  ].sort((a, b) => (b.createdAt ? Date.parse(b.createdAt) : 0) - (a.createdAt ? Date.parse(a.createdAt) : 0))

  const q = query.trim().toLowerCase()
  const shown = q
    ? rows.filter((r) => [r.name, r.category, r.by, r.createdAt ? formatDateTime(r.createdAt) : ''].some((v) => v?.toLowerCase().includes(q)))
    : rows

  return (
    <div data-tour={tourId} style={{ position: 'relative', flex: '1 1 380px', minWidth: 0, height: PANEL_HEIGHT, boxSizing: 'border-box', padding: 16, borderRadius: 16, background: '#fff', border: '1px solid rgba(0,0,0,0.06)', boxShadow: '0 4px 14px rgba(15,23,42,0.05)', display: 'flex', flexDirection: 'column', gap: 12 }}>

      <div style={{ display: 'flex', alignItems: 'center', gap: 8 }}>
        <p style={{ fontSize: 13.5, fontWeight: 700, color: '#1f1108', margin: 0 }}>{title}</p>
        <span style={{ ...pillStyle('#c2410c'), padding: '2px 8px' }}>{q ? `${shown.length} of ${rows.length}` : rows.length}</span>
      </div>

      {shown.length === 0 ? (
        <p style={{ flex: 1, fontSize: 12.5, color: '#a8a29e', margin: 0, padding: '14px 0', textAlign: 'center' }}>
          {rows.length === 0 ? 'No documents yet.' : `No ${title.toLowerCase()} match "${query.trim()}".`}
        </p>
      ) : (
        <div style={{ flex: 1, minHeight: 0, alignSelf: 'stretch', display: 'flex', flexDirection: 'column', overflowY: 'auto', border: '1px solid rgba(0,0,0,0.06)', borderRadius: 12 }}>
          {shown.map((r, i) => {
            const type = fileType(r.name)
            return (
              <div key={r.key} style={{ flex: 'none', display: 'flex', alignItems: 'center', borderTop: i ? '1px solid rgba(0,0,0,0.05)' : 'none' }}>
              <button
                type="button"
                onClick={r.open}
                title={`Open ${r.name}`}
                style={{ flex: 1, minWidth: 0, display: 'flex', alignItems: 'center', gap: 12, textAlign: 'left', padding: '10px 12px', border: 'none', background: 'transparent', cursor: 'pointer', fontFamily: 'inherit' }}
                onMouseEnter={(e) => { e.currentTarget.style.background = 'rgba(255,122,69,0.05)' }}
                onMouseLeave={(e) => { e.currentTarget.style.background = 'transparent' }}
              >
                <span style={{ flex: 'none', width: 36, height: 36, borderRadius: 9, background: `${type.color}1a`, color: type.color, display: 'flex', alignItems: 'center', justifyContent: 'center', fontSize: 9.5, fontWeight: 800, letterSpacing: '.02em' }}>{type.label}</span>
                <span style={{ flex: 1, minWidth: 0 }}>
                  <span style={{ display: 'block', fontSize: 13, fontWeight: 600, color: '#1f1108', whiteSpace: 'nowrap', overflow: 'hidden', textOverflow: 'ellipsis' }}>{r.name}</span>
                  <span style={{ display: 'flex', flexWrap: 'wrap', alignItems: 'center', gap: 6, marginTop: 3 }}>
                    <span style={{ ...pillStyle(r.generated ? '#7c3aed' : '#57534e'), fontSize: 10.5, fontWeight: 600, padding: '1px 7px' }}>{r.category}</span>
                    <span style={{ fontSize: 11, color: '#78716c' }}>
                      {[r.createdAt ? formatDateTime(r.createdAt) : null, r.by, r.size ? formatSize(r.size) : null].filter(Boolean).join(' · ') || '—'}
                    </span>
                  </span>
                </span>
                <ArrowSquareOut size={15} color="#a8a29e" style={{ flex: 'none' }} />
              </button>
              {r.doc && canEditDocs && (
                <button type="button" data-tour="crm-doc-edit" onClick={() => startEditDoc(r.doc as CrmDocument)} title={`Change the category, folder or note of ${r.name}`} style={{ ...smallSecondaryBtnStyle, flex: 'none', marginRight: 6 }}>Edit</button>
              )}
              {r.doc && canDeleteDoc(r.doc) && (
                <button type="button" data-tour="crm-doc-delete" onClick={() => setDeletingDoc(r.doc as CrmDocument)} title={`Delete ${r.name}`} style={{ ...smallDangerBtnStyle, flex: 'none', marginRight: 10 }}>Delete</button>
              )}
              {r.rnd === 'shared' && <span title="R&D can open this file" style={{ ...pillStyle('#15803d'), flex: 'none', marginRight: 12, fontSize: 10.5, padding: '1px 7px' }}>With R&amp;D</span>}
              {r.rnd === 'can' && r.docId != null && (
                <button type="button" data-tour="crm-doc-share-rnd" disabled={sharing === r.docId} onClick={() => shareWithRnd(r.docId as number, r.name)}
                  title="Give this file to R&D — it shows in the requirement's Documents tab"
                  style={{ ...sheetBtn('secondary', SHEET.INK, sharing === r.docId), flex: 'none', marginRight: 10, height: 28, padding: '0 10px', fontSize: 12 }}>
                  <SheetIcon name="send" size={13} />{sharing === r.docId ? 'Sharing…' : 'Share with R&D'}
                </button>
              )}
              </div>
            )
          })}
        </div>
      )}

      {canModify && (
        <button type="button" onClick={() => { setUploadError(''); setFiles([]); setShowUpload(true) }} style={{ ...sheetBtn('secondary', SHEET.INK), flex: 'none', justifyContent: 'center', borderStyle: 'dashed' }}>
          <SheetIcon name="upload" size={16} color={SHEET.BLUE} />Upload to {title}
        </button>
      )}

      {editingDoc && (
        <FormSheet width={560} icon="edit" title={`Edit ${editingDoc.file_name}`} subtitle="Re-file this document: its category, the folder it sits in, and a note. The file itself is not changed."
          onClose={() => { if (!savingEdit) setEditingDoc(null) }} busy={savingEdit}
          footer={<>
            <button type="button" onClick={() => setEditingDoc(null)} disabled={savingEdit} style={sheetBtn('secondary', SHEET.INK, savingEdit)}>Cancel</button>
            <button type="button" onClick={saveEditDoc} disabled={savingEdit} style={sheetBtn('primary', SHEET.BLUE, savingEdit)}>
              <SheetIcon name="check" size={16} />{savingEdit ? 'Saving…' : 'Save changes'}
            </button>
          </>}>
          <div style={{ padding: '20px 24px' }}>
            <SheetError error={editError} />
            <SheetSection icon="tag" title="Category & folder">
              <div style={{ display: 'flex', flexWrap: 'wrap', gap: 12 }}>
                <div style={{ flex: '1 1 200px', maxWidth: 300 }}>
                  <Select value={editForm.doc_category} onChange={(e) => setEditForm((f) => ({ ...f, doc_category: e.target.value }))} style={sheetInput}>
                    {Array.from(new Set([...(categories.length ? categories : [FALLBACK_CATEGORY]), editForm.doc_category].filter(Boolean))).map((c) => <option key={c} value={c}>{c}</option>)}
                  </Select>
                </div>
                <div style={{ flex: '0 1 200px' }}>
                  <Select value={editForm.folder_type} onChange={(e) => setEditForm((f) => ({ ...f, folder_type: e.target.value as 'client' | 'internal' }))} style={sheetInput}>
                    <option value="client">Client Documents</option>
                    <option value="internal">Internal Documents</option>
                  </Select>
                </div>
              </div>
            </SheetSection>
            <SheetSection icon="doc" title="Note">
              <textarea value={editForm.description} onChange={(e) => setEditForm((f) => ({ ...f, description: e.target.value }))} rows={3} style={{ ...sheetInput, resize: 'vertical' }} placeholder="Optional note about this file" />
            </SheetSection>
          </div>
        </FormSheet>
      )}
      <ConfirmDialog
        open={!!deletingDoc}
        title={`Delete ${deletingDoc?.file_name || 'this document'}?`}
        message={`${deletingDoc?.file_name || 'The file'} is removed from this ${related.module}'s documents. This cannot be undone.`}
        onConfirm={() => deletingDoc && deleteDoc(deletingDoc)}
        onCancel={() => setDeletingDoc(null)}
      />

      {canModify && showUpload && (
        <FormSheet width={580} icon="upload" title={`Upload to ${title}`} subtitle={`Files are filed under this ${related.module}'s ${title} with the category you pick.`} onClose={closeUpload} busy={uploading}
          footer={<>
            <button type="button" onClick={closeUpload} disabled={uploading} style={sheetBtn('secondary', SHEET.INK, uploading)}>Cancel</button>
            <button type="button" onClick={handleUpload} disabled={uploading} style={sheetBtn('primary', SHEET.BLUE, uploading)}>
              <SheetIcon name="upload" size={16} />{uploading ? 'Uploading…' : `Upload${files.length ? ` ${files.length} file${files.length > 1 ? 's' : ''}` : ''}`}
            </button>
          </>}>
          <div style={{ padding: '20px 24px' }}>
            <SheetError error={uploadError} />
            <SheetSection icon="tag" title="Category">
              <Select value={docCategory} onChange={(e) => setDocCategory(e.target.value)} style={{ ...sheetInput, maxWidth: 300 }}>
                {(categories.length ? categories : [FALLBACK_CATEGORY]).map((c) => <option key={c} value={c}>{c}</option>)}
              </Select>
              <p style={sheetHint}>Choices come from CRM › Settings › Lists › Document Categories.</p>
            </SheetSection>
            <SheetSection icon="clip" title="Files">
              <FileDropZone files={files} onChange={setFiles} />
            </SheetSection>
          </div>
        </FormSheet>
      )}
    </div>
  )
}

function fileType(name: string): { label: string; color: string } {
  const ext = (name.split('.').pop() || '').toLowerCase()
  if (ext === 'pdf') return { label: 'PDF', color: '#dc2626' }
  if (['doc', 'docx', 'rtf'].includes(ext)) return { label: 'DOC', color: '#2563eb' }
  if (['xls', 'xlsx', 'csv'].includes(ext)) return { label: 'XLS', color: '#16a34a' }
  if (['ppt', 'pptx'].includes(ext)) return { label: 'PPT', color: '#ea580c' }
  if (['png', 'jpg', 'jpeg', 'gif', 'webp', 'bmp'].includes(ext)) return { label: 'IMG', color: '#9333ea' }
  if (['dwg', 'dxf', 'step', 'stp', 'igs'].includes(ext)) return { label: 'CAD', color: '#0891b2' }
  if (['zip', 'rar', '7z'].includes(ext)) return { label: 'ZIP', color: '#78716c' }
  return { label: ext ? ext.slice(0, 4).toUpperCase() : 'FILE', color: '#78716c' }
}

function formatSize(bytes: number): string {
  if (bytes < 1024) return `${bytes} B`
  if (bytes < 1024 * 1024) return `${Math.round(bytes / 1024)} KB`
  return `${(bytes / (1024 * 1024)).toFixed(1)} MB`
}
