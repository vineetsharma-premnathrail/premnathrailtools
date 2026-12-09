'use client'

// "New Project" > Main project: a programme that groups sub projects. One small form, no machine.
import { useState } from 'react'
import { useRouter } from 'next/navigation'
import { FormPage, SHEET, SheetIcon, sheetBtn } from '@/components/shared/FormSheet'
import ProjectsNav from '@/components/projects/ProjectsNav'
import DraftBanner from '@/components/shared/DraftBanner'
import { useFormDraft } from '@/lib/formDraft'
import { extractErrorMessages } from '@/lib/validation'
import { recordPath } from '@/lib/recordRef'
import { ErrorBanner } from '@/components/projects/work/pmUi'
import MainProjectFields, { emptyMainForm, mainFormToCreate, validateMainForm } from './MainProjectFields'
import { mainApi } from './mainApi'

export default function NewMainProject({ onBack }: { onBack: () => void }) {
  const router = useRouter()
  const [form, setForm] = useState(emptyMainForm())
  const [saving, setSaving] = useState(false)
  const [error, setError] = useState<string | string[]>('')
  const draft = useFormDraft('projects-main-new', form, (d) => setForm({ ...emptyMainForm(), ...d }))

  const save = async () => {
    const missing = validateMainForm(form)
    if (missing.length) { setError(missing); return }
    setSaving(true)
    setError('')
    try {
      const created = await mainApi.create(mainFormToCreate(form))
      draft.clear()
      router.push(recordPath('/dashboard/projects', created))
    } catch (err) {
      setError(extractErrorMessages(err, 'Could not create the main project. Check the fields above and try again; only management can create projects.'))
    } finally {
      setSaving(false)
    }
  }

  return (
    <FormPage nav={<ProjectsNav />} icon="flag" title="Add New Main Project" tour="pm-new-main-form"
      subtitle="A main project groups sub projects of one customer programme. It carries no work itself: milestones, tasks and purchases live on its sub projects."
      onBack={onBack} backTour="pm-new-back"
      footer={<>
        <button data-tour="pm-new-main-cancel" type="button" onClick={onBack} disabled={saving} style={sheetBtn('secondary', SHEET.INK, saving)}>Cancel</button>
        <button data-tour="pm-new-main-save" type="button" onClick={save} disabled={saving} style={sheetBtn('primary', SHEET.BLUE, saving)}><SheetIcon name="check" size={16} />{saving ? 'Creating…' : 'Create main project'}</button>
      </>}>
      <div style={{ padding: '20px 24px' }}>
        <DraftBanner draft={draft} />
        <ErrorBanner error={error} />
        <MainProjectFields value={form} onChange={setForm} />
      </div>
    </FormPage>
  )
}
