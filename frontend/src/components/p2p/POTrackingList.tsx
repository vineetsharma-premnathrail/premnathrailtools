'use client'

// All POs (Procurement > Purchase Orders, 2026-11-27) — "which POs are approved, rejected, returned, in
// approval, received (GRN done), with the vendor, late, closed?" One row per purchase order (a split
// requisition has several), each with its own vendor, status, delivery date, progress and value, plus one
// row for every vendor the buyer sent to Accounts that has no PO yet (status "Awaiting PO").
// Filtering, sorting and paging run on the server (GET /p2p/po-reports/tracking), so the counts and
// totals are real. A PO row opens a side detail: Items · Receipts · Approval · Documents · Timeline (and
// Accounts, for a PO made from Send to Accounts); an awaiting row opens its Sent to Accounts entry.
import { useCallback, useEffect, useRef, useState } from 'react'
import { useRouter } from 'next/navigation'
import { poReportsApi, purchaseOrdersApi } from '@/lib/api'
import { TEXT } from '@/lib/theme'
import { formatDate } from '@/lib/format'
import { extractErrorMessages } from '@/lib/validation'
import ScopeNote from '@/components/shared/ScopeNote'
import { inputStyle, pageBtnStyle, secondaryBtnStyle, smallSecondaryBtnStyle, RowCount, Pill, StatChip } from '@/components/shared/ui'
import FilterMenu from '@/components/shared/FilterMenu'
import DateField from '@/components/erp/DateField'
import OrderProjectPicker, { OrderProjectValue } from '@/components/sales/ProjectUnitPicker'
import POTrackingDetail from '@/components/p2p/POTrackingDetail'
import { safePath } from '@/components/p2p/RecordLink'
import PoNo, { poLabel } from '@/components/p2p/PoNo'
import { useRecordId } from '@/lib/recordRef'
import { BILL_HEX, BILL_HINT, BILL_LABEL, BillStatus, DueChip, PO_CARD, PO_TD, PO_TH, STAGE_HEX, STAGE_LABEL, STAGE_ORDER, StatusCell, TrackRow, clip, clip2, money } from '@/components/p2p/POTrackingShared'

type Data = {
  rows: TrackRow[]; total: number; skip: number; limit: number; counts: Record<string, number>; all: number
  overdue: number; due_soon: number; open_value: number | null; due_soon_days: number
}
type SortKey = 'code' | 'urgency' | 'due' | 'date' | 'vendor' | 'stage' | 'value' | 'progress'

const PAGE = 50
const SORT_OPTIONS: { value: SortKey; label: string }[] = [
  { value: 'code', label: 'PO number (A → Z)' }, { value: 'urgency', label: 'Most urgent first' }, { value: 'due', label: 'Delivery date' },
  { value: 'date', label: 'PO date' }, { value: 'vendor', label: 'Vendor' }, { value: 'stage', label: 'Status' },
  { value: 'value', label: 'PO value' }, { value: 'progress', label: 'Delivered %' },
]
const COLUMNS: { label: string; sort?: SortKey; compactHide?: boolean; cut?: boolean }[] = [
  { label: 'PO', sort: 'code' }, { label: 'PO date', sort: 'date' }, { label: 'Status', sort: 'stage' }, { label: 'Vendor', sort: 'vendor', cut: true }, { label: 'Requisition' },
  { label: 'Charged to', compactHide: true, cut: true }, { label: 'Purchaser', compactHide: true, cut: true }, { label: 'Delivery', sort: 'due' }, { label: 'Delivered', sort: 'progress' }, { label: 'Billed' },
  { label: 'Value', sort: 'value', compactHide: true }, { label: 'Last activity', compactHide: true },
]

const th: React.CSSProperties = PO_TH
const td: React.CSSProperties = { ...PO_TD, verticalAlign: 'middle' }

function useNarrow(limit = 1180) {
  const [narrow, setNarrow] = useState(false)
  useEffect(() => {
    const on = () => setNarrow(window.innerWidth < limit)
    on()
    window.addEventListener('resize', on)
    return () => window.removeEventListener('resize', on)
  }, [limit])
  return narrow
}

