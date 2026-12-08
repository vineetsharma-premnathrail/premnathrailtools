'use client'

import { pillStyle } from '@/components/shared/ui'
import Select from '@/components/shared/Select'
import { useEffect, useRef, useState } from 'react'
import { hrApi } from '@/lib/api'
import { useVisibility } from '@/lib/visibility'
import { VisOptionValues, VisSection } from '@/lib/visibilityComponents'
import PreviewSafeSheet from '@/lib/visibilityPreviews/PreviewSafeSheet'
import { sampleLeavePreview } from '@/lib/hrPreviewSamples'
import { HrLeavePreview, HrLeaveType } from '@/types'
import { SheetColumns, SheetSection, SheetIcon, Optional, Req, SHEET, sheetBtn, sheetInput, sheetLabel } from '@/components/shared/FormSheet'
import DateField from '@/components/erp/DateField'
import { extractErrorMessages } from '@/lib/validation'
import { useFormDraft } from '@/lib/formDraft'
import DraftBanner from '@/components/shared/DraftBanner'

function fmtDays(v: string | number | null | undefined) {
  const n = Number(v || 0)
  return `${Number.isInteger(n) ? n : n.toFixed(1)} ${n === 1 ? 'day' : 'days'}`
}

function ddmmyyyy(iso: string) {
  return iso ? `${iso.slice(8, 10)}/${iso.slice(5, 7)}/${iso.slice(0, 4)}` : ''
}

// Coded half-day sessions (backend hr/models/leave.py LEAVE_SESSIONS); a role may narrow them
// (Organization › Role & Permissions › HR › Leave › Visibility) and the server refuses the rest.
const SESSIONS = ['full', 'first_half', 'second_half'] as const

