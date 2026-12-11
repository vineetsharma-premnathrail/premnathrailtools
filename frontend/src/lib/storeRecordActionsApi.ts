import { apiClient } from './api'
import type { StoreMaterialReturn, StoreStockAdjustment, StoreStockReservation, StoreStockTransfer } from '@/types'

// Store edit / cancel / reverse calls (2026-12-10). Kept apart from lib/api.ts (shared registry).
// "reverse" calls are admin-only and need a written reason (at least 10 characters).

export const storeRecordActionsApi = {
  // Stock transfers: edit while waiting for approval / returned for changes; admin reverse after dispatch.
  updateStockTransfer: async (id: number, payload: Record<string, unknown>) =>
    (await apiClient.put<StoreStockTransfer>(`/store/stock-transfers/${id}`, payload)).data,
  reverseStockTransfer: async (id: number, reason: string) =>
    (await apiClient.post<StoreStockTransfer>(`/store/stock-transfers/${id}/reverse`, { reason })).data,

  // Stock adjustments.
  updateStockAdjustment: async (id: number, payload: Record<string, unknown>) =>
    (await apiClient.put<StoreStockAdjustment>(`/store/stock-adjustments/${id}`, payload)).data,
  cancelStockAdjustment: async (id: number, reason?: string) =>
    (await apiClient.post<StoreStockAdjustment>(`/store/stock-adjustments/${id}/cancel`, { reason })).data,
  reverseStockAdjustment: async (id: number, reason: string) =>
    (await apiClient.post<StoreStockAdjustment>(`/store/stock-adjustments/${id}/reverse`, { reason })).data,

  // Material returns.
  updateMaterialReturn: async (id: number, payload: Record<string, unknown>) =>
    (await apiClient.put<StoreMaterialReturn>(`/store/material-returns/${id}`, payload)).data,
  cancelMaterialReturn: async (id: number, reason?: string) =>
    (await apiClient.post<StoreMaterialReturn>(`/store/material-returns/${id}/cancel`, { reason })).data,
  reverseMaterialReturn: async (id: number, reason: string) =>
    (await apiClient.post<StoreMaterialReturn>(`/store/material-returns/${id}/reverse`, { reason })).data,

  // Reservations: quantity (manual holds), required date, remarks while active.
  updateReservation: async (id: number, payload: { quantity?: number; required_date?: string | null; remarks?: string | null }) =>
    (await apiClient.patch<StoreStockReservation>(`/store/stock-reservations/${id}`, payload)).data,

  // Before-PO receipt: vendor paperwork while waiting for its PO.
  updatePrePoReceipt: async (id: number, payload: Record<string, unknown>) =>
    (await apiClient.patch(`/store/pre-po-receipts/${id}`, payload)).data,

  // Physical count: take a line off while counting.
  removeCountLine: async (countId: number, lineId: number) =>
    (await apiClient.delete(`/store/physical-counts/${countId}/items/${lineId}`)).data,

  // Job work receipt: cancel (reverse its stock).
  reverseJobWorkReceipt: async (id: number, reason: string) =>
    (await apiClient.post<{ reversed: boolean; receipt_number: string }>(`/store/job-work/receipts/${id}/reverse`, { reason })).data,

  // Files.
  removeBatchTc: async (batchId: number) => (await apiClient.delete(`/store/batches/${batchId}/tc`)).data,
  removeStockEntryAttachment: async (entryId: number, attachmentId: number) =>
    (await apiClient.delete(`/store/stock/entries/${entryId}/attachments/${attachmentId}`)).data,

  // Admin reversals of movements without a document.
  reverseBinMove: async (moveId: number, reason: string) =>
    (await apiClient.post(`/store/bin-stock/moves/${moveId}/reverse`, { reason })).data,
  reverseQuarantineClear: async (transactionId: number, reason: string) =>
    (await apiClient.post(`/store/stock/quarantine/clear/${transactionId}/reverse`, { reason })).data,

  // Fixed type names (issue types, return sources / conditions): back to the name in code.
  resetDocTypeDefault: async (kind: string, value: string) =>
    (await apiClient.post(`/store/doc-types/${kind}/${value}/reset-default`)).data,
}
