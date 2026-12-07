// Pure helpers over the org graph: tree, levels, counts, filters, search.
// Everything here is synchronous and side-effect free so the chart can
// recompute on every click without a server round trip.
import { matchesAllWords } from '@/lib/searchWords'
import type { OrgFilters, OrgNode } from './types'

export interface OrgTree {
  byKey: Map<string, OrgNode>
  /** child key -> parent key (only when the parent is in the graph; loops already broken). */
  parent: Map<string, string>
  /** parent key -> child keys: people by name first, vacant seats after. */
  children: Map<string, string[]>
  roots: string[]
  /** 1 = top of a reporting tree. */
  level: Map<string, number>
  /** People (not vacant seats) reporting straight to a key / at any depth below it. */
  direct: Map<string, number>
  total: Map<string, number>
  maxLevel: number
}

const byNameThenKey = (a: OrgNode, b: OrgNode) =>
  Number(a.kind === 'vacant') - Number(b.kind === 'vacant') || a.name.localeCompare(b.name) || a.key.localeCompare(b.key)

export function buildTree(nodes: OrgNode[]): OrgTree {
  const byKey = new Map(nodes.map((n) => [n.key, n]))
  const parent = new Map<string, string>()
  for (const n of nodes) {
    if (n.manager_key && n.manager_key !== n.key && byKey.has(n.manager_key)) parent.set(n.key, n.manager_key)
  }
  const sorted = [...nodes].sort(byNameThenKey)
  const children = new Map<string, string[]>()
  for (const n of sorted) {
    const p = parent.get(n.key)
    if (!p) continue
    const list = children.get(p)
    if (list) list.push(n.key)
    else children.set(p, [n.key])
  }

  const level = new Map<string, number>()
  const roots: string[] = []
  const walk = (start: string) => {
    const queue: string[] = [start]
    level.set(start, 1)
    while (queue.length) {
      const k = queue.shift() as string
      for (const c of children.get(k) || []) {
        if (level.has(c)) continue
        level.set(c, (level.get(k) as number) + 1)
        queue.push(c)
      }
    }
  }
  // Directors head the chart: their trees come first, then everyone else's (by name).
  const topOrder = [...sorted].sort((a, b) => Number(!!b.is_director) - Number(!!a.is_director))
  for (const n of topOrder) if (!parent.has(n.key)) { roots.push(n.key); walk(n.key) }
  // A loop in the data leaves nodes nobody reaches: cut it at its first member.
  for (const n of sorted) {
    if (level.has(n.key)) continue
    const p = parent.get(n.key)
    if (p) {
      const kids = children.get(p) || []
      children.set(p, kids.filter((k) => k !== n.key))
      parent.delete(n.key)
    }
    roots.push(n.key)
    walk(n.key)
  }

  const direct = new Map<string, number>()
  const total = new Map<string, number>()
  const count = (k: string, seen: Set<string>): number => {
    if (total.has(k)) return total.get(k) as number
    if (seen.has(k)) return 0
    seen.add(k)
    let t = 0
    let d = 0
    for (const c of children.get(k) || []) {
      const isPerson = byKey.get(c)?.kind === 'person'
      if (isPerson) d += 1
      t += (isPerson ? 1 : 0) + count(c, seen)
    }
    direct.set(k, d)
    total.set(k, t)
    return t
  }
  for (const n of nodes) count(n.key, new Set())

  let maxLevel = 0
  level.forEach((l, k) => { if (byKey.get(k)?.kind === 'person' && l > maxLevel) maxLevel = l })
  return { byKey, parent, children, roots, level, direct, total, maxLevel }
}

export function descendantsOf(tree: OrgTree, key: string): Set<string> {
  const out = new Set<string>()
  const stack = [...(tree.children.get(key) || [])]
  while (stack.length) {
    const k = stack.pop() as string
    if (out.has(k)) continue
    out.add(k)
    for (const c of tree.children.get(k) || []) stack.push(c)
  }
  return out
}

/** Nearest manager first. */
export function ancestorsOf(tree: OrgTree, key: string): string[] {
  const out: string[] = []
  let cur = tree.parent.get(key)
  while (cur && !out.includes(cur)) { out.push(cur); cur = tree.parent.get(cur) }
  return out
}

export function searchMatches(nodes: OrgNode[], query: string): string[] {
  const q = query.trim()
  if (!q) return []
  return nodes
    .filter((n) => matchesAllWords(
      [n.name, n.employee_code, n.designation, n.position_code, n.position_title, n.kind === 'vacant' ? 'vacant' : ''].filter(Boolean).join(' '), q))
    .map((n) => n.key)
}

export const isContractLabour = (n: OrgNode) => (n.hr?.worker_type || n.worker_type) === 'contract'

export function filtersActive(f: OrgFilters): boolean {
  return !!(f.department || f.branch || f.vacantOnly || f.noLine)
}

