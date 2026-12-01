'use client'

// Purchase Orders (2026-11-27): the one place for POs. "All POs" lists every PO with its status (approved,
// rejected, returned, in approval, GRN done ...) plus the vendors the buyers sent to Accounts that have no PO
// yet; a row opens the full PO, and Accounts do their work (papers check, Upload PO, Move to GRN, Close PO)
// there. "Before PO" = goods the store received before a PO existed. PO approvals are done in My Approvals.
// POs are not created here (owner, 2026-10-30): the PO is made in Tally and uploaded by Accounts.

import { useState } from 'react'
import { useAuth } from '@/hooks/useAuth'
import { useCan } from '@/lib/permissions'
import { TEXT } from '@/lib/theme'
import P2PNav from '@/components/p2p/P2PNav'
import POTrackingList from '@/components/p2p/POTrackingList'
import BeforePOPendingList from '@/components/p2p/BeforePOPendingList'

type View = 'all' | 'before_po'

export default function PurchaseOrdersPage() {
  const { user, isLoading } = useAuth()
  const { can } = useCan()
  // Each view follows its own Purchase Orders tick (2026-11-14): All POs = View, Before PO = Create.
  const canViewPo = can('p2p', 'purchase_orders', 'view')
  const canCreatePo = can('p2p', 'purchase_orders', 'create')
  const views: { key: View; label: string }[] = [
    ...(canViewPo ? [{ key: 'all' as const, label: 'All POs' }] : []),
    ...(canCreatePo ? [{ key: 'before_po' as const, label: 'Before PO' }] : []),
  ]
  const [picked, setPicked] = useState<View | null>(() => {
    if (typeof window === 'undefined') return null
    // Old links (?view=approvals / ?view=tracking) land on All POs.
    const v = new URLSearchParams(window.location.search).get('view')
    return v === 'before_po' ? 'before_po' : v === 'approvals' || v === 'tracking' || v === 'all' ? 'all' : null
  })

  if (isLoading || !user) return null
  if (!views.length) {
    return (
      <div>
        <P2PNav />
        <p style={{ fontSize: 13, color: TEXT.muted }}>You can&apos;t open Purchase Orders: your role has no &apos;View&apos; or &apos;Create&apos; on Procurement › Purchase Orders. Ask an admin to add it in Organization › Role &amp; Permissions.</p>
      </div>
    )
  }
  const view = picked && views.some((v) => v.key === picked) ? picked : views[0].key
  return (
    <div>
      <P2PNav />
      <h1 style={{ fontSize: 24, fontWeight: 700, color: TEXT.heading, margin: '0 0 14px' }}>Purchase Orders</h1>

      <div style={{ display: 'flex', gap: 4, marginBottom: 16, borderBottom: '1px solid rgba(0,0,0,0.08)' }}>
        {views.map((v) => (
          <button key={v.key} type="button" data-tour={`po-view-${v.key}`} onClick={() => setPicked(v.key)}
            style={{
              padding: '9px 14px', marginBottom: -1, border: 'none', background: 'transparent', cursor: 'pointer', fontSize: 13, fontWeight: 600,
              color: view === v.key ? '#FF7A45' : '#78716c', borderBottom: view === v.key ? '2px solid #FF7A45' : '2px solid transparent',
            }}>
            {v.label}
          </button>
        ))}
      </div>

      {view === 'before_po' && <BeforePOPendingList />}
      {view === 'all' && <POTrackingList />}
    </div>
  )
}