/** A stable key for a row: a PO by its id, an awaiting vendor by its Sent to Accounts entry. */
const rowKey = (r: TrackRow) => (r.po_id != null ? `po-${r.po_id}` : `handoff-${r.handoff_id}`)
/** Stages that always get a count chip; the others (draft, short-closed, cancelled) only show when they have rows. */

function Progress({ row }: { row: TrackRow }) {
  if (row.kind === 'awaiting_po' || ['draft', 'buyer_terms', 'reupload', 'in_approval', 'cancelled', 'rejected', 'returned'].includes(row.stage)) return <span style={{ color: TEXT.muted }}>—</span>
  const pct = Math.max(0, Math.min(100, row.received_pct))
  const hex = row.stage === 'short_closed' ? '#7c3aed' : pct >= 100 ? '#16a34a' : '#d97706'
  const text = row.ordered_qty != null && row.delivered_qty != null
    ? `${+row.delivered_qty.toFixed(3)} / ${+row.ordered_qty.toFixed(3)} ${row.unit || ''}`
    : `${row.lines_complete} of ${row.lines} lines`
  return (
    <div style={{ display: 'flex', alignItems: 'center', gap: 8, whiteSpace: 'nowrap' }}>
      <div style={{ width: 48, height: 6, flex: 'none', borderRadius: 9999, background: 'rgba(0,0,0,.07)', overflow: 'hidden' }}>
        <div style={{ width: `${pct}%`, height: '100%', background: hex }} />
      </div>
      <span style={{ fontSize: 11.5, color: TEXT.muted }}>{Math.round(pct)}% · {text}</span>
    </div>
  )
}

