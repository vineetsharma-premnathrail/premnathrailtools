'use client'

import { Fragment, useEffect, useState } from 'react'
import FilterMenu from '@/components/shared/FilterMenu'
import { PO_TD, PO_TH } from '@/components/p2p/POTrackingShared'
import { useRouter } from 'next/navigation'
import { useRequireApp } from '@/hooks/useAuth'
import { useCan } from '@/lib/permissions'
import { p2pApi, rfqApi } from '@/lib/api'
import { P2PRequest, RFQ } from '@/types'
import { TEXT, GLASS, SHADOWS, BRAND, BORDER } from '@/lib/theme'
import P2PNav from '@/components/p2p/P2PNav'
import ScopeNote from '@/components/shared/ScopeNote'
import MessageDialog from '@/components/erp/MessageDialog'
import { extractErrorMessages } from '@/lib/validation'
import { formatDate } from '@/lib/format'
import { recordHref, recordPath } from '@/lib/recordRef'
import { RowCount, Pill, smallSecondaryBtnStyle, inputStyle, secondaryBtnStyle, StatChip } from '@/components/shared/ui'

const sectionStyle: React.CSSProperties = {
  borderRadius: 18, background: GLASS.card, backdropFilter: GLASS.blur, WebkitBackdropFilter: GLASS.blur,
  border: `1px solid ${GLASS.border}`, boxShadow: SHADOWS.glass(), overflow: 'hidden', marginBottom: 20,
}
const sectionScrollStyle: React.CSSProperties = { overflow: 'auto' }
const thStyle: React.CSSProperties = PO_TH
const tdStyle: React.CSSProperties = PO_TD

const RFQ_STATUS_LABELS: Record<string, string> = { draft: 'Draft', locked: 'Closed - vendor chosen' }

/** Where an RFQ stands, in plain words: has a PO been made from it yet? */
function rfqStage(r: RFQ): { label: string; hex: string } {
  if (r.status === 'draft') return { label: 'Draft - not sent', hex: '#ca8a04' }
  const byStage: Record<string, { label: string; hex: string }> = {
    selection: { label: 'Choosing vendor - no PO yet', hex: '#d97706' },
    sent_to_accounts: { label: 'With Accounts - PO being made', hex: '#2563eb' },
    po_uploaded: { label: 'PO made', hex: '#16a34a' },
    released: { label: 'PO made - sent to store', hex: '#16a34a' },
    closed: { label: 'Closed', hex: '#64748b' },
  }
  if (r.stage && byStage[r.stage]) return byStage[r.stage]
  if (r.stage) return { label: r.stage_label || r.stage, hex: '#64748b' }
  return (r.awarded_line_count ?? 0) > 0 ? { label: 'Vendor chosen', hex: '#16a34a' } : { label: 'Sent to vendors - no PO yet', hex: '#d97706' }
}

