'use client'

// Detail popup of one Before PO receipt: lines (rate, where the stock went, how much
// a GRN has settled), linked PR / PO, and Cancel (with a reason, takes the stock back
// out) while Procurement has not made the PO yet.

import { useState } from 'react'
import Link from 'next/link'
import { prePoStoreApi, PrePoReceipt, PRE_PO_STATUS_HEX, PRE_PO_STATUS_LABEL } from '@/lib/prePoApi'
import { recordPath } from '@/lib/recordRef'
import { formatDate } from '@/lib/format'
import { Pill, RowCount } from '@/components/shared/ui'
import PrePoAttachments from '@/components/store/PrePoAttachments'
import ReasonSheet from '@/components/shared/ReasonSheet'
import { FormSheet, SheetSection, SHEET, sheetBtn, sheetLabel, sheetInput } from '@/components/shared/FormSheet'
import { safePath } from '@/components/store/RecLink'
import PoNo from '@/components/p2p/PoNo'
import { useCan } from '@/lib/permissions'
import DateField from '@/components/erp/DateField'
import { storeRecordActionsApi } from '@/lib/storeRecordActionsApi'
import { extractErrorMessages } from '@/lib/validation'

const th: React.CSSProperties = { textAlign: 'left', padding: '8px 10px', fontSize: 11, fontWeight: 600, textTransform: 'uppercase', color: SHEET.MUTED, background: SHEET.SOFT, whiteSpace: 'nowrap' }
const td: React.CSSProperties = { padding: '8px 10px', fontSize: 13, borderTop: `1px solid ${SHEET.LINE}` }

function Fact({ label, children }: { label: string; children: React.ReactNode }) {
  return (
    <div style={{ flex: '1 1 200px', minWidth: 170 }}>
      <span style={sheetLabel}>{label}</span>
      <div style={{ fontSize: 14, color: SHEET.INK, padding: '2px 0 6px' }}>{children || '—'}</div>
    </div>
  )
}

