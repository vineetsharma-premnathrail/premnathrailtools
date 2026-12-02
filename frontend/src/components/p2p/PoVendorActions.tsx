'use client'

// The uploaded Tally PO's vendor actions (owner, 2026-12-01): Terms pages, Download PO + terms (one PDF: the Tally PO followed by
// the two terms pages) and Send to vendor (after final approval). Shown wherever a PO is worked - the Accounts entry page, All POs
// and the requisition's tracker - so the uploaded PO always goes out with its terms. Loads the PO's terms state itself; renders
// nothing for a viewer who may not work the PO's terms (the server answers 403).
// Buyer terms step (owner, 2026-12-02): while the PO waits for the buyer's terms the buyer sees the primary "Add terms pages" button;
// while Accounts must upload a corrected Tally PO (returned for a PO mistake) there are no buttons here, only a line for people who
// are not Accounts (Accounts get "Upload corrected Tally PO" on the Sent to Accounts row and in the All POs panel).
import { useCallback, useEffect, useState } from 'react'
import { poTermsApi, type PoTermsState } from '@/lib/api'
import { extractErrorMessages } from '@/lib/validation'
import { formatDateTime } from '@/lib/format'
import { useCan } from '@/lib/permissions'
import { downloadBlob } from '@/lib/reports/download'
import { TEXT } from '@/lib/theme'
import { smallPrimaryBtnStyle, smallSecondaryBtnStyle } from '@/components/shared/ui'
import PoTermsDialog from '@/components/p2p/PoTermsDialog'
import SendToVendorDialog from '@/components/p2p/SendToVendorDialog'

export default function PoVendorActions({ poId, poNumber, refreshKey, onSent, onChanged, justify = 'flex-start' }: {
  poId: number; poNumber: string; refreshKey?: unknown; onSent?: () => void
  /** After the buyer saved the terms or sent the PO for approval (the PO's stage changed). */
  onChanged?: () => void; justify?: 'flex-start' | 'flex-end'
}) {
  const { can } = useCan()
  const canReupload = can('p2p', 'purchase_orders', 'create') && can('p2p', 'purchase_orders', 'edit')
  const [state, setState] = useState<PoTermsState | null>(null)
  const [hidden, setHidden] = useState(false)
  const [loadError, setLoadError] = useState('')
  const [termsOpen, setTermsOpen] = useState(false)
  const [mailOpen, setMailOpen] = useState(false)
  const [pdfBusy, setPdfBusy] = useState(false)
  const [pdfError, setPdfError] = useState('')

  const load = useCallback(() => {
    let live = true
    poTermsApi.get(poId)
      .then((s) => { if (live) { setState(s); setHidden(false); setLoadError('') } })
      .catch((err) => {
        if (!live) return
        if (err?.response?.status === 403 || err?.response?.status === 404) setHidden(true)
        else setLoadError(extractErrorMessages(err, 'Could not load the PO terms.').join(' '))
      })
    return () => { live = false }
  }, [poId])
  useEffect(() => load(), [load, refreshKey])

  if (hidden) return null
  if (loadError) return <span role="alert" style={{ fontSize: 12, color: '#b91c1c' }}>{loadError}</span>
  if (!state || state.stage === 'cancelled' || state.stage === 'rejected') return null

  const downloadPdf = async () => {
    setPdfBusy(true); setPdfError('')
    try { downloadBlob(await poTermsApi.pdf(poId), `${poNumber.replace(/\//g, '-')} with terms.pdf`) }
    catch (err) { setPdfError(extractErrorMessages(err, 'Could not prepare the PDF.').join(' ')) }
    finally { setPdfBusy(false) }
  }
  const noDoc = !state.has_document
  const cantSend = noDoc || !state.approved
  const waitingBuyer = state.waiting_on === 'buyer_terms'

  // Returned for a mistake in the Tally PO: it is Accounts' move, the buyer has nothing to do yet. Accounts get the primary
  // "Upload corrected Tally PO" button next to the PO row / in the PO panel (not here); everyone else sees this line.
  if (state.waiting_on === 'accounts_reupload') {
    if (canReupload) return null
    return <span data-tour="po-vendor-actions" style={{ fontSize: 12.5, color: '#b45309', fontWeight: 600 }}>Returned - Accounts upload a corrected Tally PO</span>
  }

  return (
    <div data-tour="po-vendor-actions" style={{ display: 'flex', gap: 6, alignItems: 'center', flexWrap: 'wrap', justifyContent: justify }}>
      {waitingBuyer && state.can_submit
        ? <button type="button" data-tour="po-add-terms-pages" onClick={() => setTermsOpen(true)} style={smallPrimaryBtnStyle}
            title="Accounts uploaded the Tally PO. Add the two terms pages; saving them sends the PO for approval.">Add terms pages</button>
        : <button type="button" data-tour="po-desk-terms-pages" onClick={() => setTermsOpen(true)} style={smallSecondaryBtnStyle}
            title={state.can_edit === false ? 'Read-only: open the terms pages of this PO to read them' : undefined}>Terms pages</button>}
      <button type="button" disabled={noDoc || pdfBusy} onClick={downloadPdf} style={{ ...smallSecondaryBtnStyle, opacity: noDoc || pdfBusy ? 0.55 : 1 }}
        title={noDoc ? 'Accounts have not uploaded the Tally PO yet' : 'The Tally PO with the two terms pages, as one PDF'}>{pdfBusy ? 'Preparing…' : 'Download PO + terms'}</button>
      <button type="button" data-tour="po-send-vendor" disabled={cantSend} onClick={() => setMailOpen(true)}
        title={noDoc ? 'Accounts have not uploaded the Tally PO yet' : !state.approved ? `Can be sent after the PO is approved (now: ${state.stage_label})` : 'Mail the PO with its terms pages to the vendor'}
        style={{ ...smallSecondaryBtnStyle, opacity: cantSend ? 0.55 : 1 }}>Send to vendor</button>
      {state.sent_to_vendor_at && <span style={{ fontSize: 12, color: TEXT.muted }}>Sent to vendor {formatDateTime(state.sent_to_vendor_at)}</span>}
      {waitingBuyer && <span style={{ fontSize: 12, color: '#b45309' }}>{state.can_submit ? 'Waiting for your terms pages - then the PO goes for approval' : "Waiting for the purchaser's terms pages"}</span>}
      {!noDoc && !state.approved && !waitingBuyer && <span style={{ fontSize: 12, color: TEXT.muted }}>Send to vendor opens after approval</span>}
      {!noDoc && state.approved && state.signature?.signed_by && <span style={{ fontSize: 12, color: '#15803d' }}>Signed by {state.signature.signed_by}</span>}
      {!noDoc && state.approved && state.signature?.note && <span style={{ fontSize: 12, color: '#b45309' }}>{state.signature.note}</span>}
      {pdfError && <span role="alert" style={{ fontSize: 12, color: '#b91c1c' }}>{pdfError}</span>}
      {termsOpen && <PoTermsDialog poId={poId} onClose={() => { setTermsOpen(false); load() }} onSaved={() => { load(); onChanged?.() }} />}
      {mailOpen && <SendToVendorDialog poId={poId} poNumber={poNumber}
        onClose={() => setMailOpen(false)} onSent={() => { setMailOpen(false); load(); onSent?.() }} />}
    </div>
  )
}
