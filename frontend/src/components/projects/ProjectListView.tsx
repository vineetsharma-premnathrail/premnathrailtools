'use client'

import FilterMenu from '@/components/shared/FilterMenu'
import { Suspense, useEffect, useMemo, useState } from 'react'
import Link from 'next/link'
import { useRouter, useSearchParams } from 'next/navigation'
import { erpApi, projectsApi } from '@/lib/api'
import { Project, ServiceRequest } from '@/types'
import { TEXT } from '@/lib/theme'
import { formatDate } from '@/lib/format'
import { extractErrorMessages } from '@/lib/validation'
import { recordPath } from '@/lib/recordRef'
import RecordLink, { CUSTOMER_PAGE } from './RecordLink'
import { useCan } from '@/lib/permissions'
import ScopeNote from '@/components/shared/ScopeNote'
import { useVisibility } from '@/lib/visibility'
import { VisTd, VisTh } from '@/lib/visibilityComponents'
import { sampleMachines, sampleProjects } from '@/lib/projectsPreviewSamples'
import BulkImportDialog from '@/components/erp/BulkImportDialog'
import ExportDialog from '@/components/erp/ExportDialog'
import {
  ErrorBanner, PROJECT_LABELS, LIFECYCLE_FINISHED, LIFECYCLE_HEX, LIFECYCLE_LABELS, LIFECYCLE_ORDER, StagePills,
  inputStyle, linkBtn, sectionStyle, tdStyle, thStyle,
} from '@/components/projects/work/pmUi'
import { isMainProject, PmProjectX } from '@/components/projects/main/types'
import { Pill, RowCount, Section, StatChip, TableScroll, secondaryBtnStyle } from '@/components/shared/ui'
import { BarChart, PieChart } from '@/components/shared/charts'

/** One table for every project: Project Management projects and past machines
 * (PEW serials) that have no project, in project-number order. A machine that
 * belongs to a project is shown through its project row, not twice. */
export default function ProjectListView({ showProjects, showMachines }: { showProjects: boolean; showMachines: boolean }) {
  return <Suspense fallback={null}><ProjectListViewInner showProjects={showProjects} showMachines={showMachines} /></Suspense>
}

type Row =
  | { kind: 'project'; key: string; code: string; p: PmProjectX }
  | { kind: 'machine'; key: string; code: string; m: Project }

// Columns of the table; the ones in HIDEABLE can be hidden per role (Visibility, core/features/projects.py).
// The project number and the stage always show.
// The 12 columns of the old Service machine list are back (owner, 2026-11-23), plus Stage.
// A project row takes the machine columns from the machine(s) linked to it.
const COLUMNS: { key: string; label: string }[] = [
  { key: 'code', label: 'Project No.' }, { key: 'serial', label: 'Serial No.' }, { key: 'name', label: 'Project / Model' },
  { key: 'machine_type', label: 'Machine Type' }, { key: 'application_type', label: 'Application Type' },
  { key: 'client', label: 'Client' }, { key: 'site', label: 'Site' }, { key: 'year_mfg', label: 'Year of Mfg.' },
  { key: 'closing_dispatch', label: 'Dispatch Date' }, { key: 'commissioning', label: 'Commissioning Date' },
  { key: 'status', label: 'Status' }, { key: 'stage', label: 'Stage' }, { key: 'srs', label: 'SRs' }, { key: 'warranty', label: 'Warranty' },
]
// The shared header style is already sticky; headers stay on one row in the wide table.
const stickyTh: React.CSSProperties = { ...thStyle, whiteSpace: 'nowrap' }
const HIDEABLE = new Set(['serial', 'machine_type', 'application_type', 'client', 'site', 'year_mfg', 'closing_dispatch', 'commissioning', 'status', 'srs', 'warranty'])

const isMainRow = (r: Row) => r.kind === 'project' && isMainProject(r.p)
const machineStatusLabel = (st?: string | null) => (st ? st.replace(/_/g, ' ').replace(/^\w/, (c) => c.toUpperCase()) : '—')
const warrantyLabel = (m?: Project) => (!m || !m.warranty_start_date || !m.warranty_end_date ? 'No' : `${formatDate(m.warranty_start_date)} → ${formatDate(m.warranty_end_date)}`)
/** Distinct non-empty values, comma-joined (a project with several Units shows each). */
const joined = (vals: (string | null | undefined)[]) => Array.from(new Set(vals.filter((v): v is string => !!v && !!String(v).trim()))).join(', ') || '—'

