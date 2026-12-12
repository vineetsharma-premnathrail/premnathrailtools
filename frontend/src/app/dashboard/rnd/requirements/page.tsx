'use client'

import FilterMenu from '@/components/shared/FilterMenu'
import { RowCount, chipBtnStyle, inputStyle as sharedInputStyle } from '@/components/shared/ui'
import { useEffect, useState } from 'react'
import { useRouter } from 'next/navigation'
import { useRequireApp } from '@/hooks/useAuth'
import { rndApi } from '@/lib/api'
import { formatDateTime } from '@/lib/format'
import { REVISION_STATUS_LABEL, type RndRequirementRow } from '@/types/rndIntake'
import { priorityLabel } from '@/lib/priority'
import { TEXT, GLASS, SHADOWS, BORDER } from '@/lib/theme'
import RndNav from '@/components/rnd/RndNav'
import ScopeNote from '@/components/shared/ScopeNote'
import type { RndRequest } from '@/types'
import { extractErrorMessages } from '@/lib/validation'
import { recordPath } from '@/lib/recordRef'
import { useVisibility } from '@/lib/visibility'
import { VisTd, VisTh } from '@/lib/visibilityComponents'
import { sampleRequirements } from '@/lib/rndPreviewSamples'
import { useCan } from '@/lib/permissions'
import { RecordLink, safeHref, useUserPath } from '@/components/crm/RecordLink'

const SOURCE_OPTIONS = [
  { value: 'inquiry', label: 'Inquiries' },
  { value: 'tender', label: 'Tenders' },
]

// Shared 34px control scale; list filters keep their own width.
const inputStyle: React.CSSProperties = { ...sharedInputStyle, width: 'auto', background: 'rgba(255,255,255,.7)' }
const cellStyle: React.CSSProperties = { padding: '10px 14px', fontSize: 13, color: TEXT.body, borderTop: `1px solid ${BORDER.light}` }
// Header text wraps instead of being cut with "…" by TableFit.
const thStyle: React.CSSProperties = { textAlign: 'left', padding: '10px 14px', fontSize: 11, fontWeight: 600, letterSpacing: '.03em', textTransform: 'uppercase', color: TEXT.muted, position: 'sticky', top: 0, background: '#fdf1e6', zIndex: 1, whiteSpace: 'normal', textOverflow: 'clip', verticalAlign: 'bottom' }
// Customer and Product wrap onto two lines (then "…") instead of being cut to one line by TableFit.
const WRAP_MIN_PX: Record<string, number> = { Customer: 150, 'Product / Tender': 170 }
// Short status words in the list — the row's colour strip already carries the state.
const SHORT_STATUS: Record<string, string> = {
  submitted: 'Awaiting review', accepted: 'Accepted', returned: 'Returned', responded: 'Responded', closed: 'Closed', superseded: 'Superseded',
}
// R&D Response in a few words, its text coloured by how it stands
// (the row background is kept for priority: Urgent = light red).
const RED = '#b91c1c', ORANGE = '#c2410c', GREEN = '#15803d', BLUE = '#1d4ed8', PURPLE = '#6d28d9', GREY = '#78716c'
const dayNo = (iso: string) => Math.floor(Date.parse(iso.slice(0, 10)) / 86400000)
const todayNo = () => { const d = new Date(); return Math.floor(Date.UTC(d.getFullYear(), d.getMonth(), d.getDate()) / 86400000) }
function shortResponse(q: RndRequest, waitingBd = false): { text: string; color: string } {
  if (q.status === 'superseded') return { text: 'Re-sent', color: GREY }
  if (q.status === 'closed') return { text: 'Closed', color: GREY }
  if (q.status === 'withdrawn') return { text: 'Taken back', color: GREY }
  // Returned to BD: the work is with BD (fix and re-send), so no R&D due date runs.
  if (q.status === 'returned') return { text: 'With BD', color: GREY }
  if (q.status === 'responded') {
    const late = q.responded_at ? dayNo(q.responded_at) - dayNo(q.due_date) : 0
    return late > 0 ? { text: `Done · ${late}d late`, color: ORANGE } : { text: 'Done on time', color: GREEN }
  }
  // R&D asked BD for details: the clock is paused, never overdue while BD owes the answer.
  if (waitingBd || q.waiting_on === 'bd') return { text: 'Waiting for BD', color: PURPLE }
  const left = dayNo(q.due_date) - todayNo()
  if (left < 0) return { text: `${-left}d late`, color: RED }
  if (left === 0) return { text: 'Due today', color: ORANGE }
  return { text: `${left}d left`, color: left <= 2 ? ORANGE : BLUE }
}
// R&D Response filter: the same buckets the column shows (shortResponse), without the day numbers.
const RESPONSE_BUCKETS: { value: string; label: string }[] = [
  { value: 'late', label: 'Late' }, { value: 'due_today', label: 'Due today' }, { value: 'on_track', label: 'On track (days left)' },
  { value: 'waiting_bd', label: 'Waiting for BD' }, { value: 'done_on_time', label: 'Done on time' }, { value: 'done_late', label: 'Done late' },
  { value: 'with_bd', label: 'With BD (returned)' }, { value: 'closed', label: 'Closed' }, { value: 'taken_back', label: 'Taken back' },
  { value: 're_sent', label: 'Re-sent' }, { value: 'not_assigned', label: 'Not assigned' },
]
function responseBucket(r: RndRequirementRow): string {
  const q = r.rnd_request
  if (!q) return 'not_assigned'
  if (q.status === 'superseded') return 're_sent'
  if (q.status === 'closed') return 'closed'
  if (q.status === 'withdrawn') return 'taken_back'
  if (q.status === 'returned') return 'with_bd'
  if (q.status === 'responded') return q.responded_at && dayNo(q.responded_at) > dayNo(q.due_date) ? 'done_late' : 'done_on_time'
  if (r.waiting_on_bd || q.waiting_on === 'bd') return 'waiting_bd'
  const left = dayNo(q.due_date) - todayNo()
  return left < 0 ? 'late' : left === 0 ? 'due_today' : 'on_track'
}
const revOf = (r: RndRequirementRow) => (r.revision_code ? `R${r.revision_code.split('-R').pop()}` : '')
// R&D person on the response: '__team' when nobody is named.
const assigneeOf = (r: RndRequirementRow) => (r.rnd_request ? (r.rnd_request.assigned_to_id == null ? '__team' : String(r.rnd_request.assigned_to_id)) : '')

