'use client'

import Select from '@/components/shared/Select'
import { useEffect, useState } from 'react'
import { useRouter } from 'next/navigation'
import { useRequireApp } from '@/hooks/useAuth'
import { useCan } from '@/lib/permissions'
import { hrApi } from '@/lib/api'
import { HrLifecycleCounts, HrLifecycleEvent, HrLifecycleEventType, HrProbationPerson } from '@/types'
import { TEXT, GLASS, SHADOWS, BORDER } from '@/lib/theme'
import { primaryBtnStyle, RowCount, pillStyle } from '@/components/shared/ui'
import { extractErrorMessages } from '@/lib/validation'
import HrNav from '@/components/hr/HrNav'
import { recordPath } from '@/lib/recordRef'

const TYPE_LABELS: Record<string, string> = { joining: 'Joining', confirmation: 'Confirmation', transfer: 'Transfer', promotion: 'Promotion', exit: 'Exit' }
const TYPE_HEX: Record<string, string> = { joining: '#16A34A', confirmation: '#0891B2', transfer: '#2563EB', promotion: '#7C3AED', exit: '#DC2626' }
const STATUS_LABELS: Record<string, string> = { draft: 'Draft', in_progress: 'In Progress', scheduled: 'Scheduled', completed: 'Completed', cancelled: 'Cancelled' }
const STATUS_HEX: Record<string, string> = { draft: '#78716C', in_progress: '#F59E0B', scheduled: '#7C3AED', completed: '#16A34A', cancelled: '#94A3B8' }
const TYPES: HrLifecycleEventType[] = ['joining', 'confirmation', 'transfer', 'promotion', 'exit']

const inputStyle: React.CSSProperties = {
  padding: '9px 12px', borderRadius: 10, border: `1px solid ${BORDER.normal}`,
  background: 'rgba(255,255,255,.7)', fontSize: 13, outline: 'none', color: TEXT.body,
}
const cardStyle: React.CSSProperties = {
  borderRadius: 16, background: GLASS.card, backdropFilter: GLASS.blur, WebkitBackdropFilter: GLASS.blur,
  border: `1px solid ${GLASS.border}`, boxShadow: SHADOWS.glass(), padding: '14px 16px', cursor: 'pointer', textAlign: 'left',
}
const td: React.CSSProperties = { padding: '10px 14px', fontSize: 13, color: TEXT.body, borderTop: `1px solid ${BORDER.light}` }

const fmtDate = (d: string | null) => (d ? d.split('-').reverse().join('-') : '—')
/** "Name (WF-00001)" — the Employee ID only when the person has one. */
const subjectLabel = (e: HrLifecycleEvent) => {
  const name = e.subject_name || '—'
  return e.employee_code ? `${name} (${e.employee_code})` : name
}

