'use client'

// Line-level PO report (SAP ME2N by PO / ME2L by vendor / ME2M by item /
// ME80FN all lines) with the PO history (ME23N) of any PO in a popup.
// Everything is computed server-side from PO lines, GRNs, returns to vendor,
// service entries and vendor invoices (GET /p2p/po-reports/open-items).

import { useEffect, useState } from 'react'
import { poReportsApi } from '@/lib/api'
import { useCan } from '@/lib/permissions'
import { TEXT, BORDER } from '@/lib/theme'
import { inputStyle, RowCount, secondaryBtnStyle, segmentBtnStyle, Pill, pillStyle, StatChip } from '@/components/shared/ui'
import FilterMenu from '@/components/shared/FilterMenu'
import { PO_CARD, PO_TD, PO_TH, clip, clip2 } from '@/components/p2p/POTrackingShared'
import RecordLink, { RECORD_BASE } from '@/components/p2p/RecordLink'
import PoNo, { poLabel } from '@/components/p2p/PoNo'
import MessageDialog from '@/components/erp/MessageDialog'
import { formatDate } from '@/lib/format'
import { extractErrorMessages } from '@/lib/validation'
import { FormSheet, SHEET, sheetBtn } from '@/components/shared/FormSheet'

type Row = {
  po_id: number; po_number: string; tally_po_number?: string | null; po_date: string; po_status: string; p2p_number?: string | null; vendor_name?: string | null
  po_item_id: number; item_code?: string | null; item_name: string; unit?: string | null; unit_price: number; ordered_qty: number
  received_qty: number; rejected_qty: number; returned_qty: number; delivered_qty: number; invoiced_qty: number; to_invoice_qty: number
  open_qty: number; open_value: number; expected_delivery?: string | null; days_overdue: number
}
type Summary = { vendor_name?: string; item_name?: string; lines: number; open_qty: number; open_value: number; overdue_lines: number; max_days_overdue: number }
type Group = 'po' | 'vendor' | 'item'

const money = (v: number) => `₹${(v || 0).toLocaleString('en-IN', { maximumFractionDigits: 2 })}`
const th: React.CSSProperties = PO_TH
const td: React.CSSProperties = { ...PO_TD, fontSize: 12.5, whiteSpace: 'nowrap' }
const wrap: React.CSSProperties = PO_CARD
const EVENT_HEX: Record<string, string> = { grn: '#2563eb', rtv: '#dc2626', invoice: '#16a34a', service_entry: '#7c3aed' }
const numTd: React.CSSProperties = { ...td, textAlign: 'right', fontVariantNumeric: 'tabular-nums' }
const numTh: React.CSSProperties = { ...th, textAlign: 'right' }
const qty = (v: number | null | undefined) => (v == null ? '—' : (+v.toFixed(3)).toLocaleString('en-IN', { maximumFractionDigits: 3 }))
/** 'partially_received' → 'Partially received' (raw status keys are never shown as-is). */
const statusLabel = (s: string | null | undefined) => (s ? s.replace(/_/g, ' ').replace(/^./, (c) => c.toUpperCase()) : '—')

