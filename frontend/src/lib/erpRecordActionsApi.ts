import { apiClient } from './api'

// Service (erp) record actions added 2026-12-10 (edit / delete gaps). Kept apart from lib/api.ts (shared registry).
// Admin-override calls carry `override_reason`; the server refuses them for anyone but a portal admin.

export const erpRecordActionsApi = {
  /** Admin only: remove a service request that is already in the Recycle Bin for good. */
  purgeServiceRequest: async (srId: number, overrideReason: string) => {
    const { data } = await apiClient.post(`/erp/service-requests/${srId}/permanent-delete`, { override_reason: overrideReason })
    return data as { message: string }
  },

  /** Admin only: remove a machine that is already in the Recycle Bin for good (with its documents and letters). */
  purgeMachine: async (machineId: number, overrideReason: string) => {
    const { data } = await apiClient.post(`/erp/projects/${machineId}/permanent-delete`, { override_reason: overrideReason })
    return data as { message: string }
  },

  /** Admin only: correct an active service contract that has no invoiced period. */
  adminUpdateContract: async (contractId: number, payload: Record<string, unknown>, overrideReason: string) => {
    const { data } = await apiClient.patch(`/erp/service-contracts/${contractId}`, { ...payload, override_reason: overrideReason })
    return data
  },
}
