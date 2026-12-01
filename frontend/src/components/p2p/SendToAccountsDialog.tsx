'use client'

// Send to Accounts (2026-11-26): the buyer hands each awarded vendor to Accounts, who make the
// Tally PO. One card per vendor: what is sent (lines, quantity, rate), the vendor's documents already in the
// vendor master (tick the ones Accounts needs), and a way to upload a new file to the vendor master first.
// A NEW vendor (no PO ever) should get the GST certificate and a cancelled cheque / bank letter shared; since
// 2026-11-27 (owner) this only warns, Send stays on. The Accounts users who will receive it are listed.

import { useEffect, useMemo, useState } from 'react'
import { rfqApi, vendorsApi } from '@/lib/api'
import { RFQ, SendToAccountsPreview, SendToAccountsVendor, VendorDocumentLite } from '@/types'
import { FormSheet, SheetSection, SheetIcon, SheetError, FileDropZone, SHEET, sheetBtn, sheetInput, sheetLabel, sheetHint, Req } from '@/components/shared/FormSheet'
import SearchableSelect from '@/components/erp/SearchableSelect'
import { Pill, RowCount } from '@/components/shared/ui'
import { extractErrorMessages } from '@/lib/validation'
import { formatDate } from '@/lib/format'

/** Vendor document types the vendor master accepts (backend VENDOR_DOC_TYPES). */
export const VENDOR_DOC_TYPE_OPTIONS = [
  { value: 'gst_certificate', label: 'GST certificate' },
  { value: 'cancelled_cheque', label: 'Cancelled cheque' },
  { value: 'bank_proof', label: 'Bank letter / passbook copy' },
  { value: 'pan', label: 'PAN card' },
  { value: 'msme', label: 'MSME / Udyam certificate' },
  { value: 'iso', label: 'ISO certificate' },
  { value: 'other', label: 'Other' },
]
const BANK_TYPES = ['cancelled_cheque', 'bank_proof']
const typeLabel = (t: string) => VENDOR_DOC_TYPE_OPTIONS.find((o) => o.value === t)?.label || t.replace(/_/g, ' ')

const th: React.CSSProperties = { textAlign: 'left', padding: '7px 10px', fontSize: 11, fontWeight: 600, textTransform: 'uppercase', color: SHEET.MUTED, background: SHEET.SOFT, whiteSpace: 'nowrap' }
const td: React.CSSProperties = { padding: '6px 10px', fontSize: 13, color: SHEET.INK, borderTop: `1px solid ${SHEET.LINE}`, verticalAlign: 'middle' }
const fmtQty = (n: number | null | undefined) => (n == null ? '—' : Number(n.toFixed(3)).toLocaleString('en-IN'))
const money = (n: number | null | undefined) => (n == null ? '—' : `₹${n.toLocaleString('en-IN', { minimumFractionDigits: 2, maximumFractionDigits: 2 })}`)
const fmtSize = (n?: number | null) => (n == null ? '' : n >= 1048576 ? `${(n / 1048576).toFixed(1)} MB` : `${Math.max(1, Math.round(n / 1024))} KB`)

/** Requirement groups still unmet: the bank proof is one group (cancelled cheque OR bank letter). */
function missingGroups(v: SendToAccountsVendor, ticked: VendorDocumentLite[]): string[] {
  if (!v.is_new_vendor) return []
  const required = v.required_doc_types.flatMap((t) => t.split('|').map((x) => x.trim()).filter(Boolean))
  const out: string[] = []
  const have = new Set(ticked.map((d) => d.doc_type))
  let bankDone = false
  for (const t of required) {
    if (BANK_TYPES.includes(t)) {
      if (bankDone) continue
      bankDone = true
      if (!BANK_TYPES.some((b) => have.has(b))) out.push('a cancelled cheque or a bank letter / passbook copy')
    } else if (!have.has(t)) out.push(`the ${typeLabel(t)}`)
  }
  return out
}