// Column filters (Filter menu). Empty = all.
type ColFilters = { rd: string; rev: string; status: string; customer: string; product: string; response: string; assignee: string; bdOwner: string; priority: string }
const NO_FILTERS: ColFilters = { rd: '', rev: '', status: '', customer: '', product: '', response: '', assignee: '', bdOwner: '', priority: '' }
const matches = (r: RndRequirementRow, f: ColFilters) =>
  (!f.rd || r.rd_number === f.rd)
  && (!f.rev || revOf(r) === f.rev)
  && (!f.status || r.status === f.status)
  && (!f.customer || (r.org_name || '') === f.customer)
  && (!f.product || (r.product || '') === f.product)
  && (!f.response || responseBucket(r) === f.response)
  && (!f.assignee || assigneeOf(r) === f.assignee)
  && (!f.bdOwner || (r.bd_owner || '') === f.bdOwner)
  && (!f.priority || priorityLabel(r.priority) === f.priority)
// Distinct values of the loaded rows, A→Z (numbers in order), each with how many rows have it.
// A picked value no loaded row has any more (e.g. Source changed) stays listed with (0), so the
// dropdown still shows why the list is empty instead of a blank box.
function optionsOf(list: RndRequirementRow[], get: (r: RndRequirementRow) => string, picked: string, label: (v: string, r: RndRequirementRow) => string = (v) => v, desc = false) {
  const seen = new Map<string, { label: string; n: number }>()
  for (const r of list) {
    const v = get(r)
    if (!v) continue
    const e = seen.get(v)
    if (e) e.n += 1
    else seen.set(v, { label: label(v, r), n: 1 })
  }
  const out = [...seen.entries()]
    .sort((a, b) => (desc ? -1 : 1) * a[1].label.localeCompare(b[1].label, undefined, { numeric: true }))
    .map(([value, e]) => ({ value, label: `${e.label} (${e.n})` }))
  return picked && !seen.has(picked) ? [{ value: picked, label: `${picked === '__team' ? 'Team (no one named)' : picked} (0)` }, ...out] : out
}

const shortDate = (iso: string) => `${iso.slice(8, 10)}/${iso.slice(5, 7)}`

// List tabs: open work stays on Pending; a responded requirement moves to Completed,
// one closed without a response (or replaced by a newer send) to Closed / Cancelled.
type ListTab = 'pending' | 'completed' | 'closed' | 'all'
const tabOf = (r: RndRequirementRow): Exclude<ListTab, 'all'> =>
  r.status === 'responded' ? 'completed' : r.status === 'closed' || r.status === 'superseded' ? 'closed' : 'pending'
