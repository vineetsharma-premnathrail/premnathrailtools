'use client'

// The fields of a main project. Used by the New Project page (create) and by Edit on the main's Overview.
import { useEffect, useState } from 'react'
import { usersApi } from '@/lib/api'
import type { DirectoryUser } from '@/types'
import DateField from '@/components/erp/DateField'
import SearchableSelect from '@/components/erp/SearchableSelect'
import Select from '@/components/shared/Select'
import { Optional, Req, SheetSection, sheetHint, sheetInput, sheetLabel } from '@/components/shared/FormSheet'
import { PRIORITY_LABELS } from '@/components/projects/work/pmUi'
import type { MainProjectCreate } from './types'

export type MainFormValues = {
  project_code: string
  name: string
  client_name: string
  project_manager_id: string
  priority: string
  description: string
  start_date: string
  target_handover_date: string
}

export const emptyMainForm = (): MainFormValues => ({
  project_code: '', name: '', client_name: '', project_manager_id: '', priority: 'standard', description: '', start_date: '', target_handover_date: '',
})

/** Same rules as the server, so the person sees the fix before saving. */
export function validateMainForm(f: MainFormValues, isEdit = false): string[] {
  const out: string[] = []
  if (!f.name.trim()) out.push('Main project name is required, e.g. "Mumbai Metro Line 3 rolling stock programme".')
  if (!f.client_name.trim()) out.push('Customer is required. Type the customer the whole programme is for; every sub project starts with this customer.')
  if (!isEdit && f.project_code.trim() && !/^MP-/i.test(f.project_code.trim())) out.push('A main project number starts with MP-, e.g. MP-2026-03. Leave it blank to get the next number.')
  if (f.start_date && f.target_handover_date && f.target_handover_date < f.start_date) out.push('The end date is before the start date.')
  return out
}

export const mainFormToCreate = (f: MainFormValues): MainProjectCreate => ({
  project_code: f.project_code.trim().toUpperCase() || null,
  name: f.name.trim(),
  client_name: f.client_name.trim(),
  description: f.description.trim() || null,
  project_manager_id: f.project_manager_id ? Number(f.project_manager_id) : null,
  priority: f.priority || 'standard',
  start_date: f.start_date || null,
  target_handover_date: f.target_handover_date || null,
})

const row: React.CSSProperties = { display: 'flex', flexWrap: 'wrap', gap: 14, marginBottom: 14 }

export default function MainProjectFields({ value, onChange, isEdit = false }: { value: MainFormValues; onChange: (v: MainFormValues) => void; isEdit?: boolean }) {
  const [users, setUsers] = useState<DirectoryUser[]>([])
  useEffect(() => { usersApi.directory().then(setUsers).catch(() => setUsers([])) }, [])
  const set = (k: keyof MainFormValues, v: string) => onChange({ ...value, [k]: v })
  return (
    <>
      <SheetSection icon="list" title="Main project">
        <div style={row}>
          <div data-tour="pm-main-name" style={{ flex: '1 1 300px', maxWidth: 520 }}>
            <label style={sheetLabel}>Main project name <Req /></label>
            <input style={sheetInput} value={value.name} onChange={(e) => set('name', e.target.value)} placeholder="e.g. Mumbai Metro Line 3 rolling stock programme" />
          </div>
          <div data-tour="pm-main-customer" style={{ flex: '1 1 260px', maxWidth: 400 }}>
            <label style={sheetLabel}>Customer <Req /></label>
            <input style={sheetInput} value={value.client_name} onChange={(e) => set('client_name', e.target.value)} placeholder="e.g. IRCON International Limited" />
            <p style={sheetHint}>New sub projects start with this customer; each sub can still change it.</p>
          </div>
        </div>
        <div style={row}>
          <div data-tour="pm-main-manager" style={{ flex: '1 1 260px', maxWidth: 400 }}>
            <label style={sheetLabel}>Program manager <Optional /></label>
            <SearchableSelect
              value={value.project_manager_id}
              onChange={(v) => set('project_manager_id', v)}
              options={users.map((u) => ({ value: String(u.id), label: `${u.name}${u.designation ? ` — ${u.designation}` : ''}` }))}
              placeholder={isEdit ? 'Select the program manager…' : 'Blank = you'}
            />
          </div>
          <div data-tour="pm-main-priority" style={{ flex: '0 1 200px', minWidth: 170 }}>
            <label style={sheetLabel}>Priority</label>
            <Select aria-label="Priority" value={value.priority} onChange={(e) => set('priority', e.target.value)}>
              {Object.entries(PRIORITY_LABELS).map(([k, v]) => <option key={k} value={k}>{v}</option>)}
            </Select>
          </div>
          {!isEdit && (
            <div data-tour="pm-main-code" style={{ flex: '0 1 220px', minWidth: 180 }}>
              <label style={sheetLabel}>Main project number <Optional /></label>
              <input style={sheetInput} value={value.project_code} onChange={(e) => set('project_code', e.target.value.toUpperCase())} placeholder="Blank = next number (MP-2026-01)" />
            </div>
          )}
        </div>
        <div data-tour="pm-main-description">
          <label style={sheetLabel}>Description <Optional /></label>
          <textarea style={{ ...sheetInput, minHeight: 80, resize: 'vertical' }} value={value.description} onChange={(e) => set('description', e.target.value)} placeholder="What the whole programme delivers" />
        </div>
      </SheetSection>
      {!isEdit && (
        <SheetSection icon="calendar" title="Planned dates" extra={<Optional />}>
          <div style={{ ...row, marginBottom: 0 }}>
            <div style={{ flex: '0 1 170px', minWidth: 160 }}>
              <label style={sheetLabel}>Start date</label>
              <DateField value={value.start_date} onChange={(v) => set('start_date', v)} />
            </div>
            <div style={{ flex: '0 1 170px', minWidth: 160 }}>
              <label style={sheetLabel}>End date</label>
              <DateField value={value.target_handover_date} onChange={(v) => set('target_handover_date', v)} />
            </div>
          </div>
          <p style={sheetHint}>Once sub projects exist, the dates on the main follow them: earliest start and latest target.</p>
        </SheetSection>
      )}
    </>
  )
}
