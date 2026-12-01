'use client'

// The uploaded Tally PO's vendor actions (owner, 2026-12-01): Terms pages, Download PO + terms (one PDF: the Tally PO followed by
// the two terms pages) and Send to vendor (after final approval). Shown wherever a PO is worked - the Accounts entry page, All POs
// and the requisition's tracker - so the uploaded PO always goes out with its terms. Loads the PO's terms state itself; renders
// nothing for a viewer who may not work the PO's terms (the server answers 403).
import { useCallback, useEffect, useState } from 'react'
import { poTermsApi, type PoTermsState } from '@/lib/api'
import { extractErrorMessages } from '@/lib/validation'
import { formatDateTime } from '@/lib/format'
import { downloadBlob } from '@/lib/reports/download'
import { TEXT } from '@/lib/theme'
import { smallSecondaryBtnStyle } from '@/components/shared/ui'
import PoTermsDialog from '@/components/p2p/PoTermsDialog'
import SendToVendorDialog from '@/components/p2p/SendToVendorDialog'

export default function PoVendorActions({ poId, poNumber, refreshKey, onSent, justify = 'flex-start' }: {
  poId: number; poNumber: string; refreshKey?: unknown; onSent?: () => void; justify?: 'flex-start' | 'flex-end'
}) {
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

  return (
    <div data-tour="po-vendor-actions" style={{ display: 'flex', gap: 6, alignItems: 'center', flexWrap: 'wrap', justifyContent: justify }}>
      <button type="button" data-tour="po-desk-terms-pages" onClick={() => setTermsOpen(true)} style={smallSecondaryBtnStyle}>Terms pages</button>
      <button type="button" disabled={noDoc || pdfBusy} onClick={downloadPdf} style={{ ...smallSecondaryBtnStyle, opacity: noDoc || pdfBusy ? 0.55 : 1 }}
        title={noDoc ? 'Accounts have not uploaded the Tally PO yet' : 'The Tally PO with the two terms pages, as one PDF'}>{pdfBusy ? 'Preparing…' : 'Download PO + terms'}</button>
      <button type="button" data-tour="po-send-vendor" disabled={cantSend} onClick={() => setMailOpen(true)}
        title={noDoc ? 'Accounts have not uploaded the Tally PO yet' : !state.approved ? `Can be sent after the PO is approved (now: ${state.stage_label})` : 'Mail the PO with its terms pages to the vendor'}
        style={{ ...smallSecondaryBtnStyle, opacity: cantSend ? 0.55 : 1 }}>Send to vendor</button>
      {state.sent_to_vendor_at && <span style={{ fontSize: 12, color: TEXT.muted }}>Sent to vendor {formatDateTime(state.sent_to_vendor_at)}</span>}
      {!noDoc && !state.approved && <span style={{ fontSize: 12, color: TEXT.muted }}>Send to vendor opens after approval</span>}
      {pdfError && <span role="alert" style={{ fontSize: 12, color: '#b91c1c' }}>{pdfError}</span>}
      {termsOpen && <PoTermsDialog poId={poId} onClose={() => setTermsOpen(false)} />}
      {mailOpen && <SendToVendorDialog poId={poId} poNumber={poNumber}
        onClose={() => setMailOpen(false)} onSent={() => { setMailOpen(false); load(); onSent?.() }} />}
    </div>
  )
}