const LIST_TABS: { k: ListTab; label: string; hint: string }[] = [
  { k: 'pending', label: 'Pending', hint: 'Waiting for review, accepted and being worked on, or with BD' },
  { k: 'completed', label: 'Completed', hint: 'R&D responded to CRM' },
  { k: 'closed', label: 'Closed / Cancelled', hint: 'Closed without a response, or replaced by a newer send' },
  { k: 'all', label: 'All', hint: 'Every requirement' },
]

const COLUMNS = ['R&D ID', 'Rev', 'Status', 'Source', 'Customer', 'Product / Tender', 'R&D Response', 'BD Owner', 'Last Received']
// Columns a role may hide (Role editor > R&D > Requirements > Visibility). R&D ID and Status always show.
const HIDEABLE: Record<string, string> = {
  Rev: 'revision', Source: 'source', Customer: 'customer', 'Product / Tender': 'product',
  'R&D Response': 'rnd_response', 'BD Owner': 'bd_owner', 'Last Received': 'last_received',
}

// Inbox of CRM requirements sent to R&D via "Send Technical Requirement to R&D": every one has an R&D ID
// (RDR-YYYY-NNNN), a revision per send, and a review state — R&D accepts it.
// Needs-my-review first, then R&D ID newest first (max → min); rows without an R&D ID last.
// The server sorts the same way.
function sortRows(list: RndRequirementRow[]): RndRequirementRow[] {
  return [...list].sort((a, b) =>
    Number(b.needs_my_review) - Number(a.needs_my_review)
    || Number(!a.rd_number) - Number(!b.rd_number)
    || (b.rd_number || '').localeCompare(a.rd_number || '', undefined, { numeric: true }))
}

