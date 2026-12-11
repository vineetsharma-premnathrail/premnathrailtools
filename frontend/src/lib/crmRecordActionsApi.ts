// CRM + Products record actions added 2026-12-10 (edit / delete / set-default gaps and admin overrides).
// Kept out of the shared lib/api.ts registry; every call goes through the same apiClient.
import { apiClient } from './api'
import type { CrmDocument } from '@/types'
import type { CrmOfferV2 } from '@/types/rndIntake'

export type DefaultableRow = { id: number; label: string; is_default?: boolean }

/** Body of a DELETE an admin sends with "Delete (admin)": the reason is audited (core/admin_override.py). */
const overrideBody = (reason?: string) => (reason ? { data: { override_reason: reason } } : undefined)

export const crmRecordActionsApi = {
  // Settings › Set as default (one payment term / one document category at a time).
  setDefaultPaymentTerm: async (id: number): Promise<DefaultableRow> => (await apiClient.post(`/crm/payment-terms/${id}/default`)).data,
  clearDefaultPaymentTerm: async (id: number): Promise<DefaultableRow> => (await apiClient.delete(`/crm/payment-terms/${id}/default`)).data,
  setDefaultDocumentCategory: async (id: number): Promise<DefaultableRow> => (await apiClient.post(`/crm/document-categories/${id}/default`)).data,
  clearDefaultDocumentCategory: async (id: number): Promise<DefaultableRow> => (await apiClient.delete(`/crm/document-categories/${id}/default`)).data,

  // Inquiry / tender / organization documents: re-file (category, folder, note) and delete.
  updateDocument: async (id: number, p: { doc_category?: string; folder_type?: 'client' | 'internal'; description?: string | null }): Promise<CrmDocument> =>
    (await apiClient.patch(`/crm/documents/${id}`, p)).data,
  deleteDocument: async (id: number) => (await apiClient.delete(`/crm/documents/${id}`)).data,

  // BD's own Technical Offer: correct title / date / notes.
  updateBdTechnicalOffer: async (id: number, p: { title?: string; offer_date?: string; notes?: string | null }): Promise<CrmOfferV2> =>
    (await apiClient.patch(`/crm/technical-offers/${id}`, p)).data,

  // Quotation delete (admin only, never one an order was raised from).
  deleteQuotation: async (parent: { kind: 'inquiry' | 'tender'; id: number }, quotId: number) =>
    (await apiClient.delete(`/crm/${parent.kind === 'tender' ? 'tenders' : 'inquiries'}/${parent.id}/quotations/${quotId}`)).data,

  // Deletes with an optional admin override reason.
  deleteInquiry: async (id: number, overrideReason?: string) => { await apiClient.delete(`/crm/inquiries/${id}`, overrideBody(overrideReason)) },
  deleteTender: async (id: number, overrideReason?: string) => { await apiClient.delete(`/crm/tenders/${id}`, overrideBody(overrideReason)) },
  deleteOrganization: async (id: number, overrideReason?: string) => { await apiClient.delete(`/crm/organizations/${id}`, overrideBody(overrideReason)) },
  deleteProduct: async (id: number, overrideReason?: string) => { await apiClient.delete(`/products/${id}`, overrideBody(overrideReason)) },

  // Knowledge Hub: remove one version of a document.
  deleteLibraryVersion: async (docId: number, versionNo: number) =>
    (await apiClient.delete(`/crm/library/documents/${docId}/versions/${versionNo}`)).data,
}
