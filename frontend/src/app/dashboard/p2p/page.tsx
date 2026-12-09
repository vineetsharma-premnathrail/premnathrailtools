'use client'

import { useState } from 'react'
import { useRouter } from 'next/navigation'
import { useRequireLandingTab } from '@/hooks/useRequireLandingTab'
import { useCan } from '@/lib/permissions'
import { p2pApi } from '@/lib/api'
import { P2PRequest } from '@/types'
import { TEXT } from '@/lib/theme'
import { secondaryBtnStyle, StatChip, segmentBtnStyle } from '@/components/shared/ui'
import P2PNav, { p2pHomeHref } from '@/components/p2p/P2PNav'
import P2PRequestList, { P2PListStats } from '@/components/p2p/P2PRequestList'
import ExportDialog, { ExportItem } from '@/components/erp/ExportDialog'
import ImportDialog from '@/components/shared/ImportDialog'
import { useP2PApproverFlags } from '@/components/p2p/useP2PApproverFlags'

// Waiting for me, Approved and Rejected segments removed (owner, 2026-12-01): approvals are given from the
// Approvals page / approval mails, and the status chips + Filters cover approved and rejected requisitions.
type View = 'approvedByMe' | 'mine' | 'all'

const NEW_BTN: React.CSSProperties = { background: '#ea580c', border: '1px solid #c2410c', color: '#fff', fontSize: 13.5, fontWeight: 600, padding: '10px 14px', borderRadius: 10, cursor: 'pointer', whiteSpace: 'nowrap' }

// Status segments: which statuses each shows (undefined = every requisition the user's data access allows).
const SEGMENTS: Record<View, { label: string; statuses?: string[]; empty: string }> = {
  // Every requisition on which this approver approved their step, in any later status - still waiting on the next
  // approver, approved, PO, received (owner, 2026-11-30). Without it a PR vanished from the approver's list until the
  // last approver signed.
  approvedByMe: { label: 'Approved by me', statuses: undefined, empty: 'You have not approved any requisition yet.' },
  // Every requisition this user raised, in any status (draft, in approval, returned, approved, ...) - without it a
  // requester with no All tab could not find a draft or a returned PR in the list (owner, 2026-11-28).
  mine: { label: 'My requisitions', statuses: undefined, empty: 'You have not raised any requisition yet.' },
  all: { label: 'All PRs', statuses: undefined, empty: 'No Purchase Requisitions yet.' },
}

// Count chips above the list set the list's Status filter (value 'group:<key>'), the same one as its Filters popup.
type Chip = 'pending' | 'progress' | 'closed'

// ?view=all / ?bucket=... opens the matching segment; old Waiting for me / Approved / Rejected links fall back to the default.
const viewFromUrl = (): View | null => {
  if (typeof window === 'undefined') return null
  const q = new URLSearchParams(window.location.search)
  const v = q.get('view'); const b = q.get('bucket')
  if (v === 'all' || b === 'all') return 'all'
  if (v === 'mine' || b === 'mine') return 'mine'
  if (v === 'approved-by-me' || b === 'approved-by-me') return 'approvedByMe'
  return null
}

