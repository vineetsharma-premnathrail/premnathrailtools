'use client'

import RememberedInput, { rememberValues } from '@/components/shared/RememberedInput'
import Select from '@/components/shared/Select'
import { useEffect, useRef, useState } from 'react'
import { hrApi } from '@/lib/api'
import { extractErrorMessages } from '@/lib/validation'
import type { HrTravelAttachment, HrTravelRequest } from '@/types'
import DateField from '@/components/erp/DateField'
import { SheetColumns, SheetSection, SheetIcon, Optional, Req, SHEET, sheetBtn, sheetInput, sheetLabel } from '@/components/shared/FormSheet'
import { FormDialog, ErrorBanner, SuccessBanner, Pill, fmtDate, fmtDateTime, fmtINR, titleCase } from './adminUi'
import ConfirmDialog from '@/components/erp/ConfirmDialog'
import FileViewDownload from '@/components/shared/FileViewDownload'
import { formatFileSize } from '@/components/shared/AttachmentPreview'
import { DetailGroup, DetailRow, smallDangerBtnStyle, smallPrimaryBtnStyle } from '@/components/shared/ui'
import { TEXT } from '@/lib/theme'

export const TRAVEL_MODE_LABELS: Record<string, string> = {
  cab: 'Cab', air: 'Air', train: 'Train', bus: 'Bus', car: 'Own / hired car', company_vehicle: 'Company vehicle', other: 'Other',
}
export const TRAVEL_STATUS_LABELS: Record<string, string> = { pending: 'Pending', approved: 'Approved', rejected: 'Rejected', cancelled: 'Cancelled', completed: 'Completed' }
export const TRAVEL_STATUS_HEX: Record<string, string> = { pending: '#F59E0B', approved: '#2563EB', rejected: '#DC2626', cancelled: '#64748B', completed: '#16A34A' }
export const TRAVEL_DOC_TYPE_LABELS: Record<string, string> = {
  ticket: 'Ticket', booking: 'Hotel / cab booking', approval_letter: 'Approval letter', itinerary: 'Itinerary', visa: 'Visa / permit', other: 'Other',
}
/** Document type is typed (owner, 2026-12-05); earlier typed values and the
 *  usual types come up as suggestions. Stored as typed (known types map to their key). */
function DocTypeInput({ value, onChange, tour }: { value: string; onChange: (v: string) => void; tour?: string }) {
  return (
    <>
      <RememberedInput storageKey="travel.doctype" tour={tour} ariaLabel="Document type" maxLength={30} value={value} onChange={onChange}
        placeholder="e.g. Ticket, Hotel booking, Cab bill" defaults={Object.values(TRAVEL_DOC_TYPE_LABELS)} />
    </>
  )
}

const TRAVEL_FILE_ACCEPT = 'image/*,.pdf,.doc,.docx,.xls,.xlsx,.txt'
const MAX_TRAVEL_FILE_MB = 10

/** 'HH:MM:SS' or 'HH:MM' -> 'HH:MM' ('' when empty). */
export const hhmm = (t?: string | null) => (t ? t.slice(0, 5) : '')

/** '05-12-2026, 09:30' - the date plus the time when one was given. */
export function travelWhen(date?: string | null, time?: string | null): string {
  if (!date) return '—'
  return time ? `${fmtDate(date)}, ${hhmm(time)}` : fmtDate(date)
}

/** Departure – return, with times, for lists and summaries. */
export function travelDates(t: HrTravelRequest): string {
  return `${travelWhen(t.depart_date, t.depart_time)}${t.return_date ? ` – ${travelWhen(t.return_date, t.return_time)}` : ''}`
}

/** Files over the size limit, as plain messages (checked before upload). */
function oversize(files: File[]): string[] {
  return files.filter((f) => f.size > MAX_TRAVEL_FILE_MB * 1024 * 1024)
    .map((f) => `${f.name} is ${(f.size / 1024 / 1024).toFixed(1)} MB; each file can be at most ${MAX_TRAVEL_FILE_MB} MB. Compress it or scan it at a lower resolution.`)
}

const row: React.CSSProperties = { display: 'flex', flexWrap: 'wrap', gap: 12 }

function Fld({ label, children, basis = 200, grow = false, max, req = false }: { label: string; children: React.ReactNode; basis?: number; grow?: boolean; max?: number; req?: boolean }) {
  return (
    <div style={{ flex: grow ? `1 1 ${basis}px` : `0 1 ${basis}px`, minWidth: Math.min(basis, 130), maxWidth: max }}>
      <label style={sheetLabel}>{label}{req && <> <Req /></>}</label>
      {children}
    </div>
  )
}

