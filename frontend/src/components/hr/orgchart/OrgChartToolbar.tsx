'use client'

import { useEffect, useRef, useState } from 'react'
import { DownloadSimple, X } from '@phosphor-icons/react'
import AnchoredPopover from '@/components/shared/AnchoredPopover'
import FilterMenu, { type FilterField } from '@/components/shared/FilterMenu'
import SearchableSelect from '@/components/erp/SearchableSelect'
import { Pill, secondaryBtnStyle, smallSecondaryBtnStyle, Toolbar } from '@/components/shared/ui'
import { searchInputStyle } from '@/components/hr/masters/masterUi'
import { TEXT } from '@/lib/theme'

export interface ToolbarProps {
  search: string
  onSearch: (v: string) => void
  /** Matches found and which one is current (0-based); only when the search box has text. */
  matchCount: number
  matchIndex: number
  onStep: (dir: 1 | -1) => void
  filterFields: FilterField[]
  onFilterChange: (key: string, value: string) => void
  onFilterClear: () => void
  extraActive: number
  filterChildren: React.ReactNode
  canExport: boolean
  exporting: boolean
  onExport: (format: 'png' | 'pdf') => void
  maxLevel: number
  onExpandAll: () => void
  onCollapse: () => void
  onExpandLevel: (level: number) => void
  focusName: string | null
  onClearFocus: () => void
}

const menuItem: React.CSSProperties = { display: 'block', width: '100%', textAlign: 'left', background: 'none', border: 'none', padding: '9px 14px', fontSize: 13, fontWeight: 600, color: TEXT.body, cursor: 'pointer', fontFamily: 'inherit' }

export default function OrgChartToolbar(p: ToolbarProps) {
  const exportBtn = useRef<HTMLButtonElement>(null)
  const [menu, setMenu] = useState(false)
  const searching = p.search.trim().length > 0
  useEffect(() => {
    if (!menu) return
    const onDown = (e: MouseEvent) => {
      const t = e.target as Element
      if (exportBtn.current?.contains(t) || t.closest?.('[role="menu"]')) return
      setMenu(false)
    }
    const onKey = (e: KeyboardEvent) => { if (e.key === 'Escape') setMenu(false) }
    document.addEventListener('mousedown', onDown)
    document.addEventListener('keydown', onKey)
    return () => { document.removeEventListener('mousedown', onDown); document.removeEventListener('keydown', onKey) }
  }, [menu])
  return (
    <Toolbar style={{ marginTop: 12, marginBottom: 12 }}>
      <div style={{ position: 'relative', display: 'flex', alignItems: 'center', gap: 6 }}>
        <input
          data-tour="hr-org-search"
          aria-label="Find a person, Work ID or designation"
          style={{ ...searchInputStyle, width: 280, paddingRight: 30 }}
          value={p.search}
          onChange={(e) => p.onSearch(e.target.value)}
          onKeyDown={(e) => { if (e.key === 'Enter' && searching && p.matchCount) { e.preventDefault(); p.onStep(e.shiftKey ? -1 : 1) } }}
          placeholder="Find a person, Work ID or designation…"
        />
        {searching && (
          <>
            <span aria-live="polite" style={{ fontSize: 12.5, color: p.matchCount ? TEXT.secondary : '#b45309', whiteSpace: 'nowrap' }}>
              {p.matchCount ? `${p.matchIndex + 1} of ${p.matchCount}` : 'Nobody matches your search.'}
            </span>
            {p.matchCount > 1 && (
              <>
                <button type="button" aria-label="Previous match" onClick={() => p.onStep(-1)} style={smallSecondaryBtnStyle}>↑</button>
                <button type="button" aria-label="Next match" onClick={() => p.onStep(1)} style={smallSecondaryBtnStyle}>↓</button>
              </>
            )}
            <button type="button" aria-label="Clear search" title="Clear search" onClick={() => p.onSearch('')}
              style={{ position: 'absolute', left: 280 - 26, top: 5, width: 24, height: 24, border: 'none', background: 'none', color: TEXT.muted, cursor: 'pointer', display: 'inline-flex', alignItems: 'center', justifyContent: 'center' }}>
              <X size={13} />
            </button>
          </>
        )}
      </div>
      <FilterMenu tourId="hr-org-filter" fields={p.filterFields} onChange={p.onFilterChange} onClear={p.onFilterClear} extraActive={p.extraActive}>{p.filterChildren}</FilterMenu>
      <button type="button" data-tour="hr-org-expand-all" onClick={p.onExpandAll} style={secondaryBtnStyle}>Expand all</button>
      <button type="button" data-tour="hr-org-collapse-all" onClick={p.onCollapse} style={secondaryBtnStyle}>Collapse</button>
      {p.maxLevel > 2 && (
        <div data-tour="hr-org-level" style={{ width: 170 }}>
          <SearchableSelect
            value=""
            onChange={(v) => v && p.onExpandLevel(Number(v))}
            options={Array.from({ length: p.maxLevel }, (_, i) => ({ value: String(i + 1), label: `Level ${i + 1}` }))}
            placeholder="Expand to level…"
            ariaLabel="Expand to level"
          />
        </div>
      )}
      {p.focusName && (
        <span style={{ display: 'inline-flex', alignItems: 'center', gap: 6 }}>
          <Pill label={`Team of ${p.focusName}`} hex="#FF7A45" />
          <button type="button" onClick={p.onClearFocus} style={smallSecondaryBtnStyle}>Whole company</button>
        </span>
      )}
      <div style={{ flex: 1 }} />
      {p.canExport && (
        <>
          <button ref={exportBtn} type="button" data-tour="hr-org-export" aria-haspopup="menu" aria-expanded={menu} disabled={p.exporting} onClick={() => setMenu((o) => !o)}
            style={{ ...secondaryBtnStyle, display: 'inline-flex', alignItems: 'center', gap: 6, opacity: p.exporting ? 0.6 : 1 }}>
            <DownloadSimple size={15} aria-hidden="true" />{p.exporting ? 'Preparing…' : 'Export'}
          </button>
          <AnchoredPopover anchorRef={exportBtn} open={menu} align="right" minWidth={190}>
            <div role="menu" style={{ padding: 4 }}>
              <button type="button" role="menuitem" style={menuItem} onClick={() => { setMenu(false); p.onExport('png') }}>PNG image</button>
              <button type="button" role="menuitem" style={menuItem} onClick={() => { setMenu(false); p.onExport('pdf') }}>PDF (A3)</button>
            </div>
          </AnchoredPopover>
        </>
      )}
    </Toolbar>
  )
}
