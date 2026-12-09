'use client'

import { Suspense, useEffect, useState } from 'react'
import { useRouter, useSearchParams } from 'next/navigation'
import { useRequireApp } from '@/hooks/useAuth'
import { erpApi, projectsApi } from '@/lib/api'
import { FormPage, SHEET, SheetIcon, sheetBtn, sheetHint, sheetLabel } from '@/components/shared/FormSheet'
import ProjectsNav from '@/components/projects/ProjectsNav'
import MachineForm from '@/components/erp/ProjectForm'
import { ErrorBanner, Notice } from '@/components/projects/work/pmUi'
import { recordPath, useRecordId } from '@/lib/recordRef'
import { useFormDraft } from '@/lib/formDraft'
import DraftBanner from '@/components/shared/DraftBanner'
import SearchableSelect from '@/components/erp/SearchableSelect'
import InvalidRecordLink from '@/components/erp/InvalidRecordLink'
import { segmentBtnStyle } from '@/components/shared/ui'
import { extractErrorMessages } from '@/lib/validation'
import { mainApi } from '@/components/projects/main/mainApi'
import type { MainOption, PmProjectX } from '@/components/projects/main/types'
import NewMainProject from '@/components/projects/main/NewMainProject'

const SUBTITLE = 'Fill the project and its machine once. Then open the project and add its milestones — the first milestone releases it to the departments.'

/** The main project a new normal project will belong to (a sub project). */
type ParentPick = { id: number; code: string; name: string; client: string; customerId: number | null }

// ?parent=<signed link of a main project> comes from the main's "Add sub project" button.
export default function NewProjectPage() {
  return <Suspense fallback={null}><NewProjectInner /></Suspense>
}

