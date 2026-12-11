'use client'

import { useEffect, useState } from 'react'
import { useParams, useRouter } from 'next/navigation'
import { useRequireApp } from '@/hooks/useAuth'
import { useCan } from '@/lib/permissions'
import FileViewDownload from '@/components/shared/FileViewDownload'
import { p2pApi, rfqApi, purchaseOrdersApi, vendorsApi } from '@/lib/api'
import { rfqInvitesApi, RfqInvite, RfqInvites } from '@/lib/mmPurchasingApi'
import SearchableSelect from '@/components/erp/SearchableSelect'
import { formatDate, formatDateTime } from '@/lib/format'
import { RFQ, RFQLine, MyLineRow, P2PPurchaseOrder, ProcurementVendor } from '@/types'
import OpenListButton from '@/components/shared/OpenListButton'
import { TEXT, GLASS, SHADOWS, BORDER } from '@/lib/theme'
import { secondaryBtnStyle, primaryBtnStyle, smallSecondaryBtnStyle, RowCount, Pill, pillStyle, DetailCard, DetailSummary, DetailGroup, DetailRow, chipBtnStyle } from '@/components/shared/ui'

type RfqTab = 'details' | 'quotations' | 'accounts'
import P2PNav from '@/components/p2p/P2PNav'
import RecordLink, { RECORD_BASE } from '@/components/p2p/RecordLink'
import MessageDialog from '@/components/erp/MessageDialog'
import { extractErrorMessages } from '@/lib/validation'
import { recordHref, recordPath, refOf, useRecordId } from '@/lib/recordRef'
import InvalidRecordLink from '@/components/erp/InvalidRecordLink'
import DiscardPoDraftDialog, { DiscardPoDraftTarget } from '@/components/p2p/DiscardPoDraftDialog'
import SendToAccountsDialog from '@/components/p2p/SendToAccountsDialog'
import BackToQuotesDialog from '@/components/p2p/BackToQuotesDialog'
import ReopenRequestDialog from '@/components/p2p/ReopenRequestDialog'
import AdminRevertAwardsDialog from '@/components/p2p/AdminRevertAwardsDialog'
import RfqHandoffPanel from '@/components/p2p/RfqHandoffPanel'
import PoNo, { poLabel } from '@/components/p2p/PoNo'
import ConfirmDialog from '@/components/erp/ConfirmDialog'
import CancelRfqDialog from '@/components/p2p/CancelRfqDialog'
import { p2pRecordActionsApi } from '@/lib/p2pRecordActionsApi'
import { FormSheet, SheetSection, SheetIcon, SheetError, SHEET, sheetBtn, sheetLabel } from '@/components/shared/FormSheet'

const sectionStyle: React.CSSProperties = {
  borderRadius: 18, background: GLASS.card, backdropFilter: GLASS.blur, WebkitBackdropFilter: GLASS.blur,
  border: `1px solid ${GLASS.border}`, boxShadow: SHADOWS.glass(), padding: 20, marginBottom: 20,
}
// Where the RFQ is after the quotes (2026-11-26); null stage = an older RFQ whose PO the buyer uploads the earlier way.
const STAGE_HEX: Record<string, string> = { selection: '#d97706', sent_to_accounts: '#2563eb', po_uploaded: '#7c3aed', released: '#16a34a', closed: '#475569' }
const primaryBtn = primaryBtnStyle
const ghostBtn = secondaryBtnStyle
const RFQ_STATUS_HEX: Record<string, string> = { draft: '#f59e0b', locked: '#22c55e', cancelled: '#94a3b8' }
const RFQ_STATUS_LABELS: Record<string, string> = { draft: 'Draft', locked: 'Locked', cancelled: 'Cancelled' }
// A PO of this RFQ: draft = waiting for approval (or returned), issued / acknowledged = approved and with the vendor.
const PO_STATUS: Record<string, { label: string; hex: string }> = {
  draft: { label: 'Draft - not sent for approval', hex: '#d97706' }, issued: { label: 'Approved, with vendor', hex: '#16a34a' },
  acknowledged: { label: 'Approved, with vendor', hex: '#16a34a' }, partially_fulfilled: { label: 'Partly received', hex: '#d97706' },
  fulfilled: { label: 'Received', hex: '#16a34a' }, cancelled: { label: 'Cancelled', hex: '#94a3b8' },
}
const fmtQty = (n: number | null | undefined) => (n == null ? '—' : Number(n.toFixed(3)).toLocaleString('en-IN'))

// Emailed RFQs — per-page status maps (repo convention).
const EMAIL_STATUS_HEX: Record<RfqInvite['email_status'], string> = { sent: '#16a34a', failed: '#dc2626', pending: '#64748b' }
const QUOTE_STATUS_HEX: Record<RfqInvite['quote_status'], string> = { quoted: '#16a34a', waiting: '#d97706', overdue: '#dc2626', not_sent: '#64748b' }
const QUOTE_STATUS_LABELS: Record<RfqInvite['quote_status'], string> = { quoted: 'Quoted', waiting: 'Waiting', overdue: 'Overdue', not_sent: 'Not sent' }
const pad2 = (n: number) => String(n).padStart(2, '0')
/** DD/MM HH:mm for a send / reminder timestamp. */
function fmtStamp(iso: string | null | undefined): string {
  if (!iso) return '—'
  const d = new Date(iso)
  return isNaN(d.getTime()) ? '—' : `${pad2(d.getDate())}/${pad2(d.getMonth() + 1)} ${pad2(d.getHours())}:${pad2(d.getMinutes())}`
}
function todayIso(): string {
  const d = new Date()
  return `${d.getFullYear()}-${pad2(d.getMonth() + 1)}-${pad2(d.getDate())}`
}
const invTh: React.CSSProperties = { textAlign: 'left', padding: '8px 10px', fontSize: 11, fontWeight: 600, textTransform: 'uppercase', color: TEXT.muted, whiteSpace: 'nowrap', borderBottom: `1px solid ${BORDER.normal}` }
const invTd: React.CSSProperties = { padding: '8px 10px', fontSize: 12.5, color: TEXT.body, borderBottom: `1px solid ${BORDER.normal}`, verticalAlign: 'top' }
const linkBtn: React.CSSProperties = { background: 'none', border: 'none', padding: 0, cursor: 'pointer', color: '#2563eb', fontSize: 12.5, fontWeight: 600 }

// Requisition statuses while it is still being bought (mirrors backend po_split.PROCUREMENT_OPEN_STATUSES):
// on a closed / cancelled requisition vendor quotes can't be recorded, so the Record quote links are hidden.
const PROCUREMENT_OPEN = new Set(['approved', 'vendor_quotations', 'technical_evaluation', 'commercial_evaluation', 'vendor_selected',
  'po_drafted', 'po_raised', 'po_approved', 'partially_received', 'received'])