export default function HrLifecyclePage() {
  const { isAuthorized, isLoading } = useRequireApp('hr')
  const { can } = useCan()
  const router = useRouter()

  const [events, setEvents] = useState<HrLifecycleEvent[]>([])
  const [counts, setCounts] = useState<HrLifecycleCounts | null>(null)
  const [error, setError] = useState<string[]>([])
  const [search, setSearch] = useState('')
  const [debounced, setDebounced] = useState('')
  const [typeFilter, setTypeFilter] = useState('')
  // The list shows everything by default - all years, all types, all statuses (owner, 2026-12-10).
  const [statusFilter, setStatusFilter] = useState('')
  const thisYear = new Date().getFullYear()
  const [yearFilter, setYearFilter] = useState('')
  const [probation, setProbation] = useState<HrProbationPerson[] | null>(null)

  useEffect(() => {
    const t = setTimeout(() => setDebounced(search), 300)
    return () => clearTimeout(t)
  }, [search])

  useEffect(() => {
    if (!isAuthorized) return
    hrApi.getLifecycleCounts(yearFilter ? Number(yearFilter) : null).then(setCounts).catch(() => setCounts(null))
  }, [isAuthorized, yearFilter])

  // People on probation — shown when the Confirmation card is picked.
  useEffect(() => {
    if (!isAuthorized || typeFilter !== 'confirmation' || probation !== null) return
    hrApi.getLifecycleProbation().then(setProbation).catch(() => setProbation([]))
  }, [isAuthorized, typeFilter, probation])

  const years = Array.from(new Set([thisYear, ...(counts?.years || [])])).sort((a, b) => b - a)

  // The list API returns 200 events by default — ask for its maximum (1000) so the list and its count aren't cut short.
  const queryKey = JSON.stringify({ limit: 1000, year: yearFilter ? Number(yearFilter) : undefined, event_type: typeFilter || undefined, open_only: statusFilter === 'open' || undefined,
    status: statusFilter && statusFilter !== 'open' ? statusFilter : undefined, q: debounced.trim() || undefined })
  // Loading until the answer for the current filters has arrived (no setState inside the effect body).
  const [loadedKey, setLoadedKey] = useState<string | null>(null)
  const loading = loadedKey !== queryKey

  useEffect(() => {
    if (!isAuthorized) return
    let live = true
    hrApi.listLifecycleEvents(JSON.parse(queryKey))
      .then((data) => { if (live) { setEvents(Array.isArray(data) ? data : []); setError([]) } })
      .catch((err) => { if (live) setError(extractErrorMessages(err, 'Could not load lifecycle events.')) })
      .finally(() => { if (live) setLoadedKey(queryKey) })
    return () => { live = false }
  }, [isAuthorized, queryKey])

  if (isLoading || !isAuthorized) return null

  return (
    <div>
      <HrNav />

      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start', gap: 16, marginBottom: 20, flexWrap: 'wrap' }}>
        <div>
          <p style={{ fontSize: 11.5, fontWeight: 600, letterSpacing: '.05em', textTransform: 'uppercase', color: TEXT.muted, margin: '0 0 4px' }}>
            HR &amp; Administration
          </p>
          <h1 style={{ fontSize: 24, fontWeight: 700, color: TEXT.heading, margin: '0 0 4px' }}>Lifecycle</h1>
          <p style={{ fontSize: 13.5, color: TEXT.muted, margin: 0 }}>Joining, confirmation, transfer, promotion and exit events with their checklists.</p>
        </div>
        {can('hr', 'lifecycle', 'create') && <button
          type="button"
          data-tour="hr-lc-new-btn"
          onClick={() => router.push('/dashboard/hr/lifecycle/new')}
          style={{ ...primaryBtnStyle, boxShadow: `0 8px 20px ${SHADOWS.glowOrange}` }}
        >
          + New Event
        </button>}
      </div>

      <div data-tour="hr-lc-type-cards" style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(150px, 1fr))', gap: 12, marginBottom: 18 }}>
        {TYPES.map((t) => {
          const active = typeFilter === t
          const inYear = counts?.year_by_type?.[t] ?? 0
          const openN = counts?.open_by_type[t] ?? 0
          return (
            <button
              key={t}
              type="button"
              data-tour={`hr-lc-card-${t}`}
              aria-pressed={active}
              // Picking a card lists every event of that type in the year (all statuses).
              onClick={() => { setTypeFilter(active ? '' : t); setStatusFilter('') }}
              style={{ ...cardStyle, border: active ? `1px solid ${TYPE_HEX[t]}` : cardStyle.border }}
            >
              <div style={{ fontSize: 11, fontWeight: 700, letterSpacing: '.04em', textTransform: 'uppercase', color: TYPE_HEX[t] }}>{TYPE_LABELS[t]}</div>
              <div style={{ fontSize: 24, fontWeight: 700, color: TEXT.heading, marginTop: 4 }}>{counts ? inYear : '—'}</div>
              <div style={{ fontSize: 11.5, color: TEXT.muted }}>
                {yearFilter ? `in ${yearFilter}` : 'all years'}{counts ? ` · ${openN} open` : ''}
              </div>
              {t === 'confirmation' && counts && (counts.on_probation ?? 0) > 0 && (
                <div style={{ fontSize: 11.5, fontWeight: 600, color: (counts.probation_due_soon ?? 0) > 0 ? '#B45309' : TYPE_HEX[t], marginTop: 2 }}>
                  {counts.on_probation} on probation{(counts.probation_due_soon ?? 0) > 0 ? ` · ${counts.probation_due_soon} due in 7 days` : ''}
                </div>
              )}
            </button>
          )
        })}
      </div>

      {typeFilter === 'confirmation' && (
        <div data-tour="hr-lc-probation" style={{ borderRadius: 18, background: GLASS.card, backdropFilter: GLASS.blur, WebkitBackdropFilter: GLASS.blur, border: `1px solid ${GLASS.border}`, boxShadow: SHADOWS.glass(), padding: '14px 16px', marginBottom: 18 }}>
          <div style={{ fontSize: 13, fontWeight: 700, color: TEXT.heading }}>On probation — waiting for confirmation{probation ? ` (${probation.length})` : ''}</div>
          <p style={{ fontSize: 12.5, color: TEXT.muted, margin: '2px 0 10px' }}>
            On the probation end date HR gets a notification and the employee is confirmed automatically. To keep someone on probation longer, change the Probation End Date on their record before that day.
          </p>
          {probation === null ? <p style={{ fontSize: 13, color: TEXT.muted, margin: 0 }}>Loading…</p>
            : probation.length === 0 ? <p style={{ fontSize: 13, color: TEXT.muted, margin: 0 }}>Nobody is on probation right now.</p>
            : (
              <div style={{ overflowX: 'auto' }}>
                <table style={{ width: '100%', borderCollapse: 'collapse', minWidth: 620 }}>
                  <thead>
                    <tr>{['Employee', 'Joined', 'Probation ends', 'Confirmation'].map((h, hi) => (
                      <th key={h} style={{ textAlign: 'left', padding: '6px 14px', fontSize: 11, fontWeight: 600, letterSpacing: '.03em', textTransform: 'uppercase', color: TEXT.muted }}>
                        {h}{hi === 0 && <RowCount count={probation.length} />}
                      </th>
                    ))}</tr>
                  </thead>
                  <tbody>
                    {probation.map((p) => {
                      const due = p.days_left !== null && p.days_left <= 7
                      return (
                        <tr key={p.profile_id} style={{ cursor: 'pointer' }}
                          onClick={() => router.push(p.has_login ? recordPath('/dashboard/hr/employees', p, 'user_id') : recordPath('/dashboard/hr/employees/workers', p, 'profile_id'))}>
                          <td style={td}><span style={{ fontWeight: 600, color: TEXT.heading }}>{p.name}</span>{p.employee_code ? ` (${p.employee_code})` : ''}</td>
                          <td style={{ ...td, whiteSpace: 'nowrap' }}>{fmtDate(p.date_of_joining)}</td>
                          <td style={{ ...td, whiteSpace: 'nowrap' }}>{fmtDate(p.probation_end_date)}</td>
                          <td style={{ ...td, whiteSpace: 'nowrap', color: due ? '#B45309' : TEXT.body, fontWeight: due ? 600 : 400 }}>
                            {p.days_left === null ? 'No end date — set it on the record'
                              : p.days_left < 0 ? 'Due — confirmed on the next daily run'
                              : p.days_left === 0 ? 'Today' : `In ${p.days_left} day${p.days_left === 1 ? '' : 's'}`}
                          </td>
                        </tr>
                      )
                    })}
                  </tbody>
                </table>
              </div>
            )}
        </div>
      )}


      {error.length > 0 && (
        <div style={{ padding: '10px 14px', marginBottom: 16, borderRadius: 10, background: 'rgba(220,38,38,0.08)', border: '1px solid rgba(220,38,38,0.2)', color: '#b91c1c', fontSize: 13 }}>
          {error.join(' ')}
        </div>
      )}

      <div style={{ display: 'flex', gap: 10, marginBottom: 14, flexWrap: 'wrap' }}>
        <input
          data-tour="hr-lc-search"
          style={{ ...inputStyle, flex: '1 1 240px', maxWidth: 340 }}
          placeholder="Search event no, employee name or Employee ID…"
          value={search}
          onChange={(e) => setSearch(e.target.value)}
        />
        <Select data-tour="hr-lc-year-filter" aria-label="Year" style={{ ...inputStyle, flex: '0 1 130px' }} value={yearFilter} onChange={(e) => setYearFilter(e.target.value)}>
          {years.map((y) => <option key={y} value={String(y)}>{y}</option>)}
          <option value="">All years</option>
        </Select>
        <Select data-tour="hr-lc-type-filter" style={{ ...inputStyle, flex: '0 1 170px' }} value={typeFilter} onChange={(e) => setTypeFilter(e.target.value)}>
          <option value="">All types</option>
          {TYPES.map((t) => <option key={t} value={t}>{TYPE_LABELS[t]}</option>)}
        </Select>
        <Select data-tour="hr-lc-status-filter" style={{ ...inputStyle, flex: '0 1 170px' }} value={statusFilter} onChange={(e) => setStatusFilter(e.target.value)}>
          <option value="">All statuses</option>
          <option value="open">Open (draft + in progress)</option>
          <option value="draft">Draft</option>
          <option value="in_progress">In Progress</option>
          <option value="completed">Completed</option>
          <option value="cancelled">Cancelled</option>
        </Select>
      </div>

      <div style={{
        borderRadius: 18, background: GLASS.card, backdropFilter: GLASS.blur, WebkitBackdropFilter: GLASS.blur,
        border: `1px solid ${GLASS.border}`, boxShadow: SHADOWS.glass(), overflow: 'auto', maxHeight: 'calc(100vh - 320px)',
      }}>
        <table data-tour="hr-lc-table" style={{ width: '100%', borderCollapse: 'collapse', minWidth: 940 }}>
          <thead>
            <tr>
              {['Event No', 'Type', 'Employee / Candidate', 'Effective', 'Checklist', 'Status', 'Raised'].map((h, hi) => (
                <th key={h} style={{ textAlign: 'left', padding: '10px 14px', fontSize: 11, fontWeight: 600, letterSpacing: '.03em', textTransform: 'uppercase', color: TEXT.muted, position: 'sticky', top: 0, background: '#fdf1e6', zIndex: 1 }}>
                  {h}{hi === 0 && <RowCount count={events.length} />}
                </th>
              ))}
            </tr>
          </thead>
          <tbody>
            {loading ? (
              <tr><td colSpan={7} style={{ padding: 20, textAlign: 'center', fontSize: 13, color: TEXT.muted }}>Loading…</td></tr>
            ) : events.length === 0 ? (
              <tr><td colSpan={7} style={{ padding: 20, textAlign: 'center', fontSize: 13, color: TEXT.muted }}>
                {debounced || typeFilter || statusFilter ? 'No lifecycle events match these filters.' : `No lifecycle events ${yearFilter ? `in ${yearFilter}` : 'yet'}. Use + New Event to start a joining, confirmation, transfer, promotion or exit.`}
              </td></tr>
            ) : (
              events.map((e) => {
                const done = e.items_total - e.items_pending
                const pct = e.items_total ? Math.round((done / e.items_total) * 100) : 0
                return (
                  <tr key={e.id} onClick={() => router.push(recordPath('/dashboard/hr/lifecycle', e))} style={{ cursor: 'pointer' }}>
                    <td style={{ ...td, fontWeight: 600, color: TEXT.heading, whiteSpace: 'nowrap' }}>{e.event_no}</td>
                    <td style={td}>
                      <span style={pillStyle(TYPE_HEX[e.event_type])}>
                        {TYPE_LABELS[e.event_type] || e.event_type}
                      </span>
                    </td>
                    <td style={td}>
                      <div style={{ fontWeight: 600, color: TEXT.heading }}>{subjectLabel(e)}</div>
                      <div style={{ fontSize: 11.5, color: TEXT.muted }}>
                        {e.subject_email || (e.has_login === false ? 'No portal login' : '')}
                        {e.event_type === 'joining' && !e.user_id && !e.profile_id && <span style={{ color: '#B45309', fontWeight: 600 }}> · not linked yet</span>}
                      </div>
                    </td>
                    <td style={{ ...td, whiteSpace: 'nowrap' }}>{fmtDate(e.event_type === 'exit' ? (e.last_working_day || e.effective_date) : e.effective_date)}</td>
                    <td style={{ ...td, minWidth: 130 }} data-tour="hr-lc-checklist-progress">
                      {e.items_total ? (
                        <>
                          <div style={{ fontSize: 12, color: TEXT.body, marginBottom: 4 }}>{done} / {e.items_total} done</div>
                          <div style={{ height: 5, borderRadius: 9999, background: 'rgba(0,0,0,0.07)', overflow: 'hidden' }}>
                            <div style={{ width: `${pct}%`, height: '100%', background: pct === 100 ? '#16A34A' : '#F59E0B' }} />
                          </div>
                        </>
                      ) : <span style={{ color: TEXT.muted }}>No items</span>}
                    </td>
                    <td style={td} data-tour="hr-lc-status-badge">
                      <span style={pillStyle(STATUS_HEX[e.status])}>
                        {STATUS_LABELS[e.status] || e.status}
                      </span>
                    </td>
                    <td style={{ ...td, whiteSpace: 'nowrap' }}>
                      <div>{e.created_at ? fmtDate(e.created_at.slice(0, 10)) : '—'}</div>
                      <div style={{ fontSize: 11.5, color: TEXT.muted }}>{e.created_by_name || ''}</div>
                    </td>
                  </tr>
                )
              })
            )}
          </tbody>
        </table>
      </div>
    </div>
  )
}
