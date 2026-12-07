// Hierarchy layout: dagre (synchronous, ~300 cards well under 100 ms) plus
// "leaf stacking" — a manager whose whole team is single cards (5 or more) gets
// them hung in one column instead of one very wide row.
import * as dagre from '@dagrejs/dagre'
import type { Edge, Node } from '@xyflow/react'
import type { OrgTree, VisibleSet } from './tree'

export const CARD_W = 248
export const CARD_H = 104
const GAP_X = 28
const RANK_GAP = 68
const STACK_MIN = 5
const STACK_GAP = 14
const STACK_INDENT = 24
const STACK_PAD = 44
const STANDALONE_GAP = 16

export interface PersonNodeData extends Record<string, unknown> {
  key: string
  hasKids: boolean
  expanded: boolean
}

export interface LabelNodeData extends Record<string, unknown> { text: string }

export interface HierarchyLayout {
  nodes: Node[]
  edges: Edge[]
}

export const edgeId = (source: string, target: string) => `${source}>${target}`

export function layoutHierarchy(tree: OrgTree, visible: VisibleSet, expanded: Set<string>, keep: Set<string> | null): HierarchyLayout {
  const g = new dagre.graphlib.Graph()
  g.setGraph({ rankdir: 'TB', nodesep: GAP_X, ranksep: RANK_GAP, marginx: 0, marginy: 0, ranker: 'tight-tree' })
  g.setDefaultEdgeLabel(() => ({}))

  const open = (k: string) => keep !== null || expanded.has(k)
  const kidsOf = (k: string) => (open(k) ? (tree.children.get(k) || []).filter((c) => !keep || keep.has(c)) : [])
  const hasKids = (k: string) => (tree.children.get(k) || []).some((c) => !keep || keep.has(c))

  const inTree = new Set<string>()
  const stacks = new Map<string, string[]>() // manager key -> stacked leaf keys
  const stacked = new Set<string>()
  const collect = (k: string) => {
    inTree.add(k)
    const kids = kidsOf(k)
    if (kids.length >= STACK_MIN && kids.every((c) => !hasKids(c))) {
      stacks.set(k, kids)
      kids.forEach((c) => { stacked.add(c); inTree.add(c) })
      return
    }
    kids.forEach(collect)
  }
  visible.roots.forEach(collect)

  const stackHeight = (n: number) => n * CARD_H + (n - 1) * STACK_GAP
  inTree.forEach((k) => {
    if (stacked.has(k)) return
    g.setNode(k, { width: CARD_W, height: CARD_H })
  })
  stacks.forEach((kids, m) => {
    g.setNode(`stack:${m}`, { width: CARD_W + STACK_PAD * 2, height: stackHeight(kids.length) })
    g.setEdge(m, `stack:${m}`)
  })
  inTree.forEach((k) => {
    if (stacked.has(k)) return
    const p = tree.parent.get(k)
    if (p && inTree.has(p) && !stacked.has(p) && !visible.roots.includes(k)) g.setEdge(p, k)
  })
  // Directors on the top row: any other top-of-tree person is laid out one row below the first Director
  // (layout only — no line is drawn, they do not report to the Director).
  const isDirector = (k: string) => !!tree.byKey.get(k)?.is_director
  const topDirector = visible.roots.find(isDirector)
  if (topDirector) {
    visible.roots.forEach((r) => {
      if (!isDirector(r) && inTree.has(r) && !stacked.has(r)) g.setEdge(topDirector, r, { weight: 0 })
    })
  }
  dagre.layout(g)

  const nodes: Node[] = []
  const edges: Edge[] = []
  const pos = (k: string) => {
    const n = g.node(k)
    return { x: n.x - n.width / 2, y: n.y - n.height / 2, cx: n.x, cy: n.y }
  }
  const dataFor = (k: string): PersonNodeData => ({ key: k, hasKids: hasKids(k), expanded: open(k) })
  const typeOf = (k: string) => (tree.byKey.get(k)?.kind === 'vacant' ? 'vacant' : 'person')

  inTree.forEach((k) => {
    if (stacked.has(k)) return
    const p = pos(k)
    nodes.push({ id: k, type: typeOf(k), position: { x: p.x, y: p.y }, data: dataFor(k), width: CARD_W, height: CARD_H, draggable: typeOf(k) === 'person' })
  })
  stacks.forEach((kids, m) => {
    const sp = pos(`stack:${m}`)
    const left = sp.cx - CARD_W / 2 + STACK_INDENT
    kids.forEach((c, i) => {
      nodes.push({ id: c, type: typeOf(c), position: { x: left, y: sp.y + i * (CARD_H + STACK_GAP) }, data: dataFor(c), width: CARD_W, height: CARD_H, draggable: typeOf(c) === 'person' })
      edges.push({ id: edgeId(m, c), source: m, target: c, targetHandle: 'left', type: 'stack' })
    })
  })
  inTree.forEach((k) => {
    if (stacked.has(k)) return
    const p = tree.parent.get(k)
    if (p && inTree.has(p) && !stacked.has(p) && !visible.roots.includes(k)) edges.push({ id: edgeId(p, k), source: p, target: k, type: 'smoothstep' })
  })

  // People without a reporting line: a quiet grid under the chart.
  if (visible.standalone.length) {
    let minX = Infinity
    let maxX = -Infinity
    let maxY = 0
    nodes.forEach((n) => {
      minX = Math.min(minX, n.position.x)
      maxX = Math.max(maxX, n.position.x + CARD_W)
      maxY = Math.max(maxY, n.position.y + CARD_H)
    })
    if (!nodes.length) { minX = 0; maxX = 0; maxY = -90 }
    const cols = Math.max(3, Math.min(6, Math.floor(((maxX - minX) + STANDALONE_GAP) / (CARD_W + STANDALONE_GAP)) || 3))
    const top = maxY + 90
    nodes.push({
      id: 'label:standalone', type: 'label', position: { x: minX, y: top - 36 }, data: { text: `No reporting line (${visible.standalone.length})` } satisfies LabelNodeData,
      draggable: false, selectable: false, width: 360, height: 24,
    })
    visible.standalone.forEach((k, i) => {
      nodes.push({
        id: k, type: 'person', position: { x: minX + (i % cols) * (CARD_W + STANDALONE_GAP), y: top + Math.floor(i / cols) * (CARD_H + STANDALONE_GAP) },
        data: dataFor(k), width: CARD_W, height: CARD_H, draggable: true,
      })
    })
  }
  return { nodes, edges }
}
