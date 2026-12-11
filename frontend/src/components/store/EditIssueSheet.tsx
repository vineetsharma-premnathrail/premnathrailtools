'use client'

import { useEffect, useMemo, useState } from 'react'
import { storeApi } from '@/lib/api'
import { StoreItem, StoreMaterialIssue, StoreStockBalance } from '@/types'
import { CONTROL } from '@/lib/theme'
import { FormSheet, SheetSection, SheetIcon, SheetError, Optional, Req, SHEET, sheetBtn, sheetInput, sheetLabel, sheetHint } from '@/components/shared/FormSheet'
import SearchableSelect from '@/components/erp/SearchableSelect'
import BatchPicker from '@/components/store/BatchPicker'
import BinSerialPicker from '@/components/store/BinSerialPicker'
import { itemOptionDetail } from '@/lib/itemOptions'
import { extractErrorMessages } from '@/lib/validation'
import { RowCount } from '@/components/shared/ui'

type Line = { itemId: string; quantity: string; batchNumber: string; binId: string; remarks: string; dcName: string }
const emptyLine = (): Line => ({ itemId: '', quantity: '', batchNumber: '', binId: '', remarks: '', dcName: '' })

/** Edit a posted Material Issue (owner, 2026-12-10). Saving puts the old lines' stock back and issues
 *  the new lines again under the same number and date; store and issue type stay as they are. */
