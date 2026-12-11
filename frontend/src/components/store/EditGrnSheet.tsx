'use client'

// Edit GRN (owner, 2026-12-10): also a completed GRN. Role & Permissions decide who (Store › GRN & Quality check › Edit a GRN › Edit).
// Every header field and every line; a line whose quantity came from a Quality lot / heats / serials / a Before-PO receipt keeps its
// quantity and bin (the reason is shown on it). Stock follows at the PO rate on the server. A reason is required.
import { useEffect, useState } from 'react'
import { goodsReceiptsApi, storeApi } from '@/lib/api'
import { P2PGoodsReceipt, StoreLocation } from '@/types'
import { extractErrorMessages } from '@/lib/validation'
import DateField from '@/components/erp/DateField'
import Select from '@/components/shared/Select'
import { RowCount } from '@/components/shared/ui'
import { FormSheet, SheetSection, SheetIcon, SheetError, Optional, Req, SHEET, sheetBtn, sheetInput, sheetLabel, sheetHint } from '@/components/shared/FormSheet'

type Line = { received: string; invoice: string; bin: string; remarks: string; over: string; accepted: string; rejected: string }
type Bin = { id: number; code: string; name?: string | null; is_active?: boolean }

const HEADER_TEXT: [keyof P2PGoodsReceipt, string, string][] = [
  ['vendor_invoice_number', 'Vendor invoice no.', 'As on the bill'], ['delivery_challan_number', 'Delivery challan no.', 'As on the challan'],
  ['eway_bill_number', 'E-way bill no.', '12 digits'], ['vehicle_number', 'Vehicle no.', 'MH12AB1234'],
  ['transporter_name', 'Transporter', ''], ['lr_number', 'LR no.', ''], ['gate_entry_number', 'Gate entry no.', ''],
]

const td: React.CSSProperties = { padding: '8px 10px', fontSize: 13, borderTop: `1px solid ${SHEET.LINE}`, verticalAlign: 'top' }
const th: React.CSSProperties = { padding: '8px 10px', fontSize: 11, fontWeight: 600, textTransform: 'uppercase', letterSpacing: '.04em', color: SHEET.MUTED, textAlign: 'left', whiteSpace: 'nowrap' }

