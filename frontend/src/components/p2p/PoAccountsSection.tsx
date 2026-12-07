'use client'

// The "Accounts" tab of a PO in Procurement > Purchase Orders > All POs: for a PO made from "Send to Accounts" it shows
// where the vendor stands with Accounts and offers Move to GRN, Close PO and Ask to reopen (same switches and
// reasons as the Sent to Accounts entry page, which stays the place for papers check and Upload PO).
import { useCallback, useEffect, useState } from 'react'
import Link from 'next/link'
import { poDeskApi, rfqApi } from '@/lib/api'
import { PoDeskHandoffDetail } from '@/types'
import { useAuth } from '@/hooks/useAuth'
import { useCan } from '@/lib/permissions'
import { TEXT } from '@/lib/theme'
import { formatDate } from '@/lib/format'
import { extractErrorMessages } from '@/lib/validation'
import { Pill, secondaryBtnStyle, smallSecondaryBtnStyle } from '@/components/shared/ui'
import ConfirmDialog from '@/components/erp/ConfirmDialog'
import MessageDialog from '@/components/erp/MessageDialog'
import ClosePoDialog from '@/components/p2p/ClosePoDialog'
import ReopenRequestDialog from '@/components/p2p/ReopenRequestDialog'
import { HANDOFF_STATE_HEX } from '@/components/p2p/RfqHandoffPanel'
import { poLabel } from '@/components/p2p/PoNo'
import { fmtQty, isRejectedPo, mayMoveToGrn, poActionState } from '@/components/p2p/poAccounts'

const note: React.CSSProperties = { fontSize: 12.5, color: TEXT.muted, margin: 0 }
const actionBtn = (busy: boolean, off: boolean, danger = false): React.CSSProperties => ({
  ...smallSecondaryBtnStyle, ...(danger ? { color: '#b91c1c' } : {}), opacity: busy || off ? 0.5 : 1, cursor: busy || off ? 'not-allowed' : 'pointer',
})

