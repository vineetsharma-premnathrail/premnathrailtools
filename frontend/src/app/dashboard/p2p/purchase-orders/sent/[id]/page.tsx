'use client'

// One vendor sent to Accounts (Sent to Accounts entry, 2026-11-26; inside Purchase Orders since 2026-11-27): what the buyer sent (awarded lines, terms, vendor
// papers), the POs made for it and the next step - Upload PO (Tally PO), Move to GRN once the PO is approved,
// Close PO when the balance will not come, Ask to reopen to take the vendor back. The URL carries a signed ref.

import { useCallback, useEffect, useState } from 'react'
import { useParams, useRouter } from 'next/navigation'
import { useRequireApp } from '@/hooks/useAuth'
import { useCan } from '@/lib/permissions'
import { poDeskApi, rfqApi } from '@/lib/api'
import { PoDeskHandoffDetail } from '@/types'
import { TEXT, GLASS, SHADOWS, BORDER } from '@/lib/theme'
import { secondaryBtnStyle, primaryBtnStyle, smallSecondaryBtnStyle, smallPrimaryBtnStyle, RowCount, Pill, DetailCard, DetailSummary, DetailGroup, DetailRow, chipBtnStyle } from '@/components/shared/ui'
import P2PNav from '@/components/p2p/P2PNav'
import RecordLink, { RECORD_BASE } from '@/components/p2p/RecordLink'
import { HANDOFF_STATE_HEX } from '@/components/p2p/RfqHandoffPanel'
import PoDeskUploadDialog from '@/components/p2p/PoDeskUploadDialog'
import ReuploadTallyPoDialog from '@/components/p2p/ReuploadTallyPoDialog'
import { AccountsPo, EPS, fmtQty, isApproved, isRejectedPo, mayMoveToGrn, poActionState, waitingText } from '@/components/p2p/poAccounts'
import ClosePoDialog from '@/components/p2p/ClosePoDialog'
import { FormSheet, SheetError, SheetIcon, SHEET, sheetBtn, sheetInput, sheetLabel, sheetHint } from '@/components/shared/FormSheet'
import ReopenRequestDialog from '@/components/p2p/ReopenRequestDialog'
import PoVendorActions from '@/components/p2p/PoVendorActions'
import PoApprovalSection from '@/components/p2p/PoApprovalSection'
import PoNo, { poDisplay, poLabel } from '@/components/p2p/PoNo'
import FileViewDownload from '@/components/shared/FileViewDownload'
import ConfirmDialog from '@/components/erp/ConfirmDialog'
import MessageDialog from '@/components/erp/MessageDialog'
import InvalidRecordLink from '@/components/erp/InvalidRecordLink'
import { extractErrorMessages } from '@/lib/validation'
import { formatDate, formatDateTime } from '@/lib/format'
import { useRecordId } from '@/lib/recordRef'
import { purposeLabel } from '@/lib/p2pPurpose'

const sectionStyle: React.CSSProperties = {
  borderRadius: 18, background: GLASS.card, backdropFilter: GLASS.blur, WebkitBackdropFilter: GLASS.blur,
  border: `1px solid ${GLASS.border}`, boxShadow: SHADOWS.glass(), padding: 20, marginBottom: 20,
}
const th: React.CSSProperties = { textAlign: 'left', padding: '8px 10px', fontSize: 11, fontWeight: 600, textTransform: 'uppercase', color: TEXT.muted, whiteSpace: 'nowrap', borderBottom: `1px solid ${BORDER.normal}` }
const td: React.CSSProperties = { padding: '8px 10px', fontSize: 12.5, color: TEXT.body, borderBottom: `1px solid ${BORDER.normal}`, verticalAlign: 'top' }
const linkBtn: React.CSSProperties = { background: 'none', border: 'none', padding: 0, cursor: 'pointer', color: '#2563eb', fontSize: 12.5, fontWeight: 600 }
const PO_STATUS: Record<string, { label: string; hex: string }> = {
  draft: { label: 'Not sent for approval yet', hex: '#d97706' }, issued: { label: 'Approved', hex: '#16a34a' },
  acknowledged: { label: 'Approved', hex: '#16a34a' }, partially_fulfilled: { label: 'Partly received', hex: '#d97706' },
  fulfilled: { label: 'Received', hex: '#16a34a' }, cancelled: { label: 'Cancelled', hex: '#94a3b8' },
}
type DeskPo = AccountsPo
/** Sub-tabs (owner, 2026-12-01), like the RFQ page: one section at a time. */
type SentTab = 'details' | 'documents' | 'orders'
const money = (n: number | null | undefined) => (n == null ? '—' : `₹${n.toLocaleString('en-IN', { minimumFractionDigits: 2, maximumFractionDigits: 2 })}`)

