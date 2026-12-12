'use client'

import { useEffect, useMemo, useRef, useState } from 'react'
import { hrApi } from '@/lib/api'
import { UserDocument } from '@/types'
import { useCan } from '@/lib/permissions'
import { extractErrorMessages } from '@/lib/validation'
import { SHEET, sheetBtn, sheetHint } from '@/components/shared/FormSheet'
import { looksLikeImage, photoToJpeg, PhotoFormatError } from '@/lib/photoToJpeg'
import { DocumentOwner, StagedDocument, uploadChecklistFile } from '@/components/hr/employee/JoiningDocumentsChecklist'
import { Avatar } from '@/components/hr/masters/masterUi'
import ConfirmDialog from '@/components/erp/ConfirmDialog'

const MAX_BYTES = 10 * 1024 * 1024

/** The employee photo at the top of the HR form. It is the latest "Employee Photo"
 *  document (Documents section) that is not rejected; on a new record the picked
 *  photo is staged and uploaded right after the record is saved. */
export default function EmployeePhotoSlot({ owner, name, staged, onStage, refreshKey, onChanged }: {
  owner: DocumentOwner
  name: string
  staged: StagedDocument[]
  onStage: (docs: StagedDocument[]) => void
  /** Bumped by the parent when documents change elsewhere on the form. */
  refreshKey?: number
  onChanged?: () => void
}) {
  const { can, canFeature } = useCan()
  const seeDocs = canFeature('hr', 'employees', 'documents', 'view')
  const openFiles = canFeature('hr', 'employees', 'documents', 'export')
  const canUpload = can('hr', 'employees', owner ? 'edit' : 'create') && canFeature('hr', 'employees', 'documents', 'create')
  const canDelete = canFeature('hr', 'employees', 'documents', 'delete')
  const [photoDoc, setPhotoDoc] = useState<UserDocument | null>(null)
  const [savedUrl, setSavedUrl] = useState('')
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')
  const [tick, setTick] = useState(0)
  const [askRemove, setAskRemove] = useState(false)
  const fileRef = useRef<HTMLInputElement>(null)
  const stagedPhoto = staged.find((s) => s.key === 'photo') || null

  // Latest photo on the record.
  useEffect(() => {
    if (!owner || !seeDocs) return
    let live = true
    ;(owner.kind === 'user' ? hrApi.listEmployeeDocuments(owner.id) : hrApi.listWorkerDocuments(owner.id))
      .then((list) => {
        if (!live) return
        const photos = list.filter((d) => d.checklist_key === 'photo' && d.verification_status !== 'rejected').sort((a, b) => b.id - a.id)
        setPhotoDoc(photos[0] || null)
      })
      .catch((err) => { if (live) setError(extractErrorMessages(err, "Couldn't load the employee photo.")[0]) })
    return () => { live = false }
  }, [owner, seeDocs, tick, refreshKey])

  // Picked on a new record: preview the file itself.
  const stagedUrl = useMemo(() => (stagedPhoto ? URL.createObjectURL(stagedPhoto.file) : ''), [stagedPhoto])
  useEffect(() => () => { if (stagedUrl) URL.revokeObjectURL(stagedUrl) }, [stagedUrl])
  // Saved photo: fetched as a file (needs Documents › Export).
  const showSaved = !!owner && !!photoDoc && openFiles
  useEffect(() => {
    if (!owner || !photoDoc || !openFiles) return
    let objectUrl = ''
    let live = true
    ;(owner.kind === 'user' ? hrApi.getEmployeeDocumentBlob(owner.id, photoDoc.id) : hrApi.getWorkerDocumentBlob(owner.id, photoDoc.id))
      .then((blob) => { if (!live) return; objectUrl = URL.createObjectURL(blob); setSavedUrl(objectUrl) })
      .catch((err) => { if (live) setError(extractErrorMessages(err, "Couldn't open the employee photo.")[0]) })
    return () => { live = false; if (objectUrl) URL.revokeObjectURL(objectUrl) }
  }, [owner, photoDoc, openFiles])
  const url = stagedUrl || (showSaved ? savedUrl : '')

  const pick = async (file: File | undefined) => {
    if (fileRef.current) fileRef.current.value = ''
    if (!file) return
    setError('')
    if (!looksLikeImage(file)) { setError(`'${file.name}' is not a photo. Choose a picture (JPG, PNG, WebP, GIF, BMP…).`); return }
    if (file.size > MAX_BYTES) { setError(`'${file.name}' is ${(file.size / 1024 / 1024).toFixed(1)} MB; a photo can be at most ${MAX_BYTES / 1024 / 1024} MB. Use a smaller image.`); return }
    // Any readable format is saved as one JPEG (owner, 2026-12-11).
    try { file = await photoToJpeg(file) } catch (err) { setError(err instanceof PhotoFormatError ? err.message : `Couldn't read '${file.name}' as a picture. Save it as JPG and upload that.`); return }
    const doc: StagedDocument = { key: 'photo', file, document_number: '', issue_date: '', expiry_date: '', remarks: '' }
    if (!owner) { onStage([...staged.filter((s) => s.key !== 'photo'), doc]); return }
    setBusy(true)
    try {
      await uploadChecklistFile(owner, doc)
      setTick((t) => t + 1)
      onChanged?.()
    } catch (err) {
      setError(extractErrorMessages(err, `Couldn't upload '${file.name}'.`)[0])
    } finally { setBusy(false) }
  }

  // Remove: a photo picked on a new record is just dropped; a saved one is deleted from Documents.
  const remove = async () => {
    setAskRemove(false)
    setError('')
    if (stagedPhoto) { onStage(staged.filter((s) => s.key !== 'photo')); return }
    if (!owner || !photoDoc) return
    setBusy(true)
    try {
      await (owner.kind === 'user' ? hrApi.deleteEmployeeDocument(owner.id, photoDoc.id) : hrApi.deleteWorkerDocument(owner.id, photoDoc.id))
      setPhotoDoc(null)
      setSavedUrl('')
      setTick((t) => t + 1)
      onChanged?.()
    } catch (err) {
      setError(extractErrorMessages(err, "Couldn't remove the photo.")[0])
    } finally { setBusy(false) }
  }

  const initials = (name || '?').split(/\s+/).filter(Boolean).slice(0, 2).map((w) => w[0]?.toUpperCase()).join('') || '?'
  const hasPhoto = !!stagedPhoto || !!photoDoc

  return (
    // Compact column: sits at the left of "1. Workforce Information", the fields fill the rest of the width.
    <div data-tour="hr-prof-photo" style={{ display: 'flex', flexDirection: 'column', alignItems: 'center', gap: 8, width: 140, textAlign: 'center' }}>
      <div style={{ width: 112, height: 112, borderRadius: 14, overflow: 'hidden', flexShrink: 0, border: `1px solid ${SHEET.LINE}`, background: '#F1F5F9',
        display: 'flex', alignItems: 'center', justifyContent: 'center', fontSize: 30, fontWeight: 700, color: SHEET.MUTED }}>
        {url
          // eslint-disable-next-line @next/next/no-img-element
          ? <img src={url} alt={`Photo of ${name || 'the employee'}`} style={{ width: '100%', height: '100%', objectFit: 'cover' }} />
          : initials}
      </div>
      <div style={{ minWidth: 0, width: '100%' }}>
        <div style={{ fontSize: 13, fontWeight: 600, color: SHEET.INK, marginBottom: 6 }}>Employee Photo</div>
        {canUpload && (
          <>
            <input ref={fileRef} type="file" accept="image/*,.heic,.heif,.jfif,.avif" style={{ display: 'none' }} onChange={(e) => pick(e.target.files?.[0])} />
            <button type="button" disabled={busy} onClick={() => fileRef.current?.click()} style={sheetBtn('secondary', SHEET.BLUE, busy)}>
              {busy ? 'Saving…' : hasPhoto ? 'Change Photo' : 'Upload Photo'}
            </button>
          </>
        )}
        {hasPhoto && (stagedPhoto || canDelete) && (
          <button type="button" disabled={busy} onClick={() => setAskRemove(true)} style={{ ...sheetBtn('secondary', '#DC2626', busy), marginTop: 6 }}>
            Remove Photo
          </button>
        )}
        <ConfirmDialog open={askRemove} title="Remove the employee photo?" confirmLabel="Remove"
          message={stagedPhoto ? 'The picked photo will not be uploaded.' : `The photo of ${name || 'this employee'} is deleted from the record's Documents. You can upload a new one any time.`}
          onConfirm={remove} onCancel={() => setAskRemove(false)} />
        <p style={{ ...sheetHint, margin: '6px 0 0' }}>
          {stagedPhoto ? 'Uploads when the record is saved.'
            : photoDoc && !openFiles ? 'A photo is on the record; your role cannot open employee files.'
            : photoDoc && photoDoc.verification_status !== 'verified' ? 'Awaiting HR verification in Documents below.'
            : !seeDocs ? 'Your role does not include HR › Employees › Documents.'
            : 'Passport size, plain background. Any photo format (JPG, PNG, WebP, GIF, BMP…), up to 10 MB — saved as JPG.'}
        </p>
        {error && <p style={{ ...sheetHint, margin: '4px 0 0', color: '#DC2626' }}>{error}</p>}
      </div>
    </div>
  )
}

