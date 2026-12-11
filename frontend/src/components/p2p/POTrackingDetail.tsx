'use client'

// Side detail of one purchase order in PO Tracking: Items · Receipts · Approval · Documents · Timeline.
// Reuses what already exists — the PO itself, its history report, the GRN list, the central
// ApprovalPanel and the managed Word document — nothing is stored or computed twice here.
import { useEffect, useMemo, useRef, useState } from 'react'
import { createPortal } from 'react-dom'
import { useRouter } from 'next/navigation'
import { approvalsApi, goodsReceiptsApi, p2pApi, poReportsApi, poTermsApi, purchaseOrdersApi } from '@/lib/api'
import { P2PGoodsReceipt, P2PPurchaseOrder } from '@/types'
import { BORDER, GLASS, SHADOWS, TEXT, Z } from '@/lib/theme'
import { useEscapeKey } from '@/hooks/useEscapeKey'
import { useFocusTrap } from '@/components/shared/useFocusTrap'
import { formatDate } from '@/lib/format'
import { extractErrorMessages } from '@/lib/validation'
import { useCan } from '@/lib/permissions'
import { recordPath } from '@/lib/recordRef'
import { RowCount, smallSecondaryBtnStyle, smallPrimaryBtnStyle, Pill } from '@/components/shared/ui'
import ApprovalPanel from '@/components/shared/ApprovalPanel'
import ManagedDocumentPanel from '@/components/shared/ManagedDocumentPanel'
import { StatusCell, TrackRow, money } from '@/components/p2p/POTrackingShared'
import PoAccountsSection from '@/components/p2p/PoAccountsSection'
import PoVendorActions from '@/components/p2p/PoVendorActions'
import PoNo, { poDisplay, poLabel } from '@/components/p2p/PoNo'
import ReuploadTallyPoDialog from '@/components/p2p/ReuploadTallyPoDialog'
import AdminReplaceTallyDialog from '@/components/p2p/AdminReplaceTallyDialog'
import PoFiles from '@/components/p2p/PoFiles'
import RecordLink, { RECORD_BASE } from '@/components/p2p/RecordLink'

type Tab = 'items' | 'receipts' | 'approval' | 'accounts' | 'documents' | 'timeline'
type HistoryEvent = { type: string; label: string; document_number: string; date: string | null; status?: string | null; quantity?: number }
type History = { lines: { po_item_id: number; item_name: string; unit?: string | null; summary?: { delivered_qty: number; open_qty: number } | null; events: HistoryEvent[] }[] }
type Ev = { at: string; label: string; detail?: string; hex: string }

const th: React.CSSProperties = { textAlign: 'left', padding: '8px 10px', fontSize: 11, fontWeight: 600, letterSpacing: '.04em', textTransform: 'uppercase', color: TEXT.muted, whiteSpace: 'nowrap' }
const td: React.CSSProperties = { padding: '8px 10px', fontSize: 12.5, color: TEXT.secondary, borderTop: `1px solid ${BORDER.light}` }
const note: React.CSSProperties = { fontSize: 12.5, color: TEXT.muted, margin: 0 }
const errBox: React.CSSProperties = { padding: '10px 14px', marginBottom: 12, borderRadius: 10, background: 'rgba(220,38,38,0.08)', border: '1px solid rgba(220,38,38,0.2)', color: '#b91c1c', fontSize: 13 }
const GRN_HEX: Record<string, string> = { draft: '#f59e0b', completed: '#16a34a', reversed: '#94a3b8' }
const GRN_LABEL: Record<string, string> = { draft: 'In inspection', completed: 'Completed', reversed: 'Reversed' }
const NUM_COLS = new Set(['Ordered', 'Delivered', 'Open', 'Invoiced', 'To invoice', 'Line total', 'Received', 'Accepted'])
const thFor = (h: string): React.CSSProperties => (NUM_COLS.has(h) ? { ...th, textAlign: 'right' } : th)
const num: React.CSSProperties = { ...td, textAlign: 'right', fontVariantNumeric: 'tabular-nums', whiteSpace: 'nowrap' }
const EVENT_HEX: Record<string, string> = { grn: '#2563eb', rtv: '#dc2626', invoice: '#16a34a', service_entry: '#7c3aed' }

const msg = (err: unknown, fallback: string) => extractErrorMessages(err, fallback).join(' ')