export default function POTrackingList({ lead }: { lead?: React.ReactNode }) {
  const narrow = useNarrow()
  const router = useRouter()
  const [data, setData] = useState<Data | null>(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')
  const [filtersError, setFiltersError] = useState('')
  const [vendors, setVendors] = useState<{ id: number; name: string }[]>([])
  const [buyers, setBuyers] = useState<{ id: number; name: string }[]>([])

  // The "bucket" of the old PO Tracking link / bell (?bucket=overdue | due_soon | <stage>) pre-sets a chip.
  const bucket = typeof window === 'undefined' ? null : new URLSearchParams(window.location.search).get('bucket')
  const [stage, setStage] = useState(bucket && (STAGE_ORDER as readonly string[]).includes(bucket) ? bucket : '')
  const [overdueOnly, setOverdueOnly] = useState(bucket === 'overdue')
  const [dueSoonOnly, setDueSoonOnly] = useState(bucket === 'due_soon')
  const [search, setSearch] = useState('')
  const [query, setQuery] = useState('')
  const [vendorId, setVendorId] = useState('')
  const [buyerId, setBuyerId] = useState('')
  const [billStatus, setBillStatus] = useState('')
  const [dateFrom, setDateFrom] = useState('')
  const [dateTo, setDateTo] = useState('')
  const [opFilter, setOpFilter] = useState<OrderProjectValue | null>(null)
  // Default order is PO number A → Z (the app standard); "Most urgent first" is one pick away.
  const [sort, setSort] = useState<SortKey>('code')
  const [desc, setDesc] = useState(false)
  const [skip, setSkip] = useState(0)
  const [selected, setSelected] = useState<TrackRow | null>(null)
  // A PO number clicked elsewhere (?po=<signed ref>, owner 2026-12-02) opens that PO here.
  const linkParam = typeof window === 'undefined' ? null : new URLSearchParams(window.location.search).get('po')
  const { id: linkedPoId } = useRecordId(linkParam || null)
  const linkHandled = useRef(false)
  const linkSearched = useRef(false)
  const reqId = useRef(0)

  const loadFilters = useCallback(() => {
    setFiltersError('')
    poReportsApi.trackingFilters().then((o) => { setVendors(o.vendors); setBuyers(o.buyers) })
      .catch((err) => setFiltersError(extractErrorMessages(err, 'Could not load the vendor and purchaser lists.').join(' ')))
  }, [])
  useEffect(() => { loadFilters() }, [loadFilters])


  useEffect(() => {
    const t = setTimeout(() => { setQuery(search.trim()); setSkip(0) }, 300)
    return () => clearTimeout(t)
  }, [search])

  // Pick the linked PO once its row is in the list; if it is on another page, search for its number first.
  useEffect(() => {
    if (!linkedPoId || linkHandled.current || !data) return
    const hit = data.rows.find((r) => r.po_id === linkedPoId)
    if (hit) { linkHandled.current = true; Promise.resolve().then(() => setSelected(hit)); return }
    if (linkSearched.current) return
    linkSearched.current = true
    purchaseOrdersApi.get(linkedPoId).then((po: { po_number?: string }) => { if (po?.po_number) setSearch(po.po_number) }).catch(() => {})
  }, [linkedPoId, data])

  const load = useCallback(() => {
    const id = ++reqId.current
    setLoading(true)
    poReportsApi.tracking({
      stage: stage || undefined, search: query || undefined, vendor_id: vendorId || undefined, buyer_id: buyerId || undefined, bill_status: billStatus || undefined,
      overdue_only: overdueOnly || undefined, due_soon_only: dueSoonOnly || undefined, date_from: dateFrom || undefined, date_to: dateTo || undefined,
      ...(opFilter ? (opFilter.elementId ? { order_project_element_id: opFilter.elementId } : { order_project_id: opFilter.projectId }) : {}),
      sort, desc, skip, limit: PAGE,
    })
      .then((d: Data) => {
        if (id !== reqId.current) return
        setData(d); setError('')
        // Keep the open PO's row fresh (its status may have changed after an Accounts action).
        setSelected((prev) => (prev ? d.rows.find((r) => rowKey(r) === rowKey(prev)) ?? prev : prev))
      })
      .catch((err) => { if (id === reqId.current) setError(extractErrorMessages(err, 'Could not load the purchase orders.').join(' ')) })
      .finally(() => { if (id === reqId.current) setLoading(false) })
  }, [stage, query, vendorId, buyerId, billStatus, overdueOnly, dueSoonOnly, dateFrom, dateTo, opFilter, sort, desc, skip])

  useEffect(() => { Promise.resolve().then(load) }, [load])

  const filtered = !!(stage || query || vendorId || buyerId || billStatus || overdueOnly || dueSoonOnly || dateFrom || dateTo || opFilter)
  const activeFilterCount = [stage, vendorId, buyerId, billStatus, overdueOnly || dueSoonOnly, dateFrom, dateTo, opFilter].filter(Boolean).length
  const reset = () => {
    setStage(''); setSearch(''); setQuery(''); setVendorId(''); setBuyerId(''); setBillStatus(''); setOverdueOnly(false); setDueSoonOnly(false)
    setDateFrom(''); setDateTo(''); setOpFilter(null); setSort('code'); setDesc(false); setSkip(0)
  }
  // Count chips = quick filters on the same states the Filters popup sets (Status, Delivery); clicking the active one clears it.
  const chipOverdue = overdueOnly && !stage
  const chipDueSoon = dueSoonOnly && !stage
  const chipAll = !stage && !overdueOnly && !dueSoonOnly
  const pickChip = (c: 'all' | 'overdue' | 'due_soon') => {
    setStage('')
    setOverdueOnly(c === 'overdue' && !chipOverdue)
    setDueSoonOnly(c === 'due_soon' && !chipDueSoon)
    setSkip(0)
  }
  const stageChipActive = (s: string) => stage === s && !overdueOnly && !dueSoonOnly
  const pickStageChip = (s: string) => {
    setStage(stageChipActive(s) ? '' : s)
    setOverdueOnly(false); setDueSoonOnly(false)
    setSkip(0)
  }
  const sortBy = (key: SortKey) => { if (sort === key) setDesc(!desc); else { setSort(key); setDesc(false) } setSkip(0) }

  const rows = data?.rows ?? []
  const split = !!selected && selected.kind === 'po' && !narrow
  const columns = COLUMNS.filter((c) => !(split && c.compactHide))
  const counts = data?.counts ?? {}
  const stageLabel = (s: string) => STAGE_LABEL[s] || s.charAt(0).toUpperCase() + s.slice(1).replace(/_/g, ' ')
  const to = Math.min((data?.skip ?? 0) + rows.length, data?.total ?? 0)
  const open = (r: TrackRow) => {
    if (r.kind !== 'awaiting_po') { setSelected(r); return }
    // A vendor sent to Accounts with no PO yet: its Sent to Accounts entry (signed ref in the URL).
    const href = safePath('/dashboard/p2p/purchase-orders/sent', r, 'handoff_id')
    if (href) router.push(href)
    else setError('This entry could not be opened because its link is missing. Reload the page; if it keeps happening, tell an admin.')
  }

  return (
    <div>
      {filtersError && (
        <div role="alert" style={{ padding: '10px 14px', marginBottom: 16, borderRadius: 10, background: 'rgba(220,38,38,0.08)', border: '1px solid rgba(220,38,38,0.2)', color: '#b91c1c', fontSize: 13, display: 'flex', gap: 12, alignItems: 'center', justifyContent: 'space-between' }}>
          <span>{filtersError} The Vendor and Purchaser filters are empty until it loads.</span>
          <button type="button" onClick={loadFilters} style={smallSecondaryBtnStyle}>Try again</button>
        </div>
      )}
      {error && (
        <div role="alert" style={{ padding: '10px 14px', marginBottom: 16, borderRadius: 10, background: 'rgba(220,38,38,0.08)', border: '1px solid rgba(220,38,38,0.2)', color: '#b91c1c', fontSize: 13, display: 'flex', gap: 12, alignItems: 'center', justifyContent: 'space-between' }}>
          <span>{error}</span>
          <button type="button" onClick={load} style={smallSecondaryBtnStyle}>Try again</button>
        </div>
      )}

      {/* Counters follow the active filters. */}
      {/* Chips, search and Filter on one row (owner, 2026-12-02); wraps only on a narrow screen. */}
      <div style={{ display: 'flex', alignItems: 'center', gap: 10, marginBottom: 16, flexWrap: 'wrap' }}>
      <div data-tour="p2p-pot-stats" style={{ display: 'flex', flexWrap: 'wrap', gap: 8, alignItems: 'center' }}>
        <StatChip label="All" value={data?.all ?? 0} color="#3b82f6" onClick={() => pickChip('all')} active={chipAll} />
        {/* Only All and Awaiting PO (owner, 2026-12-01); every other status, Overdue and Due soon are in Filter. */}
        <StatChip label={stageLabel('awaiting_po')} value={counts.awaiting_po ?? 0} color={STAGE_HEX.awaiting_po || '#64748b'} onClick={() => pickStageChip('awaiting_po')} active={stageChipActive('awaiting_po')} />
        {data?.open_value != null && (
          <span style={{ whiteSpace: 'nowrap', fontSize: 13, color: TEXT.secondary, marginLeft: 6 }} title="Value still awaited from vendors: released POs, balance only. Short-closed and closed POs are not counted.">
            Open value <strong style={{ color: TEXT.heading }}>{money(data.open_value)}</strong>
          </span>
        )}
      </div>
        {lead}
        <div style={{ marginLeft: 'auto', display: 'flex', alignItems: 'center', gap: 10, flexWrap: 'wrap', justifyContent: 'flex-end' }}>
          <input id="pot-search" aria-label="Search purchase orders" data-tour="p2p-pot-search" style={{ ...inputStyle, width: 280, maxWidth: '100%' }} placeholder="PO no., vendor, item, requisition..." value={search} onChange={(e) => setSearch(e.target.value)} />
          <FilterMenu
            tourId="p2p-pot-filter-btn"
            fields={[
              { key: 'stage', label: 'Status', value: stage, allLabel: 'All statuses', options: STAGE_ORDER.map((s) => ({ value: s, label: stageLabel(s) })) },
              { key: 'delivery', label: 'Delivery', value: overdueOnly ? 'overdue' : dueSoonOnly ? 'due_soon' : '', allLabel: 'Any delivery date', options: [{ value: 'overdue', label: 'Overdue' }, { value: 'due_soon', label: `Due in ${data?.due_soon_days ?? 7} days` }] },
              { key: 'vendor', label: 'Vendor', value: vendorId, allLabel: 'All vendors', options: vendors.map((v) => ({ value: String(v.id), label: v.name })) },
              { key: 'buyer', label: 'Purchaser', value: buyerId, allLabel: 'All purchasers', options: buyers.map((b) => ({ value: String(b.id), label: b.name })) },
              { key: 'bill', label: 'Bill status', value: billStatus, allLabel: 'Any bill status', options: (Object.keys(BILL_LABEL) as BillStatus[]).map((s) => ({ value: s, label: BILL_LABEL[s] })) },
              { key: 'sort', label: 'Sort by', value: sort, defaultValue: 'code', allLabel: SORT_OPTIONS[0].label, options: SORT_OPTIONS.slice(1).map((o) => ({ value: o.value, label: o.label })) },
            ]}
            onChange={(key, v) => {
              if (key === 'stage') setStage(v)
              else if (key === 'delivery') { setOverdueOnly(v === 'overdue'); setDueSoonOnly(v === 'due_soon') }
              else if (key === 'vendor') setVendorId(v)
              else if (key === 'buyer') setBuyerId(v)
              else if (key === 'bill') setBillStatus(v)
              else { setSort(v as SortKey); setDesc(false) }
              setSkip(0)
            }}
            onClear={reset}
            extraActive={(opFilter ? 1 : 0) + (dateFrom ? 1 : 0) + (dateTo ? 1 : 0)}
          >
            {/* PO date range inside Filter (owner, 2026-12-02). */}
            <div style={{ display: 'flex', gap: 8 }}>
              <div role="group" aria-label="PO date from" data-tour="p2p-pot-date-from" style={{ flex: 1, display: 'flex', flexDirection: 'column', gap: 4, fontSize: 12, fontWeight: 600, color: '#57534e' }}>
                PO from
                <DateField value={dateFrom} onChange={(v) => { setDateFrom(v); setSkip(0) }} placeholder="PO from" />
              </div>
              <div role="group" aria-label="PO date to" style={{ flex: 1, display: 'flex', flexDirection: 'column', gap: 4, fontSize: 12, fontWeight: 600, color: '#57534e' }}>
                PO to
                <DateField value={dateTo} onChange={(v) => { setDateTo(v); setSkip(0) }} placeholder="PO to" />
              </div>
            </div>
            <div role="group" aria-label="Filter by project" style={{ display: 'flex', flexDirection: 'column', gap: 4, fontSize: 12, fontWeight: 600, color: '#57534e' }}>
              Project
              <OrderProjectPicker value={opFilter} onChange={(v) => { setOpFilter(v); setSkip(0) }} requireElement={false} placeholder="All projects" />
            </div>
          </FilterMenu>
          {activeFilterCount > 0 && <button type="button" onClick={reset} style={secondaryBtnStyle} data-tour="p2p-pot-clear-btn">Clear</button>}
        </div>
      </div>

      <div className="ui-cols" style={{ display: 'grid', gridTemplateColumns: split ? 'minmax(0, 1fr) minmax(400px, 460px)' : 'minmax(0, 1fr)', gap: 16, alignItems: 'start' }}>
        <div>
          {!loading && <ScopeNote module="p2p" empty={rows.length === 0} />}
          <div data-tour="p2p-pot-table" style={{ ...PO_CARD, overflow: 'auto' }}>
            {/* Opening / closing a PO hides / shows 4 columns: a new table element each way, so the column widths
                TableFit measured for the other column count are never reused (7 columns squeezed into 11 widths). */}
            <table key={split ? 'split' : 'full'} style={{ width: '100%', borderCollapse: 'collapse' }}>
              <thead>
                <tr>
                  {columns.map((c, i) => (
                    <th key={c.label} data-fit-min={60} data-fit-cut={c.cut ? '' : undefined} style={{ ...th, textAlign: c.label === 'Value' ? 'right' : 'left' }} aria-sort={c.sort && sort === c.sort ? (desc ? 'descending' : 'ascending') : undefined}>
                      {c.sort
                        ? <button type="button" onClick={() => sortBy(c.sort as SortKey)} title={c.label === 'Delivery' ? 'Sort by Delivery — expected delivery date; the chip shows days left or how late' : `Sort by ${c.label}`}
                            style={{ background: 'none', border: 'none', padding: 0, margin: 0, font: 'inherit', color: 'inherit', textTransform: 'inherit', letterSpacing: 'inherit', cursor: 'pointer', textAlign: 'inherit' }}>
                            {c.label}{sort === c.sort ? (desc ? ' ↓' : ' ↑') : ''}
                          </button>
                        : c.label}
                      {i === 0 && <RowCount count={data?.total ?? rows.length} />}
                    </th>
                  ))}
                </tr>
              </thead>
              <tbody>
                {loading && !data && <tr><td colSpan={columns.length} role="status" style={{ ...td, textAlign: 'center', padding: 28 }}>Loading…</td></tr>}
                {!loading && !error && rows.length === 0 && (
                  <tr><td colSpan={columns.length} style={{ ...td, textAlign: 'center', padding: 28 }}>
                    {filtered ? 'No purchase order matches these filters. ' : 'No purchase orders yet — a vendor appears here once a purchaser sends it to Accounts, and its PO once Accounts upload it. '}
                    {filtered && <button type="button" onClick={reset} style={{ background: 'none', border: 'none', paddingBlock: 0, paddingInline: 0, font: 'inherit', color: '#c2410c', fontWeight: 600, cursor: 'pointer', textDecoration: 'underline' }}>Clear filters</button>}
                  </td></tr>
                )}
                {rows.map((r) => {
                  const awaiting = r.kind === 'awaiting_po'
                  const active = !!selected && rowKey(selected) === rowKey(r)
                  const edge = r.is_overdue ? '#dc2626' : r.is_due_soon ? '#d97706' : 'transparent'
                  return (
                    <tr key={rowKey(r)} onClick={() => open(r)}
                      style={{ borderTop: '1px solid rgba(0,0,0,0.05)', cursor: 'pointer', opacity: loading ? 0.6 : 1,
                        background: active ? 'rgba(255,122,69,0.10)' : r.is_overdue ? 'rgba(220,38,38,0.045)' : undefined, boxShadow: `inset 3px 0 0 ${edge}` }}>
                      <td style={{ ...td, whiteSpace: 'nowrap', fontWeight: 700, color: TEXT.heading }}>
                        <button type="button" aria-label={awaiting ? `Open the Sent to Accounts entry of ${r.vendor_name || 'this vendor'}${r.rfq_number ? ` (${r.rfq_number})` : ''}` : `Open purchase order ${poLabel(r.po_number, r.tally_po_number)}`} aria-pressed={awaiting ? undefined : active} onClick={(e) => { e.stopPropagation(); open(r) }}
                          style={{ background: 'none', border: 'none', margin: 0, paddingBlock: 0, paddingInline: 0, font: 'inherit', color: awaiting ? TEXT.muted : 'inherit', cursor: 'pointer', textAlign: 'left' }}>{awaiting ? '—' : <PoNo po={r.po_number} tally={r.tally_po_number} stacked />}</button>
                        {r.amendment_no > 0 && <span style={{ marginLeft: 6 }}><Pill label={`Rev ${r.amendment_no}`} hex="#78716c" title={`Amended ${r.amendment_no} time(s) after release`} /></span>}
                        {r.rfq_number && <div style={{ fontSize: 11.5, fontWeight: 500, color: TEXT.muted }}>RFQ {r.rfq_number}</div>}
                      </td>
                      <td style={{ ...td, whiteSpace: 'nowrap' }} title={awaiting ? 'Date the purchaser sent this vendor to Accounts' : undefined}>{r.po_date ? formatDate(r.po_date) : '—'}</td>
                      <td style={{ ...td, whiteSpace: 'nowrap' }}><StatusCell row={r} /></td>
                      <td style={{ ...td, whiteSpace: 'nowrap' }} title={r.vendor_name || undefined}>
                        {/* Plain text in the list: the vendor and the requisition open from inside the PO (owner, 2026-12-02). */}
                        {clip(r.vendor_name)}
                      </td>
                      <td style={{ ...td, whiteSpace: 'nowrap' }}>
                        {r.p2p_number || '—'}
                      </td>
                      {!split && (
                        <td data-fit-clamp style={td}>
                          <div title={[r.purpose_label, r.charged_to].filter(Boolean).join(' · ') || undefined} style={{ overflow: 'hidden', textOverflow: 'ellipsis' }}>{clip2([r.purpose_label, r.charged_to].filter(Boolean).join(' · '))}</div>
                        </td>
                      )}
                      {!split && <td style={{ ...td, whiteSpace: 'nowrap' }} title={r.buyer_name || undefined}>{clip(r.buyer_name)}</td>}
                      <td style={{ ...td, whiteSpace: 'nowrap' }}>
                        {awaiting ? '—' : <>{r.expected_delivery ? formatDate(r.expected_delivery) : 'Not set'} <DueChip row={r} /></>}
                      </td>
                      <td style={{ ...td, whiteSpace: 'nowrap' }}><Progress row={r} /></td>
                      <td style={{ ...td, whiteSpace: 'nowrap' }}>
                        {!awaiting && r.bill_status && BILL_LABEL[r.bill_status]
                          ? <Pill label={BILL_LABEL[r.bill_status]} hex={BILL_HEX[r.bill_status]} title={BILL_HINT[r.bill_status]} />
                          : <span style={{ color: TEXT.muted }}>—</span>}
                      </td>
                      {!split && (
                        <td style={{ ...td, whiteSpace: 'nowrap', textAlign: 'right', fontVariantNumeric: 'tabular-nums' }}
                          title={(r.open_value ?? 0) > 0 ? `${money(r.open_value)} still open` : undefined}>
                          {r.total_value != null ? money(r.total_value) : '—'}
                        </td>
                      )}
                      {!split && <td style={{ ...td, whiteSpace: 'nowrap', fontSize: 12.5 }}>{r.last_activity ? formatDate(r.last_activity) : '—'}</td>}
                    </tr>
                  )
                })}
              </tbody>
            </table>
          </div>

          <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', gap: 12, flexWrap: 'wrap', marginTop: 10, fontSize: 12.5, color: TEXT.muted }}>
            <span aria-live="polite">{data && data.total > 0 ? `Showing ${data.skip + 1}–${to} of ${data.total} purchase orders` : ''}</span>
            <span style={{ display: 'flex', gap: 8 }}>
              <button type="button" style={pageBtnStyle(skip === 0)} disabled={skip === 0} onClick={() => setSkip(Math.max(0, skip - PAGE))}>← Previous</button>
              <button type="button" style={pageBtnStyle(!data || to >= data.total)} disabled={!data || to >= data.total} onClick={() => setSkip(skip + PAGE)}>Next →</button>
            </span>
          </div>
        </div>

        {selected && selected.kind === 'po' && (
          <POTrackingDetail key={rowKey(selected)} row={selected} narrow={narrow} onClose={() => setSelected(null)} onChanged={load} />
        )}
      </div>
    </div>
  )
}
