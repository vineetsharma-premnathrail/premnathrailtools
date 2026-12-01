'use client'

// Store › Item Master › Find duplicates (2026-11-23). One click lists groups of
// items that are probably the same thing — the same name AND the same technical
// specification ("M6*20" = "M6 x 20"), or the same specification with a spelling
// slip in the name ("TAPER" / "TAPPER WASHER"). Same name with another size is
// never listed. Read-only: each item opens in a new tab so the list stays open
// while the owner marks the extra one inactive.
// Backend: GET /store/items/duplicates (store/services/item_duplicates.py).

import { useEffect, useMemo, useState } from 'react'
import { apiClient } from '@/lib/api'
import { extractErrorMessages } from '@/lib/validation'
import { recordPath } from '@/lib/recordRef'
import { FormSheet, SHEET, sheetBtn } from '@/components/shared/FormSheet'
import { StatChip, Pill, RowCount } from '@/components/shared/ui'

type DupItem = {
  id: number; id_ref?: string; item_code: string; item_name: string; specification: string | null
  category: string | null; subcategory: string | null; uom: string | null; status: string
  legacy_code: string | null; stock_qty: number; movements: number
}
type DupKind = 'same_name_spec' | 'similar_name'
type DupGroup = { kind: DupKind; reason: string; items: DupItem[] }
type DupResult = { groups: DupGroup[]; counts: Record<DupKind, number>; items_checked: number }

const KINDS: { kind: DupKind; label: string; color: string; hint: string }[] = [
  { kind: 'same_name_spec', label: 'Same name + specification', color: '#dc2626', hint: 'Same name and same technical specification once case, spaces and the size sign (*, x, ×) are ignored — keep one item, block the other.' },
  { kind: 'similar_name', label: 'Similar name, same specification', color: '#d97706', hint: 'Same technical specification and a spelling slip in the name (TAPER / TAPPER WASHER, SHORT BEND / BAND). Another number, an extra word or MALE / FEMALE is a different item and is not listed — still check before marking one inactive.' },
]
const STATUS_HEX: Record<string, string> = { active: '#16a34a', inactive: '#78716c', discontinued: '#dc2626' }
const th: React.CSSProperties = { textAlign: 'left', padding: '6px 8px', fontSize: 11, fontWeight: 600, letterSpacing: '.04em', textTransform: 'uppercase', color: SHEET.MUTED, whiteSpace: 'nowrap' }
const td: React.CSSProperties = { padding: '7px 8px', fontSize: 13, color: SHEET.BODY, borderTop: `1px solid ${SHEET.LINE}`, verticalAlign: 'top' }

