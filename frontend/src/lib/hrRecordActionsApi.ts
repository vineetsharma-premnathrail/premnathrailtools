// HR record actions added 2026-12-10 (edit / delete / cancel / set-default gaps).
// Kept out of the shared api.ts registry on purpose: one module file per builder.
import { apiClient } from './api'

export const hrRecordActionsApi = {
  /** Change an open corrective / preventive action on a safety incident (type, text, owner, due date). */
  updateSafetyAction: async (incidentId: number, actionId: number, payload: { action_type?: string; description?: string; owner_id?: number; due_date?: string }) => {
    const { data } = await apiClient.patch(`/hr/safety/incidents/${incidentId}/actions/${actionId}`, payload); return data
  },
  /** Change a document's details on an employee with a portal account (by account id), without re-uploading the file. */
  updateEmployeeDocument: async (userId: number, documentId: number, payload: Record<string, unknown>) => {
    const { data } = await apiClient.patch(`/hr/employees/${userId}/documents/${documentId}`, payload); return data
  },
  /** Change a document's details on an HR record with no portal account (by record id), without re-uploading the file. */
  updateRecordDocument: async (profileId: number, documentId: number, payload: Record<string, unknown>) => {
    const { data } = await apiClient.patch(`/hr/employees/workers/${profileId}/documents/${documentId}`, payload); return data
  },
  /** Delete a never-used punch location (one in use answers 409 with the reason: deactivate it instead). */
  deletePunchLocation: async (id: number) => { const { data } = await apiClient.delete(`/hr/masters/punch-locations/${id}`); return data },
  /** Delete a never-used leave type (one in use answers 409: deactivate it instead). */
  deleteLeaveType: async (id: number) => { const { data } = await apiClient.delete(`/hr/leave/types/${id}`); return data },
  /** Delete a biometric machine that never sent a punch (else deactivate it). */
  deleteBiometricDevice: async (id: number) => { const { data } = await apiClient.delete(`/hr/biometric/devices/${id}`); return data },
  /** Remove the link between a machine user code and an HR record (punches already read stay). */
  unlinkBiometricCode: async (payload: { device_id: number; code: string }) => { const { data } = await apiClient.post('/hr/biometric/codes/unlink', payload); return data },
  /** Make one shift the company default, or clear it (isDefault false). Only one shift is the default. */
  setDefaultShift: async (id: number, isDefault = true) => { const { data } = await apiClient.post(`/hr/masters/shifts/${id}/default`, { is_default: isDefault }); return data },
  /** Employee withdraws their own outside-location punch while it waits for approval. */
  withdrawGeoPunch: async (punchId: number) => { const { data } = await apiClient.post(`/hr/punch-actions/geo/${punchId}/withdraw`); return data },
  /** Admin-only: delete an employee record that has no attendance / leave / overtime history. */
  adminDeleteRecord: async (profileId: number, reason: string) => {
    const { data } = await apiClient.post(`/hr/employees/workers/${profileId}/admin-delete`, { reason }); return data
  },
}
