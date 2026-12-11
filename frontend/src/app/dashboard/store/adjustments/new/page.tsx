'use client'

import { useEffect, useMemo, useState } from 'react'
import { useRouter, useSearchParams } from 'next/navigation'
import { useRequireApp } from '@/hooks/useAuth'
import { useAssigneeFilter } from '@/hooks/useAssigneeFilter'
import { storeApi } from '@/lib/api'
import { StoreItem, StoreLocation, StoreStockBalance, DirectoryUser } from '@/types'
import { useFormDraft } from '@/lib/formDraft'
import DraftBanner from '@/components/shared/DraftBanner'
import { FormPage, SheetSection, SheetIcon, Optional, Req, SHEET, sheetBtn, sheetInput, sheetLabel } from '@/components/shared/FormSheet'
import SearchableSelect from '@/components/erp/SearchableSelect'
import StoreNav from '@/components/store/StoreNav'
import { recordPath, useRecordId } from '@/lib/recordRef'
import { storeRecordActionsApi } from '@/lib/storeRecordActionsApi'
import MessageDialog from '@/components/erp/MessageDialog'
import { extractErrorMessages } from '@/lib/validation'
import Select from '@/components/shared/Select'
import { CONTROL } from '@/lib/theme'
import { RowCount } from '@/components/shared/ui'
import { useVisibility } from '@/lib/visibility'
import { VisColumns } from '@/components/quality/VisColumns'
import { VisSection, VisTd, VisTh } from '@/lib/visibilityComponents'
import StorePlantNote from '@/components/store/StorePlantNote'
import { listAdjustmentApprovers } from '@/components/store/adjustmentApprovers'

// type / category only narrow the item list (Item Master values); they are not saved on the line.
interface Line { type?: string; category?: string; itemId: string; actualQuantity: string; remarks: string }

const itemTypeLabel = (t: string) => { const s = t.replace(/_/g, ' '); return s.charAt(0).toUpperCase() + s.slice(1) }

const lineTh: React.CSSProperties = { ...sheetLabel, display: 'table-cell', textAlign: 'left', verticalAlign: 'bottom', padding: '0 6px 6px 0', whiteSpace: 'nowrap' }
const lineTd: React.CSSProperties = { padding: '6px 6px 6px 0', verticalAlign: 'top' }