export function TravelFormDialog({
  open, request, onClose, onSaved,
}: {
  open: boolean
  request?: HrTravelRequest | null
  onClose: () => void
  /** `note` explains files that could not be attached (the request itself was saved). */
  onSaved: (t: HrTravelRequest, note?: string) => void
}) {
  const blank = {
    purpose: '', from_city: '', to_city: '', depart_date: '', depart_time: '', return_date: '', return_time: '', travel_mode: 'cab',
    accommodation_required: false, advance_required: '', estimated_cost: '', project_reference: '',
  }
  const [f, setF] = useState(blank)
  const [saving, setSaving] = useState(false)
  const [error, setError] = useState<string[]>([])
  // Files picked on a new request; uploaded right after it is created.
  const [files, setFiles] = useState<File[]>([])
  const [docType, setDocType] = useState('Ticket')
  const fileInput = useRef<HTMLInputElement>(null)

  useEffect(() => {
    if (!open) return
    setError([])
    setFiles([])
    setDocType('Ticket')
    setF(request ? {
      purpose: request.purpose, from_city: request.from_city, to_city: request.to_city, depart_date: request.depart_date,
      depart_time: hhmm(request.depart_time), return_date: request.return_date || '', return_time: hhmm(request.return_time),
      travel_mode: request.travel_mode, accommodation_required: request.accommodation_required,
      advance_required: Number(request.advance_required) ? String(request.advance_required) : '',
      estimated_cost: request.estimated_cost != null ? String(request.estimated_cost) : '', project_reference: request.project_reference || '',
    } : blank)
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [open, request])

  const set = <K extends keyof typeof blank>(k: K) => (v: (typeof blank)[K]) => setF((p) => ({ ...p, [k]: v }))
  const money = (v: string) => v.replace(/[^0-9.]/g, '')

  const save = async () => {
    const problems: string[] = []
    if (!f.purpose.trim()) problems.push('Describe the purpose of the trip.')
    if (!f.from_city.trim()) problems.push('Enter the city you are travelling from.')
    if (!f.to_city.trim()) problems.push('Enter the destination city.')
    if (!f.depart_date) problems.push('Pick the departure date.')
    if (f.depart_date && f.return_date && f.return_date < f.depart_date) problems.push('Return date cannot be before the departure date.')
    if (f.return_time && !f.return_date) problems.push('Pick the return date for the return time, or clear the return time.')
    if (f.depart_date && f.return_date === f.depart_date && f.depart_time && f.return_time && f.return_time <= f.depart_time) {
      problems.push('On a same-day trip the return time must be after the departure time.')
    }
    problems.push(...oversize(files))
    if (problems.length) { setError(problems); return }
    setSaving(true); setError([])
    const payload = {
      purpose: f.purpose.trim(), from_city: f.from_city.trim(), to_city: f.to_city.trim(), depart_date: f.depart_date,
      depart_time: f.depart_time || null, return_date: f.return_date || null, return_time: f.return_time || null, travel_mode: f.travel_mode, accommodation_required: f.accommodation_required,
      advance_required: f.advance_required || '0', estimated_cost: f.estimated_cost || null, project_reference: f.project_reference || null,
    }
    try {
      let t = request ? await hrApi.updateTravel(request.id, payload) : await hrApi.createTravel(payload)
      rememberValues('travel.city', payload.from_city, payload.to_city)
      let note: string | undefined
      if (!request && files.length) {
        // The request is already submitted; a failed upload must not undo it.
        try {
          t = await hrApi.uploadTravelAttachments(t.id, files, docType)
          rememberValues('travel.doctype', docType)
        } catch (err) {
          note = `${t.request_no} was submitted, but the files were not attached: ${extractErrorMessages(err, 'the upload failed.').join(' ')} Open the request and add them again.`
        }
      }
      onSaved(t, note)
    } catch (err) {
      setError(extractErrorMessages(err, 'The travel request could not be saved.'))
    } finally {
      setSaving(false)
    }
  }

  return (
    <FormDialog
      open={open}
      icon={request ? 'edit' : 'truck'}
      title={request ? `Edit ${request.request_no}` : 'New travel request'}
      subtitle={request ? `${request.from_city} → ${request.to_city} — changes go to the approver.` : 'Goes to your reporting manager for approval (or to HR if you have no manager set).'}
      onClose={onClose}
      busy={saving}
      maxWidth={960}
      bare
      footer={<>
        <button type="button" style={sheetBtn('secondary', SHEET.INK, saving)} onClick={onClose} disabled={saving}>Cancel</button>
        <button type="button" data-tour="hr-travel-form-save" style={sheetBtn('primary', SHEET.BLUE, saving)} onClick={save} disabled={saving}><SheetIcon name={request ? 'check' : 'send'} size={16} />{saving ? 'Saving…' : request ? 'Save changes' : 'Submit request'}</button>
      </>}
    >
      <SheetColumns
        left={<>
          <ErrorBanner error={error} />
          <SheetSection icon="list" title="Trip">
            <label style={sheetLabel}>Purpose <Req /></label>
            <textarea rows={2} data-tour="hr-travel-form-purpose" style={{ ...sheetInput, resize: 'vertical' }} value={f.purpose} onChange={(e) => set('purpose')(e.target.value)} placeholder="Customer site visit, vendor audit, training…" />
            <div style={{ ...row, marginTop: 12 }}>
              <Fld label="From" req basis={180} grow max={260}><RememberedInput storageKey="travel.city" tour="hr-travel-form-from" ariaLabel="From" value={f.from_city} onChange={set('from_city')} /></Fld>
              <Fld label="To" req basis={180} grow max={260}><RememberedInput storageKey="travel.city" tour="hr-travel-form-to" ariaLabel="To" value={f.to_city} onChange={set('to_city')} /></Fld>
            </div>
          </SheetSection>
          <SheetSection icon="calendar" title="Schedule">
            <div data-tour="hr-travel-form-dates" style={row}>
              <Fld label="Departure date" req basis={160}><DateField value={f.depart_date} onChange={set('depart_date')} /></Fld>
              <Fld label="Departure time" basis={130}><input type="time" data-tour="hr-travel-form-depart-time" style={sheetInput} value={f.depart_time} onChange={(e) => set('depart_time')(e.target.value)} /></Fld>
            </div>
            <div style={{ ...row, marginTop: 12 }}>
              <Fld label="Return date" basis={160}><DateField value={f.return_date} onChange={set('return_date')} /></Fld>
              <Fld label="Return time" basis={130}><input type="time" data-tour="hr-travel-form-return-time" style={sheetInput} value={f.return_time} onChange={(e) => set('return_time')(e.target.value)} /></Fld>
            </div>
            <div style={{ ...row, marginTop: 12 }}>
              <Fld label="Mode" basis={180}>
                <Select data-tour="hr-travel-form-mode" style={sheetInput} value={f.travel_mode} onChange={(e) => set('travel_mode')(e.target.value)}>
                  {Object.entries(TRAVEL_MODE_LABELS).map(([k, v]) => <option key={k} value={k}>{v}</option>)}
                </Select>
              </Fld>
            </div>
            <label data-tour="hr-travel-form-accommodation" style={{ display: 'flex', alignItems: 'center', gap: 8, fontSize: 13, color: SHEET.BODY, cursor: 'pointer', marginTop: 14 }}>
              <input type="checkbox" checked={f.accommodation_required} onChange={(e) => set('accommodation_required')(e.target.checked)} />
              Accommodation required
            </label>
          </SheetSection>
        </>}
        right={<>
          <SheetSection icon="rupee" title="Cost">
            <label style={sheetLabel}>Estimated cost (₹)</label>
            <input data-tour="hr-travel-form-cost" style={sheetInput} inputMode="decimal" value={f.estimated_cost} onChange={(e) => set('estimated_cost')(money(e.target.value))} />
          </SheetSection>
          <SheetSection icon="link" title="Reference" extra={<Optional />}>
            <label style={sheetLabel}>Project / reference</label>
            <input data-tour="hr-travel-form-project" style={sheetInput} value={f.project_reference} onChange={(e) => set('project_reference')(e.target.value)} />
          </SheetSection>
          {!request && (
            <SheetSection icon="clip" title="Documents" extra={<Optional />}>
              <p style={{ fontSize: 12, color: TEXT.muted, margin: '0 0 10px' }}>Tickets, bookings or an approval letter. You can also add files later from the request.</p>
              <label style={sheetLabel}>Document type</label>
              <DocTypeInput tour="hr-travel-form-doc-type" value={docType} onChange={setDocType} />
              <label style={{ ...sheetLabel, marginTop: 12 }}>Files (up to {MAX_TRAVEL_FILE_MB} MB each)</label>
              <input ref={fileInput} type="file" multiple accept={TRAVEL_FILE_ACCEPT} data-tour="hr-travel-form-files" style={sheetInput}
                onChange={(e) => { const picked = Array.from(e.target.files || []); setFiles((cur) => [...cur, ...picked]); if (fileInput.current) fileInput.current.value = '' }} />
              {files.length > 0 && (
                <div style={{ display: 'flex', flexDirection: 'column', gap: 6, marginTop: 8 }}>
                  {files.map((file, i) => (
                    <div key={`${file.name}-${i}`} style={{ display: 'flex', alignItems: 'center', gap: 8, fontSize: 12.5, color: SHEET.BODY }}>
                      <span style={{ flex: 1, minWidth: 0, overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap' }} title={file.name}>{file.name} · {formatFileSize(file.size)}</span>
                      <button type="button" style={smallDangerBtnStyle} onClick={() => setFiles((cur) => cur.filter((_, j) => j !== i))} aria-label={`Remove ${file.name}`}>Remove</button>
                    </div>
                  ))}
                </div>
              )}
            </SheetSection>
          )}
        </>}
      />
    </FormDialog>
  )
}

/** Compact read-only summary used in approval cards and the HR list. */
export function TravelSummary({ t }: { t: HrTravelRequest }) {
  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: 3, fontSize: 12.5, color: TEXT.body }}>
      <span style={{ fontSize: 14, fontWeight: 700, color: TEXT.heading }}>{t.from_city} → {t.to_city}</span>
      <span>{travelDates(t)} · {TRAVEL_MODE_LABELS[t.travel_mode] || titleCase(t.travel_mode)}{t.accommodation_required ? ' · stay needed' : ''}</span>
      <span style={{ color: TEXT.muted }}>{t.purpose}</span>
      <span style={{ color: TEXT.muted }}>
        Est. {fmtINR(t.estimated_cost)}{Number(t.advance_required) > 0 ? ` · advance ${fmtINR(t.advance_required)}` : ''}{t.project_reference ? ` · ${t.project_reference}` : ''}
      </span>
    </div>
  )
}