/** Whether one card passes the filters (before the manager chain is added). */
export function nodePasses(tree: OrgTree, n: OrgNode, f: OrgFilters): boolean {
  if (f.department && n.department !== f.department) return false
  if (f.branch && n.branch !== f.branch) return false
  if (f.vacantOnly && n.kind !== 'vacant') return false
  if (f.noLine && !(n.kind === 'person' && !tree.parent.has(n.key) && !(tree.children.get(n.key) || []).length)) return false
  return true
}

/** Keys that stay in the chart under the filters: every match plus its manager chain.
 *  null = no filter is on. */
export function computeKeep(tree: OrgTree, f: OrgFilters): Set<string> | null {
  if (!filtersActive(f)) return null
  const keep = new Set<string>()
  tree.byKey.forEach((n, key) => {
    if (!nodePasses(tree, n, f)) return
    keep.add(key)
    for (const a of ancestorsOf(tree, key)) keep.add(a)
  })
  return keep
}

export interface VisibleSet {
  /** Keys drawn, in reading order. */
  keys: string[]
  /** Top of each drawn tree (the chart proper). */
  roots: string[]
  /** People with no manager and nobody below them (shown apart, in a grid). */
  standalone: string[]
}

/** What the chart draws given what is open, the filters, a focused team and the "No reporting line" switch. */
export function computeVisible(tree: OrgTree, opts: { expanded: Set<string>; keep: Set<string> | null; focus: string | null; showStandalone: boolean }): VisibleSet {
  const { expanded, keep, focus, showStandalone } = opts
  const keys: string[] = []
  const roots: string[] = []
  const standalone: string[] = []
  const startList = focus && tree.byKey.has(focus) ? [focus] : tree.roots
  const open = (k: string) => keep !== null || expanded.has(k)
  const visit = (k: string) => {
    keys.push(k)
    if (!open(k)) return
    for (const c of tree.children.get(k) || []) {
      if (keep && !keep.has(c)) continue
      visit(c)
    }
  }
  for (const r of startList) {
    if (keep && !keep.has(r)) continue
    const n = tree.byKey.get(r)
    const hasKids = (tree.children.get(r) || []).some((c) => !keep || keep.has(c))
    // A Director stays on the top row even with nobody under them yet.
    if (!focus && n?.kind === 'person' && !n.is_director && !hasKids && !tree.parent.has(r)) {
      if (showStandalone || (keep && keep.has(r))) standalone.push(r)
      continue
    }
    roots.push(r)
    visit(r)
  }
  return { keys, roots, standalone }
}

export function initialExpanded(tree: OrgTree, uptoLevel = 1): Set<string> {
  const out = new Set<string>()
  tree.level.forEach((l, k) => { if (l <= uptoLevel && (tree.children.get(k) || []).length) out.add(k) })
  return out
}

export function withChildren(tree: OrgTree): Set<string> {
  const out = new Set<string>()
  tree.children.forEach((kids, k) => { if (kids.length) out.add(k) })
  return out
}

export function initials(name: string): string {
  const parts = name.trim().split(/\s+/).filter(Boolean)
  return ((parts[0]?.[0] || '?') + (parts.length > 1 ? parts[parts.length - 1][0] : '')).toUpperCase()
}

const IST = 'Asia/Kolkata'
const istDate = new Intl.DateTimeFormat('en-GB', { timeZone: IST, day: '2-digit', month: '2-digit', year: 'numeric' })
const istTime = new Intl.DateTimeFormat('en-GB', { timeZone: IST, hour: '2-digit', minute: '2-digit', hour12: false })

/** dd-mm-yyyy. A plain date (yyyy-mm-dd) is shown as it is; a date-time is shown in India time. */
export function formatDMY(value?: string | null): string {
  if (!value) return ''
  if (/^\d{4}-\d{2}-\d{2}$/.test(value)) {
    const d = value.split('-')
    return `${d[2]}-${d[1]}-${d[0]}`
  }
  const t = new Date(value)
  if (Number.isNaN(t.getTime())) return value
  return istDate.format(t).replace(/\//g, '-')
}

/** dd-mm-yyyy hh:mm in India time (a plain date has no time part). */
export function formatDateTimeIST(value?: string | null): string {
  if (!value) return ''
  if (/^\d{4}-\d{2}-\d{2}$/.test(value)) return formatDMY(value)
  const t = new Date(value)
  if (Number.isNaN(t.getTime())) return value
  return `${formatDMY(value)} ${istTime.format(t)}`
}

/** Today in India as yyyy-mm-dd (file names). */
export function todayIST(): string {
  return formatDMY(new Date().toISOString()).split('-').reverse().join('-')
}

/** Plain text of the filters in force, for the export header. */
export function describeFilters(f: OrgFilters, q: string, includeContract: boolean): string {
  const parts: string[] = []
  if (q.trim()) parts.push(`Search: "${q.trim()}"`)
  if (f.department) parts.push(`Department: ${f.department}`)
  if (f.branch) parts.push(`Plant: ${f.branch}`)
  if (f.vacantOnly) parts.push('Vacant positions only')
  if (f.noLine) parts.push('No reporting line')
  if (includeContract) parts.push('Contract labour included')
  return parts.join(' · ')
}
