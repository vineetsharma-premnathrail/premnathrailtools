import { apiClient } from './api'
import type { QualityInspectionLot } from '@/types'

// Quality record actions (2026-12-10): edit / clear / send back / admin override / reset to default.
// Kept apart from lib/api.ts (shared registry).

const LOTS = '/quality/inspection-lots'

export const qualityRecordActionsApi = {
  /** Correct a manual lot's quantity, batch, vendor or remarks (waiting / in inspection only). */
  updateLotDetails: async (lotId: number, payload: { quantity?: number; batch_number?: string | null; vendor_name?: string | null; remarks?: string | null }): Promise<QualityInspectionLot> => {
    const { data } = await apiClient.patch(`${LOTS}/${lotId}`, payload)
    return data
  },
  /** Assign the inspector, or pass null to take the lot off its inspector. */
  assignLot: async (lotId: number, userId: number | null): Promise<QualityInspectionLot> => {
    const { data } = await apiClient.post(`${LOTS}/${lotId}/assign`, { user_id: userId })
    return data
  },
  clearResult: async (lotId: number, resultId: number): Promise<QualityInspectionLot> => {
    const { data } = await apiClient.post(`${LOTS}/${lotId}/results/${resultId}/clear`)
    return data
  },
  recallResults: async (lotId: number, reason: string): Promise<QualityInspectionLot> => {
    const { data } = await apiClient.post(`${LOTS}/${lotId}/recall-results`, { reason })
    return data
  },
  /** Admin only: reverse a decided lot's decision (stock goes back to Quality). */
  adminReopenLot: async (lotId: number, overrideReason: string): Promise<QualityInspectionLot> => {
    const { data } = await apiClient.post(`${LOTS}/${lotId}/admin-reopen`, { override_reason: overrideReason })
    return data
  },
  /** Cancel; an admin cancelling a GRN / work order / gate lot with no stock sends override_reason too. */
  cancelLot: async (lotId: number, reason: string, overrideReason?: string): Promise<QualityInspectionLot> => {
    const { data } = await apiClient.post(`${LOTS}/${lotId}/cancel`, { reason, override_reason: overrideReason ?? null })
    return data
  },
  updatePhoto: async (lotId: number, photoId: number, payload: { caption?: string | null; result_id?: number | null }): Promise<QualityInspectionLot> => {
    const { data } = await apiClient.patch(`${LOTS}/${lotId}/photos/${photoId}`, payload)
    return data
  },
  resetSettings: async (keys: string[]): Promise<{ values: Record<string, unknown> }> => {
    const { data } = await apiClient.post('/quality/settings/reset', { keys })
    return data
  },
}
