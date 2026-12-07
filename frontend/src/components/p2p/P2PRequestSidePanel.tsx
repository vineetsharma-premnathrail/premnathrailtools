'use client'

// Side detail of one purchase requisition in the requisition list (owner, 2026-11-30): the same split view as
// Purchase Orders › Tracking. Items · Approval · Purchase orders · Timeline. Reuses the list row (its lines and
// per-line status, RFQ and PO numbers come with the list - no Purchase Orders permission needed), the central ApprovalPanel and
// the requisition's audit trail.
import { useEffect, useRef, useState } from 'react'
import { createPortal } from 'react-dom'
import { useRouter } from 'next/navigation'
import { p2pApi } from '@/lib/api'
import { AuditEntry, P2PRequest } from '@/types'
import { BORDER, GLASS, SHADOWS, TEXT, Z } from '@/lib/theme'
import { useEscapeKey } from '@/hooks/useEscapeKey'
import { useFocusTrap } from '@/components/shared/useFocusTrap'
import { formatDate } from '@/lib/format'
import { extractErrorMessages } from '@/lib/validation'
import { useCan } from '@/lib/permissions'
import { priorityLabel } from '@/lib/priority'
import { purposeLabel } from '@/lib/p2pPurpose'
import { RowCount, smallSecondaryBtnStyle, Pill } from '@/components/shared/ui'
import ApprovalPanel from '@/components/shared/ApprovalPanel'
import RecordLink, { RECORD_BASE } from '@/components/p2p/RecordLink'
import PoNo, { poLabel } from '@/components/p2p/PoNo'

type Tab = 'items' | 'approval' | 'orders' | 'timeline'

const th: React.CSSProperties = { textAlign: 'left', padding: '8px 10px', fontSize: 11, fontWeight: 600, letterSpacing: '.04em', textTransform: 'uppercase', color: TEXT.muted, whiteSpace: 'nowrap' }
const td: React.CSSProperties = { padding: '8px 10px', fontSize: 12.5, color: TEXT.secondary, borderTop: `1px solid ${BORDER.light}`, verticalAlign: 'top' }
const num: React.CSSProperties = { ...td, textAlign: 'right', fontVariantNumeric: 'tabular-nums', whiteSpace: 'nowrap' }
const note: React.CSSProperties = { fontSize: 12.5, color: TEXT.muted, margin: 0 }
const errBox: React.CSSProperties = { padding: '10px 14px', marginBottom: 12, borderRadius: 10, background: 'rgba(220,38,38,0.08)', border: '1px solid rgba(220,38,38,0.2)', color: '#b91c1c', fontSize: 13 }

const LINE_FULFILLMENT_LABELS: Record<string, string> = {
  pending: 'Awaiting Decision', stock_issued: 'Issued from Stock', sent_to_procurement: 'In Procurement',
}
const LINE_FULFILLMENT_HEX: Record<string, string> = {
  pending: '#f59e0b', stock_issued: '#22c55e', sent_to_procurement: '#3b82f6',
}
const PO_STATUS_LABEL: Record<string, string> = {
  draft: 'Draft', issued: 'With vendor', acknowledged: 'Acknowledged', partially_fulfilled: 'Partly received',
  fulfilled: 'Received', cancelled: 'Cancelled',
}
const PO_STATUS_HEX: Record<string, string> = {
  draft: '#94a3b8', issued: '#2563eb', acknowledged: '#0ea5e9', partially_fulfilled: '#d97706', fulfilled: '#16a34a', cancelled: '#94a3b8',
}

