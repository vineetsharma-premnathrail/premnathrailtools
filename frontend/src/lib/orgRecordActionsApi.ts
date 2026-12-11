import { apiClient } from './api'
import type { ApprovalDelegationInfo, SecuritySettings } from '@/types'

// Organization / Users / My Approvals record actions (edit / reset to default) added 2026-12-10.
// Kept apart from lib/api.ts (shared registry).

/** Fields of an uploaded document that can be corrected without replacing the file. */
export interface DocumentMetaPatch {
  document_type?: string
  document_name?: string
  document_number?: string | null
  issue_date?: string | null
  expiry_date?: string | null
  issuing_authority?: string | null
  description?: string | null
  confidentiality?: string | null
  tags?: string[] | null
  remarks?: string | null
  version?: string | null
  status?: string | null
  /** Admin only, when the document is locked (verified by HR). */
  override_reason?: string
}

export const orgRecordActionsApi = {
  // Security & Sessions › Reset to default
  resetSecuritySettings: async (): Promise<{ values: SecuritySettings; defaults: SecuritySettings }> => {
    const { data } = await apiClient.post('/organization/security/settings/reset')
    return data
  },

  // Document details (not the file)
  updateCompanyDocument: async (documentId: number, payload: DocumentMetaPatch) => {
    const { data } = await apiClient.patch(`/organization/company/documents/${documentId}`, payload)
    return data
  },
  updateBranchDocument: async (branchId: number, documentId: number, payload: DocumentMetaPatch) => {
    const { data } = await apiClient.patch(`/organization/branches/${branchId}/documents/${documentId}`, payload)
    return data
  },
  updateUserDocument: async (userId: number, documentId: number, payload: DocumentMetaPatch) => {
    const { data } = await apiClient.patch(`/users/${userId}/documents/${documentId}`, payload)
    return data
  },

  // Delegations: before the start date anything; while running only end date + reason.
  updateDelegation: async (id: number, payload: Record<string, unknown>): Promise<ApprovalDelegationInfo> => {
    const { data } = await apiClient.patch(`/organization/delegations/${id}`, payload)
    return data
  },

  // Access governance
  updateMitigation: async (id: number, payload: { reason?: string; valid_to?: string | null; clear_valid_to?: boolean }) => {
    const { data } = await apiClient.patch(`/organization/grc/sod/mitigations/${id}`, payload)
    return data
  },
  updateAccessReview: async (id: number, payload: { period?: string; due_date?: string | null; clear_due_date?: boolean }) => {
    const { data } = await apiClient.patch(`/organization/grc/reviews/${id}`, payload)
    return data
  },

  // HR record ↔ portal account: admin-only unlink with a reason
  unlinkHrRecord: async (userId: number, reason: string) => {
    const { data } = await apiClient.post(`/users/${userId}/hr-record/unlink`, { reason })
    return data
  },
}