function addDaysIso(days: number) {
  const t = new Date(); t.setDate(t.getDate() + days)
  return `${t.getFullYear()}-${String(t.getMonth() + 1).padStart(2, '0')}-${String(t.getDate()).padStart(2, '0')}`
}

/** PEW number first, then letter suffixes (A, B ...) before numeric ones (1, 2 ...); non-PEW codes last.
 * Main projects (MP-2026-01 ...) are listed first, in number order, so each programme sits above its sub projects. */
function compareCode(a: string, b: string): number {
  const am = /^MP-/i.test((a || '').trim()), bm = /^MP-/i.test((b || '').trim())
  if (am !== bm) return am ? -1 : 1
  if (am && bm) return a.localeCompare(b, undefined, { numeric: true, sensitivity: 'base' })
  const key = (s: string): [number, string] => {
    const m = /^PEW-(\d+)-?(.*)$/i.exec((s || '').trim())
    return m ? [Number(m[1]), m[2].toUpperCase()] : [Number.MAX_SAFE_INTEGER, (s || '').trim()]
  }
  const [an, ar] = key(a), [bn, br] = key(b)
  if (an !== bn) return an - bn
  if (ar === br) return 0
  if (!ar) return -1
  if (!br) return 1
  const ad = /^\d/.test(ar), bd = /^\d/.test(br)
  if (ad !== bd) return ad ? 1 : -1
  return ar.localeCompare(br, undefined, { numeric: true, sensitivity: 'base' })
}

