'use client'

import '@xyflow/react/dist/style.css'
import { useEffect, useMemo, useRef } from 'react'
import {
  Background, BackgroundVariant, BaseEdge, Controls, Handle, MarkerType, MiniMap, Position, ReactFlow, ReactFlowProvider, useNodesState, useReactFlow,
  type Edge, type EdgeProps, type Node, type NodeProps,
} from '@xyflow/react'
import { TEXT } from '@/lib/theme'
import PersonNode from './PersonNode'
import { useOrgChart } from './OrgChartContext'
import { CARD_H, CARD_W, isDeptKey, type DeptNodeData, type LabelNodeData } from './layout'
import { exportChart } from './exportChart'
import type { CanvasApi, Highlight } from './canvasTypes'

function LabelNode({ data }: NodeProps) {
  const d = data as LabelNodeData
  return <div style={{ fontSize: 13, fontWeight: 700, color: TEXT.secondary, letterSpacing: '.01em', whiteSpace: 'nowrap' }}>{d.text}</div>
}

/** Department box: the people under it belong to this department (owner, 2026-12-11). */
function DeptNode({ data }: NodeProps) {
  const d = data as DeptNodeData
  return (
    <div title={`${d.text} — ${d.count} ${d.count === 1 ? 'person' : 'people'}`} style={{
      width: '100%', height: '100%', boxSizing: 'border-box', borderRadius: 10, padding: '0 12px',
      display: 'flex', alignItems: 'center', justifyContent: 'center', gap: 8,
      background: '#FFF7ED', border: '1px solid #FDBA74', color: '#9A3412',
      fontSize: 12, fontWeight: 700, letterSpacing: '.04em', textTransform: 'uppercase',
    }}>
      <Handle type="target" position={Position.Top} isConnectable={false} style={{ opacity: 0, pointerEvents: 'none' }} />
      <span style={{ overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap' }}>{d.text}</span>
      <span style={{ fontWeight: 600, color: '#C2410C', flex: 'none' }}>{d.count}</span>
      <Handle type="source" position={Position.Bottom} isConnectable={false} style={{ opacity: 0, pointerEvents: 'none' }} />
    </div>
  )
}

/** Trunk-and-branch connector for a stacked team: down from the manager, left of the column, then into each card. */
function StackEdge({ id, sourceX, sourceY, targetX, targetY, style, markerEnd }: EdgeProps) {
  const trunk = targetX - 20
  const r = 8
  const down = sourceY + 22
  const path = targetY - r > down
    ? `M ${sourceX},${sourceY} V ${down - r} Q ${sourceX},${down} ${sourceX - Math.min(r, sourceX - trunk) },${down} H ${trunk + r} Q ${trunk},${down} ${trunk},${down + r} V ${targetY - r} Q ${trunk},${targetY} ${trunk + r},${targetY} H ${targetX}`
    : `M ${sourceX},${sourceY} V ${targetY} H ${targetX}`
  return <BaseEdge id={id} path={path} style={style} markerEnd={markerEnd} />
}

const nodeTypes = { person: PersonNode, label: LabelNode, dept: DeptNode }
const edgeTypes = { stack: StackEdge }
// Manager → employee: a clear grey line with a small arrowhead at the employee's card. The stroke keeps
// its width at any zoom (non-scaling-stroke in BASE_CSS), so lines stay visible when the chart is zoomed out.
const EDGE_COLOR = '#94a3b8'
const DEFAULT_EDGE = {
  style: { stroke: EDGE_COLOR, strokeWidth: 1.5 },
  pathOptions: { borderRadius: 12 },
  markerEnd: { type: MarkerType.ArrowClosed, width: 14, height: 14, color: EDGE_COLOR },
}

const ids = (set: Iterable<string>) => [...set]
const nodeSel = (keys: string[], tail = '') => keys.map((k) => `.org-scope .react-flow__node[data-id="${k}"]${tail}`).join(',')
const edgeSel = (keys: string[], tail = '') => keys.map((k) => `.org-scope .react-flow__edge[data-id="${k}"]${tail}`).join(',')

function highlightCss(h: Highlight, edges: Edge[]): string {
  const css: string[] = []
  const team = new Set<string>([...h.direct, ...h.indirect])
  const lit = new Set<string>([...team, ...h.chain])
  // A department box is lit when the line runs through it: lit manager above, lit person below.
  const throughDept = (on: Set<string>) => edges.forEach((e) => {
    if (isDeptKey(e.target) && on.has(e.source) && edges.some((x) => x.source === e.target && on.has(x.target))) on.add(e.target)
  })
  if (h.selected) {
    lit.add(h.selected)
    throughDept(lit)
    css.push('.org-scope .react-flow__node{opacity:.34}', '.org-scope .react-flow__edge{opacity:.2}')
    css.push(`${nodeSel(ids(lit))}{opacity:1}`)
    const litEdges = edges.filter((e) => lit.has(e.source) && lit.has(e.target))
    if (litEdges.length) css.push(`${edgeSel(litEdges.map((e) => e.id))}{opacity:1}`)
    const upper = new Set<string>([...h.chain, h.selected])
    throughDept(upper)
    const chainEdges = edges.filter((e) => upper.has(e.source) && upper.has(e.target))
    if (chainEdges.length) css.push(`${edgeSel(chainEdges.map((e) => e.id), ' path')}{stroke:#FF7A45!important;stroke-width:2!important}`)
    if (h.chain.size) css.push(`${nodeSel(ids(h.chain), ' .org-card')}{border-color:#FDBA74!important;background:#FFF7ED!important}`)
    if (h.indirect.size) css.push(`${nodeSel(ids(h.indirect), ' .org-card')}{background:#EFF6FF!important;border-color:#BFDBFE!important}`)
    if (h.direct.size) css.push(`${nodeSel(ids(h.direct), ' .org-card')}{box-shadow:0 0 0 2px #3B82F6!important;border-color:#3B82F6!important}`)
    css.push(`${nodeSel([h.selected], ' .org-card')}{box-shadow:0 0 0 2px #FF7A45,0 8px 22px rgba(255,122,69,.25)!important;border-color:#FF7A45!important}`)
  } else if (h.matches.size) {
    css.push('.org-scope .react-flow__node{opacity:.5}')
    css.push(`${nodeSel(ids(h.matches))}{opacity:1}`)
  }
  if (h.matches.size) {
    css.push(`${nodeSel(ids(h.matches), ' .org-card')}{box-shadow:0 0 0 3px rgba(250,204,21,.75)!important;border-color:#EAB308!important}`)
    if (h.currentMatch) css.push(`${nodeSel([h.currentMatch], ' .org-card')}{box-shadow:0 0 0 4px #EAB308,0 8px 22px rgba(234,179,8,.3)!important}`)
  }
  return css.join('\n')
}

// The app-wide rule 'img, svg { max-width: 100% }' (globals.css) squeezes React Flow's line layer — an SVG
// inside a zero-width box — to 0 px, and a zero-width SVG draws nothing: the manager lines vanished.
const BASE_CSS = `
.org-scope .react-flow__node{transition:opacity .15s ease}
.org-scope .org-card{transition:box-shadow .15s ease,background .15s ease,border-color .15s ease}
.org-scope .org-card:hover{border-color:rgba(15,23,42,.22)}
.org-scope .org-card:focus-visible{outline:2px solid #2563eb;outline-offset:2px}
.org-scope .react-flow__controls{border-radius:12px;overflow:hidden;box-shadow:0 1px 3px rgba(15,23,42,.12);border:1px solid rgba(15,23,42,.08)}
.org-scope .react-flow__controls-button{width:30px;height:30px;border-bottom:1px solid rgba(15,23,42,.06)}
.org-scope .react-flow__minimap{border-radius:12px;overflow:hidden;border:1px solid rgba(15,23,42,.08)}
.org-scope .react-flow__edge-path{vector-effect:non-scaling-stroke}
.org-scope .react-flow__edges svg{max-width:none}
`

interface Props {
  nodes: Node[]
  edges: Edge[]
  /** Changes when the view should be refitted (new view, filters, expand all…). */
  layoutKey: string
  highlight: Highlight
  /** Keep this card where it is on screen when the layout shifts (a team opened or closed). */
  anchor: { key: string; tick: number } | null
  center: { key: string; tick: number } | null
  height: number
  apiRef: React.MutableRefObject<CanvasApi | null>
  ariaLabel: string
}

function Inner({ nodes, edges, layoutKey, highlight, anchor, center, height, apiRef, ariaLabel }: Props) {
  const { fitView, getViewport, setViewport, setCenter, getZoom, getNodes } = useReactFlow()
  const wrapRef = useRef<HTMLDivElement>(null)
  const [rfNodes, setRfNodes, onNodesChange] = useNodesState<Node>(nodes)
  const prevPos = useRef(new Map<string, { x: number; y: number }>())
  const anchorDone = useRef(0)
  const centerDone = useRef(0)
  const nodesRef = useRef(nodes)
  const anchorRef = useRef(anchor)
  useEffect(() => {
    nodesRef.current = nodes
    anchorRef.current = anchor
  })
  const ctx = useOrgChart()

  useEffect(() => {
    // Anchor first (reads the old positions), then adopt the new layout.
    const next = new Map(nodes.map((n) => [n.id, n.position]))
    const anchor = anchorRef.current
    if (anchor && anchor.tick > anchorDone.current) {
      const a = prevPos.current.get(anchor.key)
      const b = next.get(anchor.key)
      if (a && b && (a.x !== b.x || a.y !== b.y)) {
        const vp = getViewport()
        setViewport({ x: vp.x - (b.x - a.x) * vp.zoom, y: vp.y - (b.y - a.y) * vp.zoom, zoom: vp.zoom })
      }
      anchorDone.current = anchor.tick
    }
    prevPos.current = next
    setRfNodes(nodes.map((n) => (n.type === 'person' ? { ...n, draggable: false } : n)))
  }, [nodes, getViewport, setViewport, setRfNodes])

  useEffect(() => {
    const t = setTimeout(() => fitView({ padding: 0.16, maxZoom: 1, duration: 300 }), 60)
    return () => clearTimeout(t)
  }, [layoutKey, fitView])

  useEffect(() => {
    if (!center || center.tick <= centerDone.current) return
    const n = nodesRef.current.find((x) => x.id === center.key)
    if (!n) return
    centerDone.current = center.tick
    setCenter(n.position.x + (n.width ?? CARD_W) / 2, n.position.y + (n.height ?? CARD_H) / 2, { zoom: Math.max(getZoom(), 0.9), duration: 450 })
  }, [center, nodes, setCenter, getZoom])

  useEffect(() => {
    apiRef.current = {
      fit: () => { fitView({ padding: 0.16, maxZoom: 1, duration: 300 }) },
      exportImage: async (format, meta) => {
        const el = wrapRef.current?.querySelector('.react-flow__viewport') as HTMLElement | null
        if (!el) throw new Error('The chart is not ready yet. Wait a moment and try again.')
        await exportChart({ viewportEl: el, nodes: getNodes(), format, meta })
      },
    }
    return () => { apiRef.current = null }
  }, [apiRef, fitView, getNodes])

  const css = useMemo(() => BASE_CSS + highlightCss(highlight, edges), [highlight, edges])

  return (
    <div
      ref={wrapRef}
      className="org-scope"
      role="region"
      aria-label={ariaLabel}
      style={{ position: 'relative', height, minHeight: 360, borderRadius: 16, overflow: 'hidden', border: '1px solid rgba(15,23,42,.08)', background: '#f7f8fa', flex: '1 1 auto', minWidth: 0 }}
    >
      <style>{css}</style>
      <ReactFlow
        nodes={rfNodes}
        edges={edges}
        onNodesChange={onNodesChange}
        nodeTypes={nodeTypes}
        edgeTypes={edgeTypes}
        defaultEdgeOptions={DEFAULT_EDGE}
        nodesDraggable={false}
        nodesConnectable={false}
        elementsSelectable={false}
        nodesFocusable={false}
        edgesFocusable={false}
        nodeDragThreshold={6}
        minZoom={0.08}
        maxZoom={1.75}
        zoomOnDoubleClick={false}
        onNodeClick={(_e, n) => { if (n.type === 'person') ctx.onSelect(n.id) }}
        onNodeDoubleClick={(_e, n) => { if (n.type === 'person') ctx.onToggle(n.id) }}
        fitView
        fitViewOptions={{ padding: 0.16, maxZoom: 1 }}
        // React Flow is MIT-licensed; the corner credit is optional (owner, 2026-12-04).
        proOptions={{ hideAttribution: true }}
        style={{ background: 'transparent' }}
      >
        <Background variant={BackgroundVariant.Dots} gap={22} size={1.2} color="#d9dee6" />
        <Controls showInteractive={false} position="bottom-left" />
        {rfNodes.length > 100 && <MiniMap pannable zoomable position="bottom-right" nodeColor="#cbd5e1" maskColor="rgba(247,248,250,.7)" style={{ width: 160, height: 100 }} />}
      </ReactFlow>
    </div>
  )
}

export default function OrgChartCanvas(props: Props) {
  return (
    <ReactFlowProvider>
      <Inner {...props} />
    </ReactFlowProvider>
  )
}
