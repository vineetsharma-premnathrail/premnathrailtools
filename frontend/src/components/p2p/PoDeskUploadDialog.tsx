'use client'

// Accounts: upload the Tally PO of ONE vendor that a buyer sent to Accounts (2026-11-26). Same fields as the
// buyer's Upload PO (Tally PO no., PDF, delivery store, expected date, each line's quantity / price / tax), but
// the vendor is fixed to the one that was sent and the lines are what is still awarded and not on a PO. The server
// builds the PO from the lines (Item Master ids carry to the GRN). Since 2026-12-02 the PO then waits for the buyer, who adds the
// two terms pages; saving them sends the PO for approval.

import { useEffect, useState } from 'react'
import { p2pApi, poDeskApi, storeApi, organizationApi } from '@/lib/api'
import { accountAssignmentApi } from '@/lib/mmLogisticsApi'
import { PoDeskHandoffDetail, P2PRequest } from '@/types'
import { FormSheet, SheetColumns, SheetSection, SheetIcon, Req, Optional, SHEET, sheetBtn, sheetInput, sheetLabel, sheetHint, FileDropZone } from '@/components/shared/FormSheet'
import { RowCount } from '@/components/shared/ui'
import SearchableSelect from '@/components/erp/SearchableSelect'
import DateField from '@/components/erp/DateField'
import DraftBanner from '@/components/shared/DraftBanner'
import { useFormDraft } from '@/lib/formDraft'
import { extractErrorMessages } from '@/lib/validation'
import { formatDate } from '@/lib/format'

/** Today + n days as YYYY-MM-DD (local date). */
const addDays = (n: number) => { const d = new Date(); d.setDate(d.getDate() + n); return `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, '0')}-${String(d.getDate()).padStart(2, '0')}` }

type Store = { id: number; name: string; code: string; branch_id?: number | null; is_active?: boolean }
type Branch = { id: number; name: string; code: string }
type Row = { on?: boolean; qty?: string; unitPrice?: string; taxRate?: string }

const EPS = 0.0005
const th: React.CSSProperties = { textAlign: 'left', padding: '8px 10px', fontSize: 11, fontWeight: 600, textTransform: 'uppercase', color: SHEET.MUTED, background: SHEET.SOFT, whiteSpace: 'nowrap' }
const td: React.CSSProperties = { padding: '6px 10px', fontSize: 13, color: SHEET.INK, borderTop: `1px solid ${SHEET.LINE}`, verticalAlign: 'middle' }
const fmt = (n: number) => n.toLocaleString('en-IN', { maximumFractionDigits: 3 })