export default function P2PRequestSidePanel({ pr, status, progressHex, narrow, detailHref, onClose }: {
  pr: P2PRequest
  /** The status the list shows for this requisition (its own status, or the buying progress once approved). */
  status: { label: string; hex: string; title?: string }
  /** Badge colours of the per-line buying states (same as the list). */
  progressHex: Record<string, string>
  narrow: boolean
  detailHref: string
  onClose: () => void
}) {
  const router = useRouter()
  const { can, canFeature } = useCan()
  const viaPrTab = can('p2p', 'purchase_requisitions', 'view')
  const seeHistory = !viaPrTab || canFeature('p2p', 'purchase_requisitions', 'history', 'view')
  const [tab, setTab] = useState<Tab>('items')
  const [audit, setAudit] = useState<AuditEntry[] | null>(null)
  const [auditError, setAuditError] = useState('')

  useEscapeKey(narrow, onClose)
  const drawerRef = useRef<HTMLDivElement>(null)
  useFocusTrap(narrow, drawerRef, { initial: '[data-pr-close]' })

  // The parent mounts this per requisition (key = id), so each tab loads once, when it is first opened.
  useEffect(() => {
    if (tab !== 'timeline' || !seeHistory || audit !== null || auditError) return
    let live = true
    p2pApi.getAuditTrail(pr.id)
      .then((d: AuditEntry[]) => { if (live) setAudit([...d].reverse()) })
      .catch((e) => { if (live) setAuditError(extractErrorMessages(e, 'Could not load the history of this requisition.').join(' ')) })
    return () => { live = false }
  }, [tab, seeHistory, audit, auditError, pr.id])

  const lines = pr.items || []
  const rfqs = pr.rfq_refs || []
  const pos = pr.po_refs || []
  const tabs: { key: Tab; label: string }[] = [
    { key: 'items', label: 'Items' }, { key: 'approval', label: 'Approval' },
    { key: 'orders', label: 'RFQ & PO' }, { key: 'timeline', label: 'Timeline' },
  ]
  const facts = [
    pr.request_date ? `Raised ${formatDate(pr.request_date)}` : '',
    pr.required_date ? `needed by ${formatDate(pr.required_date)}` : '',
    pr.priority ? priorityLabel(pr.priority) : '',
  ].filter(Boolean).join(' · ')
  const charged = [pr.purpose ? purposeLabel(pr.purpose) : '', pr.project_label || ''].filter(Boolean).join(' · ')
  const projectOf = (projectInhouse?: string) => (projectInhouse === 'Project' ? (pr.project_label || 'Project') : (projectInhouse || '—'))

  const body = (
    <div data-tour="p2p-list-detail" style={{ display: 'flex', flexDirection: 'column', minHeight: 0, height: '100%' }}>
      <div style={{ padding: '16px 18px 0' }}>
        <div style={{ display: 'flex', justifyContent: 'space-between', gap: 10, flexWrap: 'wrap', alignItems: 'flex-start' }}>
          <div style={{ minWidth: 0 }}>
            <div style={{ display: 'flex', gap: 8, alignItems: 'center', flexWrap: 'wrap' }}>
              <span style={{ fontSize: 16, fontWeight: 700, color: TEXT.heading }}>{pr.p2p_number}</span>
              <Pill label={status.label} hex={status.hex} title={status.title} />
            </div>
            <p style={{ ...note, marginTop: 4 }}>
              {pr.requested_by_name || 'Someone'}{pr.department ? ` (${pr.department})` : ''}{facts ? ` · ${facts}` : ''}
            </p>
            {charged && <p style={{ ...note, marginTop: 2 }}>{charged}</p>}
            {status.title && <p style={{ ...note, marginTop: 2 }}>{status.title}</p>}
          </div>
          <button type="button" data-pr-close onClick={onClose} style={{ ...smallSecondaryBtnStyle, flex: 'none' }}>Close</button>
        </div>
        <div style={{ display: 'flex', gap: 8, margin: '12px 0 4px', flexWrap: 'wrap' }}>
          <button type="button" style={smallSecondaryBtnStyle} onClick={() => router.push(detailHref)}>Open requisition</button>
        </div>
        <div role="tablist" aria-label="Requisition details" style={{ display: 'flex', flexWrap: 'wrap', gap: 2, borderBottom: `1px solid ${BORDER.light}` }}>
          {tabs.map((t) => (
            <button key={t.key} type="button" role="tab" aria-selected={tab === t.key} onClick={() => setTab(t.key)}
              style={{ padding: '8px 12px', marginBottom: -1, border: 'none', background: 'transparent', cursor: 'pointer', fontSize: 13, fontWeight: 600, whiteSpace: 'nowrap',
                color: tab === t.key ? '#C2410C' : '#78716c', borderBottom: tab === t.key ? '2px solid #FF7A45' : '2px solid transparent' }}>{t.label}</button>
          ))}
        </div>
      </div>

      <div style={{ padding: '14px 18px 18px', overflow: 'auto', flex: 1, minHeight: 0 }}>
        {tab === 'items' && (
          lines.length === 0 ? <p style={note}>This requisition has no lines.</p> : (
            <div style={{ overflow: 'auto' }}>
              <table style={{ width: '100%', borderCollapse: 'collapse', minWidth: 400 }}>
                <thead><tr>
                  <th style={th}>Item<RowCount count={lines.length} /></th>
                  <th style={{ ...th, textAlign: 'right' }}>Qty</th>
                  <th style={th}>Status</th>
                </tr></thead>
                <tbody>
                  {lines.map((it) => (
                    <tr key={it.id}>
                      <td style={{ ...td, color: TEXT.body }}>
                        {it.item_code ? <strong style={{ color: TEXT.heading }}><RecordLink base={RECORD_BASE.item} row={it} idKey="store_item_id" allowed={can('store', 'items', 'view')} title="Open the item" style={{ color: TEXT.heading, fontWeight: 700 }}>{it.item_code}</RecordLink> — </strong> : null}{it.item_name}
                        <div style={{ fontSize: 11.5, color: TEXT.muted, marginTop: 2 }}>
                          {[projectOf(it.project_inhouse), it.category, it.buyer_name || pr.assigned_buyer_name, it.ship_to ? `Ship to ${it.ship_to}` : ''].filter(Boolean).join(' · ')}
                        </div>
                        {((it.rfq_numbers || []).length > 0 || (it.po_numbers || []).length > 0) && (
                          <div style={{ fontSize: 11.5, color: TEXT.secondary, marginTop: 2, fontWeight: 600 }}>
                            {[...(it.rfq_numbers || []), ...(it.po_numbers || []).map((n, i) => poLabel(n, it.tally_po_numbers?.[i]))].join(' · ')}
                          </div>
                        )}
                      </td>
                      <td style={num}>{it.quantity.toLocaleString('en-IN')} {it.unit || ''}</td>
                      <td style={td}>
                        {it.progress_state && it.progress_label
                          ? <Pill label={it.progress_label} hex={progressHex[it.progress_state] || '#64748b'} />
                          : <Pill label={LINE_FULFILLMENT_LABELS[it.fulfillment_status] || it.fulfillment_status} hex={LINE_FULFILLMENT_HEX[it.fulfillment_status] || '#64748b'} />}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )
        )}

        {tab === 'approval' && (
          pr.status === 'draft'
            ? <p style={note}>This requisition is still a draft — it has not been sent for approval.</p>
            : <ApprovalPanel entityType="p2p_request" entityId={pr.id} title={`Approval of ${pr.p2p_number}`}
                forbiddenNote="The approval steps of this requisition are shown only to its requester, its approvers and people whose data access covers it." />
        )}

        {tab === 'orders' && (
          <>
            <h3 style={{ fontSize: 13, fontWeight: 700, color: TEXT.heading, margin: '0 0 6px' }}>RFQ</h3>
            {rfqs.length === 0
              ? <p style={{ ...note, marginBottom: 16 }}>{pr.status === 'approved' || pr.status === 'po_raised' ? 'No RFQ yet — the purchaser has not asked vendors for quotes.' : 'No RFQ — quotes are asked for once the requisition is approved.'}</p>
              : (
                <table style={{ width: '100%', borderCollapse: 'collapse', marginBottom: 16 }}>
                  <thead><tr><th style={th}>RFQ<RowCount count={rfqs.length} /></th><th style={th}>Started</th><th style={th}>Status</th></tr></thead>
                  <tbody>
                    {rfqs.map((r) => (
                      <tr key={r.rfq_number}>
                        <td style={{ ...td, fontWeight: 600, color: TEXT.heading, whiteSpace: 'nowrap' }}>{r.rfq_number}</td>
                        <td style={{ ...td, whiteSpace: 'nowrap' }}>{r.created_at ? formatDate(r.created_at) : '—'}</td>
                        <td style={td}><Pill label={r.status === 'locked' ? 'Quotes closed' : 'Collecting quotes'} hex={r.status === 'locked' ? '#0ea5e9' : '#6366f1'} /></td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              )}
            <h3 style={{ fontSize: 13, fontWeight: 700, color: TEXT.heading, margin: '0 0 6px' }}>Purchase orders</h3>
            {pos.length === 0
              ? <p style={note}>No purchase order yet. A PO appears here once Accounts make it.</p>
              : (
                <div style={{ overflow: 'auto' }}>
                  <table style={{ width: '100%', borderCollapse: 'collapse', minWidth: 400 }}>
                    <thead><tr><th style={th}>PO<RowCount count={pos.length} /></th><th style={th}>Vendor</th><th style={th}>Due</th><th style={th}>Status</th></tr></thead>
                    <tbody>
                      {pos.map((p) => (
                        <tr key={p.po_number}>
                          <td style={{ ...td, fontWeight: 600, color: TEXT.heading, whiteSpace: 'nowrap' }}>
                            <PoNo po={p.po_number} tally={p.tally_po_number} stacked />
                            {p.po_date && <div style={{ fontSize: 11.5, fontWeight: 400, color: TEXT.muted }}>{formatDate(p.po_date)}</div>}
                          </td>
                          <td style={td}>{p.vendor_name || '—'}</td>
                          <td style={{ ...td, whiteSpace: 'nowrap' }}>{p.expected_delivery ? formatDate(p.expected_delivery) : '—'}</td>
                          <td style={td}><Pill label={PO_STATUS_LABEL[p.status] || p.status} hex={PO_STATUS_HEX[p.status] || '#64748b'} /></td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              )}
          </>
        )}

        {tab === 'timeline' && (
          !seeHistory
            ? <p style={note}>The history of this requisition is not shown because your role has no View on its History section. Ask an admin to add it in Organization › Role &amp; Permissions.</p>
            : <>
                {auditError && <div role="alert" style={errBox}>{auditError}</div>}
                {!audit && !auditError && <p role="status" style={note}>Loading…</p>}
                {audit && audit.length === 0 && <p style={note}>Nothing has happened on this requisition yet.</p>}
                {audit && audit.map((a) => (
                  <div key={a.id} style={{ display: 'flex', gap: 10, marginBottom: 10 }}>
                    <span style={{ width: 10, height: 10, borderRadius: '50%', background: '#FF7A45', marginTop: 5, flex: 'none' }} />
                    <div style={{ minWidth: 0 }}>
                      <div style={{ fontSize: 13, fontWeight: 600, color: TEXT.heading }}>
                        {a.summary || a.action.replace(/_/g, ' ')} <span style={{ fontWeight: 400, color: TEXT.muted }}>· {a.performed_at ? formatDate(a.performed_at) : '—'}</span>
                      </div>
                      <div style={{ fontSize: 12.5, color: TEXT.secondary }}>by {a.performed_by}</div>
                    </div>
                  </div>
                ))}
              </>
        )}
      </div>
    </div>
  )

  if (narrow) {
    if (typeof document === 'undefined') return null
    // Phones / small laptops: a drawer over the page (portaled — the glass cards would clip a fixed overlay).
    return createPortal(
      <div role="dialog" aria-modal="true" aria-label={`Purchase requisition ${pr.p2p_number}`} style={{ position: 'fixed', inset: 0, zIndex: Z.sheet, background: 'rgba(28,25,23,0.35)', display: 'flex', justifyContent: 'flex-end' }}>
        <div ref={drawerRef} style={{ width: 'min(520px, 100vw)', height: '100%', background: '#fffaf5', boxShadow: '-12px 0 40px rgba(0,0,0,.18)' }}>{body}</div>
      </div>,
      document.body,
    )
  }
  return (
    <aside style={{ borderRadius: 18, background: GLASS.card, backdropFilter: GLASS.blur, WebkitBackdropFilter: GLASS.blur, border: `1px solid ${GLASS.border}`, boxShadow: SHADOWS.glass(),
      position: 'sticky', top: 12, height: 'calc(100vh - 150px)', minHeight: 420, overflow: 'hidden' }}>
      {body}
    </aside>
  )
}
