'use client'

import { useEffect, useMemo, useState } from 'react'
import { useRouter } from 'next/navigation'
import { useRequireApp } from '@/hooks/useAuth'
import { storeApi } from '@/lib/api'
import { StoreLocation, StoreStockTransfer } from '@/types'
import { TEXT, GLASS, SHADOWS } from '@/lib/theme'
import { chipBtnStyle, RowCount, Pill, thStyle, numThStyle } from '@/components/shared/ui'
import StoreNav from '@/components/store/StoreNav'
import { recordPath } from '@/lib/recordRef'
import MessageDialog from '@/components/erp/MessageDialog'
import { formatDate, formatDateTime } from '@/lib/format'
import { extractErrorMessages } from '@/lib/validation'
import ScopeNote from '@/components/shared/ScopeNote'

// Store › Inward › Transfer Receipts (owner, 2026-12-09): for the RECEIVING store a transfer is inward material,
// so the transfers coming into the user's stores are listed here — dispatched ones wait for "Confirm Receipt".
// Raising, approving and dispatching stay in Store › Outward › Transfers (the sending store's side).
const STATUS_HEX: Record<string, string> = { in_transit: '#7c3aed', received: '#16a34a' }
const FILTERS = [['in_transit', 'To receive'], ['received', 'Received'], ['', 'All']] as const

export default function StoreTransferReceiptsPage() {
  const { isAuthorized, isLoading } = useRequireApp('store')
  const router = useRouter()
  const [transfers, setTransfers] = useState<StoreStockTransfer[]>([])
  const [locations, setLocations] = useState<StoreLocation[] | null>(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')
  const [filter, setFilter] = useState<string>('in_transit')

  useEffect(() => {
    if (!isAuthorized) return
    Promise.all([storeApi.listStockTransfers(), storeApi.listLocations()])
      .then(([t, l]) => { setTransfers(t); setLocations(l) })
      .catch((err) => setError(extractErrorMessages(err, 'Could not load the transfers coming into your stores — check your connection and reload.').join(' ')))
      .finally(() => setLoading(false))
  }, [isAuthorized])

  // Coming in = sent to one of the stores this user works in, and already dispatched (nothing arrives before that).
  const incoming = useMemo(() => {
    const mine = new Set((locations || []).map((l) => l.id))
    return transfers.filter((t) => mine.has(t.to_location_id) && (t.status === 'in_transit' || t.status === 'received'))
  }, [transfers, locations])
  const shown = filter ? incoming.filter((t) => t.status === filter) : incoming
  const count = (s: string) => (s ? incoming.filter((t) => t.status === s).length : incoming.length)

  if (isLoading || !isAuthorized) return null

  const td: React.CSSProperties = { padding: '12px 16px', fontSize: 13, color: TEXT.secondary }
  return (
    <div>
      <StoreNav />
      <div style={{ marginBottom: 8 }}>
        <p style={{ fontSize: 11.5, fontWeight: 600, letterSpacing: '.05em', textTransform: 'uppercase', color: TEXT.muted, margin: '0 0 4px' }}>
          Store &amp; Inventory
        </p>
        <h1 style={{ fontSize: 24, fontWeight: 700, color: TEXT.heading, margin: 0 }}>Transfer Receipts</h1>
        <p style={{ fontSize: 13, color: TEXT.muted, margin: '4px 0 12px' }}>
          Stock sent to your store from another store. When it arrives, open the transfer and click Confirm Receipt — the stock is then added to your store.
        </p>
      </div>

      <MessageDialog open={!!error} variant="error" title="Failed to Load Transfer Receipts" message={error} onClose={() => setError('')} actionLabel="Reload" onAction={() => window.location.reload()} />

      <div data-tour="transfer-receipts-filter" style={{ display: 'flex', gap: 6, flexWrap: 'wrap', marginBottom: 14 }}>
        {FILTERS.map(([v, l]) => {
          const n = count(v)
          return <button key={v || 'all'} onClick={() => setFilter(v)} style={chipBtnStyle(filter === v)}>{l}{n ? ` (${n})` : ''}</button>
        })}
      </div>

      <ScopeNote module="store" empty={!loading && incoming.length === 0} />
      <div data-tour="transfer-receipts-table" style={{ borderRadius: 18, background: GLASS.card, backdropFilter: GLASS.blur, WebkitBackdropFilter: GLASS.blur, border: `1px solid ${GLASS.border}`, boxShadow: SHADOWS.glass(), overflow: 'auto', maxHeight: 'calc(100vh - 320px)' }}>
        <table style={{ width: '100%', borderCollapse: 'collapse', minWidth: 760 }}>
          <thead>
            <tr>
              {['Transfer #', 'From', 'To', 'Dispatched', 'Vehicle', 'Items', 'Status'].map((h, hi) => (
                <th key={h} style={h === 'Items' ? numThStyle : thStyle}>{h}{hi === 0 && <RowCount count={shown.length} />}</th>
              ))}
            </tr>
          </thead>
          <tbody>
            {loading && <tr><td colSpan={7} style={{ ...td, padding: 24, textAlign: 'center', color: TEXT.muted }}>Loading…</td></tr>}
            {!loading && shown.length === 0 && (
              <tr><td colSpan={7} style={{ ...td, padding: 24, textAlign: 'center', color: TEXT.muted }}>
                {filter === 'in_transit' ? 'Nothing on the way to your store right now.' : filter === 'received' ? 'No transfers received yet.' : 'No transfers have come into your store yet.'}
              </td></tr>
            )}
            {!loading && shown.map((t) => (
              <tr key={t.id} onClick={() => router.push(`${recordPath('/dashboard/store/transfers', t)}?from=in`)} style={{ borderTop: '1px solid rgba(0,0,0,0.05)', cursor: 'pointer' }}>
                <td style={{ ...td, fontWeight: 600, color: TEXT.body, whiteSpace: 'nowrap' }}>{t.transfer_number}</td>
                <td style={td}>{t.from_location_name || '—'}</td>
                <td style={td}>{t.to_location_name || '—'}</td>
                <td style={{ ...td, whiteSpace: 'nowrap' }}>{t.dispatched_at ? formatDateTime(t.dispatched_at) : formatDate(t.transfer_date)}</td>
                <td style={td}>{t.vehicle_number || '—'}</td>
                <td style={{ ...td, textAlign: 'right' }}>{t.items.length}</td>
                <td style={{ padding: '12px 16px' }}>
                  <Pill label={t.status === 'in_transit' ? 'To receive' : t.status_label || t.status} hex={STATUS_HEX[t.status] || '#78716c'} />
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  )
}
