'use client'

// Purchase tracking Excel (2026-11-26): one row per requisition line x PO - who, which vendor, RFQ stage, PO and
// its approval, sent to store, GRN, balance, short-closed, days in the current stage. The sheet covers the
// requisitions CREATED in the chosen dates (default the last 90 days, at most 366 days, at most 20,000 rows) and
// only the requisitions the person may see. The server's reason is shown if it refuses.

import { useEffect, useState } from 'react'
import { p2pApi, usersApi, vendorsApi } from '@/lib/api'
import { DirectoryUser, ProcurementVendor } from '@/types'
import { FormSheet, SheetSection, SheetIcon, SheetError, Req, SHEET, sheetBtn, sheetLabel, sheetHint } from '@/components/shared/FormSheet'
import SearchableSelect from '@/components/erp/SearchableSelect'
import DateField from '@/components/erp/DateField'
import { extractErrorMessages } from '@/lib/validation'

const iso = (d: Date) => `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, '0')}-${String(d.getDate()).padStart(2, '0')}`
const daysAgo = (n: number) => { const d = new Date(); d.setDate(d.getDate() - n); return iso(d) }
const PR_STATUSES = [
  { value: 'submitted', label: 'Pending Approval' }, { value: 'approved', label: 'Approved' }, { value: 'vendor_quotations', label: 'RFQ / Quotations' },
  { value: 'vendor_selected', label: 'Vendor Selected' }, { value: 'po_drafted', label: 'Draft PO' }, { value: 'po_raised', label: 'PO Raised' },
  { value: 'po_approved', label: 'PO Approved' }, { value: 'partially_received', label: 'Partially Received' }, { value: 'received', label: 'Received' },
  { value: 'closed', label: 'Closed' }, { value: 'rejected', label: 'Rejected' }, { value: 'cancelled', label: 'Cancelled' },
]

/** The file comes back as a blob, so a refusal's JSON body is read as text first to show the server's own reason. */
async function blobError(err: unknown, fallback: string): Promise<string> {
  const data = (err as { response?: { data?: unknown } })?.response?.data
  if (data instanceof Blob) {
    try {
      const j = JSON.parse(await data.text())
      if (typeof j?.detail === 'string') return j.detail
      if (Array.isArray(j?.errors) && j.errors.length) return j.errors.map((e: { message?: string }) => e?.message || '').filter(Boolean).join(' ') || fallback
    } catch { /* not JSON */ }
  }
  return extractErrorMessages(err, fallback).join(' ')
}

export default function PurchaseTrackingExportDialog({ onClose }: { onClose: () => void }) {
  const [from, setFrom] = useState(() => daysAgo(90))
  const [to, setTo] = useState(() => iso(new Date()))
  const [status, setStatus] = useState('')
  const [buyerId, setBuyerId] = useState('')
  const [vendorId, setVendorId] = useState('')
  const [people, setPeople] = useState<DirectoryUser[]>([])
  const [vendors, setVendors] = useState<ProcurementVendor[]>([])
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState<string | string[]>('')

  useEffect(() => {
    usersApi.directory().then((u) => setPeople([...u].sort((a, b) => a.name.localeCompare(b.name)))).catch(() => {})
    vendorsApi.list({}).then((v) => setVendors([...v].sort((a, b) => a.name.localeCompare(b.name)))).catch(() => {})
  }, [])

  const spanDays = from && to ? Math.round((new Date(to).getTime() - new Date(from).getTime()) / 86400000) : 0
  const problem = !from || !to ? 'Pick both the From and To dates.' : from > to ? 'The From date must be on or before the To date.' : spanDays > 366 ? 'The dates cover more than 366 days. Pick a shorter range (or export in two parts).' : ''
  const close = () => { if (!busy) onClose() }

  const download = async () => {
    if (problem) { setError(problem); return }
    setBusy(true); setError('')
    try {
      const blob = await p2pApi.exportPurchaseTracking({
        date_from: from, date_to: to, pr_status: status || undefined, buyer_id: buyerId || undefined, vendor_id: vendorId || undefined,
      })
      const url = URL.createObjectURL(blob)
      const a = document.createElement('a')
      a.href = url
      a.download = `purchase-tracking_${from}_${to}.xlsx`
      a.click()
      URL.revokeObjectURL(url)
      onClose()
    } catch (err) {
      setError(await blobError(err, 'The Excel could not be made. Try a shorter date range or fewer filters; if it keeps failing, ask an admin to check your access to Procurement › M.I.S Report › Purchase tracking.'))
      setBusy(false)
    }
  }

  return (
    <FormSheet width={560} icon="list" title="Purchase tracking Excel" tour="p2p-mis-tracking-sheet"
      subtitle="One row per requisition line and PO, with where each one stands. Only requisitions you may see are included."
      onClose={close} busy={busy} onSubmit={download}
      footer={<>
        <button type="button" onClick={close} disabled={busy} style={sheetBtn('secondary', SHEET.INK, busy)}>Cancel</button>
        <button type="submit" data-tour="p2p-mis-tracking-download" disabled={busy || !!problem} style={sheetBtn('primary', SHEET.BLUE, busy || !!problem)}>
          <SheetIcon name="upload" size={16} />{busy ? 'Making the Excel…' : 'Download Excel'}
        </button>
      </>}>
      <div style={{ padding: '20px 24px' }}>
        <SheetError error={error} />
        <SheetSection icon="calendar" title="Requisitions created between">
          <div style={{ display: 'flex', gap: 12, flexWrap: 'wrap' }}>
            <div style={{ flex: '1 1 180px' }}>
              <label style={sheetLabel}>From <Req /></label>
              <DateField value={from} onChange={setFrom} />
            </div>
            <div style={{ flex: '1 1 180px' }}>
              <label style={sheetLabel}>To <Req /></label>
              <DateField value={to} onChange={setTo} />
            </div>
          </div>
          {problem && <p style={{ ...sheetHint, color: '#b91c1c' }}>{problem}</p>}
          <p style={sheetHint}>At most 366 days and 20,000 rows. Default is the last 90 days.</p>
        </SheetSection>
        <SheetSection icon="search" title="Narrow it down (optional)">
          <label style={sheetLabel}>Requisition status</label>
          <SearchableSelect value={status} onChange={setStatus} ariaLabel="Requisition status" placeholder="All statuses"
            options={[{ value: '', label: 'All statuses' }, ...PR_STATUSES]} />
          <label style={{ ...sheetLabel, marginTop: 12 }}>Purchaser</label>
          <SearchableSelect value={buyerId} onChange={setBuyerId} ariaLabel="Purchaser" placeholder="All purchasers"
            options={[{ value: '', label: 'All purchasers' }, ...people.map((u) => ({ value: String(u.id), label: u.name, description: u.department || undefined }))]} />
          <label style={{ ...sheetLabel, marginTop: 12 }}>Vendor</label>
          <SearchableSelect value={vendorId} onChange={setVendorId} ariaLabel="Vendor" placeholder="All vendors"
            options={[{ value: '', label: 'All vendors' }, ...vendors.map((v) => ({ value: String(v.id), label: v.code ? `${v.name} (${v.code})` : v.name }))]} />
        </SheetSection>
      </div>
    </FormSheet>
  )
}
