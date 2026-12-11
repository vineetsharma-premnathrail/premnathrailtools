'use client'

import { useEffect, useMemo, useState } from 'react'
import { useRouter } from 'next/navigation'
import { recordPath } from '@/lib/recordRef'
import { useRequireApp } from '@/hooks/useAuth'
import { storeApi, storeMaterialDocsApi } from '@/lib/api'
import { StoreItem, StoreLocation, StoreStockTransaction } from '@/types'
import { TEXT, BRAND, GLASS, SHADOWS } from '@/lib/theme'
import { inputStyle, secondaryBtnStyle, smallSecondaryBtnStyle, chipBtnStyle, RowCount, Pill, pillStyle } from '@/components/shared/ui'
import StoreNav from '@/components/store/StoreNav'
import MessageDialog from '@/components/erp/MessageDialog'
import { formatDate } from '@/lib/format'
import { extractErrorMessages } from '@/lib/validation'
import StockEntryDialog from '@/components/store/StockEntryDialog'
import { useCan } from '@/lib/permissions'
import FilterMenu from '@/components/shared/FilterMenu'
import ScopeNote from '@/components/shared/ScopeNote'
import AdminReverseButton from '@/components/store/AdminReverseButton'
import { storeRecordActionsApi } from '@/lib/storeRecordActionsApi'

// The stock ledger — every posting from Record Stock Entry, issues, returns,
// transfers, adjustments, GRNs and quarantine clears. Read-only.

const TXN_TYPE_LABELS: Record<string, string> = {
  receipt: 'Receipt',
  issue: 'Issue',
  return_in: 'Return (in)',
  return_out: 'Return (out)',
  transfer_in: 'Transfer In',
  transfer_out: 'Transfer Out',
  adjustment_in: 'Adjustment (+)',
  adjustment_out: 'Adjustment (-)',
  damage: 'Damage',
  manual_in: 'Stock in',
  manual_out: 'Stock out',
  quarantine_in: 'Quarantine (in)',
  quarantine_out: 'Quarantine (out)',
  quality_in: 'GRN into Quality',
  quality_release: 'Quality → Free',
  quality_block: 'Quality → Blocked',
  blocked_release: 'Blocked → Free',
  blocked_to_quality: 'Blocked → Quality',
  free_block: 'Free → Blocked',
  quality_hold: 'Free → Quality',
  jobwork_out: 'Job work out',
  jobwork_in: 'Job work back',
  jobwork_to_quality: 'Job work → Quality',
  jobwork_to_blocked: 'Job work → Blocked',
  jobwork_consume: 'Job work consumed',
}
const PAGE_SIZE = 200

// Where each kind of source document opens (signed link from reference_id). Kinds without a page of
// their own (quarantine, rate corrections, Before-PO receipts) stay plain text.
const REF_PAGES: Record<string, string> = {
  grn: '/dashboard/store/grn', material_issue: '/dashboard/store/issues', material_return: '/dashboard/store/returns',
  stock_transfer: '/dashboard/store/transfers', stock_adjustment: '/dashboard/store/adjustments',
  p2p_request: '/dashboard/p2p', maintenance_work_order: '/dashboard/maintenance/work-orders',
}
const safePath = (base: string, row: object, key: string): string | null => {
  try { return recordPath(base, row, key) } catch { return null }
}
const linkStyle: React.CSSProperties = { color: '#2563eb', fontWeight: 600, textDecoration: 'none', cursor: 'pointer' }

// Tells the reader what kind of document the reference number is.
const REF_TYPE_LABELS: Record<string, string> = {
  p2p_request: 'PR', grn: 'GRN', material_issue: 'Issue', material_return: 'Return', quarantine: 'Quarantine', quarantine_reversal: 'Quarantine reversal',
  stock_adjustment: 'Adjustment', stock_transfer: 'Transfer', stock_entry: 'Entry', maintenance_work_order: 'Work Order',
  pre_po_receipt: 'Before PO', pre_po_receipt_cancelled: 'Before PO cancelled', grn_settlement: 'GRN rate correction',
  grn_settlement_unvalued: 'GRN rate correction', grn_settlement_reversed: 'GRN rate correction undone',
}

