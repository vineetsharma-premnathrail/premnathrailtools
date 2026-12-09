'use client'

// Overview of a main project: what it is, the roll-up of its sub projects, and the sub projects table.
// A main carries no work (no milestones, tasks, units, machine), so there is nothing else on this page.
import { useState } from 'react'
import Link from 'next/link'
import { projectsApi } from '@/lib/api'
import { formatDate } from '@/lib/format'
import { TEXT } from '@/lib/theme'
import { useCan } from '@/lib/permissions'
import { useVisibility } from '@/lib/visibility'
import { VisSection } from '@/lib/visibilityComponents'
import { extractErrorMessages } from '@/lib/validation'
import { recordPath } from '@/lib/recordRef'
import { DetailCard, DetailGroup, DetailRow, DetailSummary, Pill, RowCount, TableScroll } from '@/components/shared/ui'
import { FormSheet, SHEET, SheetIcon, sheetBtn } from '@/components/shared/FormSheet'
import { ErrorBanner, Notice, PRIORITY_HEX, PRIORITY_LABELS, PROJECT_HEX, PROJECT_LABELS, ProgressBar, StagePills, actionBtn, tdStyle, thStyle } from '@/components/projects/work/pmUi'
import MainProjectFields, { type MainFormValues, validateMainForm } from './MainProjectFields'
import type { MainSubsResponse, PmProjectX } from './types'

const inr = (n?: number | null) => (n === null || n === undefined ? null : `₹${n.toLocaleString('en-IN', { maximumFractionDigits: 2 })}`)

function Tile({ label, children, hint }: { label: string; children: React.ReactNode; hint?: string }) {
  return (
    <div title={hint} style={{ flex: '1 1 170px', minWidth: 150, padding: '12px 14px', borderRadius: 12, border: '1px solid #e2e8f0', background: '#f8fafc' }}>
      <div style={{ fontSize: 11.5, fontWeight: 700, letterSpacing: '.04em', textTransform: 'uppercase', color: TEXT.muted, marginBottom: 6 }}>{label}</div>
      <div style={{ fontSize: 15, fontWeight: 700, color: TEXT.heading }}>{children}</div>
    </div>
  )
}

