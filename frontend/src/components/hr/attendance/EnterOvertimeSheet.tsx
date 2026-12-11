'use client'

import { useEffect, useMemo, useState } from 'react'
import ConfirmDialog from '@/components/erp/ConfirmDialog'
import { useCan } from '@/lib/permissions'
import { hrTimeApi } from '@/lib/api'
import { HrAttendanceEmployee } from '@/types'
import { extractErrorMessages } from '@/lib/validation'
import { useFormDraft } from '@/lib/formDraft'
import DraftBanner from '@/components/shared/DraftBanner'
import DateField from '@/components/erp/DateField'
import SearchableSelect from '@/components/erp/SearchableSelect'
import { personLabel } from '@/components/hr/masters/masterUi'
import { hrEntersFor } from '@/components/hr/attendance/NoLoginTag'
import { FormSheet, SheetSection, SheetIcon, Req, SHEET, sheetBtn, sheetInput, sheetLabel, sheetHint } from '@/components/shared/FormSheet'

type HrOt = { id: number; request_no: string; work_date: string; claimed_minutes: number; approved_minutes: number | null; status: string; source: string; reason: string | null }
const hm = (m: number) => `${Math.floor(m / 60)}:${String(m % 60).padStart(2, '0')}`
const dmyIso = (iso: string) => iso.split('-').reverse().join('-')

function localIso(d = new Date()) {
  return `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, '0')}-${String(d.getDate()).padStart(2, '0')}`
}

/** "2:30" or "2" (hours) -> minutes; null when it is not a time. */
function parseHm(text: string): number | null {
  const m = /^(\d{1,2})(?::([0-5]\d))?$/.exec(text.trim())
  if (!m) return null
  return Number(m[1]) * 60 + Number(m[2] || 0)
}

/** HR enters overtime for an HR record with no usable portal login (none, or deactivated): saved as approved at once.
 *  A person with an active login claims it themselves; the server's 409 text (also for no attendance or more than the
 *  computed overtime) is shown as it is. */
