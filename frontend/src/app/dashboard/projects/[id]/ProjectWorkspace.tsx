'use client'

import { useState } from 'react'
import { useRouter, useSearchParams } from 'next/navigation'
import { PmProjectAction } from '@/types'
import { projectsApi } from '@/lib/api'
import { TEXT } from '@/lib/theme'
import { formatDate } from '@/lib/format'
import { recordHref } from '@/lib/recordRef'
import { Pill, secondaryBtnStyle } from '@/components/shared/ui'
import RecordLink from '@/components/projects/RecordLink'
import { isMainProject, PmProjectX } from '@/components/projects/main/types'
import { mainApi } from '@/components/projects/main/mainApi'
import { useMainSubs } from '@/components/projects/main/useMainSubs'
import MainOverview from '@/components/projects/main/MainOverview'
import MainTimeline from '@/components/projects/main/MainTimeline'
import AttachProjectDialog from '@/components/projects/main/AttachProjectDialog'
import { useCan } from '@/lib/permissions'
import { useAuth } from '@/hooks/useAuth'
import { projectsRecordActionsApi } from '@/lib/projectsRecordActionsApi'
import { useVisibility } from '@/lib/visibility'
import ConfirmDialog from '@/components/erp/ConfirmDialog'
import PromptDialog from '@/components/erp/PromptDialog'
import { extractErrorMessages } from '@/lib/validation'
import {
  ErrorBanner, Notice, PROJECT_HEX, PROJECT_LABELS, StagePills, actionBtn, sectionStyle,
} from '@/components/projects/work/pmUi'
import OverviewTab from './tabs/OverviewTab'
import DocumentsTab from './tabs/DocumentsTab'
import TasksTab from './tabs/TasksTab'
import ProjectHistoryTab from './tabs/ProjectHistoryTab'
import UnitsTab from './tabs/UnitsTab'
import { PurchasesHistory, StoreIssuesHistory, TaskHistory, projectHistoryApi } from '@/components/projects/ProjectHistoryTables'

// WBS, Discussions and Activity Log were removed from the UI: a project is
// its details, its milestones, documents and history. Old ?tab= links open
// Overview. ?tab=Tasks opens the Tasks history tab (before the Milestones rename it opened Milestones).
// Units = department 360 view: per vehicle / lot on old sales-order projects, one "Whole project" row otherwise.
// Store Issues / Purchases / Tasks = what was issued, bought and done for the project (features of History:
// projects:project_history.store_issues / purchases / task_history).
// A main project (groups sub projects, carries no work) has only Overview, Timeline, Documents and Activity.
const TABS = ['Overview', 'Milestones', 'Units', 'Store Issues', 'Purchases', 'Tasks', 'Documents', 'History', 'Timeline', 'Activity'] as const
const MAIN_TABS: readonly typeof TABS[number][] = ['Overview', 'Timeline', 'Documents', 'Activity']
const TAB_KEYS: Record<typeof TABS[number], string> = {
  Overview: 'overview', Milestones: 'overview', Units: 'overview', 'Store Issues': 'project_history', Purchases: 'project_history', Tasks: 'project_history',
  Documents: 'documents', History: 'project_history', Timeline: 'overview', Activity: 'project_history',
}
const HISTORY_FEATURES: Partial<Record<typeof TABS[number], string>> = { 'Store Issues': 'store_issues', Purchases: 'purchases', Tasks: 'task_history' }

