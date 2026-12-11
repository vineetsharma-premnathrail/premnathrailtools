'use client'

// Item Master > Change unit (owner, 2026-12-10): when only the NAME of an item's unit is wrong (NOS that should read PCS, same
// quantity), the new name goes on the item and on every PR / PO / GRN / quality / BOM line of it. A real change of measure
// (KG to TON) is not a rename: the quantities would be wrong, so a new item is made for it.
import { useEffect, useState } from 'react'
import UomSelect from '@/components/erp/UomSelect'
import { storeApi } from '@/lib/api'
import { extractErrorMessages } from '@/lib/validation'
import { StoreItem } from '@/types'
import { FormSheet, SheetIcon, SheetError, Req, SHEET, sheetBtn, sheetInput, sheetLabel, sheetHint } from '@/components/shared/FormSheet'

const MIN_REASON = 5

export default function RenameUnitDialog({ item, uoms, onUomsChange, onClose, onDone }: {
  item: StoreItem; uoms: { value: string; label: string }[]; onUomsChange: (o: { value: string; label: string }[]) => void
  onClose: () => void; onDone: (item: StoreItem) => void
}) {
  const [newUom, setNewUom] = useState('')
  const [reason, setReason] = useState('')
  const [usage, setUsage] = useState<{ has_stock_history: boolean; lines: { label: string; count: number }[] } | null>(null)
  const [usageError, setUsageError] = useState('')
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState<string | string[]>('')

  useEffect(() => {
    let live = true
    storeApi.itemUnitUsage(item.id)
      .then((u) => { if (live) setUsage(u) })
      .catch((err) => { if (live) setUsageError(extractErrorMessages(err, 'Could not count the documents that use this unit.').join(' ')) })
    return () => { live = false }
  }, [item.id])

  const close = () => { if (!busy) onClose() }
  const save = async () => {
    const problems: string[] = []
    if (!newUom) problems.push('Pick the new unit.')
    else if (newUom === (item.uom || '')) problems.push(`The item is already in ${newUom} — pick a different unit.`)
    if (reason.trim().length < MIN_REASON) problems.push(`Write why the unit is being renamed (at least ${MIN_REASON} characters).`)
    if (problems.length) { setError(problems); return }
    setBusy(true); setError('')
    try {
      onDone(await storeApi.renameItemUnit(item.id, newUom, reason.trim()))
    } catch (err) {
      setError(extractErrorMessages(err, 'Could not rename the unit. Check the new unit and the reason, then try again.'))
      setBusy(false)
    }
  }

  const total = usage?.lines.reduce((s, l) => s + l.count, 0) ?? 0
  return (
    <FormSheet width={520} icon="edit" title={`Change unit - ${item.item_code}`} tour="item-rename-unit-sheet" onSubmit={save}
      subtitle={`Now ${item.uom || 'no unit'}. Same quantity, new name — on the item and every document of it.`}
      onClose={close} busy={busy}
      footer={<>
        <button type="button" onClick={close} disabled={busy} style={sheetBtn('secondary', SHEET.INK, busy)}>Cancel</button>
        <button type="submit" disabled={busy} data-tour="item-rename-unit-submit" style={sheetBtn('primary', SHEET.BLUE, busy)}>
          <SheetIcon name="check" size={16} />{busy ? 'Changing…' : 'Change unit'}
        </button>
      </>}>
      <div style={{ padding: '20px 24px' }}>
        <SheetError error={error} />
        <label style={sheetLabel}>New unit <Req /></label>
        <UomSelect value={newUom} onChange={setNewUom} options={uoms} onOptionsChange={onUomsChange} manage={false} />
        <div style={{ marginTop: 12 }}>
          <label htmlFor="item-rename-unit-reason" style={sheetLabel}>Reason <Req /></label>
          <textarea id="item-rename-unit-reason" value={reason} onChange={(e) => setReason(e.target.value)} maxLength={1000} rows={3} disabled={busy}
            placeholder="e.g. Store and vendors count this item in pieces" style={{ ...sheetInput, height: 'auto', minHeight: 72, resize: 'vertical', paddingTop: 8 }} />
        </div>
        <div role="status" style={{ marginTop: 12, padding: '10px 12px', borderRadius: 10, background: '#f8fafc', border: '1px solid #e2e8f0', fontSize: 13, color: '#334155' }}>
          {usageError ? usageError
            : !usage ? 'Counting the documents that use this unit…'
            : total === 0 ? 'No document uses this item yet — only the Item Master changes.'
            : <>Also changes: {usage.lines.map((l) => `${l.count} ${l.label}${l.count === 1 ? '' : 's'}`).join(', ')}.</>}
        </div>
        <p style={sheetHint}>
          Only for a wrong name of the same measure: 10 NOS stays 10 PCS. Stock and quantities do not change. Vendor bills, sales
          invoices and customer orders keep the unit they were issued in, and a line kept in another unit is left alone. If the
          measure itself is different (KG to TON), create a new item instead. The change and your reason go on the item&apos;s history.
        </p>
      </div>
    </FormSheet>
  )
}