export default function RndRequirementsPage() {
  const { isAuthorized, isLoading, user } = useRequireApp('rnd')
  const router = useRouter()
  const vis = useVisibility('rnd:requirements')
  const { can } = useCan()
  const userPath = useUserPath()
  // The inquiry / tender number opens its CRM page only for people who may see CRM inquiries (else plain text).
  const canOpenCrm = !vis.preview && can('crm', 'inquiries_tenders', 'view')

  const [rows, setRows] = useState<RndRequirementRow[]>([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | string[]>('')
  const [search, setSearch] = useState('')
  const [source, setSource] = useState('')
  // '' = everyone's · 'review' = waiting for my accept / return · 'respond' = accepted, waiting for my response
  const [mine, setMine] = useState<'' | 'review' | 'respond'>('')
  const [tab, setTab] = useState<ListTab>('pending')
  const [filters, setFilters] = useState<ColFilters>(NO_FILTERS)

  useEffect(() => {
    if (!isAuthorized) return
    // Role editor preview: made-up rows, nothing is loaded.
    if (vis.preview) { setRows(sampleRequirements); setLoading(false); return }
    const t = setTimeout(() => {
      rndApi.listRequirements({ search: search.trim() || undefined, source: source || undefined, mine: mine === 'respond' ? true : undefined, needs_my_review: mine === 'review' ? true : undefined })
        .then((data) => { setRows(sortRows(data)); setError('') })
        .catch((err) => setError(extractErrorMessages(err, 'Failed to load requirements sent from CRM.')))
        .finally(() => setLoading(false))
    }, 250)
    return () => clearTimeout(t)
  }, [isAuthorized, search, source, mine, vis.preview])

  if (isLoading || !isAuthorized) return null
  // The preview draws every column (hidden ones dimmed, with a toggle); normal use drops the hidden ones.
  const columns = COLUMNS.filter((h) => !HIDEABLE[h] || vis.preview || vis.showColumn('requirements', HIDEABLE[h]))

  const filtered = rows.filter((r) => matches(r, filters))
  const anyFilter = !!(search || source || mine) || Object.values(filters).some(Boolean)
  const tabCount = (k: ListTab) => (k === 'all' ? filtered.length : filtered.filter((r) => tabOf(r) === k).length)
  const shownRows = tab === 'all' ? filtered : filtered.filter((r) => tabOf(r) === tab)
  const statusLabel = (v: string) => SHORT_STATUS[v] || REVISION_STATUS_LABEL[v as keyof typeof REVISION_STATUS_LABEL] || v
  // Each dropdown counts the rows the OTHER filters leave, so "(5)" is what you get when you pick it.
  const others = (k: keyof ColFilters) => rows.filter((r) => matches(r, { ...filters, [k]: '' }))
  const respRows = others('response')
  const bucketCount = (v: string) => respRows.filter((r) => responseBucket(r) === v).length
  const allMatch = (r: RndRequirementRow) => matches(r, filters)
  const sourceCount = (v: string) => rows.filter((r) => r.source === v && allMatch(r)).length
  const pendingResend = rows.filter((r) => r.edited_after_send).length
  const toReview = rows.filter((r) => r.needs_my_review).length
  const awaitingMe = rows.filter((r) => r.status === 'accepted' && r.rnd_request?.status === 'open' && (r.rnd_request.assigned_to_id == null ? r.can_respond : r.rnd_request.assigned_to_id === user?.id))
  const overdueMine = awaitingMe.filter((r) => r.rnd_request?.is_late && !r.waiting_on_bd && r.rnd_request?.waiting_on !== 'bd').length

  return (
    <div>
      {!vis.preview && <RndNav />}

      <div data-tour="rnd-req-header" style={{ marginBottom: 20, display: 'flex', alignItems: 'flex-start', justifyContent: 'space-between', gap: 12, flexWrap: 'wrap' }}>
        <div>
        <h1 style={{ fontSize: 24, fontWeight: 700, color: TEXT.heading, margin: 0 }}>Requirements</h1>
        <p style={{ fontSize: 13, color: TEXT.muted, margin: '4px 0 0' }}>
          Customer requirements sent from CRM, each with an R&amp;D ID and revisions — open one and accept it.
          {toReview > 0 && <> <strong style={{ color: '#2563EB' }}>{toReview}</strong> waiting for your review.</>}
          {awaitingMe.length > 0 && <> <strong style={{ color: '#2563EB' }}>{awaitingMe.length}</strong> awaiting your response{overdueMine > 0 && <> (<strong style={{ color: '#DC2626' }}>{overdueMine} overdue</strong>)</>}.</>}
          {pendingResend > 0 && <> <strong style={{ color: '#EA580C' }}>{pendingResend}</strong> edited in CRM since last sent.</>}
        </p>
        </div>
      </div>

      {error && (
        <div style={{ padding: '10px 14px', marginBottom: 16, borderRadius: 10, background: 'rgba(220,38,38,0.08)', border: '1px solid rgba(220,38,38,0.2)', color: '#b91c1c', fontSize: 13 }}>
          {Array.isArray(error) ? error.join(' ') : error}
        </div>
      )}

      <div style={{ display: 'flex', gap: 10, marginBottom: 14, flexWrap: 'wrap' }}>
        <input
          data-tour="rnd-req-search"
          style={{ ...inputStyle, flex: '1 1 260px', minWidth: 200 }}
          placeholder="Search by R&D ID, inquiry/tender ID, product or customer…"
          value={search}
          onChange={(e) => setSearch(e.target.value)}
        />
        <FilterMenu
          tourId="rnd-req-filter-btn"
          fields={[
            { key: 'mine', label: 'Assigned', value: mine, allLabel: "Everyone's", options: [{ value: 'review', label: 'Waiting for my review' }, { value: 'respond', label: 'Awaiting my response' }] },
            { key: 'rd', label: 'R&D ID', value: filters.rd, options: optionsOf(others('rd'), (r) => r.rd_number || '', filters.rd, undefined, true) },
            { key: 'rev', label: 'Rev', value: filters.rev, options: optionsOf(others('rev'), revOf, filters.rev) },
            { key: 'status', label: 'Status', value: filters.status, options: optionsOf(others('status'), (r) => r.status || '', filters.status, statusLabel) },
            { key: 'source', label: 'Source', value: source, options: SOURCE_OPTIONS.map((o) => (source && source !== o.value ? o : { ...o, label: `${o.label} (${sourceCount(o.value)})` })) },
            { key: 'customer', label: 'Customer', value: filters.customer, options: optionsOf(others('customer'), (r) => r.org_name || '', filters.customer) },
            { key: 'product', label: 'Product / Tender', value: filters.product, options: optionsOf(others('product'), (r) => r.product || '', filters.product) },
            { key: 'response', label: 'R&D Response', value: filters.response, options: RESPONSE_BUCKETS.filter((b) => bucketCount(b.value) > 0 || b.value === filters.response).map((b) => ({ value: b.value, label: `${b.label} (${bucketCount(b.value)})` })) },
            { key: 'assignee', label: 'R&D person', value: filters.assignee, options: optionsOf(others('assignee'), assigneeOf, filters.assignee, (v, r) => (v === '__team' ? 'Team (no one named)' : r.rnd_request?.assigned_to_id === user?.id ? `${r.rnd_request?.assigned_to || 'You'} (you)` : r.rnd_request?.assigned_to || '—')) },
            { key: 'bdOwner', label: 'BD Owner', value: filters.bdOwner, options: optionsOf(others('bdOwner'), (r) => r.bd_owner || '', filters.bdOwner) },
            { key: 'priority', label: 'Priority', value: filters.priority, options: optionsOf(others('priority'), (r) => priorityLabel(r.priority) || '', filters.priority) },
          ]}
          onChange={(k, v) => {
            if (k === 'mine') setMine(v as '' | 'review' | 'respond')
            else if (k === 'source') setSource(v)
            else setFilters((f) => ({ ...f, [k]: v }))
          }}
          onClear={() => { setMine(''); setSource(''); setFilters(NO_FILTERS) }}
        />
      </div>

      <div data-tour="rnd-req-list-tabs" role="tablist" aria-label="Which requirements" style={{ display: 'flex', gap: 6, flexWrap: 'wrap', marginBottom: 12 }}>
        {LIST_TABS.map((t) => (
          <button key={t.k} type="button" role="tab" aria-selected={tab === t.k} title={t.hint} onClick={() => setTab(t.k)} style={chipBtnStyle(tab === t.k)}>
            {t.label} ({tabCount(t.k)})
          </button>
        ))}
      </div>

      {!vis.preview && <ScopeNote module="rnd" empty={!loading && rows.length === 0} />}
      <div style={{
        borderRadius: 18, background: GLASS.card, backdropFilter: GLASS.blur, WebkitBackdropFilter: GLASS.blur,
        border: `1px solid ${GLASS.border}`, boxShadow: SHADOWS.glass(), overflow: 'auto', maxHeight: 'calc(100vh - 320px)',
      }}>
        <table data-tour="rnd-req-table" style={{ width: '100%', borderCollapse: 'collapse', minWidth: 1280 }}>
          <thead>
            <tr>
              {columns.map((h, hi) => HIDEABLE[h]
                ? <VisTh key={h} vis={vis} table="requirements" k={HIDEABLE[h]} style={thStyle}
                    {...(WRAP_MIN_PX[h] ? { 'data-fit-min': WRAP_MIN_PX[h], 'data-fit-cut': '' } : {})}>{h}</VisTh>
                : <th key={h} style={thStyle}>{h}{hi === 0 && <RowCount count={shownRows.length} />}</th>)}
            </tr>
          </thead>
          <tbody>
            {loading ? (
              <tr><td colSpan={columns.length} style={{ padding: 20, textAlign: 'center', fontSize: 13, color: TEXT.muted }}>Loading…</td></tr>
            ) : shownRows.length === 0 ? (
              <tr><td colSpan={columns.length} style={{ padding: 20, textAlign: 'center', fontSize: 13, color: TEXT.muted }}>
                {filtered.length > 0 ? `Nothing under ${LIST_TABS.find((t) => t.k === tab)?.label} — pick another tab above.` : anyFilter ? 'No requirements match your search and filters — clear the filters (Filter › Clear filters) to see them all.' : 'No requirements to show. Requirements arrive here when the business team sends a Technical Offer Request from CRM; you see the ones your data access covers (see the note above).'}
              </td></tr>
            ) : (
              shownRows.map((r) => {
                const href = recordPath(`/dashboard/rnd/requirements/${r.source}`, r, 'record_id')
                // Left colour strip = where the requirement stands (R&D response state,
                // else the review status): red overdue, green responded, blue on track, grey closed.
                // Urgent requirements are tinted red across the whole row; Standard rows stay plain.
                const urgent = priorityLabel(r.priority) === 'Urgent'
                return (
                  <tr key={`${r.source}-${r.record_id}`} onClick={vis.preview ? undefined : () => router.push(href)} style={{ cursor: 'pointer', background: urgent ? 'rgba(220,38,38,0.06)' : undefined }}>
                    <td style={{ ...cellStyle, fontWeight: 700, color: TEXT.heading, whiteSpace: 'nowrap' }}>
                      {r.rd_number || '—'}
                      {r.needs_my_review && (
                        <span title="Waiting for you to accept it" style={{ marginLeft: 6, fontSize: 10, fontWeight: 700, padding: '2px 6px', borderRadius: 6, background: 'rgba(37,99,235,0.12)', color: '#1d4ed8' }}>
                          Review
                        </span>
                      )}
                      {r.new_revision && (
                        <span data-tour="rnd-req-new-revision-pill" title="BD sent a new revision (changed requirement) — open it to see what changed" style={{ marginLeft: 6, fontSize: 10, fontWeight: 700, padding: '2px 6px', borderRadius: 6, background: 'rgba(234,88,12,0.12)', color: '#c2410c' }}>
                          New revision
                        </span>
                      )}
                      {r.waiting_on_bd && (
                        <span data-tour="rnd-req-with-bd-pill" title="R&D asked BD for details — R&D's due date is paused until BD replies" style={{ marginLeft: 6, fontSize: 10, fontWeight: 700, padding: '2px 6px', borderRadius: 6, background: 'rgba(124,58,237,0.12)', color: '#6d28d9' }}>
                          With BD
                        </span>
                      )}
                    </td>
                    <VisTd vis={vis} table="requirements" k="revision" style={{ ...cellStyle, whiteSpace: 'nowrap' }}>
                      {r.revision_code ? `R${r.revision_code.split('-R').pop()}` : '—'}
                    </VisTd>
                    <td style={{ ...cellStyle, whiteSpace: 'nowrap' }}>{r.status ? SHORT_STATUS[r.status] || REVISION_STATUS_LABEL[r.status] : '—'}</td>
                    <VisTd vis={vis} table="requirements" k="source" style={{ ...cellStyle, whiteSpace: 'nowrap' }}>
                      <span style={{ fontSize: 11, fontWeight: 600, color: TEXT.muted }}>{r.source === 'inquiry' ? 'Inquiry' : 'Tender'}</span><br />
                      {canOpenCrm
                        ? <RecordLink href={safeHref('/dashboard/crm/inquiries', r, 'record_id', { type: r.source })} style={{ color: TEXT.body, fontWeight: 400 }} title={`Open the ${r.source} in CRM`}>{r.universal_id}</RecordLink>
                        : r.universal_id}
                    </VisTd>
                    <VisTd vis={vis} table="requirements" k="customer" style={{ ...cellStyle, whiteSpace: 'normal' }} data-fit-clamp="" title={r.org_name || undefined}><div>{r.org_name || '—'}</div></VisTd>
                    <VisTd vis={vis} table="requirements" k="product" style={{ ...cellStyle, whiteSpace: 'normal' }} data-fit-clamp=""
                      title={[r.product, r.category].filter(Boolean).join(' — ') || undefined}>
                      <div>{r.product || '—'}</div>
                      {r.category && <div style={{ fontSize: 11.5, color: TEXT.muted }}>{r.category}</div>}
                    </VisTd>
                    <VisTd vis={vis} table="requirements" k="rnd_response" style={{ ...cellStyle, whiteSpace: 'nowrap' }}>
                      {r.rnd_request ? (
                        <>
                          {(() => { const st = shortResponse(r.rnd_request, !!r.waiting_on_bd); return <div style={{ fontWeight: 600, color: st.color }}>{st.text}</div> })()}
                          <div style={{ fontSize: 11.5, color: TEXT.muted, marginTop: 2 }}>
                            {r.rnd_request.assigned_to_id == null ? 'Team' : (
                              <RecordLink href={userPath(r.rnd_request, 'assigned_to_id')} style={{ color: TEXT.muted, fontWeight: 400 }} title="Open the user">
                                {r.rnd_request.assigned_to_id === user?.id ? 'You' : (r.rnd_request.assigned_to || '').split(' ')[0]}
                              </RecordLink>
                            )} · {r.waiting_on_bd || r.rnd_request.waiting_on === 'bd' ? 'due paused' : shortDate(r.rnd_request.due_date)}
                          </div>
                        </>
                      ) : <span style={{ fontSize: 12, color: TEXT.muted }}>Not assigned</span>}
                    </VisTd>
                    <VisTd vis={vis} table="requirements" k="bd_owner" style={{ ...cellStyle, whiteSpace: 'nowrap' }}>{r.bd_owner || '—'}</VisTd>
                    <VisTd vis={vis} table="requirements" k="last_received" style={{ ...cellStyle, whiteSpace: 'nowrap' }}>
                      {formatDateTime(r.last_received_at || r.last_sent_at)}
                      {r.last_sent_by && <div style={{ fontSize: 11.5, color: TEXT.muted }}>by {r.last_sent_by}</div>}
                    </VisTd>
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