export default function RfqDetailPage() {
  const { isAuthorized, isLoading, user } = useRequireApp('p2p')
  const params = useParams()
  const router = useRouter()
  const { id: rfqId, error: linkError } = useRecordId(params.id as string)
  const isAdmin = user?.role === 'admin'
  const { can, canFeature } = useCan()
  // R.F.Q features (role editor): vendor quotation files, the comparison page, and prices.
  const seeVendorQuotes = canFeature('p2p', 'rfq', 'vendor_quotes', 'view')
  const seeComparison = canFeature('p2p', 'rfq', 'comparison', 'view')
  const seePoPrices = canFeature('p2p', 'purchase_orders', 'prices', 'view') || can('p2p', 'purchase_orders', 'edit')
  // The PO built from this RFQ is Procurement › Purchase Orders work.
  const canCreatePo = can('p2p', 'purchase_orders', 'create')
  const canViewPos = can('p2p', 'purchase_orders', 'view')
  // The Purchase head (all buyers' lines > Edit) and admins may change any buyer's RFQ lines; a buyer only their own.
  const canWorkAll = isAdmin || canFeature('p2p', 'purchase_requisitions', 'all_lines', 'edit')

  const [rfq, setRfq] = useState<RFQ | null>(null)
  const [tabPick, setTabPick] = useState<RfqTab>('details')
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | string[]>('')
  const [busy, setBusy] = useState(false)

  // --- Purchase Order: created in the application (Purchase Orders page —
  // vendor pick, auto PO number, generated Word document), then priced and
  // sent for approval.
  const [poVendorName, setPoVendorName] = useState('')
  // POs uploaded on THIS RFQ (one requisition can have POs on several RFQs, one per buyer).
  const [rfqPos, setRfqPos] = useState<P2PPurchaseOrder[]>([])
  const [posLoading, setPosLoading] = useState(false)
  const [posError, setPosError] = useState('')
  // Discard a draft PO of this RFQ (reason asked in a popup); the notice shows after it is done.
  const [discardTarget, setDiscardTarget] = useState<DiscardPoDraftTarget | null>(null)
  const [poNotice, setPoNotice] = useState('')
  // Draft RFQ lines: add / remove.
  const [addOpen, setAddOpen] = useState(false)
  const [lineBusy, setLineBusy] = useState(false)

  // --- Emailed RFQs: invited vendors, send / resend / remind / invite more.
  const [invites, setInvites] = useState<RfqInvites | null>(null)
  const [inviteBusy, setInviteBusy] = useState('')
  const [inviteNotice, setInviteNotice] = useState('')
  const [inviteMoreOpen, setInviteMoreOpen] = useState(false)

  // --- Send to Accounts / back to quotes / reopen / copy people (2026-11-26).
  const [sendOpen, setSendOpen] = useState(false)
  const [backOpen, setBackOpen] = useState(false)
  const [reopenOpen, setReopenOpen] = useState(false)
  // Admin only (owner, 2026-12-04): revert the awards at any stage, no approval.
  const [adminRevertOpen, setAdminRevertOpen] = useState(false)
  const [withdrawOpen, setWithdrawOpen] = useState(false)
  // Discard a draft / cancel a sent RFQ (2026-12-10).
  const [discardRfqOpen, setDiscardRfqOpen] = useState(false)
  const [cancelRfqOpen, setCancelRfqOpen] = useState(false)
  const [resendBusyId, setResendBusyId] = useState<number | null>(null)
  const [stageNotice, setStageNotice] = useState<{ text: string; ok: boolean } | null>(null)

  const load = async () => {
    setLoading(true)
    setError('')
    try {
      const data = await rfqApi.get(rfqId!)
      setRfq(data)
      try {
        setInvites(await rfqInvitesApi.list(rfqId!))
      } catch (err) {
        setInvites(null)
        setError(extractErrorMessages(err, 'Could not load the vendors this RFQ was emailed to.').join(' '))
      }
      // The PO always goes to the L1 vendor.
      const l1 = data.attachments?.find((a: { vendor_tier: string }) => a.vendor_tier === 'L1') || data.attachments?.[0]
      if (l1) setPoVendorName(l1.vendor_name || '')

      if (data.status === 'locked' && canViewPos) loadRfqPos(data.id, data.p2p_request_id)
      else setRfqPos([])
    } catch (err) {
      setError(extractErrorMessages(err, 'RFQ not found, or you do not have access to it.').join(' '))
    } finally {
      setLoading(false)
    }
  }

  const loadRfqPos = async (id: number, p2pRequestId: number) => {
    setPosLoading(true)
    setPosError('')
    try {
      const list: P2PPurchaseOrder[] = await purchaseOrdersApi.list({ p2p_request_id: p2pRequestId })
      setRfqPos(list.filter((po) => po.rfq_id === id).sort((a, b) => (a.po_number || '').localeCompare(b.po_number || '', undefined, { numeric: true })))
    } catch (err) {
      setPosError(extractErrorMessages(err, 'Could not load the purchase orders of this RFQ.').join(' ') + ' Reload the page to try again.')
    } finally {
      setPosLoading(false)
    }
  }

  useEffect(() => {
    if (isAuthorized && rfqId) load()
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [isAuthorized, rfqId])

  if (isLoading || !isAuthorized) return null
  if (linkError) return (<div><P2PNav /><InvalidRecordLink message={linkError} listHref="/dashboard/p2p/rfq" listLabel="Back to RFQs" /></div>)
  if (loading) return <p style={{ fontSize: 13, color: TEXT.secondary }}>Loading…</p>
  if (error && !rfq) return (
    // Includes "This RFQ belongs to X - only X or the Purchase head can open its quotes." (403): shown as the server wrote it.
    <div>
      <P2PNav />
      <div style={{ display: 'flex', justifyContent: 'flex-end', marginBottom: 14 }}>
        <button type="button" onClick={() => router.push('/dashboard/p2p/rfq')} style={secondaryBtnStyle}>← Back</button>
      </div>
      <div role="alert" style={{ padding: '10px 14px', marginBottom: 16, borderRadius: 10, background: 'rgba(220,38,38,0.08)', border: '1px solid rgba(220,38,38,0.2)', color: '#b91c1c', fontSize: 13 }}>
        {Array.isArray(error) ? error.join(' ') : error}
      </div>
    </div>
  )
  if (!rfq) return null

  // Admin Edit removed (owner, 2026-12-02).

  const statusColor = RFQ_STATUS_HEX[rfq.status] || '#64748b'
  // Emailed RFQ = has invited vendors. Old RFQs (L1–L4 attachment slots) keep the old layout.
  const inviteList = invites?.invites || []
  const hasInvites = inviteList.length > 0
  const canEditRfq = can('p2p', 'rfq', 'edit')
  const canCreateRfq = can('p2p', 'rfq', 'create')
  const comparisonHref = `${recordPath('/dashboard/p2p/rfq', rfq)}/comparison`
  const allLines: RFQLine[] = rfq.items || []
  const activeLines = allLines.filter((l) => !l.withdrawn_at)
  const takenOff = allLines.filter((l) => !!l.withdrawn_at)
  const closedNoLines = rfq.status === 'locked' && allLines.length > 0 && activeLines.length === 0
  const anyOpen = activeLines.some((l) => (l.open_qty ?? 1) > 1e-6)
  const isDraft = rfq.status === 'draft'
  const iOwn = !!user?.id && user.id === rfq.buyer_id
  const canChangeLines = isDraft && canEditRfq && (iOwn || canWorkAll)
  // Discarding a draft PO: the RFQ's own buyer or the Purchase head, with Edit on Purchase Orders (the server checks again).
  const canDiscardDraft = can('p2p', 'purchase_orders', 'edit') && (iOwn || canWorkAll)
  // Editing a draft PO (e.g. one returned for changes) and sending it again: the same people, with Submit on Purchase Orders.
  const canSendDraft = can('p2p', 'purchase_orders', 'submit') && (iOwn || canWorkAll)

  // Stage flow (2026-11-26): an RFQ with a stage sends its awarded vendors to Accounts, who upload
  // the Tally PO. stage null = an older RFQ: the buyer uploads the PO from the requisition as before.
  const staged = rfq.stage != null
  const handoffs = rfq.handoffs || []
  const liveHandoffs = handoffs.filter((h) => !h.withdrawn_at)
  const reopenPending = rfq.reopen_request?.status === 'pending' ? rfq.reopen_request : null
  const ownerOrHead = iOwn || canWorkAll
  // "Open in Purchase Orders" is the Accounts users' way in (they make the PO: Create on Purchase Orders), never the buyer's
  // (owner, 2026-11-30) - the buyer follows the vendor here, in With Accounts.
  const canOpenDesk = can('p2p', 'purchase_orders', 'create') && !iOwn
  const iAskedReopen = !!reopenPending && ((reopenPending.requested_by_id != null && reopenPending.requested_by_id === user?.id)
    || (reopenPending.requested_by_id == null && !!user?.name && reopenPending.requested_by_name === user.name))
  const sendReason = !canFeature('p2p', 'rfq', 'send_to_accounts', 'edit') ? "Sending to Accounts needs Edit on Procurement › R.F.Q › Send to Accounts for PO. Ask an admin to add it to your role in Organization › Role & Permissions."
    : !ownerOrHead ? `Only ${rfq.buyer_name || 'the RFQ\'s purchaser'} or the Purchase head can send this RFQ to Accounts.`
    : reopenPending ? 'A request to take a vendor back from Accounts is waiting for approval; wait for the decision or withdraw it first.' : ''
  const backReason = !canFeature('p2p', 'rfq', 'award', 'edit') ? "Going back to quotes needs Edit on Procurement › R.F.Q › Award. Ask an admin to add it to your role in Organization › Role & Permissions."
    : !ownerOrHead ? `Only ${rfq.buyer_name || 'the RFQ\'s purchaser'} or the Purchase head can change the awards.` : ''
  const canAskReopen = liveHandoffs.length > 0 && !reopenPending && ((ownerOrHead && canFeature('p2p', 'rfq', 'reopen', 'create')) || can('p2p', 'purchase_orders', 'edit'))
  const canResendMail = canEditRfq && ownerOrHead
  // Once awards are saved the quoting is over (owner, 2026-12-01): emails, invites, quotes and the comparison are locked until Back to quotes.
  const awardsSaved = (rfq.awarded_line_count ?? 0) > 0
  // Discard a draft / cancel a sent RFQ (2026-12-10): its purchaser or the Purchase head, with R.F.Q › Discard / cancel RFQ.
  // A sent RFQ with awards saved or a vendor with Accounts: admin only, with an override reason. Never once a PO exists.
  const canDiscardRfq = isDraft && ownerOrHead && canFeature('p2p', 'rfq', 'cancel_rfq', 'delete')
  const livePos = rfqPos.filter((po) => po.status !== 'cancelled')
  const cancelLocked = awardsSaved || liveHandoffs.length > 0
  const cancelInfo = rfq as RFQ & { cancel_reason?: string | null; cancelled_by_name?: string | null; cancelled_at?: string | null }
  const canCancelRfq = rfq.status === 'locked' && ownerOrHead && canFeature('p2p', 'rfq', 'cancel_rfq', 'cancel') && livePos.length === 0
    && !reopenPending && (!cancelLocked || isAdmin)
  const cancelRfqNote = rfq.status !== 'locked' || !ownerOrHead || !canFeature('p2p', 'rfq', 'cancel_rfq', 'cancel') ? ''
    : livePos.length > 0 ? `Cancel RFQ: it has PO ${livePos.map((po) => poLabel(po.po_number, po.tally_po_number)).join(', ')} — cancel or discard that PO first.`
    : reopenPending ? 'Cancel RFQ: a request to take a vendor back is waiting for approval — wait for it first.'
    : cancelLocked && !isAdmin ? 'Cancel RFQ: awards are saved, so take them back first (Back to quotes, or Ask to reopen for a vendor with Accounts), or ask an admin.' : ''
  const discardRfq = async () => {
    setDiscardRfqOpen(false)
    setBusy(true)
    try {
      await p2pRecordActionsApi.discardRfqDraft(rfq.id)
      router.push('/dashboard/p2p/rfq')
    } catch (err) {
      setError(extractErrorMessages(err, `Could not discard draft RFQ ${rfq.rfq_number}.`))
      setBusy(false)
    }
  }

  const resendMail = async (h: { id: number; vendor_name: string }) => {
    setResendBusyId(h.id)
    setStageNotice(null)
    try {
      const r = await rfqApi.resendHandoffMail(rfq.id, h.id)
      const ok = r.mail_status === 'sent' || r.mail_status === 'links_only'
      setStageNotice({ ok, text: ok ? `Accounts were emailed again about ${h.vendor_name}.` : `The email about ${h.vendor_name} did not go: ${r.mail_error || 'no reason was given by the mail server'}. Accounts still see it in Procurement › Purchase Orders.` })
      await load()
    } catch (err) {
      setError(extractErrorMessages(err, `Could not email Accounts about ${h.vendor_name}.`))
    } finally { setResendBusyId(null) }
  }

  const withdrawReopen = async () => {
    if (!reopenPending) return
    setWithdrawOpen(false)
    setBusy(true)
    try {
      await rfqApi.withdrawReopenRequest(rfq.id, reopenPending.id)
      setStageNotice({ ok: true, text: 'Your request to take the vendor back was withdrawn. Nothing changed on the RFQ.' })
      await load()
    } catch (err) {
      setError(extractErrorMessages(err, 'Could not withdraw the request. Reload the page and check its status.'))
    } finally { setBusy(false) }
  }

  const removeLine = async (line: RFQLine) => {
    setLineBusy(true)
    try {
      await rfqApi.setLines(rfq.id, activeLines.filter((l) => l.pr_item_id !== line.pr_item_id).map((l) => l.pr_item_id))
      await load()
    } catch (err) {
      setError(extractErrorMessages(err, `Could not take ${line.item_name || 'the line'} off this RFQ.`))
    } finally { setLineBusy(false) }
  }

  const runInviteAction = async (key: string, fn: () => Promise<RfqInvites>, done: (r: RfqInvites) => string, fallback: string) => {
    setInviteBusy(key)
    setInviteNotice('')
    try {
      const r = await fn()
      setInvites(r)
      setInviteNotice(done(r))
    } catch (err) {
      setError(extractErrorMessages(err, fallback).join(' '))
    } finally {
      setInviteBusy('')
    }
  }

  // Sub-tabs (owner, 2026-12-01): one section at a time. A tab with nothing in it is not shown.
  const showQuotes = (hasInvites && !!invites) || (seeVendorQuotes && !hasInvites)
  const showAccounts = staged && rfq.status === 'locked' && handoffs.length > 0
  const rfqTabs: [RfqTab, string][] = ([
    // Details and Lines are one tab (owner, 2026-12-02).
    ['details', 'Details'],
    // Quotations and the POs made from them share one tab (owner, 2026-12-01).
    ...(showQuotes || rfq.status === 'locked' ? [['quotations', rfq.status === 'locked' ? 'Quotations & POs' : 'Quotations']] : []),
    ...(showAccounts ? [['accounts', 'With Accounts']] : []),
  ] as [RfqTab, string][])
  const tab: RfqTab = rfqTabs.some(([k]) => k === tabPick) ? tabPick : 'details'

  return (
    <div>
      <P2PNav />

      <div style={{ display: 'flex', alignItems: 'flex-start', justifyContent: 'space-between', gap: 16, marginBottom: 20, flexWrap: 'wrap' }}>
        <div>
          <h1 style={{ fontSize: 22, fontWeight: 700, color: TEXT.heading, margin: '0 0 4px' }}>{rfq.rfq_number}</h1>
          <p style={{ fontSize: 13, color: TEXT.secondary, margin: 0 }}>Request for quotation</p>
        </div>
        <div style={{ display: 'flex', gap: 8, flexWrap: 'wrap' }}>
          {rfq.p2p_request_id && can('p2p', 'purchase_requisitions', 'view') && (
            <button data-tour="rfq-detail-open-pr" type="button" onClick={() => router.push(recordPath('/dashboard/p2p', rfq, 'p2p_request_id'))}
              style={secondaryBtnStyle} title="Open the purchase requisition of this RFQ">Open {rfq.p2p_number || 'requisition'}</button>
          )}
          {/* A PO uploaded on this RFQ: open it from here, for anyone who may view POs (owner, 2026-12-01). */}
          {/* One PO button, like the requisition's RFQ button (owner, 2026-12-03): one PO opens, several list their numbers. */}
          {canViewPos && (
            <OpenListButton label="PO" tour="rfq-detail-open-po"
              items={rfqPos.map((po) => ({ key: po.id, label: poLabel(po.po_number, po.tally_po_number), sub: po.vendor_name, title: `Open the PO ${poLabel(po.po_number, po.tally_po_number)}${po.vendor_name ? ` (${po.vendor_name})` : ''}` }))}
              onOpen={(k) => { const po = rfqPos.find((x) => x.id === k); if (po) router.push(recordPath('/dashboard/p2p/purchase-orders/open', po)) }} />
          )}
          {/* A saved draft: finish it on the RFQ form (it loads this draft) and send it from there. */}
          {isDraft && canCreateRfq && ownerOrHead && rfq.p2p_request_id && (
            <button data-tour="rfq-detail-continue-draft" type="button" onClick={() => router.push(recordHref('/dashboard/p2p/rfq/new', rfq, 'p2p_request_id', undefined, 'pr_id'))}
              style={primaryBtnStyle} title="Open this draft on the RFQ form to finish and send it">Continue &amp; send</button>
          )}
          {canDiscardRfq && (
            <button type="button" data-tour="rfq-detail-discard-draft" disabled={busy} onClick={() => setDiscardRfqOpen(true)}
              style={{ ...secondaryBtnStyle, color: '#b91c1c', borderColor: 'rgba(185,28,28,0.35)' }} title="Delete this draft (never sent); its lines can go on another RFQ">Discard draft</button>
          )}
          {canCancelRfq && (
            <button type="button" data-tour="rfq-detail-cancel" disabled={busy} onClick={() => { setStageNotice(null); setCancelRfqOpen(true) }}
              style={{ ...secondaryBtnStyle, color: '#b91c1c', borderColor: 'rgba(185,28,28,0.35)' }}
              title={cancelLocked ? 'Admin only: cancel although awards are saved (they are cleared), with a reason' : 'Cancel this RFQ with a reason; its lines can go on a new RFQ'}>{cancelLocked ? 'Cancel RFQ (admin)' : 'Cancel RFQ'}</button>
          )}
          <button data-tour="rfq-detail-back" onClick={() => router.push('/dashboard/p2p/rfq')} type="button" style={secondaryBtnStyle}>
            ← Back
          </button>
        </div>
      </div>

      <MessageDialog open={!!error} variant="error" title="Cannot Update RFQ" message={error} onClose={() => setError('')} />
      <DiscardPoDraftDialog target={discardTarget} onClose={() => setDiscardTarget(null)}
        onDone={(poNumber) => { setDiscardTarget(null); setPoNotice(`Draft PO ${poNumber} discarded. Its quantity is open to order again and its Tally number can be used again.`); load() }} />

      {stageNotice && (
        <div role="status" style={{ padding: '10px 14px', marginBottom: 16, borderRadius: 10, fontSize: 13,
          background: stageNotice.ok ? 'rgba(22,163,74,0.08)' : 'rgba(217,119,6,0.1)', border: `1px solid ${stageNotice.ok ? 'rgba(22,163,74,0.25)' : 'rgba(217,119,6,0.35)'}`, color: stageNotice.ok ? '#166534' : '#92400e' }}>
          {stageNotice.text}
        </div>
      )}
      {reopenPending && (
        <div data-tour="rfq-detail-reopen-banner" role="status" style={{ padding: '12px 16px', marginBottom: 16, borderRadius: 12, background: '#fef2f2', border: '1px solid rgba(220,38,38,0.25)', color: '#991b1b', fontSize: 13, display: 'flex', gap: 12, alignItems: 'center', justifyContent: 'space-between', flexWrap: 'wrap' }}>
          <span style={{ flex: '1 1 320px', minWidth: 0 }}>
            <b>A request to take a vendor back from Accounts is waiting for approval.</b>{' '}
            Asked by {reopenPending.requested_by_name || 'someone'} on {formatDate(reopenPending.created_at)}: &ldquo;{reopenPending.reason}&rdquo;.{' '}
            Until it is decided, Accounts cannot upload, move or close the PO of that vendor.
          </span>
          {iAskedReopen && <button type="button" disabled={busy} onClick={() => setWithdrawOpen(true)} style={{ ...smallSecondaryBtnStyle, opacity: busy ? 0.6 : 1 }}>Withdraw request</button>}
        </div>
      )}

      <div data-tour="rfq-detail-tabs" role="tablist" aria-label="RFQ sections" style={{ display: 'flex', gap: 8, flexWrap: 'wrap', marginBottom: 16 }}>
        {rfqTabs.map(([k, label]) => (
          <button key={k} type="button" role="tab" aria-selected={tab === k} data-tour={`rfq-detail-tab-${k}`} onClick={() => setTabPick(k)} style={chipBtnStyle(tab === k)}>{label}</button>
        ))}
      </div>

      {/* One read-only record card: what this RFQ is, its key facts, then its terms. */}
      {tab === 'details' && (
      <DetailCard tour="rfq-detail-meta">
        <DetailSummary
          title={`Quotations for purchase request ${rfq.p2p_number || rfq.p2p_request_id}`}
          text={rfq.is_single_quotation
            ? 'Single-quotation RFQ — only one vendor quoted; the reason is recorded below.'
            : hasInvites
              ? `Emailed to ${inviteList.length} vendor${inviteList.length === 1 ? '' : 's'} for their quotes.`
              : 'Vendor quotations (L1 = lowest) are attached below.'}
          meta={<>
            {closedNoLines ? <Pill label="Closed - no lines left" hex="#64748b" title="Every line moved to another purchaser or was written off. The quotes stay readable." /> : <Pill label={RFQ_STATUS_LABELS[rfq.status] ?? rfq.status} hex={statusColor} />}
            {staged && rfq.status === 'locked' && <span data-tour="rfq-detail-stage"><Pill label={rfq.stage_label || rfq.stage} hex={STAGE_HEX[rfq.stage as string] || '#64748b'} title="Where this RFQ is: vendor selection, with Accounts, PO uploaded, sent to the store, or closed." /></span>}
            <span>· Purchaser <strong style={{ color: TEXT.heading }}>{rfq.buyer_name || '—'}</strong></span>
            <span>· Created {formatDateTime(rfq.created_at)} by <strong style={{ color: TEXT.heading }}>{rfq.created_by_name || '—'}</strong></span>
            {rfq.locked_at && <span>· Locked {formatDateTime(rfq.locked_at)}</span>}
          </>}
        />
        <div data-tour="rfq-detail-commercial-terms">
          <DetailGroup title={hasInvites ? 'Commercial Terms' : 'L1 Vendor Commercial Terms'} last={false}>
            {/* Emailed RFQs: payment terms and delivery come with each vendor's quote. */}
            {!hasInvites && <DetailRow label="Payment Terms">{rfq.payment_terms}</DetailRow>}
            {!hasInvites && <DetailRow label="Delivery Lead Time">{rfq.delivery_lead_time}</DetailRow>}
            {/* No longer asked on the RFQ (owner, 2026-12-02); older RFQs still show theirs. */}
            {rfq.late_delivery_clause && <DetailRow label="Late Delivery Clause">{rfq.late_delivery_clause}</DetailRow>}
          </DetailGroup>
        </div>
        {rfq.is_single_quotation && (
          <div data-tour="rfq-detail-single-quotation">
            <DetailGroup title="Single Quotation" last={false}>
              <DetailRow label="Reason">{rfq.single_quotation_reason}</DetailRow>
              <DetailRow label="Comments">{rfq.comments}</DetailRow>
            </DetailGroup>
          </div>
        )}
        <div data-tour="rfq-detail-copy">
          <DetailGroup title="CC" last>
            <DetailRow label="In CC of the vendor emails" emptyText="Nobody is in CC on this RFQ">
              {(rfq.notify_people || []).length > 0
                ? (rfq.notify_people || []).map((p) => `${p.name}${p.notified_at ? '' : ' (told when the RFQ is sent)'}`).join(', ')
                : null}
            </DetailRow>
            {/* "Change who is copied" removed (owner, 2026-12-02): people are copied on the RFQ form. */}
          </DetailGroup>
        </div>
      </DetailCard>
      )}

      {tab === 'details' && (
      <div data-tour="rfq-detail-lines" style={sectionStyle}>
        <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', gap: 10, flexWrap: 'wrap', marginBottom: 12 }}>
          <div>
            <h2 style={{ fontSize: 15, fontWeight: 700, color: TEXT.heading, margin: '0 0 2px' }}>Lines on this RFQ</h2>
            <p style={{ fontSize: 12.5, color: TEXT.muted, margin: 0 }}>
              {isDraft
                ? 'Vendors quote only these lines. Add or take off lines until the RFQ is sent; after that its lines are fixed.'
                : 'Vendors quoted only these lines. Lines moved to another purchaser or written off stay listed in grey.'}
            </p>
          </div>
          {isDraft && (canChangeLines
            ? <button type="button" data-tour="rfq-detail-add-lines" disabled={lineBusy} onClick={() => setAddOpen(true)} style={{ ...smallSecondaryBtnStyle, opacity: lineBusy ? 0.6 : 1 }}>+ Add lines</button>
            : <span style={{ fontSize: 12.5, color: TEXT.muted }}>{canEditRfq ? `Only ${rfq.buyer_name || 'the purchaser'} or the Purchase head can change these lines.` : 'Changing lines needs Edit access on Procurement › R.F.Q.'}</span>)}
        </div>
        {allLines.length === 0 ? (
          <p style={{ fontSize: 13, color: TEXT.muted, margin: 0 }}>
            {isDraft ? 'No line is on this RFQ yet. Add the lines you want quotes for.' : 'This RFQ has no line list (it was raised before lines were tracked per RFQ). Its quotes cover the whole requisition.'}
          </p>
        ) : (
          <div style={{ overflowX: 'auto' }}>
            <table style={{ width: '100%', borderCollapse: 'collapse', minWidth: 560 }}>
              <thead>
                <tr>{['Item', 'Asked', 'Not yet ordered', 'Status', ''].map((h, i) => <th key={i} style={{ ...invTh, textAlign: i === 1 || i === 2 ? 'right' : 'left' }}>{h}{i === 0 && <RowCount count={allLines.length} />}</th>)}</tr>
              </thead>
              <tbody>
                {[...activeLines, ...takenOff].map((l) => {
                  const gone = !!l.withdrawn_at
                  return (
                    <tr key={l.id} style={gone ? { opacity: 0.55 } : undefined}>
                      <td style={invTd}><span style={{ fontWeight: 600, color: TEXT.heading, textDecoration: gone ? 'line-through' : undefined }}>{l.item_name}</span>
                        <div style={{ fontSize: 11.5, color: TEXT.muted }}>{l.item_code
                          ? <RecordLink base={RECORD_BASE.item} row={l} idKey="store_item_id" allowed={can('store', 'items', 'view')} title="Open the item" style={{ fontWeight: 500 }}>{l.item_code}</RecordLink>
                          : 'No item code'}</div></td>
                      <td style={{ ...invTd, textAlign: 'right', whiteSpace: 'nowrap' }}>{fmtQty(l.quantity)} {l.unit || ''}</td>
                      <td style={{ ...invTd, textAlign: 'right', whiteSpace: 'nowrap' }}>{gone ? '—' : fmtQty(l.open_qty)}</td>
                      <td style={invTd}>{gone ? <span title={l.withdrawn_reason || undefined}>Taken off {formatDate(l.withdrawn_at)}{l.withdrawn_reason ? `: ${l.withdrawn_reason}` : ''}</span> : <span style={{ color: '#166534' }}>On this RFQ</span>}</td>
                      <td style={{ ...invTd, textAlign: 'right', whiteSpace: 'nowrap' }}>
                        {!gone && canChangeLines && <button type="button" disabled={lineBusy} onClick={() => removeLine(l)} style={{ ...linkBtn, color: '#b91c1c', opacity: lineBusy ? 0.6 : 1 }}>Remove</button>}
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

      {addOpen && (
        <AddLinesSheet rfq={rfq} currentIds={activeLines.map((l) => l.pr_item_id)}
          onClose={() => setAddOpen(false)} onSaved={async () => { setAddOpen(false); await load() }} />
      )}

      {sendOpen && (
        <SendToAccountsDialog rfq={rfq} onClose={() => setSendOpen(false)}
          onSent={(mail) => {
            setSendOpen(false)
            const ok = !mail || mail.status === 'sent' || mail.status === 'links_only'
            setStageNotice({ ok, text: `Sent to Accounts. ${mail?.message || 'Accounts can now see it in Procurement › Purchase Orders.'}` })
            load()
          }} />
      )}
      {backOpen && (
        <BackToQuotesDialog rfq={rfq} onClose={() => setBackOpen(false)}
          onDone={() => { setBackOpen(false); setStageNotice({ ok: true, text: 'The awards were cleared. Choose the vendors again on Line quotes & comparison.' }); load() }} />
      )}
      {adminRevertOpen && (
        <AdminRevertAwardsDialog rfq={rfq} onClose={() => setAdminRevertOpen(false)}
          onDone={() => { setAdminRevertOpen(false); setStageNotice({ ok: true, text: `The awards were reverted. ${rfq.buyer_name || 'The purchaser'} can now record quotes, add a vendor and award again.` }); load() }} />
      )}
      {reopenOpen && (
        <ReopenRequestDialog rfqId={rfq.id} rfqNumber={rfq.rfq_number}
          vendors={liveHandoffs.map((h) => ({ vendor_quotation_id: h.vendor_quotation_id, vendor_name: h.vendor_name, po_numbers: h.po_numbers.map((n, i) => poLabel(n, h.tally_po_numbers?.[i])) }))}
          onClose={() => setReopenOpen(false)}
          onDone={() => { setReopenOpen(false); setStageNotice({ ok: true, text: 'Your request was sent. Accounts and the RFQ\'s purchaser have been asked to approve it; you will be told when it is decided.' }); load() }} />
      )}
      <ConfirmDialog open={discardRfqOpen} title={`Discard draft RFQ ${rfq.rfq_number}?`} confirmLabel="Discard draft"
        message="The draft and its lines are deleted (it was never sent to a vendor). Its requisition lines can go on another RFQ."
        onConfirm={discardRfq} onCancel={() => setDiscardRfqOpen(false)} />
      {cancelRfqOpen && (
        <CancelRfqDialog rfq={rfq} adminOverride={cancelLocked} onClose={() => setCancelRfqOpen(false)}
          onDone={() => { setCancelRfqOpen(false); setStageNotice({ ok: true, text: `RFQ ${rfq.rfq_number} was cancelled. Its lines can go on a new RFQ from the requisition.` }); load() }} />
      )}
      {cancelRfqNote && <p role="status" style={{ fontSize: 12.5, color: TEXT.muted, margin: '0 0 12px' }}>{cancelRfqNote}</p>}
      {(rfq.status as string) === 'cancelled' && (
        <div role="status" style={{ padding: '10px 14px', marginBottom: 16, borderRadius: 10, background: 'rgba(100,116,139,0.08)', border: '1px solid rgba(100,116,139,0.25)', color: '#334155', fontSize: 13 }}>
          <b>Cancelled</b>{cancelInfo.cancelled_by_name ? ` by ${cancelInfo.cancelled_by_name}` : ''}{cancelInfo.cancelled_at ? ` on ${formatDateTime(cancelInfo.cancelled_at)}` : ''}{cancelInfo.cancel_reason ? `: ${cancelInfo.cancel_reason}` : ''}.
          {' '}No quotes or awards can be recorded on it; its lines can go on a new RFQ from the requisition.
        </div>
      )}
      <ConfirmDialog open={withdrawOpen} title="Withdraw the request?" danger={false} confirmLabel="Withdraw request"
        message="The request to take the vendor back from Accounts is cancelled and nothing changes on the RFQ. You can ask again later."
        onConfirm={withdrawReopen} onCancel={() => setWithdrawOpen(false)} />

      {tab === 'quotations' && hasInvites && invites && (
        <InvitedVendorsSection
          invites={invites}
          canEdit={canEditRfq && (!rfq.p2p_status || PROCUREMENT_OPEN.has(rfq.p2p_status))}
          canOpenComparison={seeComparison}
          locked={awardsSaved}
          busy={inviteBusy}
          notice={inviteNotice}
          onResend={(inv) => runInviteAction(`resend-${inv.id}`, () => rfqInvitesApi.resend(rfq.id, inv.id),
            (r) => {
              const now = r.invites.find((x) => x.id === inv.id)
              return now?.email_status === 'sent'
                ? `RFQ emailed again to ${inv.vendor_name}.`
                : `${inv.vendor_name}: the email did not go — ${now?.send_error || 'see the Email column'}.`
            }, `Could not resend the RFQ to ${inv.vendor_name}.`)}
          onRemind={() => runInviteAction('remind', () => rfqInvitesApi.remind(rfq.id),
            () => "Reminder emailed to every vendor who hasn't quoted yet.", 'Could not send the reminders.')}
          onSendPending={() => runInviteAction('send', () => rfqInvitesApi.sendPending(rfq.id),
            (r) => {
              const failed = r.invites.filter((x) => x.email_status === 'failed').length
              return failed ? `Emails sent; ${failed} failed — see the Email column for the reason.` : 'Pending emails sent.'
            }, 'Could not send the pending emails.')}
          onInviteMore={() => setInviteMoreOpen(true)}
          onRecordQuote={(inv) => router.push(`${comparisonHref}?vendor=${inv.vendor_id}`)}
          onViewQuote={() => router.push(comparisonHref)}
        />
      )}

      {inviteMoreOpen && invites && (
        <InviteMoreSheet
          rfq={rfq}
          invited={inviteList}
          onClose={() => setInviteMoreOpen(false)}
          onSaved={(r, added) => {
            setInvites(r)
            setInviteMoreOpen(false)
            const failed = r.invites.filter((x) => added.includes(x.vendor_id) && x.email_status !== 'sent')
            setInviteNotice(failed.length
              ? `Invited ${added.length} vendor(s); the email did not go to ${failed.map((f) => f.vendor_name).join(', ')} — see the Email column.`
              : `Invited ${added.length} vendor(s) — the RFQ was emailed to them.`)
          }}
        />
      )}

      {tab === 'quotations' && seeVendorQuotes && !hasInvites && (
      <div data-tour="rfq-detail-vendor-quotations" style={sectionStyle}>
        <h2 style={{ fontSize: 15, fontWeight: 700, color: TEXT.heading, margin: '0 0 14px' }}>Supplier / Vendor Quotations</h2>
        <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(220px, 1fr))', gap: 14 }}>
          {(['L1', 'L2', 'L3', 'L4'] as const).map((tier) => {
            const attachment = rfq.attachments.find((a) => a.vendor_tier === tier)
            if (!attachment) return null
            return (
              <div key={tier} style={{ borderRadius: 12, border: `1px solid ${BORDER.normal}`, padding: 12 }}>
                <p style={{ fontSize: 10.5, fontWeight: 600, letterSpacing: '.05em', textTransform: 'uppercase', color: TEXT.muted, margin: '0 0 6px' }}>{tier} Vendor</p>
                <p style={{ fontSize: 13.5, fontWeight: 600, color: TEXT.heading, margin: '0 0 2px' }}>{attachment.vendor_name || '—'}</p>
                <p style={{ fontSize: 12, color: TEXT.muted, margin: '0 0 8px' }}>{attachment.vendor_contact || '—'}</p>
                <FileViewDownload file={attachment}
                  getBlob={() => rfqApi.getAttachmentBlob(rfq.id, attachment.id)}
                  getPreviewUrl={() => rfqApi.previewAttachment(rfq.id, attachment.id)} />
              </div>
            )
          })}
        </div>
      </div>
      )}

      {tab === 'accounts' && showAccounts && (
        <RfqHandoffPanel handoffs={handoffs} canResend={canResendMail} resendBusyId={resendBusyId} onResend={resendMail} canOpenDesk={canOpenDesk} />
      )}

      {tab === 'quotations' && rfq.status === 'locked' && (
        <div data-tour="rfq-detail-purchase-orders" style={sectionStyle}>
          <h2 style={{ fontSize: 15, fontWeight: 700, color: TEXT.heading, margin: '0 0 12px' }}>Purchase orders of this RFQ</h2>

          {canViewPos && posError && <p style={{ fontSize: 12.5, color: '#b91c1c', margin: '0 0 10px' }}>{posError}</p>}
          {poNotice && <div role="status" style={{ padding: '10px 14px', marginBottom: 12, borderRadius: 10, background: 'rgba(22,163,74,0.08)', border: '1px solid rgba(22,163,74,0.25)', color: '#166534', fontSize: 13 }}>{poNotice}</div>}
          {canViewPos && posLoading && <p style={{ fontSize: 13, color: TEXT.secondary, margin: '0 0 10px' }}>Loading purchase orders…</p>}
          {canViewPos && !posLoading && rfqPos.length > 0 && (
            <div style={{ overflowX: 'auto', marginBottom: 14 }}>
              <table style={{ width: '100%', borderCollapse: 'collapse', minWidth: 520 }}>
                <thead><tr>{['PO', 'Vendor', 'Status', ...(seePoPrices ? ['Value (incl. tax)'] : []), ''].map((h, i) => <th key={i} style={{ ...invTh, textAlign: h.startsWith('Value') ? 'right' : 'left' }}>{h}{i === 0 && <RowCount count={rfqPos.length} />}</th>)}</tr></thead>
                <tbody>
                  {rfqPos.map((po) => {
                    const st = PO_STATUS[po.status] || { label: po.status, hex: '#64748b' }
                    return (
                      <tr key={po.id} onClick={() => router.push(recordPath('/dashboard/p2p/purchase-orders/open', po))} style={{ cursor: 'pointer' }}>
                        <td style={{ ...invTd, fontWeight: 600, color: TEXT.heading, whiteSpace: 'nowrap' }}><RecordLink base={RECORD_BASE.po} row={po} title={`Open ${poLabel(po.po_number, po.tally_po_number)}`} style={{ color: TEXT.heading }}><PoNo po={po.po_number} tally={po.tally_po_number} stacked /></RecordLink></td>
                        <td style={invTd}>{po.vendor_name ? <RecordLink base={RECORD_BASE.vendor} row={po} idKey="vendor_id" allowed={can('p2p', 'vendors', 'view')} title="Open the vendor" style={{ fontWeight: 500 }}>{po.vendor_name}</RecordLink> : '—'}</td>
                        <td style={invTd}><Pill label={st.label} hex={st.hex} /></td>
                        {seePoPrices && <td style={{ ...invTd, textAlign: 'right', whiteSpace: 'nowrap' }}>{po.total_value != null ? `₹${po.total_value.toLocaleString('en-IN', { minimumFractionDigits: 2, maximumFractionDigits: 2 })}` : '—'}</td>}
                        <td style={{ ...invTd, textAlign: 'right', whiteSpace: 'nowrap' }} onClick={(e) => e.stopPropagation()}>
                          <div style={{ display: 'inline-flex', gap: 12, alignItems: 'center' }}>
                            <button type="button" onClick={() => router.push(recordPath('/dashboard/p2p/purchase-orders/open', po))} style={linkBtn}>Open</button>
                            {po.status === 'draft' && (po.store_release_required || po.waiting_on) && (
                              <span style={{ fontSize: 12, color: TEXT.muted, whiteSpace: 'normal', maxWidth: 260, textAlign: 'left' }}>The purchaser sends this PO for approval from Add terms pages.</span>
                            )}
                            {po.status === 'draft' && canSendDraft && !po.store_release_required && !po.waiting_on && (
                              <button type="button" data-tour="rfq-detail-send-po-draft" style={linkBtn}
                                onClick={() => router.push(recordHref('/dashboard/p2p/purchase-orders/new', rfq, 'id', { po: refOf(po) }, 'rfq'))}
                                title="Open this draft PO, change what the approver asked for, and send it for approval again (same PO number)">Edit &amp; send for approval</button>
                            )}
                            {po.status === 'draft' && canDiscardDraft && (
                              <button type="button" data-tour="rfq-detail-discard-po-draft" onClick={() => { setPoNotice(''); setDiscardTarget({ rfqId: rfq.id, poId: po.id, poNumber: poLabel(po.po_number, po.tally_po_number), vendorName: po.vendor_name }) }}
                                style={{ ...linkBtn, color: '#b91c1c' }}
                                title="Throw this draft PO away: its quantity goes back to open and the Tally number can be used again">Discard draft</button>
                            )}
                          </div>
                        </td>
                      </tr>
                    )
                  })}
                </tbody>
              </table>
            </div>
          )}
          {canViewPos && !posLoading && !posError && rfqPos.length === 0 && (
            <p style={{ fontSize: 13, color: TEXT.secondary, margin: '0 0 12px' }}>No PO has been uploaded on this RFQ yet.</p>
          )}

          {closedNoLines ? (
            <p style={{ fontSize: 13, color: TEXT.secondary, margin: 0 }}>This RFQ has no lines left: they moved to another purchaser or were written off. The quotes stay readable; nothing more can be awarded or ordered here.</p>
          ) : !anyOpen && allLines.length > 0 ? (
            <p style={{ fontSize: 13, color: TEXT.secondary, margin: 0 }}>Every line of this RFQ is on a PO or short-closed, so nothing is left to order here.</p>
          ) : (
            <>
              {awardsSaved && (
                <p data-tour="rfq-detail-awards-saved" role="status" style={{ fontSize: 13, color: '#166534', fontWeight: 600, margin: '0 0 10px' }}>
                  ✓ Awards saved: {rfq.awarded_line_count} line(s){(rfq.awarded_vendors || []).length ? ` to ${(rfq.awarded_vendors || []).join(', ')}` : ''}. Quotes, emails and invites are locked now.
                </p>
              )}
              <p style={{ fontSize: 13, color: TEXT.secondary, margin: '0 0 14px' }}>
                {staged
                  ? "Next: record each vendor's quote on the line quotations page and award each line there (a line can be split between vendors). Then click Send to Accounts for PO: Accounts make the PO in Tally and upload it here; it goes for approval from there."
                  : hasInvites
                  ? "Next: record each vendor's quote on the line quotations page and award each line there (a line can be split between vendors). Then make the PO in Tally for each awarded vendor and upload it on the requisition."
                  : `Next: make the PO in Tally for the chosen vendor (L1 ${poVendorName ? `${poVendorName} ` : ''}is the lowest), then upload it on the requisition with Upload PO. It goes for approval from there.`}
              </p>
              <div style={{ display: 'flex', gap: 10, flexWrap: 'wrap', alignItems: 'center' }}>
                {seeComparison
                  ? <button type="button" data-tour="rfq-detail-record-quotes-btn" disabled={awardsSaved} title={awardsSaved ? 'Awards are saved, so this is locked. To change vendors or quotes, use Back to quotes first.' : undefined} onClick={() => router.push(comparisonHref)} style={{ ...primaryBtn, opacity: awardsSaved ? 0.5 : 1, cursor: awardsSaved ? 'not-allowed' : 'pointer' }}>Line quotes &amp; comparison →</button>
                  : <span style={{ fontSize: 12.5, color: TEXT.muted }}>Recording quotes needs View on R.F.Q › Quotation comparison on your role — ask an admin to add it in Organization › Role &amp; Permissions.</span>}
                {staged ? null : canCreatePo
                  ? <button data-tour="rfq-detail-po-create-btn" onClick={() => router.push(recordPath('/dashboard/p2p', rfq, 'p2p_request_id'))} style={ghostBtn}>Open requisition to upload PO →</button>
                  : <span style={{ fontSize: 12.5, color: TEXT.muted }}>Uploading the PO needs Create access on Procurement › Purchase Orders.</span>}
              </div>
            </>
          )}
          {staged && canEditRfq && (
            <div data-tour="rfq-detail-stage-actions" style={{ marginTop: 14 }}>
              <div style={{ display: 'flex', gap: 10, flexWrap: 'wrap', alignItems: 'center' }}>
                {rfq.stage === 'selection' ? (
                  <button type="button" data-tour="rfq-detail-send-accounts-btn" disabled={!!sendReason || busy} title={sendReason || 'Send the awarded vendors to Accounts to make the PO'}
                    onClick={() => { setStageNotice(null); setSendOpen(true) }} style={{ ...primaryBtn, opacity: sendReason || busy ? 0.55 : 1, cursor: sendReason || busy ? 'not-allowed' : 'pointer' }}>Send to Accounts for PO</button>
                ) : null}
                {rfq.stage === 'selection' && (
                  <button type="button" data-tour="rfq-detail-back-to-quotes-btn" disabled={!!backReason || busy} title={backReason || 'Clear the awards of vendors not yet sent to Accounts and choose again'}
                    onClick={() => { setStageNotice(null); setBackOpen(true) }} style={{ ...ghostBtn, opacity: backReason || busy ? 0.55 : 1, cursor: backReason || busy ? 'not-allowed' : 'pointer' }}>Back to quotes</button>
                )}
                {liveHandoffs.length > 0 && (
                  <button type="button" data-tour="rfq-detail-reopen-btn" disabled={!canAskReopen || busy}
                    title={canAskReopen ? 'Ask to take a vendor back from Accounts (needs Accounts and the purchaser to approve)' : reopenPending ? 'A request is already waiting for approval' : "Asking to reopen needs Create on Procurement › R.F.Q › Reopen (RFQ's purchaser or the Purchase head) or Edit on Purchase Orders"}
                    onClick={() => { setStageNotice(null); setReopenOpen(true) }} style={{ ...ghostBtn, opacity: !canAskReopen || busy ? 0.55 : 1, cursor: !canAskReopen || busy ? 'not-allowed' : 'pointer' }}>Ask to reopen</button>
                )}
              </div>
              {(sendReason || backReason) && <p style={{ fontSize: 12, color: TEXT.muted, margin: '8px 0 0' }}>{[sendReason && `Send to Accounts for PO: ${sendReason}`, backReason && `Back to quotes: ${backReason}`].filter(Boolean).join(' ')}</p>}
            </div>
          )}
          {isAdmin && rfq.status === 'locked' && (awardsSaved || liveHandoffs.length > 0) && (
            <div data-tour="rfq-detail-admin-revert" style={{ marginTop: 14, display: 'flex', gap: 10, alignItems: 'center', flexWrap: 'wrap' }}>
              <button type="button" data-tour="rfq-detail-admin-revert-btn" disabled={busy} title="Admin only: clear the awards at any stage, without approval (cancels the vendor's PO and takes it back from Accounts)"
                onClick={() => { setStageNotice(null); setAdminRevertOpen(true) }} style={{ ...ghostBtn, color: '#b91c1c', borderColor: 'rgba(185,28,28,0.35)', opacity: busy ? 0.55 : 1 }}>Revert awards (admin)</button>
              <span style={{ fontSize: 12, color: TEXT.muted }}>Opens quotes, new vendors and awards again for {rfq.buyer_name || 'the purchaser'}.</span>
            </div>
          )}
          {rfqPos.length > 0 && (
            <div style={{ marginTop: 14 }}>
              <button data-tour="rfq-detail-po-view-approval-btn" onClick={() => router.push(`${recordPath('/dashboard/p2p', rfq, 'p2p_request_id')}?from=po-approval`)} style={ghostBtn}>View approval status</button>
            </div>
          )}
        </div>
      )}

    </div>
  )
}

/** Emailed RFQ: who it went to, did the email go, have they quoted. */
function InvitedVendorsSection({ invites, canEdit, canOpenComparison, locked, busy, notice, onResend, onRemind, onSendPending, onInviteMore, onRecordQuote, onViewQuote }: {
  invites: RfqInvites
  canEdit: boolean
  canOpenComparison: boolean
  /** Awards saved: every action here is shown but unclickable. */
  locked: boolean
  busy: string
  notice: string
  onResend: (inv: RfqInvite) => void
  onRemind: () => void
  onSendPending: () => void
  onInviteMore: () => void
  onRecordQuote: (inv: RfqInvite) => void
  onViewQuote: (inv: RfqInvite) => void
}) {
  const { can } = useCan()
  const list = invites.invites
  const quoted =list.filter((i) => i.quote_status === 'quoted').length
  const due = invites.quote_due_date
  const duePassed = !!due && due.slice(0, 10) < todayIso()
  const anyUnsent = list.some((i) => i.email_status !== 'sent')
  const anyToRemind = list.some((i) => i.email_status === 'sent' && i.quote_status !== 'quoted')
  const off = !!busy || locked
  const lockTitle = locked ? 'Awards are saved, so this is locked. To change vendors or quotes, use Back to quotes first.' : undefined

  return (
    <div data-tour="rfq-detail-invites" style={sectionStyle}>
      <div style={{ display: 'flex', alignItems: 'flex-start', justifyContent: 'space-between', gap: 12, flexWrap: 'wrap', marginBottom: 12 }}>
        <div>
          <h2 style={{ fontSize: 15, fontWeight: 700, color: TEXT.heading, margin: '0 0 4px' }}>Invited vendors</h2>
          <div style={{ display: 'flex', alignItems: 'center', gap: 8, flexWrap: 'wrap', fontSize: 12.5, color: TEXT.secondary }}>
            <span>Quote by <b style={{ color: TEXT.heading }}>{formatDate(due)}</b></span>
            {duePassed && <Pill label="Date passed" hex="#dc2626" />}
            <span>·</span>
            <span><b style={{ color: TEXT.heading }}>{quoted} of {list.length}</b> quoted</span>
          </div>
        </div>
        <div style={{ display: 'flex', gap: 8, flexWrap: 'wrap' }}>
          {canEdit && anyUnsent && (
            <button type="button" data-tour="rfq-detail-send-pending" disabled={off} title={lockTitle} onClick={onSendPending} style={{ ...smallSecondaryBtnStyle, opacity: off ? 0.6 : 1 }}>
              {busy === 'send' ? 'Sending…' : 'Send pending emails'}
            </button>
          )}
          {canEdit && anyToRemind && (
            <button type="button" data-tour="rfq-detail-remind-all" disabled={off} title={lockTitle} onClick={onRemind} style={{ ...smallSecondaryBtnStyle, opacity: off ? 0.6 : 1 }}>
              {busy === 'remind' ? 'Sending…' : 'Remind all who haven’t quoted'}
            </button>
          )}
          {canEdit && (
            <button type="button" data-tour="rfq-detail-invite-more" disabled={off} title={lockTitle} onClick={onInviteMore} style={{ ...smallSecondaryBtnStyle, opacity: off ? 0.6 : 1 }}>
              + Invite more vendors
            </button>
          )}
        </div>
      </div>

      {invites.invite_message && (
        <div style={{ padding: '8px 12px', borderRadius: 10, background: 'rgba(100,116,139,0.07)', fontSize: 12.5, color: TEXT.body, marginBottom: 12, whiteSpace: 'pre-wrap' }}>
          <span style={{ fontWeight: 600, color: TEXT.muted }}>Note to vendors: </span>{invites.invite_message}
        </div>
      )}
      {notice && <p style={{ fontSize: 12.5, color: '#15803d', margin: '0 0 10px' }}>{notice}</p>}

      <div data-tour="rfq-detail-invites-table" style={{ overflowX: 'auto' }}>
        <table style={{ width: '100%', borderCollapse: 'collapse', minWidth: 760 }}>
          <thead>
            <tr>{['Vendor', 'Email', 'Email Status', 'Reminder Sent', 'Quote', ''].map((h, i) => <th key={i} style={invTh}>{h}{i === 0 && <RowCount count={list.length} />}</th>)}</tr>
          </thead>
          <tbody>
            {list.map((inv) => {
              const emailHex = EMAIL_STATUS_HEX[inv.email_status] || '#64748b'
              const qHex = QUOTE_STATUS_HEX[inv.quote_status] || '#64748b'
              const isQuoted = inv.quote_status === 'quoted'
              const needsResend = inv.email_status !== 'sent'
              return (
                <tr key={inv.id}>
                  <td style={{ ...invTd, fontWeight: 600, color: TEXT.heading }}><RecordLink base={RECORD_BASE.vendor} row={inv} idKey="vendor_id" allowed={can('p2p', 'vendors', 'view')} title="Open the vendor" style={{ color: TEXT.heading }}>{inv.vendor_name}</RecordLink></td>
                  <td style={invTd}>{inv.email || <span style={{ color: '#b91c1c' }}>no email in vendor master</span>}</td>
                  <td style={invTd}>
                    {inv.email_status === 'sent' && <span style={{ color: emailHex }}>Sent {fmtStamp(inv.sent_at)}</span>}
                    {inv.email_status === 'failed' && <span style={{ color: emailHex }}>Failed — {inv.send_error || 'no reason given'}</span>}
                    {inv.email_status === 'pending' && <span style={{ color: emailHex }}>Not sent</span>}
                  </td>
                  <td style={{ ...invTd, whiteSpace: 'nowrap' }}>{inv.reminder_sent_at ? fmtStamp(inv.reminder_sent_at) : '—'}</td>
                  <td style={invTd}>
                    <span style={pillStyle(qHex)}>
                      {isQuoted && inv.quoted_price != null
                        ? `Quoted ₹${inv.quoted_price.toLocaleString('en-IN', { maximumFractionDigits: 2 })}`
                        : QUOTE_STATUS_LABELS[inv.quote_status] || inv.quote_status}
                    </span>
                  </td>
                  <td style={{ ...invTd, whiteSpace: 'nowrap', textAlign: 'right' }}>
                    <div style={{ display: 'inline-flex', gap: 12, alignItems: 'center' }}>
                      {canEdit && (
                        <button type="button" disabled={off} onClick={() => onResend(inv)}
                          style={needsResend ? { ...linkBtn, opacity: off ? 0.6 : 1 } : { ...linkBtn, fontWeight: 500, fontSize: 11.5, color: TEXT.muted, opacity: off ? 0.6 : 1 }}
                          title={lockTitle || "Re-reads the vendor's email from the vendor master and sends the RFQ again"}>
                          {busy === `resend-${inv.id}` ? 'Sending…' : 'Resend'}
                        </button>
                      )}
                      {canOpenComparison && (isQuoted
                        ? <button type="button" disabled={locked} title={lockTitle} onClick={() => onViewQuote(inv)} style={{ ...linkBtn, opacity: locked ? 0.45 : 1, cursor: locked ? 'not-allowed' : 'pointer' }}>View</button>
                        : canEdit && <button type="button" disabled={off} title={lockTitle} onClick={() => onRecordQuote(inv)} style={{ ...linkBtn, opacity: off ? 0.45 : 1, cursor: off ? 'not-allowed' : 'pointer' }}>Record quote</button>)}
                    </div>
                  </td>
                </tr>
              )
            })}
          </tbody>
        </table>
      </div>
    </div>
  )
}

/** After sending: email the RFQ to more vendors from the vendor master. */
function InviteMoreSheet({ rfq, invited, onClose, onSaved }: {
  rfq: RFQ
  invited: RfqInvite[]
  onClose: () => void
  onSaved: (r: RfqInvites, addedVendorIds: number[]) => void
}) {
  const [vendors, setVendors] = useState<ProcurementVendor[] | null>(null)
  const [picked, setPicked] = useState<number[]>([])
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')
  const [hint, setHint] = useState('')

  useEffect(() => {
    vendorsApi.list({ status: 'active' })
      .then(setVendors)
      .catch((err) => { setVendors([]); setError(extractErrorMessages(err, 'Could not load the vendor master.').join(' ')) })
  }, [])

  const invitedIds = new Set(invited.map((i) => i.vendor_id))
  const available = (vendors || []).filter((v) => !invitedIds.has(v.id) && !picked.includes(v.id))
  const options = available.map((v) => ({
    value: String(v.id),
    label: `${v.name} (${v.code})${v.contact_email ? ` — ${v.contact_email}` : ' — no email, can’t be invited'}`,
  }))
  const noEmailCount = available.filter((v) => !v.contact_email).length

  const pick = (val: string) => {
    const v = (vendors || []).find((x) => String(x.id) === val)
    if (!v) return
    if (!v.contact_email) {
      setHint(`${v.name} has no email in the vendor master — add it in Procurement › Vendors, then invite them.`)
      return
    }
    setHint('')
    setPicked((s) => [...s, v.id])
  }

  const save = async () => {
    if (!picked.length) { setError('Pick at least one vendor to invite.'); return }
    setBusy(true); setError('')
    try {
      const r = await rfqInvitesApi.add(rfq.id, picked)
      onSaved(r, picked)
    } catch (err) {
      setError(extractErrorMessages(err, 'Could not invite the vendors.').join(' '))
      setBusy(false)
    }
  }

  const close = () => { if (!busy) onClose() }

  return (
    <FormSheet width={560} icon="send" title={`Invite more vendors — ${rfq.rfq_number}`} subtitle="The RFQ is emailed to each vendor as soon as you save, with the same quote-by date and note."
      onClose={close} busy={busy}
      footer={<>
        <button type="button" onClick={close} disabled={busy} style={sheetBtn('secondary', SHEET.INK, busy)}>Cancel</button>
        <button type="button" data-tour="rfq-invite-more-save" onClick={save} disabled={busy || !picked.length} style={sheetBtn('primary', SHEET.BLUE, busy || !picked.length)}>
          <SheetIcon name="send" size={16} />{busy ? 'Sending…' : `Invite & email${picked.length ? ` (${picked.length})` : ''}`}
        </button>
      </>}>
      <div style={{ padding: '20px 24px' }}>
        {error && <div style={{ padding: '10px 14px', marginBottom: 16, borderRadius: 10, background: 'rgba(220,38,38,0.08)', border: '1px solid rgba(220,38,38,0.2)', color: '#b91c1c', fontSize: 13 }}>{error}</div>}
        <SheetSection icon="building" title="Vendors">
          <label style={sheetLabel}>Add a vendor</label>
          <div data-tour="rfq-invite-more-vendor">
            <SearchableSelect value="" onChange={pick} options={options}
              placeholder={vendors === null ? 'Loading vendors…' : options.length ? 'Search the vendor master…' : 'Every active vendor is already invited'} disabled={vendors === null} />
          </div>
          {hint && <p style={{ fontSize: 12, color: '#b45309', margin: '6px 0 0' }}>{hint}</p>}
          {noEmailCount > 0 && <p style={{ fontSize: 12, color: SHEET.MUTED, margin: '6px 0 0' }}>{noEmailCount} vendor(s) have no email in the vendor master and can&apos;t be invited until one is added (Procurement › Vendors).</p>}
          {picked.length > 0 && (
            <div style={{ display: 'flex', flexDirection: 'column', gap: 6, marginTop: 12 }}>
              {picked.map((id) => {
                const v = (vendors || []).find((x) => x.id === id)
                if (!v) return null
                return (
                  <div key={id} style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', gap: 8, padding: '7px 10px', borderRadius: 10, border: `1px solid ${SHEET.LINE}` }}>
                    <div style={{ minWidth: 0 }}>
                      <div style={{ fontSize: 13, fontWeight: 600, color: SHEET.INK }}>{v.name} <span style={{ fontWeight: 400, color: SHEET.MUTED }}>({v.code})</span></div>
                      <div style={{ fontSize: 12, color: SHEET.MUTED }}>{v.contact_email}</div>
                    </div>
                    <button type="button" onClick={() => setPicked((s) => s.filter((x) => x !== id))} disabled={busy} style={{ ...linkBtn, color: '#b91c1c' }}>Remove</button>
                  </div>
                )
              })}
            </div>
          )}
          {invited.length > 0 && <p style={{ fontSize: 12, color: SHEET.MUTED, margin: '12px 0 0' }}>Already invited: {invited.map((i) => i.vendor_name).join(', ')}</p>}
        </SheetSection>
      </div>
    </FormSheet>
  )
}

/** Draft RFQ: pick more lines of this requisition for this RFQ's buyer. Eligible = not yet ordered, no RFQ yet, stock check done. */
function AddLinesSheet({ rfq, currentIds, onClose, onSaved }: {
  rfq: RFQ
  currentIds: number[]
  onClose: () => void
  onSaved: () => void
}) {
  const [rows, setRows] = useState<MyLineRow[] | null>(null)
  const [picked, setPicked] = useState<number[]>([])
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')

  useEffect(() => {
    let alive = true
    p2pApi.myLines({ p2p_request_id: rfq.p2p_request_id, ...(rfq.buyer_id ? { buyer_id: rfq.buyer_id } : {}), limit: 500 })
      .then((d) => { if (alive) setRows(d.rows) })
      .catch((err) => { if (alive) { setRows([]); setError(extractErrorMessages(err, 'Could not load the lines of this requisition.').join(' ')) } })
    return () => { alive = false }
  }, [rfq.p2p_request_id, rfq.buyer_id])

  const mine = new Set(currentIds)
  const offered = (rows || []).filter((r) => !mine.has(r.pr_item_id))
  const eligible = offered.filter((r) => r.open_to_order > 1e-6 && r.state === 'to_quote' && r.rfqs.every((q) => q.id === rfq.id))
  const blocked = offered.filter((r) => !eligible.includes(r) && r.open_to_order > 1e-6)
  const whyNot = (r: MyLineRow) => {
    const other = r.rfqs.find((q) => q.id !== rfq.id)
    return other ? `already on RFQ ${other.rfq_number}` : r.state_label.toLowerCase()
  }
  const toggle = (id: number) => setPicked((s) => (s.includes(id) ? s.filter((x) => x !== id) : [...s, id]))
  const close = () => { if (!busy) onClose() }

  const save = async () => {
    if (!picked.length) { setError('Tick at least one line to add.'); return }
    setBusy(true); setError('')
    try {
      await rfqApi.setLines(rfq.id, [...currentIds, ...picked])
      onSaved()
    } catch (err) {
      setError(extractErrorMessages(err, 'Could not add the lines to this RFQ.').join(' '))
      setBusy(false)
    }
  }

  return (
    <FormSheet width={600} icon="list" title="Add lines to this RFQ" subtitle={`${rfq.rfq_number} · ${rfq.p2p_number || 'requisition'}${rfq.buyer_name ? ` · purchaser ${rfq.buyer_name}` : ''}`}
      onClose={close} busy={busy}
      footer={<>
        <button type="button" onClick={close} disabled={busy} style={sheetBtn('secondary', SHEET.INK, busy)}>Cancel</button>
        <button type="button" data-tour="rfq-add-lines-save" onClick={save} disabled={busy || !picked.length} style={sheetBtn('primary', SHEET.BLUE, busy || !picked.length)}>
          <SheetIcon name="check" size={16} />{busy ? 'Adding…' : `Add${picked.length ? ` (${picked.length})` : ''}`}
        </button>
      </>}>
      <div style={{ padding: '20px 24px' }}>
        <SheetError error={error} />
        <SheetSection icon="list" title="Lines you can add">
          {rows === null && <p style={{ fontSize: 13, color: SHEET.MUTED, margin: 0 }}>Loading lines…</p>}
          {rows !== null && eligible.length === 0 && (
            <p style={{ fontSize: 13, color: SHEET.MUTED, margin: 0 }}>No other line of this requisition is ready for an RFQ with this purchaser. A line is ready when its stock check is done, it has not been ordered and it is on no other RFQ.</p>
          )}
          <div style={{ display: 'flex', flexDirection: 'column', gap: 6 }}>
            {eligible.map((r) => (
              <label key={r.pr_item_id} style={{ display: 'flex', alignItems: 'center', gap: 10, padding: '8px 10px', borderRadius: 10, border: `1px solid ${SHEET.LINE}`, cursor: 'pointer' }}>
                <input type="checkbox" checked={picked.includes(r.pr_item_id)} onChange={() => toggle(r.pr_item_id)} disabled={busy} />
                <span style={{ flex: 1, minWidth: 0 }}>
                  <span style={{ fontSize: 13, fontWeight: 600, color: SHEET.INK }}>{r.item_name}</span>
                  <span style={{ display: 'block', fontSize: 12, color: SHEET.MUTED }}>{r.item_code || 'No item code'}</span>
                </span>
                <span style={{ fontSize: 12.5, color: SHEET.BODY, whiteSpace: 'nowrap' }}>{fmtQty(r.open_to_order)} {r.unit || ''} not yet ordered</span>
              </label>
            ))}
          </div>
          {blocked.length > 0 && (
            <div style={{ marginTop: 14 }}>
              <p style={{ ...sheetLabel, marginBottom: 4 }}>Not available now</p>
              {blocked.map((r) => <p key={r.pr_item_id} style={{ fontSize: 12.5, color: SHEET.MUTED, margin: '2px 0' }}>{r.item_name}: {whyNot(r)}</p>)}
            </div>
          )}
        </SheetSection>
      </div>
    </FormSheet>
  )
}
