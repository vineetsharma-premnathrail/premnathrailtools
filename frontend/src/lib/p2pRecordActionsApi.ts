// Procurement edit / delete / cancel actions added 2026-12-10 (kept out of the shared api.ts registry).
import { apiClient } from './api'
import type { POAmendment } from './mmPurchasingApi'

export const p2pRecordActionsApi = {
  /** Delete a draft RFQ (never sent): its requisition lines can go on another RFQ. */
  discardRfqDraft: async (rfqId: number): Promise<{ ok: boolean; rfq_number: string; p2p_request_id: number }> => {
    const { data } = await apiClient.delete(`/p2p/rfqs/${rfqId}`); return data
  },
  /** Cancel a sent RFQ with a reason; override_reason = an admin cancelling past saved awards. */
  cancelRfq: async (rfqId: number, payload: { reason: string; override_reason?: string | null }) => {
    const { data } = await apiClient.post(`/p2p/rfqs/${rfqId}/cancel`, payload); return data
  },
  /** Remove a vendor's recorded quote (before it is awarded / sent to Accounts). */
  deleteLineQuotation: async (rfqId: number, vqId: number): Promise<{ ok: boolean; vendor_name: string }> => {
    const { data } = await apiClient.delete(`/p2p/rfqs/${rfqId}/line-quotations/${vqId}`); return data
  },
  /** Remove one quotation file of an RFQ (a recorded quote's PDF while quotes are open). */
  deleteRfqFile: async (rfqId: number, attachmentId: number) => {
    const { data } = await apiClient.delete(`/p2p/rfqs/${rfqId}/attachments/${attachmentId}`); return data
  },
  /** Correct a returned PO amendment and send it for approval again (same number). */
  resubmitAmendment: async (poId: number, amendmentId: number, payload: Record<string, unknown>): Promise<POAmendment> => {
    const { data } = await apiClient.put(`/p2p/purchase-orders/${poId}/amendments/${amendmentId}`, payload); return data
  },
  /** Change a planned delivery cost on a PO (while the PO's costs are still editable). Returns the charges view. */
  updatePoCharge: async (poId: number, chargeId: number, payload: Record<string, unknown>) => {
    const { data } = await apiClient.patch(`/p2p/purchase-orders/${poId}/charges/${chargeId}`, payload); return data
  },
  /** Delete a saved item rate never used on a PO. */
  deleteInfoRecord: async (id: number) => { const { data } = await apiClient.delete(`/p2p/info-records/${id}`); return data },
  /** Correct the type of a vendor document. */
  changeVendorDocType: async (vendorId: number, docId: number, docType: string) => {
    const { data } = await apiClient.patch(`/p2p/vendors/${vendorId}/documents/${docId}`, { doc_type: docType }); return data
  },
  /** Take the Project Head off a requisition (only before they approved it). */
  clearProjectHead: async (prId: number) => {
    const { data } = await apiClient.put(`/p2p/requests/${prId}/project-head`, { project_head_id: null }); return data
  },
}
