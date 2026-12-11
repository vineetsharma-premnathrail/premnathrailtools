'use client'

import Select from '@/components/shared/Select'
import { useCallback, useEffect, useState, useSyncExternalStore } from 'react'
import { windowsAppCheckInBlocked } from '@/components/erp/desktopNotifications'
import { useAuth } from '@/hooks/useAuth'
import { useCan } from '@/lib/permissions'
import { hrApi } from '@/lib/api'
import { hrRecordActionsApi } from '@/lib/hrRecordActionsApi'
import { HrAttendanceDay, HrAttendanceDayDetail, HrAttendanceMonth, HrAttendanceRegularization, HrAttendanceToday, HrGeoCheck, HrPunchEvent } from '@/types'
import { TEXT, GLASS, SHADOWS, BORDER } from '@/lib/theme'
import { primaryBtnStyle, secondaryBtnStyle, RowCount, pillStyle } from '@/components/shared/ui'
import HrNav from '@/components/hr/HrNav'
import { FormSheet, SheetSection, SheetIcon, Req, SHEET, sheetBtn, sheetInput, sheetLabel } from '@/components/shared/FormSheet'
import MyHrTabs from '@/components/hr/MyHrTabs'
import AttendanceCalendar, { AttendanceLegend, MonthPicker } from '@/components/hr/attendance/AttendanceCalendar'
import ConfirmDialog from '@/components/erp/ConfirmDialog'
import MyTimeEvaluation from '@/components/hr/time/MyTimeEvaluation'
import DateField from '@/components/erp/DateField'
import { extractErrorMessages } from '@/lib/validation'
import NoHrRecordNotice, { noHrRecordMessage } from '@/components/hr/NoHrRecordNotice'

// Nothing to listen to: whether this is the Windows app never changes while the page is open.
const noSubscribe = () => () => {}

const STATUS_LABELS: Record<string, string> = { pending: 'Pending', approved: 'Approved', rejected: 'Rejected', cancelled: 'Cancelled' }
const STATUS_HEX: Record<string, string> = { pending: '#F59E0B', approved: '#16A34A', rejected: '#DC2626', cancelled: '#64748B' }
const ATT_LABELS: Record<string, string> = {
  present: 'Present', absent: 'Absent', half_day: 'Half day', on_leave: 'On leave', holiday: 'Holiday',
  weekly_off: 'Weekly off', on_duty: 'On duty', work_from_home: 'Work from home', unmarked: 'Not marked',
}

const sectionStyle: React.CSSProperties = {
  borderRadius: 18, background: GLASS.card, backdropFilter: GLASS.blur, WebkitBackdropFilter: GLASS.blur,
  border: `1px solid ${GLASS.border}`, boxShadow: SHADOWS.glass(), padding: 20, marginBottom: 20,
}
const td: React.CSSProperties = { padding: '10px 14px', fontSize: 13, color: TEXT.body, borderTop: `1px solid ${BORDER.light}`, verticalAlign: 'top' }
const primaryBtn: React.CSSProperties = { ...primaryBtnStyle, boxShadow: `0 8px 20px ${SHADOWS.glowOrange}` }

function dmy(iso: string | null) {
  return iso ? `${iso.slice(8, 10)}/${iso.slice(5, 7)}/${iso.slice(0, 4)}` : '—'
}

// ── Phone (GPS) punch ──
// The position is read once, at the moment of Check in / Check out (no
// tracking). The server checks it again against HR's punch locations.
const MAX_ACCURACY_M = 50
type Fix = { latitude: number; longitude: number; accuracy_m: number }

const TEAMS_BLOCKED = 'Teams is not allowed to use your location, so attendance cannot be marked. Phone: Settings › Apps › Teams › Permissions › Location = Allow, with precise location on. '
  + 'Teams on a computer: open this app’s “…” menu › App permissions › Location = On, and turn on Windows Settings › Privacy › Location. Then press the button again.'

function browserPosition(highAccuracy: boolean): Promise<GeolocationPosition> {
  return new Promise((resolve, reject) => navigator.geolocation.getCurrentPosition(resolve, reject,
    { enableHighAccuracy: highAccuracy, timeout: highAccuracy ? 20000 : 15000, maximumAge: 0 }))
}

/** Teams mobile does not hand the page's own location call to the phone; inside
 *  Teams the location is asked through Teams itself (TeamsJS geoLocation).
 *  Returns null when that is not available here (browser, or an older Teams). */
async function teamsPosition(): Promise<Fix | null> {
  const { looksLikeTeams, initTeams } = await import('@/lib/teamsAuth')
  if (!looksLikeTeams()) return null
  const teams = await initTeams()
  if (!teams) return null
  let supported = false
  try { supported = teams.geoLocation.isSupported() } catch { supported = false }
  if (!supported) return null
  let allowed = false
  try { allowed = (await teams.geoLocation.hasPermission()) || (await teams.geoLocation.requestPermission()) } catch { allowed = false }
  if (!allowed) throw new Error(TEAMS_BLOCKED)
  const loc = await teams.geoLocation.getCurrentLocation()
  // Teams on a computer gives no accuracy; then the browser's own reading is used.
  if (loc.accuracy == null || !(loc.accuracy > 0)) return null
  return { latitude: loc.latitude, longitude: loc.longitude, accuracy_m: Math.round(loc.accuracy * 10) / 10 }
}

