// Shared by the Sent to Accounts entry page and the PO detail's Accounts tab (Procurement > Purchase Orders):
// when a PO counts as approved, what it is waiting on, and why Move to GRN / Close PO are on or off.
import { PoDeskHandoffDetail } from '@/types'

export type AccountsPo = PoDeskHandoffDetail['purchase_orders'][number]

const LIVE_STATUS = new Set(['issued', 'acknowledged', 'partially_fulfilled'])

export const EPS = 1e-6
export const fmtQty = (n: number | null | undefined) => (n == null ? '—' : Number(n.toFixed(3)).toLocaleString('en-IN'))

/** Approval comes from the approval record, never from status 'issued' alone; the handoff state is the fallback. */
export function isApproved(po: AccountsPo, handoffState: string): boolean {
  if (po.approval) return po.approval.status === 'approved'
  return ['approved', 'released', 'closed'].includes(handoffState) && LIVE_STATUS.has(po.status)
}

export function waitingText(po: AccountsPo): string {
  // Buyer terms step (2026-12-02): before the PO is (re)sent for approval it waits on the buyer or on Accounts.
  if (po.waiting_on === 'buyer_terms') return "Waiting for the purchaser's terms pages"
  if (po.waiting_on === 'accounts_reupload') return 'Returned - upload a corrected Tally PO'
  const a = po.approval
  if (a && (a.status === 'rejected' || a.status === 'returned')) return a.status === 'rejected' ? 'Rejected in approval' : 'Returned for changes'
  const who = a?.waiting_on ? ` - waiting on ${a.waiting_on}` : ''
  const stage = a?.stage ? ` (${a.stage})` : ''
  return a ? `In approval${who}${stage}` : 'Not sent for approval yet'
}

/** Whether a PO can still be acted on, and the reason each action is off (empty = allowed). */
/** Move to GRN is the PO's purchaser's step (owner, 2026-12-03); the Purchase head and an admin may stand in. */
export function mayMoveToGrn(user: { id?: number; role?: string } | null | undefined, h: PoDeskHandoffDetail, worksAllLines: boolean): boolean {
  return !!user && (user.role === 'admin' || worksAllLines || (user.id != null && user.id === h.rfq.buyer_id))
}

export function poActionState(po: AccountsPo, h: PoDeskHandoffDetail, canEdit: boolean, canMove: boolean = canEdit): {
  open: boolean; approved: boolean; needsMove: boolean; moveWhy: string; closeWhy: string
} {
  const open = !(po.status === 'cancelled' || po.closed_at)
  const approved = isApproved(po, h.state)
  const needsMove = !!po.store_release_required && !po.released_to_store_at
  const blockedByReopen = h.reopen_request?.status === 'pending'
  const moveWhy = !canMove ? `Move to GRN is done by ${h.rfq.buyer_name || 'the purchaser of this PO'} (the purchaser), or the Purchase head when the purchaser is away.`
    : blockedByReopen ? 'A request to take this vendor back is waiting for approval.'
    : !approved ? `The PO is not approved yet (${waitingText(po)}). Once it is approved you can move it.` : ''
  const closeWhy = !canEdit ? 'Closing a PO needs Edit on Procurement › Purchase Orders. Ask an admin to add it to your role in Organization › Role & Permissions.'
    : blockedByReopen ? 'A request to take this vendor back is waiting for approval.'
    : !approved ? `Only an approved PO can be closed (${waitingText(po)}).`
    : needsMove ? 'Move the PO to GRN first; it can be closed after the store has had it.' : ''
  return { open, approved, needsMove, moveWhy, closeWhy }
}

/** A PO cancelled because its approval was rejected: say "Rejected in approval", not "Cancelled". */
export const isRejectedPo = (po: AccountsPo) => po.status === 'cancelled' && po.approval?.status === 'rejected'
