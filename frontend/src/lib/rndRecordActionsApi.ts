import { apiClient } from './api'
import type { RndDocument, RndProjectDetail } from '@/types'

// R&D edit / delete / cancel actions added 2026-12-10. Kept apart from lib/api.ts (shared registry).

export type RndProjectStatus = 'active' | 'on_hold' | 'cancelled'

export const rndRecordActionsApi = {
  /** Hold / Cancel (reason required) / Resume a Prototype / Research project. */
  setProjectStatus: async (projectId: number, status: RndProjectStatus, reason?: string): Promise<RndProjectDetail> => {
    const { data } = await apiClient.post(`/rnd/projects/${projectId}/status`, { status, reason: reason || null })
    return data
  },
  /** Change a document's title / type / version / description (the file stays). */
  updateDocumentDetails: async (documentId: number, p: { title?: string; doc_type?: string; version?: string | null; description?: string | null }): Promise<RndDocument> => {
    const { data } = await apiClient.patch(`/rnd/documents/${documentId}`, p)
    return data
  },
  /** Admin override: delete a released / superseded R&D Technical Offer no quotation cites. */
  adminDeleteTechnicalOffer: async (offerId: number, reason: string): Promise<{ ok: boolean; released_again: string | null }> => {
    const { data } = await apiClient.post(`/rnd/requirement-work/technical-offers/${offerId}/admin-delete`, { reason })
    return data
  },
  /** Admin override: reopen a request R&D closed without a response. */
  adminReopenRequest: async (requestId: number, reason: string) => {
    const { data } = await apiClient.post(`/rnd/requirements/requests/${requestId}/reopen`, { reason })
    return data
  },
}