export default function EditGrnSheet({ grn, onClose, onSaved }: { grn: P2PGoodsReceipt; onClose: () => void; onSaved: (g: P2PGoodsReceipt) => void }) {
  const [locations, setLocations] = useState<StoreLocation[]>([])
  const [store, setStore] = useState(String(grn.store_location_id ?? ''))
  const [bins, setBins] = useState<Bin[]>([])
  const [received, setReceived] = useState(grn.received_date)
  const [invDate, setInvDate] = useState(grn.vendor_invoice_date || '')
  const [dcDate, setDcDate] = useState(grn.delivery_challan_date || '')
  const [text, setText] = useState<Record<string, string>>(() => Object.fromEntries(HEADER_TEXT.map(([k]) => [k, String(grn[k] ?? '')])))
  const [remarks, setRemarks] = useState(grn.remarks || '')
  const [lines, setLines] = useState<Record<number, Line>>(() => Object.fromEntries(grn.items.map((it) => [it.id, {
    received: String(it.received_quantity), invoice: it.invoice_quantity != null ? String(it.invoice_quantity) : '', bin: it.bin_id ? String(it.bin_id) : '',
    remarks: it.remarks || '', over: it.over_receipt_reason || '',
    accepted: it.accepted_quantity != null ? String(it.accepted_quantity) : '', rejected: it.rejected_quantity != null ? String(it.rejected_quantity) : '',
  }])))
  const [reason, setReason] = useState('')
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState<string | string[]>('')

  useEffect(() => { storeApi.listLocations().then(setLocations).catch(() => setLocations([])) }, [])
  useEffect(() => {
    if (!store) return
    let live = true
    storeApi.listBins(Number(store)).then((b: Bin[]) => { if (live) setBins(b.filter((x) => x.is_active !== false)) }).catch(() => { if (live) setBins([]) })
    return () => { live = false }
  }, [store])

  const storeChanged = store !== String(grn.store_location_id ?? '')
  const setLine = (id: number, patch: Partial<Line>) => setLines((l) => ({ ...l, [id]: { ...l[id], ...patch } }))
  const changeStore = (v: string) => {
    setStore(v)
    // Bins belong to a store: a store change clears the movable lines' bins.
    setLines((l) => Object.fromEntries(Object.entries(l).map(([k, x]) => [k, grn.items.find((i) => i.id === Number(k))?.qty_locked_reason ? x : { ...x, bin: '' }])))
  }

  const num = (s: string) => (s.trim() === '' ? null : Number(s))
  const save = async () => {
    const problems: string[] = []
    if (reason.trim().length < 5) problems.push('Write the reason for the change (at least 5 characters) - it is kept on the GRN history.')
    if (!store) problems.push('Pick the store the goods are in.')
    for (const it of grn.items) {
      const l = lines[it.id]
      if (!(Number(l.received) > 0)) problems.push(`Received quantity for '${it.item_name}' must be greater than zero.`)
    }
    if (problems.length) { setError(problems); return }
    setBusy(true); setError('')
    try {
      const saved = await goodsReceiptsApi.update(grn.id, {
        reason: reason.trim(), store_location_id: Number(store), received_date: received, remarks: remarks.trim() || null,
        gate_entry_at: grn.gate_entry_at || null, vendor_invoice_date: invDate || null, delivery_challan_date: dcDate || null,
        ...Object.fromEntries(HEADER_TEXT.map(([k]) => [k, (text[k as string] || '').trim() || null])),
        items: grn.items.map((it) => {
          const l = lines[it.id]
          const asset = it.receipt_posting === 'none'
          return {
            item_id: it.id, received_quantity: Number(l.received), invoice_quantity: num(l.invoice), bin_id: l.bin ? Number(l.bin) : null,
            remarks: l.remarks.trim() || null, over_receipt_reason: l.over.trim() || null,
            ...(asset && l.accepted !== '' ? { accepted_quantity: Number(l.accepted), rejected_quantity: Number(l.rejected || 0) } : {}),
          }
        }),
      })
      onSaved(saved)
    } catch (e) {
      setError(extractErrorMessages(e, 'Could not save the changes to this GRN.'))
      setBusy(false)
    }
  }

  return (
    <FormSheet width={1040} icon="edit" title={`Edit ${grn.grn_number}`} tour="store-grn-edit-sheet" onSubmit={save} busy={busy} onClose={() => { if (!busy) onClose() }}
      subtitle="Change what was entered wrongly. Stock is corrected at the PO rate; the old and new values and your reason go on the GRN history."
      footer={<>
        <button type="button" onClick={onClose} disabled={busy} style={sheetBtn('secondary', SHEET.INK, busy)}>Cancel</button>
        <button type="submit" disabled={busy} data-tour="store-grn-edit-save" style={sheetBtn('primary', SHEET.BLUE, busy)}>
          <SheetIcon name="check" size={16} />{busy ? 'Saving…' : 'Save changes'}
        </button>
      </>}>
      <div style={{ padding: '20px 24px', display: 'flex', flexDirection: 'column', gap: 18 }}>
        <SheetError error={error} />
        <SheetSection icon="cart" title="Receipt">
          <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fill, minmax(200px, 1fr))', gap: 12 }}>
            <div>
              <label htmlFor="grn-edit-store" style={sheetLabel}>Store location <Req /></label>
              <Select id="grn-edit-store" style={sheetInput} value={store} onChange={(e) => changeStore(e.target.value)} disabled={!!grn.store_locked_reason}
                title={grn.store_locked_reason || undefined}>
                {locations.map((l) => <option key={l.id} value={l.id}>{l.name}</option>)}
              </Select>
              {grn.store_locked_reason && <p style={sheetHint}>{grn.store_locked_reason}</p>}
              {storeChanged && <p style={{ ...sheetHint, color: '#b45309' }}>The stock of every line moves to the new store.</p>}
            </div>
            <div><label style={sheetLabel}>Received date <Req /></label><DateField value={received} onChange={setReceived} /></div>
            <div><label style={sheetLabel}>Vendor invoice date</label><DateField value={invDate} onChange={setInvDate} /></div>
            <div><label style={sheetLabel}>Delivery challan date</label><DateField value={dcDate} onChange={setDcDate} /></div>
            {HEADER_TEXT.map(([k, label, ph]) => (
              <div key={k as string}>
                <label htmlFor={`grn-edit-${k as string}`} style={sheetLabel}>{label}</label>
                <input id={`grn-edit-${k as string}`} style={sheetInput} value={text[k as string]} placeholder={ph}
                  onChange={(e) => setText((t) => ({ ...t, [k as string]: e.target.value }))} />
              </div>
            ))}
          </div>
          <div style={{ marginTop: 12 }}>
            <label htmlFor="grn-edit-remarks" style={sheetLabel}>Remarks <Optional /></label>
            <textarea id="grn-edit-remarks" style={{ ...sheetInput, height: 'auto', minHeight: 60, resize: 'vertical', paddingTop: 8 }} value={remarks} onChange={(e) => setRemarks(e.target.value)} />
          </div>
        </SheetSection>

        <SheetSection icon="box" title="Line Items">
          <div style={{ overflow: 'auto', border: `1px solid ${SHEET.LINE}`, borderRadius: 10 }}>
            <table style={{ width: '100%', borderCollapse: 'collapse', minWidth: 860 }}>
              <thead><tr>{['Item', 'Received', 'Invoice qty', 'Bin', 'Accepted / rejected', 'Remarks'].map((h, i) => <th key={h} style={th}>{h}{i === 0 && <RowCount count={grn.items.length} />}</th>)}</tr></thead>
              <tbody>
                {grn.items.map((it) => {
                  const l = lines[it.id]
                  const locked = it.qty_locked_reason
                  const asset = it.receipt_posting === 'none'
                  const over = Number(l.received) > it.received_quantity && Number(l.received) > it.ordered_quantity
                  return (
                    <tr key={it.id}>
                      <td style={{ ...td, minWidth: 200 }}>
                        <div style={{ fontWeight: 600, color: SHEET.INK }}>{it.item_code ? `${it.item_code} — ` : ''}{it.item_name}</div>
                        <div style={{ fontSize: 11.5, color: SHEET.MUTED }}>Ordered {it.ordered_quantity} {it.unit || ''}</div>
                        {locked && <div style={{ fontSize: 11.5, color: '#b45309', marginTop: 4 }}>Quantity and bin stay: {locked}</div>}
                      </td>
                      <td style={td}>
                        <input aria-label={`Received quantity of ${it.item_name}`} type="number" min={0} step="any" style={{ ...sheetInput, width: 110 }} value={l.received}
                          disabled={!!locked} onChange={(e) => setLine(it.id, { received: e.target.value })} />
                        {over && <input aria-label={`Reason for the extra quantity of ${it.item_name}`} style={{ ...sheetInput, width: 160, marginTop: 6 }} placeholder="Reason for the extra"
                          value={l.over} onChange={(e) => setLine(it.id, { over: e.target.value })} />}
                      </td>
                      <td style={td}>
                        <input aria-label={`Invoice quantity of ${it.item_name}`} type="number" min={0} step="any" style={{ ...sheetInput, width: 110 }} value={l.invoice}
                          placeholder="As billed" onChange={(e) => setLine(it.id, { invoice: e.target.value })} />
                      </td>
                      <td style={td}>
                        {asset ? <span style={{ fontSize: 12, color: SHEET.MUTED }}>No stock</span> : (
                          <Select aria-label={`Bin of ${it.item_name}`} style={{ ...sheetInput, width: 140 }} value={l.bin} disabled={!!locked || !bins.length}
                            onChange={(e) => setLine(it.id, { bin: e.target.value })}>
                            <option value="">{bins.length ? '— no bin —' : 'No bins'}</option>
                            {bins.map((b) => <option key={b.id} value={b.id}>{b.code}{b.name ? ` — ${b.name}` : ''}</option>)}
                          </Select>
                        )}
                      </td>
                      <td style={td}>
                        {asset ? (
                          <div style={{ display: 'flex', gap: 6 }}>
                            <input aria-label={`Accepted quantity of ${it.item_name}`} type="number" min={0} step="any" style={{ ...sheetInput, width: 80 }} placeholder="Acc."
                              value={l.accepted} onChange={(e) => setLine(it.id, { accepted: e.target.value })} />
                            <input aria-label={`Rejected quantity of ${it.item_name}`} type="number" min={0} step="any" style={{ ...sheetInput, width: 80 }} placeholder="Rej."
                              value={l.rejected} onChange={(e) => setLine(it.id, { rejected: e.target.value })} />
                          </div>
                        ) : <span style={{ fontSize: 12, color: SHEET.MUTED }}>{locked ? `${it.accepted_quantity ?? '—'} / ${it.rejected_quantity ?? 0}` : 'Accepted = received'}</span>}
                      </td>
                      <td style={td}>
                        <input aria-label={`Remarks of ${it.item_name}`} style={{ ...sheetInput, width: 180 }} value={l.remarks} onChange={(e) => setLine(it.id, { remarks: e.target.value })} />
                      </td>
                    </tr>
                  )
                })}
              </tbody>
            </table>
          </div>
        </SheetSection>

        <div>
          <label htmlFor="grn-edit-reason" style={sheetLabel}>Reason for the change <Req /></label>
          <textarea id="grn-edit-reason" style={{ ...sheetInput, height: 'auto', minHeight: 60, resize: 'vertical', paddingTop: 8 }} maxLength={1000}
            placeholder="e.g. Store counted 8, the vendor sent 5" value={reason} onChange={(e) => setReason(e.target.value)} />
        </div>
      </div>
    </FormSheet>
  )
}