export default function ItemDuplicatesDialog({ onClose }: { onClose: () => void }) {
  const [data, setData] = useState<DupResult | null>(null)
  const [error, setError] = useState('')
  const [kind, setKind] = useState<DupKind | ''>('')
  const [reload, setReload] = useState(0)

  useEffect(() => {
    let cancelled = false
    setError('')
    apiClient.get<DupResult>('/store/items/duplicates')
      .then(({ data: d }) => { if (!cancelled) setData(d) })
      .catch((err) => { if (!cancelled) setError(extractErrorMessages(err, 'Could not check the Item Master for duplicates — check your connection and try again.').join(' ')) })
    return () => { cancelled = true }
  }, [reload])

  const shown = useMemo(() => (data ? data.groups.filter((g) => !kind || g.kind === kind) : []), [data, kind])
  const meta = (k: DupKind) => KINDS.find((x) => x.kind === k)!

  return (
    <FormSheet icon="list" title="Find duplicate items" busy={false} onClose={onClose} width={1040} tour="items-duplicates"
      subtitle={data ? `${data.items_checked} items checked — ${data.groups.length} possible duplicate group${data.groups.length === 1 ? '' : 's'}` : 'Checking every item…'}>
      <div style={{ padding: '18px 24px 24px' }}>
        {error && (
          <div role="alert" style={{ padding: '10px 12px', borderRadius: 10, background: '#FEF2F2', border: '1px solid #FECACA', color: '#B91C1C', fontSize: 13, marginBottom: 12, display: 'flex', alignItems: 'center', gap: 12, flexWrap: 'wrap' }}>
            <span>{error}</span>
            <button type="button" style={sheetBtn('secondary', SHEET.INK)} onClick={() => setReload((x) => x + 1)}>Try again</button>
          </div>
        )}
        {!data && !error && <p role="status" style={{ fontSize: 13, color: SHEET.MUTED, margin: 0 }}>Checking every item…</p>}
        {data && (
          <>
            <div data-tour="items-duplicates-counts" style={{ display: 'flex', flexWrap: 'wrap', gap: 8, marginBottom: 14 }}>
              <StatChip label="All groups" value={data.groups.length} color="#3b82f6" onClick={() => setKind('')} active={kind === ''} />
              {KINDS.map((k) => (
                <StatChip key={k.kind} label={k.label} value={data.counts[k.kind] || 0} color={k.color}
                  onClick={() => setKind((cur) => (cur === k.kind ? '' : k.kind))} active={kind === k.kind} />
              ))}
            </div>
            {kind && <p style={{ fontSize: 12.5, color: SHEET.MUTED, margin: '0 0 12px' }}>{meta(kind).hint}</p>}
            {data.groups.length === 0 && (
              <p role="status" style={{ fontSize: 13.5, color: '#15803d', margin: 0 }}>No duplicates found — no two items share a name and technical specification.</p>
            )}
            {data.groups.length > 0 && shown.length === 0 && (
              <p role="status" style={{ fontSize: 13, color: SHEET.MUTED, margin: 0 }}>No group of this kind — click another count above.</p>
            )}
            <div style={{ display: 'flex', flexDirection: 'column', gap: 12 }}>
              {shown.map((g, gi) => {
                const m = meta(g.kind)
                return (
                  <section key={`${g.kind}-${gi}`} aria-label={`${m.label}: ${g.items.map((i) => i.item_code).join(', ')}`}
                    style={{ border: `1px solid ${SHEET.LINE}`, borderLeft: `4px solid ${m.color}`, borderRadius: 12, padding: '10px 12px', background: '#fff' }}>
                    <div style={{ display: 'flex', alignItems: 'center', gap: 8, flexWrap: 'wrap', marginBottom: 6 }}>
                      <Pill label={m.label} hex={m.color} />
                      <span style={{ fontSize: 13, fontWeight: 600, color: SHEET.INK }}>{g.reason}</span>
                      <span style={{ fontSize: 12, color: SHEET.MUTED }}>· {g.items.length} items</span>
                    </div>
                    <div style={{ overflowX: 'auto' }}>
                      <table style={{ width: '100%', borderCollapse: 'collapse', minWidth: 760 }}>
                        <thead><tr>{['Code', 'Name', 'Technical specification', 'Category', 'UOM', 'Status', 'Stock', 'Movements', ''].map((h, i) => <th key={h || 'open'} style={{ ...th, textAlign: h === 'Stock' || h === 'Movements' ? 'right' : 'left' }}>{h}{i === 0 && <RowCount count={g.items.length} />}</th>)}</tr></thead>
                        <tbody>
                          {g.items.map((it) => (
                            <tr key={it.id}>
                              <td style={{ ...td, fontWeight: 600, whiteSpace: 'nowrap' }}>{it.item_code}{it.legacy_code && <div style={{ fontSize: 11.5, fontWeight: 400, color: SHEET.MUTED }}>Old code {it.legacy_code}</div>}</td>
                              <td style={td}>{it.item_name}</td>
                              <td style={td}>{it.specification || '—'}</td>
                              <td style={td}>{[it.category, it.subcategory].filter(Boolean).join(' › ') || '—'}</td>
                              <td style={td}>{it.uom || '—'}</td>
                              <td style={td}><Pill label={it.status.charAt(0).toUpperCase() + it.status.slice(1)} hex={STATUS_HEX[it.status] || '#78716c'} /></td>
                              <td style={{ ...td, textAlign: 'right' }} title="Stock on hand across all stores">{it.stock_qty.toLocaleString('en-IN', { maximumFractionDigits: 3 })}</td>
                              <td style={{ ...td, textAlign: 'right' }} title="Stock movements (receipts, issues, transfers…) — keep the item that has the history">{it.movements}</td>
                              <td style={{ ...td, whiteSpace: 'nowrap' }}>
                                <a href={recordPath('/dashboard/store', it)} target="_blank" rel="noopener noreferrer"
                                  style={{ color: SHEET.BLUE, fontSize: 12.5, fontWeight: 600, textDecoration: 'none' }}>Open ↗</a>
                              </td>
                            </tr>
                          ))}
                        </tbody>
                      </table>
                    </div>
                  </section>
                )
              })}
            </div>
          </>
        )}
      </div>
    </FormSheet>
  )
}