function NewProjectInner() {
  const { user, isAuthorized, isLoading } = useRequireApp('projects')
  const router = useRouter()
  const search = useSearchParams()
  const { id: presetId, error: presetError } = useRecordId(search.get('parent'))
  // Step 1 asks what is being created: a normal project (as today) or a main project that groups sub projects.
  const [kind, setKind] = useState<'normal' | 'main' | null>(null)
  const [pick, setPick] = useState<'normal' | 'main'>('normal')
  const [parent, setParent] = useState<ParentPick | null>(null)
  const [mains, setMains] = useState<MainOption[]>([])
  const [mainsError, setMainsError] = useState<string | string[]>('')
  const [presetNote, setPresetNote] = useState<string | string[]>('')
  // The project name is the only project field; it sits on the machine form's Machine Identity tab.
  // Project number (next PEW), project manager (= creator), SO number and dates are not asked: they
  // default or stay empty and are set later on the project's Overview / milestones. Client company and
  // customer PO are typed in the machine tabs; the server copies them to the project.
  const [name, setName] = useState('')
  const [canCreate, setCanCreate] = useState<boolean | null>(null)
  // The machine fields have their own draft inside the machine form.
  const draft = useFormDraft(canCreate && kind === 'normal' ? 'projects-project-name-new' : null, { name },
    (d) => setName(d.name || ''))

  useEffect(() => {
    if (!isAuthorized) return
    projectsApi.meta().then((m) => setCanCreate(m.can_create)).catch(() => setCanCreate(false))
  }, [isAuthorized])

  // Mains this user may add a sub project to (for the optional "Part of main project" field).
  useEffect(() => {
    if (!isAuthorized || !canCreate) return
    mainApi.options().then(setMains).catch((err) => setMainsError(extractErrorMessages(err, 'Could not load the main projects. Reload the page; you can still create a normal project without one.')))
  }, [isAuthorized, canCreate])

  // Opened from a main's "Add sub project": go straight to the normal form with that main chosen.
  useEffect(() => {
    if (!presetId || !canCreate) return
    projectsApi.get(presetId).then((p: PmProjectX) => {
      if (p.project_kind !== 'main') { setPresetNote(`${p.project_code} is not a main project, so a sub project cannot be added to it. Choose a main project below.`); return }
      if (p.status !== 'planning' && p.status !== 'active') { setPresetNote(`Main project ${p.project_code} is ${p.status.replace(/_/g, ' ')}; sub projects can only be added while it is Planning or Active. Resume it first, or choose another main project.`); return }
      setParent({ id: p.id, code: p.project_code, name: p.name, client: p.client_name || '', customerId: p.customer_id ?? null })
      setKind('normal')
    }).catch((err) => setPresetNote(extractErrorMessages(err, 'Could not open the main project you came from. Choose it again below.')))
  }, [presetId, canCreate])

  if (isLoading || !isAuthorized) return null
  if (presetError) return (<div><ProjectsNav /><InvalidRecordLink message={presetError} listHref="/dashboard/projects/all" listLabel="Back to projects" /></div>)

  if (canCreate === false) {
    return (
      <FormPage nav={<ProjectsNav />} icon="flag" title="Add New Project" subtitle={SUBTITLE} onBack={() => router.back()} backTour="pm-new-back" tour="pm-new-form"
        footer={<button data-tour="pm-new-cancel" type="button" onClick={() => router.back()} style={sheetBtn('secondary', SHEET.INK)}>Back</button>}>
        <div style={{ padding: '20px 24px' }}>
          <Notice tone="warn">
            Only authorised management can create projects — Directors, Senior managers, or users an admin grants
            &quot;Project Management › All Projects › Create&quot; in Users › Permission Matrix.
          </Notice>
        </div>
      </FormPage>
    )
  }
  if (canCreate === null) return null

  // Step 1: what is being created.
  if (kind === null) {
    const options = mains.map((m) => ({ value: String(m.id), label: `${m.project_code} — ${m.name}`, description: m.client_name || undefined }))
    return (
      <FormPage nav={<ProjectsNav />} icon="flag" title="Add New Project" tour="pm-new-kind"
        subtitle="Choose what you are creating. A normal project is one machine or order; a main project groups several sub projects of one customer programme."
        onBack={() => router.back()} backTour="pm-new-back"
        footer={<>
          <button data-tour="pm-new-cancel" type="button" onClick={() => router.back()} style={sheetBtn('secondary', SHEET.INK)}>Cancel</button>
          <button data-tour="pm-new-continue" type="button" onClick={() => setKind(pick)} style={sheetBtn('primary', SHEET.BLUE)}><SheetIcon name="right" size={16} />Continue</button>
        </>}>
        <div style={{ padding: '20px 24px', maxWidth: 760 }}>
          {presetNote && <Notice tone="warn">{Array.isArray(presetNote) ? presetNote.join(' ') : presetNote}</Notice>}
          <ErrorBanner error={mainsError} />
          <label style={sheetLabel}>What are you creating?</label>
          <div data-tour="pm-new-kind-choice" style={{ display: 'flex', gap: 8, flexWrap: 'wrap', marginBottom: 6 }}>
            <button type="button" aria-pressed={pick === 'normal'} onClick={() => setPick('normal')} style={segmentBtnStyle(pick === 'normal')}>Normal project</button>
            <button type="button" aria-pressed={pick === 'main'} onClick={() => setPick('main')} style={segmentBtnStyle(pick === 'main')}>Main project</button>
          </div>
          <p style={sheetHint}>
            {pick === 'main'
              ? 'Main project: groups sub projects of one customer programme and shows them together. It carries no work of its own: milestones, tasks and purchases live on its sub projects.'
              : 'Normal project: one order or machine, with its own milestones, tasks and purchases.'}
          </p>
          {pick === 'normal' && (
            <div data-tour="pm-new-parent" style={{ marginTop: 18, maxWidth: 520 }}>
              <label style={sheetLabel}>Part of main project <span style={{ fontSize: 12, color: SHEET.MUTED, fontWeight: 400 }}>(optional)</span></label>
              <SearchableSelect
                value={parent ? String(parent.id) : ''}
                onChange={(v) => {
                  const m = mains.find((x) => String(x.id) === v)
                  setParent(m ? { id: m.id, code: m.project_code, name: m.name, client: m.client_name || '', customerId: m.customer_id ?? null } : null)
                }}
                options={[{ value: '', label: 'Not part of a main project' }, ...options]}
                placeholder="Not part of a main project"
              />
              <p style={sheetHint}>
                {mains.length === 0
                  ? 'No main project is open for new sub projects right now (a main must be Planning or Active, and you must be management or its program manager).'
                  : 'Pick a main project to make the new project one of its sub projects. The customer is filled in from the main project.'}
              </p>
            </div>
          )}
        </div>
      </FormPage>
    )
  }

  if (kind === 'main') return <NewMainProject onBack={() => router.back()} />

  const parentLine = parent ? (
    <Notice tone="info">
      Sub project of <strong>{parent.code}</strong> — {parent.name}.{' '}
      <button type="button" onClick={() => { setKind(null) }} style={{ border: 'none', background: 'none', padding: 0, color: '#1d4ed8', fontWeight: 700, cursor: 'pointer', fontSize: 'inherit' }}>Change</button>
    </Notice>
  ) : null

  return (
    <MachineForm
      key={parent ? `sub-${parent.id}` : 'normal'}
      nav={<ProjectsNav />}
      title={parent ? 'Add New Sub Project' : 'Add New Project'}
      subtitle={parent ? `Part of ${parent.code} ${parent.name}. The customer is filled in from the main project; change it if this sub project is for someone else.` : SUBTITLE}
      submitLabel="Create project"
      currentUserId={user?.id}
      // A chosen main fills the customer (the form then has no saved draft of its own; the name still does).
      initial={parent ? { client_company: parent.client, ...(parent.customerId ? { customer_id: parent.customerId } : {}) } : undefined}
      projectName={{ value: name, onChange: setName, banner: <>{parentLine}{draft.restored ? <DraftBanner draft={draft} /> : null}</> }}
      onCancel={() => router.back()}
      onSubmit={async (machine, files, shareOptions) => {
        const created = await projectsApi.createWithMachine({
          name: name.trim(),
          machine,
          ...(parent ? { parent_project_id: parent.id } : {}),
        })
        draft.clear()
        let uploadFailed = false
        if (files.length > 0 && created.machine_id) {
          try { await erpApi.uploadProjectAttachments(created.machine_id, files, shareOptions) } catch { uploadFailed = true }
        }
        // The project exists either way; if the files did not upload, Overview says so and the files can be added on the machine record.
        router.push(`${recordPath('/dashboard/projects', created)}${uploadFailed ? '?files=failed' : ''}`)
      }}
    />
  )
}
