'use client'

import { useEffect } from 'react'

/*
 * ColumnResize - drag a column's right edge in a table header to make it wider or narrower (owner, 2026-12-01:
 * every Procurement table). Mounted once by P2PNav, so it works on every Procurement page and nowhere else; it
 * renders nothing and adds no elements to the tables (React keeps owning them).
 *
 * The column grows and its right-hand neighbour shrinks by the same amount, so the table keeps its width and the
 * card never scrolls sideways. The widths go into the table's own <colgroup data-col-user>, which TableFit keeps
 * (it only re-fits tables without a colgroup of their own). They are remembered per page and table (by the header
 * texts) in this browser; double-click an edge to go back to the automatic widths.
 */

const EDGE_PX = 6
const MIN_PX = 48
const KEY_PREFIX = 'col-widths:'

const headCells = (table: HTMLTableElement): HTMLTableCellElement[] => {
  const row = table.tHead?.rows[0]
  return row ? Array.from(row.cells) : []
}
const storageKey = (table: HTMLTableElement) =>
  KEY_PREFIX + window.location.pathname.replace(/\/[A-Za-z0-9_-]{16,}(?=\/|$)/g, '/:id') + '|' + headCells(table).map((c) => (c.textContent || '').trim()).join('|')

function read(key: string): number[] | null {
  try { const v = JSON.parse(window.localStorage.getItem(key) || 'null'); return Array.isArray(v) ? v : null } catch { return null }
}
function write(key: string, pct: number[] | null) {
  try { if (pct) window.localStorage.setItem(key, JSON.stringify(pct)); else window.localStorage.removeItem(key) } catch { /* storage off: widths last until reload */ }
}

function applyPct(table: HTMLTableElement, pct: number[]) {
  let cg = table.querySelector<HTMLTableColElement>(':scope > colgroup[data-col-user]')
  if (!cg) {
    table.querySelector(':scope > colgroup[data-table-fit-cols]')?.remove()
    cg = document.createElement('colgroup')
    cg.setAttribute('data-col-user', '')
    table.insertBefore(cg, table.firstChild)
  }
  while (cg.children.length > pct.length) cg.lastElementChild?.remove()
  while (cg.children.length < pct.length) cg.appendChild(document.createElement('col'))
  pct.forEach((p, i) => { (cg!.children[i] as HTMLElement).style.width = `${p.toFixed(3)}%` })
  table.style.tableLayout = 'fixed'
}

function clearUser(table: HTMLTableElement) {
  table.querySelector(':scope > colgroup[data-col-user]')?.remove()
  table.style.tableLayout = ''
}

/** The header cell whose RIGHT edge is under the pointer (never the last column). */
function edgeAt(e: PointerEvent | MouseEvent): { table: HTMLTableElement; index: number } | null {
  const th = (e.target as Element | null)?.closest?.('th')
  if (!th) return null
  const table = th.closest('table') as HTMLTableElement | null
  if (!table || th.parentElement !== table.tHead?.rows[0]) return null
  const cells = headCells(table)
  const i = cells.indexOf(th as HTMLTableCellElement)
  const r = th.getBoundingClientRect()
  if (e.clientX >= r.right - EDGE_PX && i < cells.length - 1) return { table, index: i }
  if (e.clientX <= r.left + EDGE_PX && i > 0) return { table, index: i - 1 }
  return null
}

export default function ColumnResize() {
  useEffect(() => {
    let drag: { table: HTMLTableElement; index: number; startX: number; widths: number[]; total: number } | null = null
    let hovered: HTMLElement | null = null
    let justDragged = false

    const setCursor = (el: HTMLElement | null) => {
      if (hovered && hovered !== el) hovered.style.cursor = ''
      hovered = el
      if (el) el.style.cursor = 'col-resize'
    }

    const onMove = (e: PointerEvent) => {
      if (drag) {
        const { table, index, startX, widths, total } = drag
        const pair = widths[index] + widths[index + 1]
        const left = Math.min(pair - MIN_PX, Math.max(MIN_PX, widths[index] + e.clientX - startX))
        const px = widths.slice()
        px[index] = left
        px[index + 1] = pair - left
        applyPct(table, px.map((w) => (w / total) * 100))
        justDragged = true
        return
      }
      const hit = edgeAt(e)
      setCursor(hit ? ((e.target as Element).closest('th') as HTMLElement) : null)
    }

    const onDown = (e: PointerEvent) => {
      if (e.button !== 0) return
      const hit = edgeAt(e)
      if (!hit) return
      e.preventDefault()
      const widths = headCells(hit.table).map((c) => c.getBoundingClientRect().width)
      drag = { ...hit, startX: e.clientX, widths, total: widths.reduce((a, b) => a + b, 0) }
      justDragged = false
      document.body.style.cursor = 'col-resize'
      document.body.style.userSelect = 'none'
    }

    const onUp = () => {
      if (!drag) return
      const { table } = drag
      drag = null
      document.body.style.cursor = ''
      document.body.style.userSelect = ''
      if (justDragged) {
        const widths = headCells(table).map((c) => c.getBoundingClientRect().width)
        const total = widths.reduce((a, b) => a + b, 0)
        if (total > 0) write(storageKey(table), widths.map((w) => (w / total) * 100))
      }
    }

    // A drag on a sortable header must not also sort it.
    const onClick = (e: MouseEvent) => {
      if (justDragged && (e.target as Element)?.closest?.('th')) { e.stopPropagation(); e.preventDefault() }
      justDragged = false
    }

    const onDouble = (e: MouseEvent) => {
      const hit = edgeAt(e)
      if (!hit) return
      e.stopPropagation()
      clearUser(hit.table)
      write(storageKey(hit.table), null)
    }

    // Widths saved earlier come back when the table (re)appears.
    const restore = () => {
      document.querySelectorAll('table').forEach((t) => {
        const table = t as HTMLTableElement
        if (table.querySelector(':scope > colgroup[data-col-user]')) return
        const cells = headCells(table)
        if (cells.length < 2) return
        const pct = read(storageKey(table))
        if (pct && pct.length === cells.length) applyPct(table, pct)
      })
    }
    let frame = 0
    const mo = new MutationObserver(() => { if (!frame) frame = requestAnimationFrame(() => { frame = 0; restore() }) })
    restore()
    mo.observe(document.body, { childList: true, subtree: true })

    document.addEventListener('pointermove', onMove)
    document.addEventListener('pointerdown', onDown, true)
    document.addEventListener('pointerup', onUp)
    document.addEventListener('click', onClick, true)
    document.addEventListener('dblclick', onDouble, true)
    return () => {
      mo.disconnect()
      if (frame) cancelAnimationFrame(frame)
      document.removeEventListener('pointermove', onMove)
      document.removeEventListener('pointerdown', onDown, true)
      document.removeEventListener('pointerup', onUp)
      document.removeEventListener('click', onClick, true)
      document.removeEventListener('dblclick', onDouble, true)
      setCursor(null)
    }
  }, [])

  return null
}