/** The employee photo in a page header: the latest non-rejected "Employee Photo" document, else the initials avatar. */
export function EmployeeHeaderPhoto({ owner, name, fallbackUrl, size = 52 }: { owner: DocumentOwner; name: string; fallbackUrl?: string | null; size?: number }) {
  const { canFeature } = useCan()
  const allowed = canFeature('hr', 'employees', 'documents', 'view') && canFeature('hr', 'employees', 'documents', 'export')
  const [url, setUrl] = useState('')
  // Keyed on kind + id: callers may pass a fresh owner object every render.
  const kind = owner?.kind
  const ownerId = owner?.id
  useEffect(() => {
    if (!kind || !ownerId || !allowed) return
    let live = true
    let objectUrl = ''
    ;(kind === 'user' ? hrApi.listEmployeeDocuments(ownerId) : hrApi.listWorkerDocuments(ownerId))
      .then((list) => {
        const photo = list.filter((d) => d.checklist_key === 'photo' && d.verification_status !== 'rejected').sort((a, b) => b.id - a.id)[0]
        if (!photo || !live) return null
        return kind === 'user' ? hrApi.getEmployeeDocumentBlob(ownerId, photo.id) : hrApi.getWorkerDocumentBlob(ownerId, photo.id)
      })
      .then((blob) => { if (blob && live) { objectUrl = URL.createObjectURL(blob); setUrl(objectUrl) } })
      .catch(() => { /* no photo: the initials avatar stays */ })
    return () => { live = false; if (objectUrl) URL.revokeObjectURL(objectUrl) }
  }, [kind, ownerId, allowed])
  // eslint-disable-next-line @next/next/no-img-element
  if (url) return <img src={url} alt={`Photo of ${name}`} style={{ width: size, height: size, borderRadius: '50%', objectFit: 'cover', flexShrink: 0, border: `1px solid ${SHEET.LINE}` }} />
  return <Avatar name={name} url={fallbackUrl ?? null} id={owner?.id} size={size} />
}
