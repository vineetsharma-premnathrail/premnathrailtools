'use client'

import { useEffect, useMemo, useState } from 'react'
import Link from 'next/link'
import { Pill } from '@/components/shared/ui'
import { useAuth } from '@/hooks/useAuth'
import ModuleCard from '@/components/ModuleCard'
import NotificationBell from '@/components/erp/NotificationBell'
import HomeNotifications from '@/components/erp/HomeNotifications'
import { approvalsApi, pmOngoingApi, poToSendApi } from '@/lib/api'
import { recordPath } from '@/lib/recordRef'
import { homeApi, HomeSummary } from '@/lib/homeApi'
import type { ApprovalRequestInfo, PmDeptTask } from '@/types'
import { extractErrorMessages } from '@/lib/validation'
import { formatDate } from '@/lib/format'
import { poLabel } from '@/components/p2p/PoNo'
import { BRAND, TEXT, GLASS, SHADOWS, BORDER, DANGER } from '@/lib/theme'
import { CheckCircle, Briefcase, Flask, Users, ShoppingCart, FileText, Storefront, ShieldCheck, Factory, Wrench, PenNib, Lightning, Drop, Kanban, CurrencyInr, Buildings, IdentificationCard } from '@phosphor-icons/react'

const WrenchIcon = <Briefcase size={20} />
const CalculatorIcon = <Flask size={20} />
const UsersIcon = <Users size={20} />
const CartIcon = <ShoppingCart size={20} />
const FileTextIcon = <FileText size={20} />
const WarehouseIcon = <Storefront size={20} />
const QualityIcon = <ShieldCheck size={20} />
const ProductionIcon = <Factory size={20} />
const MaintenanceIcon = <Wrench size={20} />
const DesignIcon = <PenNib size={20} />
const ElectricalIcon = <Lightning size={20} />
const HydraulicIcon = <Drop size={20} />
const ProjectsIcon = <Kanban size={20} />
const FinanceIcon = <CurrencyInr size={20} />
const OrganizationIcon = <Buildings size={20} />
const modules = [
  {
    title: 'Service Module',
    app: 'erp' as const,
    description: 'Machines at customer sites, service requests, engineer visits, service contracts and warranty tracking.',
    icon: WrenchIcon,
    href: '/dashboard/erp',
    features: ['Machines', 'Service Requests', 'Contracts', 'Reports'],
    barColor: 'linear-gradient(90deg,#FF7A45,#FF6A2A)',
    iconBg: 'rgba(255,122,69,0.14)',
    iconColor: BRAND.primaryHover,
    tagBg: 'rgba(255,122,69,0.14)',
    tagColor: BRAND.primaryActive,
  },
  {
    title: 'R&D',
    app: 'rnd' as const,
    description: 'R&D requirements, Prototype / Research projects, feasibility, and railway engineering calculators.',
    icon: CalculatorIcon,
    href: '/dashboard/rnd',
    features: ['Requirements', 'Prototype / Research', 'Feasibility', 'Engineering Tools'],
    barColor: 'linear-gradient(90deg,#3b82f6,#60a5fa)',
    iconBg: 'rgba(59,130,246,0.12)',
    iconColor: '#2563eb',
    tagBg: 'rgba(59,130,246,0.12)',
    tagColor: '#1d4ed8',
  },
  {
    title: 'CRM',
    app: 'crm' as const,
    description: 'Customer relationship management, leads, contacts, deals, and organizations.',
    icon: UsersIcon,
    href: '/dashboard/crm',
    features: ['Contacts', 'Leads', 'Deals', 'Customer Organizations'],
    barColor: 'linear-gradient(90deg,#10b981,#34d399)',
    iconBg: 'rgba(16,185,129,0.12)',
    iconColor: '#059669',
    tagBg: 'rgba(16,185,129,0.12)',
    tagColor: '#047857',
  },
  {
    title: 'Procurement',
    app: 'p2p' as const,
    description: 'Purchase requisitions, vendors, RFQs and purchase orders — raise, approve and track every buy.',
    icon: FileTextIcon,
    href: '/dashboard/p2p',
    features: ['Requisitions', 'Vendors', 'RFQ', 'Purchase Orders'],
    barColor: 'linear-gradient(90deg,#0ea5e9,#38bdf8)',
    iconBg: 'rgba(14,165,233,0.12)',
    iconColor: '#0284c7',
    tagBg: 'rgba(14,165,233,0.12)',
    tagColor: '#0369a1',
  },
  {
    title: 'Store & Inventory',
    app: 'store' as const,
    description: 'Item master, stores, stock ledger, issues, returns, transfers, and reservations.',
    icon: WarehouseIcon,
    href: '/dashboard/store',
    features: ['Items', 'Stores', 'Stock', 'Issues', '+3 more'],
    barColor: 'linear-gradient(90deg,#a855f7,#c084fc)',
    iconBg: 'rgba(168,85,247,0.12)',
    iconColor: '#9333ea',
    tagBg: 'rgba(168,85,247,0.12)',
    tagColor: '#7e22ce',
  },
  {
    title: 'Quality',
    app: 'quality' as const,
    description: 'Incoming inspection of purchased items — check, accept or reject before stock can be issued.',
    icon: QualityIcon,
    href: '/dashboard/quality',
    features: ['Incoming Inspection', 'My Inspections', 'Reports'],
    barColor: 'linear-gradient(90deg,#0d9488,#14b8a6)',
    iconBg: 'rgba(13,148,136,0.12)',
    iconColor: '#0d9488',
    tagBg: 'rgba(13,148,136,0.12)',
    tagColor: '#0f766e',
  },
  {
    title: 'Production',
    app: 'production' as const,
    description: 'BOM & routing, work orders, shop-floor bookings, material planning, and production cost.',
    icon: ProductionIcon,
    href: '/dashboard/production',
    features: ['Work Orders', 'Shop Floor', 'BOM', 'Planning'],
    barColor: 'linear-gradient(90deg,#475569,#64748b)',
    iconBg: 'rgba(71,85,105,0.12)',
    iconColor: '#475569',
    tagBg: 'rgba(71,85,105,0.12)',
    tagColor: '#334155',
  },
  {
    title: 'Maintenance',
    app: 'maintenance' as const,
    description: 'Plant equipment register, breakdown requests, maintenance work orders, spares issue and downtime tracking.',
    icon: MaintenanceIcon,
    href: '/dashboard/maintenance',
    features: ['Assets', 'Breakdowns', 'Work Orders', 'Downtime'],
    barColor: 'linear-gradient(90deg,#b45309,#d97706)',
    iconBg: 'rgba(180,83,9,0.12)',
    iconColor: '#b45309',
    tagBg: 'rgba(180,83,9,0.12)',
    tagColor: '#92400e',
  },
  {
    title: 'Design',
    app: 'design' as const,
    description: 'Controlled engineering drawings and documents — revisions, check & approval sign-off, and change notices.',
    icon: DesignIcon,
    href: '/dashboard/design',
    features: ['Drawings', 'Revisions', 'Approvals', 'ECN'],
    barColor: 'linear-gradient(90deg,#4f46e5,#6366f1)',
    iconBg: 'rgba(79,70,229,0.12)',
    iconColor: '#4f46e5',
    tagBg: 'rgba(79,70,229,0.12)',
    tagColor: '#3730a3',
  },
  {
    title: 'Electrical',
    app: 'electrical' as const,
    description: 'RRV electrical creation — requirement, design, BOM, wiring, panels, testing, QC, commissioning and handover.',
    icon: ElectricalIcon,
    href: '/dashboard/electrical',
    features: ['RRV Jobs', 'Drawings', 'Testing', 'Handover'],
    barColor: 'linear-gradient(90deg,#ca8a04,#eab308)',
    iconBg: 'rgba(202,138,4,0.12)',
    iconColor: '#ca8a04',
    tagBg: 'rgba(202,138,4,0.12)',
    tagColor: '#a16207',
  },
  {
    title: 'Hydraulic & Pneumatic',
    app: 'hydraulic' as const,
    description: 'Hydraulic and pneumatic systems — component master, circuits, BOM, calculations, testing, maintenance and spares.',
    icon: HydraulicIcon,
    href: '/dashboard/hydraulic',
    features: ['Systems', 'Circuits', 'Calculations', 'Maintenance'],
    barColor: 'linear-gradient(90deg,#0369a1,#0ea5e9)',
    iconBg: 'rgba(3,105,161,0.12)',
    iconColor: '#0369a1',
    tagBg: 'rgba(3,105,161,0.12)',
    tagColor: '#075985',
  },
  {
    title: 'Project Management',
    app: 'projects' as const,
    description: 'Project workspaces — scope, planning, tasks, budget, risks, and closure.',
    icon: ProjectsIcon,
    href: '/dashboard/projects',
    features: ['Projects', 'My Projects', 'Reports'],
    barColor: 'linear-gradient(90deg,#6366f1,#818cf8)',
    iconBg: 'rgba(99,102,241,0.12)',
    iconColor: '#4f46e5',
    tagBg: 'rgba(99,102,241,0.12)',
    tagColor: '#4338ca',
  },
  {
    title: 'Finance & Accounts',
    app: 'accounts' as const,
    description: 'GL, journal entries, accounts payable/receivable, period close, banking, and financial reports.',
    icon: FinanceIcon,
    href: '/dashboard/finance',
    features: ['Ledger', 'AR / AP', 'Banking', 'Reports'],
    barColor: 'linear-gradient(90deg,#f59e0b,#fbbf24)',
    iconBg: 'rgba(245,158,11,0.12)',
    iconColor: '#d97706',
    tagBg: 'rgba(245,158,11,0.12)',
    tagColor: '#b45309',
  },
]