// Apply-for-leave form with a live day count from the server (weekly offs and
// plant holidays excluded, half days, balance and every policy check). Used by
// My Leave, and by HR to apply on an employee's behalf (`userId`).
export default function LeaveApplyForm({
  types,
  userId,
  profileId,
  noLogin,
  onSubmitted,
  onCancel,
  employeePicker,
  title,
  subtitle,
}: {
  types: HrLeaveType[]
  userId?: number
  /** HR "enter leave for employee": the HR record (no portal login). Saved approved at once, no approval step. */
  profileId?: number
  /** With profileId: the record has no portal login, so the leave is entered by HR and saved approved at once (no approver). */
  noLogin?: boolean
  onSubmitted: (requestNo: string) => void
  onCancel?: () => void
  /** HR "apply on behalf": the employee picker, shown as the first section. */
  employeePicker?: React.ReactNode
  title?: string
  subtitle?: string
}) {
  const [pickedTypeId, setLeaveTypeId] = useState<string>('')
  const [fromDate, setFromDate] = useState('')
  const [toDate, setToDate] = useState('')
  const [pickedFromSession, setFromSession] = useState('full')
  const [pickedToSession, setToSession] = useState('full')
  const [reason, setReason] = useState('')
  const [contact, setContact] = useState('')
  const [file, setFile] = useState<File | null>(null)
  const [rawPreview, setPreview] = useState<HrLeavePreview | null>(null)
  const [previewing, setPreviewing] = useState(false)
  const [submitting, setSubmitting] = useState(false)
  const [error, setError] = useState<string[]>([])
  const fileRef = useRef<HTMLInputElement>(null)
  const vis = useVisibility('hr:leave')
  const allowedSessions = vis.options('session', [...SESSIONS], (s) => s)
  const sessionAllowed = (s: string) => allowedSessions.includes(s as typeof SESSIONS[number])

  // Derived instead of synced in effects: default to the first leave type, and
  // a multi-day leave can't start with only the first half. A session the role
  // may not pick falls back to the first allowed one.
  const leaveTypeId = pickedTypeId || (types[0] ? String(types[0].id) : '')
  const lt = types.find((t) => String(t.id) === leaveTypeId)
  const single = !!fromDate && (!toDate || toDate === fromDate)
  const fallbackSession = allowedSessions[0] || 'full'
  const fromSession0 = sessionAllowed(pickedFromSession) ? pickedFromSession : fallbackSession
  const fromSession = !single && fromSession0 === 'first_half' ? (sessionAllowed('full') ? 'full' : fallbackSession) : fromSession0
  const toSession = sessionAllowed(pickedToSession) ? pickedToSession : fallbackSession
  // Role editor "Preview & choose" (vis.preview): a made-up day count, nothing is sent, no draft.
  const preview = vis.preview ? sampleLeavePreview : leaveTypeId && fromDate ? rawPreview : null

  const draft = useFormDraft(
    vis.preview ? null : `hr-leave-apply-${profileId ? `record-${profileId}` : userId ?? 'self'}`,
    { pickedTypeId, fromDate, toDate, pickedFromSession, toSession: pickedToSession, reason, contact },
    (d: { pickedTypeId?: string; fromDate?: string; toDate?: string; pickedFromSession?: string; toSession?: string; reason?: string; contact?: string }) => {
      setLeaveTypeId(d.pickedTypeId || ''); setFromDate(d.fromDate || ''); setToDate(d.toDate || '')
      setFromSession(d.pickedFromSession || 'full'); setToSession(d.toSession || 'full')
      setReason(d.reason || ''); setContact(d.contact || '')
    },
  )

  useEffect(() => {
    if (!leaveTypeId || !fromDate || vis.preview) return
    const to = toDate || fromDate
    const handle = setTimeout(() => {
      setPreviewing(true)
      hrApi.previewLeaveRequest({
        leave_type_id: Number(leaveTypeId), from_date: fromDate, to_date: to,
        from_session: fromSession, to_session: to === fromDate ? fromSession : toSession,
        has_attachment: !!file, user_id: noLogin ? null : userId ?? null, ...(profileId ? { profile_id: profileId } : {}),
      })
        .then((d) => { setPreview(d); setError([]) })
        .catch((err) => { setPreview(null); setError(extractErrorMessages(err, 'Could not work out the leave days.')) })
        .finally(() => setPreviewing(false))
    }, 350)
    return () => clearTimeout(handle)
  }, [leaveTypeId, fromDate, toDate, fromSession, toSession, file, userId, profileId, noLogin, vis.preview])

  const submit = async () => {
    setError([])
    const missing: string[] = []
    if (!leaveTypeId) missing.push('Pick a leave type.')
    if (!fromDate) missing.push('Pick the first day of leave.')
    if (!reason.trim()) missing.push('Give a short reason for the leave.')
    if (missing.length) { setError(missing); return }
    const to = toDate || fromDate
    setSubmitting(true)
    try {
      const body = {
        leave_type_id: Number(leaveTypeId), from_date: fromDate, to_date: to,
        from_session: fromSession, to_session: to === fromDate ? fromSession : toSession,
        reason: reason.trim(), contact_during_leave: contact.trim(),
      }
      const res = profileId && noLogin
        ? await hrApi.enterLeaveForEmployee({ ...body, profile_id: profileId }, file)
        : await hrApi.applyLeave({ ...body, user_id: userId ?? null, ...(profileId ? { profile_id: profileId } : {}) }, file)
      setFromDate(''); setToDate(''); setFromSession('full'); setToSession('full'); setReason(''); setContact(''); setFile(null); setPreview(null)
      if (fileRef.current) fileRef.current.value = ''
      draft.clear()
      onSubmitted(res.request_no)
    } catch (err) {
      setError(extractErrorMessages(err, 'The leave request could not be submitted.'))
    } finally {
      setSubmitting(false)
    }
  }

  // Offs/holidays charged by the sandwich rule (portion > 0) are counted, so not listed here.
  const skipped = preview?.breakdown.filter((d) => d.kind !== 'working' && !Number(d.portion)) || []
  const canSubmit = !vis.preview && !!preview && preview.errors.length === 0 && !submitting && !previewing && !!reason.trim()

  const close = onCancel ?? (() => {})
  return (
    <PreviewSafeSheet inline={vis.preview} tour="hr-leave-form-sheet" icon="calendar" title={title || 'Apply for leave'}
      subtitle={subtitle || 'Weekly offs and plant holidays are not counted. The request goes to the approver shown on the right.'}
      onClose={close} busy={submitting}
      footer={<>
        {onCancel && <button type="button" style={sheetBtn('secondary', SHEET.INK, submitting)} disabled={submitting || vis.preview} onClick={onCancel}>Cancel</button>}
        <button type="button" data-tour="hr-leave-form-submit" disabled={!canSubmit} onClick={submit} style={sheetBtn('primary', SHEET.BLUE, !canSubmit)}>
          <SheetIcon name={noLogin ? 'check' : 'send'} size={16} />{submitting ? (noLogin ? 'Saving…' : 'Submitting…') : (noLogin ? 'Save leave' : 'Submit request')}
        </button>
      </>}>
      <SheetColumns
        left={<>
          <DraftBanner draft={draft} />
          {error.length > 0 && (
            <div style={{ padding: '10px 14px', marginBottom: 16, borderRadius: 10, background: 'rgba(220,38,38,0.08)', border: '1px solid rgba(220,38,38,0.2)', color: '#b91c1c', fontSize: 13 }}>
              {error.join(' ')}
            </div>
          )}
          {/* With the Days & Balance box hidden for this role, the policy checks still have to be seen. */}
          {!vis.preview && !vis.showSection('days_balance') && preview && preview.errors.length > 0 && (
            <div style={{ padding: '10px 14px', marginBottom: 16, borderRadius: 10, background: 'rgba(220,38,38,0.08)', border: '1px solid rgba(220,38,38,0.2)', color: '#b91c1c', fontSize: 13 }}>
              {preview.errors.join(' ')}
            </div>
          )}
          {employeePicker && <VisSection vis={vis} k="employee"><SheetSection icon="user" title="Employee">{employeePicker}</SheetSection></VisSection>}
          <VisSection vis={vis} k="leave">
          <SheetSection icon="calendar" title="Leave">
            <div style={{ maxWidth: 320, marginBottom: 12 }}>
              <label style={sheetLabel}>Leave type{types.length > 1 && <> <Req /></>}</label>
              {/* One active type (the company uses Paid Leave only, 2026-12-04): preselected, shown as text. */}
              {types.length === 1 ? (
                <div data-tour="hr-leave-form-type" style={{ fontSize: 14, fontWeight: 600, color: SHEET.INK, padding: '6px 0' }}>{types[0].name}</div>
              ) : (
                <Select data-tour="hr-leave-form-type" style={sheetInput} value={leaveTypeId} onChange={(e) => setLeaveTypeId(e.target.value)}>
                  {types.map((t) => <option key={t.id} value={t.id}>{t.name} ({t.code}){t.is_paid ? '' : ' — unpaid'}</option>)}
                </Select>
              )}
            </div>
            <div style={{ display: 'flex', flexWrap: 'wrap', gap: 12 }}>
              <div data-tour="hr-leave-form-from" style={{ flex: '0 1 160px', minWidth: 150 }}>
                <label style={sheetLabel}>From <Req /></label>
                <DateField value={fromDate} onChange={(v) => { setFromDate(v); if (toDate && v > toDate) setToDate(v) }} />
              </div>
              <div style={{ flex: '0 1 150px', minWidth: 140 }}>
                <label style={sheetLabel}>{single ? 'Session' : 'Start session'}</label>
                <Select data-tour="hr-leave-form-from-session" style={sheetInput} value={fromSession} onChange={(e) => setFromSession(e.target.value)}>
                  {sessionAllowed('full') && <option value="full">Full day</option>}
                  {lt?.allow_half_day !== false && sessionAllowed('first_half') && (single ? <option value="first_half">First half</option> : null)}
                  {lt?.allow_half_day !== false && sessionAllowed('second_half') && <option value="second_half">{single ? 'Second half' : 'From second half'}</option>}
                </Select>
                <VisOptionValues vis={vis} dropdown="session" />
              </div>
            </div>
            <div style={{ display: 'flex', flexWrap: 'wrap', gap: 12, marginTop: 12 }}>
              <div data-tour="hr-leave-form-to" style={{ flex: '0 1 160px', minWidth: 150 }}>
                <label style={sheetLabel}>To</label>
                <DateField value={toDate} onChange={setToDate} />
              </div>
              {!single && (
                <div style={{ flex: '0 1 150px', minWidth: 140 }}>
                  <label style={sheetLabel}>End session</label>
                  <Select data-tour="hr-leave-form-to-session" style={sheetInput} value={toSession} onChange={(e) => setToSession(e.target.value)}>
                    {sessionAllowed('full') && <option value="full">Full day</option>}
                    {lt?.allow_half_day !== false && sessionAllowed('first_half') && <option value="first_half">Till first half</option>}
                  </Select>
                </div>
              )}
            </div>
          </SheetSection>
          </VisSection>
          <VisSection vis={vis} k="details">
          <SheetSection icon="chat" title="Details">
            <label style={sheetLabel}>Reason <Req /></label>
            <textarea data-tour="hr-leave-form-reason" style={{ ...sheetInput, minHeight: 64, resize: 'vertical' }} value={reason} onChange={(e) => setReason(e.target.value)} placeholder="e.g. Family function in hometown" />
            <label style={{ ...sheetLabel, marginTop: 14 }}>Contact during leave <Optional /></label>
            <input data-tour="hr-leave-form-contact" style={sheetInput} value={contact} onChange={(e) => setContact(e.target.value)} placeholder="Phone / email" />
          </SheetSection>
          </VisSection>
        </>}
        right={<>
          <VisSection vis={vis} k="days_balance"><SheetSection icon="clock" title="Days & Balance">
            <div data-tour="hr-leave-form-preview" style={{ padding: '12px 14px', borderRadius: 12, background: '#fff', border: `1px solid ${SHEET.LINE}` }}>
              {!fromDate && !vis.preview ? (
                <span style={{ fontSize: 13, color: SHEET.MUTED }}>Pick the dates to see the day count, the balance and the approver.</span>
              ) : previewing && !preview ? (
                <span style={{ fontSize: 13, color: SHEET.MUTED }}>Working out the days…</span>
              ) : preview ? (
                <>
                  <div style={{ fontSize: 22, fontWeight: 800, color: SHEET.INK }}>{fmtDays(preview.days)}{previewing && <span style={{ fontSize: 12, fontWeight: 400, color: SHEET.MUTED, marginLeft: 8 }}>updating…</span>}</div>
                  {preview.balance_checked && preview.balance_available != null && (
                    <div style={{ fontSize: 13, color: SHEET.BODY, marginTop: 4 }}>
                      Balance {fmtDays(preview.balance_available)}
                      {Number(preview.balance_pending) > 0 ? ` (${fmtDays(preview.balance_pending)} in pending requests)` : ''}
                    </div>
                  )}
                  {!preview.balance_checked && <div style={{ fontSize: 13, color: SHEET.BODY, marginTop: 4 }}>No balance needed (unpaid leave)</div>}
                  <div style={{ fontSize: 13, color: SHEET.MUTED, marginTop: 4 }}>
                    {noLogin ? 'Saved as approved at once; the supervisor is told.' : `Approver: ${preview.approver_name || 'HR (no reporting manager set)'}`}
                  </div>
                  {skipped.length > 0 && (
                    <div style={{ display: 'flex', flexWrap: 'wrap', gap: 6, marginTop: 8 }}>
                      <span style={{ fontSize: 12, color: SHEET.MUTED }}>Not counted:</span>
                      {skipped.map((d) => (
                        <span key={d.date} style={pillStyle(d.kind === 'holiday' ? '#0369A1' : '#475569')}>
                          {ddmmyyyy(d.date)} {d.kind === 'holiday' ? d.holiday_name : 'weekly off'}
                        </span>
                      ))}
                    </div>
                  )}
                  {preview.errors.length > 0 && (
                    <ul style={{ margin: '10px 0 0', paddingLeft: 18, color: '#b91c1c', fontSize: 13 }}>
                      {preview.errors.map((e) => <li key={e} style={{ marginBottom: 3 }}>{e}</li>)}
                    </ul>
                  )}
                </>
              ) : null}
            </div>
          </SheetSection></VisSection>
          <VisSection vis={vis} k="document">
          <SheetSection icon="clip" title="Supporting Document" extra={preview?.document_required ? <Req /> : <Optional />}>
            <input ref={fileRef} data-tour="hr-leave-form-document" type="file" accept="image/*,.pdf,.doc,.docx" onChange={(e) => setFile(e.target.files?.[0] || null)} style={sheetInput} />
          </SheetSection>
          </VisSection>
        </>}
      />
    </PreviewSafeSheet>
  )
}