export default function SendToAccountsDialog({ rfq, onClose, onSent }: {
  rfq: RFQ
  onClose: () => void
  /** `mail` is the server's message about the email to Accounts (shown on the RFQ page). */
  onSent: (mail: { status: string; message: string } | undefined) => void
}) {
  const [preview, setPreview] = useState<SendToAccountsPreview | null>(null)
  const [loadError, setLoadError] = useState('')
  const [picked, setPicked] = useState<number[]>([])                 // vendor_quotation_ids to send
  const [docs, setDocs] = useState<Record<number, VendorDocumentLite[]>>({})   // vq id -> documents (existing + uploaded here)
  const [ticks, setTicks] = useState<Record<number, number[]>>({})   // vq id -> ticked document ids
  const [notes, setNotes] = useState<Record<number, string>>({})
  // The buyer's delivery time per vendor, in days after the PO (owner, 2026-11-30: the buyer fills it, not Accounts).
  const [dueDays, setDueDays] = useState<Record<number, string>>({})
  const [note, setNote] = useState('')
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState<string | string[]>('')

  useEffect(() => {
    let alive = true
    rfqApi.getSendToAccountsPreview(rfq.id)
      .then((p) => {
        if (!alive) return
        setPreview(p)
        const sendable = p.vendors.filter((v) => !v.already_sent && v.vendor_id != null && v.lines.some((l) => l.remaining_qty > 1e-6))
        setPicked(sendable.map((v) => v.vendor_quotation_id))
        setDocs(Object.fromEntries(p.vendors.map((v) => [v.vendor_quotation_id, v.documents])))
      })
      .catch((err) => { if (alive) setLoadError(extractErrorMessages(err, 'Could not load the awarded vendors of this RFQ. Award the lines first (Line quotes & comparison), then try again.').join(' ')) })
    return () => { alive = false }
  }, [rfq.id])

  const vendors = useMemo(() => [...(preview?.vendors || [])].sort((a, b) => a.vendor_name.localeCompare(b.vendor_name)), [preview])
  const tickedDocs = (v: SendToAccountsVendor) => (docs[v.vendor_quotation_id] || []).filter((d) => (ticks[v.vendor_quotation_id] || []).includes(d.id))
  const deskUsers = preview?.po_desk_users || []

  const sendable = (v: SendToAccountsVendor) => !v.already_sent && v.vendor_id != null && v.lines.some((l) => l.remaining_qty > 1e-6)
  const pickedVendors = vendors.filter((v) => picked.includes(v.vendor_quotation_id))
  // Papers are optional (owner, 2026-11-27): missing papers of a new vendor only warn; Accounts check them before the PO.
  const validDays = (s: string | undefined) => !!s && /^\d+$/.test(s) && Number(s) <= 730
  const missingDate = pickedVendors.filter((v) => !validDays(dueDays[v.vendor_quotation_id]))
  const canSend = !busy && !!preview && pickedVendors.length > 0 && deskUsers.length > 0 && missingDate.length === 0
  const close = () => { if (!busy) onClose() }

  const toggleDoc = (vq: number, id: number) => setTicks((t) => {
    const cur = t[vq] || []
    return { ...t, [vq]: cur.includes(id) ? cur.filter((x) => x !== id) : [...cur, id] }
  })

  const send = async () => {
    if (!canSend) return
    setBusy(true); setError('')
    try {
      const res = await rfqApi.sendToAccounts(rfq.id, {
        vendors: pickedVendors.map((v) => ({ vendor_quotation_id: v.vendor_quotation_id, document_ids: ticks[v.vendor_quotation_id] || [], note: (notes[v.vendor_quotation_id] || '').trim() || null, delivery_days: Number(dueDays[v.vendor_quotation_id]) })),
        note: note.trim() || null,
      })
      onSent(res.mail)
    } catch (err) {
      setError(extractErrorMessages(err, 'Could not send the vendors to Accounts. Check the details and try again.'))
      setBusy(false)
    }
  }

  return (
    <FormSheet width={820} icon="send" title="Send to Accounts" tour="rfq-send-accounts-sheet"
      subtitle={`${rfq.rfq_number} · ${rfq.p2p_number || 'requisition'} — Accounts make the Tally PO for each vendor you send.`}
      onClose={close} busy={busy}
      footer={<>
        {missingDate.length > 0
          ? <span role="status" style={{ marginRight: 'auto', fontSize: 12.5, color: '#b45309', maxWidth: 360 }}>Fill 'Delivery (days after PO)' for {missingDate.map((v) => v.vendor_name).join(', ')}.</span>
          : deskUsers.length > 0 && <span style={{ marginRight: 'auto', fontSize: 12.5, color: SHEET.MUTED, maxWidth: 360 }}>Goes to: {deskUsers.map((u) => u.name).join(', ')}</span>}
        <button type="button" onClick={close} disabled={busy} style={sheetBtn('secondary', SHEET.INK, busy)}>Cancel</button>
        <button type="button" data-tour="rfq-send-accounts-submit" onClick={send} disabled={!canSend} style={sheetBtn('primary', SHEET.BLUE, !canSend)}>
          <SheetIcon name="send" size={16} />{busy ? 'Sending…' : `Send to Accounts${pickedVendors.length ? ` (${pickedVendors.length})` : ''}`}
        </button>
      </>}>
      <div style={{ padding: '20px 24px' }}>
        <SheetError error={error || loadError} />
        {!preview && !loadError && <p style={{ fontSize: 13, color: SHEET.MUTED, margin: 0 }}>Loading the awarded vendors…</p>}
        {preview && deskUsers.length === 0 && (
          <div role="alert" style={{ padding: '10px 14px', marginBottom: 14, borderRadius: 10, background: '#fffbeb', border: '1px solid rgba(217,119,6,0.3)', color: '#92400e', fontSize: 13 }}>
            Nobody is set up to receive this at Accounts. Ask the admin to pick them in Procurement › Settings (gear) › Purchase Orders › Accounts users, then send again.
          </div>
        )}
        {preview && vendors.length === 0 && <p style={{ fontSize: 13, color: SHEET.MUTED, margin: 0 }}>No vendor has an award on this RFQ yet. Award the lines in Line quotes &amp; comparison first.</p>}

        {vendors.map((v) => (
          <VendorCard key={v.vendor_quotation_id} v={v} on={picked.includes(v.vendor_quotation_id)} canPick={sendable(v) && !busy}
            onToggle={() => setPicked((p) => (p.includes(v.vendor_quotation_id) ? p.filter((x) => x !== v.vendor_quotation_id) : [...p, v.vendor_quotation_id]))}
            docs={docs[v.vendor_quotation_id] || []} ticks={ticks[v.vendor_quotation_id] || []}
            onTick={(id) => toggleDoc(v.vendor_quotation_id, id)}
            onUploaded={(rows) => {
              setDocs((d) => ({ ...d, [v.vendor_quotation_id]: [...(d[v.vendor_quotation_id] || []), ...rows] }))
              setTicks((t) => ({ ...t, [v.vendor_quotation_id]: [...(t[v.vendor_quotation_id] || []), ...rows.map((r) => r.id)] }))
            }}
            missing={picked.includes(v.vendor_quotation_id) ? missingGroups(v, tickedDocs(v)) : []}
            note={notes[v.vendor_quotation_id] || ''} onNote={(t) => setNotes((n) => ({ ...n, [v.vendor_quotation_id]: t }))}
            due={dueDays[v.vendor_quotation_id] || ''} onDue={(d) => setDueDays((m) => ({ ...m, [v.vendor_quotation_id]: d }))} busy={busy} />
        ))}

        {vendors.length > 0 && (
          <SheetSection icon="doc" title="Note for Accounts (optional)">
            <textarea value={note} onChange={(e) => setNote(e.target.value)} rows={2} maxLength={2000} disabled={busy} aria-label="Note for Accounts"
              style={{ ...sheetInput, height: 'auto', resize: 'vertical' }} placeholder="e.g. Vendor agreed 30 days credit; deliver to Plant 2 store" />
            <p style={sheetHint}>The RFQ&apos;s payment terms, delivery time and late-delivery clause go with it automatically.</p>
          </SheetSection>
        )}
      </div>
    </FormSheet>
  )
}