export default function EditIssueSheet({ issue, onClose, onSaved }: {
  issue: StoreMaterialIssue; onClose: () => void; onSaved: (i: StoreMaterialIssue) => void
}) {
  const [lines, setLines] = useState<Line[]>(() => issue.items.map((l) => ({
    itemId: String(l.item_id), quantity: String(l.quantity), batchNumber: l.batch_number || '', binId: l.bin_id ? String(l.bin_id) : '',
    remarks: l.remarks || '', dcName: l.dc_name || '',
  })))
  const [departmentId, setDepartmentId] = useState(issue.department_id ? String(issue.department_id) : '')
  const [workOrder, setWorkOrder] = useState(issue.project_or_work_order || '')
  const [projectText, setProjectText] = useState(issue.project_text || '')
  const [assetText, setAssetText] = useState(issue.asset_text || '')
  const [remarks, setRemarks] = useState(issue.remarks || '')
  const [reason, setReason] = useState('')
  const [items, setItems] = useState<StoreItem[]>([])
  const [available, setAvailable] = useState<Map<number, number>>(new Map())
  const [departments, setDepartments] = useState<{ id: number; label: string }[]>([])
  const [busy, setBusy] = useState(false)
  const [errors, setErrors] = useState<string[]>([])

  useEffect(() => {
    storeApi.listItems().then(setItems).catch(() => setItems([]))
    storeApi.issueLookups('departments').then(setDepartments).catch(() => setDepartments([]))
    storeApi.listStockBalances({ location_id: issue.location_id }).then((rows: StoreStockBalance[]) => {
      // What this issue took out comes back on save, so it counts as available here.
      const m = new Map(rows.map((b) => [b.item_id, Number(b.available_qty || 0)]))
      for (const l of issue.items) m.set(l.item_id, (m.get(l.item_id) || 0) + Number(l.quantity))
      setAvailable(m)
    }).catch(() => setAvailable(new Map()))
  }, [issue])

  const itemById = useMemo(() => new Map(items.map((i) => [i.id, i])), [items])
  const options = useMemo(() => items
    .filter((i) => (available.get(i.id) || 0) > 0 && !i.serial_controlled)
    .map((i) => ({ value: String(i.id), label: `${i.item_code} — ${i.item_name}`, description: itemOptionDetail(i) })), [items, available])

  const t = issue.issue_type || ''
  const showProject = ['production', 'project'].includes(t) || !!issue.project_text
  const showAsset = t === 'maintenance' || !!issue.asset_text
  const showWorkOrder = ['maintenance', 'rework'].includes(t) || !!issue.project_or_work_order
  const update = (idx: number, patch: Partial<Line>) => setLines((p) => p.map((l, i) => (i === idx ? { ...l, ...patch } : l)))

  const save = async () => {
    const errs: string[] = []
    const filled = lines.filter((l) => l.itemId || l.quantity)
    if (!filled.length) errs.push('Keep at least one item line. To take everything back, use Returns instead.')
    filled.forEach((l, i) => {
      if (!l.itemId) errs.push(`Line ${i + 1}: pick the item.`)
      if (!(Number(l.quantity) > 0)) errs.push(`Line ${i + 1}: enter a quantity greater than zero.`)
    })
    const need = new Map<number, number>()
    filled.forEach((l) => need.set(Number(l.itemId), (need.get(Number(l.itemId)) || 0) + Number(l.quantity || 0)))
    need.forEach((q, id) => {
      const av = available.get(id) || 0
      if (q > av + 1e-9) errs.push(`${itemById.get(id)?.item_name || `Item ${id}`}: ${q} asked, only ${av} available in ${issue.location_name || 'the store'}.`)
    })
    if (!reason.trim()) errs.push('Say why the issue is being changed (Reason for the change).')
    setErrors(errs)
    if (errs.length) return
    setBusy(true)
    try {
      const saved = await storeApi.updateMaterialIssue(issue.id, {
        department_id: departmentId ? Number(departmentId) : null,
        project_or_work_order: workOrder.trim() || null, project_text: projectText.trim() || null, asset_text: assetText.trim() || null,
        remarks: remarks.trim() || null, reason: reason.trim(), requested_by_id: issue.requested_by_id ?? null,
        items: filled.map((l) => ({
          item_id: Number(l.itemId), quantity: Number(l.quantity), batch_number: l.batchNumber || null,
          bin_id: l.binId ? Number(l.binId) : null, remarks: l.remarks.trim() || null, dc_name: l.dcName.trim() || null,
        })),
      })
      onSaved(saved)
    } catch (err) {
      setErrors(extractErrorMessages(err, 'The issue could not be saved — nothing was changed. Check the lines and try again.'))
    } finally {
      setBusy(false)
    }
  }

  const inputStyle: React.CSSProperties = sheetInput
  return (
    <FormSheet icon="edit" title={`Edit ${issue.issue_number}`} tour="issue-edit-sheet" busy={busy} onClose={onClose} onSubmit={save}
      subtitle={`${issue.issue_type_label || 'Material'} issue from ${issue.location_name || 'the store'}. Saving puts the old quantities back into stock and issues the new ones under the same number.`}
      footer={<>
        <button type="button" onClick={onClose} disabled={busy} style={sheetBtn('secondary', SHEET.INK, busy)}>Cancel</button>
        <button type="submit" disabled={busy} style={sheetBtn('primary', undefined, busy)}><SheetIcon name="check" size={16} /> {busy ? 'Saving…' : 'Save changes'}</button>
      </>}>
      <div style={{ padding: '20px 24px' }}>
        <SheetError error={errors} />
        <SheetSection icon="box" title="Issued to">
          <div style={{ display: 'flex', flexWrap: 'wrap', gap: 14 }}>
            <div style={{ flex: '0 1 280px', minWidth: 200 }}>
              <label style={sheetLabel}>Department {t === 'general' ? <Req /> : <Optional />}</label>
              <SearchableSelect value={departmentId} onChange={setDepartmentId} placeholder="Search department…" ariaLabel="Department"
                options={departments.map((d) => ({ value: String(d.id), label: d.label }))} />
            </div>
            {showProject && (
              <div style={{ flex: '0 1 240px', minWidth: 180 }}>
                <label style={sheetLabel} htmlFor="edit-issue-project">Project {t === 'project' ? <Req /> : <Optional />}</label>
                <input id="edit-issue-project" style={inputStyle} value={projectText} maxLength={150} placeholder="e.g. PEW-17A" onChange={(e) => setProjectText(e.target.value)} />
              </div>
            )}
            {showWorkOrder && (
              <div style={{ flex: '0 1 240px', minWidth: 180 }}>
                <label style={sheetLabel} htmlFor="edit-issue-wo">Work order no. <Optional /></label>
                <input id="edit-issue-wo" style={inputStyle} value={workOrder} maxLength={150} onChange={(e) => setWorkOrder(e.target.value)} />
              </div>
            )}
            {showAsset && (
              <div style={{ flex: '0 1 240px', minWidth: 180 }}>
                <label style={sheetLabel} htmlFor="edit-issue-asset">Machine / asset <Optional /></label>
                <input id="edit-issue-asset" style={inputStyle} value={assetText} maxLength={150} onChange={(e) => setAssetText(e.target.value)} />
              </div>
            )}
          </div>
          <p style={sheetHint}>Store, issue type and date can&apos;t be changed. For a different store or type, return this material and make a new issue.</p>
        </SheetSection>

        <SheetSection icon="list" title="Items" extra={
          <button type="button" onClick={() => setLines((p) => [...p, emptyLine()])} style={sheetBtn('secondary', SHEET.INK)}><SheetIcon name="plus" size={15} /> Add line</button>}>
          <div style={{ overflowX: 'auto' }}>
            <table data-table-fit="off" style={{ width: '100%', borderCollapse: 'collapse', minWidth: 760 }}>
              <thead>
                <tr>{['#', 'Item', 'Quantity', 'Available', 'Batch / bin', 'Remarks', ''].map((h) => (
                  <th key={h} style={{ textAlign: 'left', padding: '6px', fontSize: 11, fontWeight: 600, textTransform: 'uppercase', letterSpacing: '.04em', color: SHEET.MUTED }}>{h}{h === '#' && <RowCount count={lines.length} title={`${lines.length} item line${lines.length === 1 ? '' : 's'}`} />}</th>
                ))}</tr>
              </thead>
              <tbody>
                {lines.map((l, idx) => {
                  const item = itemById.get(Number(l.itemId))
                  const av = available.get(Number(l.itemId)) || 0
                  const opts = l.itemId && !options.some((o) => o.value === l.itemId) && item
                    ? [{ value: l.itemId, label: `${item.item_code} — ${item.item_name}`, description: itemOptionDetail(item) }, ...options] : options
                  return (
                    <tr key={idx} style={{ borderTop: '1px solid rgba(0,0,0,0.05)' }}>
                      <td style={{ padding: 6, fontSize: 12, color: SHEET.MUTED, width: 28 }}>{idx + 1}</td>
                      <td style={{ padding: 6, minWidth: 240 }}>
                        <SearchableSelect value={l.itemId} onChange={(v) => update(idx, { itemId: v, batchNumber: '', binId: '' })}
                          ariaLabel={`Item, line ${idx + 1}`} placeholder="Search items in stock…" options={opts} />
                      </td>
                      <td style={{ padding: 6, width: 110 }}>
                        <input type="number" min="0" style={inputStyle} aria-label={`Quantity, line ${idx + 1}`} value={l.quantity}
                          placeholder={item?.uom || ''} onChange={(e) => update(idx, { quantity: e.target.value })} />
                      </td>
                      <td style={{ padding: 6, width: 120, fontSize: 12.5, color: Number(l.quantity) > av ? '#b91c1c' : '#15803d', fontWeight: 600 }}>
                        {l.itemId ? `${av.toLocaleString('en-IN')} ${item?.uom || ''}` : '—'}
                      </td>
                      <td style={{ padding: 6, width: 150 }}>
                        {item?.batch_controlled && (
                          <BatchPicker itemId={item.id} locationId={issue.location_id} quantity={Number(l.quantity || 0)}
                            value={l.batchNumber} onChange={(v) => update(idx, { batchNumber: v })} />
                        )}
                        {item && (
                          <BinSerialPicker locationId={issue.location_id} itemId={item.id} serialised={false} quantity={Number(l.quantity || 0)}
                            binId={l.binId} serials={[]} onChange={(patch) => update(idx, { binId: patch.binId ?? l.binId })} />
                        )}
                      </td>
                      <td style={{ padding: 6, minWidth: 140 }}>
                        <input style={inputStyle} aria-label={`Remarks, line ${idx + 1}`} value={l.remarks} onChange={(e) => update(idx, { remarks: e.target.value })} />
                      </td>
                      <td style={{ padding: 6, width: 44 }}>
                        <button type="button" title="Remove this line" aria-label={`Remove line ${idx + 1}`} onClick={() => setLines((p) => p.filter((_, i) => i !== idx))}
                          style={{ ...sheetBtn('secondary', SHEET.INK), padding: 0, width: CONTROL.height, height: CONTROL.height, justifyContent: 'center' }}><SheetIcon name="trash" size={15} /></button>
                      </td>
                    </tr>
                  )
                })}
              </tbody>
            </table>
          </div>
        </SheetSection>

        <SheetSection icon="chat" title="Remarks & reason">
          <label style={sheetLabel} htmlFor="edit-issue-remarks">Remarks <Optional /></label>
          <textarea id="edit-issue-remarks" style={{ ...inputStyle, minHeight: 60, resize: 'vertical' }} value={remarks} onChange={(e) => setRemarks(e.target.value)} />
          <label style={{ ...sheetLabel, marginTop: 14 }} htmlFor="edit-issue-reason">Reason for the change <Req /></label>
          <input id="edit-issue-reason" style={inputStyle} value={reason} maxLength={500} placeholder="e.g. Wrong quantity typed — 3 sheets went, not 1" onChange={(e) => setReason(e.target.value)} />
          <p style={sheetHint}>Kept in the issue&apos;s history with the old and new items.</p>
        </SheetSection>
      </div>
    </FormSheet>
  )
}
