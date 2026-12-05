'use client'

import { useId, useRef, useState } from 'react'
import AnchoredPopover from '@/components/shared/AnchoredPopover'
import { SHEET, sheetInput } from '@/components/shared/FormSheet'

// Text fields that remember what was typed before (owner, 2026-12-05): the
// values saved with a form come back as suggestions next time, newest first.
// Kept per device (localStorage), per field key, at most MAX values.

const PREFIX = 'pn.remembered.'
const MAX = 15

export function rememberedValues(key: string): string[] {
  if (typeof window === 'undefined') return []
  try {
    const v = JSON.parse(window.localStorage.getItem(PREFIX + key) || '[]')
    return Array.isArray(v) ? v.filter((x): x is string => typeof x === 'string') : []
  } catch { return [] }
}

/** Call after the form saved: puts the values at the top of the field's list. */
export function rememberValues(key: string, ...values: (string | null | undefined)[]) {
  if (typeof window === 'undefined') return
  const fresh = values.map((v) => (v || '').trim()).filter(Boolean)
  if (!fresh.length) return
  const seen = new Set<string>()
  const next = [...fresh, ...rememberedValues(key)].filter((v) => {
    const k = v.toLowerCase()
    if (seen.has(k)) return false
    seen.add(k)
    return true
  }).slice(0, MAX)
  try { window.localStorage.setItem(PREFIX + key, JSON.stringify(next)) } catch { /* storage full / blocked: no suggestions */ }
}

export default function RememberedInput({ storageKey, value, onChange, placeholder, maxLength, tour, ariaLabel, defaults = [] }: {
  /** One list per field, e.g. 'travel.city'. Several fields may share a key. */
  storageKey: string
  value: string
  onChange: (v: string) => void
  placeholder?: string
  maxLength?: number
  tour?: string
  ariaLabel?: string
  /** Always offered after the remembered values (e.g. the usual document types). */
  defaults?: string[]
}) {
  const anchor = useRef<HTMLDivElement>(null)
  const listId = useId()
  const [focused, setFocused] = useState(false)
  const [active, setActive] = useState(-1)
  const term = value.trim().toLowerCase()
  const options = focused
    ? [...new Map([...rememberedValues(storageKey), ...defaults].map((v) => [v.toLowerCase(), v])).values()].filter((v) => v.toLowerCase() !== term && (!term || v.toLowerCase().includes(term))).slice(0, 8)
    : []

  const pick = (v: string) => { onChange(v); setActive(-1); setFocused(false) }

  return (
    <div ref={anchor}>
      <input data-tour={tour} aria-label={ariaLabel} style={sheetInput} value={value} maxLength={maxLength} placeholder={placeholder}
        autoComplete="off" role="combobox" aria-controls={listId} aria-expanded={options.length > 0} aria-autocomplete="list"
        onFocus={() => setFocused(true)}
        // Delay so a click on a suggestion lands before the list closes.
        onBlur={() => setTimeout(() => setFocused(false), 150)}
        onChange={(e) => { onChange(e.target.value); setActive(-1); setFocused(true) }}
        onKeyDown={(e) => {
          if (!options.length) return
          if (e.key === 'ArrowDown') { e.preventDefault(); setActive((i) => Math.min(i + 1, options.length - 1)) }
          else if (e.key === 'ArrowUp') { e.preventDefault(); setActive((i) => Math.max(i - 1, 0)) }
          else if (e.key === 'Enter' && active >= 0) { e.preventDefault(); pick(options[active]) }
          else if (e.key === 'Escape') { e.stopPropagation(); setFocused(false) }
        }} />
      <AnchoredPopover anchorRef={anchor} open={options.length > 0} style={{ border: `1px solid ${SHEET.LINE}` }}>
        <div id={listId} role="listbox">
          {options.map((v, i) => (
            <div key={v} role="option" aria-selected={i === active}
              onMouseDown={(e) => { e.preventDefault(); pick(v) }}
              style={{ padding: '8px 12px', cursor: 'pointer', fontSize: 13, color: SHEET.BODY, background: i === active ? 'rgba(37,99,235,0.08)' : 'transparent' }}>
              {v}
            </div>
          ))}
        </div>
      </AnchoredPopover>
    </div>
  )
}