export default function POTrackingDetail({ row, narrow, onClose, onChanged }: {
  /** A PO row (kind 'po'): po_id / po_id_ref / po_number are set. */
  row: TrackRow; narrow: boolean; onClose: () => void
  /** Accounts closed the PO or asked to reopen: the parent reloads the list. */
  onChanged?: () => void
}) {
  const router = useRouter()
  const { can, canFeature, user } = useCan()
  const poId = row.po_id as number
  const poRef = row.po_id_ref || ''
  const poNumber = row.po_number || ''
  /** Tally number first, portal number in brackets (owner, 2026-12-07) - for titles and messages. */
  const poText = poLabel(row.po_number, row.tally_po_number)
  const [tab, setTab] = useState<Tab>('items')
  const [po, setPo] = useState<P2PPurchaseOrder | null>(null)
  const [poError, setPoError] = useState('')
  const [history, setHistory] = useState<History | null>(null)
  const [historyError, setHistoryError] = useState('')
  const [grns, setGrns] = useState<P2PGoodsReceipt[] | null>(null)
  const [grnError, setGrnError] = useState('')
  const [grnTry, setGrnTry] = useState(0)
  // Approval steps of this PO (to tell "approved before the workflow existed" from "steps shown above").
  const [hasSteps, setHasSteps] = useState<boolean | null>(null)
  const [events, setEvents] = useState<Ev[] | null>(null)
  const [eventsNote, setEventsNote] = useState('')
  const seeDocument = canFeature('p2p', 'purchase_orders', 'po_document', 'view')
  const canOpenGrn = can('store', 'grn', 'view')
  // A corrected upload replaces the PO's document and lines: needs Create and Edit on Purchase Orders.
  const canReupload = can('p2p', 'purchase_orders', 'create') && can('p2p', 'purchase_orders', 'edit')
  const [reuploadOpen, setReuploadOpen] = useState(false)
  // Admin only (owner, 2026-12-10): replace a wrong Tally PO on an approved PO, with remarks.
  const APPROVED_STAGES = ['approved', 'with_vendor', 'partly_received', 'received', 'short_closed', 'closed']
  const canAdminReplace = user?.role === 'admin' && APPROVED_STAGES.includes(row.stage) && !!po?.document_filename
  const [replaceOpen, setReplaceOpen] = useState(false)
  const [replaceNote, setReplaceNote] = useState('')

  // The parent mounts this per PO (key = po_id), so every opened row starts clean.
  useEffect(() => {
    let live = true
    purchaseOrdersApi.get(poId).then((d) => live && setPo(d)).catch((e) => live && setPoError(msg(e, `Could not load purchase order ${poText}.`)))
    poReportsApi.history(poId).then((d) => live && setHistory(d)).catch((e) => live && setHistoryError(msg(e, 'Could not load the delivery history of this PO.')))
    return () => { live = false }
  }, [poId, poNumber, poText, row.stage])

  useEscapeKey(narrow, onClose)
  // Drawer: shared focus trap (focuses Close on open, keeps Tab inside, returns focus to the opener).
  const drawerRef = useRef<HTMLDivElement>(null)
  useFocusTrap(narrow, drawerRef, { initial: '[data-po-close]' })

  useEffect(() => {
    if (tab !== 'receipts' || grns !== null || !canOpenGrn) return
    setGrnError('')
    goodsReceiptsApi.list({ purchase_order_id: poId }).then(setGrns)
      .catch((e) => setGrnError(msg(e, 'Could not load the goods receipts of this PO.')))
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [tab, grns, poId, grnTry])

  useEffect(() => {
    if (tab !== 'approval' || row.stage === 'draft' || row.stage === 'buyer_terms' || row.stage === 'reupload' || hasSteps !== null) return
    let live = true
    approvalsApi.entity('p2p_purchase_order', poId)
      .then((a) => { if (live) setHasSteps([...a.history, ...(a.current ? [a.current] : [])].some((r) => r.steps.length > 0)) })
      .catch(() => { if (live) setHasSteps(true) }) // unknown: don't claim the PO predates the workflow
    return () => { live = false }
  }, [tab, poId, row.stage, hasSteps])

  useEffect(() => {
    if (tab !== 'timeline' || events !== null || !po || (!history && !historyError)) return
    let live = true
    const notes: string[] = []
    Promise.allSettled([approvalsApi.entity('p2p_purchase_order', poId), row.p2p_request_id ? p2pApi.getAuditTrail(row.p2p_request_id) : Promise.resolve([])])
      .then(([appr, audit]) => {
        if (!live) return
        const out: Ev[] = []
        if (po.created_at) out.push({ at: po.created_at, label: 'PO drafted', detail: po.created_by_name ? `by ${po.created_by_name}` : undefined, hex: '#94a3b8' })
        if (appr.status === 'fulfilled') {
          const all = [...appr.value.history.slice().reverse(), ...(appr.value.current ? [appr.value.current] : [])]
          for (const r of all) {
            out.push({ at: r.submitted_at, label: r.revision > 1 ? `Sent for approval again (#${r.revision})` : 'Sent for approval', detail: r.requester_name ? `by ${r.requester_name}` : undefined, hex: '#f59e0b' })
            for (const s of r.steps) if (s.decided_at) {
              const verb = s.status === 'approved' ? 'approved' : s.status === 'rejected' ? 'rejected' : s.status === 'returned' ? 'returned it' : s.status
              out.push({ at: s.decided_at, label: `${s.stage_name}: ${verb}`, detail: [s.decided_by_name || s.approver_name, s.comment ? `"${s.comment}"` : ''].filter(Boolean).join(' — '), hex: s.status === 'approved' ? '#16a34a' : '#dc2626' })
            }
          }
        } else notes.push(msg(appr.reason, 'The approval steps could not be loaded.'))
        if (audit.status === 'fulfilled') {
          for (const a of audit.value as { action: string; summary: string; performed_at: string | null }[]) {
            if (a.performed_at && (a.summary?.includes(poNumber) || (!!row.tally_po_number && a.summary?.includes(row.tally_po_number)) || a.action === 'short_closed' || a.action === 'closed')) {
              out.push({ at: a.performed_at, label: a.action === 'short_closed' ? 'Requisition short-closed' : a.action === 'closed' ? 'Requisition closed' : 'Requisition note', detail: a.summary, hex: '#64748b' })
            }
          }
        } else notes.push(msg(audit.reason, 'The requisition history could not be loaded.'))
        for (const l of history?.lines || []) for (const e of l.events) if (e.date) {
          out.push({ at: e.date, label: `${e.label} ${e.document_number}`, detail: `${l.item_name}: ${e.quantity}${l.unit ? ` ${l.unit}` : ''}${e.status ? ` · ${e.type === 'grn' ? GRN_LABEL[e.status] || e.status : e.status}` : ''}`, hex: EVENT_HEX[e.type] || '#6b7280' })
        }
        out.sort((x, y) => new Date(x.at).getTime() - new Date(y.at).getTime())
        setEvents(out)
        setEventsNote(notes.join(' '))
      })
    return () => { live = false }
  }, [tab, events, po, history, historyError, poId, poNumber, row.tally_po_number, row.p2p_request_id])

  const summaryByItem = useMemo(() => {
    const m = new Map<number, { delivered_qty: number; open_qty: number }>()
    for (const l of history?.lines || []) if (l.summary) m.set(l.po_item_id, l.summary)
    return m
  }, [history])

  const tabs: { key: Tab; label: string }[] = [
    { key: 'items', label: 'Items' }, { key: 'receipts', label: 'Receipts' }, { key: 'approval', label: 'Approval' },
    ...(row.handoff_id != null ? [{ key: 'accounts' as const, label: 'Accounts' }] : []),
    ...(seeDocument ? [{ key: 'documents' as const, label: 'Documents' }] : []), { key: 'timeline', label: 'Timeline' },
  ]
  const showPrices = row.total_value != null
  const reqHref = row.p2p_request_id ? `${recordPath('/dashboard/p2p', row, 'p2p_request_id')}?from=po-approval&po=${encodeURIComponent(poRef)}` : null

  const body = (
    <div data-tour="p2p-pot-detail" style={{ display: 'flex', flexDirection: 'column', minHeight: 0, height: '100%' }}>
      <div style={{ padding: '16px 18px 0' }}>
        <div style={{ display: 'flex', justifyContent: 'space-between', gap: 10, flexWrap: 'wrap', alignItems: 'flex-start' }}>
          <div style={{ minWidth: 0 }}>
            <div style={{ display: 'flex', gap: 8, alignItems: 'center', flexWrap: 'wrap' }}>
              <span style={{ fontSize: 16, fontWeight: 700, color: TEXT.heading }}><PoNo po={row.po_number} tally={row.tally_po_number} /></span>
              <StatusCell row={row} />
            </div>
            <p style={{ ...note, marginTop: 4 }}>
              {row.vendor_name || 'No vendor'} · PO date {formatDate(row.po_date)} · due {row.expected_delivery ? formatDate(row.expected_delivery) : 'not set'}
            </p>
            {(row.p2p_number || row.purpose_label) && (
              <p style={{ ...note, marginTop: 2 }}>
                {row.p2p_number ? `Requisition ${row.p2p_number}` : ''}{row.purpose_label ? `${row.p2p_number ? ' · ' : ''}${row.purpose_label}` : ''}{row.charged_to ? ` · ${row.charged_to}` : ''}
              </p>
            )}
          </div>
          <button type="button" data-po-close onClick={onClose} style={{ ...smallSecondaryBtnStyle, flex: 'none' }}>Close</button>
        </div>
        <div style={{ display: 'flex', gap: 8, margin: '12px 0 4px', flexWrap: 'wrap' }}>
          {reqHref && <button type="button" style={smallSecondaryBtnStyle} onClick={() => router.push(reqHref)}>Open requisition &amp; this PO</button>}
          {/* Uploaded Tally PO: Terms pages, Download PO + terms, Send to vendor (owner, 2026-12-01). */}
          <PoVendorActions poId={poId} poNumber={poNumber} tallyPoNumber={row.tally_po_number} refreshKey={row.stage} onSent={() => onChanged?.()} onChanged={() => onChanged?.()} />
          {/* Returned for a mistake in the Tally PO (2026-12-02): Accounts upload the corrected one; the PO number stays. */}
          {row.stage === 'reupload' && canReupload && (
            <button type="button" data-tour="p2p-pot-reupload" disabled={!po?.rfq_id} onClick={() => setReuploadOpen(true)} style={{ ...smallPrimaryBtnStyle, opacity: po?.rfq_id ? 1 : 0.55, cursor: po?.rfq_id ? 'pointer' : 'not-allowed' }}
              title={po?.rfq_id ? 'Upload the corrected Tally PO (number and PDF); the PO then goes to the purchaser for the terms pages' : poError || 'Loading the PO…'}>Upload corrected Tally PO</button>
          )}
          {canAdminReplace && (
            <button type="button" data-tour="p2p-pot-admin-replace" onClick={() => setReplaceOpen(true)} style={smallSecondaryBtnStyle}
              title="Admin only: the approved PO has the wrong Tally PO - replace its number and PDF, with remarks">Replace Tally PO</button>
          )}
        </div>
        {replaceNote && <p role="status" style={{ ...note, color: '#15803d', margin: '4px 0' }}>{replaceNote}</p>}
        <div role="tablist" aria-label="Purchase order details" style={{ display: 'flex', flexWrap: 'wrap', gap: 2, borderBottom: `1px solid ${BORDER.light}` }}>
          {tabs.map((t) => (
            <button key={t.key} type="button" role="tab" aria-selected={tab === t.key} onClick={() => setTab(t.key)}
              style={{ padding: '8px 12px', marginBottom: -1, border: 'none', background: 'transparent', cursor: 'pointer', fontSize: 13, fontWeight: 600, whiteSpace: 'nowrap',
                color: tab === t.key ? '#C2410C' : '#78716c', borderBottom: tab === t.key ? '2px solid #FF7A45' : '2px solid transparent' }}>{t.label}</button>
          ))}
        </div>
      </div>

      <div style={{ padding: '14px 18px 18px', overflow: 'auto', flex: 1, minHeight: 0 }}>
        {poError && <div role="alert" style={errBox}>{poError}</div>}
        {tab === 'items' && (
          <>
            {historyError && <p style={{ ...note, marginBottom: 10 }}>Delivered / open quantities are not shown: {historyError}</p>}
            {!po && !poError && <p role="status" style={note}>Loading…</p>}
            {po && po.items.length === 0 && <p style={note}>This purchase order has no lines.</p>}
            {po && po.items.length > 0 && (
              <div style={{ overflow: 'auto' }}>
                <table style={{ width: '100%', borderCollapse: 'collapse', minWidth: 560 }}>
                  <thead><tr>{['Item', 'Ordered', ...(history ? ['Delivered', 'Open'] : []), 'Invoiced', 'To invoice', ...(showPrices ? ['Line total'] : [])].map((h, i) => <th key={h} style={thFor(h)}>{h}{i === 0 && <RowCount count={po.items.length} />}</th>)}</tr></thead>
                  <tbody>
                    {po.items.map((it) => {
                      const s = summaryByItem.get(it.id)
                      return (
                        <tr key={it.id}>
                          <td style={{ ...td, color: TEXT.body }}>{it.item_code ? <strong style={{ color: TEXT.heading }}><RecordLink base={RECORD_BASE.item} row={it} idKey="store_item_id" allowed={can('store', 'items', 'view')} title="Open the item" style={{ color: TEXT.heading, fontWeight: 700 }}>{it.item_code}</RecordLink> — </strong> : null}{it.item_name}</td>
                          <td style={num}>{it.quantity.toLocaleString('en-IN')} {it.unit || ''}</td>
                          {history && <td style={num}>{s ? s.delivered_qty.toLocaleString('en-IN') : '—'}</td>}
                          {history && <td style={{ ...num, fontWeight: 700, color: s && s.open_qty > 0 && row.stage !== 'short_closed' ? '#d97706' : '#16a34a' }}>{s ? (row.stage === 'short_closed' ? `${s.open_qty} written off` : s.open_qty) : '—'}</td>}
                          <td style={num}>{it.invoiced_qty != null ? it.invoiced_qty.toLocaleString('en-IN', { maximumFractionDigits: 3 }) : '—'}</td>
                          <td style={{ ...num, fontWeight: 700, color: it.to_invoice_qty != null && it.to_invoice_qty > 0 ? '#d97706' : TEXT.secondary }}>{it.to_invoice_qty != null ? it.to_invoice_qty.toLocaleString('en-IN', { maximumFractionDigits: 3 }) : '—'}</td>
                          {showPrices && <td style={num}>{it.line_total != null ? money(it.line_total) : '—'}</td>}
                        </tr>
                      )
                    })}
                  </tbody>
                </table>
              </div>
            )}
          </>
        )}

        {tab === 'receipts' && !canOpenGrn && (
          <p style={note}>The goods receipts of this PO are not shown because your role has no View on Store › GRN. Ask an admin to add it in Organization › Role &amp; Permissions.</p>
        )}

        {tab === 'receipts' && canOpenGrn && (
          <>
            {grnError && (
              <div role="alert" style={{ ...errBox, display: 'flex', gap: 12, alignItems: 'center', justifyContent: 'space-between' }}>
                <span>{grnError}</span>
                <button type="button" style={smallSecondaryBtnStyle} onClick={() => { setGrnError(''); setGrnTry((x) => x + 1) }}>Try again</button>
              </div>
            )}
            {!grns && !grnError && <p role="status" style={note}>Loading…</p>}
            {grns && grns.length === 0 && <p style={note}>Nothing has been received against this PO yet.</p>}
            {grns && grns.length > 0 && (
              <div style={{ overflow: 'auto' }}>
                <table style={{ width: '100%', borderCollapse: 'collapse', minWidth: 420 }}>
                  <thead><tr>{['Goods receipt', 'Date', 'Status', 'Received', 'Accepted', 'Vendor invoice'].map((h, i) => <th key={h} style={thFor(h)}>{h}{i === 0 && <RowCount count={grns.length} />}</th>)}</tr></thead>
                  <tbody>
                    {grns.map((g) => (
                      <tr key={g.id} onClick={canOpenGrn ? () => router.push(recordPath(RECORD_BASE.grn, g)) : undefined} style={canOpenGrn ? { cursor: 'pointer' } : undefined}>
                        <td style={{ ...td, fontWeight: 600, color: TEXT.body, whiteSpace: 'nowrap' }}>
                          <RecordLink base={RECORD_BASE.grn} row={g} allowed={canOpenGrn} title={`Open ${g.grn_number}`}>{g.grn_number}</RecordLink>
                        </td>
                        <td style={{ ...td, whiteSpace: 'nowrap' }}>{formatDate(g.received_date)}</td>
                        <td style={td}><Pill label={GRN_LABEL[g.status] || g.status} hex={GRN_HEX[g.status] || '#64748b'} /></td>
                        <td style={num}>{g.items.reduce((a, i) => a + (i.received_quantity || 0), 0).toLocaleString('en-IN')}</td>
                        <td style={num}>{g.status === 'draft' ? '—' : g.items.reduce((a, i) => a + (i.accepted_quantity || 0), 0).toLocaleString('en-IN')}</td>
                        <td style={td}>{g.vendor_invoice_number || '—'}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}
          </>
        )}

        {tab === 'approval' && (
          row.stage === 'buyer_terms' || row.stage === 'reupload'
            ? <>
                <p style={note}>{row.stage === 'buyer_terms'
                  ? "Waiting for the purchaser's terms pages — saving them sends this PO for approval."
                  : 'Returned in approval for a mistake in the Tally PO — Accounts upload a corrected one, then the purchaser checks the terms pages.'}</p>
                <ApprovalPanel entityType="p2p_purchase_order" entityId={poId} title={`Earlier approval of ${poText}`} />
              </>
          : row.stage === 'draft'
            ? <p style={note}>This PO is still a draft — it has not been sent for approval.</p>
            : <>
                <ApprovalPanel entityType="p2p_purchase_order" entityId={poId} title={`Approval of ${poText}`} />
                {hasSteps === false && <p style={note}>No approval steps are recorded: this PO was approved before the approval workflow was introduced.</p>}
              </>
        )}

        {tab === 'accounts' && row.handoff_id != null && (
          <PoAccountsSection handoffId={row.handoff_id} handoffRef={row.handoff_id_ref} poId={poId} onChanged={() => onChanged?.()} />
        )}

        {tab === 'documents' && seeDocument && po?.document_filename && (
          // The uploaded Tally PO: "PO" and "PO + terms", each to view or download (owner, 2026-12-09).
          <PoFiles fileBase={`PO-${poDisplay(po.po_number, po.tally_po_number)}`.replace(/[^A-Za-z0-9._-]+/g, '-')}
            getBlob={(withTerms) => poTermsApi.pdf(po.id, withTerms)}
            approved={['approved', 'with_vendor', 'partly_received', 'received', 'short_closed', 'closed'].includes(row.stage)} />
        )}
        {tab === 'documents' && seeDocument && (
          po
            ? po.document_filename ? null : <ManagedDocumentPanel entityType="p2p_purchase_order" entityId={po.id} revision={po.revision ?? 0} canModify={false}
                recordLabel="purchase order" downloadName={`PO-${poDisplay(po.po_number, po.tally_po_number)}`.replace(/[^A-Za-z0-9._-]+/g, '-')} />
            : <p style={note}>{poError ? 'The document cannot be shown because the PO did not load.' : 'Loading…'}</p>
        )}

        {tab === 'timeline' && (
          <>
            {eventsNote && <p style={{ ...note, marginBottom: 10 }}>Some steps are missing: {eventsNote}</p>}
            {!events && !poError && <p role="status" style={note}>Loading…</p>}
            {events && events.length === 0 && <p style={note}>Nothing has happened on this PO yet.</p>}
            {events && events.map((e, i) => (
              <div key={i} style={{ display: 'flex', gap: 10, marginBottom: 10 }}>
                <span style={{ width: 10, height: 10, borderRadius: '50%', background: e.hex, marginTop: 5, flex: 'none' }} />
                <div style={{ minWidth: 0 }}>
                  <div style={{ fontSize: 13, fontWeight: 600, color: TEXT.heading }}>{e.label} <span style={{ fontWeight: 400, color: TEXT.muted }}>· {formatDate(e.at)}</span></div>
                  {e.detail && <div style={{ fontSize: 12.5, color: TEXT.secondary, overflowWrap: 'anywhere' }}>{e.detail}</div>}
                </div>
              </div>
            ))}
          </>
        )}
      </div>
      {reuploadOpen && po?.rfq_id && (
        <ReuploadTallyPoDialog poId={poId} rfqId={po.rfq_id} poNumber={poText} currentTallyNo={po.external_ref}
          onClose={() => setReuploadOpen(false)} onDone={() => { setReuploadOpen(false); onChanged?.() }} />
      )}
      {replaceOpen && po && (
        <AdminReplaceTallyDialog poId={poId} poNumber={poText} currentTallyNo={po.external_ref}
          onClose={() => setReplaceOpen(false)}
          onDone={(wasSent) => {
            setReplaceOpen(false)
            setReplaceNote(wasSent
              ? 'Tally PO replaced. This PO had already gone to the vendor - send the corrected PO to the vendor again.'
              : 'Tally PO replaced. The purchaser, Accounts and the approvers have been told.')
            purchaseOrdersApi.get(poId).then(setPo).catch(() => { /* the list reload below shows the new number */ })
            onChanged?.()
          }} />
      )}
    </div>
  )

  if (narrow) {
    if (typeof document === 'undefined') return null
    // Phones / small laptops: a drawer over the page (portaled — the glass cards would clip a fixed overlay).
    return createPortal(
      <div role="dialog" aria-modal="true" aria-label={`Purchase order ${poText}`} style={{ position: 'fixed', inset: 0, zIndex: Z.sheet, background: 'rgba(28,25,23,0.35)', display: 'flex', justifyContent: 'flex-end' }}>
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