export default function PoDeskUploadDialog({ handoff, onClose, onUploaded }: {
  handoff: PoDeskHandoffDetail
  onClose: () => void
  onUploaded: () => void
}) {
  const [tallyNo, setTallyNo] = useState('')
  const [files, setFiles] = useState<File[]>([])
  const [storeId, setStoreId] = useState('')
  const [expected, setExpected] = useState('')
  const [costCenterId, setCostCenterId] = useState('')
  const [costCenters, setCostCenters] = useState<{ id: number; label: string }[]>([])
  const [stores, setStores] = useState<Store[]>([])
  const [rows, setRows] = useState<Record<number, Row>>({})
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')

  const lines = handoff.lines.filter((l) => l.remaining_qty > EPS)
  const needsCostCenter = !!handoff.pr.needs_cost_center

  useEffect(() => {
    let cancelled = false
    if (needsCostCenter) {
      accountAssignmentApi.options('cost_center').then((r) => { if (!cancelled) setCostCenters(r.options || []) }).catch(() => { if (!cancelled) setCostCenters([]) })
    }
    // Ship to: the plant the requisition names ("Name (CODE)") and its first store (the PR is readable by Accounts).
    Promise.all([
      storeApi.listLocations(undefined, { allPlants: true }),
      organizationApi.listBranches(),
      p2pApi.get(handoff.pr.id).catch(() => null as P2PRequest | null),
    ]).then(([ls, bs, pr]: [Store[], Branch[], P2PRequest | null]) => {
      if (cancelled) return
      const active = (ls || []).filter((l) => l.is_active !== false)
      setStores(active)
      const targets = new Set((pr?.items || []).map((i) => (i.ship_to || '').trim()).filter(Boolean))
      const branch = targets.size === 1 ? (bs || []).find((b) => `${b.name} (${b.code})` === [...targets][0]) : undefined
      const first = branch ? active.filter((l) => l.branch_id === branch.id).sort((a, b) => a.name.localeCompare(b.name))[0] : undefined
      if (first) setStoreId((cur) => cur || String(first.id))
    }).catch(() => { if (!cancelled) setStores([]) })
    return () => { cancelled = true }
  }, [needsCostCenter, handoff.pr.id])

  const draft = useFormDraft(`po-sent-upload-${handoff.id}`, { tallyNo, storeId, expected, costCenterId, rows }, (d) => {
    setTallyNo(d.tallyNo || ''); setStoreId(d.storeId || ''); setExpected(d.expected || ''); setCostCenterId(d.costCenterId || ''); setRows(d.rows || {})
  })

  const rowOf = (id: number): Row => rows[id] || {}
  const setRow = (id: number, patch: Partial<Row>) => setRows((p) => ({ ...p, [id]: { ...(p[id] || {}), ...patch } }))
  const isOn = (id: number) => rowOf(id).on !== false
  const qtyOf = (id: number, max: number) => (rowOf(id).qty != null && rowOf(id).qty !== '' ? Number(rowOf(id).qty) : max)
  // Price / tax: what was typed, else the vendor's quoted figure (shown as the starting value).
  const priceOf = (id: number, quoted: number | null | undefined) => (rowOf(id).unitPrice != null && rowOf(id).unitPrice !== '' ? Number(rowOf(id).unitPrice) : Number(quoted) || 0)
  const taxOf = (id: number, quoted: number | null | undefined): number | null => {
    const t = rowOf(id).taxRate
    if (t !== undefined && t !== '') return Number(t)
    return quoted != null ? Number(quoted) : null
  }
  const ticked = lines.filter((l) => isOn(l.pr_item_id))
  const total = ticked.reduce((sum, l) => sum + qtyOf(l.pr_item_id, l.remaining_qty) * priceOf(l.pr_item_id, l.unit_price) * (1 + (taxOf(l.pr_item_id, l.gst_rate) ?? 0) / 100), 0)
  const close = () => { if (!busy) onClose() }

  const upload = async () => {
    const problems: string[] = []
    if (!tallyNo.trim()) problems.push('Enter the Tally PO number — the voucher number of this PO in Tally.')
    if (!files.length) problems.push('Attach the Tally PO print as a PDF (print it from Tally to PDF).')
    if (!storeId) problems.push('Pick the store the goods are delivered to.')
    if (needsCostCenter && !costCenterId) problems.push('Pick the cost centre this department purchase is charged to.')
    if (!ticked.length) problems.push('Tick at least one line to put on this PO.')
    const badQty = ticked.filter((l) => { const q = qtyOf(l.pr_item_id, l.remaining_qty); return !(q > 0) || q > l.remaining_qty + EPS }).map((l) => `${l.item_name} (up to ${fmt(l.remaining_qty)})`)
    if (badQty.length) problems.push(`Quantity must be more than 0 and not above what is left to order for: ${badQty.join(', ')}.`)
    const unpriced = ticked.filter((l) => !(priceOf(l.pr_item_id, l.unit_price) > 0)).map((l) => l.item_name)
    if (unpriced.length) problems.push(`Enter the unit price (as on the Tally PO) for: ${unpriced.join(', ')}.`)
    const noTax = ticked.filter((l) => taxOf(l.pr_item_id, l.gst_rate) === null).map((l) => l.item_name)
    if (noTax.length) problems.push(`Enter the GST / tax % (as on the Tally PO; type 0 if the item is exempt) for: ${noTax.join(', ')}.`)
    const badTax = ticked.filter((l) => { const t = taxOf(l.pr_item_id, l.gst_rate); return t !== null && !(t >= 0 && t <= 100) }).map((l) => l.item_name)
    if (badTax.length) problems.push(`Tax % must be between 0 and 100 for: ${badTax.join(', ')}.`)
    if (problems.length) { setError(problems.join(' ')); return }
    setBusy(true); setError('')
    try {
      await poDeskApi.uploadPO(handoff.id, tallyNo.trim(), {
        vendor_quotation_id: handoff.vendor_quotation_id,
        cost_center_id: needsCostCenter ? Number(costCenterId) : undefined,
        ship_to_location_id: Number(storeId),
        expected_delivery: handoff.delivery_days != null ? undefined : (expected || undefined),
        lines: ticked.map((l) => ({
          pr_item_id: l.pr_item_id,
          quantity: qtyOf(l.pr_item_id, l.remaining_qty),
          unit_price: priceOf(l.pr_item_id, l.unit_price),
          tax_rate: taxOf(l.pr_item_id, l.gst_rate),
        })),
      }, files[0])
      draft.clear()
      onUploaded()
    } catch (err) {
      setError(extractErrorMessages(err, 'Could not upload the PO — check the details and try again.').join(' '))
      setBusy(false)
    }
  }

  const errorBox = error ? <div role="alert" style={{ padding: '10px 14px', marginBottom: 16, borderRadius: 10, background: 'rgba(220,38,38,0.08)', border: '1px solid rgba(220,38,38,0.2)', color: '#b91c1c', fontSize: 13 }}>{error}</div> : null

  return (
    <FormSheet icon="upload" title="Upload PO" tour="po-sent-upload-sheet" onSubmit={upload}
      subtitle={`${handoff.pr.number} · ${handoff.rfq.number} · ${handoff.vendor.name} — attach the PO made in Tally; it goes to the purchaser for the terms pages, then for approval.`}
      onClose={close} busy={busy}
      footer={<>
        <button type="button" onClick={close} disabled={busy} style={sheetBtn('secondary', SHEET.INK, busy)}>Cancel</button>
        <button type="submit" disabled={busy} data-tour="po-sent-upload-submit" style={sheetBtn('primary', SHEET.BLUE, busy)}>
          <SheetIcon name="upload" size={16} />{busy ? 'Uploading…' : 'Upload & send to purchaser'}
        </button>
      </>}>
      <div style={{ padding: '0 24px' }}><DraftBanner draft={draft} /></div>
      <SheetColumns
        left={<>
          {errorBox}
          <SheetSection icon="doc" title="1. Tally PO">
            <label htmlFor="po-sent-tally-no" style={sheetLabel}>Tally PO no. <Req /></label>
            <input id="po-sent-tally-no" value={tallyNo} onChange={(e) => setTallyNo(e.target.value)} maxLength={100} placeholder="e.g. PO/0042/26-27" style={sheetInput} data-tour="po-sent-upload-number" />
            <div style={{ marginTop: 12 }}>
              <label style={sheetLabel}>Tally PO print (PDF) <Req /></label>
              <FileDropZone files={files} onChange={setFiles} accept=".pdf,application/pdf" max={1} hint="PDF only · up to 15 MB" tour="po-sent-upload-file" />
            </div>
          </SheetSection>
          <SheetSection icon="building" title="2. Vendor">
            <p style={{ fontSize: 13.5, fontWeight: 600, color: SHEET.INK, margin: 0 }}>{handoff.vendor.name}</p>
            <p style={sheetHint}>The purchaser sent this vendor, so the PO is made for it. Other vendors of the RFQ have their own Sent to Accounts entry in Purchase Orders.</p>
          </SheetSection>
        </>}
        right={<>
          <SheetSection icon="truck" title="3. Delivery">
            <label style={sheetLabel}>Deliver to store <Req /></label>
            <SearchableSelect value={storeId} onChange={setStoreId} placeholder="Search store…" ariaLabel="Deliver to store"
              options={stores.map((s) => ({ value: String(s.id), label: `${s.code} — ${s.name}` }))} />
            <p style={sheetHint}>The store&apos;s address is the PO&apos;s delivery address; the GRN is done there.</p>
            <div style={{ marginTop: 12 }}>
              {handoff.delivery_days != null ? <>
                {/* The buyer fills the days at Send to Accounts (owner, 2026-11-30); the PO's date = PO date + days. */}
                <span style={sheetLabel}>Expected delivery</span>
                <p style={{ fontSize: 13.5, fontWeight: 600, color: SHEET.INK, margin: '4px 0 0' }}>
                  {handoff.delivery_days} day{handoff.delivery_days === 1 ? '' : 's'} after the PO — {formatDate(addDays(handoff.delivery_days))} if the PO is uploaded today
                </p>
                <p style={sheetHint}>Filled by the purchaser{handoff.rfq.buyer_name ? ` (${handoff.rfq.buyer_name})` : ''} when sending this vendor. To change it, ask the purchaser.</p>
              </> : <>
                <label style={sheetLabel}>Expected delivery <Optional /></label>
                <DateField value={expected} onChange={setExpected} />
                {handoff.rfq.delivery_lead_time && <p style={sheetHint}>Vendor&apos;s lead time: {handoff.rfq.delivery_lead_time}</p>}
              </>}
            </div>
            {needsCostCenter && (
              <div style={{ marginTop: 12 }}>
                <label style={sheetLabel}>Cost centre (charged to) <Req /></label>
                <SearchableSelect value={costCenterId} onChange={setCostCenterId} placeholder="Search cost centre…" ariaLabel="Cost centre"
                  options={costCenters.map((c) => ({ value: String(c.id), label: c.label }))} />
                <p style={sheetHint}>A department running-cost purchase is charged to a cost centre; Finance books the invoice to it.</p>
              </div>
            )}
          </SheetSection>
        </>}
      />
      <div style={{ padding: '4px 24px 20px', borderTop: `1px solid ${SHEET.LINE}` }}>
        <div style={{ paddingTop: 16 }}>
          <SheetSection icon="list" title={`4. Lines on this PO — ${handoff.vendor.name} (prices as on the Tally PO)`}>
            {lines.length === 0 ? (
              <p style={{ fontSize: 13, color: SHEET.MUTED, margin: 0 }}>Every awarded quantity of this vendor is already on a PO, so there is nothing left to upload.</p>
            ) : (
              <div data-tour="po-sent-upload-lines" style={{ overflow: 'auto', border: `1px solid ${SHEET.LINE}`, borderRadius: 10 }}>
                <table style={{ width: '100%', borderCollapse: 'collapse', minWidth: 640 }}>
                  <thead>
                    <tr>
                      <th style={{ ...th, width: 36 }} aria-label="On this PO" />
                      <th style={th}>Item<RowCount count={lines.length} /></th>
                      <th style={{ ...th, textAlign: 'right' }}>Left to order</th>
                      <th style={th}>Quantity <Req /></th>
                      <th style={th}>Unit price <Req /></th>
                      <th style={th}>Tax % *</th>
                    </tr>
                  </thead>
                  <tbody>
                    {lines.map((l) => {
                      const id = l.pr_item_id
                      const on = isOn(id)
                      const r = rowOf(id)
                      return (
                        <tr key={id} style={{ opacity: on ? 1 : 0.55 }}>
                          <td style={td}><input type="checkbox" checked={on} onChange={(e) => setRow(id, { on: e.target.checked })} aria-label={`Put ${l.item_name} on this PO`} /></td>
                          <td style={td}>{l.item_code && <b>{l.item_code} — </b>}{l.item_name}</td>
                          <td style={{ ...td, textAlign: 'right', whiteSpace: 'nowrap' }}>{fmt(l.remaining_qty)} {l.unit || ''}</td>
                          <td style={td}>
                            <input type="number" min={0} max={l.remaining_qty} step="any" inputMode="decimal" disabled={!on} aria-label={`Quantity of ${l.item_name}`}
                              value={r.qty ?? String(l.remaining_qty)} onChange={(e) => setRow(id, { qty: e.target.value })} style={{ ...sheetInput, width: 96 }} />
                          </td>
                          <td style={td}>
                            <input type="number" min={0} step="0.01" inputMode="decimal" disabled={!on} aria-label={`Unit price of ${l.item_name}`}
                              value={r.unitPrice ?? (l.unit_price != null ? String(l.unit_price) : '')} onChange={(e) => setRow(id, { unitPrice: e.target.value })} style={{ ...sheetInput, width: 120 }} />
                          </td>
                          <td style={td}>
                            <input type="number" min={0} max={100} step="0.01" inputMode="decimal" disabled={!on} aria-label={`Tax % of ${l.item_name}`}
                              value={r.taxRate ?? (l.gst_rate != null ? String(l.gst_rate) : '')} onChange={(e) => setRow(id, { taxRate: e.target.value })} style={{ ...sheetInput, width: 80 }} />
                          </td>
                        </tr>
                      )
                    })}
                  </tbody>
                </table>
              </div>
            )}
            <p style={{ ...sheetHint, fontWeight: 600, color: SHEET.INK }}>PO value (incl. tax): ₹{total.toLocaleString('en-IN', { minimumFractionDigits: 2, maximumFractionDigits: 2 })}</p>
            <p style={sheetHint}>The boxes start with the vendor&apos;s quoted rate and GST; change them to match the Tally PO. Lower a quantity to order less than is left (the rest can go on another PO). Un-tick a line to leave it off this PO. The PO goes to the purchaser, who adds the terms pages; saving them sends it to the PO approvers, then a Director. The store receives it only after you click Move to GRN.</p>
          </SheetSection>
        </div>
      </div>
    </FormSheet>
  )
}