async function readPosition(): Promise<Fix> {
  if (typeof window !== 'undefined' && !window.isSecureContext) {
    throw new Error('The browser shares your location only on a secure (https) page. Open the portal from its https address and try again.')
  }
  let teamsFailed = false
  try {
    const fix = await teamsPosition()
    if (fix) return fix
  } catch (e) {
    if ((e as Error).message === TEAMS_BLOCKED) throw e
    teamsFailed = true // Teams could not read it; try the page's own location below
  }
  if (typeof navigator === 'undefined' || !('geolocation' in navigator)) {
    throw new Error("This browser can't read your location. Open the portal in Chrome (Android) or Safari (iPhone) with location turned on.")
  }
  let pos: GeolocationPosition
  try {
    pos = await browserPosition(true)
  } catch (first) {
    const err = first as GeolocationPositionError
    if (err.code === err.PERMISSION_DENIED) {
      throw new Error(teamsFailed ? TEAMS_BLOCKED : 'Location is blocked for this site, so attendance cannot be marked. Tap the lock icon next to the web address › Permissions (Site settings) › Location › Allow, then press the button again. On iPhone also check Settings › Privacy › Location Services › Safari Websites = While Using the App.')
    }
    // GPS gave no fix: one more try with Wi-Fi / mobile-network location.
    try {
      pos = await browserPosition(false)
    } catch (second) {
      const err2 = second as GeolocationPositionError
      if (err2.code === err2.TIMEOUT || err.code === err.TIMEOUT) {
        throw new Error('Your phone took too long to find its location. Turn on location (GPS), step near a window or outside, and try again.')
      }
      throw new Error('Your phone could not find its location. Turn on Location (GPS) in the phone’s quick settings, turn on Wi-Fi (it helps find the location even when not connected), and allow precise location for this browser; then try again.')
    }
  }
  return { latitude: pos.coords.latitude, longitude: pos.coords.longitude, accuracy_m: Math.round(pos.coords.accuracy * 10) / 10 }
}

const PUNCH_STATUS: Record<string, { label: string; hex: string }> = {
  verified: { label: 'Counts', hex: '#16A34A' },
  pending: { label: 'Waiting for manager', hex: '#F59E0B' },
  rejected: { label: 'Rejected — does not count', hex: '#DC2626' },
  withdrawn: { label: 'Withdrawn — does not count', hex: '#64748B' },
}
// A punch the employee withdrew is stored as rejected with this note in front of its reason (hr/routes/punch_actions.py).
const WITHDRAWN_NOTE = 'Withdrawn by the employee.'
const punchStatus = (p: { status: string; reason?: string | null }) =>
  p.status === 'rejected' && (p.reason || '').startsWith(WITHDRAWN_NOTE) ? PUNCH_STATUS.withdrawn : (PUNCH_STATUS[p.status] || PUNCH_STATUS.verified)
const SOURCE_LABELS: Record<string, string> = { biometric: 'Machine', gps: 'Phone', manual: 'Entered by HR' }

function hoursText(minutes: number | null | undefined) {
  if (minutes == null) return '—'
  return `${Math.floor(minutes / 60)}h ${String(minutes % 60).padStart(2, '0')}m`
}

function punchWhere(p: HrPunchEvent) {
  if (p.source !== 'gps') return p.device_id || '—'
  const where = p.location_name ? `${p.distance_m ?? '?'} m from ${p.location_name}` : 'No punch location set up'
  return where + (p.accuracy_m != null ? ` (±${Math.round(p.accuracy_m)} m)` : '')
}