function VendorCard({ v, on, canPick, onToggle, docs, ticks, onTick, onUploaded, missing, note, onNote, due, onDue, busy }: {
  v: SendToAccountsVendor; on: boolean; canPick: boolean; onToggle: () => void
  docs: VendorDocumentLite[]; ticks: number[]; onTick: (id: number) => void
  onUploaded: (rows: VendorDocumentLite[]) => void
  missing: string[]; note: string; onNote: (t: string) => void
  due: string; onDue: (d: string) => void; busy: boolean
}) {
  const lines = v.lines.filter((l) => l.awarded_qty > 0)
  const total = lines.reduce((sum, l) => (l.unit_price == null ? sum : sum + l.remaining_qty * l.unit_price * (1 + (l.gst_rate ?? 0) / 100)), 0)
  const anyPrice = lines.some((l) => l.unit_price != null)
  const [docType, setDocType] = useState('')
  const [files, setFiles] = useState<File[]>([])
  const [upBusy, setUpBusy] = useState(false)
  const [upError, setUpError] = useState('')
  const [viewError, setViewError] = useState('')

  const upload = async () => {
    if (v.vendor_id == null) return
    if (!docType) { setUpError('Pick what kind of document this is (for example GST certificate), then upload.'); return }
    if (!files.length) { setUpError('Choose the file to upload.'); return }
    setUpBusy(true); setUpError('')
    try {
      const rows = await vendorsApi.uploadDocuments(v.vendor_id, docType, files)
      onUploaded(rows.map((r) => ({ id: r.id, doc_type: r.doc_type, doc_type_label: r.doc_type_label, file_name: r.file_name, file_size: r.file_size, created_at: r.created_at })))
      setFiles([]); setDocType('')
    } catch (err) {
      setUpError(extractErrorMessages(err, 'Could not upload the file to the vendor master. Check that it is a PDF, photo, Word or Excel file under 10 MB and try again.').join(' '))
    } finally { setUpBusy(false) }
  }

  const view = async (id: number) => {
    if (v.vendor_id == null) return
    setViewError('')
    try { await vendorsApi.openDocument(v.vendor_id, id) }
    catch (err) { setViewError(extractErrorMessages(err, 'Could not open the document.').join(' ')) }
  }

  return (
    <div data-tour="rfq-send-accounts-vendor" style={{ border: `1px solid ${on ? SHEET.BLUE : SHEET.LINE}`, borderRadius: 14, padding: 14, marginBottom: 16, background: '#fff', opacity: canPick || on ? 1 : 0.85 }}>
      <label style={{ display: 'flex', alignItems: 'center', gap: 10, cursor: canPick ? 'pointer' : 'default', flexWrap: 'wrap' }}>
        <input type="checkbox" checked={on} disabled={!canPick} onChange={onToggle} aria-label={`Send ${v.vendor_name} to Accounts`} />
        <span style={{ fontSize: 15, fontWeight: 700, color: SHEET.INK }}>{v.vendor_name}</span>
        {v.is_new_vendor && <Pill label="New vendor" hex="#d97706" title="No PO has ever been made with this vendor, so Accounts need its documents." />}
        {v.already_sent && <Pill label={`Already sent ${formatDate(v.already_sent.sent_at)}`} hex="#16a34a" title={v.already_sent.sent_by_name ? `Sent by ${v.already_sent.sent_by_name}. To change it, use Ask to reopen.` : 'To change it, use Ask to reopen.'} />}
        {!v.already_sent && v.vendor_id == null && <Pill label="Not in vendor master" hex="#dc2626" title="Add the vendor in Procurement › Vendors, then re-record the quote against it." />}
        {!v.already_sent && v.vendor_id != null && !lines.some((l) => l.remaining_qty > 1e-6) && <Pill label="Nothing left to send" hex="#64748b" title="Every awarded quantity is already on a PO." />}
        {v.vendor_status && v.vendor_status !== 'active' && <Pill label={`Vendor ${v.vendor_status}`} hex="#dc2626" title="An inactive vendor cannot get a PO. Make the vendor active in Procurement › Vendors first." />}
      </label>

      <div style={{ overflow: 'auto', border: `1px solid ${SHEET.LINE}`, borderRadius: 10, marginTop: 12 }}>
        <table style={{ width: '100%', borderCollapse: 'collapse', minWidth: 560 }}>
          <thead><tr>
            <th style={th}>Item<RowCount count={lines.length} /></th><th style={{ ...th, textAlign: 'right' }}>Qty to send</th>
            <th style={{ ...th, textAlign: 'right' }}>Rate</th><th style={{ ...th, textAlign: 'right' }}>GST %</th><th style={{ ...th, textAlign: 'right' }}>Value (incl. GST)</th>
          </tr></thead>
          <tbody>
            {lines.map((l) => (
              <tr key={l.pr_item_id}>
                <td style={td}>{l.item_code && <b>{l.item_code} — </b>}{l.item_name}</td>
                <td style={{ ...td, textAlign: 'right', whiteSpace: 'nowrap' }}>{fmtQty(l.remaining_qty)} {l.unit || ''}{l.on_po_qty > 0 && <span style={{ color: SHEET.MUTED, fontSize: 11.5 }}> (of {fmtQty(l.awarded_qty)}; {fmtQty(l.on_po_qty)} on a PO)</span>}</td>
                <td style={{ ...td, textAlign: 'right' }}>{money(l.unit_price)}</td>
                <td style={{ ...td, textAlign: 'right' }}>{l.gst_rate != null ? `${l.gst_rate}%` : '—'}</td>
                <td style={{ ...td, textAlign: 'right', whiteSpace: 'nowrap' }}>{l.unit_price == null ? '—' : money(l.remaining_qty * l.unit_price * (1 + (l.gst_rate ?? 0) / 100))}</td>
              </tr>
            ))}
            {anyPrice && (
              <tr><td colSpan={4} style={{ ...td, textAlign: 'right', fontWeight: 700 }}>Total</td><td style={{ ...td, textAlign: 'right', fontWeight: 700, whiteSpace: 'nowrap' }}>{money(total)}</td></tr>
            )}
          </tbody>
        </table>
      </div>

      {on && (
        <>
          {v.is_new_vendor && (
            <div role="status" style={{ marginTop: 12, padding: '10px 12px', borderRadius: 10, fontSize: 12.5,
              background: missing.length ? '#fffbeb' : '#f0fdf4', border: `1px solid ${missing.length ? 'rgba(217,119,6,0.35)' : 'rgba(22,163,74,0.3)'}`, color: missing.length ? '#92400e' : '#166534' }}>
              {missing.length
                ? <><b>{v.vendor_name} is a new vendor</b> — sharing its papers is optional. Not shared yet: {missing.join(' and ')}. You can tick them below or upload them here (they are saved to the vendor master).</>
                : <><b>{v.vendor_name} is a new vendor</b> — its GST certificate and bank proof are ticked.</>}
            </div>
          )}

          <p style={{ ...sheetLabel, margin: '14px 0 6px' }}>Documents to share with Accounts</p>
          {docs.length === 0
            ? <p style={{ ...sheetHint, margin: 0 }}>No document is in the vendor master for {v.vendor_name} yet. Upload one below.</p>
            : (
              <div style={{ display: 'flex', flexDirection: 'column', gap: 6 }}>
                {docs.map((d) => (
                  <div key={d.id} style={{ display: 'flex', alignItems: 'center', gap: 10, padding: '7px 10px', borderRadius: 10, border: `1px solid ${SHEET.LINE}` }}>
                    <input type="checkbox" checked={ticks.includes(d.id)} onChange={() => onTick(d.id)} disabled={busy} aria-label={`Share ${d.file_name}`} />
                    <span style={{ flex: 1, minWidth: 0, fontSize: 13, color: SHEET.INK, overflowWrap: 'anywhere' }}>
                      {d.file_name}
                      <span style={{ display: 'block', fontSize: 11.5, color: SHEET.MUTED }}>{d.doc_type_label || typeLabel(d.doc_type)}{d.file_size ? ` · ${fmtSize(d.file_size)}` : ''}</span>
                    </span>
                    <button type="button" onClick={() => view(d.id)} style={{ background: 'none', border: 'none', padding: 0, cursor: 'pointer', color: SHEET.BLUE, fontSize: 12.5, fontWeight: 600 }}>View</button>
                  </div>
                ))}
              </div>
            )}
          {viewError && <p role="alert" style={{ ...sheetHint, color: '#b91c1c' }}>{viewError}</p>}

          {v.vendor_id != null && (
            <div style={{ marginTop: 12, padding: 12, borderRadius: 10, background: SHEET.SOFT, border: `1px solid ${SHEET.LINE}` }}>
              <p style={{ fontSize: 12.5, fontWeight: 700, color: SHEET.INK, margin: '0 0 8px' }}>Upload a new document</p>
              <div style={{ display: 'grid', gridTemplateColumns: 'minmax(180px, 240px) 1fr', gap: 12, alignItems: 'start' }}>
                <div>
                  <label style={sheetLabel}>Document type</label>
                  <SearchableSelect value={docType} onChange={setDocType} options={VENDOR_DOC_TYPE_OPTIONS} placeholder="Pick the type…" ariaLabel="Document type" disabled={upBusy || busy} />
                </div>
                <div>
                  <FileDropZone files={files} onChange={setFiles} max={1} accept=".pdf,.jpg,.jpeg,.png,.docx,.xlsx" hint="PDF, photo, Word or Excel · up to 10 MB" />
                </div>
              </div>
              <div style={{ display: 'flex', justifyContent: 'flex-end', marginTop: 10 }}>
                <button type="button" onClick={upload} disabled={upBusy || busy} style={sheetBtn('secondary', SHEET.INK, upBusy || busy)}>
                  <SheetIcon name="upload" size={15} />{upBusy ? 'Uploading…' : 'Upload to vendor master & tick'}
                </button>
              </div>
              {upError && <p role="alert" style={{ ...sheetHint, color: '#b91c1c' }}>{upError}</p>}
            </div>
          )}

          <label htmlFor={`due-days-${v.vendor_quotation_id}`} style={{ ...sheetLabel, marginTop: 14 }}>Delivery (days after PO) <Req /></label>
          <input id={`due-days-${v.vendor_quotation_id}`} type="text" inputMode="numeric" value={due} disabled={busy} placeholder="e.g. 15"
            onChange={(e) => onDue(e.target.value.replace(/[^0-9]/g, '').slice(0, 3))} style={{ ...sheetInput, maxWidth: 160 }}
            aria-describedby={`due-days-hint-${v.vendor_quotation_id}`} />
          <p id={`due-days-hint-${v.vendor_quotation_id}`} style={{ ...sheetHint, ...(due && Number(due) > 730 ? { color: '#b91c1c' } : {}) }}>
            {due && Number(due) > 730 ? 'At most 730 days.'
              : `How many days after the PO ${v.vendor_name} agreed to deliver. The PO's expected delivery = PO date + these days.`}
          </p>

          <label style={{ ...sheetLabel, marginTop: 14 }}>Note for {v.vendor_name} (optional)</label>
          <input value={note} onChange={(e) => onNote(e.target.value)} maxLength={1000} disabled={busy} style={sheetInput} placeholder="e.g. Advance payment agreed" />
        </>
      )}
    </div>
  )
}