// Card order + live/upcoming split — keep in step with the sidebar (Sidebar.tsx `upcoming: true`).
const LIVE_APPS = ['erp', 'rnd', 'crm', 'p2p', 'store', 'quality', 'projects', 'accounts', 'hr']
const UPCOMING_APPS = ['production', 'maintenance', 'electrical', 'hydraulic', 'design']

const HrIcon = <IdentificationCard size={20} />

// Shown to users with the `hr` app (like the sidebar's "HR & Admin" link and
// the HR layout guard). HR-management tabs inside are gated per tab in HrNav.
const hrModule = {
  title: 'HR & Administration',
  description: 'My HR self-service, approvals, employees, lifecycle, leave, attendance, assets, visitors, travel.',
  icon: HrIcon,
  href: '/dashboard/hr',
  features: ['My HR', 'Leave', 'Attendance', 'Travel', '+4 more'],
  barColor: 'linear-gradient(90deg,#ec4899,#f472b6)',
  iconBg: 'rgba(236,72,153,0.12)',
  iconColor: '#db2777',
  tagBg: 'rgba(236,72,153,0.12)',
  tagColor: '#be185d',
}

// Not an app — shown regardless of `assigned_apps` to admins and anyone who
// can view one of its tabs (same rule as the sidebar's "Organization" link).
const adminModule = {
  title: 'Organization',
  description: 'Company info, branches and departments, users, roles & permissions, approval workflows and audit logs.',
  icon: OrganizationIcon,
  href: '/dashboard/organization',
  features: ['Company', 'Branches', 'Users & Roles', 'Workflows'],
  barColor: 'linear-gradient(90deg,#64748b,#94a3b8)',
  iconBg: 'rgba(100,116,139,0.12)',
  iconColor: '#475569',
  tagBg: 'rgba(100,116,139,0.12)',
  tagColor: '#334155',
}