export default function MainOverview({ project, subs, subsError, subsLoading, onProjectUpdate }: {
  project: PmProjectX
  subs: MainSubsResponse | null
  subsError: string | string[]
  subsLoading: boolean
  onProjectUpdate: () => void
}) {
  const { can } = useCan()
  // Role Visibility: the same Overview blocks a role may hide on a normal project (budget, record).
  const vis = useVisibility('projects:all_projects')
  const closed = ['closed', 'cancelled'].includes(project.status)
  const canEdit = project.can_manage && can('projects', 'overview', 'edit') && !closed
  const [editing, setEditing] = useState(false)
  const [form, setForm] = useState<MainFormValues>(() => toForm(project))
  const [saving, setSaving] = useState(false)
  const [error, setError] = useState<string | string[]>('')

  const save = async () => {
    const missing = validateMainForm(form, true)
    if (missing.length) { setError(missing); return }
    setSaving(true)
    setError('')
    try {
      // Dates are not edited here: on a main they follow the sub projects.
      await projectsApi.update(project.id, {
        name: form.name.trim(), client_name: form.client_name.trim(), description: form.description.trim() || null,
        project_manager_id: form.project_manager_id ? Number(form.project_manager_id) : null, priority: form.priority || 'standard',
      })
      setEditing(false)
      onProjectUpdate()
    } catch (err) {
      setError(extractErrorMessages(err, 'Could not save the main project. Check the fields and try again; only management or the program manager can edit it.'))
    } finally {
      setSaving(false)
    }
  }

  const r = subs?.rollup
  const rows = subs?.subs || []
  const counts = r ? Object.entries(r.status_counts).filter(([, n]) => n > 0) : []
  // The server sends budget_hidden when this user lacks Overview view: no money tiles then.
  const budget = r?.budget_hidden ? null : inr(r?.budget_total)
  const spend = r?.budget_hidden ? null : inr(r?.spend_total)
  const showBudgetCol = vis.showSection('detail_record')

  return (
    <div>
      <DetailCard tour="pm-main-details">
        <DetailSummary
          title={project.name}
          text={project.description || (canEdit ? 'No description yet — use Edit to say what the whole programme delivers.' : undefined)}
          meta={<>
            <span>Customer <strong style={{ color: SHEET.INK }}>{project.client_name || '—'}</strong></span>
            <span>·</span>
            <span>Program manager <strong style={{ color: SHEET.INK }}>{project.project_manager_name || '—'}</strong></span>
            <span>·</span>
            <ProgressBar value={r?.progress_percent ?? project.progress_percent} width={90} />
          </>}
          actions={canEdit ? <button data-tour="pm-main-edit-btn" type="button" onClick={() => { setForm(toForm(project)); setError(''); setEditing(true) }} style={actionBtn('secondary')}>Edit</button> : undefined}
        />
        {editing && (
          <FormSheet width={760} icon="edit" title="Edit Main Project" subtitle={`${project.project_code} · ${project.name}`} onClose={() => setEditing(false)} busy={saving}
            footer={<>
              <button type="button" onClick={() => setEditing(false)} disabled={saving} style={sheetBtn('secondary', SHEET.INK, saving)}>Cancel</button>
              <button type="button" onClick={save} disabled={saving} style={sheetBtn('primary', SHEET.BLUE, saving)}><SheetIcon name="check" size={16} />{saving ? 'Saving…' : 'Save'}</button>
            </>}>
            <div style={{ padding: '20px 24px' }}>
              <ErrorBanner error={error} />
              <MainProjectFields value={form} onChange={setForm} isEdit />
            </div>
          </FormSheet>
        )}

        <DetailGroup title="Roll-up of the sub projects">
          <div data-tour="pm-main-kpis" style={{ display: 'flex', flexWrap: 'wrap', gap: 10, padding: '8px 0' }}>
            <Tile label="Progress" hint="Average of the sub projects that are not cancelled"><ProgressBar value={r?.progress_percent ?? project.progress_percent} width={110} /></Tile>
            <Tile label="Sub projects" hint="All sub projects of this main project">{project.sub_count ?? rows.length}</Tile>
            <Tile label="Stage" hint="Sub projects delivered or closed, out of those not cancelled">{r?.stage_summary || project.lifecycle_stage_label || '—'}</Tile>
            <Tile label="Starts">{r?.start_date ? formatDate(r.start_date) : project.start_date ? formatDate(project.start_date) : '—'}</Tile>
            <Tile label="Target date" hint="Latest target date of the sub projects">{r?.target_handover_date ? formatDate(r.target_handover_date) : project.target_handover_date ? formatDate(project.target_handover_date) : '—'}</Tile>
            {(budget || spend) && (
              <VisSection vis={vis} k="detail_budget">
                {budget && <Tile label="Budget" hint={r?.budget_partial ? "Only the sub projects you can open" : "Sum of the Finance budgets linked to the sub projects"}>{budget}</Tile>}
                {spend && <Tile label="Spent" hint={r?.budget_partial ? "Only the sub projects you can open" : "Sum of the spend booked on the sub projects"}>{spend}</Tile>}
              </VisSection>
            )}
          </div>
          {counts.length > 0 && (
            <div style={{ display: 'flex', gap: 6, flexWrap: 'wrap', padding: '4px 0 8px' }}>
              {counts.map(([st, n]) => <Pill key={st} label={`${n} ${PROJECT_LABELS[st] || st}`} hex={PROJECT_HEX[st] || '#64748b'} />)}
            </div>
          )}
        </DetailGroup>
        <DetailGroup title="Record" last>
          <DetailRow label="Priority"><Pill label={PRIORITY_LABELS[project.priority] || project.priority} hex={PRIORITY_HEX[project.priority] || '#64748b'} /></DetailRow>
          <DetailRow label="Status"><Pill label={PROJECT_LABELS[project.status] || project.status} hex={PROJECT_HEX[project.status] || '#64748b'} /></DetailRow>
          <DetailRow label="Created by">{project.created_by_name ? `${project.created_by_name}${project.created_at ? ` on ${formatDate(project.created_at)}` : ''}` : null}</DetailRow>
          {project.closure_date && <DetailRow label="Closed">{`${formatDate(project.closure_date)}${project.closed_by_name ? ` by ${project.closed_by_name}` : ''}`}</DetailRow>}
        </DetailGroup>
      </DetailCard>

      <DetailCard tour="pm-main-subs">
        <p style={{ fontSize: 13, fontWeight: 700, color: TEXT.heading, margin: '0 0 10px' }}>Sub projects</p>
        <ErrorBanner error={subsError} />
        {subsLoading && !subs ? <p style={{ fontSize: 13, color: TEXT.muted, margin: 0 }}>Loading…</p> : rows.length === 0 && !(subs?.hidden_sub_count) ? (
          <p style={{ fontSize: 13, color: TEXT.muted, margin: 0 }}>
            No sub projects yet.{' '}{!closed && project.can_manage ? 'Use Add sub project to create one, or Attach existing project to bring in a project that is already running.' : ''}
          </p>
        ) : (
          <TableScroll minWidth={900}>
            <table style={{ width: '100%', borderCollapse: 'collapse' }}>
              <thead><tr>
                <th style={{ ...thStyle, whiteSpace: 'nowrap' }}>Project No.<RowCount count={rows.length} /></th>
                {['Name', 'Project manager', 'Status', 'Stage', 'Progress', 'Target date', ...(showBudgetCol ? ['Finance budget'] : [])].map((h) => <th key={h} style={{ ...thStyle, whiteSpace: 'nowrap' }}>{h}</th>)}
              </tr></thead>
              <tbody>
                {rows.map((s) => (
                  <tr key={s.id}>
                    <td style={{ ...tdStyle, fontWeight: 700, whiteSpace: 'nowrap' }}>
                      <Link href={recordPath('/dashboard/projects', s)} style={{ color: '#2563eb', textDecoration: 'none' }}>{s.project_code}</Link>
                    </td>
                    <td style={tdStyle}>{s.name}{s.client_name && s.client_name !== project.client_name ? <div style={{ fontSize: 11.5, color: TEXT.muted }}>{s.client_name}</div> : null}</td>
                    <td style={tdStyle}>{s.project_manager_name || '—'}</td>
                    <td style={{ ...tdStyle, whiteSpace: 'nowrap' }}>
                      <Pill label={PROJECT_LABELS[s.status] || s.status} hex={PROJECT_HEX[s.status] || '#64748b'} />
                      {s.held_by_parent && <div style={{ fontSize: 11, color: TEXT.muted, marginTop: 2 }}>held with the main</div>}
                    </td>
                    <td style={tdStyle}><StagePills stage={s.lifecycle_stage} label={s.lifecycle_stage_label} status={null} /></td>
                    <td style={tdStyle}><ProgressBar value={s.progress_percent} width={70} /></td>
                    <td style={{ ...tdStyle, whiteSpace: 'nowrap' }}>{s.target_handover_date ? formatDate(s.target_handover_date) : '—'}</td>
                    {showBudgetCol && <td style={tdStyle}>{s.internal_order_code || '—'}</td>}
                  </tr>
                ))}
              </tbody>
            </table>
          </TableScroll>
        )}
        {!!subs?.hidden_sub_count && (
          <div style={{ marginTop: 12 }}>
            <Notice tone="info">+{subs.hidden_sub_count} sub project{subs.hidden_sub_count === 1 ? '' : 's'} you can&apos;t open. They are counted in the roll-up above; ask their project managers or an admin for access.</Notice>
          </div>
        )}
        {r && r.open_sub_codes.length > 0 && project.status !== 'closed' && (
          <p style={{ fontSize: 12.5, color: TEXT.muted, margin: '10px 0 0' }}>Still open: {r.open_sub_codes.join(', ')}. The main project can be closed once every sub project is closed or cancelled.</p>
        )}
      </DetailCard>
    </div>
  )
}

function toForm(p: PmProjectX): MainFormValues {
  return {
    project_code: p.project_code, name: p.name, client_name: p.client_name || '', project_manager_id: p.project_manager_id ? String(p.project_manager_id) : '',
    priority: p.priority || 'standard', description: p.description || '', start_date: '', target_handover_date: '',
  }
}
