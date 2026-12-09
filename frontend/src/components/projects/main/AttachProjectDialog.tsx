'use client'

// "Attach existing project": pick a running normal project (Planning or Active, not under a main yet) and make it a sub project of this main.
import { useEffect, useState } from 'react'
import { extractErrorMessages } from '@/lib/validation'
import SearchableSelect from '@/components/erp/SearchableSelect'
import { FormSheet, SHEET, SheetError, SheetIcon, sheetBtn, sheetHint, sheetLabel } from '@/components/shared/FormSheet'
import { mainApi, type AttachableProject } from './mainApi'
import type { PmProjectX } from './types'

const byCode = (a: AttachableProject, b: AttachableProject) => a.project_code.localeCompare(b.project_code, undefined, { numeric: true, sensitivity: 'base' })

export default function AttachProjectDialog({ main, onClose, onDone }: { main: PmProjectX; onClose: () => void; onDone: () => void }) {
  const [options, setOptions] = useState<AttachableProject[] | null>(null)
  const [picked, setPicked] = useState('')
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState<string | string[]>('')

  useEffect(() => {
    mainApi.attachable()
      .then((list) => setOptions([...list].sort(byCode)))
      .catch((err) => { setOptions([]); setError(extractErrorMessages(err, 'Could not load the projects. Close this window and try again.')) })
  }, [])

  const attach = async () => {
    const id = Number(picked)
    if (!id) { setError('Choose the project to attach.'); return }
    setBusy(true)
    setError('')
    try {
      await mainApi.attach(id, main.id)
      onDone()
    } catch (err) {
      setError(extractErrorMessages(err, `Could not attach the project to ${main.project_code}. Both projects must be open, and you need to manage both.`))
    } finally {
      setBusy(false)
    }
  }

  return (
    <FormSheet width={600} icon="link" title="Attach existing project" subtitle={`${main.project_code} · ${main.name}`} onClose={onClose} busy={busy}
      footer={<>
        <button data-tour="pm-attach-cancel" type="button" onClick={onClose} disabled={busy} style={sheetBtn('secondary', SHEET.INK, busy)}>Cancel</button>
        <button data-tour="pm-attach-save" type="button" onClick={attach} disabled={busy || !picked} style={sheetBtn('primary', SHEET.BLUE, busy || !picked)}><SheetIcon name="check" size={16} />{busy ? 'Attaching…' : 'Attach'}</button>
      </>}>
      <div style={{ padding: '20px 24px' }}>
        <SheetError error={error} />
        <label style={sheetLabel}>Project to attach</label>
        <SearchableSelect
          value={picked}
          onChange={setPicked}
          options={(options || []).map((p) => ({ value: String(p.id), label: `${p.project_code} — ${p.name}`, description: p.client_name || undefined }))}
          placeholder={options === null ? 'Loading…' : 'Search a project…'}
          disabled={options === null}
        />
        <p style={sheetHint}>
          {options !== null && options.length === 0
            ? 'No project can be attached right now. Only projects that are Open or Active and not already under a main project are listed.'
            : 'Only projects that are Open or Active and not already under a main project are listed. A project can be detached again later.'}
        </p>
      </div>
    </FormSheet>
  )
}