// One line per module for the compact home cards (the full description stays as the hover title).
const SHORT: Record<string, string> = {
  'Service Module': 'Machines, service requests, contracts',
  'R&D': 'Requirements, prototypes, engineering tools',
  CRM: 'Organizations, inquiries, tenders, follow-ups',
  Procurement: 'Requisitions, vendors, RFQs, orders',
  'Store & Inventory': 'Items, stock, issues, transfers',
  Quality: 'Incoming inspection of purchased items',
  Production: 'BOM, work orders, shop floor',
  Maintenance: 'Plant equipment, breakdowns, spares',
  Design: 'Drawings, revisions, change notices',
  Electrical: 'RRV electrical jobs, wiring, testing',
  'Hydraulic & Pneumatic': 'Systems, circuits, calculations',
  'Project Management': 'Projects, milestones, my tasks',
  'Finance & Accounts': 'Ledger, payables, receivables, banking',
  'HR & Administration': 'Leave, attendance, travel, assets',
  Organization: 'Company, users, roles, approval workflows',
}

const panelStyle: React.CSSProperties = {
  borderRadius: 16, background: GLASS.card, backdropFilter: GLASS.blur, WebkitBackdropFilter: GLASS.blur,
  border: `1px solid ${GLASS.border}`, boxShadow: SHADOWS.glass(), padding: 16, minWidth: 0,
}
const sectionLabel: React.CSSProperties = { fontSize: 11, fontWeight: 600, letterSpacing: '.08em', color: TEXT.muted, margin: 0 }
const rowLink: React.CSSProperties = {
  display: 'flex', alignItems: 'center', gap: 10, padding: '9px 10px', borderRadius: 10, textDecoration: 'none', color: TEXT.body,
}
const ACTION_ROWS = 5
// Up to 50 notifications in a scroll box; about six rows are visible at once.