/** Files on a travel request: list with View / Download, Remove for the
 *  uploader while pending, and Add for the traveller or HR. */
export function TravelFiles({ request, onChanged }: { request: HrTravelRequest; onChanged: (t: HrTravelRequest) => void }) {
  const [docType, setDocType] = useState('Ticket')
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState<string[]>([])
  const [notice, setNotice] = useState('')
  const [removing, setRemoving] = useState<HrTravelAttachment | null>(null)
  const fileInput = useRef<HTMLInputElement>(null)
  const files = request.attachments || []

  const upload = async (picked: File[]) => {
    if (!picked.length) return
    const tooBig = oversize(picked)
    if (tooBig.length) { setError(tooBig); return }
    setBusy(true); setError([]); setNotice('')
    try {
      const t = await hrApi.uploadTravelAttachments(request.id, picked, docType)
      rememberValues('travel.doctype', docType)
      setNotice(`${picked.length} file${picked.length === 1 ? '' : 's'} attached.`)
      onChanged(t)
    } catch (err) {
      setError(extractErrorMessages(err, 'The files could not be attached.'))
    } finally {
      setBusy(false)
      if (fileInput.current) fileInput.current.value = ''
    }
  }

  const remove = async () => {
    const a = removing
    setRemoving(null)
    if (!a) return
    setBusy(true); setError([]); setNotice('')
    try {
      const t = await hrApi.deleteTravelAttachment(request.id, a.id)
      setNotice(`${a.filename} removed.`)
      onChanged(t)
    } catch (err) {
      setError(extractErrorMessages(err, `${a.filename} could not be removed.`))
    } finally {
      setBusy(false)
    }
  }

  return (
    <div data-tour="hr-travel-files">
      <ErrorBanner error={error} />
      <SuccessBanner message={notice} />
      {files.length === 0 ? (
        <p style={{ fontSize: 13, color: TEXT.muted, margin: '0 0 8px' }}>No files attached yet.</p>
      ) : (
        <div style={{ display: 'flex', flexDirection: 'column', gap: 8, marginBottom: 10 }}>
          {files.map((a) => (
            <div key={a.id} style={{ display: 'flex', alignItems: 'center', gap: 10, flexWrap: 'wrap' }}>
              <Pill hex="#2563EB" label={TRAVEL_DOC_TYPE_LABELS[a.doc_type] || titleCase(a.doc_type)} />
              <div style={{ flex: '1 1 220px', minWidth: 0 }}>
                <FileViewDownload file={{ id: a.id, filename: a.filename, size: a.file_size }} getBlob={() => hrApi.getTravelAttachmentBlob(request.id, a.id)} />
                <div style={{ fontSize: 11.5, color: TEXT.muted }}>
                  {formatFileSize(a.file_size)}{a.uploaded_by_name ? ` · ${a.uploaded_by_name}` : ''}{a.created_at ? ` · ${fmtDateTime(a.created_at)}` : ''}
                </div>
              </div>
              {a.can_delete && <button type="button" style={smallDangerBtnStyle} disabled={busy} onClick={() => setRemoving(a)}>Remove</button>}
            </div>
          ))}
        </div>
      )}
      {request.can_attach && (
        <div style={{ display: 'flex', gap: 8, alignItems: 'center', flexWrap: 'wrap' }}>
          <div style={{ flex: '0 1 200px', minWidth: 160 }}>
            <DocTypeInput tour="hr-travel-files-type" value={docType} onChange={setDocType} />
          </div>
          <input ref={fileInput} type="file" multiple accept={TRAVEL_FILE_ACCEPT} style={{ display: 'none' }}
            onChange={(e) => upload(Array.from(e.target.files || []))} />
          <button type="button" data-tour="hr-travel-files-add" style={smallPrimaryBtnStyle} disabled={busy} onClick={() => fileInput.current?.click()}>
            {busy ? 'Working…' : '+ Add files'}
          </button>
          <span style={{ fontSize: 11.5, color: TEXT.muted }}>Up to {MAX_TRAVEL_FILE_MB} MB each.</span>
        </div>
      )}
      <ConfirmDialog
        open={!!removing}
        title={`Remove ${removing?.filename || 'file'}?`}
        message="The file is taken off this travel request."
        confirmLabel="Remove"
        cancelLabel="Keep it"
        onConfirm={remove}
        onCancel={() => setRemoving(null)}
      />
    </div>
  )
}