export default function P2PRfqPage() {
  const { isAuthorized, isLoading, user } = useRequireApp('p2p')
  const router = useRouter()
  const { can, canFeature } = useCan()
  // Starting an RFQ: 'Create' on Procurement › R.F.Q (the tick alone decides, 2026-11-14).
  const canStartRfq = can('p2p', 'rfq', 'create')
  // The "waiting for an RFQ" list comes from My Lines — only loaded when that tab is held.
  const holdsMyLines = can('p2p', 'purchase_requisitions', 'view') && canFeature('p2p', 'purchase_requisitions', 'my_lines', 'view')

  const [prs, setPrs] = useState<P2PRequest[]>([])
  const [rfqs, setRfqs] = useState<RFQ[]>([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | string[]>('')
  const [search, setSearch] = useState('')
  const [filters, setFilters] = useState({ status: 'all', vendors: 'all' })
  // RFQ rows open in place to show their lines (owner, 2026-12-02), like a requisition row.
  const [openId, setOpenId] = useState<number | null>(null)

  const load = async () => {
    setLoading(true)
    setError('')
    try {
      // A requisition waits for an RFQ while it has lines this person buys that are on no RFQ yet
      // (several buyers each raise their own RFQ on one requisition).
      const [lineData, rfqData] = await Promise.all([
        holdsMyLines ? p2pApi.myLines({ state: 'to_quote', limit: 500 }) : Promise.resolve({ rows: [] as { p2p_request_id: number }[] }),
        rfqApi.list({ limit: 1000 }),
      ])
      const readyIds = new Set(lineData.rows.map((r) => r.p2p_request_id))
      const prData: P2PRequest[] = readyIds.size ? await p2pApi.list({ limit: 1000 }) : []
      setPrs(prData.filter((pr) => readyIds.has(pr.id)))
      setRfqs(rfqData)
    } catch (err: any) {
      setError(extractErrorMessages(err, 'Failed to load RFQ data.'))
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    if (isAuthorized) load()
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [isAuthorized])

  if (isLoading || !isAuthorized) return null

  // Requisitions with at least one of this person's lines sent to procurement and on no RFQ yet
  // (My Lines "to quote"); lines still waiting for the stock check don't block the others.
  const prsAwaitingRfq = prs
  const startRfq = (pr: P2PRequest) => router.push(recordHref('/dashboard/p2p/rfq/new', pr, 'id', undefined, 'pr_id'))

  const q = search.trim().toLowerCase()
  const has = (...v: (string | null | undefined)[]) => v.some((x) => (x || '').toLowerCase().includes(q))
  // Requisitions waiting for quotations sit in the same table as "RFQ pending"; one click starts the RFQ.
  const shownPending = prsAwaitingRfq.filter((pr) =>
    (!q || has(pr.p2p_number, pr.project_label, pr.category_label, pr.category_code))
    && (filters.status === 'all' || filters.status === 'pending') && filters.vendors === 'all')
  const shownRfqs = rfqs.filter((r) =>
    (!q || has(r.rfq_number, r.p2p_number))
    && (filters.status === 'all' || filters.status === 'sent' || r.status === filters.status)
    && (filters.vendors === 'all' || (filters.vendors === 'single' ? !!r.is_single_quotation : !r.is_single_quotation)))
  // Count chips stay totals (they follow the search, not the chips/filters) and set the same two filters as the popup.
  const chipPending = prsAwaitingRfq.filter((pr) => !q || has(pr.p2p_number, pr.project_label, pr.category_label, pr.category_code))
  const chipRfqs = rfqs.filter((r) => !q || has(r.rfq_number, r.p2p_number))
  const toggleStatus = (v: string) => setFilters((f) => ({ ...f, status: f.status === v ? 'all' : v }))
  const toggleSingle = () => setFilters((f) => ({ ...f, vendors: f.vendors === 'single' ? 'all' : 'single' }))
  const activeFilterCount = [filters.status, filters.vendors].filter((v) => v !== 'all').length
  const clearFilters = () => setFilters({ status: 'all', vendors: 'all' })

  return (
    <div>
      <P2PNav />
      <h1 style={{ fontSize: 24, fontWeight: 700, color: TEXT.heading, margin: 0 }}>Quotation requests (RFQ)</h1>
      <div data-tour="rfq-stats" style={{ display: 'flex', flexWrap: 'wrap', gap: 8, marginTop: 10, marginBottom: 14 }}>
        <StatChip label="RFQ pending" value={chipPending.length} color="#dc2626" onClick={() => toggleStatus('pending')} active={filters.status === 'pending'} />
        <StatChip label="RFQs" value={chipRfqs.length} color="#3b82f6" onClick={() => toggleStatus('sent')} active={filters.status === 'sent'} />
        <StatChip label="Single vendor" value={chipRfqs.filter((r) => r.is_single_quotation).length} color="#ea580c" onClick={toggleSingle} active={filters.vendors === 'single'} />
        <StatChip label="Draft" value={chipRfqs.filter((r) => r.status === 'draft').length} color="#ca8a04" onClick={() => toggleStatus('draft')} active={filters.status === 'draft'} />
        <StatChip label="Closed" value={chipRfqs.filter((r) => r.status === 'locked').length} color="#16a34a" onClick={() => toggleStatus('locked')} active={filters.status === 'locked'} />
      </div>

      <MessageDialog open={!!error} variant="error" title="Cannot Load RFQ Data" message={error} onClose={() => setError('')} actionLabel="Reload" onAction={() => window.location.reload()} />

      <div style={{ display: 'flex', alignItems: 'center', gap: 10, marginBottom: 16, flexWrap: 'wrap' }}>
        <div style={{ marginLeft: 'auto', display: 'flex', alignItems: 'center', gap: 10, flexWrap: 'wrap', justifyContent: 'flex-end' }}>
          <input value={search} onChange={(e) => setSearch(e.target.value)} placeholder="RFQ#, PR#, project..." aria-label="Search quotation requests" data-tour="rfq-search"
            style={{ ...inputStyle, width: 280, maxWidth: '100%' }} />
          <FilterMenu
            tourId="rfq-filter-btn"
            fields={[
              { key: 'status', label: 'RFQ status (requests sent)', value: filters.status, defaultValue: 'all', allLabel: 'All statuses', options: [
                { value: 'pending', label: 'RFQ pending' }, { value: 'sent', label: 'RFQs sent (all)' },
                ...Object.entries(RFQ_STATUS_LABELS).map(([v, l]) => ({ value: v, label: l })),
              ] },
              { key: 'vendors', label: 'Vendors (requests sent)', value: filters.vendors, defaultValue: 'all', allLabel: 'One vendor or several', options: [{ value: 'single', label: 'One vendor only' }, { value: 'multi', label: 'Several vendors' }] },
            ]}
            onChange={(key, v) => setFilters((f) => ({ ...f, [key]: v }))}
            onClear={clearFilters}
          />
          {activeFilterCount > 0 && <button type="button" onClick={clearFilters} style={secondaryBtnStyle} data-tour="rfq-clear-btn">Clear</button>}
        </div>
      </div>

      <div style={{ display: 'flex', flexDirection: 'column' }}>
      {!loading && <ScopeNote module="p2p" empty={prs.length + rfqs.length === 0} />}
      <div data-tour="rfq-list-table" style={sectionStyle}>
       <div style={sectionScrollStyle}>
        <table style={{ width: '100%', borderCollapse: 'collapse' }}>
          <thead>
            <tr style={{ background: `${BRAND.primary}0d` }}>
              {/* PR first, then RFQ, where it stands (PO made or not), buyer, vendor (owner, 2026-12-02). */}
              {['PR No.', 'RFQ No.', 'Status', 'Purchaser', 'Vendor', 'Created On', ''].map((h, i) => <th key={h || 'action'} data-fit-min={60} style={thStyle}>{h}{i === 0 && <RowCount count={shownPending.length + shownRfqs.length} />}</th>)}
            </tr>
          </thead>
          <tbody>
            {loading && <tr><td colSpan={7} style={{ padding: 24, textAlign: 'center', color: TEXT.muted, fontSize: 13 }}>Loading…</td></tr>}
            {!loading && rfqs.length === 0 && prsAwaitingRfq.length === 0 && (
              <tr><td colSpan={7} style={{ padding: 24, textAlign: 'center', color: TEXT.muted, fontSize: 13 }}>Nothing to quote yet. An approved requisition appears here as &quot;RFQ pending&quot; once every line&apos;s stock decision is made and at least one line is sent to procurement.</td></tr>
            )}
            {!loading && (rfqs.length > 0 || prsAwaitingRfq.length > 0) && shownRfqs.length === 0 && shownPending.length === 0 && (
              <tr><td colSpan={7} style={{ padding: 24, textAlign: 'center', color: TEXT.muted, fontSize: 13 }}>No quotation request matches the search and filters — change or clear them.</td></tr>
            )}
            {!loading && shownPending.map((pr) => (
              <tr key={`pr-${pr.id}`} onClick={canStartRfq ? () => startRfq(pr) : undefined} style={{ borderTop: `1px solid ${BORDER.light}`, cursor: canStartRfq ? 'pointer' : 'default' }}
                title={canStartRfq ? undefined : "Starting a quotation request needs 'Create' on Procurement › R.F.Q — ask an admin to add it to your role."}>
                <td style={{ ...tdStyle, fontWeight: 600, color: TEXT.heading, whiteSpace: 'nowrap' }}>{pr.p2p_number}</td>
                <td style={{ ...tdStyle, color: TEXT.muted }}>—</td>
                <td style={{ ...tdStyle, whiteSpace: 'nowrap' }}><Pill label="RFQ pending" hex="#dc2626" /></td>
                <td style={{ ...tdStyle, color: TEXT.muted }}>—</td>
                <td style={{ ...tdStyle, color: TEXT.muted }}>—</td>
                <td style={{ ...tdStyle, whiteSpace: 'nowrap' }}>{formatDate(pr.created_at)}</td>
                <td style={{ ...tdStyle, textAlign: 'right' }} onClick={(e) => e.stopPropagation()}>
                  {canStartRfq && <button type="button" onClick={() => startRfq(pr)} style={{ ...smallSecondaryBtnStyle, whiteSpace: 'nowrap' }}>Start RFQ</button>}
                </td>
              </tr>
            ))}
            {shownRfqs.map((rfq) => {
              const open = openId === rfq.id
              const lines = (rfq.items || []).filter((i) => !i.withdrawn_at)
              const st = rfqStage(rfq)
              const vendors = (rfq.awarded_vendors || []).length ? (rfq.awarded_vendors || []).join(', ')
                : rfq.invite_count ? `${rfq.invite_count} asked, none chosen yet` : rfq.is_single_quotation ? 'One vendor only' : '—'
              return (
              <Fragment key={rfq.id}>
              <tr onClick={() => setOpenId(open ? null : rfq.id)} aria-expanded={open} style={{ borderTop: `1px solid ${BORDER.light}`, cursor: 'pointer', background: open ? 'rgba(255,122,69,0.05)' : undefined }}>
                <td style={{ ...tdStyle, fontWeight: 600, color: TEXT.heading, whiteSpace: 'nowrap' }}><span aria-hidden="true" style={{ display: 'inline-block', width: 14, color: TEXT.muted }}>{open ? '▾' : '▸'}</span>{rfq.p2p_number || '—'}</td>
                <td style={{ ...tdStyle, whiteSpace: 'nowrap' }}>{rfq.rfq_number}</td>
                <td style={{ ...tdStyle, whiteSpace: 'nowrap' }}><Pill label={st.label} hex={st.hex} /></td>
                <td style={{ ...tdStyle, whiteSpace: 'nowrap' }}>{rfq.buyer_name || rfq.created_by_name || '—'}</td>
                <td style={tdStyle}>{vendors}</td>
                <td style={{ ...tdStyle, whiteSpace: 'nowrap' }}>{formatDate(rfq.created_at)}</td>
                <td style={{ ...tdStyle, textAlign: 'right' }} onClick={(e) => e.stopPropagation()}>
                  <button type="button" onClick={() => router.push(recordPath('/dashboard/p2p/rfq', rfq))} style={{ ...smallSecondaryBtnStyle, whiteSpace: 'nowrap' }}>Open</button>
                </td>
              </tr>
              {open && (
                <tr>
                  <td colSpan={7} style={{ padding: '4px 16px 14px 34px', background: 'rgba(255,122,69,0.03)' }}>
                    {lines.length === 0
                      ? <p style={{ fontSize: 12.5, color: TEXT.muted, margin: '6px 0 0' }}>{(rfq.items || []).length ? 'No lines left: they moved to another purchaser or were written off.' : 'Older RFQ: it covers the whole requisition.'}</p>
                      : (
                        <table style={{ width: '100%', borderCollapse: 'collapse', marginTop: 4 }}>
                          <thead><tr>{['Item', 'Qty', 'Not yet ordered'].map((h, i) => <th key={h} style={{ ...thStyle, background: 'transparent', textAlign: i ? 'right' : 'left' }}>{h}{i === 0 && <RowCount count={lines.length} />}</th>)}</tr></thead>
                          <tbody>
                            {lines.map((l) => (
                              <tr key={l.id}>
                                <td style={tdStyle}>{l.item_code ? <b>{l.item_code} — </b> : null}{l.item_name}</td>
                                <td style={{ ...tdStyle, textAlign: 'right', whiteSpace: 'nowrap' }}>{l.quantity.toLocaleString('en-IN', { maximumFractionDigits: 3 })} {l.unit || ''}</td>
                                <td style={{ ...tdStyle, textAlign: 'right', whiteSpace: 'nowrap' }}>{l.open_qty != null ? l.open_qty.toLocaleString('en-IN', { maximumFractionDigits: 3 }) : '—'}</td>
                              </tr>
                            ))}
                          </tbody>
                        </table>
                      )}
                  </td>
                </tr>
              )}
              </Fragment>
              )
            })}
          </tbody>
        </table>
       </div>
      </div>
      </div>
    </div>
  )
}