export default function BeforePOReceiptDetail({ receipt, canCancel, onClose, onChanged, onUpdated }: {
  receipt: PrePoReceipt; canCancel: boolean; onClose: () => void; onChanged: (r: PrePoReceipt) => void
  /** A file was attached or deleted: the receipt with its new file list. */
  onUpdated: (r: PrePoReceipt) => void
}) {
  const { can } = useCan()
  const seeQuality = can('quality', 'inspection_lots', 'view')
  const [cancelling, setCancelling] = useState(false)
  // Correct the vendor paperwork while the receipt waits for its PO (quantities are already in stock).
  const [editing, setEditing] = useState(false)
  const [paper, setPaper] = useState({ delivery_challan_number: '', delivery_challan_date: '', vendor_invoice_number: '', vendor_invoice_date: '', manual_po_number: '', manual_po_date: '', remarks: '' })
  const [paperErrors, setPaperErrors] = useState<string[]>([])
  const [paperSaving, setPaperSaving] = useState(false)
  const openPaper = () => {
    setPaper({
      delivery_challan_number: receipt.delivery_challan_number || '',
      delivery_challan_date: receipt.delivery_challan_date?.slice(0, 10) || '',
      vendor_invoice_number: receipt.vendor_invoice_number || '',
      vendor_invoice_date: receipt.vendor_invoice_date?.slice(0, 10) || '',
      manual_po_number: receipt.manual_po_number || '',
      manual_po_date: receipt.manual_po_date?.slice(0, 10) || '',
      remarks: receipt.remarks || '',
    })
    setPaperErrors([])
    setEditing(true)
  }
  const savePaper = async () => {
    setPaperSaving(true)
    setPaperErrors([])
    try {
      const body: Record<string, unknown> = {}
      for (const [k, v] of Object.entries(paper)) body[k] = v.trim() || null
      const updated = await storeRecordActionsApi.updatePrePoReceipt(receipt.id, body)
      setEditing(false)
      onUpdated(updated as PrePoReceipt)
    } catch (err) {
      setPaperErrors(extractErrorMessages(err, 'Failed to save the receipt paperwork.'))
    } finally {
      setPaperSaving(false)
    }
  }
  const setP = (k: keyof typeof paper) => (v: string) => setPaper((p) => ({ ...p, [k]: v }))
  const pending = receipt.status === 'pending_po'
  const prLink = receipt.p2p_number && receipt.p2p_request_id_ref ? recordPath('/dashboard/p2p', receipt, 'p2p_request_id') : null
  const poLink = receipt.po_number && receipt.purchase_order_id ? safePath('/dashboard/p2p/purchase-orders', receipt, 'purchase_order_id') : null
  const posted = !!receipt.stock_posted
  const anyRate = receipt.items.some((i) => i.unit_rate !== null && i.unit_rate !== undefined)
  const heads = ['Code', 'Item', 'Quantity', ...(anyRate ? ['Rate'] : []), ...(posted ? ['Stock', 'Settled by GRN'] : []), 'Remarks']
  const stockText = (i: PrePoReceipt['items'][number]): React.ReactNode => {
    if (i.receipt_posting === 'free') return 'Free stock'
    if (i.receipt_posting !== 'quality') return '—'
    const lotHref = seeQuality && i.inspection_lot_number && i.inspection_lot_id ? safePath('/dashboard/quality/lots', i, 'inspection_lot_id') : null
    return <>Quality{i.inspection_lot_number ? <> — {lotHref ? <Link href={lotHref} title="Open the quality lot" style={{ color: '#2563eb', fontWeight: 600, textDecoration: 'none' }}>{i.inspection_lot_number}</Link> : i.inspection_lot_number}</> : ''}</>
  }
  const qty = (n: number) => n.toLocaleString('en-IN', { maximumFractionDigits: 3 })

  return (
    <>
      <FormSheet icon="box" title={receipt.receipt_number} subtitle={`${receipt.vendor_name} · received ${formatDate(receipt.received_date)}`} onClose={onClose} busy={false} tour="store-bpo-detail"
        footer={<>
          {pending && canCancel && <button type="button" onClick={openPaper} data-tour="store-bpo-edit-paper-btn" style={sheetBtn('secondary', SHEET.BLUE)}>Edit paperwork</button>}
          {pending && canCancel && <button type="button" onClick={() => setCancelling(true)} data-tour="store-bpo-cancel-receipt-btn" style={sheetBtn('danger')}>Cancel receipt</button>}
          {pending && !canCancel && <span style={{ fontSize: 12, color: SHEET.MUTED, alignSelf: 'center' }}>Cancelling needs Create permission on GRN.</span>}
          <button type="button" onClick={onClose} style={sheetBtn('secondary', SHEET.INK)}>Close</button>
        </>}>
        <div style={{ padding: '20px 24px' }}>
          <div style={{ marginBottom: 14, display: 'flex', gap: 8, flexWrap: 'wrap' }}>
            <Pill label={PRE_PO_STATUS_LABEL[receipt.status] || receipt.status} hex={PRE_PO_STATUS_HEX[receipt.status] || '#64748b'} />
            {posted && receipt.status !== 'cancelled' && <span data-tour="store-bpo-in-stock"><Pill label="In stock" hex="#16a34a" /></span>}
          </div>
          {receipt.status === 'cancelled' && receipt.cancel_reason && (
            <p style={{ fontSize: 13, color: '#b91c1c', margin: '0 0 14px' }}>Cancelled — {receipt.cancel_reason}</p>
          )}
          <SheetSection icon="building" title="Receipt">
            <div style={{ display: 'flex', flexWrap: 'wrap', gap: 14 }}>
              <Fact label="Vendor">{receipt.vendor_id && safePath('/dashboard/p2p/vendors', receipt, 'vendor_id') ? <Link href={safePath('/dashboard/p2p/vendors', receipt, 'vendor_id') as string} style={{ color: '#2563eb' }}>{receipt.vendor_name}</Link> : receipt.vendor_name}</Fact>
              <Fact label="Received on">{formatDate(receipt.received_date)}</Fact>
              <Fact label="Store location">{receipt.store_location_name}</Fact>
              <Fact label="Delivery challan no.">{receipt.delivery_challan_number}</Fact>
              <Fact label="Vendor invoice no.">{receipt.vendor_invoice_number}</Fact>
              <Fact label="PO no. (not in portal)">{receipt.manual_po_number ? `${receipt.manual_po_number}${receipt.manual_po_date ? ` dt. ${formatDate(receipt.manual_po_date)}` : ''}` : null}</Fact>
              <Fact label="Recorded by">{receipt.created_by_name}</Fact>
              <Fact label="Purchase request">{prLink ? <Link href={prLink} style={{ color: '#2563eb' }}>{receipt.p2p_number}</Link> : receipt.p2p_number}</Fact>
              <Fact label="Purchase order">{receipt.po_number ? <>{poLink ? <Link href={poLink} style={{ color: '#2563eb' }}><PoNo po={receipt.po_number} tally={receipt.tally_po_number} /></Link> : <PoNo po={receipt.po_number} tally={receipt.tally_po_number} />}{receipt.po_status ? ` · ${receipt.po_status.replace(/_/g, ' ')}` : ''}</> : null}</Fact>
            </div>
            {receipt.remarks && <p style={{ fontSize: 13, color: SHEET.BODY, margin: '6px 0 0' }}>{receipt.remarks}</p>}
          </SheetSection>
          <SheetSection icon="list" title="Items received">
            <div style={{ overflow: 'auto', border: `1px solid ${SHEET.LINE}`, borderRadius: 10 }}>
              <table data-tour="store-bpo-detail-items" style={{ width: '100%', borderCollapse: 'collapse', minWidth: 480 }}>
                <thead><tr>{heads.map((h, hi) => <th key={h} style={h === 'Quantity' || h === 'Rate' || h === 'Settled by GRN' ? { ...th, textAlign: 'right' } : th}>{h}{hi === 0 && <RowCount count={receipt.items.length} />}</th>)}</tr></thead>
                <tbody>
                  {receipt.items.map((i) => (
                    <tr key={i.id}>
                      <td style={{ ...td, whiteSpace: 'nowrap' }}>{i.item_code && safePath('/dashboard/store', i, 'store_item_id') ? <Link href={safePath('/dashboard/store', i, 'store_item_id') as string} title="Open the item" style={{ color: '#2563eb', fontWeight: 600, textDecoration: 'none' }}>{i.item_code}</Link> : (i.item_code || '—')}</td>
                      <td style={td}>{i.item_name}{i.invoice_item_name && <div style={{ fontSize: 12, color: SHEET.MUTED }}>On invoice: {i.invoice_item_name}</div>}</td>
                      <td style={{ ...td, textAlign: 'right', whiteSpace: 'nowrap' }}>{qty(i.quantity)} {i.unit || ''}</td>
                      {anyRate && <td style={{ ...td, textAlign: 'right', whiteSpace: 'nowrap' }}>{i.unit_rate !== null && i.unit_rate !== undefined ? `₹${i.unit_rate.toLocaleString('en-IN', { maximumFractionDigits: 2 })}` : '—'}</td>}
                      {posted && <td style={{ ...td, whiteSpace: 'nowrap' }}>{stockText(i)}</td>}
                      {posted && <td style={{ ...td, textAlign: 'right', whiteSpace: 'nowrap' }}>{qty(i.settled_qty ?? 0)} of {qty(i.quantity)}</td>}
                      <td style={td}>{i.remarks || '—'}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </SheetSection>
          <SheetSection icon="clip" title="Invoice & challan files">
            <PrePoAttachments receipt={receipt} side="store" canUpload={canCancel} onChanged={onUpdated} />
          </SheetSection>
        </div>
      </FormSheet>
      <ReasonSheet open={cancelling} title={`Cancel ${receipt.receipt_number}?`} requireValue confirmLabel="Cancel receipt" cancelLabel="Keep it"
        message={posted
          ? "The receipt leaves Procurement's Before PO list and its stock is taken back out of the store. This is refused if any of it was already issued — return it to the store first — or if a quality lot has no decision yet. Give the reason, e.g. goods returned to the vendor."
          : "The receipt leaves Procurement's Before PO list. Give the reason, e.g. goods returned to the vendor."}
        placeholder="Why is this receipt being cancelled?"
        onCancel={() => setCancelling(false)}
        onConfirm={async (reason) => { const r = await prePoStoreApi.cancel(receipt.id, reason); setCancelling(false); onChanged(r) }} />
      {editing && (
        <FormSheet width={620} icon="edit" title={`Edit paperwork ${receipt.receipt_number}`} subtitle="Items and quantities are already in stock. To change them, cancel this receipt and record it again." onClose={() => setEditing(false)} busy={paperSaving} tour="store-bpo-edit-paper"
          footer={<>
            <button type="button" onClick={() => setEditing(false)} disabled={paperSaving} style={sheetBtn('secondary', SHEET.INK, paperSaving)}>Cancel</button>
            <button type="button" onClick={savePaper} disabled={paperSaving} data-tour="store-bpo-edit-paper-save" style={sheetBtn('primary', SHEET.BLUE, paperSaving)}>{paperSaving ? 'Saving…' : 'Save Changes'}</button>
          </>}>
          <div style={{ padding: '20px 24px' }}>
            {paperErrors.length > 0 && (
              <div role="alert" style={{ background: '#fef2f2', border: '1px solid #fecaca', color: '#991b1b', borderRadius: 10, padding: '10px 12px', fontSize: 13, marginBottom: 12 }}>
                {paperErrors.map((e, i) => <div key={i}>{e}</div>)}
              </div>
            )}
            <SheetSection icon="clip" title="Vendor paperwork">
              <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 12 }}>
                <div><label style={sheetLabel}>Delivery challan no.</label><input style={sheetInput} value={paper.delivery_challan_number} onChange={(e) => setP('delivery_challan_number')(e.target.value)} /></div>
                <div><label style={sheetLabel}>Challan date</label><DateField value={paper.delivery_challan_date} onChange={setP('delivery_challan_date')} /></div>
                <div><label style={sheetLabel}>Vendor invoice no.</label><input style={sheetInput} value={paper.vendor_invoice_number} onChange={(e) => setP('vendor_invoice_number')(e.target.value)} /></div>
                <div><label style={sheetLabel}>Invoice date</label><DateField value={paper.vendor_invoice_date} onChange={setP('vendor_invoice_date')} /></div>
                <div><label style={sheetLabel}>PO no. (not in portal)</label><input style={sheetInput} value={paper.manual_po_number} onChange={(e) => setP('manual_po_number')(e.target.value)} /></div>
                <div><label style={sheetLabel}>PO date</label><DateField value={paper.manual_po_date} onChange={setP('manual_po_date')} /></div>
              </div>
              <div style={{ marginTop: 12 }}><label style={sheetLabel}>Remarks</label><input style={sheetInput} value={paper.remarks} onChange={(e) => setP('remarks')(e.target.value)} /></div>
            </SheetSection>
          </div>
        </FormSheet>
      )}
    </>
  )
}