// Lifecycle buttons per status — management / the project manager only.
// Projects close from the closure panel on Overview. Hold / Cancel / Reopen (owner, 2026-12-10)
// ask for a reason; the server checks Overview › "Hold, cancel & reopen the project" too.
type ActionDef = { action: PmProjectAction | 'reopen'; label: string; kind: 'primary' | 'secondary' | 'danger'; prompt?: string; confirm: string; disabledReason?: string }
const CANCEL_DEF: ActionDef = { action: 'cancel', label: 'Cancel project', kind: 'danger', prompt: 'Why is this project cancelled? Its open milestones and tasks are cancelled with it and everyone on them is told. It can be reopened later.', confirm: '' }
const REOPEN_DEF: ActionDef = { action: 'reopen', label: 'Reopen project', kind: 'primary', prompt: 'Why is this project reopened? The reason is saved in its history and the project manager is told. Work that was cancelled together with the project opens again.', confirm: '' }
const ACTIONS: Record<string, ActionDef[]> = {
  planning: [CANCEL_DEF],
  active: [
    { action: 'hold', label: 'Hold', kind: 'secondary', prompt: 'Why is the project put on hold? Every department sees this reason and open tasks are frozen until it is resumed.', confirm: '' },
    CANCEL_DEF,
  ],
  on_hold: [
    { action: 'resume', label: 'Resume', kind: 'primary', confirm: 'Resume the project? Departments can work on their tasks again.' },
    CANCEL_DEF,
  ],
  closed: [REOPEN_DEF],
  cancelled: [REOPEN_DEF],
}
/** Overview › project_status feature action each lifecycle button needs (core/features/projects.py). */
const STATUS_FEATURE: Partial<Record<ActionDef['action'], 'edit' | 'cancel' | 'approve'>> = { hold: 'edit', resume: 'edit', cancel: 'cancel', reopen: 'approve' }
// Lifecycle buttons of a main project. Hold / Close / Cancel need text: the server checks the sub projects (Close and Cancel
// are refused while one is still open, and the answer names them). Hold puts every active sub project on hold with it.
const MAIN_ACTIONS: Record<string, ActionDef[]> = {
  planning: [
    { action: 'activate', label: 'Activate', kind: 'primary', confirm: 'Activate the main project? It also activates by itself when the first sub project is released.' },
    { action: 'cancel', label: 'Cancel project', kind: 'danger', prompt: 'Why is this main project cancelled? Only possible when no sub project is still open.', confirm: '' },
  ],
  active: [
    { action: 'hold', label: 'Hold', kind: 'secondary', prompt: 'Why is the whole programme put on hold? Every active sub project goes on hold with it, and everyone sees this reason.', confirm: '' },
    { action: 'close', label: 'Close', kind: 'primary', prompt: 'Write a short closure note (final billing, anything still owed to the customer). By closing you confirm the documents of the main project are filed. Only possible when every sub project is closed or cancelled.', confirm: '' },
    { action: 'cancel', label: 'Cancel project', kind: 'danger', prompt: 'Why is this main project cancelled? Only possible when no sub project is still open.', confirm: '' },
  ],
  on_hold: [
    { action: 'resume', label: 'Resume', kind: 'primary', confirm: 'Resume the main project? Sub projects that were put on hold with it become active again; a sub project you held yourself stays on hold.' },
    { action: 'cancel', label: 'Cancel project', kind: 'danger', prompt: 'Why is this main project cancelled? Only possible when no sub project is still open.', confirm: '' },
  ],
  technically_complete: [
    { action: 'close', label: 'Close', kind: 'primary', prompt: 'Write a short closure note (final billing, anything still owed to the customer). By closing you confirm the documents of the main project are filed.', confirm: '' },
  ],
  closed: [REOPEN_DEF],
  cancelled: [REOPEN_DEF],
}