function ProjectListViewInner({ showProjects, showMachines }: { showProjects: boolean; showMachines: boolean }) {
  const router = useRouter()
  const { can, canFeature } = useCan()
  const vis = useVisibility('projects:all_projects')
  // Warranty dates follow the same feature tick as the machine page's Warranty & AMC block.
  const seeWarranty = vis.preview || canFeature('projects', 'all_projects', 'warranty', 'view')
  // The preview draws every column (hidden ones dimmed, with a toggle); normal use drops the hidden ones.
  const showCol = (key: string) => (key !== 'warranty' || seeWarranty) && (!HIDEABLE.has(key) || vis.preview || vis.showColumn('all_projects', key))
  const columns = COLUMNS.filter((c) => showCol(c.key))
  const canExport = showMachines && can('projects', 'all_projects', 'export')
  // The Import tick alone decides (owner, 2026-11-14).
  const canImport = showMachines && can('projects', 'all_projects', 'import') && can('projects', 'all_projects', 'create') // the sheet registers new machines, so the server also needs Create
  // ?due=soon | passed comes from the Projects Dashboard KPI cards (closing date filter).
  const due = useSearchParams().get('due')
  // Role editor preview: made-up rows, nothing is loaded.
  const [projects, setProjects] = useState<PmProjectX[]>(() => (vis.preview ? sampleProjects : []))
  const [machines, setMachines] = useState<Project[]>(() => (vis.preview ? sampleMachines : []))
  const [status, setStatus] = useState('')
  const [stage, setStage] = useState('')
  // '' = every project; 'active' = every stage except Delivered / Closed / Cancelled (the Active count chip).
  const [scope, setScope] = useState<'' | 'active'>('')
  // The "Main projects" count chip: only main projects (each opens to its sub projects).
  const [onlyMain, setOnlyMain] = useState(false)
  // Main projects whose sub projects are shown under them (▸ / ▾).
  const [expanded, setExpanded] = useState<Set<number>>(new Set())
  const [search, setSearch] = useState('')
  const [loading, setLoading] = useState(!vis.preview)
  const [error, setError] = useState<string | string[]>('')
  const [reloadKey, setReloadKey] = useState(0)
  // Service Requests per machine id; null = not loaded (no Service Requests access) and the SRs column shows "—".
  const [srCount, setSrCount] = useState<Map<number, number> | null>(null)
  const [showImport, setShowImport] = useState(false)
  const [showExport, setShowExport] = useState(false)

  useEffect(() => {
    if (vis.preview) return
    Promise.all([
      showProjects ? projectsApi.list({}) : Promise.resolve([]),
      showMachines ? erpApi.listProjects({ limit: 10000 }) : Promise.resolve([]),
    ])
      .then(([p, m]) => { setProjects(Array.isArray(p) ? p : []); setMachines(Array.isArray(m) ? m : []); setError('') })
      .catch((err) => setError(extractErrorMessages(err, 'Failed to load projects. Check your connection and reload the page.')))
      .finally(() => setLoading(false))
  }, [showProjects, showMachines, reloadKey, vis.preview])

  useEffect(() => {
    if (vis.preview) return
    let cancelled = false
    ;(async () => {
      // The list endpoint returns at most 1000 per call, so page through all of them.
      const counts = new Map<number, number>()
      for (let skip = 0; skip < 50000; skip += 1000) {
        const page: ServiceRequest[] = await erpApi.listServiceRequests({ limit: 1000, skip })
        for (const sr of page) counts.set(sr.project_id, (counts.get(sr.project_id) || 0) + 1)
        if (page.length < 1000) break
      }
      if (!cancelled) setSrCount(counts)
    })().catch(() => { if (!cancelled) setSrCount(null) })
    return () => { cancelled = true }
  }, [reloadKey, vis.preview])

  /** Machines linked to each PM project (a project with Units can have several). */
  const machinesByProject = useMemo(() => {
    const map = new Map<number, Project[]>()
    for (const m of machines) if (m.pm_project_id) map.set(m.pm_project_id, [...(map.get(m.pm_project_id) || []), m])
    for (const list of map.values()) list.sort((a, b) => compareCode(a.serial_number, b.serial_number))
    return map
  }, [machines])

  const toggle = (id: number) => setExpanded((cur) => { const n = new Set(cur); if (n.has(id)) n.delete(id); else n.add(id); return n })

  /** A main project: no machine columns of its own; the stage cell shows how many of its sub projects are delivered. */
  const renderMainRow = (p: PmProjectX, key: string) => {
    const open = expanded.has(p.id)
    const subs = p.sub_count ?? 0
    const dash = <span style={{ color: TEXT.muted }}>—</span>
    return (
      <tr key={key} onClick={() => router.push(recordPath('/dashboard/projects', p))} style={{ cursor: 'pointer', background: 'rgba(99,102,241,0.05)' }}>
        <td style={{ ...tdStyle, fontWeight: 700, whiteSpace: 'nowrap' }}>
          <button type="button" aria-expanded={open} aria-label={`${open ? 'Hide' : 'Show'} the sub projects of ${p.project_code}`} title={subs === 0 ? 'No sub projects yet' : open ? 'Hide sub projects' : 'Show sub projects'}
            onClick={(e) => { e.stopPropagation(); toggle(p.id) }} style={{ ...linkBtn('#4f46e5'), width: 22, marginRight: 4 }}>{open ? '▾' : '▸'}</button>
          {p.project_code} <Pill label="Main" hex="#6366f1" title="Main project: groups sub projects" />
        </td>
        <VisTd vis={vis} table="all_projects" k="serial" style={tdStyle}>{dash}</VisTd>
        <td style={tdStyle}>{p.name}<div style={{ fontSize: 11.5, color: TEXT.muted }}>{subs === 0 ? 'No sub projects yet' : `${subs} sub project${subs === 1 ? '' : 's'}`}</div></td>
        <VisTd vis={vis} table="all_projects" k="machine_type" style={tdStyle}>{dash}</VisTd>
        <VisTd vis={vis} table="all_projects" k="application_type" style={tdStyle}>{dash}</VisTd>
        <VisTd vis={vis} table="all_projects" k="client" style={tdStyle}>{p.client_name || '—'}</VisTd>
        <VisTd vis={vis} table="all_projects" k="site" style={tdStyle}>{dash}</VisTd>
        <VisTd vis={vis} table="all_projects" k="year_mfg" style={tdStyle}>{dash}</VisTd>
        <VisTd vis={vis} table="all_projects" k="closing_dispatch" style={{ ...tdStyle, whiteSpace: 'nowrap' }}>
          {p.target_handover_date ? <span title="Latest target date of its sub projects" style={{ color: TEXT.muted }}>Target {formatDate(p.target_handover_date)}</span> : '—'}
        </VisTd>
        <VisTd vis={vis} table="all_projects" k="commissioning" style={tdStyle}>{dash}</VisTd>
        <VisTd vis={vis} table="all_projects" k="status" style={{ ...tdStyle, whiteSpace: 'nowrap' }}>{PROJECT_LABELS[p.status] || machineStatusLabel(p.status)}</VisTd>
        <td style={tdStyle}>{p.lifecycle_stage_label ? <Pill label={p.lifecycle_stage_label} hex="#6366f1" title="Sub projects delivered" /> : dash}</td>
        <VisTd vis={vis} table="all_projects" k="srs" style={tdStyle}>{dash}</VisTd>
        {seeWarranty && <VisTd vis={vis} table="all_projects" k="warranty" style={tdStyle}>{dash}</VisTd>}
      </tr>
    )
  }

  /** depth 1 = a sub project shown under its main (indented); `inMain` = a sub shown flat in a search, naming its main. */
  const renderProjectRow = (p: PmProjectX, key: string, depth = 0, inMain = false) => {
    if (isMainProject(p)) return renderMainRow(p, key)
    const ms = machinesByProject.get(p.id) || []
    const m0 = ms[0]
    const srs = srCount ? ms.reduce((n, m) => n + (srCount.get(m.id) || 0), 0) : null
    const dispatch = ms.map((m) => m.delivery_date).filter((d): d is string => !!d).sort()[0]
    const models = joined(ms.map((m) => m.model_name))
    return (
      <tr key={key} onClick={() => router.push(recordPath('/dashboard/projects', p))} style={{ cursor: 'pointer' }}>
        <td style={{ ...tdStyle, fontWeight: 700, whiteSpace: 'nowrap', paddingLeft: depth ? 40 : undefined }}>
          {depth > 0 && <span aria-hidden="true" style={{ color: TEXT.muted, marginRight: 6 }}>↳</span>}
          {p.project_code}
          {inMain && p.parent_project_code && <div style={{ fontSize: 11, fontWeight: 500, color: TEXT.muted }}>in {p.parent_project_code}</div>}
        </td>
        <VisTd vis={vis} table="all_projects" k="serial" style={tdStyle}>{joined(ms.map((m) => m.serial_number))}</VisTd>
        <td style={tdStyle}>{p.name}{models !== '—' && models !== p.name && <div style={{ fontSize: 11.5, color: TEXT.muted }}>{models}</div>}</td>
        <VisTd vis={vis} table="all_projects" k="machine_type" style={tdStyle}>{joined(ms.map((m) => m.machine_type))}</VisTd>
        <VisTd vis={vis} table="all_projects" k="application_type" style={tdStyle}>{joined(ms.map((m) => m.application_type))}</VisTd>
        <VisTd vis={vis} table="all_projects" k="client" style={tdStyle}>{p.client_name || m0?.client_company || '—'}</VisTd>
        <VisTd vis={vis} table="all_projects" k="site" style={tdStyle}>{joined(ms.map((m) => m.site_name))}</VisTd>
        <VisTd vis={vis} table="all_projects" k="year_mfg" style={{ ...tdStyle, whiteSpace: 'nowrap' }}>{joined(ms.map((m) => m.year_of_manufacture))}</VisTd>
        <VisTd vis={vis} table="all_projects" k="closing_dispatch" style={{ ...tdStyle, whiteSpace: 'nowrap' }}>
          {dispatch ? formatDate(dispatch) : p.target_handover_date ? <span title="Target handover date — not dispatched yet" style={{ color: TEXT.muted }}>Target {formatDate(p.target_handover_date)}</span> : '—'}
        </VisTd>
        <VisTd vis={vis} table="all_projects" k="commissioning" style={{ ...tdStyle, whiteSpace: 'nowrap' }}>{m0?.commissioning_date ? formatDate(m0.commissioning_date) : '—'}</VisTd>
        <VisTd vis={vis} table="all_projects" k="status" style={{ ...tdStyle, whiteSpace: 'nowrap' }}>{m0 ? machineStatusLabel(m0.status) : PROJECT_LABELS[p.status] || machineStatusLabel(p.status)}</VisTd>
        <td style={tdStyle}><StagePills stage={p.lifecycle_stage} label={p.lifecycle_stage_label} status={p.status} /></td>
        <VisTd vis={vis} table="all_projects" k="srs" style={tdStyle}>{srs == null ? '—' : srs}</VisTd>
        {seeWarranty && <VisTd vis={vis} table="all_projects" k="warranty" style={{ ...tdStyle, whiteSpace: 'nowrap', fontSize: 12 }}>{warrantyLabel(m0)}</VisTd>}
      </tr>
    )
  }

  const todayStr = addDaysIso(0)
  const in30Str = addDaysIso(30)
  /** Every row the user may see (projects, plus past machines not shown through a project), before any filter. */
  const allRows = useMemo<Row[]>(() => {
    const out: Row[] = []
    for (const p of projects) out.push({ kind: 'project', key: `p${p.id}`, code: p.project_code, p })
    for (const m of machines) {
      if (m.pm_project_id && showProjects) continue
      out.push({ kind: 'machine', key: `m${m.id}`, code: m.serial_number, m })
    }
    return out.sort((a, b) => compareCode(a.code, b.code))
  }, [projects, machines, showProjects])

  const stageOf = (r: Row) => (r.kind === 'project' ? r.p.lifecycle_stage : r.m.lifecycle_stage) || 'planned'

  // Count chips and charts (same as the Service dashboard): every project by stage, active ones (not Delivered / Closed / Cancelled) broken down.
  // Main projects have no stage of their own (their stage cell is a summary of the subs), so they are counted apart.
  const stats = useMemo(() => {
    const byStage: Record<string, number> = {}
    const workRows = allRows.filter((r) => !isMainRow(r))
    for (const r of workRows) byStage[stageOf(r)] = (byStage[stageOf(r)] || 0) + 1
    const stageBreakdown = LIFECYCLE_ORDER.filter((k) => byStage[k]).map((k) => [k, byStage[k]] as [string, number])
    const activeBreakdown = stageBreakdown.filter(([k]) => !LIFECYCLE_FINISHED.includes(k))
    return {
      total: workRows.length,
      mains: allRows.length - workRows.length,
      active: workRows.filter((r) => !LIFECYCLE_FINISHED.includes(stageOf(r))).length,
      dispatched: byStage.dispatched || 0,
      delivered: byStage.delivered || 0,
      closed: byStage.closed || 0,
      cancelled: byStage.cancelled || 0,
      stageBreakdown, activeBreakdown,
    }
  }, [allRows])

  const rows = useMemo<Row[]>(() => {
    const q = search.trim().toLowerCase()
    const hit = (parts: (string | null | undefined)[]) => !q || parts.filter(Boolean).join(' ').toLowerCase().includes(q)
    const stageOk = (s: string | null | undefined) => (!stage || (s || 'planned') === stage) && (scope !== 'active' || !LIFECYCLE_FINISHED.includes(s || 'planned'))
    const out: Row[] = []
    for (const r of allRows) {
      if (onlyMain && !isMainRow(r)) continue
      if (r.kind === 'project') {
        const p = r.p
        if (status && p.status !== status) continue
        // A main has no stage, so any stage filter leaves it out.
        if (isMainProject(p) && (stage || scope)) continue
        if (!stageOk(p.lifecycle_stage) && !isMainProject(p)) continue
        if (!hit([p.project_code, p.name, p.client_name, p.project_manager_name, p.parent_project_code])) continue
        if (due === 'passed' && !(p.target_handover_date && p.target_handover_date < todayStr)) continue
        if (due === 'soon' && !(p.target_handover_date && p.target_handover_date >= todayStr && p.target_handover_date <= in30Str)) continue
      } else {
        // Machines have no status or closing date: hidden while those filters are on.
        if (status || due) continue
        const m = r.m
        if (!stageOk(m.lifecycle_stage) || !hit([m.serial_number, m.model_name, m.client_company, m.site_name, m.machine_type])) continue
      }
      out.push(r)
    }
    return out
  }, [allRows, search, status, stage, scope, due, todayStr, in30Str, onlyMain])

  /** The count chips, bar rows and legend rows set one filter at a time; clicking the active one again shows all. */
  const pickStage = (k: string, onlyActive = false) => {
    const same = stage === k && scope === (onlyActive ? 'active' : '')
    setOnlyMain(false)
    setStage(same ? '' : k); setScope(same || !onlyActive ? '' : 'active')
  }
  const showAll = () => { setStage(''); setScope(''); setOnlyMain(false) }
  const isAll = !stage && scope === '' && !onlyMain

  const filtered = !!(search.trim() || status || stage || scope || onlyMain)
  const machineRows = rows.flatMap((r) => (r.kind === 'machine' ? [r.m] : []))

  // What the table shows. Normal view: main projects with their sub projects under them (▸ / ▾); a sub whose main
  // the viewer cannot see stays a plain row. While searching or filtering the list is flat, so every match is visible
  // (a sub then names its main). "+N sub projects you can't open" closes an expanded main the viewer only partly sees.
  type Shown = { r: Row; depth: number; inMain: boolean } | { note: string; key: string }
  const shown = useMemo<Shown[]>(() => {
    const flat = !!(search.trim() || status || stage || scope || due)
    const ids = new Set(allRows.flatMap((r) => (r.kind === 'project' ? [r.p.id] : [])))
    const hasMain = (r: Row) => r.kind === 'project' && !!r.p.parent_project_id && ids.has(r.p.parent_project_id)
    if (flat) return rows.map((r) => ({ r, depth: 0, inMain: hasMain(r) }))
    const subsOf = new Map<number, Row[]>()
    for (const r of allRows) if (r.kind === 'project' && hasMain(r)) subsOf.set(r.p.parent_project_id!, [...(subsOf.get(r.p.parent_project_id!) || []), r])
    const out: Shown[] = []
    for (const r of rows) {
      if (hasMain(r)) continue
      out.push({ r, depth: 0, inMain: false })
      if (r.kind !== 'project' || !isMainProject(r.p) || !expanded.has(r.p.id)) continue
      const subs = subsOf.get(r.p.id) || []
      for (const s of subs) out.push({ r: s, depth: 1, inMain: false })
      const hidden = (r.p.sub_count ?? 0) - subs.length
      if (hidden > 0) out.push({ key: `h${r.p.id}`, note: `+${hidden} sub project${hidden === 1 ? '' : 's'} you can't open` })
      if (subs.length === 0 && hidden <= 0) out.push({ key: `n${r.p.id}`, note: 'No sub projects yet. Use Add sub project or Attach existing project on the main project page.' })
    }
    return out
  }, [rows, allRows, expanded, search, status, stage, scope, due])

  return (
    <div style={sectionStyle} data-tour="pm-all-section">
      <ErrorBanner error={error} />
      {(due === 'soon' || due === 'passed') && (
        <p style={{ fontSize: 13, color: '#475569', margin: '0 0 10px' }}>
          Showing projects {due === 'soon' ? 'closing in the next 30 days' : 'whose closing date has passed'}.{' '}
          <Link href="/dashboard/projects/all" style={{ color: '#4338ca', fontWeight: 600 }}>Show all projects</Link>
        </p>
      )}
      <div data-tour="pm-all-stats" style={{ display: 'flex', flexWrap: 'wrap', gap: 8, margin: '0 0 16px' }}>
        <StatChip label="Projects" value={stats.total} color="#ea580c" onClick={showAll} active={isAll} />
        <StatChip label="Active" value={stats.active} color="#ca8a04" onClick={() => { const same = scope === 'active' && !stage; setOnlyMain(false); setScope(same ? '' : 'active'); setStage('') }} active={scope === 'active' && !stage && !onlyMain} />
        {showProjects && <StatChip label="Main projects" value={stats.mains} color="#6366f1" onClick={() => { setStage(''); setScope(''); setOnlyMain((v) => !v) }} active={onlyMain} />}
        <StatChip label="Dispatched" value={stats.dispatched} color={LIFECYCLE_HEX.dispatched} onClick={() => pickStage('dispatched')} active={stage === 'dispatched' && scope === ''} />
        <StatChip label="Delivered" value={stats.delivered} color={LIFECYCLE_HEX.delivered} onClick={() => pickStage('delivered')} active={stage === 'delivered' && scope === ''} />
        <StatChip label="Closed" value={stats.closed} color={LIFECYCLE_HEX.closed} onClick={() => pickStage('closed')} active={stage === 'closed' && scope === ''} />
        <StatChip label="Cancelled" value={stats.cancelled} color={LIFECYCLE_HEX.cancelled} onClick={() => pickStage('cancelled')} active={stage === 'cancelled' && scope === ''} />
      </div>

      <div className="grid-2" data-tour="pm-all-charts" style={{ gap: 16, marginBottom: 18 }}>
        <Section title="Projects by Stage">
          {stats.stageBreakdown.length === 0 ? (
            <p style={{ fontSize: 13, color: TEXT.muted, margin: 0 }}>No projects yet.</p>
          ) : (
            <BarChart data={stats.stageBreakdown} colorMap={LIFECYCLE_HEX} noun="projects" labelOf={(k) => LIFECYCLE_LABELS[k] || k}
              isActive={(k) => stage === k && scope === ''}
              onSelect={(k) => pickStage(k)} />
          )}
        </Section>
        <Section title="Active Projects Breakdown">
          {stats.activeBreakdown.length === 0 ? (
            <p style={{ fontSize: 13, color: TEXT.muted, margin: 0 }}>No active projects.</p>
          ) : (
            <PieChart data={stats.activeBreakdown} colorMap={LIFECYCLE_HEX} noun="projects" labelOf={(k) => LIFECYCLE_LABELS[k] || k}
              isActive={(k) => stage === k && scope === 'active'}
              onSelect={(k) => pickStage(k, true)} />
          )}
        </Section>
      </div>

      <div style={{ display: 'flex', gap: 10, flexWrap: 'wrap', marginBottom: 14 }}>
        <input data-tour="pm-all-search" style={{ ...inputStyle, maxWidth: 300 }} placeholder="Search project number, name, client, model or site…" aria-label="Search projects" value={search} onChange={(e) => setSearch(e.target.value)} />
        <FilterMenu
          tourId="pm-all-filter-btn"
          fields={[
            ...(showProjects ? [{ key: 'status', label: 'Status', value: status, allLabel: 'All statuses', options: Object.entries(PROJECT_LABELS).map(([k, v]) => ({ value: k, label: v })) }] : []),
            { key: 'stage', label: 'Stage', value: stage, allLabel: 'All stages', options: LIFECYCLE_ORDER.map((k) => ({ value: k, label: LIFECYCLE_LABELS[k] })) },
          ]}
          onChange={(key, v) => { if (key === 'status') setStatus(v); else { setStage(v); setScope(''); setOnlyMain(false) } }}
          onClear={() => { setStatus(''); setStage(''); setOnlyMain(false) }}
        />
        <div style={{ flex: 1 }} />
        {canExport && <button type="button" data-tour="pm-past-export-btn" onClick={() => setShowExport(true)} style={secondaryBtnStyle}>Export</button>}
        {canImport && <button type="button" data-tour="pm-past-import-btn" onClick={() => setShowImport(true)} style={secondaryBtnStyle}>Import</button>}
      </div>
      <BulkImportDialog kind="projects" open={showImport} onClose={() => setShowImport(false)} onImported={() => setReloadKey((k) => k + 1)} />
      {showExport && (
        <ExportDialog kind="projects" onClose={() => setShowExport(false)} filename="past-projects" noun="machines"
          items={machineRows.map((m) => ({ id: m.id, label: m.serial_number, sub: [m.model_name, m.client_company, m.site_name].filter(Boolean).join(' · ') }))}
          dateLabel="Dispatch date"
          filterParams={{ search: search.trim() || undefined }} />
      )}
      {showProjects && !vis.preview && !loading && <ScopeNote module="projects" empty={rows.length === 0 && !(filtered || due)} />}
      {loading ? <p style={{ fontSize: 13, color: TEXT.muted, margin: 0 }}>Loading…</p> : rows.length === 0 ? (
        <p style={{ fontSize: 13, color: TEXT.muted, margin: 0 }}>
          {filtered || due ? 'No project matches this search or filter — clear it to see every project.' : 'No projects to show.'}
        </p>
      ) : (
        // 14 columns: the box is screen-high so the left-right scroll bar is always in view (not at the end of a long list); header stays on top.
        <div data-tour="pm-all-table">
        <TableScroll minWidth={1500}>
          <table style={{ width: '100%', borderCollapse: 'collapse' }}>
            <thead><tr>
              {columns.map((c, i) => HIDEABLE.has(c.key)
                ? <VisTh key={c.key} vis={vis} table="all_projects" k={c.key} style={stickyTh}>{c.label}</VisTh>
                : <th key={c.key} style={stickyTh}>{c.label}{i === 0 && <RowCount count={rows.length} />}</th>)}
            </tr></thead>
            <tbody>
              {shown.map((s) => { if ('note' in s) return (
                <tr key={s.key}><td colSpan={columns.length} style={{ ...tdStyle, paddingLeft: 40, fontSize: 12.5, color: TEXT.muted }}>{s.note}</td></tr>
              ); const r = s.r; return r.kind === 'project' ? renderProjectRow(r.p, r.key, s.depth, s.inMain) : (
                <tr key={r.key} onClick={() => router.push(recordPath('/dashboard/projects/service-projects', r.m))} style={{ cursor: 'pointer' }}>
                  <td style={{ ...tdStyle, fontWeight: 700, whiteSpace: 'nowrap' }}>{r.m.serial_number}</td>
                  <VisTd vis={vis} table="all_projects" k="serial" style={tdStyle}>{r.m.serial_number}</VisTd>
                  <td style={tdStyle}>{r.m.model_name || '—'}</td>
                  <VisTd vis={vis} table="all_projects" k="machine_type" style={tdStyle}>{r.m.machine_type || '—'}</VisTd>
                  <VisTd vis={vis} table="all_projects" k="application_type" style={tdStyle}>{r.m.application_type || '—'}</VisTd>
                  <VisTd vis={vis} table="all_projects" k="client" style={tdStyle}>
                    {r.m.client_company ? <RecordLink base={CUSTOMER_PAGE} row={r.m} idKey="customer_id" title="Open this customer">{r.m.client_company}</RecordLink> : '—'}
                  </VisTd>
                  <VisTd vis={vis} table="all_projects" k="site" style={tdStyle}>{r.m.site_name || '—'}</VisTd>
                  <VisTd vis={vis} table="all_projects" k="year_mfg" style={{ ...tdStyle, whiteSpace: 'nowrap' }}>{r.m.year_of_manufacture || '—'}</VisTd>
                  <VisTd vis={vis} table="all_projects" k="closing_dispatch" style={{ ...tdStyle, whiteSpace: 'nowrap' }}>{r.m.delivery_date ? formatDate(r.m.delivery_date) : '—'}</VisTd>
                  <VisTd vis={vis} table="all_projects" k="commissioning" style={{ ...tdStyle, whiteSpace: 'nowrap' }}>{r.m.commissioning_date ? formatDate(r.m.commissioning_date) : '—'}</VisTd>
                  <VisTd vis={vis} table="all_projects" k="status" style={{ ...tdStyle, whiteSpace: 'nowrap' }}>{machineStatusLabel(r.m.status)}</VisTd>
                  {/* Stage is shown only; it is changed on the machine's own page (owner, 2026-10-31). */}
                  <td style={tdStyle}>
                    <Pill label={r.m.lifecycle_stage_label || LIFECYCLE_LABELS[r.m.lifecycle_stage || 'planned'] || '—'} hex={LIFECYCLE_HEX[r.m.lifecycle_stage || 'planned'] || '#64748b'} title={r.m.pm_project_id ? 'Follows its project' : 'Change it on the machine page'} />
                  </td>
                  <VisTd vis={vis} table="all_projects" k="srs" style={tdStyle}>{srCount ? srCount.get(r.m.id) || 0 : '—'}</VisTd>
                  {seeWarranty && <VisTd vis={vis} table="all_projects" k="warranty" style={{ ...tdStyle, whiteSpace: 'nowrap', fontSize: 12 }}>{warrantyLabel(r.m)}</VisTd>}
                </tr>
              ) })}
            </tbody>
          </table>
        </TableScroll>
        </div>
      )}
    </div>
  )
}