export default function PoAccountsSection({ handoffId, handoffRef, poId, onChanged }: {
  handoffId: number
  /** Signed ref of the Sent to Accounts entry (for the link). */
  handoffRef: string | null
  poId: number
  /** Something changed (moved to GRN / closed / reopen asked): the parent reloads the PO and the list. */
  onChanged: () => void
}) {
  const { user } = useAuth()
  const { can, canFeature } = useCan()
  const canEdit = can('p2p', 'purchase_orders', 'edit')
  const [h, setH] = useState<PoDeskHandoffDetail | null>(null)
  const [loadError, setLoadError] = useState('')
  const [error, setError] = useState<string | string[]>('')
  const [notice, setNotice] = useState('')
  const [busy, setBusy] = useState(false)
  const [moveOpen, setMoveOpen] = useState(false)
  const [closeOpen, setCloseOpen] = useState(false)
  const [reopenOpen, setReopenOpen] = useState(false)
  const [withdrawOpen, setWithdrawOpen] = useState(false)

  const load = useCallback(async () => {
    setLoadError('')
    try {
      setH(await poDeskApi.handoff(handoffId))
    } catch (err) {
      setLoadError(extractErrorMessages(err, 'The Accounts details of this PO could not be loaded. Reload the page; if it keeps failing, ask an admin to check your access to Procurement › Purchase Orders.').join(' '))
    }
  }, [handoffId])
  useEffect(() => { load() }, [load])

  if (loadError) {
    return (
      <div role="alert" style={{ padding: '10px 14px', borderRadius: 10, background: 'rgba(220,38,38,0.08)', border: '1px solid rgba(220,38,38,0.2)', color: '#b91c1c', fontSize: 13, display: 'flex', gap: 12, alignItems: 'center', justifyContent: 'space-between' }}>
        <span>{loadError}</span>
        <button type="button" onClick={load} style={smallSecondaryBtnStyle}>Try again</button>
      </div>
    )
  }
  if (!h) return <p role="status" style={note}>Loading…</p>

  const po = h.purchase_orders.find((p) => p.id === poId)
  const withdrawn = !!h.withdrawn_at
  const reopenPending = h.reopen_request?.status === 'pending' ? h.reopen_request : null
  const iAskedReopen = !!reopenPending && ((reopenPending.requested_by_id != null && reopenPending.requested_by_id === user?.id)
    || (reopenPending.requested_by_id == null && !!user?.name && reopenPending.requested_by_name === user.name))
  const canAskReopen = canEdit && !withdrawn && !reopenPending && h.state !== 'closed'
  const st = po ? poActionState(po, h, canEdit, mayMoveToGrn(user, h, canFeature('p2p', 'purchase_requisitions', 'all_lines', 'edit'))) : null
  const livePos = h.purchase_orders.filter((p) => p.status !== 'cancelled')
  const entryHref = handoffRef ? `/dashboard/p2p/purchase-orders/sent/${handoffRef}` : null

  const doMove = async () => {
    setMoveOpen(false)
    if (!po) return
    setBusy(true)
    try {
      await poDeskApi.moveToGrn(po.id)
      setNotice(`PO ${poLabel(po.po_number, po.tally_po_number)} was moved to GRN: the store can now receive it. The purchaser and the requester were told.`)
      await load()
      onChanged()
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
      await load()
      onChanged()
    } catch (err) {
      setError(extractErrorMessages(err, 'Could not withdraw the request. Reload the page and check its status.'))
    } finally { setBusy(false) }
  }

  return (
    <div data-tour="p2p-pot-accounts">
      <MessageDialog open={!!error} variant="error" title="Cannot Complete" message={error} onClose={() => setError('')} />
      <ConfirmDialog open={moveOpen} danger={false} title="Move to GRN?" confirmLabel="Move to GRN"
        message={po ? `PO ${poLabel(po.po_number, po.tally_po_number)} is approved. After this the store can receive the goods against it, and the purchaser and the requester are told. This cannot be undone.` : ''}
        onConfirm={doMove} onCancel={() => setMoveOpen(false)} />
      <ConfirmDialog open={withdrawOpen} title="Withdraw the request?" danger={false} confirmLabel="Withdraw request"
        message="The request to take this vendor back from Accounts is cancelled and nothing changes. You can ask again later."
        onConfirm={doWithdraw} onCancel={() => setWithdrawOpen(false)} />

      {notice && <div role="status" style={{ padding: '10px 14px', marginBottom: 12, borderRadius: 10, background: 'rgba(22,163,74,0.08)', border: '1px solid rgba(22,163,74,0.25)', color: '#166534', fontSize: 13 }}>{notice}</div>}

      <div style={{ display: 'flex', gap: 8, alignItems: 'center', flexWrap: 'wrap', marginBottom: 6 }}>
        <Pill label={withdrawn ? 'Taken back' : h.state_label} hex={HANDOFF_STATE_HEX[withdrawn ? 'withdrawn' : h.state] || '#64748b'} />
        {reopenPending && <Pill label="Reopen requested" hex="#dc2626" />}
      </div>
      <p style={{ ...note, marginBottom: 10 }}>
        Sent to Accounts by {h.sent_by_name || 'the purchaser'} on {formatDate(h.sent_at)} · {h.rfq.number}{po?.external_ref ? ` · Tally PO ${po.external_ref}` : ''}
      </p>

      {withdrawn && (
        <div role="status" style={{ padding: '10px 14px', marginBottom: 12, borderRadius: 10, background: '#f1f5f9', border: '1px solid #cbd5e1', color: '#334155', fontSize: 13 }}>
          This vendor was taken back from Accounts on {formatDate(h.withdrawn_at)}{h.withdrawn_reason ? `: ${h.withdrawn_reason}` : ''}. Nothing more can be done on this PO.
        </div>
      )}
      {reopenPending && !withdrawn && (
        <div role="status" style={{ padding: '10px 14px', marginBottom: 12, borderRadius: 10, background: '#fef2f2', border: '1px solid rgba(220,38,38,0.25)', color: '#991b1b', fontSize: 13 }}>
          <b>A request to take this vendor back is waiting for approval.</b>{' '}
          Asked by {reopenPending.requested_by_name || 'someone'} on {formatDate(reopenPending.created_at)}: &ldquo;{reopenPending.reason}&rdquo;.{' '}
          Until it is decided, moving and closing are paused.
          {iAskedReopen && <div style={{ marginTop: 8 }}><button type="button" disabled={busy} onClick={() => setWithdrawOpen(true)} style={{ ...smallSecondaryBtnStyle, opacity: busy ? 0.6 : 1 }}>Withdraw request</button></div>}
        </div>
      )}

      {po && po.closed_at && (
        <p style={{ ...note, marginBottom: 10 }}>Closed short on {formatDate(po.closed_at)}{po.closed_by_name ? ` by ${po.closed_by_name}` : ''}{po.close_reason ? `: ${po.close_reason}` : ''}.
          {po.items.some((i) => (i.closed_short_qty || 0) > 0) ? ` Written off: ${po.items.filter((i) => (i.closed_short_qty || 0) > 0).map((i) => `${i.item_name} ${fmtQty(i.closed_short_qty)} ${i.unit || ''}`.trim()).join(', ')}.` : ''}</p>
      )}
      {po && po.released_to_store_at && (
        <p style={{ ...note, marginBottom: 10 }}>Sent to store on {formatDate(po.released_to_store_at)}{po.released_to_store_by_name ? ` by ${po.released_to_store_by_name}` : ''}.</p>
      )}

      {!withdrawn && (
        <div style={{ display: 'flex', gap: 8, flexWrap: 'wrap', alignItems: 'center', marginBottom: 8 }}>
          {po && st && st.open && st.needsMove && (
            <button type="button" data-tour="p2p-pot-move-grn" disabled={!!st.moveWhy || busy} title={st.moveWhy || 'Let the store receive this PO'}
              onClick={() => { setNotice(''); setMoveOpen(true) }} style={actionBtn(busy, !!st.moveWhy)}>Move to GRN</button>
          )}
          {po && st && st.open && st.approved && (
            <button type="button" data-tour="p2p-pot-close-po" disabled={!!st.closeWhy || busy} title={st.closeWhy || 'Close the PO and write off what will not be received'}
              onClick={() => { setNotice(''); setCloseOpen(true) }} style={actionBtn(busy, !!st.closeWhy, true)}>Close PO</button>
          )}
          {canAskReopen && (
            <button type="button" data-tour="p2p-pot-reopen" disabled={busy} title="Ask to take this vendor back from Accounts (needs Accounts and the RFQ's purchaser to approve)"
              onClick={() => { setNotice(''); setReopenOpen(true) }} style={{ ...secondaryBtnStyle, opacity: busy ? 0.6 : 1 }}>Ask to reopen</button>
          )}
        </div>
      )}
      {!withdrawn && st && st.open && st.needsMove && st.moveWhy && <p style={{ ...note, marginBottom: 4 }}>Move to GRN is off: {st.moveWhy}</p>}
      {!withdrawn && st && st.open && st.approved && st.closeWhy && <p style={{ ...note, marginBottom: 4 }}>Close PO is off: {st.closeWhy}</p>}
      {po && st && !st.open && !po.closed_at && <p style={note}>{isRejectedPo(po) ? 'This PO was rejected in approval; nothing more can be done on it here. The vendor needs a new PO from Accounts.' : 'This PO is cancelled; nothing more can be done on it here.'}</p>}
      {!po && <p style={note}>This PO is not listed on its Sent to Accounts entry any more. Open the entry to see what happened.</p>}

      {entryHref && (
        <p style={{ ...note, marginTop: 12 }}>
          <Link href={entryHref} style={{ color: '#2563eb', fontWeight: 600, textDecoration: 'none' }}>Open the Sent to Accounts entry</Link>
          {' '}for the awarded lines, vendor papers, Papers checked and Upload PO.
        </p>
      )}

      {closeOpen && po && (
        <ClosePoDialog po={po} onClose={() => setCloseOpen(false)}
          onDone={(w) => {
            setCloseOpen(false)
            setNotice(`PO ${poLabel(po.po_number, po.tally_po_number)} was closed.${w.length ? ` Written off: ${w.map((x) => `${x.item_name} ${fmtQty(x.qty)} ${x.unit || ''}`.trim()).join(', ')}.` : ' Nothing was left to write off.'}`)
            load()
            onChanged()
          }} />
      )}
      {reopenOpen && (
        <ReopenRequestDialog rfqId={h.rfq.id} rfqNumber={h.rfq.number}
          vendors={[{ vendor_quotation_id: h.vendor_quotation_id, vendor_name: h.vendor.name, po_numbers: livePos.map((p) => poLabel(p.po_number, p.tally_po_number)) }]}
          onClose={() => setReopenOpen(false)}
          onDone={() => { setReopenOpen(false); setNotice("Your request was sent. The RFQ's purchaser has been asked to approve it (your own approval counts as given); you will be told when it is decided."); load(); onChanged() }} />
      )}
    </div>
  )
}