// Mirrors backend stock_ledger._INBOUND_TYPES / _OUTBOUND_TYPES (on-hand effect).
const INBOUND = new Set(['receipt', 'return_in', 'transfer_in', 'adjustment_in', 'manual_in'])
const OUTBOUND = new Set(['issue', 'return_out', 'transfer_out', 'adjustment_out', 'damage', 'manual_out'])

const TABS: { key: string; label: string; types: string[] | null }[] = [
  { key: 'all', label: 'All', types: null },
  { key: 'receipts', label: 'Receipts', types: ['receipt'] },
  { key: 'issues', label: 'Issues', types: ['issue'] },
]

export default function StoreMovementsPage() {
  const { isAuthorized, isLoading } = useRequireApp('store')
  const router = useRouter()
  const [transactions, setTransactions] = useState<StoreStockTransaction[]>([])
  const [items, setItems] = useState<StoreItem[]>([])
  const [locations, setLocations] = useState<StoreLocation[]>([])
  const [reloadKey, setReloadKey] = useState(0)
  const [loading, setLoading] = useState(true)
  const [loadError, setLoadError] = useState('')

  const [tab, setTab] = useState('all')
  const [openEntry, setOpenEntry] = useState<string | null>(null)
  const { can } = useCan()
  const [search, setSearch] = useState('')
  const [filterLocation, setFilterLocation] = useState('')
  const [filterCategory, setFilterCategory] = useState('')
  const [dateFrom, setDateFrom] = useState('')
  const [dateTo, setDateTo] = useState('')
  // MB51 server-side filters + paging.
  const [filterType, setFilterType] = useState('')
  const [refNo, setRefNo] = useState('')
  const [userId, setUserId] = useState('')
  const [vendor, setVendor] = useState('')
  const [users, setUsers] = useState<{ id: number; label: string }[]>([])
  const [page, setPage] = useState(0)
  const [total, setTotal] = useState(0)
  const [exporting, setExporting] = useState(false)
  const serverParams = () => ({
    location_id: filterLocation || undefined, transaction_type: filterType || undefined, date_from: dateFrom || undefined,
    date_to: dateTo || undefined, reference_number: refNo.trim() || undefined, created_by_id: userId || undefined,
    vendor_name: vendor.trim() || undefined,
  })

  const itemById = useMemo(() => new Map(items.map((i) => [i.id, i])), [items])
  const categories = useMemo(
    () => Array.from(new Set(items.map((i) => i.category).filter(Boolean) as string[])).sort(),
    [items],
  )

  useEffect(() => {
    if (!isAuthorized) return
    Promise.all([storeApi.listItems(), storeApi.listLocations(), storeMaterialDocsApi.postedBy()])
      .then(([i, l, u]) => { setItems(i); setLocations(l); setUsers(u) })
      .catch((err) => setLoadError(extractErrorMessages(err, 'Failed to load stock movements.').join(' ')))
  }, [isAuthorized])

  useEffect(() => {
    if (!isAuthorized) return
    setLoading(true)
    const t = setTimeout(() => {
      storeMaterialDocsApi.list({ ...serverParams(), skip: page * PAGE_SIZE, limit: PAGE_SIZE })
        .then((r) => { setTransactions(r.rows); setTotal(r.total) })
        .catch((err) => setLoadError(extractErrorMessages(err, 'Failed to load stock movements.').join(' ')))
        .finally(() => setLoading(false))
    }, 300)
    return () => clearTimeout(t)
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [isAuthorized, page, filterLocation, filterType, dateFrom, dateTo, refNo, userId, vendor, reloadKey])
  useEffect(() => { setPage(0) }, [filterLocation, filterType, dateFrom, dateTo, refNo, userId, vendor])

  const exportExcel = async () => {
    setExporting(true)
    try {
      const blob = await storeMaterialDocsApi.export(serverParams())
      const url = URL.createObjectURL(blob)
      const a = document.createElement('a')
      a.href = url
      a.download = `stock_movements_${new Date().toISOString().slice(0, 10)}.xlsx`
      a.click()
      URL.revokeObjectURL(url)
    } catch (err) {
      setLoadError(extractErrorMessages(err, 'Could not export the movements.').join(' '))
    } finally {
      setExporting(false)
    }
  }

  // Filters other than the tab — tab counts are computed after these.
  const baseFiltered = transactions.filter((t) => {
    if (filterLocation && String(t.location_id) !== filterLocation) return false
    const item = itemById.get(t.item_id)
    if (filterCategory && item?.category !== filterCategory) return false
    if (dateFrom && t.transaction_date < dateFrom) return false
    if (dateTo && t.transaction_date > dateTo) return false
    const q = search.trim().toLowerCase()
    if (q) {
      const hay = [t.item_code, t.item_name, t.location_name, t.vendor_name, t.reference_number, t.batch_number, item?.category]
        .filter(Boolean).join(' ').toLowerCase()
      if (!hay.includes(q)) return false
    }
    return true
  })
  const inTab = (t: StoreStockTransaction, key: string) => {
    const types = TABS.find((x) => x.key === key)?.types
    return !types || types.includes(t.transaction_type)
  }
  const rows = baseFiltered.filter((t) => inTab(t, tab))
  const hasFilters = !!(search || filterLocation || filterCategory || dateFrom || dateTo || filterType || refNo || userId || vendor)
  const clearFilters = () => {
    setSearch(''); setFilterLocation(''); setFilterCategory(''); setDateFrom(''); setDateTo('')
    setFilterType(''); setRefNo(''); setUserId(''); setVendor('')
  }
  const pages = Math.max(1, Math.ceil(total / PAGE_SIZE))

  if (isLoading || !isAuthorized) return null

  const th = { position: 'sticky' as const, top: 0, background: '#fdf1e6', zIndex: 1, textAlign: 'left' as const, padding: '12px 16px', fontSize: 11, fontWeight: 600, letterSpacing: '.05em', textTransform: 'uppercase' as const, color: TEXT.muted, whiteSpace: 'nowrap' as const }
  const NUM_COLS = new Set(['Quantity', 'Value'])
  const td = { padding: '12px 16px', fontSize: 13, color: TEXT.secondary }

  return (
    <div>
      <StoreNav />
      {openEntry && <StockEntryDialog entryNumber={openEntry} canAttach={can('store', 'adjustments', 'create')} onClose={() => setOpenEntry(null)} />}

      <div style={{ marginBottom: 8 }}>
        <p style={{ fontSize: 11.5, fontWeight: 600, letterSpacing: '.05em', textTransform: 'uppercase', color: TEXT.muted, margin: '0 0 4px' }}>
          Store &amp; Inventory
        </p>
        <h1 style={{ fontSize: 24, fontWeight: 700, color: TEXT.heading, margin: '0 0 8px' }}>Stock Movements</h1>
      </div>

      <MessageDialog open={!!loadError} variant="error" title="Failed to Load Stock Movements" message={loadError} onClose={() => setLoadError('')} actionLabel="Reload" onAction={() => window.location.reload()} />

      <div data-tour="movements-tabs" style={{ display: 'flex', gap: 6, flexWrap: 'wrap', marginBottom: 14 }}>
        {TABS.map((x) => {
          const active = tab === x.key
          const count = baseFiltered.filter((t) => inTab(t, x.key)).length
          return (
            <button
              key={x.key}
              onClick={() => setTab(x.key)}
              style={chipBtnStyle(active)}
            >
              {x.label} <span style={{ opacity: 0.7, marginLeft: 4 }}>{loading ? '' : count}</span>
            </button>
          )
        })}
      </div>

      <div data-tour="movements-filters" style={{ display: 'flex', flexWrap: 'wrap', gap: 10, alignItems: 'center', marginBottom: 18 }}>
        <input
          data-tour="movements-search"
          style={{ ...inputStyle, flex: '2 1 220px', width: 'auto' }}
          placeholder="Search item, store, vendor, invoice / doc no., batch…"
          value={search}
          onChange={(e) => setSearch(e.target.value)}
        />
        <FilterMenu
          tourId="movements-store-filter"
          fields={[
            { key: 'store', label: 'Store', value: filterLocation, allLabel: 'All stores', options: locations.map((l) => ({ value: String(l.id), label: l.name })) },
            { key: 'category', label: 'Category', value: filterCategory, allLabel: 'All categories', options: categories.map((c) => ({ value: c, label: c })) },
            { key: 'type', label: 'Movement type', value: filterType, allLabel: 'All movement types', options: Object.entries(TXN_TYPE_LABELS).map(([k, v]) => ({ value: k, label: v })) },
            { key: 'user', label: 'User', value: userId, allLabel: 'All users', options: users.map((u) => ({ value: String(u.id), label: u.label })) },
          ]}
          onChange={(key, v) => {
            if (key === 'store') setFilterLocation(v)
            else if (key === 'category') setFilterCategory(v)
            else if (key === 'type') setFilterType(v)
            else setUserId(v)
          }}
          onClear={() => { setFilterLocation(''); setFilterCategory(''); setFilterType(''); setUserId('') }}
        />
        <input data-tour="movements-date-from" type="date" title="From date" style={{ ...inputStyle, flex: '0 1 150px', width: 'auto' }} value={dateFrom} onChange={(e) => setDateFrom(e.target.value)} />
        <input data-tour="movements-date-to" type="date" title="To date" style={{ ...inputStyle, flex: '0 1 150px', width: 'auto' }} value={dateTo} onChange={(e) => setDateTo(e.target.value)} />
        <input data-tour="movements-ref-filter" style={{ ...inputStyle, flex: '1 1 160px', width: 'auto' }} placeholder="Document / reference no." value={refNo} onChange={(e) => setRefNo(e.target.value)} />
        <input style={{ ...inputStyle, flex: '1 1 150px', width: 'auto' }} placeholder="Vendor" value={vendor} onChange={(e) => setVendor(e.target.value)} />
        {hasFilters && <button onClick={clearFilters} style={secondaryBtnStyle}>Clear</button>}
        {can('store', 'movements', 'export') && (
          <button data-tour="movements-export-btn" onClick={exportExcel} disabled={exporting} style={secondaryBtnStyle}>{exporting ? 'Exporting…' : 'Export Excel'}</button>
        )}
      </div>
      <div style={{ display: 'flex', alignItems: 'center', gap: 10, marginBottom: 10, fontSize: 12.5, color: TEXT.muted }}>
        <span>{total.toLocaleString('en-IN')} movement{total === 1 ? '' : 's'}{total > PAGE_SIZE ? ` — page ${page + 1} of ${pages}` : ''}</span>
        {total > PAGE_SIZE && (
          <>
            <button disabled={page === 0} onClick={() => setPage((p) => p - 1)} style={smallSecondaryBtnStyle}>‹ Prev</button>
            <button disabled={page + 1 >= pages} onClick={() => setPage((p) => p + 1)} style={smallSecondaryBtnStyle}>Next ›</button>
          </>
        )}
      </div>

      <ScopeNote module="store" empty={!loading && transactions.length === 0} />
      <div data-tour="movements-table" style={{ borderRadius: 18, background: GLASS.card, backdropFilter: GLASS.blur, WebkitBackdropFilter: GLASS.blur, border: `1px solid ${GLASS.border}`, boxShadow: SHADOWS.glass(), overflow: 'auto', maxHeight: 'calc(100vh - 320px)', minHeight: 200 }}>
        <table style={{ width: '100%', borderCollapse: 'collapse', minWidth: 900 }}>
          <thead>
            <tr>
              {['Date', 'Item', 'Store', 'Bin', 'Type', 'Quantity', 'Value', 'Batch', 'Vendor', 'Invoice / Document', 'By'].map((h, hi) => <th key={h} style={NUM_COLS.has(h) ? { ...th, textAlign: 'right' as const } : th}>{h}{hi === 0 && <RowCount count={search.trim() || filterCategory || tab !== 'all' ? rows.length : total} />}</th>)}
            </tr>
          </thead>
          <tbody>
            {loading && <tr><td colSpan={11} style={{ padding: 24, textAlign: 'center', color: TEXT.muted, fontSize: 13 }}>Loading…</td></tr>}
            {!loading && rows.length === 0 && (
              <tr><td colSpan={11} style={{ padding: 24, textAlign: 'center', color: TEXT.muted, fontSize: 13 }}>{hasFilters || tab !== 'all' ? 'No movements match these filters — clear a filter to see more.' : 'No stock movements yet — they appear here as GRNs, issues, transfers and adjustments are posted.'}</td></tr>
            )}
            {!loading && rows.map((t) => {
              const sign = INBOUND.has(t.transaction_type) ? '+' : OUTBOUND.has(t.transaction_type) ? '−' : ''
              const docHref = t.reference_type && REF_PAGES[t.reference_type] && t.reference_id ? safePath(REF_PAGES[t.reference_type], t, 'reference_id') : null
              const itemHref = t.item_id ? safePath('/dashboard/store', t, 'item_id') : null
              const go = (href: string | null) => (e: React.MouseEvent) => { e.stopPropagation(); if (href && !e.ctrlKey && !e.metaKey) { e.preventDefault(); router.push(href) } }
              return (
                <tr key={t.id} onClick={docHref ? () => router.push(docHref) : undefined} title={docHref ? `Open ${t.reference_number}` : undefined}
                  style={{ borderTop: '1px solid rgba(0,0,0,0.05)', cursor: docHref ? 'pointer' : undefined }}>
                  <td style={{ ...td, whiteSpace: 'nowrap' }}>{formatDate(t.transaction_date)}</td>
                  <td style={{ ...td, fontWeight: 600, color: TEXT.body, maxWidth: 280, overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap' }} title={`${t.item_code || ''} — ${t.item_name || ''}`}>
                    {itemHref ? <a href={itemHref} onClick={go(itemHref)} style={{ ...linkStyle, color: TEXT.body }} title="Open the item">{t.item_code || '—'} — {t.item_name || '—'}</a> : <>{t.item_code || '—'} — {t.item_name || '—'}</>}
                  </td>
                  <td style={td}>{t.location_name || '—'}</td>
                  <td style={td}>{t.bin_code || '—'}</td>
                  <td style={{ padding: '12px 16px' }}>
                    <Pill label={t.entry_type_label || TXN_TYPE_LABELS[t.transaction_type] || t.transaction_type.replace(/_/g, ' ')} hex={sign === '+' ? '#15803d' : sign === '−' ? '#b91c1c' : TEXT.secondary} />
                  </td>
                  <td style={{ ...td, fontWeight: 600, whiteSpace: 'nowrap', textAlign: 'right', fontVariantNumeric: 'tabular-nums', color: sign === '+' ? '#15803d' : sign === '−' ? '#b91c1c' : TEXT.secondary }}>{sign}{Number(t.quantity).toLocaleString('en-IN', { maximumFractionDigits: 3 })}</td>
                  <td style={{ ...td, whiteSpace: 'nowrap', textAlign: 'right', fontVariantNumeric: 'tabular-nums' }}>{t.value != null ? `₹${Number(t.value).toLocaleString('en-IN', { maximumFractionDigits: 2 })}` : '—'}</td>
                  <td style={td}>{t.batch_number || '—'}</td>
                  <td style={td}>{t.vendor_name || '—'}</td>
                  <td style={td}>
                    {t.reference_number ? (
                      <span style={{ whiteSpace: 'nowrap' }}>
                        {t.reference_type && REF_TYPE_LABELS[t.reference_type] && (
                          <span style={{ ...pillStyle('#2563eb'), fontSize: 10.5, padding: '1px 7px', marginRight: 6 }}>{REF_TYPE_LABELS[t.reference_type]}</span>
                        )}
                        {t.reference_type === 'stock_entry' ? (
                          <span title="Open the entry and its documents" onClick={(e) => { e.stopPropagation(); setOpenEntry(t.reference_number || null) }}
                            style={{ color: BRAND.primaryActive, fontWeight: 600, cursor: 'pointer', textDecoration: 'underline' }}>{t.reference_number} 📎</span>
                        ) : docHref ? <a href={docHref} onClick={go(docHref)} style={linkStyle}>{t.reference_number}</a> : t.reference_number}
                      </span>
                    ) : '—'}
                    {t.reference_type === 'quarantine' && t.transaction_type === 'quarantine_out' && !rows.some((o) => o.reference_type === 'quarantine_reversal' && o.reference_number === `#${t.id}`) && (
                      <span onClick={(e) => e.stopPropagation()} style={{ marginLeft: 10 }}>
                        <AdminReverseButton compact what="this quarantine clear" tour="store-quarantine-clear-reverse"
                          message={`${Number(t.quantity).toLocaleString('en-IN', { maximumFractionDigits: 3 })} of ${t.item_code || 'the item'} goes back into Blocked stock at ${t.location_name || 'the store'} (a release also takes the same quantity back out of Free stock), at the same cost.`}
                          onReverse={async (reason) => { await storeRecordActionsApi.reverseQuarantineClear(t.id, reason); setReloadKey((k) => k + 1) }} />
                      </span>
                    )}
                  </td>
                  <td style={td}>{t.created_by_name || '—'}</td>
                </tr>
              )
            })}
          </tbody>
        </table>
      </div>
    </div>
  )
}