/** Read-only view of one travel request with its files. Opens from My Travel,
 *  HR › Travel and Approvals. */
export function TravelDetailDialog({ request, onClose, onChanged }: {
  request: HrTravelRequest | null
  onClose: () => void
  onChanged?: (t: HrTravelRequest) => void
}) {
  // The latest copy after a file was added / removed here (the parent's row may still be the old one).
  const [changed, setChanged] = useState<HrTravelRequest | null>(null)
  const t = changed && request && changed.id === request.id ? changed : request
  const close = () => { setChanged(null); onClose() }
  if (!t) return null
  return (
    <FormDialog
      open={!!t}
      icon="truck"
      tour="hr-travel-detail"
      title={`${t.request_no} — ${t.from_city} → ${t.to_city}`}
      subtitle={`${t.user_name || ''}${t.employee_code ? ` (${t.employee_code})` : ''}${t.user_department ? ` · ${t.user_department}` : ''}`}
      onClose={close}
      maxWidth={720}
      footer={<button type="button" style={sheetBtn('secondary', SHEET.INK, false)} onClick={close}>Close</button>}
    >
      <div style={{ display: 'flex', gap: 8, alignItems: 'center', flexWrap: 'wrap' }}>
        <Pill hex={TRAVEL_STATUS_HEX[t.status] || '#64748B'} label={TRAVEL_STATUS_LABELS[t.status] || t.status} />
        <span style={{ fontSize: 13, color: TEXT.body }}>{t.purpose}</span>
      </div>
      <DetailGroup title="Schedule">
        <DetailRow label="Departure">{travelWhen(t.depart_date, t.depart_time)}</DetailRow>
        <DetailRow label="Return">{t.return_date ? travelWhen(t.return_date, t.return_time) : null}</DetailRow>
        <DetailRow label="Mode">{TRAVEL_MODE_LABELS[t.travel_mode] || titleCase(t.travel_mode)}{t.accommodation_required ? ' · accommodation needed' : ''}</DetailRow>
      </DetailGroup>
      <DetailGroup title="Cost">
        <DetailRow label="Estimated cost">{t.estimated_cost != null ? fmtINR(t.estimated_cost) : null}</DetailRow>
        <DetailRow label="Advance">{Number(t.advance_required) > 0 ? fmtINR(t.advance_required) : null}</DetailRow>
        <DetailRow label="Project / reference">{t.project_reference}</DetailRow>
      </DetailGroup>
      <DetailGroup title="Approval">
        <DetailRow label="Approver">{t.decided_by_name || t.approver_name || (t.status === 'pending' ? 'HR (no manager set)' : null)}</DetailRow>
        <DetailRow label="Remarks">{t.decision_remarks ? <span style={{ whiteSpace: 'pre-wrap' }}>{t.decision_remarks}</span> : null}</DetailRow>
      </DetailGroup>
      <DetailGroup title={`Documents (${(t.attachments || []).length})`} last>
        <TravelFiles request={t} onChanged={(n) => { setChanged(n); onChanged?.(n) }} />
      </DetailGroup>
    </FormDialog>
  )
}
