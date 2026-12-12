'use client'

// The Org Chart screen: header, toolbar, the reporting tree and the right-hand
// panel. Owner, 2026-12-04: only the Hierarchy view stays (no positions, change
// requests, snapshots, Department or Directory view); a manager is changed on the
// employee record. The layout and highlight logic is in tree.ts / layout.ts; this
// file only holds the state and wires it.
import dynamic from 'next/dynamic'
import Link from 'next/link'
import { useCallback, useEffect, useLayoutEffect, useMemo, useRef, useState } from 'react'
import { useSearchParams } from 'next/navigation'
import type { Edge, Node } from '@xyflow/react'
import HrNav from '@/components/hr/HrNav'
import { ErrorBanner } from '@/components/hr/masters/masterUi'
import { smallSecondaryBtnStyle } from '@/components/shared/ui'
import { orgChartApi } from '@/lib/hrOrgChartApi'
import { INVALID_LINK, useRecordId } from '@/lib/recordRef'
import { extractErrorMessages } from '@/lib/validation'
import { TEXT } from '@/lib/theme'
import type { FilterField } from '@/components/shared/FilterMenu'
import { EMPTY_HIGHLIGHT, type CanvasApi, type Highlight } from './canvasTypes'
import { OrgChartContext, type OrgChartCtx } from './OrgChartContext'
import OrgChartHeader from './OrgChartHeader'
import OrgChartToolbar from './OrgChartToolbar'
import ProfilePanel from './ProfilePanel'
import { layoutHierarchy } from './layout'
import { preparePhotos } from './exportPhotos'
import {
  ancestorsOf, buildTree, computeKeep, computeVisible, descendantsOf, describeFilters, filtersActive, formatDMY, initialExpanded,
  isContractLabour, searchMatches, todayIST, withChildren,
} from './tree'
import { EMPTY_FILTERS, type OrgCan, type OrgFilters, type OrgGraph } from './types'

const OrgChartCanvas = dynamic(() => import('./OrgChartCanvas'), {
  ssr: false,
  loading: () => <CanvasSkeleton />,
})

function CanvasSkeleton() {
  return (
    <div role="status" aria-label="Loading the chart" style={{ flex: '1 1 auto', minHeight: 360, borderRadius: 16, border: '1px solid rgba(15,23,42,.08)', background: 'linear-gradient(90deg,#f3f4f6,#fafafa,#f3f4f6)', backgroundSize: '200% 100%', animation: 'orgSkeleton 1.4s ease-in-out infinite' }}>
      <style>{'@keyframes orgSkeleton{0%{background-position:200% 0}100%{background-position:-200% 0}}'}</style>
    </div>
  )
}

const NO_ACCESS: OrgCan = { manage_positions: false, propose: false, approve: false, export: false, view_log: false, view_snapshots: false, create_snapshot: false, view_hr_extras: false }

function useNarrow(): boolean {
  const [narrow, setNarrow] = useState(false)
  useEffect(() => {
    const mq = window.matchMedia('(max-width: 899px)')
    const on = () => setNarrow(mq.matches)
    on()
    mq.addEventListener('change', on)
    return () => mq.removeEventListener('change', on)
  }, [])
  return narrow
}

/** Height that ends the chart at the bottom of the scrolling area, so the page itself does not scroll. */
function useFitHeight(ref: React.RefObject<HTMLElement | null>): number {
  const [h, setH] = useState(560)
  const fit = useCallback(() => {
    const el = ref.current
    if (!el) return
    const main = el.closest('main')
    let next: number
    if (window.innerWidth < 900) next = Math.max(480, Math.round(window.innerHeight * 0.72))
    else if (main) {
      const top = el.getBoundingClientRect().top - main.getBoundingClientRect().top + main.scrollTop
      const pad = parseFloat(getComputedStyle(main).paddingBottom) || 0
      next = Math.max(420, Math.floor(main.clientHeight - top - pad))
    } else next = Math.max(420, window.innerHeight - el.getBoundingClientRect().top - 24)
    setH((cur) => (Math.abs(cur - next) > 1 ? next : cur))
  }, [ref])
  useLayoutEffect(() => { fit() })
  useEffect(() => {
    window.addEventListener('resize', fit)
    return () => window.removeEventListener('resize', fit)
  }, [fit])
  return h
}

