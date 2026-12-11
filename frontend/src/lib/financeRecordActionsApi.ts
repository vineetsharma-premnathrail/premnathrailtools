import { apiClient } from './api'

// Finance record actions (2026-12-10): undo of asset capitalisation / retirement / disposal, bank reconciliation
// reopen / cancel, collection-note edit / delete, and the admin cancel of posted documents (reverse + mark cancelled).
// Kept apart from lib/api.ts (shared registry). Every call returns the server's real reason on refusal.

const A = '/accounts'

/** `override_reason` is used only by an admin when the original date's period is closed (reversal then dated today). */
export type UndoBody = { reason: string; override_reason?: string | null }

export const financeRecordActionsApi = {
  undoCapitalisation: async (assetId: number, body: UndoBody) =>
    (await apiClient.post(`${A}/asset-accounting/assets/${assetId}/undo-capitalisation`, body)).data,
  undoRetirement: async (retirementId: number, body: UndoBody) =>
    (await apiClient.post(`${A}/asset-accounting/retirements/${retirementId}/undo`, body)).data,
  undoDisposal: async (assetId: number, body: UndoBody) =>
    (await apiClient.post(`${A}/fixed-assets/${assetId}/undo-disposal`, body)).data,

  reopenReconciliation: async (id: number, reason: string) =>
    (await apiClient.post(`${A}/bank-reconciliations/${id}/reopen`, { reason })).data,
  cancelReconciliation: async (id: number, reason: string) =>
    (await apiClient.post(`${A}/bank-reconciliations/${id}/cancel`, { reason })).data,

  editCollectionNote: async (id: number, body: Record<string, unknown>) =>
    (await apiClient.patch(`${A}/collections/notes/${id}`, body)).data,
  deleteCollectionNote: async (id: number, overrideReason?: string | null) =>
    (await apiClient.post(`${A}/collections/notes/${id}/delete`, { override_reason: overrideReason || null })).data,

  /** Admin only: posted purchase invoice / sales invoice / debit-credit note -> journal reversed, document cancelled. */
  adminCancelPurchaseInvoice: async (id: number, overrideReason: string) =>
    (await apiClient.post(`${A}/vendor-invoices/${id}/admin-cancel`, { override_reason: overrideReason })).data,
  adminCancelSalesInvoice: async (id: number, overrideReason: string) =>
    (await apiClient.post(`${A}/ar-transactions/${id}/admin-cancel`, { override_reason: overrideReason })).data,
  adminCancelNote: async (id: number, overrideReason: string) =>
    (await apiClient.post(`${A}/notes/${id}/admin-cancel`, { override_reason: overrideReason })).data,
}

/** An admin's reason doubles as the override reason (needed only when the original period is closed; at least 10 characters). */
export function undoBody(reason: string, isAdmin: boolean): UndoBody {
  return { reason, override_reason: isAdmin ? reason : null }
}