function daysLate(due?: string | null): number {
  if (!due) return 0
  const d = new Date(`${due.slice(0, 10)}T00:00:00`)
  const t = new Date(); t.setHours(0, 0, 0, 0)
  return Math.round((t.getTime() - d.getTime()) / 86400000)
}

export default function DashboardPage() {
  const { user } = useAuth()

  const greeting = getGreeting()
  const today = new Date().toLocaleDateString('en-IN', {
    weekday: 'long',
    year: 'numeric',
    month: 'long',
    day: 'numeric',
  })

  // Each block loads on its own: one failing never blanks the others.
  const [approvals, setApprovals] = useState<ApprovalRequestInfo[] | null>(null)
  const [approvalsErr, setApprovalsErr] = useState('')
  const [tasks, setTasks] = useState<PmDeptTask[] | null>(null)
  // My requests an approver returned for changes (owner, 2026-12-03) - work for me until I submit them again.
  const [returned, setReturned] = useState<Awaited<ReturnType<typeof approvalsApi.returned>> | null>(null)
  const [returnedErr, setReturnedErr] = useState('')
  // My approved POs still to send to the vendor (owner, 2026-12-03). Empty for anyone without Procurement.
  const [toSend, setToSend] = useState<Awaited<ReturnType<typeof poToSendApi.mine>>>([])
  const [tasksErr, setTasksErr] = useState('')
  const [summary, setSummary] = useState<HomeSummary | null>(null)
  const [summaryErr, setSummaryErr] = useState('')

  const userId = user?.id
  const hasP2p = !!user?.apps?.includes('p2p')
  useEffect(() => {
    if (!userId) return
    const msg = (what: string) => (e: unknown) =>
      extractErrorMessages(e, `Could not load ${what} — reload the page; if it keeps failing, tell your administrator the server may be down.`).join(' ')
    approvalsApi.inbox().then((r) => { setApprovals(r); setApprovalsErr('') }).catch((e) => setApprovalsErr(msg('your approvals')(e)))
    approvalsApi.returned().then((r) => { setReturned(r); setReturnedErr('') }).catch((e) => setReturnedErr(msg('your returned requests')(e)))
    if (hasP2p) poToSendApi.mine().then(setToSend).catch(() => setToSend([]))
    pmOngoingApi.my().then((r) => { setTasks(r); setTasksErr('') }).catch((e) => setTasksErr(msg('your tasks')(e)))
    homeApi.summary().then((r) => { setSummary(r); setSummaryErr('') }).catch((e) => setSummaryErr(msg('the summary cards')(e)))
  }, [userId, hasP2p])

  const openTasks = useMemo(() => {
    // My own work only (My Tasks tabs "Given to me" + "My tasks in others' milestones");
    // milestones I gave to someone else are their work, not mine.
    const rows = (tasks ?? []).filter((t) => t.mine || (t.has_my_subtask && !t.given_by_me))
    rows.sort((a, b) => Number(b.is_overdue) - Number(a.is_overdue) || (a.due_date || '9999').localeCompare(b.due_date || '9999'))
    return rows
  }, [tasks])
  const overdueTasks = openTasks.filter((t) => t.is_overdue).length

  const kpis: { key: string; label: string; count: number | null; hint: string; href: string }[] = [
    { key: 'approvals', label: 'Approvals waiting', count: approvals ? approvals.length : null, hint: approvalsErr ? 'Could not load — see below' : 'Waiting for your decision', href: '/dashboard/approvals' },
    { key: 'tasks', label: 'My open tasks', count: tasks ? openTasks.length : null, hint: tasksErr ? 'Could not load — see below' : overdueTasks ? `${overdueTasks} overdue` : 'None overdue', href: '/dashboard/projects/my-tasks' },
    ...(summary?.cards ?? []).map((c) => ({ key: c.key, label: c.label, count: c.count, hint: c.hint, href: c.href })),
  ]

  const allClear = !approvalsErr && !tasksErr && !returnedErr && approvals?.length === 0 && tasks !== null && openTasks.length === 0 && returned?.length === 0 && toSend.length === 0
  const actionApprovals = (approvals ?? []).slice(0, ACTION_ROWS)
  const actionTasks = openTasks.slice(0, ACTION_ROWS)

  // HR's card is kept apart (hrModule) but is listed like any other app.
  const byApp = (app: string) => {
    if (app === 'hr') return user?.apps?.includes('hr') ? hrModule : undefined
    return modules.find((m) => m.app === app && user?.apps?.includes(app))
  }
  const canSeeOrganization = user?.role === 'admin' || !!user?.permissions?.some((p) => p.startsWith('organization:') && p.endsWith(':view'))
  // Same split and order as the sidebar: live modules first, then the
  // planned roll-out under its own "Upcoming" heading.
  const liveModules = [
    ...LIVE_APPS.map(byApp),
    ...(canSeeOrganization ? [adminModule] : []),
  ].filter((m) => !!m)
  const [showUpcoming, setShowUpcoming] = useState(false)
  const upcomingModules = UPCOMING_APPS
    .map(byApp)
    .filter((m) => !!m)

  return (
    <div style={{ paddingBottom: 32 }}>
      <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', gap: 12, marginBottom: 20 }}>
        <div style={{ display: 'flex', alignItems: 'baseline', flexWrap: 'wrap', columnGap: 14, rowGap: 2, minWidth: 0 }}>
          <h1 style={{ fontSize: 26, fontWeight: 700, lineHeight: 1.2, color: TEXT.heading, margin: 0 }}>
            {greeting}{user?.name ? `, ${user.name.split(' ')[0]}` : ''}
          </h1>
          <span style={{ fontSize: 14, color: TEXT.muted }}>{today}</span>
        </div>
        <div style={{ display: 'flex', alignItems: 'center', padding: '4px 6px', borderRadius: 999, background: GLASS.card, border: `1px solid ${GLASS.border}`, boxShadow: SHADOWS.glass() }}>
          <NotificationBell />
        </div>
      </div>

      {/* KPI strip: every card opens its list already filtered to the same rows. */}
      <div className="home-kpis" style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(200px, 1fr))', gap: 12, marginBottom: 18 }}>
        {kpis.map((k) => (
          <Link key={k.key} href={k.href} className="home-kpi" aria-label={`${k.label}: ${k.count ?? 'not loaded'}. ${k.hint}. Open the list`}
            style={{ ...panelStyle, padding: '12px 14px', textDecoration: 'none', display: 'block' }}>
            <div style={{ fontSize: 12.5, fontWeight: 600, color: TEXT.secondary }}>{k.label}</div>
            <div style={{ fontSize: 26, fontWeight: 700, lineHeight: 1.2, color: k.count ? BRAND.primaryActive : TEXT.heading, margin: '2px 0' }}>
              {k.count ?? (k.hint.startsWith('Could not') ? '!' : <span className="home-skel" style={{ display: 'inline-block', width: 44, height: 24, verticalAlign: 'middle' }} />)}
            </div>
            <div style={{ fontSize: 12, color: k.key === 'tasks' && overdueTasks ? DANGER.primary : TEXT.muted }}>{k.hint}</div>
          </Link>
        ))}
      </div>
      {(summaryErr || (summary?.unavailable.length ?? 0) > 0) && (
        <p role="alert" style={{ fontSize: 12.5, color: DANGER.text, margin: '-8px 0 16px' }}>
          {summaryErr || 'Some summary cards could not be counted just now (the error is logged on the server) — reload the page; if they stay missing, tell your administrator.'}
        </p>
      )}

      <div className="home-cols" style={{ display: 'grid', gridTemplateColumns: 'minmax(0, 3fr) minmax(0, 2fr)', gap: 16, marginBottom: 26 }}>
        <section style={{ ...panelStyle, display: 'flex', flexDirection: 'column' }} aria-labelledby="home-action-h">
          <h2 id="home-action-h" style={{ ...sectionLabel, marginBottom: 10 }}>NEEDS YOUR ACTION</h2>
          {allClear ? (
            <div style={{ flex: 1, display: 'flex', flexDirection: 'column', alignItems: 'center', justifyContent: 'center', textAlign: 'center', gap: 6, padding: '24px 12px' }}>
              <CheckCircle size={36} weight="duotone" color="#16A34A" aria-hidden />
              <div style={{ fontSize: 15, fontWeight: 700, color: TEXT.heading }}>You&apos;re all caught up</div>
              <div style={{ fontSize: 12.5, color: TEXT.muted }}>No approvals are waiting for you, nothing was returned to you and you have no open tasks.</div>
            </div>
          ) : <>

          {toSend.length > 0 && <>
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', margin: '4px 0 4px' }}>
              <span style={{ fontSize: 13, fontWeight: 700, color: TEXT.heading }}>Approved POs to send / move to GRN ({toSend.length})</span>
            </div>
            <div style={{ marginBottom: 10 }}>{toSend.slice(0, ACTION_ROWS).map((po) => (
              <Link key={po.id} href={recordPath('/dashboard/p2p/purchase-orders/open', po)} className="home-row" style={rowLink}>
                <Pill label="Approved" hex="#16a34a" />
                <span style={{ flex: 1, minWidth: 0, fontSize: 13, overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap' }}>
                  <b>{poLabel(po.po_number, po.tally_po_number)}</b>{po.vendor_name ? ` · ${po.vendor_name}` : ''}{po.p2p_number ? ` · ${po.p2p_number}` : ''}
                </span>
                <span className="home-meta" style={{ fontSize: 12, color: TEXT.muted, whiteSpace: 'nowrap' }}>{po.to_send ? 'Send to vendor' : ''} →</span>
              </Link>
            ))}</div>
            <div style={{ borderTop: `1px solid ${BORDER.light}`, margin: '4px 0 6px' }} />
          </>}

          {(returnedErr || (returned?.length ?? 0) > 0) && <>
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', margin: '4px 0 4px' }}>
              <span style={{ fontSize: 13, fontWeight: 700, color: TEXT.heading }}>Returned to you for changes{returned ? ` (${returned.length})` : ''}</span>
            </div>
            {returnedErr ? <p role="alert" style={{ fontSize: 12.5, color: DANGER.text, margin: '4px 0 10px' }}>{returnedErr}</p>
              : <div style={{ marginBottom: 10 }}>{(returned ?? []).slice(0, ACTION_ROWS).map((r) => (
                // The request's page without "?from=approval": the requester is not coming from an approval queue.
                <Link key={r.id} href={(r.url || '/dashboard/approvals').replace(/[?&]from=approval/, '')} className="home-row" style={{ ...rowLink, alignItems: 'flex-start' }}>
                  <Pill label={r.type_label} hex="#dc2626" />
                  <span style={{ flex: 1, minWidth: 0, fontSize: 13 }}>
                    <span style={{ display: 'block', overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap' }}>{r.reference ? <b>{r.reference}</b> : null}{r.reference ? ' · ' : ''}{r.title}</span>
                    {(r.return_reason_label || r.return_comment) && (
                      <span style={{ display: 'block', fontSize: 12, color: TEXT.secondary, marginTop: 2 }}>
                        {r.return_reason_label ? `${r.return_reason_label}. ` : ''}{r.return_comment ? `"${r.return_comment}"` : ''}
                      </span>
                    )}
                  </span>
                  <span className="home-meta" style={{ fontSize: 12, color: TEXT.muted, whiteSpace: 'nowrap' }}>{r.returned_by_name ? `${r.returned_by_name} · ` : ''}{formatDate(r.completed_at)}</span>
                </Link>
              ))}</div>}
            <div style={{ borderTop: `1px solid ${BORDER.light}`, margin: '4px 0 6px' }} />
          </>}

          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', margin: '4px 0 4px' }}>
            <span style={{ fontSize: 13, fontWeight: 700, color: TEXT.heading }}>Approvals{approvals ? ` (${approvals.length})` : ''}</span>
            {approvals && approvals.length > ACTION_ROWS && <Link href="/dashboard/approvals" style={{ fontSize: 12.5, fontWeight: 600, color: BRAND.primaryActive, textDecoration: 'none' }}>View all →</Link>}
          </div>
          {approvalsErr ? <p role="alert" style={{ fontSize: 12.5, color: DANGER.text, margin: '4px 0 10px' }}>{approvalsErr}</p>
            : approvals === null ? <SkeletonRows n={2} />
            : approvals.length === 0 ? <p style={{ fontSize: 12.5, color: TEXT.muted, margin: '4px 0 10px' }}>Nothing is waiting for your approval.</p>
            : <div style={{ marginBottom: 10 }}>{actionApprovals.map((a) => (
              <Link key={a.id} href={a.url || '/dashboard/approvals'} className="home-row" style={rowLink}>
                <span style={{ fontSize: 11, fontWeight: 600, color: BRAND.primaryActive, background: BRAND.primarySoft, border: `1px solid ${BRAND.primaryBorder}`, borderRadius: 999, padding: '1px 8px', whiteSpace: 'nowrap' }}>{a.type_label}</span>
                <span style={{ flex: 1, minWidth: 0, fontSize: 13, overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap' }}>
                  {a.reference ? <b>{a.reference}</b> : null}{a.reference ? ' · ' : ''}{a.title}
                </span>
                <span className="home-meta" style={{ fontSize: 12, color: TEXT.muted, whiteSpace: 'nowrap' }}>{a.requester_name ? `${a.requester_name} · ` : ''}{formatDate(a.submitted_at)}</span>
              </Link>
            ))}</div>}

          <div style={{ borderTop: `1px solid ${BORDER.light}`, margin: '4px 0 6px' }} />
          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', margin: '4px 0 4px' }}>
            <span style={{ fontSize: 13, fontWeight: 700, color: TEXT.heading }}>My tasks{tasks ? ` (${openTasks.length})` : ''}</span>
            {openTasks.length > 0 && <Link href="/dashboard/projects/my-tasks" style={{ fontSize: 12.5, fontWeight: 600, color: BRAND.primaryActive, textDecoration: 'none' }}>View all →</Link>}
          </div>
          {tasksErr ? <p role="alert" style={{ fontSize: 12.5, color: DANGER.text, margin: '4px 0' }}>{tasksErr}</p>
            : tasks === null ? <SkeletonRows n={3} />
            : openTasks.length === 0 ? <p style={{ fontSize: 12.5, color: TEXT.muted, margin: '4px 0' }}>No open tasks with you.</p>
            : actionTasks.map((t) => {
              const late = t.is_overdue ? daysLate(t.due_date) : 0
              return (
                <Link key={t.id} href="/dashboard/projects/my-tasks" className="home-row" style={rowLink}>
                  <span style={{ fontSize: 12, fontWeight: 600, color: TEXT.secondary, whiteSpace: 'nowrap' }}>{t.project_code || 'Project'}</span>
                  <span style={{ flex: 1, minWidth: 0, fontSize: 13, overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap' }}>{t.title}</span>
                  <span style={{ fontSize: 12, whiteSpace: 'nowrap', fontWeight: t.is_overdue ? 600 : 400, color: t.is_overdue ? DANGER.primary : TEXT.muted }}>
                    {t.due_date ? (t.is_overdue ? `${late > 0 ? `${late}d overdue` : 'Overdue'} · ${formatDate(t.due_date)}` : `Due ${formatDate(t.due_date)}`) : 'No due date'}
                  </span>
                </Link>
              )
            })}
          </>}
        </section>

        {/* Latest notifications; a click opens the whole notification (owner, 2026-12-11). */}
        <HomeNotifications panelStyle={panelStyle} sectionLabel={sectionLabel} />
      </div>

      <style jsx>{`
        :global(.home-kpi), :global(.home-row) { transition: background .15s, transform .15s; }
        :global(.home-kpi:hover) { transform: translateY(-2px); }
        :global(.home-row:hover) { background: rgba(255,122,69,0.08) !important; }
        :global(.home-kpi:focus-visible), :global(.home-row:focus-visible) { outline: 2px solid ${BRAND.primary}; outline-offset: 2px; }
        @media (max-width: 900px) { :global(.home-cols) { grid-template-columns: minmax(0, 1fr) !important; } }
        @media (max-width: 600px) { :global(.home-meta) { display: none; } }
        :global(.home-skel) { border-radius: 6px; background: linear-gradient(90deg, rgba(15,23,42,.06) 25%, rgba(15,23,42,.12) 50%, rgba(15,23,42,.06) 75%); background-size: 200% 100%; animation: home-shimmer 1.2s linear infinite; }
        @keyframes home-shimmer { from { background-position: 200% 0; } to { background-position: -200% 0; } }
        @media (prefers-reduced-motion: reduce) { :global(.home-skel) { animation: none; } }
      `}</style>

      <h2 style={{ ...sectionLabel, marginBottom: 12 }}>
        YOUR APPLICATIONS
      </h2>

      {/* Shared goo filter for ModuleCard's hover blob effect — defined once
          here since all cards reference the same filter id. */}
      <svg width="0" height="0" style={{ position: 'absolute' }}>
        <defs>
          <filter id="module-card-goo" x="-20%" y="-20%" width="140%" height="140%" filterUnits="objectBoundingBox">
            <feGaussianBlur in="SourceGraphic" stdDeviation="10" result="blur" />
            <feColorMatrix in="blur" mode="matrix" values="1 0 0 0 0  0 1 0 0 0  0 0 1 0 0  0 0 0 19 -9" result="goo" />
            <feComposite in="SourceGraphic" in2="goo" operator="atop" />
          </filter>
        </defs>
      </svg>

      {liveModules.length === 0 && upcomingModules.length === 0 && (
        <div style={{ padding: '28px 20px', borderRadius: 16, textAlign: 'center', background: GLASS.card, border: `1px solid ${GLASS.border}`, maxWidth: 640 }}>
          <p style={{ fontSize: 14, fontWeight: 600, color: TEXT.heading, margin: '0 0 4px' }}>No applications assigned to you yet</p>
          <p style={{ fontSize: 12.5, color: TEXT.muted, margin: 0 }}>Ask your administrator to give you a role in Organization › Users — the modules you can use will then appear here and in the sidebar.</p>
        </div>
      )}

      <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fill, minmax(max(240px, calc((100% - 48px) / 5)), 1fr))', gap: 12 }}>
        {liveModules.map((module, index) => (
          <ModuleCard key={module.title} {...module} description={SHORT[module.title] || module.description} fullDescription={module.description} compact index={index} />
        ))}
      </div>

      {upcomingModules.length > 0 && (
        <>
          <button type="button" aria-expanded={showUpcoming} onClick={() => setShowUpcoming((v) => !v)}
            style={{ display: 'block', background: 'none', border: 'none', cursor: 'pointer', padding: 0, fontSize: 11, fontWeight: 600, letterSpacing: '.08em', color: '#475569', margin: '32px 0 14px' }}>
            {showUpcoming ? '▾' : '▸'} COMING SOON ({upcomingModules.length})
          </button>
          {showUpcoming && <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fill, minmax(max(240px, calc((100% - 48px) / 5)), 1fr))', gap: 12 }}>
            {upcomingModules.map((module, index) => (
              <ModuleCard key={module.title} {...module} description={SHORT[module.title] || module.description} fullDescription={module.description} compact index={liveModules.length + index} />
            ))}
          </div>}
        </>
      )}
    </div>
  )
}

/** Shimmer placeholders while a block loads (same look in every block). */
function SkeletonRows({ n, tall = false }: { n: number; tall?: boolean }) {
  return (
    <div aria-busy="true" aria-label="Loading" style={{ display: 'grid', gap: 8, padding: '4px 10px 10px' }}>
      {Array.from({ length: n }, (_, i) => (
        <span key={i} className="home-skel" style={{ display: 'block', height: tall ? 34 : 18, width: `${92 - i * 9}%` }} />
      ))}
    </div>
  )
}

function getGreeting() {
  const hour = new Date().getHours()
  if (hour < 12) return 'Good morning'
  if (hour < 17) return 'Good afternoon'
  return 'Good evening'
}