function POHistoryDialog({ poId, onClose }: { poId: number; onClose: () => void }) {
  const { can } = useCan()
  const canOpenGrn = can('store', 'grn', 'view')
  const [data, setData] = useState<any>(null)
  const [error, setError] = useState<string | string[]>('')
  useEffect(() => {
    poReportsApi.history(poId).then(setData).catch((err) => setError(extractErrorMessages(err, 'Could not load the PO history.')))
  }, [poId])
  return (
    <FormSheet icon="history" title={`PO History${data ? ` — ${poLabel(data.po_number, data.tally_po_number)}` : ''}`}
      subtitle={data ? `${data.vendor_name || 'No vendor'} · PO date ${formatDate(data.po_date)}${data.expected_delivery ? ` · due ${formatDate(data.expected_delivery)}` : ''}` : 'Receipts, returns, service entries and invoices per line'}
      onClose={onClose} busy={false}
      footer={<button type="button" onClick={onClose} style={sheetBtn('secondary', SHEET.INK)}>Close</button>}>
      <div style={{ padding: '20px 24px' }}>
        <MessageDialog open={!!error} variant="error" title="Cannot Load PO History" message={error} onClose={() => { setError(''); onClose() }} />
        {!data && !error && <p style={{ fontSize: 13, color: TEXT.muted }}>Loading…</p>}
        {data?.lines.map((l: any) => (
          <div key={l.po_item_id} style={{ border: `1px solid ${BORDER.normal}`, borderRadius: 12, padding: 12, marginBottom: 12 }}>
            <div style={{ display: 'flex', flexWrap: 'wrap', gap: 16, fontSize: 13, marginBottom: 8 }}>
              <strong style={{ color: TEXT.heading }}>{l.item_code ? `${l.item_code} — ` : ''}{l.item_name}</strong>
              <span style={{ color: TEXT.muted }}>Ordered {qty(l.ordered_qty)} {l.unit || ''}</span>
              {l.summary && <span style={{ color: TEXT.muted }}>Delivered {qty(l.summary.delivered_qty)} · Invoiced {qty(l.summary.invoiced_qty)} · Open {qty(l.summary.open_qty)}</span>}
            </div>
            {l.events.length === 0 ? <p style={{ fontSize: 12.5, color: TEXT.muted, margin: 0 }}>Nothing received or invoiced yet.</p> : (
              <div style={{ overflowX: 'auto' }}>
              <table style={{ width: '100%', borderCollapse: 'collapse', minWidth: 640 }}>
                <thead><tr>{['Document', 'No.', 'Date', 'Status', 'Qty', 'Details'].map((h, i) => <th key={h} style={{ ...th, position: 'static', ...(h === 'Qty' ? { textAlign: 'right' } : {}) }}>{h}{i === 0 && <RowCount count={l.events.length} />}</th>)}</tr></thead>
                <tbody>
                  {l.events.map((e: any, i: number) => (
                    <tr key={i}>
                      <td style={td}><span style={pillStyle(EVENT_HEX[e.type] || '#6b7280')}>{e.label}</span></td>
                      <td style={{ ...td, fontWeight: 600, color: TEXT.body }}>
                        {e.type === 'grn' ? <RecordLink base={RECORD_BASE.grn} row={e} idKey="document_id" allowed={canOpenGrn} title={`Open ${e.document_number}`}>{e.document_number}</RecordLink> : e.document_number}
                      </td>
                      <td style={td}>{formatDate(e.date)}</td>
                      <td style={td}>{statusLabel(e.status)}</td>
                      <td style={numTd}>{qty(e.quantity)}</td>
                      <td style={{ ...td, whiteSpace: 'normal' }}>
                        {e.type === 'grn' && [
                          e.accepted != null ? `accepted ${e.accepted}` : null, e.rejected ? `rejected ${e.rejected}` : null,
                          e.invoice_quantity != null ? `bill qty ${e.invoice_quantity}` : null,
                          e.receipt_variance ? `variance ${e.receipt_variance > 0 ? '+' : ''}${e.receipt_variance}` : null,
                          e.vendor_invoice_number ? `inv ${e.vendor_invoice_number}` : null, e.delivery_challan_number ? `DC ${e.delivery_challan_number}` : null,
                        ].filter(Boolean).join(' · ')}
                        {e.type === 'invoice' && [e.amount != null ? money(e.amount) : null, e.match_status].filter(Boolean).join(' · ')}
                        {e.type === 'rtv' && (e.value != null ? money(e.value) : '')}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
              </div>
            )}
          </div>
        ))}
      </div>
    </FormSheet>
  )
}

export default function POOpenItems({ lead }: { lead?: React.ReactNode }) {
  const { can, canFeature } = useCan()
  // Purchase Orders features: PO history popup, and the price switch (the export is a sheet of rates).
  const seeHistory = canFeature('p2p', 'purchase_orders', 'history', 'view')
  const canOpenVendor = can('p2p', 'vendors', 'view')
  const canOpenItem = can('store', 'items', 'view')
  const seePrices = canFeature('p2p', 'purchase_orders', 'prices', 'view') || can('p2p', 'purchase_orders', 'edit')
  const [rows, setRows] = useState<Row[]>([])
  // The same lines without the Overdue-only filter: what the count chips count, so they stay totals when a chip is on.
  const [baseRows, setBaseRows] = useState<Row[]>([])
  const [byVendor, setByVendor] = useState<Summary[]>([])
  const [byItem, setByItem] = useState<Summary[]>([])
  const [total, setTotal] = useState(0)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | string[]>('')
  const [group, setGroup] = useState<Group>('po')
  const [vendor, setVendor] = useState('')
  const [poNumber, setPoNumber] = useState('')
  const [overdueOnly, setOverdueOnly] = useState(false)
  const [allLines, setAllLines] = useState(false)
  const [historyFor, setHistoryFor] = useState<number | null>(null)

  const params = () => ({ vendor_name: vendor.trim() || undefined, po_number: poNumber.trim() || undefined, overdue_only: overdueOnly, open_only: !allLines })

  useEffect(() => {
    setLoading(true)
    const t = setTimeout(() => {
      poReportsApi.openItems(params())
        .then(async (d) => {
          setRows(d.rows); setByVendor(d.by_vendor); setByItem(d.by_item); setTotal(d.total_open_value)
          if (!overdueOnly) { setBaseRows(d.rows); return }
          const base = await poReportsApi.openItems({ ...params(), overdue_only: false })
          setBaseRows(base.rows)
        })
        .catch((err) => setError(extractErrorMessages(err, 'Could not load the open PO items.')))
        .finally(() => setLoading(false))
    }, 300)
    return () => clearTimeout(t)
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [vendor, poNumber, overdueOnly, allLines])

  const exportExcel = async () => {
    try {
      const blob = await poReportsApi.exportOpenItems(params())
      const url = URL.createObjectURL(blob)
      const a = document.createElement('a')
      a.href = url
      a.download = 'po_open_items.xlsx'
      a.click()
      URL.revokeObjectURL(url)
    } catch (err) {
      setError(extractErrorMessages(err, 'Could not export the open PO items.'))
    }
  }

  const summary = group === 'vendor' ? byVendor : byItem
  const activeFilterCount = (vendor.trim() ? 1 : 0) + (overdueOnly ? 1 : 0) + (allLines ? 1 : 0)
  const clearFilters = () => { setVendor(''); setOverdueOnly(false); setAllLines(false) }
  return (
    <div>
      <MessageDialog open={!!error} variant="error" title="Open PO Items" message={error} onClose={() => setError('')} />
      {historyFor !== null && <POHistoryDialog poId={historyFor} onClose={() => setHistoryFor(null)} />}
      <div data-tour="po-open-stats" style={{ display: 'flex', flexWrap: 'wrap', gap: 8, alignItems: 'center', marginBottom: 14 }}>
        <StatChip label="Open PO lines" value={baseRows.length} color="#3b82f6" onClick={() => { setOverdueOnly(false); setGroup('po') }} active={!overdueOnly && group === 'po'} />
        <StatChip label="Overdue lines" value={baseRows.filter((r) => r.days_overdue > 0).length} color="#dc2626" onClick={() => { setOverdueOnly((v) => !v); setGroup('po') }} active={overdueOnly} />
        <StatChip label="Vendors" value={new Set(baseRows.map((r) => r.vendor_name || '')).size} color="#ca8a04" onClick={() => setGroup(group === 'vendor' ? 'po' : 'vendor')} active={group === 'vendor'} />
        <span style={{ whiteSpace: 'nowrap', fontSize: 13, color: TEXT.secondary, marginLeft: 6 }}>Open value <strong style={{ color: TEXT.heading }}>{money(total)}</strong></span>
      </div>
      <div style={{ display: 'flex', gap: 4, marginBottom: 12, flexWrap: 'wrap' }}>
        {([['po', 'By PO line'], ['vendor', 'By vendor'], ['item', 'By item']] as [Group, string][]).map(([k, label]) => (
          <button key={k} type="button" onClick={() => setGroup(k)}
            style={segmentBtnStyle(group === k)}>{label}</button>
        ))}
      </div>
      <div style={{ display: 'flex', alignItems: 'center', gap: 10, marginBottom: 16, flexWrap: 'wrap' }}>
        {lead}
        <div style={{ marginLeft: 'auto', display: 'flex', alignItems: 'center', gap: 10, flexWrap: 'wrap', justifyContent: 'flex-end' }}>
          <input style={{ ...inputStyle, width: 280, maxWidth: '100%' }} placeholder="PO number..." aria-label="Search by PO number" data-tour="po-open-search" value={poNumber} onChange={(e) => setPoNumber(e.target.value)} />
          <FilterMenu
            tourId="po-open-filter-btn"
            fields={[
              { key: 'delivery', label: 'Delivery', value: overdueOnly ? 'overdue' : '', allLabel: 'Any delivery date', options: [{ value: 'overdue', label: 'Overdue only' }] },
              { key: 'lines', label: 'Lines', value: allLines ? 'all' : '', allLabel: 'Open lines only', options: [{ value: 'all', label: 'Include fully delivered lines' }] },
            ]}
            onChange={(key, v) => { if (key === 'delivery') setOverdueOnly(v === 'overdue'); else setAllLines(v === 'all') }}
            onClear={clearFilters}
            extraActive={vendor.trim() ? 1 : 0}
          >
            <label style={{ display: 'flex', flexDirection: 'column', gap: 4, fontSize: 12, fontWeight: 600, color: '#57534e' }}>
              Vendor
              <input style={inputStyle} placeholder="Vendor name" aria-label="Vendor" value={vendor} onChange={(e) => setVendor(e.target.value)} data-tour="po-open-vendor-filter" />
            </label>
          </FilterMenu>
          {activeFilterCount > 0 && <button type="button" onClick={clearFilters} style={secondaryBtnStyle} data-tour="po-open-clear-btn">Clear</button>}
          {can('p2p', 'purchase_orders', 'export') && seePrices && <button type="button" onClick={exportExcel} style={secondaryBtnStyle} data-tour="po-open-export-btn">Export</button>}
        </div>
      </div>
      <div style={wrap}>
        {group === 'po' ? (
          <table data-tour="po-open-table" style={{ width: '100%', borderCollapse: 'collapse' }}>
            <thead><tr>
              {['PO No.', 'PO Date', 'Vendor', 'Item', 'Ordered', 'Received', 'Rejected', 'Returned', 'Delivered', 'Invoiced', 'Open', 'Open Value', 'Due', 'Overdue'].map((h, i) => <th key={h} data-fit-min={60} data-fit-cut={h === 'Vendor' || h === 'Item' ? '' : undefined} style={(i >= 4 && i <= 11) || i === 13 ? numTh : th}>{h}{i === 0 && <RowCount count={rows.length} />}</th>)}
            </tr></thead>
            <tbody>
              {loading && <tr><td colSpan={14} style={{ ...td, textAlign: 'center', padding: 24 }}>Loading…</td></tr>}
              {!loading && rows.length === 0 && <tr><td colSpan={14} style={{ ...td, textAlign: 'center', padding: 24 }}>No open PO lines match — clear the vendor / PO filters, or tick &quot;Include fully delivered lines&quot;.</td></tr>}
              {!loading && rows.map((r) => (
                <tr key={r.po_item_id} onClick={() => { if (seeHistory) setHistoryFor(r.po_id) }} style={{ cursor: seeHistory ? 'pointer' : 'default' }}>
                  <td style={{ ...td, fontWeight: 600, color: TEXT.body }}><RecordLink base={RECORD_BASE.po} row={r} idKey="po_id" title={`Open ${poLabel(r.po_number, r.tally_po_number)}`}><PoNo po={r.po_number} tally={r.tally_po_number} stacked /></RecordLink></td>
                  <td style={td}>{formatDate(r.po_date)}</td>
                  <td style={td} title={r.vendor_name || undefined}><RecordLink base={RECORD_BASE.vendor} row={r} idKey="vendor_id" allowed={canOpenVendor} title="Open the vendor" style={{ fontWeight: 500 }}>{clip(r.vendor_name)}</RecordLink></td>
                  <td data-fit-clamp style={{ ...td, whiteSpace: 'normal' }}>
                    <div title={`${r.item_code ? `${r.item_code} — ` : ''}${r.item_name}`} style={{ overflow: 'hidden', textOverflow: 'ellipsis' }}>
                      {r.item_code ? <><RecordLink base={RECORD_BASE.item} row={r} idKey="store_item_id" allowed={canOpenItem} title="Open the item" style={{ fontWeight: 500 }}>{r.item_code}</RecordLink>{clip2(` — ${r.item_name}`)}</> : clip2(r.item_name)}
                    </div>
                  </td>
                  <td style={numTd}>{qty(r.ordered_qty)} {r.unit || ''}</td>
                  <td style={numTd}>{qty(r.received_qty)}</td>
                  <td style={{ ...numTd, color: r.rejected_qty ? '#b91c1c' : TEXT.secondary }}>{qty(r.rejected_qty)}</td>
                  <td style={numTd}>{qty(r.returned_qty)}</td>
                  <td style={numTd}>{qty(r.delivered_qty)}</td>
                  <td style={numTd}>{qty(r.invoiced_qty)}</td>
                  <td style={{ ...numTd, fontWeight: 700, color: r.open_qty > 0 ? '#d97706' : '#16a34a' }}>{qty(r.open_qty)}</td>
                  <td style={numTd}>{money(r.open_value)}</td>
                  <td style={td}>{formatDate(r.expected_delivery)}</td>
                  <td style={numTd}>
                    {r.days_overdue > 0
                      ? <Pill label={`${r.days_overdue} day${r.days_overdue === 1 ? '' : 's'}`} hex="#dc2626" />
                      : '—'}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        ) : (
          <table data-tour="po-open-table" style={{ width: '100%', borderCollapse: 'collapse' }}>
            <thead><tr>{[group === 'vendor' ? 'Vendor' : 'Item', 'Open Lines', 'Open Qty', 'Open Value', 'Overdue Lines', 'Max Days Overdue'].map((h, i) => <th key={h} data-fit-min={60} data-fit-cut={i === 0 ? '' : undefined} style={i === 0 ? th : numTh}>{h}{i === 0 && <RowCount count={summary.length} />}</th>)}</tr></thead>
            <tbody>
              {loading && <tr><td colSpan={6} style={{ ...td, textAlign: 'center', padding: 24 }}>Loading…</td></tr>}
              {!loading && summary.length === 0 && <tr><td colSpan={6} style={{ ...td, textAlign: 'center', padding: 24 }}>No open PO lines match — clear the vendor / PO filters, or tick &quot;Include fully delivered lines&quot;.</td></tr>}
              {summary.map((s, i) => (
                <tr key={i}>
                  <td data-fit-clamp style={{ ...td, fontWeight: 600, color: TEXT.body, whiteSpace: 'normal' }}>
                    <div title={(group === 'vendor' ? s.vendor_name : s.item_name) || undefined} style={{ overflow: 'hidden', textOverflow: 'ellipsis' }}>
                      <RecordLink base={group === 'vendor' ? RECORD_BASE.vendor : RECORD_BASE.item} row={s} idKey={group === 'vendor' ? 'vendor_id' : 'store_item_id'}
                        allowed={group === 'vendor' ? canOpenVendor : canOpenItem} title={group === 'vendor' ? 'Open the vendor' : 'Open the item'} style={{ color: TEXT.body }}>
                        {clip2(group === 'vendor' ? s.vendor_name : s.item_name)}
                      </RecordLink>
                    </div>
                  </td>
                  <td style={numTd}>{s.lines.toLocaleString('en-IN')}</td>
                  <td style={numTd}>{qty(s.open_qty)}</td>
                  <td style={numTd}>{money(s.open_value)}</td>
                  <td style={{ ...numTd, color: s.overdue_lines ? '#dc2626' : TEXT.secondary }}>{s.overdue_lines.toLocaleString('en-IN')}</td>
                  <td style={numTd}>{s.max_days_overdue || '—'}</td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </div>
    </div>
  )
}