export default function NewStockAdjustmentPage() {
  const { isAuthorized, isLoading, user } = useRequireApp('store')
  const router = useRouter()
  // ?edit=<ref>: correct an adjustment waiting for approval (or returned for changes) and send it again.
  const editRef = useSearchParams().get('edit')
  const { id: editId, error: editLinkError } = useRecordId(editRef)
  const [editNumber, setEditNumber] = useState('')
  // The role's assign-to rule for the approver (Role & Permissions › Store › Adjustments).
  const allowApprover = useAssigneeFilter('store:adjustments.approver')
  // Role visibility (Store › Adjustments › Visibility): Remarks may be hidden; hiding Existing Qty makes it a blind count.
  const vis = useVisibility('store:adjustments')
  const showExisting = vis.preview || vis.showColumn('form_items', 'existing_qty')

  const [items, setItems] = useState<StoreItem[]>([])
  const [locations, setLocations] = useState<StoreLocation[]>([])
  const [locsLoaded, setLocsLoaded] = useState(false)
  const [directory, setDirectory] = useState<DirectoryUser[]>([])
  const [approversLoaded, setApproversLoaded] = useState(false)
  const [balances, setBalances] = useState<StoreStockBalance[]>([])

  const [locationId, setLocationId] = useState('')
  const [approvedById, setApprovedById] = useState('')
  const [reason, setReason] = useState('')
  const [remarks, setRemarks] = useState('')
  const [lines, setLines] = useState<Line[]>([{ itemId: '', actualQuantity: '', remarks: '' }])

  // Role editor preview: nothing is saved, no draft, module nav / Back left out.
  const draft = useFormDraft(vis.preview || editRef ? null : 'store-adjustment-new', { locationId, approvedById, reason, remarks, lines }, (d) => {
    setLocationId(d.locationId ?? ''); setApprovedById(d.approvedById ?? ''); setReason(d.reason ?? ''); setRemarks(d.remarks ?? '')
    setLines(d.lines?.length ? d.lines : [{ itemId: '', actualQuantity: '', remarks: '' }])
  })

  const [busy, setBusy] = useState(false)
  const [errors, setErrors] = useState<string[]>([])
  const [loadErrors, setLoadErrors] = useState<string[]>([])

  // Load failures go to the error dialog with the server's reason, so an
  // empty dropdown never hides why (e.g. a Store data-access 403).
  const loadFailed = (what: string) => (err: unknown) =>
    setLoadErrors((prev) => [...prev, ...extractErrorMessages(err, 'The server did not respond — check your connection and reload the page.').map((m) => `Couldn't load ${what}: ${m}`)])

  useEffect(() => {
    if (!isAuthorized) return
    storeApi.listItems().then(setItems).catch(loadFailed('items'))
    storeApi.listLocations().then((l) => { setLocations(l); setLocsLoaded(true) }).catch(loadFailed('stores'))
    listAdjustmentApprovers().then((d) => { setDirectory(d); setApproversLoaded(true) }).catch(loadFailed('the approver list'))
  }, [isAuthorized])

  useEffect(() => {
    if (!isAuthorized || !editId) return
    storeApi.getStockAdjustment(editId).then((a) => {
      setEditNumber(a.adjustment_number)
      setLocationId(String(a.location_id)); setApprovedById(a.approved_by_id ? String(a.approved_by_id) : '')
      setReason(a.reason || ''); setRemarks(a.remarks || '')
      setLines(a.items.map((l: { item_id: number; actual_quantity: number; remarks?: string | null }) => ({ itemId: String(l.item_id), actualQuantity: String(l.actual_quantity), remarks: l.remarks || '' })))
    }).catch(loadFailed('the adjustment to edit'))
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [isAuthorized, editId])
  useEffect(() => { if (editLinkError) setLoadErrors((prev) => [...prev, editLinkError]) }, [editLinkError])

  useEffect(() => {
    if (!locationId) {
      setBalances([])
      return
    }
    storeApi.listStockBalances({ location_id: Number(locationId) }).then(setBalances).catch(loadFailed('stock balances for this store'))
  }, [locationId])

  const existingQtyFor = (itemId: string) => {
    if (!itemId) return null
    const bal = balances.find((b) => String(b.item_id) === itemId)
    return bal ? bal.on_hand_qty : 0
  }

  const itemById = useMemo(() => new Map(items.map((i) => [String(i.id), i])), [items])
  const typeOptions = useMemo(() => Array.from(new Set(items.map((i) => i.item_type || '').filter(Boolean))).sort(), [items])
  const categoriesForType = (type: string) => Array.from(new Set(items.filter((i) => !type || i.item_type === type).map((i) => i.category || '').filter(Boolean))).sort()
  // Technical details the Item Master holds, shown read-only so the counter checks it is the right part.
  const technicalFor = (it?: StoreItem) => it ? ([
    ['Specification', it.specification], ['Material grade', it.material_grade], ['Make', it.make], ['Model', it.model],
    ['Part no.', it.part_number], ['Mfr part no.', it.manufacturer_part_number], ['UOM', it.uom], ['Description', it.description],
  ] as [string, string | null | undefined][]).filter(([, v]) => v && String(v).trim()) : []

  const updateLine = (idx: number, patch: Partial<Line>) => setLines((prev) => prev.map((l, i) => (i === idx ? { ...l, ...patch } : l)))
  const addLine = () => setLines((prev) => [...prev, { itemId: '', actualQuantity: '', remarks: '' }])
  const removeLine = (idx: number) => setLines((prev) => prev.filter((_, i) => i !== idx))

  const save = async () => {
    const problems: string[] = []
    if (!locationId) problems.push('Store is required.')
    if (!approvedById) problems.push('Approver is required — pick who must approve this adjustment before it changes stock.')
    const validLines = lines.filter((l) => l.itemId && l.actualQuantity !== '')
    if (!validLines.length) problems.push('At least one item is required.')
    for (const l of validLines) {
      if (Number(l.actualQuantity) < 0) problems.push('Actual quantity cannot be negative.')
    }
    if (problems.length) {
      setErrors(problems)
      return
    }
    setBusy(true)
    setErrors([])
    try {
      const body = {
        location_id: Number(locationId),
        approved_by_id: Number(approvedById),
        reason: reason.trim() || undefined,
        remarks: remarks.trim() || undefined,
        items: validLines.map((l) => ({
          item_id: Number(l.itemId),
          actual_quantity: Number(l.actualQuantity),
          remarks: l.remarks.trim() || undefined,
        })),
      }
      const adjustment = editId ? await storeRecordActionsApi.updateStockAdjustment(editId, body) : await storeApi.createStockAdjustment(body)
      draft.clear()
      router.push(recordPath('/dashboard/store/adjustments', adjustment))
    } catch (err) {
      setErrors(extractErrorMessages(err, 'Failed to create stock adjustment.'))
    } finally {
      setBusy(false)
    }
  }

  if (isLoading || !isAuthorized) return null

  return (
    <FormPage nav={vis.preview ? undefined : <StoreNav />} icon="edit" title={editId ? `Edit Stock Adjustment ${editNumber}` : 'New Stock Adjustment'} subtitle={editId ? 'Correct it and send it for approval again — the difference is taken again against today\'s book stock.' : 'Correct the book quantity to what is physically there — an approver signs it off before stock changes.'}
      onBack={vis.preview ? undefined : () => router.push('/dashboard/store/adjustments')} backTour="adjustment-back-btn"
      footer={<>
        <button data-tour="adjustment-cancel-btn" type="button" disabled={busy || vis.preview} onClick={() => router.push('/dashboard/store/adjustments')} style={sheetBtn('secondary', SHEET.INK, busy)}>Cancel</button>
        <button data-tour="adjustment-save-btn" type="button" disabled={busy || vis.preview} onClick={save} style={sheetBtn('primary', SHEET.BLUE, busy)}><SheetIcon name="send" size={16} />{busy ? 'Saving…' : editId ? 'Save & Send Again' : 'Send for Approval'}</button>
      </>}>
      <DraftBanner draft={draft} />
      <MessageDialog open={errors.length > 0} variant="error" title="Cannot Save Stock Adjustment" message={errors} onClose={() => setErrors([])} />
      <MessageDialog open={loadErrors.length > 0} variant="error" title="Couldn't Load Form Data" message={loadErrors} onClose={() => setLoadErrors([])} />

      <VisColumns vis={vis} rightKeys={['remarks']}
        left={
          <VisSection vis={vis} k="adjustment_details"><SheetSection icon="list" title="Adjustment Details">
            <div style={{ display: 'flex', flexWrap: 'wrap', gap: 12 }}>
              <div style={{ flex: '1 1 200px' }}>
                <label style={sheetLabel}>Store <Req /></label>
                <Select data-tour="adjustment-location" style={sheetInput} value={locationId} onChange={(e) => { setLocationId(e.target.value); setLines([{ itemId: '', actualQuantity: '', remarks: '' }]) }}>
                  <option value="">— Select —</option>
                  {locations.map((l) => <option key={l.id} value={l.id}>{l.name}</option>)}
                </Select>
                <StorePlantNote count={locations.length} loading={!locsLoaded} />
              </div>
              <div style={{ flex: '1 1 240px' }}>
                <label style={sheetLabel}>Approver <Req /></label>
                <div data-tour="adjustment-approver">
                  {/* You can't approve your own adjustment (the backend refuses it
                      too), so you're left out of the list. */}
                  <SearchableSelect
                    value={approvedById}
                    onChange={setApprovedById}
                    options={directory.filter((u) => u.id !== user?.id && allowApprover(u.id)).map((u) => ({ value: String(u.id), label: `${u.name} — ${u.email}` }))}
                    placeholder="Search name or email…"
                  />
                </div>
                {approversLoaded && directory.length === 0 && (
                  <p style={{ fontSize: 11.5, color: '#b45309', margin: '4px 0 0' }}>
                    Nobody else holds Store › Adjustments › Approve yet — ask an admin to tick it on a role in Organization › Role &amp; Permissions.
                  </p>
                )}
              </div>
            </div>
            <label style={{ ...sheetLabel, marginTop: 14 }}>Reason <Optional /></label>
            <input data-tour="adjustment-reason" style={sheetInput} value={reason} onChange={(e) => setReason(e.target.value)} />
          </SheetSection></VisSection>
        }
        right={
          <VisSection vis={vis} k="remarks"><SheetSection icon="chat" title="Remarks" extra={<Optional />}>
            <textarea data-tour="adjustment-remarks" style={{ ...sheetInput, minHeight: 90, resize: 'vertical' }} value={remarks} onChange={(e) => setRemarks(e.target.value)} />
          </SheetSection></VisSection>
        }
      />

      <VisSection vis={vis} k="items" frame={{ padding: '20px 24px', borderTop: `1px solid ${SHEET.LINE}` }}>
        <SheetSection icon="box" title="Items">
          {!locationId && <p style={{ fontSize: 12.5, color: SHEET.MUTED, margin: '0 0 10px' }}>{showExisting ? 'Select a store first to see current system quantities.' : 'Select a store first, then enter the counted quantities.'}</p>}
          {/* One row per counted line; Existing Qty + the difference are one hideable column (hidden = a blind count). */}
          <div style={{ overflowX: 'auto' }}>
            <table style={{ width: '100%', borderCollapse: 'collapse', minWidth: 1100 }}>
              <thead>
                <tr>
                  <th style={{ ...lineTh, width: 150 }}>Type</th>
                  <th style={{ ...lineTh, width: 160 }}>Category</th>
                  <th style={{ ...lineTh, width: '26%' }}>Item <Req /><RowCount count={lines.length} /></th>
                  <th style={lineTh}>Technical Details</th>
                  <VisTh vis={vis} table="form_items" k="existing_qty" style={{ ...lineTh, width: 120 }}>Existing Qty</VisTh>
                  <th style={{ ...lineTh, width: 120 }}>Actual Qty <Req /></th>
                  <VisTh vis={vis} table="form_items" k="existing_qty" style={{ ...lineTh, width: 90 }}>Difference</VisTh>
                  <th style={{ ...lineTh, width: 44 }} aria-label="Remove" />
                </tr>
              </thead>
              <tbody>
          {lines.map((line, idx) => {
            const existingQty = existingQtyFor(line.itemId)
            const diff = line.actualQuantity !== '' && existingQty != null ? Number(line.actualQuantity) - existingQty : null
            const picked = line.itemId ? itemById.get(line.itemId) : undefined
            // A line that already holds an item shows that item's type / category.
            const lineType = line.type || picked?.item_type || ''
            const lineCategory = line.category || picked?.category || ''
            const shown = items.filter((i) => String(i.id) === line.itemId
              || ((!lineType || i.item_type === lineType) && (!lineCategory || i.category === lineCategory)))
            const tech = technicalFor(picked)
            return (
              <tr key={idx} style={{ borderTop: '1px solid rgba(0,0,0,0.05)' }}>
                <td style={lineTd}>
                  <SearchableSelect ariaLabel={`Item type, line ${idx + 1}`} value={lineType} disabled={!locationId}
                    onChange={(type) => updateLine(idx, { type, category: '', itemId: '' })}
                    options={typeOptions.map((t) => ({ value: t, label: itemTypeLabel(t) }))} placeholder="All types" />
                </td>
                <td style={lineTd}>
                  <SearchableSelect ariaLabel={`Category, line ${idx + 1}`} value={lineCategory} disabled={!locationId}
                    onChange={(category) => updateLine(idx, { type: lineType, category, itemId: '' })}
                    options={categoriesForType(lineType).map((c) => ({ value: c, label: c }))} placeholder="All categories" />
                </td>
                <td style={lineTd}>
                  <div {...(idx === 0 ? { 'data-tour': 'adjustment-item' } : {})}>
                    <SearchableSelect ariaLabel={`Item, line ${idx + 1}`} value={line.itemId} disabled={!locationId}
                      onChange={(itemId) => { const it = itemById.get(itemId); updateLine(idx, { itemId, type: it?.item_type || lineType, category: it?.category || lineCategory }) }}
                      options={shown.map((i) => ({ value: String(i.id), label: `${i.item_code} — ${i.item_name}` }))} placeholder="Search code or name…" />
                  </div>
                </td>
                <td style={{ ...lineTd, maxWidth: 0 }}>
                  {/* Read-only, same height as the inputs: "UOM: PKT | Description: …"; the full text shows on hover. */}
                  <div {...(idx === 0 ? { 'data-tour': 'adjustment-technical' } : {})}
                    title={tech.map(([k, v]) => `${k}: ${v}`).join(' | ') || undefined}
                    style={{ ...sheetInput, background: SHEET.SOFT, display: 'flex', alignItems: 'center', overflow: 'hidden', whiteSpace: 'nowrap', textOverflow: 'ellipsis' }}>
                    <span style={{ overflow: 'hidden', textOverflow: 'ellipsis' }}>
                      {!picked ? <span style={{ color: SHEET.MUTED }}>—</span>
                        : tech.length ? tech.map(([k, v], i) => (
                          <span key={k}>
                            {i > 0 && <span aria-hidden style={{ color: SHEET.MUTED, margin: '0 8px' }}>|</span>}
                            <span style={{ color: SHEET.MUTED }}>{k}:</span> <span style={{ fontWeight: 600, color: SHEET.INK }}>{v}</span>
                          </span>
                        )) : <span style={{ color: SHEET.MUTED }}>None in Item Master</span>}
                    </span>
                  </div>
                </td>
                <VisTd vis={vis} table="form_items" k="existing_qty" style={lineTd}>
                  <div {...(idx === 0 ? { 'data-tour': 'adjustment-existing-qty' } : {})} style={{ ...sheetInput, background: SHEET.SOFT, color: SHEET.MUTED }}>{existingQty ?? '—'}</div>
                </VisTd>
                <td style={lineTd}>
                  <input {...(idx === 0 ? { 'data-tour': 'adjustment-actual-qty' } : {})} type="number" style={sheetInput} value={line.actualQuantity} onChange={(e) => updateLine(idx, { actualQuantity: e.target.value })} />
                </td>
                <VisTd vis={vis} table="form_items" k="existing_qty" style={{ ...lineTd, fontSize: 13, fontWeight: 700, color: diff == null || diff === 0 ? SHEET.MUTED : diff > 0 ? '#16A34A' : '#b91c1c' }}>
                  {diff == null ? '' : (diff > 0 ? '+' : '') + diff}
                </VisTd>
                <td style={lineTd}>
                  <button type="button" aria-label="Remove line" {...(idx === 0 ? { 'data-tour': 'adjustment-remove-line-btn' } : {})} onClick={() => removeLine(idx)} disabled={lines.length === 1}
                    style={{ ...sheetBtn('secondary', SHEET.INK, lines.length === 1), padding: 0, width: CONTROL.height, height: CONTROL.height, justifyContent: 'center', flex: 'none' }}><SheetIcon name="trash" size={15} /></button>
                </td>
              </tr>
            )
          })}
              </tbody>
            </table>
          </div>
          <button type="button" data-tour="adjustment-add-item-btn" onClick={addLine} disabled={!locationId} style={{ ...sheetBtn('ghost', SHEET.BLUE, !locationId), marginTop: 10 }}><SheetIcon name="plus" size={15} />Add Item</button>
        </SheetSection>
      </VisSection>
    </FormPage>
  )
}