const nextFrames = (n: number) => new Promise<void>((resolve) => {
  const step = (left: number) => (left <= 0 ? resolve() : requestAnimationFrame(() => step(left - 1)))
  step(n)
})

const checkRow: React.CSSProperties = { display: 'flex', alignItems: 'center', gap: 8, fontSize: 13, color: '#334155', cursor: 'pointer' }

export default function OrgChartApp() {
  const search = useSearchParams()
  const personRef = search.get('person')
  const personKind = search.get('kind') === 'u' ? 'u' : 'p'
  const { id: personId, error: personLinkError } = useRecordId(personRef)

  // ---- Data -------------------------------------------------------------------
  const [graph, setGraph] = useState<OrgGraph | null>(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string[]>([])
  const [includeWorkers, setIncludeWorkers] = useState(false)

  // The first load shows the skeleton; later loads (contract labour switch) refresh quietly.
  const load = useCallback(() => {
    orgChartApi.graph({ includeWorkers })
      .then((g) => { setGraph(g); setError([]) })
      .catch((err) => setError(extractErrorMessages(err, "Couldn't load the org chart.")))
      .finally(() => setLoading(false))
  }, [includeWorkers])
  useEffect(() => { load() }, [load])

  const can: OrgCan = graph?.can ?? NO_ACCESS

  // ---- View state -------------------------------------------------------------
  const [q, setQ] = useState('')
  const [matchIdx, setMatchIdx] = useState(0)
  const [filters, setFilters] = useState<OrgFilters>(EMPTY_FILTERS)
  const [expandedPick, setExpandedPick] = useState<Set<string> | null>(null)
  const [focus, setFocus] = useState<string | null>(null)
  const [pickedKey, setSelectedKey] = useState<string | null | undefined>(undefined)
  const [bump, setBump] = useState(0)
  const [anchor, setAnchor] = useState<{ key: string; tick: number } | null>(null)
  const [center, setCenter] = useState<{ key: string; tick: number } | null>(null)
  const tick = useRef(0)
  const [notice, setNotice] = useState<{ tone: 'error' | 'ok' | 'info'; text: string } | null>(null)
  const [exporting, setExporting] = useState(false)
  const [photoOverride, setPhotoOverride] = useState<Map<string, string | null> | null>(null)
  const apiRef = useRef<CanvasApi | null>(null)
  const areaRef = useRef<HTMLDivElement>(null)
  const height = useFitHeight(areaRef)
  const narrow = useNarrow()

  useEffect(() => {
    if (!notice || notice.tone === 'error') return
    const t = setTimeout(() => setNotice(null), 7000)
    return () => clearTimeout(t)
  }, [notice])

  // ---- Derived ----------------------------------------------------------------
  const nodes = useMemo(() => {
    // The reporting line is each card's manager_key; the edge list is only a fallback for cards that lack it.
    const viaEdge = new Map((graph?.edges ?? []).map((e) => [e.target, e.source]))
    return (graph?.nodes ?? [])
      .filter((n) => n.kind === 'person' && (includeWorkers || !isContractLabour(n)))
      .map((n) => (n.manager_key || !viaEdge.has(n.key) ? n : { ...n, manager_key: viaEdge.get(n.key) }))
  }, [graph, includeWorkers])
  const tree = useMemo(() => buildTree(nodes), [nodes])
  const treeRef = useRef(tree)
  const keep = useMemo(() => computeKeep(tree, filters), [tree, filters])
  const matches = useMemo(() => searchMatches(nodes, q).sort((a, b) => (tree.level.get(a) ?? 0) - (tree.level.get(b) ?? 0) || (tree.byKey.get(a)?.name || '').localeCompare(tree.byKey.get(b)?.name || '')), [nodes, q, tree])
  const matchSet = useMemo(() => new Set(matches), [matches])
  const currentMatch = matches.length ? matches[Math.min(matchIdx, matches.length - 1)] : null

  const expanded = useMemo(() => expandedPick ?? initialExpanded(tree, 1), [expandedPick, tree])
  const setExpanded = useCallback((fn: Set<string> | ((prev: Set<string>) => Set<string>)) => {
    setExpandedPick((prev) => {
      const base = prev ?? initialExpanded(treeRef.current, 1)
      return typeof fn === 'function' ? fn(base) : fn
    })
  }, [])

  const noLines = useMemo(() => tree.roots.filter((r) => tree.byKey.get(r)?.kind === 'person' && !(tree.children.get(r) || []).length), [tree])
  const allStandalone = tree.roots.length > 0 && noLines.length === tree.roots.length

  const effectiveExpanded = useMemo(() => {
    if (!matches.length) return expanded
    const s = new Set(expanded)
    matches.forEach((m) => ancestorsOf(tree, m).forEach((a) => s.add(a)))
    return s
  }, [expanded, matches, tree])

  const visible = useMemo(
    () => computeVisible(tree, { expanded: effectiveExpanded, keep, focus, showStandalone: allStandalone }),
    [tree, effectiveExpanded, keep, focus, allStandalone],
  )
  const hier = useMemo(() => layoutHierarchy(tree, visible, effectiveExpanded, keep), [tree, visible, effectiveExpanded, keep])

  const deepKey = personId ? `${personKind}${personId}` : null
  const deepFound = !!(deepKey && graph && tree.byKey.has(deepKey))
  const deepMissing = !!(deepKey && graph && !tree.byKey.has(deepKey))
  const [deepDismissed, setDeepDismissed] = useState(false)
  const selectedKey = pickedKey !== undefined ? pickedKey : deepFound ? deepKey : null
  const selectedNode = selectedKey ? tree.byKey.get(selectedKey) ?? null : null

  const highlight: Highlight = useMemo(() => {
    if (!selectedNode) return { ...EMPTY_HIGHLIGHT, matches: matchSet, currentMatch }
    const k = selectedNode.key
    const direct = new Set(tree.children.get(k) || [])
    const indirect = descendantsOf(tree, k)
    direct.forEach((d) => indirect.delete(d))
    return { selected: k, chain: new Set(ancestorsOf(tree, k)), direct, indirect, matches: matchSet, currentMatch }
  }, [selectedNode, tree, matchSet, currentMatch])

  const graphNodes: Node[] = hier.nodes
  const graphEdges: Edge[] = hier.edges

  const layoutKey = `${JSON.stringify(filters)}|${focus ?? ''}|${bump}|${includeWorkers}|${graph?.generated_at ?? ''}`

  // ---- Actions ----------------------------------------------------------------
  const keepRef = useRef(keep)
  useEffect(() => {
    treeRef.current = tree
    keepRef.current = keep
  })

  const centerOn = useCallback((key: string) => {
    tick.current += 1
    setCenter({ key, tick: tick.current })
  }, [])

  const select = useCallback((key: string, centerIt: boolean) => {
    setSelectedKey(key)
    if (!centerIt) return
    const anc = ancestorsOf(treeRef.current, key)
    setExpanded((prev) => (anc.every((a) => prev.has(a)) ? prev : new Set([...prev, ...anc])))
    // Wait one frame so a team opened just now is laid out before we move there.
    requestAnimationFrame(() => centerOn(key))
  }, [centerOn, setExpanded])

  const toggle = useCallback((key: string) => {
    if (keepRef.current) { setNotice({ tone: 'info', text: 'Teams stay open while a filter is on. Clear the filter to open or close a team.' }); return }
    setExpanded((prev) => {
      const s = new Set(prev)
      if (s.has(key)) s.delete(key)
      else s.add(key)
      return s
    })
    tick.current += 1
    setAnchor({ key, tick: tick.current })
  }, [setExpanded])

  // The biggest top-level tree is the company head; every other top-level person has no manager set.
  const noManager = useMemo(() => {
    const main = tree.roots.reduce<string | null>((best, k) => (best == null || (tree.total.get(k) ?? 0) > (tree.total.get(best) ?? 0) ? k : best), null)
    return new Set(tree.roots.filter((k) => k !== main && !k.startsWith('v')))
  }, [tree])
  const ctx: OrgChartCtx = useMemo(() => ({
    nodes: tree.byKey, direct: tree.direct, total: tree.total, photoOverride, noManager,
    onSelect: (key) => select(key, false), onToggle: toggle,
  }), [tree, photoOverride, noManager, select, toggle])

  const expandAll = () => { setExpanded(withChildren(tree)); setBump((b) => b + 1) }
  const collapseAll = () => { setExpanded(initialExpanded(tree, 1)); setBump((b) => b + 1) }
  const expandLevel = (level: number) => { setExpanded(initialExpanded(tree, Math.max(1, level - 1))); setBump((b) => b + 1) }

  const stepMatch = (dir: 1 | -1) => {
    if (!matches.length) return
    const next = (Math.min(matchIdx, matches.length - 1) + dir + matches.length) % matches.length
    setMatchIdx(next)
    centerOn(matches[next])
  }
  const onSearch = (v: string) => {
    setQ(v)
    setMatchIdx(0)
    if (!v.trim()) return
    const m = searchMatches(nodes, v)
    if (m.length) {
      const first = [...m].sort((a, b) => (tree.level.get(a) ?? 0) - (tree.level.get(b) ?? 0))[0]
      // The matching cards open on the next render; centre after that.
      setTimeout(() => centerOn(first), 80)
    }
  }

  const clearAll = () => { setFilters(EMPTY_FILTERS); setIncludeWorkers(false) }

  const doExport = async (format: 'png' | 'pdf') => {
    if (!graph || !apiRef.current) return
    setExporting(true); setNotice(null)
    try {
      const withPhoto = nodes.filter((n) => n.photo_url).map((n) => ({ key: n.key, url: n.photo_url as string }))
      setPhotoOverride(await preparePhotos(withPhoto))
      await nextFrames(3)
      const stamp = todayIST()
      await apiRef.current.exportImage(format, {
        orgName: graph.org.name || 'Organisation',
        viewLabel: focus && tree.byKey.get(focus) ? `Hierarchy · team of ${tree.byKey.get(focus)?.name}` : 'Hierarchy',
        asOfText: `As of ${formatDMY(graph.as_of_date)}`,
        filterText: describeFilters(filters, q, includeWorkers),
        fileBase: `org-chart-${stamp}`,
      })
      try {
        await orgChartApi.logExport({ format, view: 'hierarchy', node_count: graphNodes.filter((n) => n.type === 'person').length })
      } catch (err) {
        setNotice({ tone: 'info', text: `The file was saved, but the export could not be recorded: ${extractErrorMessages(err, 'unknown reason')[0]}` })
      }
    } catch (err) {
      const msg = err instanceof Error && !('response' in err) ? err.message : extractErrorMessages(err, 'Could not export the chart.')[0]
      setNotice({ tone: 'error', text: msg })
    } finally {
      setPhotoOverride(null)
      setExporting(false)
    }
  }

  // Deep link ?person=<signed ref>&kind=p|u: the card is selected (derived above); open its managers and move there once.
  const deepDone = useRef(false)
  useEffect(() => {
    if (deepDone.current || !deepFound || !deepKey) return
    const raf = requestAnimationFrame(() => {
      if (deepDone.current) return
      deepDone.current = true
      const anc = ancestorsOf(treeRef.current, deepKey)
      setExpanded((prev) => (anc.every((a) => prev.has(a)) ? prev : new Set([...prev, ...anc])))
      requestAnimationFrame(() => centerOn(deepKey))
    })
    return () => cancelAnimationFrame(raf)
  }, [deepFound, deepKey, centerOn, setExpanded])

  // No count chips in the header (owner, 2026-12-04); "No reporting line" and contract labour stay in Filter.

  // ---- Filter menu ------------------------------------------------------------
  const departmentsList = useMemo(() => [...new Set(nodes.map((n) => n.department).filter(Boolean) as string[])].sort(), [nodes])
  const plantsList = useMemo(() => [...new Set(nodes.map((n) => n.branch).filter(Boolean) as string[])].sort(), [nodes])
  const filterFields: FilterField[] = [
    { key: 'department', label: 'Department', value: filters.department, options: departmentsList.map((d) => ({ value: d, label: d })), allLabel: 'All departments' },
    { key: 'branch', label: 'Plant', value: filters.branch, options: plantsList.map((d) => ({ value: d, label: d })), allLabel: 'All plants' },
  ]
  const extraActive = (includeWorkers ? 1 : 0) + (filters.noLine ? 1 : 0)
  const filterChildren = (
    <div style={{ display: 'flex', flexDirection: 'column', gap: 8, paddingTop: 2 }}>
      <label style={checkRow}><input type="checkbox" checked={filters.noLine} onChange={(e) => setFilters((f) => ({ ...f, noLine: e.target.checked }))} />Only people with no reporting line</label>
      <label style={checkRow}><input type="checkbox" checked={includeWorkers} onChange={(e) => setIncludeWorkers(e.target.checked)} />Include contract labour</label>
    </div>
  )

  // ---- Render -----------------------------------------------------------------
  const subtitle = graph ? [graph.org.name || 'Organisation', `As of ${formatDMY(graph.as_of_date)}`, graph.org.fy_label].filter(Boolean).join(' · ') : 'Who reports to whom, from each person’s reporting manager.'
  const filtered = filtersActive(filters)
  const emptyChart = !loading && graph && nodes.length === 0 && !error.length
  const noticeColors = notice?.tone === 'error' ? { bg: '#fef2f2', bd: '#fecaca', fg: '#991b1b' } : notice?.tone === 'ok' ? { bg: '#f0fdf4', bd: '#bbf7d0', fg: '#166534' } : { bg: '#eff6ff', bd: '#bfdbfe', fg: '#1e3a8a' }

  return (
    <div>
      <HrNav />
      <OrgChartHeader title="Org Chart" subtitle={subtitle} />
      {personLinkError && personRef && <ErrorBanner errors={[INVALID_LINK]} />}
      {deepMissing && !deepDismissed && (
        <div role="status" style={{ display: 'flex', gap: 12, alignItems: 'center', justifyContent: 'space-between', padding: '9px 14px', marginBottom: 12, borderRadius: 10, background: '#eff6ff', border: '1px solid #bfdbfe', color: '#1e3a8a', fontSize: 13 }}>
          <span>That person is not on the chart. They may have left, or be contract labour (switch on &quot;Include contract labour&quot; in Filter).</span>
          <button type="button" onClick={() => setDeepDismissed(true)} style={smallSecondaryBtnStyle}>Dismiss</button>
        </div>
      )}
      <ErrorBanner errors={error} />
      {error.length > 0 && <div style={{ marginBottom: 12 }}><button type="button" style={smallSecondaryBtnStyle} onClick={() => load()}>Try again</button></div>}

      <OrgChartToolbar
        search={q} onSearch={onSearch} matchCount={matches.length} matchIndex={Math.min(matchIdx, Math.max(matches.length - 1, 0))} onStep={stepMatch}
        filterFields={filterFields}
        onFilterChange={(key, value) => setFilters((f) => ({ ...f, [key]: value }))}
        onFilterClear={clearAll}
        extraActive={extraActive}
        filterChildren={filterChildren}
        canExport={can.export}
        exporting={exporting}
        onExport={doExport}
        maxLevel={tree.maxLevel}
        onExpandAll={expandAll} onCollapse={collapseAll} onExpandLevel={expandLevel}
        focusName={focus ? tree.byKey.get(focus)?.name ?? null : null}
        onClearFocus={() => { setFocus(null); setBump((b) => b + 1) }}
      />

      {allStandalone && nodes.length > 0 && !error.length && (
        <div role="status" style={{ padding: '9px 14px', marginBottom: 12, borderRadius: 10, background: '#fffbeb', border: '1px solid #fde68a', color: '#92400e', fontSize: 13 }}>
          No reporting lines are set yet. {can.view_hr_extras ? <>Set each person&apos;s Reporting Manager on their HR profile (<Link href="/dashboard/hr/employees" style={{ color: '#92400e', fontWeight: 600 }}>Employees</Link>) to build the chart.</> : 'HR sets reporting managers on employee profiles.'}
        </div>
      )}

      <div ref={areaRef} data-tour="hr-org-canvas" style={{ position: 'relative', display: 'flex', gap: 12, alignItems: 'stretch', height }}>
        {notice && (
          <div role={notice.tone === 'error' ? 'alert' : 'status'} style={{ position: 'absolute', top: 10, left: '50%', transform: 'translateX(-50%)', zIndex: 8, maxWidth: 'min(640px, calc(100% - 24px))', display: 'flex', gap: 12, alignItems: 'flex-start', padding: '9px 14px', borderRadius: 10, background: noticeColors.bg, border: `1px solid ${noticeColors.bd}`, color: noticeColors.fg, fontSize: 13, boxShadow: '0 6px 18px rgba(15,23,42,.12)' }}>
            <span style={{ flex: 1 }}>{notice.text}</span>
            <button type="button" onClick={() => setNotice(null)} style={{ ...smallSecondaryBtnStyle, flex: 'none' }}>Dismiss</button>
          </div>
        )}

        {loading && !graph && <CanvasSkeleton />}
        {emptyChart && (
          <div style={{ flex: '1 1 auto', display: 'flex', alignItems: 'center', justifyContent: 'center', borderRadius: 16, border: '1px solid rgba(15,23,42,.08)', background: '#f7f8fa', color: TEXT.muted, fontSize: 14 }}>No people to show yet.</div>
        )}
        {!loading && !graph && error.length > 0 && <div style={{ flex: '1 1 auto' }} />}

        {graph && nodes.length > 0 && (
          <OrgChartContext.Provider value={ctx}>
            {graphNodes.length === 0 ? (
              <div style={{ flex: '1 1 auto', display: 'flex', flexDirection: 'column', gap: 10, alignItems: 'center', justifyContent: 'center', borderRadius: 16, border: '1px solid rgba(15,23,42,.08)', background: '#f7f8fa', color: TEXT.muted, fontSize: 14 }}>
                <span>Nobody matches the filters.</span>
                {filtered && <button type="button" style={smallSecondaryBtnStyle} onClick={clearAll}>Clear filters</button>}
              </div>
            ) : (
              <OrgChartCanvas
                nodes={graphNodes} edges={graphEdges} layoutKey={layoutKey} highlight={highlight}
                anchor={anchor} center={center} height={height} apiRef={apiRef}
                ariaLabel="Organisation chart by reporting line"
              />
            )}
          </OrgChartContext.Provider>
        )}

        {selectedNode && graph && (
          <ProfilePanel
            node={selectedNode} tree={tree} can={can} overlay={narrow}
            onClose={() => setSelectedKey(null)}
            onSelect={(k) => select(k, true)}
            onFocusTeam={(k) => { setFocus(k); setExpanded((p) => new Set([...p, k])); setBump((b) => b + 1) }}
          />
        )}
      </div>
    </div>
  )
}