export default function MyAttendancePage() {
  // Self-service: any logged-in user.
  const { user, isLoading } = useAuth()
  // Self-service: My HR create / edit (hr:me:*), not the HR-team tabs.
  const { can } = useCan()
  const now = new Date()
  const [year, setYear] = useState(now.getFullYear())
  const [month, setMonth] = useState(now.getMonth() + 1)
  const [today, setToday] = useState<HrAttendanceToday | null>(null)
  const [monthData, setMonthData] = useState<HrAttendanceMonth | null>(null)
  const [regs, setRegs] = useState<HrAttendanceRegularization[]>([])
  const [loading, setLoading] = useState(true)
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState<string[]>([])
  const [notice, setNotice] = useState('')
  // The account has no HR employee record: a calm empty state instead of an error banner.
  const [noRecord, setNoRecord] = useState<string | null>(null)
  const [showReg, setShowReg] = useState(false)
  const [regDate, setRegDate] = useState('')
  const [regStatus, setRegStatus] = useState('present')
  const [regIn, setRegIn] = useState('')
  const [regOut, setRegOut] = useState('')
  const [regReason, setRegReason] = useState('')
  const [regSaving, setRegSaving] = useState(false)
  const [regError, setRegError] = useState<string[]>([])
  const [cancelTarget, setCancelTarget] = useState<HrAttendanceRegularization | null>(null)
  // Day view (calendar click).
  const [dayOpen, setDayOpen] = useState<string | null>(null)
  const [dayDetail, setDayDetail] = useState<HrAttendanceDayDetail | null>(null)
  const [dayError, setDayError] = useState<string[]>([])
  // Punch outside every punch location: reason popup.
  const [outside, setOutside] = useState<{ kind: 'in' | 'out'; fix: Fix; check: HrGeoCheck } | null>(null)
  const [outsideReason, setOutsideReason] = useState('')
  const [outsideSaving, setOutsideSaving] = useState(false)
  const [outsideError, setOutsideError] = useState<string[]>([])

  // Windows app: check-in is off until the app can read location (owner, 2026-12-05).
  const appBlocked = useSyncExternalStore(noSubscribe, windowsAppCheckInBlocked, () => false)

  const loadToday = useCallback(() => hrApi.getMyAttendanceToday().then(setToday), [])
  const loadMonth = useCallback(() => hrApi.getMyAttendanceMonth(year, month).then(setMonthData), [year, month])
  const loadRegs = useCallback(() => hrApi.listMyRegularizations().then(setRegs), [])

  useEffect(() => {
    if (!user) return
    setLoading(true)
    Promise.all([loadToday(), loadMonth(), loadRegs()])
      .catch((err) => {
        const nr = noHrRecordMessage(err)
        if (nr) setNoRecord(nr)
        else setError(extractErrorMessages(err, 'Could not load your attendance.'))
      })
      .finally(() => setLoading(false))
  }, [user, loadToday, loadMonth, loadRegs])

  const savePunch = async (kind: 'in' | 'out', fix: Fix, reason: string | null) => {
    const payload = { ...fix, reason }
    const res: HrAttendanceToday = kind === 'in' ? await hrApi.checkIn(payload) : await hrApi.checkOut(payload)
    setToday(res)
    const what = kind === 'in' ? 'Check-in' : 'Check-out'
    const at = res.punch?.time || (kind === 'in' ? res.day.check_in_time : res.day.check_out_time) || ''
    if (res.punch?.status === 'pending') {
      setNotice(`${what} at ${at} was sent to your reporting manager for approval. It counts in your attendance once approved.`)
    } else {
      setNotice(`${what} at ${at}${res.punch?.location_name ? ` at ${res.punch.location_name}` : ''} saved.`)
    }
    loadMonth().catch(() => undefined)
  }

  const punch = async (kind: 'in' | 'out') => {
    setBusy(true); setError([]); setNotice('')
    try {
      let fix: Fix
      try {
        fix = await readPosition()
      } catch (e) {
        setError([(e as Error).message])
        return
      }
      if (fix.accuracy_m > MAX_ACCURACY_M) {
        setError([`Your location is only accurate to about ${Math.round(fix.accuracy_m)} m; it must be ${MAX_ACCURACY_M} m or better. Turn on precise location (GPS), step outside or near a window, wait a few seconds and press ${kind === 'in' ? 'Check in' : 'Check out'} again.`])
        return
      }
      const check = await hrApi.geoCheck(fix)
      if (!check.inside) {
        setOutsideReason('')
        setOutsideError([])
        setOutside({ kind, fix, check })
        return
      }
      await savePunch(kind, fix, null)
    } catch (err) {
      setError(extractErrorMessages(err, kind === 'in' ? 'Check-in failed.' : 'Check-out failed.'))
    } finally {
      setBusy(false)
    }
  }

  const submitOutside = async () => {
    if (!outside) return
    if (!outsideReason.trim()) { setOutsideError(['Type the reason you are outside the punch locations (e.g. customer site visit).']); return }
    setOutsideSaving(true); setOutsideError([])
    try {
      await savePunch(outside.kind, outside.fix, outsideReason.trim())
      setOutside(null)
    } catch (err) {
      setOutsideError(extractErrorMessages(err, 'The punch could not be saved.'))
    } finally {
      setOutsideSaving(false)
    }
  }

  const openDay = (d: HrAttendanceDay) => {
    setDayOpen(d.date)
    setDayDetail(null)
    setDayError([])
    hrApi.getMyAttendanceDay(d.date)
      .then(setDayDetail)
      .catch((err) => setDayError(extractErrorMessages(err, `Could not load ${dmy(d.date)}.`)))
  }

  const openReg = (d?: HrAttendanceDay) => {
    setRegError([])
    setRegDate(d?.date || '')
    setRegStatus('present')
    setRegIn(d?.check_in_time || '')
    setRegOut(d?.check_out_time || '')
    setRegReason('')
    setShowReg(true)
  }

  const submitReg = async () => {
    const missing: string[] = []
    if (!regDate) missing.push('Pick the date to correct.')
    if (!regReason.trim()) missing.push('Explain what happened (e.g. forgot to check in, client visit).')
    if ((regStatus === 'present' || regStatus === 'half_day') && !regIn) missing.push('Enter the time you actually checked in.')
    if (missing.length) { setRegError(missing); return }
    setRegSaving(true); setRegError([])
    try {
      const r = await hrApi.requestRegularization({
        attendance_date: regDate, requested_status: regStatus, check_in: regIn || null, check_out: regOut || null, reason: regReason.trim(),
      })
      setShowReg(false)
      setNotice(`${r.request_no} was sent to ${r.approver_name || 'HR'} for approval.`)
      loadRegs().catch(() => undefined)
    } catch (err) {
      setRegError(extractErrorMessages(err, 'The correction request could not be submitted.'))
    } finally {
      setRegSaving(false)
    }
  }

  // Take back an outside-location phone punch while it waits for the manager (POST /hr/punch-actions/geo/{id}/withdraw).
  const [withdrawPunch, setWithdrawPunch] = useState<HrPunchEvent | null>(null)
  const doWithdrawPunch = async () => {
    const p = withdrawPunch
    setWithdrawPunch(null)
    if (!p) return
    try {
      await hrRecordActionsApi.withdrawGeoPunch(p.id)
      setError([]); setNotice(`${p.direction === 'out' ? 'Check-out' : 'Check-in'} at ${p.time} withdrawn — it was taken back from your manager and does not count.`)
      loadToday().catch(() => undefined)
    } catch (err) {
      setError(extractErrorMessages(err, 'The punch could not be withdrawn.'))
    }
  }

  const doCancel = async () => {
    if (!cancelTarget) return
    const t = cancelTarget
    setCancelTarget(null)
    try {
      await hrApi.cancelRegularization(t.id)
      setNotice(`${t.request_no} was cancelled.`)
      loadRegs().catch(() => undefined)
    } catch (err) {
      setError(extractErrorMessages(err, 'The request could not be cancelled.'))
    }
  }

  if (isLoading || !user) return null

  if (noRecord) return (
    <div>
      <HrNav />
      <MyHrTabs />
      <h1 style={{ fontSize: 24, fontWeight: 700, color: TEXT.heading, margin: '0 0 14px' }}>My Attendance</h1>
      <NoHrRecordNotice message={noRecord} />
    </div>
  )

  const td0 = today?.day
  const todayIso = today?.date || ''

  return (
    <div>
      <HrNav />
      <MyHrTabs />

      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start', gap: 16, marginBottom: 20, flexWrap: 'wrap' }}>
        <div>
          <p style={{ fontSize: 11.5, fontWeight: 600, letterSpacing: '.05em', textTransform: 'uppercase', color: TEXT.muted, margin: '0 0 4px' }}>
            HR &amp; Administration
          </p>
          <h1 style={{ fontSize: 24, fontWeight: 700, color: TEXT.heading, margin: '0 0 4px' }}>My Attendance</h1>
          <p style={{ fontSize: 13.5, color: TEXT.muted, margin: 0 }}>Check in and out, see your month, and ask for a correction if a day is wrong.</p>
        </div>
        {can('hr', 'me', 'create') && <button type="button" data-tour="hr-myatt-correction-btn" style={secondaryBtnStyle} onClick={() => openReg()}>Request correction</button>}
      </div>

      {error.length > 0 && (
        <div style={{ padding: '10px 14px', marginBottom: 16, borderRadius: 10, background: 'rgba(220,38,38,0.08)', border: '1px solid rgba(220,38,38,0.2)', color: '#b91c1c', fontSize: 13 }}>
          {error.join(' ')}
        </div>
      )}
      {notice && (
        <div style={{ padding: '10px 14px', marginBottom: 16, borderRadius: 10, background: 'rgba(22,163,74,0.08)', border: '1px solid rgba(22,163,74,0.25)', color: '#166534', fontSize: 13 }}>
          {notice}
        </div>
      )}

      <div data-tour="hr-myatt-today" style={{ ...sectionStyle, display: 'flex', flexWrap: 'wrap', gap: 24, alignItems: 'center', justifyContent: 'space-between' }}>
        {loading && !today ? (
          <span style={{ fontSize: 13, color: TEXT.muted }}>Loading today…</span>
        ) : today && td0 ? (
          <>
            <div>
              <p style={{ fontSize: 11.5, fontWeight: 700, letterSpacing: '.05em', textTransform: 'uppercase', color: TEXT.muted, margin: '0 0 4px' }}>Today · {dmy(today.date)}</p>
              <div style={{ fontSize: 20, fontWeight: 800, color: TEXT.heading }}>
                {ATT_LABELS[td0.status || ''] || 'Not marked'}
                {td0.holiday_name && <span style={{ fontSize: 13, fontWeight: 600, color: TEXT.muted }}> · {td0.holiday_name}</span>}
              </div>
              <p style={{ fontSize: 12.5, color: TEXT.muted, margin: '4px 0 0' }}>
                {today.shift
                  ? `${today.shift.name}: ${today.shift.start_time}–${today.shift.end_time} (${today.shift.grace_minutes} min grace)`
                  : 'No shift assigned — late marks are not calculated. HR sets your shift in your employee profile.'}
              </p>
            </div>
            <div style={{ display: 'flex', gap: 28 }}>
              <div>
                <p style={{ fontSize: 11, fontWeight: 700, textTransform: 'uppercase', color: TEXT.muted, margin: '0 0 2px' }}>Check-in</p>
                <p style={{ fontSize: 20, fontWeight: 800, color: TEXT.heading, margin: 0 }}>{td0.check_in_time || '--:--'}</p>
                {td0.late_minutes != null && td0.check_in_time && (
                  <span style={pillStyle(td0.late_minutes > 0 ? '#DC2626' : '#16A34A')}>
                    {td0.late_minutes > 0 ? `Late by ${td0.late_minutes} min` : 'On time'}
                  </span>
                )}
              </div>
              <div>
                <p style={{ fontSize: 11, fontWeight: 700, textTransform: 'uppercase', color: TEXT.muted, margin: '0 0 2px' }}>Check-out</p>
                <p style={{ fontSize: 20, fontWeight: 800, color: TEXT.heading, margin: 0 }}>{td0.check_out_time || '--:--'}</p>
              </div>
            </div>
            <div data-tour="hr-myatt-punch" style={{ display: 'flex', gap: 10 }}>
              {today.on_leave ? (
                <span style={{ fontSize: 13, color: TEXT.muted }}>You&apos;re on approved leave today.</span>
              ) : appBlocked && ((today.can_check_in && can('hr', 'me', 'create')) || (today.can_check_out && can('hr', 'me', 'edit'))) ? (
                <button type="button" disabled aria-disabled="true" title="Check in from your phone"
                  style={{ ...primaryBtn, opacity: 0.45, cursor: 'not-allowed' }}>
                  {today.can_check_in ? 'Check in' : 'Check out'}
                </button>
              ) : today.can_check_in && can('hr', 'me', 'create') ? (
                <button type="button" disabled={busy} style={{ ...primaryBtn, opacity: busy ? 0.6 : 1 }} onClick={() => punch('in')}>{busy ? 'Saving…' : 'Check in'}</button>
              ) : today.can_check_out && can('hr', 'me', 'edit') ? (
                <button type="button" disabled={busy} style={{ ...primaryBtn, opacity: busy ? 0.6 : 1 }} onClick={() => punch('out')}>{busy ? 'Saving…' : 'Check out'}</button>
              ) : td0.check_out_time ? (
                <span style={{ fontSize: 13, color: '#16A34A', fontWeight: 600 }}>Done for today</span>
              ) : null}
            </div>
            {(today.punches || []).filter((p) => p.status === 'pending').map((p) => (
              <div key={p.id} style={{ flexBasis: '100%', fontSize: 12.5, color: '#B45309' }}>
                {p.direction === 'out' ? 'Check-out' : 'Check-in'} at {p.time} is waiting for your reporting manager&apos;s approval ({punchWhere(p)}). It counts once approved.
                {p.source === 'gps' && can('hr', 'me', 'edit') && (
                  <button type="button" onClick={() => setWithdrawPunch(p)} style={{ marginLeft: 10, fontSize: 12, fontWeight: 600, color: '#B45309', background: 'none', border: 'none', padding: 0, cursor: 'pointer', textDecoration: 'underline' }}>Withdraw</button>
                )}
              </div>
            ))}
            {appBlocked && (today.can_check_in || today.can_check_out) && !today.on_leave ? (
              <div role="status" style={{ flexBasis: '100%', padding: '10px 14px', borderRadius: 10, background: 'rgba(245,158,11,0.10)', border: '1px solid rgba(245,158,11,0.35)', color: '#92400E', fontSize: 13 }}>
                <strong>Attendance can&apos;t be marked from the Windows app yet.</strong> Check in and out from your phone: open the portal in your phone&apos;s browser, in Teams on your phone, or in the Premnath ERP Android app. Your biometric machine punches still count as usual.
              </div>
            ) : (today.can_check_in || today.can_check_out) && !today.on_leave && (
              <div style={{ flexBasis: '100%', fontSize: 12, color: TEXT.muted }}>
                Your phone&apos;s location is read once, when you press the button. Allow location for this site when the browser asks.
              </div>
            )}
          </>
        ) : null}
      </div>

      {showReg && (
        <FormSheet width={580} tour="hr-myatt-reg-sheet" icon="clock" title="Request an attendance correction"
          subtitle="Corrections can be requested for the last 60 days. Your reporting manager (or HR) approves them."
          onClose={() => setShowReg(false)} busy={regSaving}
          footer={<>
            <button type="button" style={sheetBtn('secondary', SHEET.INK, regSaving)} disabled={regSaving} onClick={() => setShowReg(false)}>Cancel</button>
            <button type="button" data-tour="hr-myatt-reg-submit" disabled={regSaving} style={sheetBtn('primary', SHEET.BLUE, regSaving)} onClick={submitReg}><SheetIcon name="send" size={16} />{regSaving ? 'Submitting…' : 'Submit request'}</button>
          </>}>
          <div style={{ padding: '20px 24px' }}>
            {regError.length > 0 && (
              <div style={{ padding: '10px 14px', marginBottom: 16, borderRadius: 10, background: 'rgba(220,38,38,0.08)', border: '1px solid rgba(220,38,38,0.2)', color: '#b91c1c', fontSize: 13 }}>
                {regError.join(' ')}
              </div>
            )}
            <SheetSection icon="calendar" title="Day">
              <div style={{ display: 'flex', flexWrap: 'wrap', gap: 12 }}>
                <div data-tour="hr-myatt-reg-date" style={{ flex: '0 1 160px', minWidth: 150 }}>
                  <label style={sheetLabel}>Date <Req /></label>
                  <DateField value={regDate} onChange={setRegDate} />
                </div>
                <div style={{ flex: '1 1 180px', minWidth: 160 }}>
                  <label style={sheetLabel}>Correct status <Req /></label>
                  <Select data-tour="hr-myatt-reg-status" style={sheetInput} value={regStatus} onChange={(e) => setRegStatus(e.target.value)}>
                    <option value="present">Present</option>
                    <option value="half_day">Half day</option>
                  </Select>
                </div>
              </div>
            </SheetSection>
            <SheetSection icon="clock" title="Timing">
              <div style={{ display: 'flex', flexWrap: 'wrap', gap: 12 }}>
                <div style={{ flex: '0 1 140px', minWidth: 120 }}>
                  <label style={sheetLabel}>Check-in{regStatus === 'present' || regStatus === 'half_day' ? <> <Req /></> : ''}</label>
                  <input type="time" data-tour="hr-myatt-reg-in" style={sheetInput} value={regIn} onChange={(e) => setRegIn(e.target.value)} />
                </div>
                <div style={{ flex: '0 1 140px', minWidth: 120 }}>
                  <label style={sheetLabel}>Check-out</label>
                  <input type="time" data-tour="hr-myatt-reg-out" style={sheetInput} value={regOut} onChange={(e) => setRegOut(e.target.value)} />
                </div>
              </div>
            </SheetSection>
            <SheetSection icon="chat" title="Reason">
              <label style={sheetLabel}>Reason <Req /></label>
              <input data-tour="hr-myatt-reg-reason" style={sheetInput} value={regReason} onChange={(e) => setRegReason(e.target.value)} placeholder="e.g. Forgot to check in; was at vendor site" />
            </SheetSection>
          </div>
        </FormSheet>
      )}

      <div data-tour="hr-myatt-month" style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', gap: 12, flexWrap: 'wrap', marginBottom: 12 }}>
        <MonthPicker year={year} month={month} onChange={(y, m) => { setYear(y); setMonth(m) }} />
        <AttendanceLegend counts={monthData?.counts} />
      </div>
      <div data-tour="hr-myatt-calendar" style={{ marginBottom: 8 }}>
        {monthData ? (
          <AttendanceCalendar
            year={year}
            month={month}
            days={monthData.days}
            selectedDate={dayOpen}
            onDayClick={openDay}
          />
        ) : (
          <div style={{ ...sectionStyle, fontSize: 13, color: TEXT.muted }}>Loading month…</div>
        )}
      </div>
      <p style={{ fontSize: 12, color: TEXT.muted, margin: '0 0 20px' }}>Click a day to see its punches and details; past days can be corrected from there.</p>

      {dayOpen && (
        <FormSheet width={680} tour="hr-myatt-day-sheet" icon="calendar" title={`Attendance · ${dmy(dayOpen)}`}
          subtitle={dayDetail?.shift ? `${dayDetail.shift.name}: ${dayDetail.shift.start_time}–${dayDetail.shift.end_time} (${dayDetail.shift.grace_minutes} min grace)` : 'No shift on this day'}
          onClose={() => setDayOpen(null)} busy={false}
          footer={<>
            <button type="button" style={sheetBtn('secondary', SHEET.INK, false)} onClick={() => setDayOpen(null)}>Close</button>
            {dayDetail?.can_request_correction && can('hr', 'me', 'create') && dayOpen <= todayIso && (
              <button type="button" data-tour="hr-myatt-day-correction" style={sheetBtn('primary', SHEET.BLUE, false)}
                onClick={() => { const d = dayDetail.day; setDayOpen(null); openReg(d) }}>
                <SheetIcon name="edit" size={16} />Request correction
              </button>
            )}
          </>}>
          <div style={{ padding: '20px 24px' }}>
            {dayError.length > 0 && (
              <div style={{ padding: '10px 14px', marginBottom: 16, borderRadius: 10, background: 'rgba(220,38,38,0.08)', border: '1px solid rgba(220,38,38,0.2)', color: '#b91c1c', fontSize: 13 }}>
                {dayError.join(' ')}
              </div>
            )}
            {!dayDetail && dayError.length === 0 && <div style={{ fontSize: 13, color: TEXT.muted }}>Loading…</div>}
            {dayDetail && (() => {
              const d = dayDetail.day
              const label = d.leave_pending ? 'Absent (leave pending)' : d.status ? ATT_LABELS[d.status] || d.status : 'Upcoming'
              return (
                <>
                  <SheetSection icon="check" title="Day">
                    <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(130px, 1fr))', gap: 12 }}>
                      <div><div style={sheetLabel}>Status</div><div style={{ fontSize: 14, fontWeight: 700, color: TEXT.heading }}>{label}{d.holiday_name ? ` · ${d.holiday_name}` : ''}</div></div>
                      <div><div style={sheetLabel}>Check-in</div><div style={{ fontSize: 14, fontWeight: 700, color: TEXT.heading }}>{d.check_in_time || '--:--'}{d.late_minutes ? <span style={{ fontSize: 12, color: '#DC2626' }}> · late {d.late_minutes} min</span> : null}</div></div>
                      <div><div style={sheetLabel}>Check-out</div><div style={{ fontSize: 14, fontWeight: 700, color: TEXT.heading }}>{d.check_out_time || '--:--'}</div></div>
                      <div><div style={sheetLabel}>Worked</div><div style={{ fontSize: 14, fontWeight: 700, color: TEXT.heading }}>{hoursText(dayDetail.worked_minutes)}</div></div>
                    </div>
                    {d.leave_pending && <p style={{ fontSize: 12.5, color: '#B45309', margin: '10px 0 0' }}>Your leave request for this day is still waiting for approval, so the day counts as absent until it is approved.</p>}
                    {d.remarks && <p style={{ fontSize: 12.5, color: TEXT.muted, margin: '10px 0 0' }}>{d.remarks}</p>}
                  </SheetSection>
                  <SheetSection icon="clock" title="Punches">
                    {dayDetail.punches.length === 0 ? (
                      <>
                        <p style={{ fontSize: 13, color: TEXT.muted, margin: 0 }}>No punches on this day.</p>
                        {dayOpen <= todayIso && (
                          <p style={{ fontSize: 12.5, color: TEXT.muted, margin: '6px 0 0' }}>
                            Punched on the biometric machine but nothing shows? Your User ID on that machine must be linked to you as your Attendance ID for that machine. Ask HR to link it (HR › Attendance › Biometric punches); your punches are kept and appear here once they do.
                          </p>
                        )}
                      </>
                    ) : (
                      <div style={{ overflowX: 'auto' }}>
                        <table style={{ width: '100%', borderCollapse: 'collapse', minWidth: 520 }}>
                          <thead><tr>{['Time', 'In / Out', 'From', 'Where', 'Status'].map((h, hi) => <th key={h} style={{ textAlign: 'left', padding: '6px 10px', fontSize: 11, fontWeight: 600, textTransform: 'uppercase', color: TEXT.muted }}>{h}{hi === 0 && <RowCount count={dayDetail.punches.length} />}</th>)}</tr></thead>
                          <tbody>
                            {dayDetail.punches.map((p) => (
                              <tr key={p.id}>
                                <td style={{ ...td, fontWeight: 600 }}>{p.time}</td>
                                <td style={td}>{p.direction === 'in' ? 'In' : p.direction === 'out' ? 'Out' : '—'}</td>
                                <td style={td}>{SOURCE_LABELS[p.source] || p.source}</td>
                                <td style={td}>
                                  {punchWhere(p)}
                                  {p.map_url && <> · <a href={p.map_url} target="_blank" rel="noopener noreferrer" style={{ color: '#FF6A2A', fontWeight: 600 }}>Map</a></>}
                                  {p.reason && <div style={{ fontSize: 12, color: TEXT.muted }}>Reason: {p.reason}</div>}
                                </td>
                                <td style={td}><span style={pillStyle(punchStatus(p).hex)}>{punchStatus(p).label}</span></td>
                              </tr>
                            ))}
                          </tbody>
                        </table>
                      </div>
                    )}
                  </SheetSection>
                  {dayDetail.regularizations.length > 0 && (
                    <SheetSection icon="history" title="Correction requests">
                      {dayDetail.regularizations.map((r) => (
                        <div key={r.id} style={{ fontSize: 13, color: TEXT.body, marginBottom: 8 }}>
                          <strong>{r.request_no}</strong> · asked for {ATT_LABELS[r.requested_status] || r.requested_status} ({r.check_in_time || '--'} – {r.check_out_time || '--'}) ·{' '}
                          <span style={pillStyle(STATUS_HEX[r.status])}>{STATUS_LABELS[r.status] || r.status}</span>
                          {r.decision_remarks && <div style={{ fontSize: 12, color: TEXT.muted }}>“{r.decision_remarks}”</div>}
                        </div>
                      ))}
                    </SheetSection>
                  )}
                </>
              )
            })()}
          </div>
        </FormSheet>
      )}

      {outside && (
        <FormSheet width={560} tour="hr-myatt-outside-sheet" icon="location" iconColor="#F59E0B"
          title={`${outside.kind === 'in' ? 'Check in' : 'Check out'} outside the punch locations`}
          subtitle="Your reporting manager approves this punch. It counts in your attendance once approved."
          onClose={() => setOutside(null)} busy={outsideSaving}
          footer={<>
            <button type="button" style={sheetBtn('secondary', SHEET.INK, outsideSaving)} disabled={outsideSaving} onClick={() => setOutside(null)}>Cancel</button>
            <button type="button" data-tour="hr-myatt-outside-submit" disabled={outsideSaving} style={sheetBtn('primary', SHEET.BLUE, outsideSaving)} onClick={submitOutside}>
              <SheetIcon name="send" size={16} />{outsideSaving ? 'Sending…' : 'Send for approval'}
            </button>
          </>}>
          <div style={{ padding: '20px 24px' }}>
            {outsideError.length > 0 && (
              <div style={{ padding: '10px 14px', marginBottom: 16, borderRadius: 10, background: 'rgba(220,38,38,0.08)', border: '1px solid rgba(220,38,38,0.2)', color: '#b91c1c', fontSize: 13 }}>
                {outsideError.join(' ')}
              </div>
            )}
            <SheetSection icon="location" title="Where you are">
              <p style={{ fontSize: 13, color: TEXT.body, margin: 0 }}>
                {outside.check.message}
                {' '}<a href={`https://www.google.com/maps?q=${outside.fix.latitude},${outside.fix.longitude}`} target="_blank" rel="noopener noreferrer" style={{ color: '#FF6A2A', fontWeight: 600 }}>See on map</a>
              </p>
            </SheetSection>
            <SheetSection icon="chat" title="Reason">
              <label style={sheetLabel}>Reason <Req /></label>
              <input data-tour="hr-myatt-outside-reason" style={sheetInput} value={outsideReason} onChange={(e) => setOutsideReason(e.target.value)} maxLength={500}
                placeholder="e.g. Commissioning at customer site, Nagpur" />
            </SheetSection>
          </div>
        </FormSheet>
      )}

      <h3 style={{ fontSize: 15, fontWeight: 700, color: TEXT.heading, margin: '0 0 10px' }}>My correction requests</h3>
      <div data-tour="hr-myatt-regs-table" style={{ borderRadius: 18, background: GLASS.card, backdropFilter: GLASS.blur, WebkitBackdropFilter: GLASS.blur, border: `1px solid ${GLASS.border}`, boxShadow: SHADOWS.glass(), overflow: 'auto', maxHeight: 'calc(100vh - 320px)' }}>
        <table style={{ width: '100%', borderCollapse: 'collapse', minWidth: 820 }}>
          <thead>
            <tr>
              {['Request', 'Date', 'Asked for', 'Times', 'Reason', 'Status', ''].map((h, hi) => (
                <th key={h} style={{ textAlign: 'left', padding: '10px 14px', fontSize: 11, fontWeight: 600, letterSpacing: '.03em', textTransform: 'uppercase', color: TEXT.muted, position: 'sticky', top: 0, background: '#fdf1e6', zIndex: 1 }}>{h}{hi === 0 && <RowCount count={regs.length} />}</th>
              ))}
            </tr>
          </thead>
          <tbody>
            {loading ? (
              <tr><td colSpan={7} style={{ padding: 20, textAlign: 'center', fontSize: 13, color: TEXT.muted }}>Loading…</td></tr>
            ) : regs.length === 0 ? (
              <tr><td colSpan={7} style={{ padding: 20, textAlign: 'center', fontSize: 13, color: TEXT.muted }}>No correction requests yet — click a past day in the calendar above, or use Request correction.</td></tr>
            ) : regs.map((r) => (
              <tr key={r.id}>
                <td style={{ ...td, fontWeight: 600, color: TEXT.heading }}>{r.request_no}</td>
                <td style={td}>{dmy(r.attendance_date)}</td>
                <td style={td}>{ATT_LABELS[r.requested_status] || r.requested_status}</td>
                <td style={td}>{r.check_in_time || '--'} – {r.check_out_time || '--'}</td>
                <td style={{ ...td, maxWidth: 260 }}>{r.reason}</td>
                <td style={td}>
                  <span style={pillStyle(STATUS_HEX[r.status])}>
                    {STATUS_LABELS[r.status] || r.status}
                  </span>
                  {r.decision_remarks && <div style={{ fontSize: 12, color: TEXT.muted, marginTop: 4 }}>“{r.decision_remarks}”</div>}
                </td>
                <td style={td}>
                  {r.can_cancel && <span onClick={() => setCancelTarget(r)} style={{ fontSize: 12, fontWeight: 600, color: '#DC2626', cursor: 'pointer' }}>Cancel</span>}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      <MyTimeEvaluation />

      <ConfirmDialog
        open={!!withdrawPunch}
        title="Withdraw this punch?"
        message={withdrawPunch ? `Your ${withdrawPunch.direction === 'out' ? 'check-out' : 'check-in'} at ${withdrawPunch.time} is taken back from your reporting manager and will not count in your attendance.` : ''}
        confirmLabel="Withdraw"
        cancelLabel="Keep it"
        onConfirm={doWithdrawPunch}
        onCancel={() => setWithdrawPunch(null)}
      />
      <ConfirmDialog
        open={!!cancelTarget}
        title="Cancel this correction request?"
        message={cancelTarget ? `${cancelTarget.request_no} for ${dmy(cancelTarget.attendance_date)} will be withdrawn.` : ''}
        confirmLabel="Withdraw request"
        cancelLabel="Keep it"
        danger
        onConfirm={doCancel}
        onCancel={() => setCancelTarget(null)}
      />
    </div>
  )
}
