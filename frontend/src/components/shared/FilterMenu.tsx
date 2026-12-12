'use client'

import { useEffect, useRef, useState, type ReactNode } from 'react'
import { FunnelSimple } from '@phosphor-icons/react'
import AnchoredPopover from '@/components/shared/AnchoredPopover'
import SearchableSelect from '@/components/erp/SearchableSelect'
import { secondaryBtnStyle } from '@/components/shared/ui'

export interface FilterField {
  key: string
  label: string
  value: string
  /** The empty-value option is added for you ("All"). */
  options: { value: string; label: string }[]
  /** Label of the empty choice; default "All". */
  allLabel?: string
  /** Value that counts as "no filter" for the badge; default ''. */
  defaultValue?: string
}

/**
 * Toolbar "Filter" button: opens a panel with one dropdown per field. The badge
 * shows how many filters are on. The page keeps the filter state (shared with
 * its column-header filters), this only renders it.
 */
export default function FilterMenu({ fields, onChange, onClear, tourId, extraActive = 0, children }: {
  fields: FilterField[]
  onChange: (key: string, value: string) => void
  /** Resets every field to its default. */
  onClear: () => void
  tourId?: string
  /** Extra controls the dropdown fields cannot express (a project picker, a switch). Rendered under the fields; their dropdown lists must be SearchableSelect (or `.ui-select-list`) so the panel stays open. */
  children?: ReactNode
  /** How many of those extra controls are on; added to the badge. */
  extraActive?: number
}) {
  const [open, setOpen] = useState(false)
  const btnRef = useRef<HTMLButtonElement>(null)
  const boxRef = useRef<HTMLDivElement>(null)
  const active = fields.filter((f) => f.value !== (f.defaultValue ?? '')).length + extraActive
  const wide = fields.length > 4

  useEffect(() => {
    if (!open) return
    const onDown = (e: MouseEvent) => {
      const t = e.target as Element
      if (btnRef.current?.contains(t) || boxRef.current?.contains(t)) return
      // A dropdown list opened from inside the panel is portaled to <body>.
      if (t.closest?.('.ui-select-list')) return
      setOpen(false)
    }
    const onKey = (e: KeyboardEvent) => {
      if (e.key === 'Escape' && !document.querySelector('.ui-select-list')) setOpen(false)
    }
    document.addEventListener('mousedown', onDown)
    document.addEventListener('keydown', onKey)
    return () => {
      document.removeEventListener('mousedown', onDown)
      document.removeEventListener('keydown', onKey)
    }
  }, [open])

  return (
    <>
      <button
        ref={btnRef}
        type="button"
        data-tour={tourId}
        aria-haspopup="dialog"
        aria-expanded={open}
        onClick={() => setOpen((o) => !o)}
        style={{ ...secondaryBtnStyle, display: 'inline-flex', alignItems: 'center', gap: 6, ...(active ? { borderColor: '#ff7a45', color: '#c2410c' } : {}) }}
      >
        <FunnelSimple size={15} weight={active ? 'fill' : 'regular'} aria-hidden="true" />
        Filter
        {active > 0 && (
          <span style={{ minWidth: 18, height: 18, padding: '0 5px', borderRadius: 9, background: '#ff7a45', color: '#fff', fontSize: 11, fontWeight: 700, display: 'inline-flex', alignItems: 'center', justifyContent: 'center' }}>{active}</span>
        )}
      </button>
      <AnchoredPopover anchorRef={btnRef} open={open} align="right" minWidth={wide ? 560 : 300} maxHeight={560} boxRef={boxRef}>
        <div role="dialog" aria-label="Filters" style={{ display: 'flex', flexDirection: 'column' }}>
          <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', padding: '12px 14px 0' }}>
            <span style={{ fontSize: 13, fontWeight: 700, color: '#1c1917' }}>Filters{active > 0 ? ` · ${active} on` : ''}</span>
          </div>
          {/* Many filters: a two-column grid (one column on a narrow screen), so the panel is not one long scroll (owner, 2026-12-11). */}
          <div style={{ padding: '10px 14px 12px', display: 'grid', gridTemplateColumns: wide ? 'repeat(auto-fill, minmax(240px, 1fr))' : '1fr', gap: '10px 12px' }}>
          {fields.map((f) => {
            const on = f.value !== (f.defaultValue ?? '')
            return (
            <label key={f.key} style={{ display: 'flex', flexDirection: 'column', gap: 4, fontSize: 12, fontWeight: 600, color: on ? '#c2410c' : '#57534e', minWidth: 0 }}>
              {f.label}
              <SearchableSelect
                value={f.value}
                onChange={(v) => onChange(f.key, v)}
                options={[{ value: f.defaultValue ?? '', label: f.allLabel ?? 'All' }, ...f.options]}
                ariaLabel={f.label}
              />
            </label>
            )
          })}
          {children && <div style={{ gridColumn: '1 / -1', display: 'flex', flexDirection: 'column', gap: 10 }}>{children}</div>}
          </div>
          <div style={{ position: 'sticky', bottom: 0, display: 'flex', justifyContent: 'space-between', gap: 8, padding: '10px 14px', borderTop: '1px solid rgba(0,0,0,0.08)', background: '#fff' }}>
            <button type="button" onClick={onClear} disabled={!active} style={{ ...secondaryBtnStyle, opacity: active ? 1 : 0.5 }}>Clear filters</button>
            <button type="button" onClick={() => setOpen(false)} style={secondaryBtnStyle}>Done</button>
          </div>
        </div>
      </AnchoredPopover>
    </>
  )
}