export default function SentToAccountsEntryPage() {
  const { isAuthorized, isLoading, user } = useRequireApp('p2p')
  const params = useParams()
  const router = useRouter()
  const { id: handoffId, error: linkError } = useRecordId(params.id as string)
  const { can, canFeature } = useCan()
  const canView = can('p2p', 'purchase_orders', 'view')
  const canCreate = can('p2p', 'purchase_orders', 'create')
  const canEdit = can('p2p', 'purchase_orders', 'edit')
  const seeDocs = canFeature('p2p', 'purchase_orders', 'documents', 'view')
  const seePrices = canFeature('p2p', 'purchase_orders', 'prices', 'view')

  const [h, setH] = useState<PoDeskHandoffDetail | null>(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | string[]>('')
  const [loadError, setLoadError] = useState('')
  const [notice, setNotice] = useState('')
  const [busy, setBusy] = useState(false)
  const [uploadOpen, setUploadOpen] = useState(false)
  const [moveTarget, setMoveTarget] = useState<DeskPo | null>(null)
  const [closeTarget, setCloseTarget] = useState<DeskPo | null>(null)
  const [reuploadTarget, setReuploadTarget] = useState<DeskPo | null>(null)
  const [papersOpen, setPapersOpen] = useState(false)
  const [reopenOpen, setReopenOpen] = useState(false)
  const [withdrawOpen, setWithdrawOpen] = useState(false)
  // null = not picked yet: opens on Purchase orders once the vendor has a PO, else Details (owner, 2026-12-03).
  const [tabPick, setTabPick] = useState<SentTab | null>(null)

  const load = useCallback(async (quiet = false) => {
    if (!handoffId) return
    if (!quiet) setLoading(true)
    setLoadError('')
    try {
      setH(await poDeskApi.handoff(handoffId))
    } catch (err) {
      setLoadError(extractErrorMessages(err, 'This Sent to Accounts entry could not be opened. It may have been removed, or you may not have access to Procurement › Purchase Orders.').join(' '))
    } finally {
      setLoading(false)
    }
  }, [handoffId])

  useEffect(() => { if (isAuthorized && canView && handoffId) load() }, [isAuthorized, canView, handoffId, load])

  if (isLoading || !isAuthorized) return null
  if (linkError) return (<div><P2PNav /><InvalidRecordLink message={linkError} listHref="/dashboard/p2p/purchase-orders" listLabel="Back to Purchase Orders" /></div>)
  if (!canView) return (<div><P2PNav /><p style={{ fontSize: 13, color: '#b91c1c' }}>You don&apos;t have &apos;View&apos; permission on Procurement › Purchase Orders. Ask an admin to add it to one of your roles in Organization › Role &amp; Permissions.</p></div>)

  const backBtn = <button type="button" data-tour="po-sent-detail-back" onClick={() => router.push('/dashboard/p2p/purchase-orders')} style={secondaryBtnStyle}>← Back</button>
  if (loading) return <div><P2PNav /><p style={{ fontSize: 13, color: TEXT.secondary }}>Loading…</p></div>
  if (loadError || !h) return (
    <div>
      <P2PNav />
      <div style={{ display: 'flex', justifyContent: 'flex-end', marginBottom: 14 }}>{backBtn}</div>
      <div role="alert" style={{ padding: '10px 14px', borderRadius: 10, background: 'rgba(220,38,38,0.08)', border: '1px solid rgba(220,38,38,0.2)', color: '#b91c1c', fontSize: 13 }}>{loadError || 'This Sent to Accounts entry could not be opened.'}</div>
    </div>
  )

  const withdrawn = !!h.withdrawn_at
  const pos = [...h.purchase_orders].sort((a, b) => (a.po_number || '').localeCompare(b.po_number || '', undefined, { numeric: true }))
  const livePos = pos.filter((p) => p.status !== 'cancelled')
  const reopenPending = h.reopen_request?.status === 'pending' ? h.reopen_request : null
  const remaining = h.lines.some((l) => l.remaining_qty > EPS)
  const iAskedReopen = !!reopenPending && ((reopenPending.requested_by_id != null && reopenPending.requested_by_id === user?.id)
    || (reopenPending.requested_by_id == null && !!user?.name && reopenPending.requested_by_name === user.name))
  const anyPrice = seePrices && h.lines.some((l) => l.unit_price != null)

  const newVendor = h.is_new_vendor || h.vendor.is_new
  const papersDone = !!h.papers_checked_at
  // Optional for now (owner, 2026-11-30): Upload PO does not wait for 'Papers checked' unless the server says it is required.
  const papersRequired = h.papers_required !== false
  // The Role & Permissions tick alone decides (owner, 2026-12-01): the buyer who chose the vendor may check papers and upload too.
  const papersReason = !canCreate ? "Checking the papers needs Create on Procurement › Purchase Orders. Ask an admin to add it to your role in Organization › Role & Permissions." : ''
  const uploadReason = !canCreate ? "Uploading a PO needs Create on Procurement › Purchase Orders. Ask an admin to add it to your role in Organization › Role & Permissions."
    : reopenPending ? 'A request to take this vendor back is waiting for approval; wait for the decision first.'
    : newVendor && papersRequired && !papersDone ? "This is a new vendor: check its papers (GST certificate and bank proof) first, then confirm with 'Papers checked'."
    : !remaining ? 'Every awarded quantity of this vendor is already on a PO.' : ''
  const canAskReopen = canEdit && !withdrawn && !reopenPending && h.state !== 'closed'
  const sentTabs: [SentTab, string][] = [
    // Lines sit inside Details, one tab (owner, 2026-12-03).
    ['details', 'Details'],
    ...(seeDocs ? [['documents', `Documents (${h.documents.length})`] as [SentTab, string]] : []),
    ['orders', `Purchase orders (${pos.length})`],
  ]
  const tab: SentTab = tabPick && sentTabs.some(([k]) => k === tabPick) ? tabPick : (pos.length > 0 ? 'orders' : 'details')

  const doMove = async () => {
    const po = moveTarget
    setMoveTarget(null)
    if (!po) return
    setBusy(true)
    try {
      await poDeskApi.moveToGrn(po.id)
      setNotice(`PO ${poLabel(po.po_number, po.tally_po_number)} was moved to GRN: the store can now receive it. The purchaser and the requester were told.`)
      await load(true)
    } catch (err) {
      setError(extractErrorMessages(err, `Could not move PO ${poLabel(po.po_number, po.tally_po_number)} to GRN.`))
    } finally { setBusy(false) }
  }

  const doWithdraw = async () => {
    setWithdrawOpen(false)
    if (!reopenPending) return
    setBusy(true)
    try {
      await rfqApi.withdrawReopenRequest(h.rfq.id, reopenPending.id)
      setNotice('The request to take this vendor back was withdrawn.')
      await load(true)
    } catch (err) {
      setError(extractErrorMessages(err, 'Could not withdraw the request. Reload the page and check its status.'))
    } finally { setBusy(false) }
  }

  const poActions = (po: DeskPo) => {
    const { open, approved, needsMove, moveWhy, closeWhy } = poActionState(po, h, canEdit, mayMoveToGrn(user, h, canFeature('p2p', 'purchase_requisitions', 'all_lines', 'edit')))
    if (!open) return null
    return (
      <div style={{ display: 'inline-flex', gap: 12, alignItems: 'center', flexWrap: 'wrap', justifyContent: 'flex-end' }}>
        {needsMove && (
          <button type="button" data-tour="po-sent-move-grn" disabled={!!moveWhy || busy} title={moveWhy || 'Let the store receive this PO'} onClick={() => { setNotice(''); setMoveTarget(po) }}
            style={{ ...linkBtn, opacity: moveWhy || busy ? 0.5 : 1, cursor: moveWhy || busy ? 'not-allowed' : 'pointer' }}>Move to GRN</button>
        )}
        {approved && (
          <button type="button" data-tour="po-sent-close-po" disabled={!!closeWhy || busy} title={closeWhy || 'Close the PO and write off what will not be received'} onClick={() => { setNotice(''); setCloseTarget(po) }}
            style={{ ...linkBtn, color: '#b91c1c', opacity: closeWhy || busy ? 0.5 : 1, cursor: closeWhy || busy ? 'not-allowed' : 'pointer' }}>Close PO</button>
        )}
      </div>
    )
  }

  return (
    <div>
      <P2PNav />
      <div style={{ display: 'flex', alignItems: 'flex-start', justifyContent: 'space-between', gap: 16, marginBottom: 20, flexWrap: 'wrap' }}>
        <div>
          <h1 style={{ fontSize: 22, fontWeight: 700, color: TEXT.heading, margin: '0 0 4px' }}>{h.vendor.name}</h1>
          <p style={{ fontSize: 13, color: TEXT.secondary, margin: 0 }}>Sent to Accounts · {h.rfq.number} · {h.pr.number}</p>
        </div>
        {backBtn}
      </div>

      <MessageDialog open={!!error} variant="error" title="Cannot Complete" message={error} onClose={() => setError('')} />
      <ConfirmDialog open={!!moveTarget} danger={false} title="Move to GRN?" confirmLabel="Move to GRN"
        message={moveTarget ? `PO ${poLabel(moveTarget.po_number, moveTarget.tally_po_number)} is approved. After this the store can receive the goods against it, and the purchaser and the requester are told. This cannot be undone.` : ''}
        onConfirm={doMove} onCancel={() => setMoveTarget(null)} />
      <ConfirmDialog open={withdrawOpen} title="Withdraw the request?" danger={false} confirmLabel="Withdraw request"
        message="The request to take this vendor back from Accounts is cancelled and nothing changes. You can ask again later."
        onConfirm={doWithdraw} onCancel={() => setWithdrawOpen(false)} />

      {notice && <div role="status" style={{ padding: '10px 14px', marginBottom: 16, borderRadius: 10, background: 'rgba(22,163,74,0.08)', border: '1px solid rgba(22,163,74,0.25)', color: '#166534', fontSize: 13 }}>{notice}</div>}
      {withdrawn && (
        <div role="status" style={{ padding: '10px 14px', marginBottom: 16, borderRadius: 10, background: '#f1f5f9', border: '1px solid #cbd5e1', color: '#334155', fontSize: 13 }}>
          This vendor was taken back from Accounts on {formatDate(h.withdrawn_at)}{h.withdrawn_reason ? `: ${h.withdrawn_reason}` : ''}. Nothing more can be done here; if the purchaser sends it again it appears as a new entry.
        </div>
      )}
      {reopenPending && !withdrawn && (
        <div data-tour="po-sent-reopen-banner" role="status" style={{ padding: '12px 16px', marginBottom: 16, borderRadius: 12, background: '#fef2f2', border: '1px solid rgba(220,38,38,0.25)', color: '#991b1b', fontSize: 13, display: 'flex', gap: 12, alignItems: 'center', justifyContent: 'space-between', flexWrap: 'wrap' }}>
          <span style={{ flex: '1 1 320px', minWidth: 0 }}>
            <b>A request to take this vendor back is waiting for approval.</b>{' '}
            Asked by {reopenPending.requested_by_name || 'someone'} on {formatDate(reopenPending.created_at)}: &ldquo;{reopenPending.reason}&rdquo;.{' '}
            Until it is decided, uploading, moving and closing are paused. If it is approved, the PO is cancelled — cancel it in Tally too.
          </span>
          {iAskedReopen && <button type="button" disabled={busy} onClick={() => setWithdrawOpen(true)} style={{ ...smallSecondaryBtnStyle, opacity: busy ? 0.6 : 1 }}>Withdraw request</button>}
        </div>
      )}

      <div data-tour="po-sent-tabs" role="tablist" aria-label="Sections" style={{ display: 'flex', gap: 8, flexWrap: 'wrap', marginBottom: 16 }}>
        {sentTabs.map(([k, label]) => (
          <button key={k} type="button" role="tab" aria-selected={tab === k} data-tour={`po-sent-tab-${k}`} onClick={() => setTabPick(k)} style={chipBtnStyle(tab === k)}>{label}</button>
        ))}
      </div>

      {tab === 'details' && (
      <DetailCard tour="po-sent-detail-meta">
        <DetailSummary
          title={`${h.rfq.number} · ${h.vendor.name}`}
          text={`Sent to Accounts by ${h.sent_by_name || 'the purchaser'} on ${formatDateTime(h.sent_at)}. Make the PO in Tally for the lines below and upload it here.`}
          meta={<>
            <Pill label={withdrawn ? 'Taken back' : h.state_label} hex={HANDOFF_STATE_HEX[withdrawn ? 'withdrawn' : h.state] || '#64748b'} />
            {h.vendor.is_new && <Pill label="New vendor" hex="#d97706" title="No PO was ever made with this vendor; check the shared documents before you set it up." />}
            {reopenPending && <Pill label="Reopen requested" hex="#dc2626" />}
          </>}
        />
        <DetailGroup title="Requisition and RFQ">
          <DetailRow label="RFQ"><RecordLink base={RECORD_BASE.rfq} row={h.rfq} allowed={can('p2p', 'rfq', 'view')} title="Open the RFQ">{h.rfq.number}</RecordLink></DetailRow>
          <DetailRow label="Requisition"><RecordLink base={RECORD_BASE.pr} row={h.pr} title="Open the requisition">{h.pr.number}</RecordLink></DetailRow>
          <DetailRow label="Purpose">{purposeLabel(h.pr.purpose)}</DetailRow>
          <DetailRow label="Project / charged to">{h.pr.project_label}</DetailRow>
          <DetailRow label="Requester">{h.pr.requester_name}</DetailRow>
          <DetailRow label="Purchaser">{h.rfq.buyer_name}</DetailRow>
        </DetailGroup>
        <DetailGroup title="Vendor">
          <DetailRow label="Vendor">{h.vendor.id ? <RecordLink base={RECORD_BASE.vendor} row={h.vendor} allowed={can('p2p', 'vendors', 'view')} title="Open the vendor">{h.vendor.name}</RecordLink> : h.vendor.name}</DetailRow>
          <DetailRow label="GSTIN">{h.vendor.gstin}</DetailRow>
          <DetailRow label="Vendor status">{h.vendor.status ? h.vendor.status.charAt(0).toUpperCase() + h.vendor.status.slice(1).replace(/_/g, ' ') : null}</DetailRow>
          {newVendor && (
            <DetailRow label="Papers (GST, bank proof)">
              {papersDone
                ? `Checked by ${h.papers_checked_by_name || 'an Accounts user'} on ${formatDate(h.papers_checked_at)}${h.papers_check_note ? ` — ${h.papers_check_note}` : ''}`
                : papersRequired
                  ? 'Not checked yet — an Accounts user must check the shared papers before the PO is uploaded.'
                  : 'Not checked — optional for now; the PO can be uploaded without it.'}
            </DetailRow>
          )}
        </DetailGroup>
        {/* Where the goods go (owner, 2026-12-03): each ship-to plant of the lines with its address, for the Tally PO. */}
        <DetailGroup title="Ship to">
          {[...new Map(h.lines.filter((l) => l.ship_to).map((l) => [l.ship_to as string, l.ship_to_address || null])).entries()].map(([plant, addr]) => (
            <DetailRow key={plant} label={plant}>
              {addr || <span style={{ color: TEXT.muted }}>No address saved for this plant - add it in Organization › Branches › {plant.replace(/\s*\([^)]*\)\s*$/, '')} › Addresses</span>}
            </DetailRow>
          ))}
          {!h.lines.some((l) => l.ship_to) && <DetailRow label="Plant">{null}</DetailRow>}
        </DetailGroup>
        <DetailGroup title="Terms from the RFQ" last={!h.note}>
          <DetailRow label="Payment terms">{h.rfq.payment_terms}</DetailRow>
          {h.delivery_days != null && (
            <DetailRow label="Delivery (from the purchaser)">{`${h.delivery_days} day${h.delivery_days === 1 ? '' : 's'} after the PO date`}</DetailRow>
          )}
          <DetailRow label="Delivery lead time">{h.rfq.delivery_lead_time}</DetailRow>
          <DetailRow label="Late delivery clause">{h.rfq.late_delivery_clause}</DetailRow>
        </DetailGroup>
        {h.note && (
          <DetailGroup title="Note from the purchaser" last>
            <DetailRow label="Note">{h.note}</DetailRow>
          </DetailGroup>
        )}
      </DetailCard>
      )}

      {/* Next step (Upload PO, papers, Ask to reopen) sits with the POs it makes. */}
      {tab === 'orders' && !withdrawn && (
        <div data-tour="po-sent-actions" style={sectionStyle}>
          <h2 style={{ fontSize: 15, fontWeight: 700, color: TEXT.heading, margin: '0 0 6px' }}>Next step</h2>
          <p style={{ fontSize: 13, color: TEXT.secondary, margin: '0 0 12px' }}>
            {remaining
              ? 'Make the PO in Tally for this vendor, then Upload PO: it goes to the purchaser, who adds the terms pages and sends it to the PO approvers and a Director. When it is approved, the purchaser sends it to the vendor and clicks Move to GRN so the store can receive it.'
              : 'Every awarded quantity is on a PO. When a PO is approved, the purchaser clicks Move to GRN so the store can receive it. A PO that will not be received in full can be closed short.'}
          </p>
          {/* Papers are optional (owner, 2026-12-02: remove the banner); it shows again only if they are made compulsory. */}
          {newVendor && papersRequired && (
            <div data-tour="po-sent-papers" style={{ padding: '10px 12px', marginBottom: 12, borderRadius: 10, fontSize: 12.5, display: 'flex', gap: 12, alignItems: 'center', justifyContent: 'space-between', flexWrap: 'wrap',
              background: papersDone ? '#f0fdf4' : '#fffbeb', border: `1px solid ${papersDone ? 'rgba(22,163,74,0.3)' : 'rgba(217,119,6,0.35)'}`, color: papersDone ? '#166534' : '#92400e' }}>
              <span style={{ flex: '1 1 320px', minWidth: 0 }}>
                {papersDone
                  ? <><b>Papers checked</b> by {h.papers_checked_by_name || 'an Accounts user'} on {formatDate(h.papers_checked_at)}{h.papers_check_note ? `: ${h.papers_check_note}` : ''}.</>
                  : papersRequired
                    ? <><b>New vendor — check the papers first.</b> Open the shared GST certificate and bank proof below, then confirm. Upload PO stays off until then.{papersReason ? ` ${papersReason}` : ''}</>
                    : <><b>New vendor.</b> Checking its papers (GST certificate, bank proof) is optional for now — you can upload the PO without it, or open the shared files below and confirm with Papers checked.{papersReason ? ` ${papersReason}` : ''}</>}
              </span>
              {!papersDone && !papersReason && (
                <button type="button" data-tour="po-sent-papers-btn" disabled={busy} onClick={() => { setNotice(''); setPapersOpen(true) }} style={{ ...smallSecondaryBtnStyle, opacity: busy ? 0.6 : 1 }}>Papers checked</button>
              )}
            </div>
          )}
          <div style={{ display: 'flex', gap: 10, flexWrap: 'wrap', alignItems: 'center' }}>
            {remaining && (
              <button type="button" data-tour="po-sent-upload-btn" disabled={!!uploadReason || busy} title={uploadReason || 'Upload the Tally PO of this vendor'}
                onClick={() => { setNotice(''); setUploadOpen(true) }} style={{ ...primaryBtnStyle, opacity: uploadReason || busy ? 0.55 : 1, cursor: uploadReason || busy ? 'not-allowed' : 'pointer' }}>Upload PO</button>
            )}
            {canAskReopen && (
              <button type="button" data-tour="po-sent-reopen-btn" disabled={busy} onClick={() => { setNotice(''); setReopenOpen(true) }}
                title="Ask to take this vendor back from Accounts (needs Accounts and the RFQ's purchaser to approve)" style={secondaryBtnStyle}>Ask to reopen</button>
            )}
          </div>
          {uploadReason && remaining && <p style={{ fontSize: 12, color: TEXT.muted, margin: '8px 0 0' }}>Upload PO: {uploadReason}</p>}
        </div>
      )}

      {tab === 'details' && (
      <div data-tour="po-sent-lines" style={sectionStyle}>
        <h2 style={{ fontSize: 15, fontWeight: 700, color: TEXT.heading, margin: '0 0 12px' }}>Awarded lines</h2>
        <div style={{ overflowX: 'auto' }}>
          <table style={{ width: '100%', borderCollapse: 'collapse', minWidth: 600 }}>
            <thead><tr>
              <th style={th}>Item<RowCount count={h.lines.length} /></th>
              <th style={th}>For project</th>
              <th style={th}>Ship to</th>
              <th style={{ ...th, textAlign: 'right' }}>Awarded</th><th style={{ ...th, textAlign: 'right' }}>On a PO</th><th style={{ ...th, textAlign: 'right' }}>Left</th>
              {anyPrice && <><th style={{ ...th, textAlign: 'right' }}>Rate</th><th style={{ ...th, textAlign: 'right' }}>GST %</th></>}
            </tr></thead>
            <tbody>
              {h.lines.map((l) => (
                <tr key={l.pr_item_id}>
                  <td style={td}>{l.item_code && <span style={{ fontWeight: 700, color: TEXT.heading }}>
                    <RecordLink base={RECORD_BASE.item} row={l} idKey="store_item_id" allowed={can('store', 'items', 'view')} title="Open the item" style={{ color: TEXT.heading, fontWeight: 700 }}>{l.item_code}</RecordLink> — </span>}{l.item_name}</td>
                  <td style={td}>{l.order_project_display || (l.project_inhouse === 'Project' ? h.pr.project_label : l.project_inhouse) || h.pr.project_label || '—'}</td>
                  <td style={td}>{l.ship_to || '—'}{l.ship_to_address && <div style={{ fontSize: 12, color: TEXT.muted, whiteSpace: 'normal', minWidth: 200 }}>{l.ship_to_address}</div>}</td>
                  <td style={{ ...td, textAlign: 'right', whiteSpace: 'nowrap' }}>{fmtQty(l.awarded_qty)} {l.unit || ''}</td>
                  <td style={{ ...td, textAlign: 'right', whiteSpace: 'nowrap' }}>{fmtQty(l.on_po_qty)}</td>
                  <td style={{ ...td, textAlign: 'right', whiteSpace: 'nowrap', fontWeight: 600 }}>{fmtQty(l.remaining_qty)}</td>
                  {anyPrice && <><td style={{ ...td, textAlign: 'right' }}>{money(l.unit_price)}</td><td style={{ ...td, textAlign: 'right' }}>{l.gst_rate != null ? `${l.gst_rate}%` : '—'}</td></>}
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
      )}

      {tab === 'documents' && seeDocs && (
        <div data-tour="po-sent-documents" style={sectionStyle}>
          <h2 style={{ fontSize: 15, fontWeight: 700, color: TEXT.heading, margin: '0 0 6px' }}>Documents shared by the purchaser</h2>
          <p style={{ fontSize: 12.5, color: TEXT.muted, margin: '0 0 12px' }}>Vendor papers from the vendor master (GST certificate, bank proof and so on) for setting the vendor up in Tally.</p>
          {h.documents.length === 0
            ? <p style={{ fontSize: 13, color: TEXT.secondary, margin: 0 }}>{h.vendor.is_new ? 'The purchaser shared no document for this new vendor. Ask the purchaser to send the GST certificate and a cancelled cheque or bank letter.' : 'The purchaser shared no document; the vendor is already known to Accounts.'}</p>
            : (
              <div style={{ display: 'flex', flexDirection: 'column', gap: 8 }}>
                {h.documents.map((d) => (
                  <div key={d.id} style={{ display: 'flex', alignItems: 'center', gap: 12, flexWrap: 'wrap' }}>
                    <span style={{ minWidth: 190, fontSize: 12.5, color: TEXT.muted }}>{d.doc_type_label || d.doc_type.replace(/_/g, ' ')}</span>
                    <FileViewDownload file={{ id: d.id, filename: d.file_name }} getBlob={() => poDeskApi.documentBlob(h.id, d.id)} />
                  </div>
                ))}
              </div>
            )}
        </div>
      )}

      {tab === 'orders' && (
      <div data-tour="po-sent-pos" style={sectionStyle}>
        <h2 style={{ fontSize: 15, fontWeight: 700, color: TEXT.heading, margin: '0 0 12px' }}>Purchase orders of this vendor</h2>
        {pos.length === 0 ? (
          <p style={{ fontSize: 13, color: TEXT.secondary, margin: 0 }}>No PO has been uploaded for this vendor yet.</p>
        ) : (
          <div style={{ overflowX: 'auto' }}>
            <table style={{ width: '100%', borderCollapse: 'collapse', minWidth: 720 }}>
              <thead><tr>
                {['PO', 'Tally PO no.', 'Status', 'Store', ...(seePrices ? ['Value (incl. tax)'] : []), ''].map((c, i) => <th key={i} style={{ ...th, textAlign: c.startsWith('Value') ? 'right' : 'left' }}>{c}{i === 0 && <RowCount count={pos.length} />}</th>)}
              </tr></thead>
              <tbody>
                {pos.map((po) => {
                  const approvedPo = isApproved(po, h.state)
                  const waiting = po.status !== 'cancelled' && !approvedPo && !['partially_fulfilled', 'fulfilled'].includes(po.status)
                  const st = waiting && po.waiting_on === 'buyer_terms' ? { label: "Waiting for purchaser's terms", hex: '#f59e0b' }
                    : waiting && po.waiting_on === 'accounts_reupload' ? { label: 'Returned - Accounts to upload a corrected Tally PO', hex: '#f59e0b' }
                    : waiting ? { label: waitingText(po), hex: po.approval && ['rejected', 'returned'].includes(po.approval.status) ? '#dc2626' : '#2563eb' }
                    : isRejectedPo(po) ? { label: 'Rejected in approval', hex: '#dc2626' }
                    : approvedPo && po.status === 'draft' ? { label: 'Approved', hex: '#16a34a' }
                    : PO_STATUS[po.status] || { label: po.status, hex: '#64748b' }
                  return (
                    <tr key={po.id} style={po.status === 'cancelled' ? { opacity: 0.6 } : undefined}>
                      <td style={{ ...td, fontWeight: 600, color: TEXT.heading, whiteSpace: 'nowrap' }}><RecordLink base={RECORD_BASE.po} row={po} title={`Open ${poLabel(po.po_number, po.tally_po_number)}`} style={{ color: TEXT.heading }}><PoNo po={po.po_number} tally={po.tally_po_number} stacked /></RecordLink></td>
                      <td style={{ ...td, whiteSpace: 'nowrap' }}>{po.external_ref || '—'}</td>
                      <td style={td}>
                        {po.closed_at ? <Pill label="Closed short" hex="#475569" title={po.close_reason || undefined} /> : <Pill label={st.label} hex={st.hex} />}
                        {po.closed_at && <div style={{ fontSize: 11.5, color: TEXT.muted, marginTop: 4 }}>Closed {formatDate(po.closed_at)}{po.closed_by_name ? ` by ${po.closed_by_name}` : ''}{po.close_reason ? `: ${po.close_reason}` : ''}</div>}
                      </td>
                      <td style={td}>
                        {po.released_to_store_at
                          ? <span>Sent to store {formatDate(po.released_to_store_at)}{po.released_to_store_by_name ? <span style={{ color: TEXT.muted }}> by {po.released_to_store_by_name}</span> : null}</span>
                          : po.store_release_required && po.status !== 'cancelled' ? <span style={{ color: '#7c3aed' }}>{approvedPo ? 'Approved - purchaser moves it to GRN' : 'After approval: purchaser moves it to GRN'}</span> : <span style={{ color: TEXT.muted }}>—</span>}
                        {po.items.some((i) => (i.closed_short_qty || 0) > 0) && (
                          <div style={{ fontSize: 11.5, color: '#b91c1c', marginTop: 4 }}>Written off: {po.items.filter((i) => (i.closed_short_qty || 0) > 0).map((i) => `${i.item_name} ${fmtQty(i.closed_short_qty)} ${i.unit || ''}`.trim()).join(', ')}</div>
                        )}
                      </td>
                      {seePrices && <td style={{ ...td, textAlign: 'right', whiteSpace: 'nowrap' }}>{money(po.total_value)}</td>}
                      <td style={{ ...td, textAlign: 'right' }}>
                        {/* The two terms pages behind the Tally PO (owner, 2026-12-01): Terms pages, Download PO + terms, Send to vendor after approval. */}
                        {/* Returned for a mistake in the Tally PO (2026-12-02): Accounts upload the corrected one; the PO number stays. */}
                        {po.status !== 'cancelled' && po.waiting_on === 'accounts_reupload' && canCreate && canEdit && (
                          <div style={{ marginBottom: 6 }}>
                            <button type="button" data-tour="po-sent-reupload-btn" disabled={busy || !!reopenPending} onClick={() => { setNotice(''); setReuploadTarget(po) }}
                              title={reopenPending ? 'A request to take this vendor back is waiting for approval; wait for the decision first.' : 'Upload the corrected Tally PO (number and PDF); the PO then goes to the purchaser for the terms pages'}
                              style={{ ...smallPrimaryBtnStyle, opacity: busy || reopenPending ? 0.55 : 1, cursor: busy || reopenPending ? 'not-allowed' : 'pointer' }}>Upload corrected Tally PO</button>
                          </div>
                        )}
                        {/* Terms pages / Download PO + terms / Send to vendor are the buyer's work, not Accounts' (owner, 2026-12-02):
                            on this Accounts page only the RFQ's buyer sees them. */}
                        {/* Accounts open / download the Tally PO they uploaded (owner, 2026-12-02); the bare file, no terms pages. */}
                        {po.status !== 'cancelled' && !(user?.id != null && user.id === h.rfq.buyer_id) && (
                          <div style={{ display: 'flex', justifyContent: 'flex-end', marginBottom: 6 }}>
                            <FileViewDownload hideName file={{ id: po.id, filename: po.document_filename || `${poDisplay(po.po_number, po.tally_po_number).replace(/\//g, '-')}.pdf` }}
                              getBlob={() => rfqApi.getPoDocumentBlob(po.rfq_id ?? h.rfq.id, po.id, false)} />
                          </div>
                        )}
                        {po.status !== 'cancelled' && user?.id != null && user.id === h.rfq.buyer_id && (
                          <div style={{ marginBottom: 6 }}>
                            <PoVendorActions poId={po.id} poNumber={po.po_number} tallyPoNumber={po.tally_po_number} refreshKey={`${po.status}-${h.state}-${po.waiting_on || ''}`} onChanged={() => load(true)} justify="flex-end" />
                          </div>
                        )}
                        {poActions(po)}
                      </td>
                    </tr>
                  )
                })}
              </tbody>
            </table>
          </div>
        )}
        {/* Who approves each live PO, from the moment it is uploaded (owner, 2026-12-03). */}
        {livePos.map((po) => (
          <div key={`appr-${po.id}`} style={{ borderTop: `1px solid ${BORDER.light}`, marginTop: 14, paddingTop: 4 }}>
            <PoApprovalSection poId={po.id} poNumber={po.po_number} tallyPoNumber={po.tally_po_number} refreshKey={`${po.status}-${po.waiting_on || ''}-${h.state}`} />
          </div>
        ))}
      </div>
      )}

      {uploadOpen && (
        <PoDeskUploadDialog handoff={h} onClose={() => setUploadOpen(false)}
          onUploaded={() => { setUploadOpen(false); setTabPick('orders'); setNotice("The PO was uploaded. It now goes to the purchaser, who adds the terms pages; saving them sends it for approval. When it is approved, the purchaser sends it to the vendor and moves it to GRN."); load(true) }} />
      )}
      {reuploadTarget && (
        <ReuploadTallyPoDialog poId={reuploadTarget.id} rfqId={reuploadTarget.rfq_id ?? h.rfq.id} poNumber={poLabel(reuploadTarget.po_number, reuploadTarget.tally_po_number)} currentTallyNo={reuploadTarget.external_ref}
          onClose={() => setReuploadTarget(null)}
          onDone={() => { const po = reuploadTarget; setReuploadTarget(null); setTabPick('orders'); setNotice(`The corrected Tally PO was uploaded for ${poLabel(po.po_number, po.tally_po_number)}. It now goes to the purchaser, who adds the terms pages; saving them sends it for approval.`); load(true) }} />
      )}
      {closeTarget && (
        <ClosePoDialog po={closeTarget} onClose={() => setCloseTarget(null)}
          onDone={(w) => {
            const po = closeTarget
            setCloseTarget(null)
            setNotice(`PO ${poLabel(po.po_number, po.tally_po_number)} was closed.${w.length ? ` Written off: ${w.map((x) => `${x.item_name} ${fmtQty(x.qty)} ${x.unit || ''}`.trim()).join(', ')}.` : ' Nothing was left to write off.'}`)
            load(true)
          }} />
      )}
      {papersOpen && (
        <PapersCheckedSheet handoffId={h.id} vendorName={h.vendor.name} onClose={() => setPapersOpen(false)}
          onDone={() => { setPapersOpen(false); setNotice('Papers recorded as checked. You can now upload the PO.'); load(true) }} />
      )}
      {reopenOpen && (
        <ReopenRequestDialog rfqId={h.rfq.id} rfqNumber={h.rfq.number}
          vendors={[{ vendor_quotation_id: h.vendor_quotation_id, vendor_name: h.vendor.name, po_numbers: livePos.map((p) => poLabel(p.po_number, p.tally_po_number)) }]}
          onClose={() => setReopenOpen(false)}
          onDone={() => { setReopenOpen(false); setNotice("Your request was sent. The RFQ's purchaser has been asked to approve it (your own approval counts as given); you will be told when it is decided."); load(true) }} />
      )}
    </div>
  )
}

/** New vendor: Accounts confirm the shared GST certificate and bank proof were checked; an optional note is kept. */
function PapersCheckedSheet({ handoffId, vendorName, onClose, onDone }: { handoffId: number; vendorName: string; onClose: () => void; onDone: () => void }) {
  const [note, setNote] = useState('')
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState<string | string[]>('')
  const close = () => { if (!busy) onClose() }
  const save = async () => {
    setBusy(true); setError('')
    try {
      await poDeskApi.papersChecked(handoffId, note.trim() || undefined)
      onDone()
    } catch (err) {
      setError(extractErrorMessages(err, 'Could not record the papers check. Try again.'))
      setBusy(false)
    }
  }
  return (
    <FormSheet width={520} icon="check" title="Papers checked" tour="po-sent-papers-sheet"
      subtitle={`${vendorName} is a new vendor: confirm you checked its GST certificate and bank proof.`}
      onClose={close} busy={busy}
      footer={<>
        <button type="button" onClick={close} disabled={busy} style={sheetBtn('secondary', SHEET.INK, busy)}>Cancel</button>
        <button type="button" data-tour="po-sent-papers-save" onClick={save} disabled={busy} style={sheetBtn('primary', SHEET.BLUE, busy)}>
          <SheetIcon name="check" size={16} />{busy ? 'Saving…' : 'Confirm papers checked'}
        </button>
      </>}>
      <div style={{ padding: '20px 24px' }}>
        <SheetError error={error} />
        <label htmlFor="papers-note" style={sheetLabel}>Note (optional)</label>
        <textarea id="papers-note" value={note} onChange={(e) => setNote(e.target.value)} rows={3} maxLength={1000} disabled={busy} style={{ ...sheetInput, height: 'auto', resize: 'vertical' }}
          placeholder="e.g. GSTIN verified on the GST portal; bank details match the cancelled cheque" />
        <p style={sheetHint}>Your name and today&apos;s date are kept with the entry. Uploading the PO is allowed after this.</p>
      </div>
    </FormSheet>
  )
}