export default function EnterOvertimeSheet({ employees, initial, onClose, onSaved }: {
  employees: HrAttendanceEmployee[]
  /** Prefill (a row from the "no portal login" list after raising overtime): no draft is kept for it. */
  initial?: { profileId: number; workDate: string; minutes: number }
  onClose: () => void
  onSaved: (message: string, profileId: number) => void
}) {
  const [profileId, setProfileId] = useState(initial ? String(initial.profileId) : '')
  const [workDate, setWorkDate] = useState(initial?.workDate || localIso())
  const [duration, setDuration] = useState(initial ? `${Math.floor(initial.minutes / 60)}:${String(initial.minutes % 60).padStart(2, '0')}` : '')
  const [reason, setReason] = useState('')
  const [busy, setBusy] = useState(false)
  const [errors, setErrors] = useState<string[]>([])

  const draft = useFormDraft(
    initial ? null : 'hr-enter-overtime',
    { profileId, workDate, duration, reason },
    (d: { profileId?: string; workDate?: string; duration?: string; reason?: string }) => {
      setProfileId(d.profileId || ''); setWorkDate(d.workDate || localIso()); setDuration(d.duration || ''); setReason(d.reason || '')
    },
  )

  // Records HR enters for (no login / deactivated) first (they are the ones HR enters for); code order inside each group.
  const options = useMemo(
    () => [...employees]
      .sort((a, b) => Number(!hrEntersFor(a)) - Number(!hrEntersFor(b))
        || (a.employee_code || '').localeCompare(b.employee_code || '', undefined, { numeric: true })
        || a.user_name.localeCompare(b.user_name))
      .map((e) => ({
        value: String(e.profile_id),
        label: `${personLabel(e.user_name, e.employee_code)}${e.has_login === false ? ' · No login' : e.login_active === false ? ' · Login deactivated' : ' · has login'}`,
      })),
    [employees],
  )
  const picked = employees.find((e) => String(e.profile_id) === profileId)

  // Overtime HR already entered for the picked person in the picked month: HR can take it back while the
  // month is not locked for payroll (POST /overtime/{id}/cancel; the server checks the period lock).
  const { can } = useCan()
  const canTakeBack = can('hr', 'attendance', 'edit')
  const [entered, setEntered] = useState<HrOt[]>([])
  const [takingBack, setTakingBack] = useState<HrOt | null>(null)
  const [takeBackNote, setTakeBackNote] = useState('')
  const loadEntered = () => {
    if (!profileId || !workDate || !canTakeBack) { setEntered([]); return }
    const [y, m] = workDate.split('-').map(Number)
    hrTimeApi.listOvertime({ profile_id: Number(profileId), status: 'approved', year: y, month: m })
      .then((rows: HrOt[]) => setEntered(rows.filter((r) => r.source === 'hr')))
      .catch(() => setEntered([]))
  }
  // eslint-disable-next-line react-hooks/exhaustive-deps
  useEffect(loadEntered, [profileId, workDate.slice(0, 7), canTakeBack])
  const doTakeBack = async () => {
    const ot = takingBack
    setTakingBack(null)
    if (!ot) return
    try {
      await hrTimeApi.cancelOvertime(ot.id)
      setErrors([]); setTakeBackNote(`${ot.request_no} taken back — ${hm(ot.approved_minutes ?? ot.claimed_minutes)} h on ${dmyIso(ot.work_date)} no longer goes to payroll.`)
      loadEntered()
    } catch (err) { setTakeBackNote(''); setErrors(extractErrorMessages(err, `${ot.request_no} could not be taken back.`)) }
  }

  const save = async () => {
    const problems: string[] = []
    if (!profileId) problems.push('Pick the employee.')
    if (!workDate) problems.push('Pick the day the overtime was worked.')
    const minutes = parseHm(duration)
    if (minutes == null || minutes <= 0) problems.push('Enter the overtime as hours and minutes, for example 2:30 (or 2 for two hours).')
    if (reason.trim().length < 3) problems.push('Give a short reason (for example "Dispatch loading till 8 pm").')
    if (problems.length) { setErrors(problems); return }
    setBusy(true); setErrors([])
    try {
      const res = await hrTimeApi.overtimeForEmployee({ profile_id: Number(profileId), work_date: workDate, claimed_minutes: minutes, reason: reason.trim() })
      draft.clear()
      onSaved(`${res?.request_no ? `${res.request_no}: ` : ''}overtime of ${duration.trim()} h saved for ${picked ? personLabel(picked.user_name, picked.employee_code) : 'the employee'}, approved.`, Number(profileId))
    } catch (err) {
      setErrors(extractErrorMessages(err, 'The overtime could not be saved.'))
    } finally {
      setBusy(false)
    }
  }

  return (
    <FormSheet width={580} tour="hr-enter-overtime-sheet" icon="clock" title="Enter overtime for employee"
      subtitle="For people with no usable portal login. It is saved as approved at once and their supervisor is told."
      onClose={onClose} busy={busy}
      footer={<>
        <button type="button" style={sheetBtn('secondary', SHEET.INK, busy)} disabled={busy} onClick={onClose}>Cancel</button>
        <button type="button" data-tour="hr-enter-overtime-save" style={sheetBtn('primary', SHEET.BLUE, busy)} disabled={busy} onClick={save}>
          <SheetIcon name="check" size={16} />{busy ? 'Saving…' : 'Save overtime'}
        </button>
      </>}>
      <div style={{ padding: '20px 24px' }}>
        <DraftBanner draft={draft} />
        {errors.length > 0 && (
          <div style={{ padding: '10px 14px', marginBottom: 16, borderRadius: 10, background: 'rgba(220,38,38,0.08)', border: '1px solid rgba(220,38,38,0.2)', color: '#b91c1c', fontSize: 13 }}>
            {errors.join(' ')}
          </div>
        )}
        <SheetSection icon="user" title="Employee">
          <label style={sheetLabel}>Employee <Req /></label>
          <SearchableSelect value={profileId} onChange={setProfileId} options={options} placeholder="Search employee…" />
          <p style={sheetHint}>People who have a portal login claim their own overtime from My HR › Attendance, so pick someone with no login (or a deactivated one).</p>
        </SheetSection>
        <SheetSection icon="clock" title="Overtime">
          <div style={{ display: 'flex', gap: 12, flexWrap: 'wrap' }}>
            <div style={{ flex: '0 1 170px', minWidth: 150 }}>
              <label style={sheetLabel}>Day worked <Req /></label>
              <DateField value={workDate} onChange={setWorkDate} />
            </div>
            <div style={{ flex: '0 1 150px', minWidth: 130 }}>
              <label style={sheetLabel}>Hours : minutes <Req /></label>
              <input data-tour="hr-enter-overtime-duration" style={sheetInput} inputMode="numeric" value={duration} onChange={(e) => setDuration(e.target.value.replace(/[^0-9:]/g, ''))} placeholder="e.g. 2:30" />
            </div>
          </div>
          <label style={{ ...sheetLabel, marginTop: 14 }}>Reason <Req /></label>
          <input data-tour="hr-enter-overtime-reason" style={sheetInput} value={reason} onChange={(e) => setReason(e.target.value)} placeholder="e.g. Dispatch loading till 8 pm" />
        </SheetSection>
        {(entered.length > 0 || takeBackNote) && (
          <SheetSection icon="history" title="Already entered this month">
            {takeBackNote && <p style={{ ...sheetHint, color: '#166534' }}>{takeBackNote}</p>}
            {entered.map((ot) => (
              <div key={ot.id} style={{ display: 'flex', alignItems: 'center', gap: 10, padding: '6px 0', borderTop: '1px solid rgba(15,23,42,0.06)' }}>
                <div style={{ flex: 1, minWidth: 0, fontSize: 13 }}>
                  <b>{ot.request_no}</b> · {dmyIso(ot.work_date)} · {hm(ot.approved_minutes ?? ot.claimed_minutes)} h{ot.reason ? ` — ${ot.reason}` : ''}
                </div>
                <button type="button" style={sheetBtn('secondary', SHEET.INK, busy)} disabled={busy} onClick={() => setTakingBack(ot)}>Take back</button>
              </div>
            ))}
            <p style={sheetHint}>Overtime entered by HR can be taken back while the month is not locked for payroll.</p>
          </SheetSection>
        )}
        <ConfirmDialog open={!!takingBack} title={`Take back ${takingBack?.request_no ?? ''}?`}
          message={takingBack ? `${hm(takingBack.approved_minutes ?? takingBack.claimed_minutes)} h of overtime on ${dmyIso(takingBack.work_date)} is cancelled and no longer goes to payroll.` : ''}
          confirmLabel="Take back" onConfirm={doTakeBack} onCancel={() => setTakingBack(null)} />
      </div>
    </FormSheet>
  )
}
