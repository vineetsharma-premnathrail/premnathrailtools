'use client'

// Header button to a record's linked documents (RFQs of a requisition, POs of an RFQ / requisition):
// one opens directly, several open a short list of their numbers (owner, 2026-12-02 / 2026-12-03).
import { useEffect, useRef, useState } from 'react'
import AnchoredPopover from '@/components/shared/AnchoredPopover'
import { secondaryBtnStyle } from '@/components/shared/ui'
import { TEXT } from '@/lib/theme'

export interface OpenListItem { key: string | number; label: string; sub?: string | null; title?: string }

export default function OpenListButton({ label, items, onOpen, tour }: {
  /** Button text, e.g. "RFQ" or "PO"; several items show "PO (2) ▾". */
  label: string
  items: OpenListItem[]
  onOpen: (key: OpenListItem['key']) => void
  tour?: string
}) {
  const [open, setOpen] = useState(false)
  const anchor = useRef<HTMLButtonElement>(null)
  const box = useRef<HTMLDivElement>(null)
  useEffect(() => {
    if (!open) return
    const onDown = (e: MouseEvent) => {
      const t = e.target as Node
      if (!anchor.current?.contains(t) && !box.current?.contains(t)) setOpen(false)
    }
    document.addEventListener('mousedown', onDown)
    return () => document.removeEventListener('mousedown', onDown)
  }, [open])
  if (!items.length) return null
  if (items.length === 1) {
    const it = items[0]
    return <button data-tour={tour} type="button" onClick={() => onOpen(it.key)} style={secondaryBtnStyle} title={it.title || `Open ${it.label}`}>{label}</button>
  }
  return (
    <>
      <button ref={anchor} data-tour={tour} type="button" aria-haspopup="menu" aria-expanded={open} onClick={() => setOpen((o) => !o)} style={secondaryBtnStyle}>{label} ({items.length}) ▾</button>
      <AnchoredPopover anchorRef={anchor} open={open} align="right" minWidth={220} boxRef={box}>
        <div role="menu" style={{ padding: 4 }}>
          {items.map((it) => (
            <button key={it.key} type="button" role="menuitem" title={it.title} onClick={() => { setOpen(false); onOpen(it.key) }}
              style={{ display: 'block', width: '100%', textAlign: 'left', padding: '8px 12px', border: 'none', background: 'transparent', borderRadius: 8, cursor: 'pointer', fontSize: 13, color: TEXT.heading }}>
              <b>{it.label}</b>{it.sub ? <span style={{ color: TEXT.muted }}> · {it.sub}</span> : null}
            </button>
          ))}
        </div>
      </AnchoredPopover>
    </>
  )
}