export default function ProjectWorkspace({ project: loaded, onProjectUpdate, onDeleted }: {
  project: PmProjectX
  onProjectUpdate: () => void
  onDeleted: () => void
}) {
  const project = loaded
  const isMain = isMainProject(project)
  const router = useRouter()
  const params = useSearchParams()
  const asked = params.get('tab')
  const initial = (asked as typeof TABS[number]) || 'Overview'
  const { can, canDelete, canFeature } = useCan()
  const { user } = useAuth()
  // Role editor "Preview & choose" (lib/visibility.ts): a sample project, Overview tab only, no Back / actions.
  const vis = useVisibility('projects:all_projects')
  // Milestones is a feature of Overview (core/features/projects.py: projects:overview.milestones).
  const canSeeTab = (t: typeof TABS[number]) => HISTORY_FEATURES[t] ? canFeature('projects', TAB_KEYS[t], HISTORY_FEATURES[t]!, 'view') : t === 'Units' ? canFeature('projects', 'overview', 'units', 'view') : (t === 'Milestones' ? canFeature('projects', 'overview', 'milestones', 'view') : can('projects', TAB_KEYS[t], 'view'))
  const visibleTabs = vis.preview ? (['Overview'] as typeof TABS[number][])
    : isMain ? MAIN_TABS.filter(canSeeTab)
    : TABS.filter((t) => t !== 'Timeline' && t !== 'Activity' && canSeeTab(t))
  const [chosen, setTab] = useState<typeof TABS[number]>(TABS.includes(initial) ? initial : 'Overview')
  const tab = visibleTabs.includes(chosen) ? chosen : visibleTabs[0]
  const [pending, setPending] = useState<ActionDef | null>(null)
  const [confirmDelete, setConfirmDelete] = useState(false)
  const [adminDelete, setAdminDelete] = useState(false)
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState<string | string[]>('')
  const [attaching, setAttaching] = useState(false)
  const [detaching, setDetaching] = useState(false)
  // Sub projects + roll-up of a main; reloaded whenever the main itself reloads.
  const mainSubs = useMainSubs(project.id, isMain ? `${project.status}-${project.sub_count ?? 0}-${project.progress_percent}` : 'none', isMain)

  const run = async (def: ActionDef, text?: string) => {
    setPending(null)
    setBusy(true)
    setError('')
    try {
      if (def.action === 'reopen') {
        await projectsRecordActionsApi.reopenProject(project.id, text || '')
        onProjectUpdate()
        return
      }
      await projectsApi.transition(project.id, {
        action: def.action as PmProjectAction,
        reason: def.action === 'close' && isMain ? undefined : text || undefined,
        // Closing a main: the note is the closure note; the dialog text says the documents are filed.
        ...(def.action === 'close' && isMain ? { closure_note: text || undefined, documents_archived: true } : {}),
      })
      onProjectUpdate()
    } catch (err) {
      setError(extractErrorMessages(err, `Could not ${def.label.toLowerCase()}.`))
    } finally {
      setBusy(false)
    }
  }

  const remove = async (overrideReason?: string) => {
    setConfirmDelete(false)
    setAdminDelete(false)
    try {
      await projectsRecordActionsApi.deleteProject(project.id, overrideReason)
      onDeleted()
    } catch (err) {
      setError(extractErrorMessages(err, 'Could not delete the project.'))
    }
  }

  // Workflow authority (management / PM) AND Overview › Edit in the matrix.
  // Projects that got WBS elements before auto-release existed still sit in
  // Planning — only they get a Release button.
  const legacyRelease: ActionDef[] = project.status === 'planning' && project.milestones_total > 0
    ? [{ action: 'activate', label: 'Release project', kind: 'primary', confirm: 'Release the project? Every department milestone is sent to its department head, who can then create and assign tasks.' }]
    : []
  // A sub project that is on hold only because its main is on hold cannot be resumed on its own (the server refuses too).
  const heldByMain = !isMain && !!project.held_by_parent
  const baseActions = isMain ? (MAIN_ACTIONS[project.status] || []) : [...legacyRelease, ...(ACTIONS[project.status] || [])]
  const guarded = baseActions.map((a) => (heldByMain && a.action === 'resume'
    ? { ...a, disabledReason: `On hold because main project ${project.parent_project_code || ''} is on hold. Resume the main project first.` } : a))
  const mayManage = project.can_manage && can('projects', 'overview', 'edit')
  const actions = mayManage ? guarded.filter((a) => !STATUS_FEATURE[a.action] || canFeature('projects', 'overview', 'project_status', STATUS_FEATURE[a.action]!)) : []
  const mayDelete = project.can_manage && canDelete('projects', 'all_projects', project.created_by_id ?? null)
  const showDelete = mayDelete && (isMain ? (project.sub_count ?? 0) === 0 && project.status === 'planning' : project.status === 'planning' && project.milestones_total === 0)
  // Admin override (2026-12-10): an admin may still delete a project past the Planning rule, with a reason —
  // the server refuses while another module (purchase, store, R&D, design, a machine ...) points at it.
  const showAdminDelete = !showDelete && user?.role === 'admin' && (!isMain || (project.sub_count ?? 0) === 0)
  // Sub projects are added or attached only while the main is Open or Active (the server refuses on hold / closed).
  const mainOpen = isMain && (project.status === 'planning' || project.status === 'active')
  const showAddSub = mainOpen && mayManage && can('projects', 'all_projects', 'create')
  const showAttach = mainOpen && mayManage
  const showDetach = !isMain && !!project.parent_project_id && mayManage
  const detach = async (reason: string) => {
    setDetaching(false)
    setBusy(true)
    setError('')
    try {
      await mainApi.detach(project.id, reason)
      onProjectUpdate()
    } catch (err) {
      setError(extractErrorMessages(err, `Could not detach ${project.project_code} from its main project. You need to manage this project and its main project.`))
    } finally {
      setBusy(false)
    }
  }

  return (
    <div>
      <div style={sectionStyle}>
        <div style={{ display: 'flex', justifyContent: 'space-between', gap: 12, flexWrap: 'wrap', alignItems: 'flex-start' }}>
          <div style={{ minWidth: 0 }}>
            <p style={{ fontSize: 11.5, fontWeight: 600, letterSpacing: '.05em', textTransform: 'uppercase', color: TEXT.muted, margin: '0 0 4px' }}>Project Management</p>
            <div data-tour="pm-proj-badges" style={{ display: 'flex', gap: 10, flexWrap: 'wrap', alignItems: 'center' }}>
              <h1 style={{ fontSize: 22, fontWeight: 700, color: TEXT.heading, margin: 0 }}>{project.project_code}</h1>
              {/* The lifecycle stage is the badge; On hold / Cancelled show as an extra pill.
                  A main has no stage of its own: its badge is the status plus "2 of 5 delivered". */}
              {isMain ? (
                <span style={{ display: 'inline-flex', gap: 6, flexWrap: 'wrap', alignItems: 'center' }}>
                  <Pill label="Main project" hex="#6366f1" />
                  <Pill label={PROJECT_LABELS[project.status] || project.status} hex={PROJECT_HEX[project.status] || '#64748b'} />
                  {project.lifecycle_stage_label && <Pill label={project.lifecycle_stage_label} hex="#475569" title="Sub projects delivered" />}
                </span>
              ) : <StagePills stage={project.lifecycle_stage} label={project.lifecycle_stage_label} status={project.status} />}
            </div>
            {!isMain && project.parent_project_id && (
              <p data-tour="pm-proj-main-link" style={{ fontSize: 13, margin: '6px 0 0' }}>
                <RecordLink base="/dashboard/projects" row={project} idKey="parent_project_id" title="Open the main project">
                  Main: {project.parent_project_code} {project.parent_project_name} ›
                </RecordLink>
              </p>
            )}
            {/* Overview shows the name, client, dates and PM in its summary; the other
                tabs keep one line of context here. */}
            {tab !== 'Overview' && (
              <p style={{ fontSize: 13, color: TEXT.secondary, margin: '6px 0 0', overflowWrap: 'anywhere' }}>
                {project.name}{project.client_name ? ` · ${project.client_name}` : ''} · Closing {formatDate(project.target_handover_date)}
              </p>
            )}
          </div>
          {!vis.preview && <button data-tour="pm-proj-back" type="button" onClick={() => router.push('/dashboard/projects/all')} style={secondaryBtnStyle}>← Back</button>}
        </div>
        {(actions.length > 0 || showDelete || showAdminDelete || showAddSub || showAttach || showDetach) && !vis.preview && (
          <div style={{ display: 'flex', gap: 8, marginTop: 14, flexWrap: 'wrap', justifyContent: 'flex-end' }}>
            {showAddSub && (
              <button data-tour="pm-main-add-sub" type="button" disabled={busy} onClick={() => router.push(recordHref('/dashboard/projects/new', project, 'id', undefined, 'parent'))} style={actionBtn('primary', busy)}>+ Add sub project</button>
            )}
            {showAttach && (
              <button data-tour="pm-main-attach" type="button" disabled={busy} onClick={() => setAttaching(true)} style={actionBtn('secondary', busy)}>Attach existing project</button>
            )}
            {showDetach && (
              <button data-tour="pm-proj-detach" type="button" disabled={busy} onClick={() => setDetaching(true)} style={actionBtn('secondary', busy)}>Detach from main</button>
            )}
            {actions.map((a) => (
              <button key={a.action} data-tour={`pm-proj-action-${a.action}`} type="button" disabled={busy || !!a.disabledReason} title={a.disabledReason} onClick={() => setPending(a)} style={actionBtn(a.kind, busy || !!a.disabledReason)}>{a.label}</button>
            ))}
            {showDelete && (
              <button data-tour="pm-proj-delete" type="button" onClick={() => setConfirmDelete(true)} style={actionBtn('danger')}>Delete</button>
            )}
            {showAdminDelete && (
              <button type="button" onClick={() => setAdminDelete(true)} style={actionBtn('danger')}>Delete (admin)</button>
            )}
          </div>
        )}
        {heldByMain && project.status === 'on_hold' && (
          <div style={{ marginTop: 12 }}>
            <Notice tone="warn">On hold because main project {project.parent_project_code} is on hold. Resume the main project first; this project then continues by itself.</Notice>
          </div>
        )}
        {isMain && project.status === 'technically_complete' && (
          <div style={{ marginTop: 12 }}>
            <Notice tone="info">Every sub project is finished. {project.can_manage ? 'Close the main project when the programme is fully handed over.' : 'The program manager closes the main project.'} Adding or re-opening a sub project makes it Active again.</Notice>
          </div>
        )}
        {!isMain && project.status === 'technically_complete' && (
          <div style={{ marginTop: 12 }}>
            <Notice tone="info">
              Every milestone is achieved. {project.can_manage ? 'Finish the closure checklist and the Final Project Report' : 'The project manager is closing the project'} — see Project closure on the{' '}
              <button type="button" onClick={() => setTab('Overview')} style={{ border: 'none', background: 'none', padding: 0, color: '#4f46e5', fontWeight: 600, cursor: 'pointer', fontSize: 'inherit' }}>Overview</button> tab.
            </Notice>
          </div>
        )}
        {project.status === 'on_hold' && project.hold_reason && <div style={{ marginTop: 12 }}><Notice tone="warn">On hold: {project.hold_reason}</Notice></div>}
        {project.status === 'cancelled' && project.cancel_reason && <div style={{ marginTop: 12 }}><Notice tone="bad">Cancelled: {project.cancel_reason}</Notice></div>}
        <ErrorBanner error={error} />
      </div>

      <div style={{ display: 'flex', flexWrap: 'wrap', gap: 4, marginBottom: 16, borderBottom: '1px solid rgba(0,0,0,0.08)' }}>
        {visibleTabs.map((t) => (
          <button key={t} data-tour={`pm-proj-tab-${t.toLowerCase().replace(' ', '-')}`} type="button" onClick={() => setTab(t)} style={{
            padding: '10px 16px', marginBottom: -1, border: 'none', background: 'none', cursor: 'pointer', fontSize: 13, fontWeight: 600, whiteSpace: 'nowrap',
            color: tab === t ? '#6366f1' : '#78716c', borderBottom: tab === t ? '2px solid #6366f1' : '2px solid transparent',
          }}>{t}</button>
        ))}
      </div>

      {tab === 'Overview' && (isMain
        ? <MainOverview project={project} subs={mainSubs.data} subsError={mainSubs.error} subsLoading={mainSubs.loading} onProjectUpdate={onProjectUpdate} />
        : <OverviewTab project={project} onProjectUpdate={onProjectUpdate} />)}
      {tab === 'Timeline' && isMain && <MainTimeline subs={mainSubs.data} loading={mainSubs.loading} error={mainSubs.error} />}
      {tab === 'Activity' && isMain && <ProjectHistoryTab projectId={project.id} />}
      {tab === 'Milestones' && <TasksTab project={project} />}
      {tab === 'Units' && <UnitsTab project={project} />}
      {tab === 'Store Issues' && <StoreIssuesHistory reloadKey={project.id} load={() => projectHistoryApi.storeIssues('project', project.id)} />}
      {tab === 'Purchases' && <PurchasesHistory reloadKey={project.id} load={() => projectHistoryApi.purchases('project', project.id)} />}
      {tab === 'Tasks' && <TaskHistory reloadKey={project.id} load={() => projectHistoryApi.tasks('project', project.id)} />}
      {tab === 'Documents' && <DocumentsTab project={project} />}
      {tab === 'History' && <ProjectHistoryTab projectId={project.id} />}
      {!tab && <Notice tone="warn">You can see this project&apos;s header, but none of its tabs ({isMain ? 'Overview, Timeline, Documents, Activity' : 'Overview, Milestones, Units, Store Issues, Purchases, Tasks, Documents, History'}). Ask an admin to add &apos;View&apos; on them to one of your roles in Organization › Role &amp; Permissions.</Notice>}

      <ConfirmDialog
        open={!!pending && !pending.prompt}
        title={pending?.label || ''}
        message={pending?.confirm || ''}
        confirmLabel={pending?.label}
        danger={pending?.kind === 'danger'}
        onConfirm={() => pending && run(pending)}
        onCancel={() => setPending(null)}
      />
      <PromptDialog
        open={!!pending?.prompt}
        title={pending?.label || ''}
        message={pending?.prompt}
        confirmLabel={pending?.label}
        danger={pending?.kind === 'danger'}
        requireValue
        onConfirm={(v) => pending && run(pending, v)}
        onCancel={() => setPending(null)}
      />
      <ConfirmDialog
        open={confirmDelete}
        title={isMain ? 'Delete this main project?' : 'Delete this project?'}
        message={isMain ? `Delete ${project.project_code}? It has no sub projects, so nothing else is lost.` : `Delete ${project.project_code}? It has no milestones yet, so nothing else is lost.`}
        confirmLabel="Delete"
        onConfirm={() => remove()}
        onCancel={() => setConfirmDelete(false)}
      />
      <PromptDialog
        open={adminDelete}
        title={`Delete ${project.project_code} (admin)?`}
        message={`Normally only an empty project in Planning is deleted; otherwise it is cancelled so its history is kept. As an admin you can still delete ${project.project_code} with its milestones, tasks, remarks and files — this can't be undone. It is refused while purchase, store, R&D, design or a machine record still points at it. Write the reason for admin override (at least 10 characters); it is recorded in the audit log.`}
        placeholder="Reason for admin override"
        confirmLabel="Delete project"
        danger
        requireValue
        onConfirm={(v) => remove(v)}
        onCancel={() => setAdminDelete(false)}
      />
      <PromptDialog
        open={detaching}
        title={`Detach ${project.project_code} from its main project?`}
        message={`${project.project_code} becomes a normal project again and no longer counts in ${project.parent_project_code || 'the main project'}. It keeps its own status; if it was on hold with the main, it stays on hold until you resume it. Say why — the reason is saved in the history of both projects.`}
        placeholder="Why is it detached?"
        confirmLabel="Detach"
        requireValue
        onConfirm={detach}
        onCancel={() => setDetaching(false)}
      />
      {attaching && <AttachProjectDialog main={project} onClose={() => setAttaching(false)} onDone={() => { setAttaching(false); onProjectUpdate(); mainSubs.reload() }} />}
    </div>
  )
}
