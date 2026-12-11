'use client'

import Select from '@/components/shared/Select'
import { useCallback, useEffect, useMemo, useState } from 'react'
import { useAuth, useRequireApp } from '@/hooks/useAuth'
import ReasonSheet from '@/components/shared/ReasonSheet'
import { useCan } from '@/lib/permissions'
import { useVisibility } from '@/lib/visibility'
import { VisTd, VisTh } from '@/lib/visibilityComponents'
import { sampleLeaveBalances, sampleLeaveRequests, sampleLeaveTypes } from '@/lib/hrPreviewSamples'
import { hrApi } from '@/lib/api'
import { HrAttendanceLookups, HrLeaveAllotSummary, HrLeaveBalance, HrLeaveRequest, HrLeaveType } from '@/types'
import { TEXT, GLASS, SHADOWS, BORDER } from '@/lib/theme'
import { secondaryBtnStyle, chipBtnStyle, primaryBtnStyle, RowCount, pillStyle } from '@/components/shared/ui'
import HrNav from '@/components/hr/HrNav'
import { FormSheet, SheetSection, SheetIcon, Req, SHEET, sheetBtn, sheetInput, sheetLabel, sheetHint } from '@/components/shared/FormSheet'
import LeaveApplyForm from '@/components/hr/leave/LeaveApplyForm'
import ConfirmDialog from '@/components/erp/ConfirmDialog'
import PromptDialog from '@/components/erp/PromptDialog'
import DateField from '@/components/erp/DateField'
import SearchableSelect from '@/components/erp/SearchableSelect'
import { extractErrorMessages } from '@/lib/validation'
import { personLabel } from '@/components/hr/masters/masterUi'
import NoLoginTag, { hrEntersFor } from '@/components/hr/attendance/NoLoginTag'

const STATUS_LABELS: Record<string, string> = { pending: 'Pending', approved: 'Approved', rejected: 'Rejected', cancelled: 'Cancelled' }
const STATUS_HEX: Record<string, string> = { pending: '#F59E0B', approved: '#16A34A', rejected: '#DC2626', cancelled: '#64748B' }
const SESSION_SHORT: Record<string, string> = { full: '', first_half: ' (1st half)', second_half: ' (2nd half)' }

const inputStyle: React.CSSProperties = {
  width: '100%', padding: '9px 12px', borderRadius: 10, border: `1px solid ${BORDER.normal}`,
  background: 'rgba(255,255,255,.7)', fontSize: 13, outline: 'none', color: TEXT.body, boxSizing: 'border-box',
}
const td: React.CSSProperties = { padding: '10px 14px', fontSize: 13, color: TEXT.body, borderTop: `1px solid ${BORDER.light}`, verticalAlign: 'top' }
const th: React.CSSProperties = { textAlign: 'left', padding: '10px 14px', fontSize: 11, fontWeight: 600, letterSpacing: '.03em', textTransform: 'uppercase', color: TEXT.muted, position: 'sticky', top: 0, background: '#fdf1e6', zIndex: 1, whiteSpace: 'nowrap' }
const tableWrap: React.CSSProperties = { borderRadius: 18, background: GLASS.card, backdropFilter: GLASS.blur, WebkitBackdropFilter: GLASS.blur, border: `1px solid ${GLASS.border}`, boxShadow: SHADOWS.glass(), overflow: 'auto', maxHeight: 'calc(100vh - 320px)' }
const linkBtn = (color: string): React.CSSProperties => ({ background: 'none', border: 'none', padding: 0, fontSize: 12.5, fontWeight: 600, color, cursor: 'pointer', marginRight: 12 })

function num(v: string | number | null | undefined) {
  const n = Number(v || 0)
  return Number.isInteger(n) ? String(n) : n.toFixed(1)
}
function dmy(iso: string | null) {
  return iso ? `${iso.slice(8, 10)}/${iso.slice(5, 7)}/${iso.slice(0, 4)}` : '—'
}

function Banner({ errors, ok }: { errors?: string[]; ok?: string }) {
  if (errors && errors.length) {
    return <div style={{ padding: '10px 14px', marginBottom: 16, borderRadius: 10, background: 'rgba(220,38,38,0.08)', border: '1px solid rgba(220,38,38,0.2)', color: '#b91c1c', fontSize: 13 }}>{errors.join(' ')}</div>
  }
  if (ok) {
    return <div style={{ padding: '10px 14px', marginBottom: 16, borderRadius: 10, background: 'rgba(22,163,74,0.08)', border: '1px solid rgba(22,163,74,0.25)', color: '#166534', fontSize: 13 }}>{ok}</div>
  }
  return null
}

const TABS = [{ key: 'requests', label: 'Requests' }, { key: 'balances', label: 'Balances' }] as const

// Column header -> key in the role-wise visibility catalogue (core/features/hr.py, tables "requests" / "balances").
// Headers not listed (Request, Employee, Dates, Status, Leave type, Available, actions) are always shown.
const REQUEST_COLS: Record<string, string> = { 'Leave': 'leave', 'Days': 'days', 'Approver / decision': 'approver' }
const BALANCE_COLS: Record<string, string> = { 'Carried': 'carried', 'Allotted': 'allotted', 'Adjusted': 'adjusted', 'Used': 'used', 'Pending': 'pending' }