export default function P2PHomePage() {
  const { isAuthorized, isLoading } = useRequireLandingTab('p2p', 'purchase_requisitions', p2pHomeHref)
  const router = useRouter()
  const { can, canFeature } = useCan()
  const [requestedView, setView] = useState<View | null>(viewFromUrl)
  const [exportItems, setExportItems] = useState<ExportItem[] | null>(null)
  const [showImport, setShowImport] = useState(false)
  const [listKey, setListKey] = useState(0)
  const [statusFilter, setStatusFilter] = useState('')
  const [stats, setStats] = useState<P2PListStats>({ total: 0, pending: 0, inProgress: 0, closed: 0 })
  const approverFlags = useP2PApproverFlags()

  // Which tabs this person's role shows (Organization > Role & Permissions > Purchase Requisitions > features).
  const canApprove = approverFlags.is_pr_approver && canFeature('p2p', 'purchase_requisitions', 'approvals', 'view')
  const canMine = canFeature('p2p', 'purchase_requisitions', 'my_requisitions', 'view')
  // Purchasers (Purchase Desk) see every requisition - the server's rule (_sees_every_pr); the All PRs tab follows it (2026-12-03).
  const canAll = canFeature('p2p', 'purchase_requisitions', 'all_requisitions', 'view') || can('p2p', 'purchase_desk', 'view')
  const tabs: [View, string][] = ([
    ...(canApprove ? ['approvedByMe'] : []),
    ...(canMine ? ['mine'] : []),
    ...(canAll ? ['all'] : []),
  ] as View[]).map((v) => [v, SEGMENTS[v].label])
  // The asked-for segment if the role allows it, else All, else the first one the role has.
  const view: View = tabs.some(([v]) => v === requestedView) ? (requestedView as View) : (tabs.some(([v]) => v === 'all') ? 'all' : tabs.some(([v]) => v === 'mine') ? 'mine' : (tabs[0]?.[0] ?? 'all'))

  // Chip click: show that group, click again (or the total) to show all.
  const toggleChip = (c: Chip | null) => setStatusFilter((cur) => (c === null || cur === `group:${c}` ? '' : `group:${c}`))

  if (isLoading || !isAuthorized) return null

  const openExport = async () => {
    // Selective mode lists what this user can see (same scope as the export itself).
    const prs: P2PRequest[] = await p2pApi.list({ limit: 500 }).catch(() => [])
    setExportItems(prs.map((p) => ({ id: p.id, label: p.project_label ? `${p.p2p_number} — ${p.project_label}` : p.p2p_number, sub: [p.status.charAt(0).toUpperCase() + p.status.slice(1).replace(/_/g, ' '), p.requested_by_name].filter(Boolean).join(' · ') })))
  }


  const newBtn = can('p2p', 'purchase_requisitions', 'create') ? (
              <button type="button" data-tour="p2p-new-btn" onClick={() => router.push('/dashboard/p2p/new')} style={NEW_BTN}>+ New Purchase Requisition</button>
            ) : undefined
  const toolbarLeft = (
    <>
      {newBtn}
      {tabs.map(([v, label]) => (
        <button key={v} type="button" data-tour={`p2p-view-${v}`} onClick={() => { setStatusFilter(''); setView(v) }} style={{ ...segmentBtnStyle(view === v), whiteSpace: 'nowrap' }}>
          {label}
        </button>
      ))}
    </>
  )
  const toolbarRight = <>
              {can('p2p', 'purchase_requisitions', 'export') && (
                <button type="button" data-tour="p2p-export-btn" onClick={openExport} style={secondaryBtnStyle}>Export</button>
              )}
              {/* No 'import' action on this tab — importing raises requisitions, so it rides on 'create'. */}
              {can('p2p', 'purchase_requisitions', 'create') && (
                <button type="button" data-tour="p2p-import-btn" onClick={() => setShowImport(true)} style={secondaryBtnStyle}>Import</button>
              )}
            </>

  return (
    <div>
      <P2PNav />

      <div style={{ marginBottom: 14 }}>
        <h1 style={{ fontSize: 24, fontWeight: 700, color: TEXT.heading, margin: 0 }}>Purchase Requisitions</h1>
        <div data-tour="p2p-stats" style={{ display: 'flex', flexWrap: 'wrap', gap: 8, marginTop: 10 }}>
          <StatChip label="Requisitions" value={stats.total} color="#3b82f6" onClick={() => toggleChip(null)} active={statusFilter === ''} />
          <StatChip label="Pending approval" value={stats.pending} color="#ea580c" onClick={() => toggleChip('pending')} active={statusFilter === 'group:pending'} />
          <StatChip label="In progress" value={stats.inProgress} color="#ca8a04" onClick={() => toggleChip('progress')} active={statusFilter === 'group:progress'} />
          <StatChip label="Closed" value={stats.closed} color="#16a34a" onClick={() => toggleChip('closed')} active={statusFilter === 'group:closed'} />
        </div>
      </div>

      {tabs.length === 0
        ? <p role="status" style={{ fontSize: 13.5, color: '#78716c' }}>Your role does not show any requisition tab. Ask an administrator to switch one on for your role (Organization › Role &amp; Permissions › Purchase Requisitions).</p>
        : <P2PRequestList key={`${view}-${listKey}`} showFilters mineToggle onStats={setStats} statusFilter={statusFilter} onStatusFilterChange={setStatusFilter}
            statuses={SEGMENTS[view].statuses} onlyMine={view === 'mine'} queue={view === 'approvedByMe' ? 'pr-approved-by-me' : undefined}
            toolbarLeft={toolbarLeft} toolbarRight={toolbarRight} emptyLabel={statusFilter ? 'No requisitions match the status filter in this tab. Click the Requisitions count to show all.' : SEGMENTS[view].empty} />}

      {exportItems && (
        <ExportDialog onClose={() => setExportItems(null)} filename="purchase_requisitions" noun="requisitions" dateLabel="Request date"
          download={(params) => p2pApi.exportRequisitions(params)} items={exportItems} filterParams={{}} />
      )}
      {showImport && (
        <ImportDialog
          title="Import purchase requisitions"
          intro={<>One row per item. Rows with the same <b>PR Ref</b> become one requisition. Category Code, Project Type (existing / new), Project,
            Item Name, Quantity and Project / Inhouse are required. Each one goes for approval like a requisition raised by hand (Organization › Approval Workflows).</>}
          templateName="purchase_requisition_import_template.csv"
          getTemplate={p2pApi.requisitionImportTemplate}
          upload={async (f) => {
            const r = await p2pApi.importRequisitions(f)
            return {
              summary: [`Requisitions created: ${r.created.length}${r.created.length ? ` (${r.created.map((c) => c.p2p_number).join(', ')})` : ''}`],
              errors: r.errors.map((e) => ({ where: `PR Ref ${e.ref} (row ${e.row})`, reason: e.reason })),
            }
          }}
          onClose={() => setShowImport(false)} onImported={() => setListKey((k) => k + 1)} />
      )}
    </div>
  )
}