export default function HrLeavePage() {
  const { isAuthorized, isLoading } = useRequireApp('hr')
  const { can, canFeature } = useCan()
  // Allot / adjust balances = 'edit' on HR › Leave; applying for someone else = 'create'.
  // Approve / Reject / Cancel buttons follow the server's can_decide / can_cancel flags.
  // HR › Leave › Allot & adjust balances feature (allot = create, adjust = edit)
  const canAllot = canFeature('hr', 'leave', 'balance_admin', 'create')
  const canAdjust = canFeature('hr', 'leave', 'balance_admin', 'edit')
  // Admin override (2026-12-10): an approved leave that has already started is normally corrected by HR, not cancelled.
  // An admin may still cancel it with a reason; the server restores the balance and clears the leave days
  // (never inside a month locked for payroll).
  const { user: me } = useAuth()
  const isAdmin = me?.role === 'admin'
  const todayIso = new Date(Date.now() - new Date().getTimezoneOffset() * 60000).toISOString().slice(0, 10)
  const [adminCancel, setAdminCancel] = useState<HrLeaveRequest | null>(null)
  // Role-wise visibility (Organization › Role & Permissions › HR › Leave › Visibility): hidden list columns.
  // In the Role editor's "Preview & choose" (vis.preview) the lists draw made-up rows and every column, with toggles.
  const vis = useVisibility('hr:leave')
  const showReqCol = (header: string) => !REQUEST_COLS[header] || vis.preview || vis.showColumn('requests', REQUEST_COLS[header])
  const showBalCol = (header: string) => !BALANCE_COLS[header] || vis.preview || vis.showColumn('balances', BALANCE_COLS[header])
  const requestHeaders = ['Request', 'Employee', 'Leave', 'Dates', 'Days', 'Status', 'Approver / decision', ''].filter(showReqCol)
  const balanceHeaders = ['Employee', 'Leave type', 'Carried', 'Allotted', 'Adjusted', 'Used', 'Pending', 'Available', ''].filter(showBalCol)
  const canBalance = canAllot || canAdjust
  const thisYear = new Date().getFullYear()
  const [tab, setTab] = useState<'requests' | 'balances'>('requests')
  const [types, setTypes] = useState<HrLeaveType[]>(vis.preview ? sampleLeaveTypes : [])
  const [lookups, setLookups] = useState<HrAttendanceLookups | null>(null)
  const [error, setError] = useState<string[]>([])
  const [notice, setNotice] = useState('')

  // requests
  const [requests, setRequests] = useState<HrLeaveRequest[]>(vis.preview ? sampleLeaveRequests : [])
  const [reqLoading, setReqLoading] = useState(!vis.preview)
  const [status, setStatus] = useState('pending')
  const [typeFilter, setTypeFilter] = useState('')
  const [search, setSearch] = useState('')
  const [dateFrom, setDateFrom] = useState('')
  const [dateTo, setDateTo] = useState('')
  const [decision, setDecision] = useState<{ kind: 'approve' | 'reject' | 'cancel'; req: HrLeaveRequest } | null>(null)
  const [applyFor, setApplyFor] = useState<string>('')
  const [showApply, setShowApply] = useState(false)

  // balances
  const [year, setYear] = useState(thisYear)
  const [balances, setBalances] = useState<HrLeaveBalance[]>(vis.preview ? sampleLeaveBalances : [])
  const [balLoading, setBalLoading] = useState(false)
  const [balType, setBalType] = useState('')
  const [balSearch, setBalSearch] = useState('')
  const [allotOpen, setAllotOpen] = useState(false)
  const [allotYear, setAllotYear] = useState(thisYear)
  const [allotTypes, setAllotTypes] = useState<number[]>([])
  const [prorate, setProrate] = useState(true)
  const [allotConfirm, setAllotConfirm] = useState(false)
  const [allotResult, setAllotResult] = useState<HrLeaveAllotSummary | null>(null)
  const [busy, setBusy] = useState(false)
  const [modalErrors, setModalErrors] = useState<string[]>([])
  const [adjust, setAdjust] = useState<{ profile_id: string; leave_type_id: string; year: number; delta: string; reason: string; label?: string } | null>(null)

  useEffect(() => {
    if (!isAuthorized || vis.preview) return
    Promise.all([hrApi.listLeaveTypes({ include_inactive: true }), hrApi.getAttendanceLookups()])
      .then(([t, l]) => { setTypes(t); setLookups(l) })
      .catch((err) => setError(extractErrorMessages(err, 'Could not load leave setup.')))
  }, [isAuthorized, vis.preview])

  const loadRequests = useCallback(() => {
    setReqLoading(true)
    // The list API returns 500 rows by default — ask for its maximum (2000) so the list and its count aren't cut short.
    const params: Record<string, unknown> = { limit: 2000 }
    if (status) params.status = status
    if (typeFilter) params.leave_type_id = Number(typeFilter)
    if (search.trim()) params.search = search.trim()
    if (dateFrom) params.date_from = dateFrom
    if (dateTo) params.date_to = dateTo
    hrApi.listLeaveRequests(params)
      .then((d) => setRequests(d))
      .catch((err) => setError(extractErrorMessages(err, 'Could not load leave requests.')))
      .finally(() => setReqLoading(false))
  }, [status, typeFilter, search, dateFrom, dateTo])

  const loadBalances = useCallback(() => {
    setBalLoading(true)
    const params: Record<string, unknown> = { year }
    if (balType) params.leave_type_id = Number(balType)
    if (balSearch.trim()) params.search = balSearch.trim()
    hrApi.listLeaveBalances(params)
      .then((d) => setBalances(d))
      .catch((err) => setError(extractErrorMessages(err, 'Could not load leave balances.')))
      .finally(() => setBalLoading(false))
  }, [year, balType, balSearch])

  useEffect(() => {
    if (!isAuthorized || vis.preview || tab !== 'requests') return
    const h = setTimeout(loadRequests, 250)
    return () => clearTimeout(h)
  }, [isAuthorized, vis.preview, tab, loadRequests])

  useEffect(() => {
    if (!isAuthorized || vis.preview || tab !== 'balances') return
    const h = setTimeout(loadBalances, 250)
    return () => clearTimeout(h)
  }, [isAuthorized, vis.preview, tab, loadBalances])

  const activeTypes = useMemo(() => types.filter((t) => t.is_active), [types])
  // Every employee record, with or without a login — the key is the HR record (profile_id). Records with no login first.
  const recordOptions = useMemo(
    () => [...(lookups?.employees || [])]
      .sort((a, b) => Number(!hrEntersFor(a)) - Number(!hrEntersFor(b))
        || (a.employee_code || '').localeCompare(b.employee_code || '', undefined, { numeric: true })
        || a.user_name.localeCompare(b.user_name))
      .map((e) => ({ value: String(e.profile_id), label: `${personLabel(e.user_name, e.employee_code)} — ${e.has_login === false ? 'No login' : e.login_active === false ? 'Login deactivated' : (e.user_email || 'has login')}` })),
    [lookups],
  )
  const pickedRecord = applyFor ? (lookups?.employees || []).find((e) => String(e.profile_id) === applyFor) : undefined
  const pickedNoLogin = hrEntersFor(pickedRecord)

  const decide = async (value: string) => {
    if (!decision) return
    const { kind, req } = decision
    setDecision(null)
    setError([]); setNotice('')
    if (kind === 'reject' && !value.trim()) {
      setError([`Give a reason for rejecting ${req.request_no} so ${req.user_name} knows what to change.`])
      return
    }
    try {
      if (kind === 'approve') await hrApi.approveLeaveRequest(req.id, value)
      else if (kind === 'reject') await hrApi.rejectLeaveRequest(req.id, value)
      else await hrApi.cancelLeaveRequest(req.id, value)
      setNotice(`${req.request_no} ${kind === 'approve' ? 'approved' : kind === 'reject' ? 'rejected' : 'cancelled'}. ${req.user_name} has been notified.`)
      loadRequests()
    } catch (err) {
      setError(extractErrorMessages(err, `${req.request_no} could not be updated.`))
    }
  }

  const openAttachment = async (r: HrLeaveRequest) => {
    try {
      const blob = await hrApi.getLeaveAttachmentBlob(r.id)
      window.open(URL.createObjectURL(blob), '_blank', 'noopener')
    } catch (err) {
      setError(extractErrorMessages(err, 'The attachment could not be opened.'))
    }
  }

  const runAllot = async () => {
    setAllotConfirm(false)
    setBusy(true); setModalErrors([])
    try {
      const res: HrLeaveAllotSummary = await hrApi.allotLeaveBalances({ year: allotYear, leave_type_ids: allotTypes.length ? allotTypes : null, prorate_joiners: prorate })
      setAllotResult(res)
      if (allotYear === year) loadBalances()
      else setYear(allotYear)
    } catch (err) {
      setModalErrors(extractErrorMessages(err, 'The leave could not be allotted.'))
    } finally {
      setBusy(false)
    }
  }

  const saveAdjust = async () => {
    if (!adjust) return
    const problems: string[] = []
    if (!adjust.profile_id) problems.push('Pick the employee.')
    if (!adjust.leave_type_id) problems.push('Pick the leave type.')
    const delta = Number(adjust.delta)
    if (!adjust.delta || Number.isNaN(delta) || delta === 0) problems.push('Enter the days to add (e.g. 2) or deduct (e.g. -1.5).')
    else if ((delta * 2) % 1 !== 0) problems.push('Adjust in steps of 0.5 day.')
    if (adjust.reason.trim().length < 3) problems.push('Give a reason — it is kept in the audit log and shown to the employee.')
    if (problems.length) { setModalErrors(problems); return }
    setBusy(true); setModalErrors([])
    try {
      const res: HrLeaveBalance = await hrApi.adjustLeaveBalance({
        profile_id: Number(adjust.profile_id), leave_type_id: Number(adjust.leave_type_id), year: adjust.year, delta, reason: adjust.reason.trim(),
      })
      setAdjust(null)
      setNotice(`${res.user_name}'s ${res.leave_type_name} for ${res.year} is now ${num(res.available)} days.`)
      loadBalances()
    } catch (err) {
      setModalErrors(extractErrorMessages(err, 'The balance could not be adjusted.'))
    } finally {
      setBusy(false)
    }
  }

  if (isLoading || !isAuthorized) return null

  return (
    <div>
      {!vis.preview && <HrNav />}

      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start', gap: 16, marginBottom: 16, flexWrap: 'wrap' }}>
        <div>
          <p style={{ fontSize: 11.5, fontWeight: 600, letterSpacing: '.05em', textTransform: 'uppercase', color: TEXT.muted, margin: '0 0 4px' }}>
            HR &amp; Administration
          </p>
          <h1 style={{ fontSize: 24, fontWeight: 700, color: TEXT.heading, margin: '0 0 4px' }}>Leave</h1>
          <p style={{ fontSize: 13.5, color: TEXT.muted, margin: 0 }}>{vis.preview ? 'Columns are shown with sample data.' : 'All leave requests and employee leave balances.'}</p>
        </div>
        {!vis.preview && <div style={{ display: 'flex', gap: 10, flexWrap: 'wrap' }}>
          {tab === 'requests' ? (can('hr', 'leave', 'create') &&
            <button type="button" data-tour="hr-leave-apply-behalf-btn" onClick={() => { setShowApply(true); setNotice('') }} style={primaryBtnStyle}>
              + Leave for employee
            </button>
          ) : canBalance && (
            <>
              {canAdjust && <button type="button" data-tour="hr-leave-adjust-btn" style={secondaryBtnStyle} onClick={() => { setModalErrors([]); setAdjust({ profile_id: '', leave_type_id: activeTypes[0] ? String(activeTypes[0].id) : '', year, delta: '', reason: '' }) }}>Adjust balance</button>}
              {canAllot && <button type="button" data-tour="hr-leave-allot-btn" onClick={() => { setModalErrors([]); setAllotResult(null); setAllotYear(year); setAllotTypes([]); setAllotOpen(true) }} style={primaryBtnStyle}>
                Allot year
              </button>}
            </>
          )}
        </div>}
      </div>

      <div style={{ display: 'flex', gap: 8, marginBottom: 16 }}>
        {TABS.map((t) => {
          const active = t.key === tab
          return (
            <button key={t.key} type="button" data-tour={`hr-leave-tab-${t.key}`} onClick={() => setTab(t.key)} style={chipBtnStyle(active)}>
              {t.label}
            </button>
          )
        })}
      </div>

      <Banner errors={error} ok={notice} />

      {tab === 'requests' && (
        <>
          {showApply && (pickedRecord ? (
            <LeaveApplyForm
              key={applyFor}
              types={activeTypes}
              profileId={pickedRecord.profile_id}
              userId={pickedRecord.user_id ?? undefined}
              noLogin={pickedNoLogin}
              title="Leave for employee"
              subtitle={pickedNoLogin
                ? 'No usable portal login: saved as approved at once, the days come off their balance and their supervisor is told.'
                : "Has a portal login: it still goes to the employee's reporting manager for approval."}
              employeePicker={<><label style={sheetLabel}>Employee <Req /></label><SearchableSelect value={applyFor} onChange={setApplyFor} options={recordOptions} placeholder="Search employee…" /></>}
              onCancel={() => { setShowApply(false); setApplyFor('') }}
              onSubmitted={(no) => {
                setShowApply(false); setApplyFor('')
                setNotice(pickedNoLogin ? `${no} was saved as approved for the employee.` : `${no} was submitted and sent to the employee's approver.`)
                if (pickedNoLogin) setStatus('')
                loadRequests()
              }}
            />
          ) : (
            <FormSheet width={580} icon="user" title="Leave for employee" subtitle="Pick the employee. With no portal login the leave is saved as approved at once; otherwise it goes to their reporting manager."
              onClose={() => setShowApply(false)} busy={false}
              footer={<button type="button" style={sheetBtn('secondary', SHEET.INK)} onClick={() => setShowApply(false)}>Cancel</button>}>
              <div style={{ padding: '20px 24px' }}>
                <SheetSection icon="user" title="Employee">
                  <label style={sheetLabel}>Employee <Req /></label>
                  <SearchableSelect value={applyFor} onChange={setApplyFor} options={recordOptions} placeholder="Search employee…" />
                  <p style={sheetHint}>The leave form opens as soon as you pick someone.</p>
                </SheetSection>
              </div>
            </FormSheet>
          ))}

          <div style={{ display: 'flex', gap: 10, marginBottom: 14, flexWrap: 'wrap', alignItems: 'center' }}>
            <input data-tour="hr-leave-search" style={{ ...inputStyle, flex: '1 1 220px', maxWidth: 300 }} placeholder="Search employee or request no…" value={search} onChange={(e) => setSearch(e.target.value)} />
            <Select data-tour="hr-leave-status-filter" style={{ ...inputStyle, flex: '0 1 160px', width: 'auto' }} value={status} onChange={(e) => setStatus(e.target.value)}>
              <option value="">All statuses</option>
              {Object.entries(STATUS_LABELS).map(([k, v]) => <option key={k} value={k}>{v}</option>)}
            </Select>
            <Select data-tour="hr-leave-type-filter" style={{ ...inputStyle, flex: '0 1 180px', width: 'auto' }} value={typeFilter} onChange={(e) => setTypeFilter(e.target.value)}>
              <option value="">All leave types</option>
              {types.map((t) => <option key={t.id} value={t.id}>{t.name}</option>)}
            </Select>
            <div data-tour="hr-leave-date-from" style={{ flex: '0 1 150px', minWidth: 140 }}><DateField value={dateFrom} onChange={setDateFrom} /></div>
            <span style={{ fontSize: 12, color: TEXT.muted }}>to</span>
            <div data-tour="hr-leave-date-to" style={{ flex: '0 1 150px', minWidth: 140 }}><DateField value={dateTo} onChange={setDateTo} /></div>
            {(dateFrom || dateTo) && <button type="button" style={linkBtn(TEXT.secondary)} onClick={() => { setDateFrom(''); setDateTo('') }}>Clear dates</button>}
          </div>

          <div data-tour="hr-leave-requests-table" style={tableWrap}>
            <table style={{ width: '100%', borderCollapse: 'collapse', minWidth: 1040 }}>
              <thead>
                <tr>{requestHeaders.map((h, hi) => REQUEST_COLS[h]
                  ? <VisTh key={h} vis={vis} table="requests" k={REQUEST_COLS[h]} style={h === 'Days' ? { ...th, textAlign: 'right' } : th}>{h}</VisTh>
                  : <th key={h} style={th}>{h}{hi === 0 && <RowCount count={requests.length} />}</th>)}</tr>
              </thead>
              <tbody>
                {reqLoading ? (
                  <tr><td colSpan={requestHeaders.length} style={{ padding: 20, textAlign: 'center', fontSize: 13, color: TEXT.muted }}>Loading…</td></tr>
                ) : requests.length === 0 ? (
                  <tr><td colSpan={requestHeaders.length} style={{ padding: 20, textAlign: 'center', fontSize: 13, color: TEXT.muted }}>No leave requests match these filters.</td></tr>
                ) : requests.map((r) => (
                  <tr key={r.id}>
                    <td style={{ ...td, fontWeight: 600, color: TEXT.heading }}>
                      {r.request_no}
                      <div style={{ fontSize: 11.5, fontWeight: 400, color: TEXT.muted }}>{r.created_at ? dmy(r.created_at.slice(0, 10)) : ''}</div>
                    </td>
                    <td style={td}>
                      <div style={{ fontWeight: 600 }}>{r.employee_name || r.user_name}<NoLoginTag who={r} /></div>
                      <div style={{ fontSize: 11.5, color: TEXT.muted }}>{[r.employee_code, r.department_name].filter(Boolean).join(' · ')}</div>
                      {r.entered_by_name && <div style={{ fontSize: 11.5, color: TEXT.muted }}>Entered by {r.entered_by_name} for the employee</div>}
                    </td>
                    <VisTd vis={vis} table="requests" k="leave" style={td}>
                      {r.leave_type_name}
                      {r.reason && <div style={{ fontSize: 12, color: TEXT.muted, marginTop: 2, maxWidth: 220 }}>{r.reason}</div>}
                    </VisTd>
                    <td style={{ ...td, whiteSpace: 'nowrap' }}>
                      {dmy(r.from_date)}{SESSION_SHORT[r.from_session]}
                      {r.to_date !== r.from_date && <div>→ {dmy(r.to_date)}{SESSION_SHORT[r.to_session]}</div>}
                    </td>
                    <VisTd vis={vis} table="requests" k="days" style={{ ...td, fontWeight: 700, textAlign: 'right' }}>{num(r.days)}</VisTd>
                    <td style={td}>
                      <span data-tour="hr-leave-status-badge" style={pillStyle(STATUS_HEX[r.status])}>{STATUS_LABELS[r.status] || r.status}</span>
                    </td>
                    <VisTd vis={vis} table="requests" k="approver" style={{ ...td, fontSize: 12.5 }}>
                      {r.status === 'pending' ? (r.approver_name || <span style={{ color: '#B45309' }}>HR (no manager)</span>) : (r.decided_by_name || '—')}
                      {r.decision_remarks && <div style={{ color: TEXT.muted, marginTop: 2 }}>“{r.decision_remarks}”</div>}
                    </VisTd>
                    <td data-tour="hr-leave-row-actions" style={{ ...td, whiteSpace: 'nowrap' }}>
                      {r.attachment_path && <button type="button" style={linkBtn('#2563EB')} onClick={() => openAttachment(r)}>File</button>}
                      {r.can_decide && <button type="button" style={linkBtn('#16A34A')} onClick={() => setDecision({ kind: 'approve', req: r })}>Approve</button>}
                      {r.can_decide && <button type="button" style={linkBtn('#DC2626')} onClick={() => setDecision({ kind: 'reject', req: r })}>Reject</button>}
                      {r.can_cancel && <button type="button" style={linkBtn(TEXT.secondary)} onClick={() => setDecision({ kind: 'cancel', req: r })}>Cancel</button>}
                      {isAdmin && !r.can_cancel && r.status === 'approved' && r.from_date <= todayIso && <button type="button" style={linkBtn('#DC2626')} onClick={() => setAdminCancel(r)}>Cancel (admin)</button>}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </>
      )}

      {tab === 'balances' && (
        <>
          <div style={{ display: 'flex', gap: 10, marginBottom: 14, flexWrap: 'wrap', alignItems: 'center' }}>
            <Select data-tour="hr-leave-bal-year" style={{ ...inputStyle, flex: '0 1 110px', width: 'auto' }} value={year} onChange={(e) => setYear(Number(e.target.value))}>
              {[thisYear + 1, thisYear, thisYear - 1, thisYear - 2].map((y) => <option key={y} value={y}>{y}</option>)}
            </Select>
            <Select data-tour="hr-leave-bal-type" style={{ ...inputStyle, flex: '0 1 180px', width: 'auto' }} value={balType} onChange={(e) => setBalType(e.target.value)}>
              <option value="">All leave types</option>
              {types.map((t) => <option key={t.id} value={t.id}>{t.name}</option>)}
            </Select>
            <input data-tour="hr-leave-bal-search" style={{ ...inputStyle, flex: '1 1 220px', maxWidth: 300 }} placeholder="Search employee…" value={balSearch} onChange={(e) => setBalSearch(e.target.value)} />
            <span style={{ fontSize: 12, color: TEXT.muted }}>{balances.length} balance row(s)</span>
          </div>
          <div data-tour="hr-leave-balances-table" style={tableWrap}>
            <table style={{ width: '100%', borderCollapse: 'collapse', minWidth: 980 }}>
              <thead>
                <tr>{balanceHeaders.map((h, hi) => BALANCE_COLS[h]
                  ? <VisTh key={h} vis={vis} table="balances" k={BALANCE_COLS[h]} style={{ ...th, textAlign: 'right' }}>{h}</VisTh>
                  : <th key={h} style={h === 'Available' ? { ...th, textAlign: 'right' } : th}>{h}{hi === 0 && <RowCount count={balances.length} />}</th>)}</tr>
              </thead>
              <tbody>
                {balLoading ? (
                  <tr><td colSpan={balanceHeaders.length} style={{ padding: 20, textAlign: 'center', fontSize: 13, color: TEXT.muted }}>Loading…</td></tr>
                ) : balances.length === 0 ? (
                  <tr><td colSpan={balanceHeaders.length} style={{ padding: 20, textAlign: 'center', fontSize: 13, color: TEXT.muted }}>
                    No balances for {year}{balSearch || balType ? ' match these filters' : ' yet. Use “Allot year” to give every active employee their annual quota'}.
                  </td></tr>
                ) : balances.map((b) => (
                  <tr key={b.id}>
                    <td style={td}>
                      <div style={{ fontWeight: 600 }}>{b.user_name}<NoLoginTag who={b} /></div>
                      <div style={{ fontSize: 11.5, color: TEXT.muted }}>{[b.employee_code, b.department_name].filter(Boolean).join(' · ')}</div>
                    </td>
                    <td style={td}>{b.leave_type_name} <span style={{ fontSize: 11, color: TEXT.muted }}>{b.leave_type_code}</span></td>
                    <VisTd vis={vis} table="balances" k="carried" style={{ ...td, textAlign: 'right' }}>{num(b.opening)}</VisTd>
                    <VisTd vis={vis} table="balances" k="allotted" style={{ ...td, textAlign: 'right' }}>{num(b.allotted)}</VisTd>
                    <VisTd vis={vis} table="balances" k="adjusted" style={{ ...td, textAlign: 'right', color: Number(b.adjusted) < 0 ? '#DC2626' : Number(b.adjusted) > 0 ? '#16A34A' : TEXT.body }}>{Number(b.adjusted) > 0 ? '+' : ''}{num(b.adjusted)}</VisTd>
                    <VisTd vis={vis} table="balances" k="used" style={{ ...td, textAlign: 'right' }}>{num(b.used)}</VisTd>
                    <VisTd vis={vis} table="balances" k="pending" style={{ ...td, textAlign: 'right', color: Number(b.pending) > 0 ? '#B45309' : TEXT.muted }}>{num(b.pending)}</VisTd>
                    <td style={{ ...td, fontWeight: 800, color: TEXT.heading, textAlign: 'right' }}>{b.is_paid === false ? '—' : num(b.available)}</td>
                    <td style={td}>
                      {canAdjust && <button type="button" data-tour="hr-leave-bal-adjust-link" style={linkBtn('#E85A1F')} onClick={() => { setModalErrors([]); setAdjust({ profile_id: String(b.profile_id), leave_type_id: String(b.leave_type_id), year: b.year, delta: '', reason: '', label: `${personLabel(b.user_name, b.employee_code)} · ${b.leave_type_name} · ${b.year} (available ${num(b.available)})` }) }}>Adjust</button>}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </>
      )}

      <ReasonSheet
        open={!!adminCancel}
        title={adminCancel ? `Cancel ${adminCancel.request_no} (admin)?` : ''}
        message={adminCancel ? `${adminCancel.user_name} · ${adminCancel.leave_type_name} · ${num(adminCancel.days)} day(s) from ${dmy(adminCancel.from_date)}. This leave has already started: the days go back to the balance and the leave days are cleared from attendance (HR then marks what the person actually did). Not possible in a month locked for payroll.` : ''}
        label="Reason for admin override"
        placeholder="At least 10 characters, e.g. employee came back to work on the first day"
        confirmLabel="Cancel leave (admin)"
        cancelLabel="Keep it"
        requireValue
        onConfirm={async (reason) => {
          if (!adminCancel) return
          const req = adminCancel
          await hrApi.cancelLeaveRequest(req.id, reason)
          setAdminCancel(null)
          setError([]); setNotice(`${req.request_no} cancelled by admin override; the balance is restored.`)
          loadRequests()
        }}
        onCancel={() => setAdminCancel(null)}
      />
      <PromptDialog
        open={!!decision}
        title={decision ? `${decision.kind === 'approve' ? 'Approve' : decision.kind === 'reject' ? 'Reject' : 'Cancel'} ${decision.req.request_no}?` : ''}
        message={decision ? `${decision.req.user_name} · ${decision.req.leave_type_name} · ${num(decision.req.days)} day(s) from ${dmy(decision.req.from_date)}.${decision.kind === 'reject' ? ' A reason is required.' : decision.kind === 'cancel' && decision.req.status === 'approved' ? ' The days go back to their balance.' : ''}` : ''}
        placeholder={decision?.kind === 'reject' ? 'Reason for rejecting (required)…' : 'Optional remarks…'}
        confirmLabel={decision?.kind === 'approve' ? 'Approve' : decision?.kind === 'reject' ? 'Reject' : 'Cancel leave'}
        cancelLabel="Back"
        danger={decision?.kind !== 'approve'}
        onConfirm={decide}
        onCancel={() => setDecision(null)}
      />

      {allotOpen && (
        <FormSheet width={640} tour="hr-leave-allot-sheet" icon="calendar" title="Allot annual leave"
          subtitle="Sets each employee record's allotted days to the type's annual quota and brings forward carry-forward balances."
          onClose={() => setAllotOpen(false)} busy={busy}
          footer={allotResult ? (
            <button type="button" style={sheetBtn('primary', SHEET.BLUE)} onClick={() => setAllotOpen(false)}><SheetIcon name="check" size={16} />Done</button>
          ) : <>
            <button type="button" style={sheetBtn('secondary', SHEET.INK, busy)} disabled={busy} onClick={() => setAllotOpen(false)}>Cancel</button>
            <button type="button" data-tour="hr-leave-allot-save" style={sheetBtn('primary', SHEET.BLUE, busy)} disabled={busy} onClick={() => setAllotConfirm(true)}><SheetIcon name="check" size={16} />{busy ? 'Allotting…' : `Allot ${allotYear}`}</button>
          </>}>
          <div style={{ padding: '20px 24px' }}>
            {allotResult ? (
              <SheetSection icon="check" title="Allotted" color="#16A34A">
                <p style={{ fontSize: 13.5, color: SHEET.BODY, margin: '0 0 10px' }}>
                  {allotResult.year} leave ({allotResult.leave_types.join(', ')}) for {allotResult.employees} active employees:
                </p>
                <ul style={{ fontSize: 13, color: SHEET.BODY, margin: 0, paddingLeft: 18 }}>
                  <li>{allotResult.created} new balance rows</li>
                  <li>{allotResult.updated} updated (quota or carry-forward changed)</li>
                  <li>{allotResult.unchanged} already up to date</li>
                  {allotResult.skipped_gender > 0 && <li>{allotResult.skipped_gender} skipped — gender-restricted type and the employee&apos;s gender doesn&apos;t match or isn&apos;t recorded</li>}
                  {allotResult.skipped_not_joined > 0 && <li>{allotResult.skipped_not_joined} skipped — joining date is after {allotResult.year}</li>}
                </ul>
              </SheetSection>
            ) : (
              <>
                <Banner errors={modalErrors} />
                <SheetSection icon="calendar" title="Year">
                  <div style={{ display: 'flex', gap: 12, alignItems: 'flex-end', flexWrap: 'wrap' }}>
                    <div style={{ flex: '0 1 120px' }}>
                      <label style={sheetLabel}>Year</label>
                      <Select data-tour="hr-leave-allot-year" style={sheetInput} value={allotYear} onChange={(e) => setAllotYear(Number(e.target.value))}>
                        {[thisYear + 1, thisYear, thisYear - 1].map((y) => <option key={y} value={y}>{y}</option>)}
                      </Select>
                    </div>
                    <label data-tour="hr-leave-allot-prorate" style={{ display: 'flex', alignItems: 'center', gap: 8, fontSize: 13, color: SHEET.BODY, cursor: 'pointer', paddingBottom: 10 }}>
                      <input type="checkbox" checked={prorate} onChange={(e) => setProrate(e.target.checked)} /> Pro-rate for employees who join during the year
                    </label>
                  </div>
                </SheetSection>
                <SheetSection icon="tag" title="Leave Types" extra={<span style={{ fontSize: 12, color: SHEET.MUTED }}>none ticked = all active</span>}>
                  <div data-tour="hr-leave-allot-types" style={{ display: 'flex', flexWrap: 'wrap', gap: 8 }}>
                    {activeTypes.map((t) => {
                      const on = allotTypes.includes(t.id)
                      return (
                        <button key={t.id} type="button" onClick={() => setAllotTypes(on ? allotTypes.filter((x) => x !== t.id) : [...allotTypes, t.id])} style={chipBtnStyle(on)}>
                          {t.code} · {t.is_paid ? `${num(t.annual_quota)}/yr` : 'unpaid'}{t.carry_forward ? ` · carry ≤ ${num(t.max_carry_forward)}` : ''}
                        </button>
                      )
                    })}
                  </div>
                  <p style={sheetHint}>Safe to run again — manual adjustments and days already used are never touched. Types with a quota of 0 and nothing to carry are skipped.</p>
                </SheetSection>
              </>
            )}
          </div>
        </FormSheet>
      )}

      <ConfirmDialog
        open={allotConfirm}
        title={`Allot ${allotYear} leave?`}
        message={`This updates the ${allotYear} balances of all ${lookups?.employees.length ?? ''} active employees${allotTypes.length ? ` for ${activeTypes.filter((t) => allotTypes.includes(t.id)).map((t) => t.code).join(', ')}` : ''}. Employees see the new balances straight away.`}
        confirmLabel="Allot"
        danger={false}
        onConfirm={runAllot}
        onCancel={() => setAllotConfirm(false)}
      />

      {adjust && (
        <FormSheet width={580} tour="hr-leave-adjust-sheet" icon="edit" title="Adjust leave balance"
          subtitle={adjust.label || 'Add or take away days on one employee\'s balance.'}
          onClose={() => setAdjust(null)} busy={busy}
          footer={<>
            <button type="button" style={sheetBtn('secondary', SHEET.INK, busy)} disabled={busy} onClick={() => setAdjust(null)}>Cancel</button>
            <button type="button" data-tour="hr-leave-adjust-save" style={sheetBtn('primary', SHEET.BLUE, busy)} disabled={busy} onClick={saveAdjust}><SheetIcon name="check" size={16} />{busy ? 'Saving…' : 'Save adjustment'}</button>
          </>}>
          <div style={{ padding: '20px 24px' }}>
            <Banner errors={modalErrors} />
            {!adjust.label && (
              <SheetSection icon="user" title="Balance">
                <div data-tour="hr-leave-adjust-employee" style={{ marginBottom: 12 }}>
                  <label style={sheetLabel}>Employee <Req /></label>
                  <SearchableSelect value={adjust.profile_id} onChange={(v) => setAdjust({ ...adjust, profile_id: v })} options={recordOptions} placeholder="Search employee…" />
                </div>
                <div style={{ display: 'flex', gap: 12, flexWrap: 'wrap' }}>
                  <div style={{ flex: '1 1 200px', minWidth: 0 }}>
                    <label style={sheetLabel}>Leave type <Req /></label>
                    <Select data-tour="hr-leave-adjust-type" style={sheetInput} value={adjust.leave_type_id} onChange={(e) => setAdjust({ ...adjust, leave_type_id: e.target.value })}>
                      {types.map((t) => <option key={t.id} value={t.id}>{t.name}</option>)}
                    </Select>
                  </div>
                  <div style={{ flex: '0 1 110px' }}>
                    <label style={sheetLabel}>Year</label>
                    <Select data-tour="hr-leave-adjust-year" style={sheetInput} value={adjust.year} onChange={(e) => setAdjust({ ...adjust, year: Number(e.target.value) })}>
                      {[thisYear + 1, thisYear, thisYear - 1].map((y) => <option key={y} value={y}>{y}</option>)}
                    </Select>
                  </div>
                </div>
              </SheetSection>
            )}
            <SheetSection icon="edit" title="Adjustment">
              <div style={{ display: 'flex', gap: 12, flexWrap: 'wrap' }}>
                <div style={{ flex: '0 1 130px' }}>
                  <label style={sheetLabel}>Days (+/-) <Req /></label>
                  <input data-tour="hr-leave-adjust-days" style={sheetInput} inputMode="decimal" value={adjust.delta} onChange={(e) => setAdjust({ ...adjust, delta: e.target.value.replace(/[^0-9.-]/g, '') })} placeholder="e.g. 1 or -0.5" />
                </div>
                <div style={{ flex: '1 1 260px' }}>
                  <label style={sheetLabel}>Reason <Req /></label>
                  <input data-tour="hr-leave-adjust-reason" style={sheetInput} value={adjust.reason} onChange={(e) => setAdjust({ ...adjust, reason: e.target.value })} placeholder="e.g. Comp-off for Sunday dispatch work" />
                </div>
              </div>
              <p style={sheetHint}>The reason is recorded in the audit log and sent to the employee.</p>
            </SheetSection>
          </div>
        </FormSheet>
      )}
    </div>
  )
}
