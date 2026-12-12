'use client'

import { useEffect, useMemo, useState } from 'react'
import { useParams, useRouter } from 'next/navigation'
import { useRequireApp } from '@/hooks/useAuth'
import { hrApi } from '@/lib/api'
import { useCan } from '@/lib/permissions'
import { useVisibility } from '@/lib/visibility'
import { VisOptionValues, VisSection } from '@/lib/visibilityComponents'
import { HrEmployeeProfile, HrFormField, HrFormRules, HrLookups, HrRuleCondition } from '@/types'
import { TEXT } from '@/lib/theme'
import { useFormDraft } from '@/lib/formDraft'
import DraftBanner from '@/components/shared/DraftBanner'
import { FormPage, SheetSection, SheetIcon, Req, SHEET, sheetBtn, sheetInput, sheetLabel, sheetHint } from '@/components/shared/FormSheet'
import DateField from '@/components/erp/DateField'
import SearchableSelect from '@/components/erp/SearchableSelect'
import ConfirmDialog from '@/components/erp/ConfirmDialog'
import HrNav from '@/components/hr/HrNav'
import { extractErrorMessages } from '@/lib/validation'
import {
  ErrorBanner, StatusPill, EMPLOYMENT_STATUS_LABELS, EMPLOYMENT_TYPE_LABELS,
  WORKER_TYPE_LABELS, RECORD_STATUS_LABELS, RECORD_STATUS_HEX, formatDate,
} from '@/components/hr/masters/masterUi'
import { recordPath, useRecordId } from '@/lib/recordRef'
import { todayIso } from '@/components/hr/admin/adminUi'
import InvalidRecordLink from '@/components/erp/InvalidRecordLink'
import JoiningDocumentsChecklist, { DocumentOwner, StagedDocument, uploadChecklistFile } from '@/components/hr/employee/JoiningDocumentsChecklist'
import EmployeePhotoSlot from '@/components/hr/employee/EmployeePhotoSlot'
import { FamilyMembersEditor, FamilyRow, familyProblems, toFamilyPayload, toFamilyRows } from '@/components/hr/employee/FamilyMembers'
import { chipBtnStyle, smallSecondaryBtnStyle } from '@/components/shared/ui'
import { CONTACT_DESIGNATIONS } from '@/components/crm/constants'

const BLOOD_GROUPS = ['A+', 'A-', 'B+', 'B-', 'AB+', 'AB-', 'O+', 'O-']
const MARITAL = [['single', 'Single'], ['married', 'Married'], ['divorced', 'Divorced'], ['widowed', 'Widowed'], ['other', 'Other']]
const GENDERS = [['male', 'Male'], ['female', 'Female'], ['other', 'Other']]
const WEEKDAYS = [['mon', 'Mon'], ['tue', 'Tue'], ['wed', 'Wed'], ['thu', 'Thu'], ['fri', 'Fri'], ['sat', 'Sat'], ['sun', 'Sun']]

// Every text/select/date field the form edits ('' = empty).
const FIELDS = [
  'employee_code', 'full_name', 'first_name', 'middle_name', 'last_name', 'worker_type', 'worker_type_other',
  'employment_type', 'designation_id', 'employment_status', 'date_of_joining',
  'branch_id', 'work_site_id', 'department_id', 'grade_id', 'reporting_manager_id', 'reporting_profile_id', 'probation_status', 'probation_end_date',
  'confirmation_date', 'contract_start_date', 'contract_end_date', 'shift_id', 'weekly_off',
  'personal_phone', 'personal_email', 'father_name', 'date_of_birth', 'gender', 'gender_other', 'blood_group', 'marital_status', 'marital_status_other',
  'current_address', 'permanent_address',
  'emergency_contact_name', 'emergency_contact_relation', 'emergency_relation_other', 'emergency_contact_phone',
  'work_email', 'portal_role_id', 'link_user_id',
  'contractor_name', 'contractor_worker_id', 'contractor_contact_person', 'contractor_contact_phone', 'contractor_agreement_ref', 'contractor_verification',
  'pan_number', 'aadhaar_number', 'uan_number', 'esic_number', 'safety_induction_status', 'safety_induction_date',
  'medical_clearance_status', 'medical_fitness_date',
  'date_of_exit', 'exit_reason', 'notes',
] as const
// Fields behind HR › Employees features (Organization › Role & Permissions):
// a role without create / edit on the section doesn't see or send them, and
// the server leaves the stored values alone.
const PERSONAL_KEYS = [
  'personal_phone', 'personal_email', 'father_name', 'date_of_birth', 'gender', 'gender_other', 'blood_group', 'marital_status', 'marital_status_other',
  'current_address', 'permanent_address',
  'emergency_contact_name', 'emergency_contact_relation', 'emergency_relation_other', 'emergency_contact_phone',
]
const STATUTORY_KEYS = ['pan_number', 'aadhaar_number', 'uan_number', 'esic_number']
// Yes/No fields, held as 'true' / 'false' / '' (not set).
const BOOL_FIELDS = ['portal_access', 'exit_clearance_done', 'pf_applicable', 'esic_applicable'] as const
type FieldKey = (typeof FIELDS)[number]
type BoolKey = (typeof BOOL_FIELDS)[number]
type FormState = Record<FieldKey | BoolKey, string> & { org_fields_locked: boolean }
const ID_FIELDS: FieldKey[] = ['department_id', 'designation_id', 'grade_id', 'branch_id', 'work_site_id', 'shift_id', 'reporting_manager_id',
  'reporting_profile_id', 'portal_role_id', 'link_user_id']
// Sent only for records without a portal account.
const NO_LOGIN_ONLY: string[] = ['first_name', 'middle_name', 'last_name', 'reporting_profile_id', 'work_email', 'portal_access', 'portal_role_id', 'link_user_id']
// Never sent as they are: full_name is composed from the name parts on the server, and the emergency
// relation's typed text goes out as the relation itself.
const NEVER_SENT: string[] = ['full_name', 'emergency_relation_other']
const NAME_PARTS: FieldKey[] = ['first_name', 'middle_name', 'last_name']
// Same list as backend workforce_rules.EMERGENCY_RELATIONS ('Other' = typed).
const isListedRelation = (v: string, list: string[]) => list.includes(v) && v !== 'Other'
/** A relation outside the list was typed under 'Other': show it that way. */
function splitRelation(f: FormState, rl: HrFormRules): FormState {
  const r = f.emergency_contact_relation
  if (r && !isListedRelation(r, rl.emergency_relations)) return { ...f, emergency_contact_relation: 'Other', emergency_relation_other: r === 'Other' ? '' : r }
  return f
}

function toForm(p: HrEmployeeProfile | null): FormState {
  const f = {} as FormState
  const rec = (p || {}) as unknown as Record<string, unknown>
  for (const k of FIELDS) {
    const val = k === 'full_name' ? p?.name : rec[k]
    f[k] = val === null || val === undefined ? '' : String(val)
  }
  for (const k of BOOL_FIELDS) f[k] = rec[k] === true ? 'true' : rec[k] === false ? 'false' : ''
  // Older records hold only the full name: split it (first word, last word, the rest in the middle).
  if (!f.first_name && f.full_name.trim()) {
    const w = f.full_name.trim().split(/\s+/)
    f.first_name = w[0]
    f.last_name = w.length > 1 ? w[w.length - 1] : ''
    f.middle_name = w.slice(1, -1).join(' ')
  }
  if (!f.employment_status) f.employment_status = 'active'
  if (!f.worker_type) f.worker_type = p ? 'office' : 'factory'
  if (!f.probation_status) f.probation_status = 'not_applicable'
  f.org_fields_locked = p?.has_profile ? p.org_fields_locked !== false : true
  return f
}

// Same evaluation as backend workforce_rules.matches / applies.
function matches(cond: HrRuleCondition, ctx: Record<string, unknown>): boolean {
  if (cond === null) return true
  return cond.some((clause) => Object.entries(clause).every(([k, vals]) => (vals as unknown[]).includes(ctx[k])))
}
const applies = (cond: HrRuleCondition, ctx: Record<string, unknown>) => cond === null || (cond.length > 0 && matches(cond, ctx))

/** The dynamic workforce form — one form for office staff, factory / workshop,
 *  housekeeping and pantry. Which fields show and which are required
 *  come from the backend rule table (GET /hr/employees/form-rules), so the form
 *  and the server always agree.
 *  - `user`: a portal account's HR record (create or edit), /hr/employees/[ref]/edit
 *  - `new-worker`: add an employee, /hr/employees/workers/new (with or without portal access)
 *  - `worker`: edit an employee without a portal account, /hr/employees/workers/[ref]/edit */
const ATT_ID_HELP = "Why: each biometric machine sends only the person's User ID on that machine with every punch, and every machine numbers its users itself — so the same person can be 45 on one machine and 112 on another.\nUsed by: linking machine punches to this employee (Attendance › Biometric punches). The Employee ID is not used for this.\nEdited by: HR"
/** Field rows: an even 4-column grid inside the form (2 columns when narrow, 1 on a phone), so rows use the full width. */
const FORM_GRID_CSS = `
.hrp-body{container-type:inline-size}
.hrp-row{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:14px;margin-bottom:14px;align-items:start}
@container (max-width:760px){.hrp-row{grid-template-columns:repeat(2,minmax(0,1fr))}}
@container (max-width:420px){.hrp-row{grid-template-columns:minmax(0,1fr)}.hrp-row>*{grid-column:auto!important}}
`

export default function EmployeeProfileForm({ mode }: { mode: 'user' | 'worker' | 'new-worker' }) {
  const { isAuthorized, isLoading } = useRequireApp('hr')
  const router = useRouter()
  const params = useParams<{ id?: string }>()
  const isWorker = mode !== 'user'
  const isNewWorker = mode === 'new-worker'
  const { id: idResolved, error: linkError } = useRecordId(isNewWorker ? undefined : params?.id)
  const id = idResolved ?? 0
  const { canFeature } = useCan()
  // Role-wise visibility (Organization › Role & Permissions › HR › Employees › Visibility): which coded
  // dropdown values this user may pick and which optional sections show. The server refuses the rest.
  const vis = useVisibility('hr:employees')

  const [emp, setEmp] = useState<HrEmployeeProfile | null>(null)
  const [lookups, setLookups] = useState<HrLookups | null>(null)
  const [rules, setRules] = useState<HrFormRules | null>(null)
  const [form, setForm] = useState<FormState | null>(null)
  const [initial, setInitial] = useState<FormState | null>(null)
  const [loadError, setLoadError] = useState<string[]>([])
  const [errors, setErrors] = useState<string[]>([])
  const [notice, setNotice] = useState('')
  const [saving, setSaving] = useState<'' | 'save' | 'draft' | 'another'>('')
  const [confirmLeave, setConfirmLeave] = useState(false)
  // New record: documents picked before the record exists, uploaded right after it is saved.
  const [staged, setStaged] = useState<StagedDocument[]>([])
  // Family members (separate from the flat field map): rows now / as loaded.
  const [family, setFamily] = useState<FamilyRow[]>([])
  const [familyInitial, setFamilyInitial] = useState<FamilyRow[]>([])
  // Aadhaar is shown masked until the eye button is pressed.
  const [showAadhaar, setShowAadhaar] = useState(false)
  // Bumped when the photo at the top uploads, so the Documents list below reloads.
  const [docsTick, setDocsTick] = useState(0)
  // Attendance ID per biometric machine (machine id -> User ID on that machine), now / as loaded.
  const [attCodes, setAttCodes] = useState<Record<string, string>>({})
  // One Attendance ID for every machine (owner, 2026-12-11); a box per machine only when they differ.
  const [attPerMachine, setAttPerMachine] = useState(false)
  const [attInitial, setAttInitial] = useState<Record<string, string>>({})

  const viewHref = isNewWorker ? '/dashboard/hr/employees' : `/dashboard/hr/employees/${isWorker ? 'workers/' : ''}${params?.id}`

  // Worker categories the role may pick (coded list, so it is known before the rules load), as a stable key.
  const allowedWorkerKey = vis.options('worker_type', Object.keys(WORKER_TYPE_LABELS), (k) => k).join(',')
  const freshForm = (rl: HrFormRules, allowedWorkerTypes: string[]) => {
    const f = toForm(null)
    // A new record starts on the first worker category the role may pick when the usual default is not allowed.
    if (allowedWorkerTypes.length && !allowedWorkerTypes.includes(f.worker_type)) f.worker_type = allowedWorkerTypes[0]
    for (const [k, v] of Object.entries(rl.defaults[f.worker_type] || {})) (f as Record<string, unknown>)[k] = String(v)
    return f
  }

  useEffect(() => {
    if (!isAuthorized) return
    if (isNewWorker) {
      Promise.all([hrApi.getLookups({ include_inactive: true }), hrApi.getWorkforceFormRules()])
        .then(([lk, rl]) => { setLookups(lk); setRules(rl); const f = freshForm(rl, allowedWorkerKey.split(',').filter(Boolean)); setForm(f); setInitial(f) })
        .catch((err) => setLoadError(extractErrorMessages(err, "Couldn't load the form.")))
      return
    }
    if (!id) return
    Promise.all([isWorker ? hrApi.getWorker(id) : hrApi.getEmployee(id), hrApi.getLookups({ include_inactive: true }), hrApi.getWorkforceFormRules()])
      .then(([p, lk, rl]) => {
        setEmp(p)
        setLookups(lk)
        setRules(rl)
        const f = splitRelation(toForm(p), rl)
        if (!p.has_profile) {
          // Pre-match the free-text department/designation on the account.
          const norm = (x?: string | null) => (x || '').trim().toLowerCase()
          const dept = lk.departments.find((d) => norm(d.name) === norm(p.user_department))
          const desig = lk.designations.find((d) => norm(d.name) === norm(p.user_designation))
          if (dept && !f.department_id) f.department_id = String(dept.id)
          if (desig && !f.designation_id) f.designation_id = String(desig.id)
        }
        setForm(f)
        setInitial(f)
        const fam = toFamilyRows(p.family_members)
        setFamily(fam)
        setFamilyInitial(fam)
        const ac = Object.fromEntries((p.attendance_codes || []).map((c) => [String(c.device_id), c.code]))
        setAttCodes(ac)
        setAttInitial(ac)
        setAttPerMachine(new Set(Object.values(ac).filter(Boolean)).size > 1)
      })
      .catch((err) => setLoadError(extractErrorMessages(err, "Couldn't load this employee.")))
  }, [isAuthorized, id, isWorker, isNewWorker, allowedWorkerKey])

  // "+ Add site" / "+ Add department" inside the dropdown opens a name box under it; Save stores the
  // name (site: on its own; department: under the chosen plant) and picks it, so it is listed next time.
  const [adding, setAdding] = useState<'' | 'site' | 'department' | 'designation'>('')
  const [addText, setAddText] = useState('')
  const [addBusy, setAddBusy] = useState(false)
  const startAdd = (what: 'site' | 'department' | 'designation') => (typed: string) => { setAdding(what); setAddText(typed) }
  const saveAdd = async (picked?: { what: 'designation'; name: string }) => {
    const what = picked?.what || adding
    const name = (picked?.name ?? addText).trim()
    if (!what || !name) return
    setAddBusy(true)
    try {
      const payload = { branch_id: form?.branch_id ? Number(form.branch_id) : null, name }
      const row = what === 'site' ? await hrApi.addWorkSite(payload) : what === 'department' ? await hrApi.addDepartment(payload)
        : await hrApi.addDesignation({ name })
      setLookups((lk) => {
        if (!lk) return lk
        const key = what === 'site' ? 'work_sites' : what === 'department' ? 'departments' : 'designations'
        const list = (lk[key] || []).filter((o) => o.id !== row.id)
        return { ...lk, [key]: [...list, row].sort((a, b) => a.name.localeCompare(b.name)) }
      })
      setForm((f) => (f ? (what === 'site' ? { ...f, work_site_id: String(row.id), branch_id: '' }
        : what === 'department' ? { ...f, department_id: String(row.id) } : { ...f, designation_id: String(row.id) }) : f))
      setAdding('')
      setAddText('')
    } catch (err) {
      setErrors(extractErrorMessages(err, what === 'site' ? "Couldn't add the site." : what === 'department' ? "Couldn't add the department." : "Couldn't add the designation."))
      window.scrollTo({ top: 0, behavior: 'smooth' })
    } finally {
      setAddBusy(false)
    }
  }

  const set = (k: FieldKey | BoolKey) => (v: string) => setForm((f) => (f ? { ...f, [k]: v } : f))
  const inp = (k: FieldKey) => ({ value: form?.[k] ?? '', onChange: (e: React.ChangeEvent<HTMLInputElement | HTMLTextAreaElement | HTMLSelectElement>) => set(k)(e.target.value) })

  const rulesByKey = useMemo(() => Object.fromEntries((rules?.fields || []).map((f) => [f.key, f])) as Record<string, HrFormField>, [rules])
  const ctx = useMemo(() => ({
    worker_type: form?.worker_type || 'office', employment_type: form?.employment_type || null,
    employment_status: form?.employment_status || null, portal_access: form?.portal_access === 'true', has_login: !isWorker,
    probation_status: form?.probation_status || 'not_applicable',
    safety_induction_status: form?.safety_induction_status || null, medical_clearance_status: form?.medical_clearance_status || null,
    pf_applicable: form?.pf_applicable === 'true', esic_applicable: form?.esic_applicable === 'true',
  }), [form?.worker_type, form?.employment_type, form?.employment_status, form?.portal_access, form?.probation_status,
    form?.safety_induction_status, form?.medical_clearance_status, form?.pf_applicable, form?.esic_applicable, isWorker])
  const featureAct = isNewWorker || !emp?.has_profile ? 'create' : 'edit'
  const featureHidden = new Set<string>([
    ...(canFeature('hr', 'employees', 'personal', featureAct) ? [] : [...PERSONAL_KEYS, 'family_members']),
    ...(canFeature('hr', 'employees', 'statutory_ids', featureAct) ? [] : STATUTORY_KEYS),
    ...(canFeature('hr', 'employees', 'hr_notes', 'view') ? [] : ['notes']),
  ])
  const visible = (key: string) => { if (featureHidden.has(key)) return false; const r = rulesByKey[key]; return !r || matches(r.visible, ctx) }
  const required = (key: string) => { const r = rulesByKey[key]; return !!r && visible(key) && applies(r.required, ctx) }
  const neededForComplete = (key: string) => { const r = rulesByKey[key]; return !!r && visible(key) && applies(r.complete, ctx) }
  const docOwner: DocumentOwner = useMemo(
    () => (isNewWorker || !id ? null : isWorker ? { kind: 'worker', id } : { kind: 'user', id }), [isNewWorker, isWorker, id])
  const refreshRecord = () => {
    if (!id || isNewWorker) return
    ;(isWorker ? hrApi.getWorker(id) : hrApi.getEmployee(id)).then(setEmp).catch(() => { /* the status pill just stays as it was */ })
  }
  // New employee only. PAN / Aadhaar / UAN / ESIC numbers are never kept in the draft.
  const formDraft = useFormDraft(
    isNewWorker && form && !vis.preview ? 'hr-employee-new' : null,
    form ? Object.fromEntries(Object.entries(form).filter(([k]) => !STATUTORY_KEYS.includes(k))) : {},
    (d: Record<string, unknown>) => setForm((f) => (f ? { ...f, ...d } as FormState : f)),
  )
  const familyChanged = JSON.stringify(toFamilyPayload(family)) !== JSON.stringify(toFamilyPayload(familyInitial))
  // Machines with an Attendance ID box: every approved machine, plus one this record already has a code on.
  const machines = useMemo(() => {
    const list = (lookups?.biometric_devices || []).map((m) => ({ id: m.id, name: m.name, serial: m.code || '', on: m.is_active }))
    for (const c of emp?.attendance_codes || []) if (!list.some((m) => m.id === c.device_id)) list.push({ id: c.device_id, name: c.device_name, serial: c.serial_no, on: false })
    return list
  }, [lookups, emp])
  const attPayload = (codes: Record<string, string>) => machines.map((m) => ({ device_id: m.id, code: (codes[String(m.id)] || '').trim() || null }))
  const attChanged = JSON.stringify(attPayload(attCodes)) !== JSON.stringify(attPayload(attInitial))
  const dirty = !!form && !!initial && (JSON.stringify(form) !== JSON.stringify(initial) || staged.length > 0 || familyChanged || attChanged)
  const onFamilyChange = (rows: FamilyRow[]) => setFamily(rows)

  // A new record takes the worker category's starting values (employment type, induction / medical status…).
  const onWorkerTypeChange = (v: string) => {
    setForm((f) => {
      if (!f) return f
      const next = { ...f, worker_type: v } as FormState
      if (isNewWorker) for (const [k, val] of Object.entries(rules?.defaults[v] || {})) (next as Record<string, unknown>)[k] = String(val)
      return next
    })
  }

  // Coded dropdowns narrowed to the values the user's roles allow; a saved record keeps the value it already holds.
  const codedChoices = (dropdown: string, all: Record<string, string>, current: string): Record<string, string> => {
    const kept = vis.options(dropdown, Object.entries(all), ([k]) => k)
    const keepCurrent = !isNewWorker && !!current && all[current] && !kept.some(([k]) => k === current)
    return Object.fromEntries(keepCurrent ? [...kept, [current, all[current]]] : kept)
  }
  // Active options, plus the currently-selected one even if it's been deactivated.
  const opts = (list: { id: number; name: string; code?: string | null; is_active: boolean; time_range?: string | null }[] | undefined, current: string, withCode = false) =>
    (list || []).filter((o) => o.is_active || String(o.id) === current).map((o) => ({
      value: String(o.id), label: `${withCode && o.code ? `${o.code} · ` : ''}${o.name}${o.time_range ? ` (${o.time_range})` : ''}${o.is_active ? '' : ' (inactive)'}`,
    }))

  // Designation: HR's own list, then the standard names (CRM contact list) not in it yet ('Other' = + Add).
  const designationOptions = (() => {
    const own = opts(lookups?.designations, form?.designation_id || '')
    const have = new Set((lookups?.designations || []).map((d) => d.name.trim().toLowerCase()))
    const std = CONTACT_DESIGNATIONS.filter((d) => d !== 'Other' && !have.has(d.toLowerCase()))
      .map((d) => ({ value: `std:${d}`, label: d, group: 'Standard list' }))
    return [{ value: '', label: '— None —' }, ...own.map((o) => ({ ...o, group: 'HR designations' })), ...std]
  })()

  // Supervisor = one of HR's own employee records (not the Azure account list). A record without a
  // login keeps it as reporting_profile_id; an account holder's manager must have a login (approvals).
  const supKey: FieldKey = isWorker ? 'reporting_profile_id' : 'reporting_manager_id'
  const supValue = form?.[supKey] ?? ''
  const selfProfileId = emp?.profile_id ?? null
  const supervisors = useMemo(() => (lookups?.people || [])
    .filter((p) => (isWorker ? p.profile_id != null : !!p.user_id) && (p.profile_id == null || p.profile_id !== selfProfileId) && (isWorker || p.user_id !== id))
    .map((p) => ({ ...p, value: String(isWorker ? p.profile_id : p.user_id) }))
    .filter((p) => p.is_active || p.value === supValue), [lookups, isWorker, selfProfileId, id, supValue])
  // A director has no Employee ID: the ID box shows "Director" for them (owner, 2026-12-11).
  const supByCode = [{ value: '', label: '— None —' }, ...supervisors.filter((p) => p.employee_code && !(p.is_director && p.profile_id == null))
    .sort((a, b) => (a.employee_code || '').localeCompare(b.employee_code || '', undefined, { numeric: true }))
    .map((p) => ({ value: p.value, label: `${p.employee_code}${p.is_active ? '' : ' (exited)'}` })),
    ...supervisors.filter((p) => p.is_director && p.profile_id == null).map((p) => ({ value: p.value, label: "Director" }))]
  const supByName = [{ value: '', label: '— None —' }, ...supervisors
    .map((p) => ({ value: p.value, label: `${p.name}${p.is_director ? ' (Director)' : ''}${p.is_active ? '' : ' (exited)'}` }))]

  // Department is picked within the plant: only the chosen plant's departments (plus ones serving every plant).
  const deptPlant = (deptId: string) => (lookups?.departments || []).find((d) => String(d.id) === deptId)?.branch_id ?? null
  // Plant / Site is one dropdown: a plant (b:id) or a site HR added (s:id).
  const plantName = (bid: number | null | undefined) => (lookups?.branches || []).find((b) => b.id === bid)?.name
  const departmentOptions = (lookups?.departments || [])
    .filter((d) => !form?.branch_id || d.branch_id == null || String(d.branch_id) === form.branch_id)
    // A site has no plant of its own: every department is offered, with its plant beside it.
    .map((d) => (form?.branch_id || d.branch_id == null ? d : { ...d, name: `${d.name} (${plantName(d.branch_id) || 'plant'})` }))
  const placeValue = form?.work_site_id ? `s:${form.work_site_id}` : form?.branch_id ? `b:${form.branch_id}` : ''
  const placeOptions = [
    { value: '', label: '— Select —' },
    ...opts(lookups?.branches, form?.branch_id || '').map((o) => ({ ...o, value: `b:${o.value}`, group: 'Plants' })),
    ...(lookups?.work_sites || []).filter((w) => w.is_active || String(w.id) === form?.work_site_id)
      .map((w) => ({ value: `s:${w.id}`, label: `${w.name}${w.branch_id ? ` (${plantName(w.branch_id) || 'plant'})` : ''}`, group: 'Sites' })),
  ]
  const onPlaceChange = (v: string) => {
    setAdding('')
    setForm((f) => {
      if (!f) return f
      const [kind, raw] = v.split(':')
      const branch = kind === 'b' ? raw : ''
      const plant = deptPlant(f.department_id)
      // A department of another plant no longer fits: clear it so HR picks again.
      return { ...f, branch_id: branch, work_site_id: kind === 's' ? raw : '',
        department_id: branch && plant != null && String(plant) !== branch ? '' : f.department_id }
    })
  }

  const validate = (f: FormState, draft: boolean): string[] => {
    const p: string[] = []
    if (isWorker && !f.first_name.trim()) p.push('First name is required — even a draft needs to say who it is.')
    if (!f.first_name.trim() && (f.middle_name.trim() || f.last_name.trim())) p.push('Enter the first name — middle and last name alone don\'t name the person.')
    for (const [k, other, label] of [['worker_type', 'worker_type_other', 'Worker category'], ['gender', 'gender_other', 'Gender'],
      ['marital_status', 'marital_status_other', 'Marital status'], ['emergency_contact_relation', 'emergency_relation_other', 'Emergency contact relationship']] as const) {
      if ((f[k] === 'other' || f[k] === 'Other') && !f[other].trim()) p.push(`${label} is Other — type what it is in the box next to it.`)
    }
    if (!draft) {
      const missing = (rules?.fields || [])
        .filter((r) => r.key !== 'documents' && r.key !== 'full_name' && required(r.key))
        .filter((r) => {
          if (r.key === 'work_email' && f.link_user_id) return false  // taken from the linked account
          if (r.key === 'reporting_manager_id') return !f[supKey]
          if (r.key === 'branch_id') return !f.branch_id && !f.work_site_id  // a site fills Plant / Site too
          return (BOOL_FIELDS as readonly string[]).includes(r.key) ? f[r.key as BoolKey] !== 'true' : !String(f[r.key as FieldKey] ?? '').trim()
        })
        .map((r) => r.label)
      if (missing.length) p.push(`Required for ${WORKER_TYPE_LABELS[f.worker_type] || 'this worker category'}: ${missing.join(', ')}. Fill them in, or use Save Draft to finish later.`)
    }
    const aadhaar = f.aadhaar_number.replace(/\s/g, '')
    if (aadhaar && !/^[2-9]\d{11}$/.test(aadhaar)) p.push('Aadhaar number must be 12 digits and cannot start with 0 or 1 (e.g. 2345 6789 0123).')
    if (!featureHidden.has('family_members')) p.push(...familyProblems(family, todayIso()))
    if (f.pan_number && !/^[A-Za-z]{5}\d{4}[A-Za-z]$/.test(f.pan_number.replace(/\s/g, ''))) p.push('PAN must be 10 characters: 5 letters, 4 digits, 1 letter (e.g. ABCDE1234F).')
    for (const [k, label] of [['personal_email', 'Personal email'], ['work_email', 'Work email']] as const) {
      if (f[k] && !/^[^@\s]+@[^@\s]+\.[^@\s]+$/.test(f[k])) p.push(`${label} is not a valid email address.`)
    }
    if (adding) p.push(`You started adding a ${adding} — save it or cancel it first.`)
    if (f.department_id && f.branch_id) {
      const plant = deptPlant(f.department_id)
      if (plant != null && String(plant) !== f.branch_id) p.push('The department belongs to another plant. Pick a department of the chosen plant, or change the plant first.')
    }
    if (f.contract_start_date && f.contract_end_date && f.contract_end_date < f.contract_start_date) p.push('Contract end date is before the contract start date.')
    for (const [k, label] of [['probation_end_date', 'Probation end date'], ['confirmation_date', 'Confirmation date'], ['date_of_exit', 'Last working day']] as const) {
      if (f.date_of_joining && f[k] && f[k] < f.date_of_joining) p.push(`${label} is before the date of joining.`)
    }
    if (f.date_of_birth && f.date_of_birth >= todayIso()) p.push('Date of birth must be in the past.')
    for (const m of machines) {
      const c = (attCodes[String(m.id)] || '').trim()
      if (c && !/^[A-Za-z0-9]{1,20}$/.test(c)) p.push(`Attendance ID on ${m.name} can have only letters and digits — type the User ID exactly as the machine shows it (e.g. 45).`)
    }
    return p
  }

  const save = async (how: 'save' | 'draft' | 'another') => {
    if (!form || !initial || !rules) return
    const draft = how === 'draft'
    const problems = validate(form, draft)
    if (problems.length) { setErrors(problems); window.scrollTo({ top: 0, behavior: 'smooth' }); return }
    const hasProfile = !isNewWorker && !!emp?.has_profile
    // Send only what changed (plus everything for a brand-new record).
    const payload: Record<string, unknown> = {}
    const namesChanged = NAME_PARTS.some((k) => form[k] !== initial[k])
    const relationChanged = form.emergency_contact_relation !== initial.emergency_contact_relation || form.emergency_relation_other !== initial.emergency_relation_other
    for (const k of FIELDS) {
      if (!isWorker && NO_LOGIN_ONLY.includes(k)) continue  // an account holder's name / login come from their account
      if (isWorker && k === 'reporting_manager_id') continue  // the server takes it from reporting_profile_id
      if (NEVER_SENT.includes(k)) continue
      if (featureHidden.has(k)) continue  // section this role can't fill in
      // The name goes as all three parts together (the server composes the full name from them).
      const unchanged = NAME_PARTS.includes(k) ? !namesChanged : k === 'emergency_contact_relation' ? !relationChanged : form[k] === initial[k]
      if (hasProfile && unchanged) continue
      const raw = k === 'emergency_contact_relation' && form[k] === 'Other' ? form.emergency_relation_other.trim() : form[k].trim()
      if (ID_FIELDS.includes(k)) payload[k] = raw ? Number(raw) : null
      else payload[k] = raw || null
    }
    for (const k of BOOL_FIELDS) {
      if (!isWorker && NO_LOGIN_ONLY.includes(k)) continue
      if (hasProfile && form[k] === initial[k]) continue
      payload[k] = form[k] === '' ? null : form[k] === 'true'
    }
    // Contractor / contract details hidden by a category change don't belong to this person any more.
    for (const k of FIELDS) {
      if (/^contract(or)?_/.test(k) && !visible(k) && (initial[k] || form[k])) payload[k] = null
    }
    if (!payload.link_user_id) delete payload.link_user_id
    if (attChanged) payload.attendance_codes = attPayload(attCodes)
    if (!featureHidden.has('family_members') && (familyChanged || (!hasProfile && family.length))) payload.family_members = toFamilyPayload(family)
    if (!isWorker && (!hasProfile || form.org_fields_locked !== initial.org_fields_locked)) payload.org_fields_locked = form.org_fields_locked
    if (!payload.employment_status && !hasProfile) payload.employment_status = form.employment_status || 'active'
    payload.is_draft = draft
    setSaving(how)
    setErrors([])
    setNotice('')
    try {
      const res = isNewWorker ? await hrApi.createWorker(payload) : await (isWorker ? hrApi.saveWorker(id, payload) : hrApi.saveEmployee(id, payload))
      if (isNewWorker) formDraft.clear()
      const failed: string[] = []
      if (isNewWorker && staged.length) {
        // Saving the record worked; a failed document upload must not lose it — say which files to upload again.
        const owner: Exclude<DocumentOwner, null> = res.has_login && res.user_id ? { kind: 'user', id: res.user_id } : { kind: 'worker', id: res.profile_id as number }
        for (const doc of staged) {
          try { await uploadChecklistFile(owner, doc) } catch { failed.push(`${rules.documents[doc.key]} (${doc.file.name})`) }
        }
      }
      if (how === 'another') {
        const f = freshForm(rules, allowedWorkerKey.split(',').filter(Boolean))
        setForm(f)
        setInitial(f)
        setStaged([])
        setFamily([])
        setFamilyInitial([])
        setAttCodes({})
        setAttInitial({})
        setNotice(`Added ${res.name} (${res.employee_code || 'no ID'})${failed.length ? ` — but these documents didn't upload: ${failed.join(', ')}. Open the record to upload them again.` : '.'} The form is ready for the next employee.`)
        window.scrollTo({ top: 0, behavior: 'smooth' })
        return
      }
      const q = failed.length ? `?docs_failed=${encodeURIComponent(failed.join(', '))}` : ''
      // Portal access linked the record to an account: it now lives on the account's page.
      if (isWorker && res.has_login && res.user_id) router.push(recordPath('/dashboard/hr/employees', res, 'user_id') + q)
      else if (isNewWorker) router.push(recordPath('/dashboard/hr/employees/workers', res, 'profile_id') + q)
      else router.push(viewHref)
    } catch (err) {
      setErrors(extractErrorMessages(err, isNewWorker ? "Couldn't create the employee." : "Couldn't save the employee record."))
      window.scrollTo({ top: 0, behavior: 'smooth' })
    } finally {
      setSaving('')
    }
  }

  const cancel = () => (dirty ? setConfirmLeave(true) : router.push(viewHref))

  if (isLoading || !isAuthorized) return null
  if (linkError) return (<div><HrNav /><InvalidRecordLink message={linkError} listHref="/dashboard/hr/employees" listLabel="Back to employees" /></div>)
  if (!isNewWorker && !id) return <div><HrNav /></div>

  /** A field driven by the rule table: hidden when its visibility rule says so, starred when required. */
  const field = (key: string, node: React.ReactNode, style: React.CSSProperties, hint?: string, labelOverride?: string) => {
    if (!visible(key)) return null
    const r = rulesByKey[key]
    const label = labelOverride || r?.label || key
    const star = required(key) ? <> <Req /></> : neededForComplete(key) ? ' ◦' : ''
    return (
      <div style={cell(style)} data-tour={`hr-prof-${key.replace(/_/g, '-')}`}>
        <label style={{ ...sheetLabel, display: 'flex', alignItems: 'center', gap: 5 }}>
          <span>{label}{star}</span>
          {r && <span title={`Why: ${r.why}\nUsed by: ${r.used_by}\nEdited by: ${r.edit}`} style={{ cursor: 'help', color: SHEET.MUTED, fontWeight: 400 }}>ⓘ</span>}
        </label>
        {node}
        {hint && <p style={sheetHint}>{hint}</p>}
      </div>
    )
  }
  // Every dropdown here can be typed into to search, or opened and picked from.
  const yesNo = (k: BoolKey, allowUnset = false) => (
    <SearchableSelect typeIn value={form?.[k] ?? ''} onChange={set(k)} placeholder="— Not set —"
      options={[...(allowUnset ? [{ value: '', label: '— Not set —' }] : []), { value: 'true', label: 'Yes' }, { value: 'false', label: 'No' }]} />
  )
  const choice = (k: FieldKey, options: Record<string, string>, blank = '— Select —') => (
    <SearchableSelect typeIn value={form?.[k] ?? ''} onChange={set(k)} placeholder={blank || '— Select —'}
      options={[...(blank ? [{ value: '', label: blank }] : []), ...Object.entries(options).map(([v, l]) => ({ value: v, label: l }))]} />
  )
  /** The text box shown next to a dropdown when 'Other' is picked. */
  const otherBox = (k: FieldKey, label: string, placeholder: string, max: number) => (
    <div style={{ minWidth: 0 }}>
      <label style={sheetLabel}>{label} <Req /></label>
      <input style={sheetInput} {...inp(k)} placeholder={placeholder} maxLength={max} />
    </div>
  )
  /** The name box under a dropdown after "+ Add …" was picked in it. */
  const addBox = (what: 'site' | 'department' | 'designation') => adding === what && (
    <div style={{ display: 'flex', gap: 6, marginTop: 6 }}>
      <input style={{ ...sheetInput, flex: 1, minWidth: 0 }} value={addText} maxLength={150} autoFocus
        placeholder={what === 'site' ? 'Site name, e.g. Customer yard Nagpur' : what === 'department' ? 'Department name, e.g. Fabrication' : 'Designation, e.g. Welder Grade 1'}
        onChange={(e) => setAddText(e.target.value)}
        onKeyDown={(e) => { if (e.key === 'Enter') { e.preventDefault(); saveAdd() } if (e.key === 'Escape') setAdding('') }} />
      <button type="button" style={{ ...smallSecondaryBtnStyle, height: 34, minHeight: 34 }} disabled={addBusy || !addText.trim()} onClick={() => saveAdd()}>{addBusy ? 'Saving…' : 'Save'}</button>
      <button type="button" style={{ ...smallSecondaryBtnStyle, height: 34, minHeight: 34 }} disabled={addBusy} onClick={() => setAdding('')}>Cancel</button>
    </div>
  )
  // Rows are an even grid (FORM_GRID_CSS): every field takes one column, broad ones (basis >= 300px) take two.
  const short: React.CSSProperties = { flex: '0 1 170px' }
  const nameCol = short
  const med: React.CSSProperties = { flex: '1 1 220px' }
  const wide: React.CSSProperties = { flex: '1 1 320px' }
  const cell = (st: React.CSSProperties): React.CSSProperties =>
    (parseInt(String(st.flex ?? '').split(' ')[2] ?? '0', 10) >= 300 ? { minWidth: 0, gridColumn: 'span 2' } : { minWidth: 0 })
  const secTitle = (key: string, n?: number) => `${n ? `${n}. ` : ''}${rules?.sections[key] || key}`
  const anyVisible = (...keys: string[]) => keys.some(visible)
  // Sections are numbered in screen order; Contractor (4) shows only for some categories, so the rest follow on without a gap.
  const afterContractor = anyVisible('contractor_name') ? 5 : 4
  const secNo = { compliance: afterContractor, documents: afterContractor + 1, admin: afterContractor + 2 }

  const title = isNewWorker
    ? 'Add Employee'
    : emp ? `${isWorker || emp.has_profile ? 'Edit' : 'Create'} HR Record — ${emp.name}` : 'HR Record'
  const subtitle = isNewWorker
    ? 'One form for office staff, workshop, housekeeping and pantry — the fields adapt to the worker category.'
    : isWorker ? 'No portal account — HR record only.' : emp?.email
  const exitLocked = !isWorker && form?.employment_status !== 'exited'
  // Employment type: the form's options, plus an older value still on the record.
  const typeOptions = { ...(rules?.employment_types || {}), ...(form?.employment_type && !rules?.employment_types[form.employment_type] ? { [form.employment_type]: EMPLOYMENT_TYPE_LABELS[form.employment_type] || form.employment_type } : {}) }
  const statusOptions = Object.fromEntries((rules?.employment_statuses || [])
    .filter((k) => isWorker || (initial?.employment_status === 'exited' ? k === 'exited' : k !== 'exited'))
    .map((k) => [k, EMPLOYMENT_STATUS_LABELS[k] || k]))
  const relationOptions = Object.fromEntries((rules?.emergency_relations || []).map((r) => [r, r]))

  const footer = (
    <>
      <button type="button" data-tour="hr-prof-cancel-btn" style={sheetBtn('secondary', SHEET.INK, !!saving)} disabled={!!saving || vis.preview} onClick={cancel}>Cancel</button>
      <button type="button" data-tour="hr-prof-draft-btn" style={sheetBtn('secondary', SHEET.INK, !!saving)} disabled={!!saving || vis.preview} onClick={() => save('draft')}
        title="Save without the required-field checks — the record shows as Draft until saved normally">
        <SheetIcon name="doc" size={15} />{saving === 'draft' ? 'Saving…' : 'Save Draft'}
      </button>
      {isNewWorker && (
        <button type="button" data-tour="hr-prof-another-btn" style={sheetBtn('secondary', SHEET.BLUE, !!saving)} disabled={!!saving || vis.preview} onClick={() => save('another')}>
          <SheetIcon name="plus" size={15} />{saving === 'another' ? 'Saving…' : 'Create & Add Another'}
        </button>
      )}
      <button type="button" data-tour="hr-prof-save-btn" style={sheetBtn('primary', SHEET.BLUE, !!saving)} disabled={!!saving || vis.preview} onClick={() => save('save')}>
        <SheetIcon name="check" size={16} />{saving === 'save' ? 'Saving…' : isNewWorker ? 'Create Employee' : emp?.has_profile ? 'Save Changes' : 'Create Record'}
      </button>
    </>
  )

  return (
    <div>
      <FormPage nav={vis.preview ? undefined : <HrNav />} tour="hr-prof-form" icon={isNewWorker ? 'plus' : 'user'} title={title} subtitle={subtitle || ''} onBack={vis.preview ? undefined : cancel} backTour="hr-prof-back"
        footer={form && rules && (emp || isNewWorker) ? footer : <button type="button" data-tour="hr-prof-cancel-btn" style={sheetBtn('secondary', SHEET.INK)} onClick={cancel}>Cancel</button>}>
        {(notice || loadError.length > 0 || errors.length > 0 || emp?.record_status) && (
          <div style={{ padding: '16px 24px 0' }}>
            {emp?.record_status && (
              <div style={{ display: 'flex', alignItems: 'center', gap: 8, fontSize: 12.5, color: SHEET.MUTED, marginBottom: 12 }}>
                Record status <StatusPill label={RECORD_STATUS_LABELS[emp.record_status] || emp.record_status} hex={RECORD_STATUS_HEX[emp.record_status] || '#64748B'} />
              </div>
            )}
            {notice && (
              <div style={{ padding: '10px 14px', marginBottom: 16, borderRadius: 10, background: 'rgba(22,163,74,0.08)', border: '1px solid rgba(22,163,74,0.25)', color: '#15803d', fontSize: 13 }}>{notice}</div>
            )}
            <ErrorBanner errors={[...loadError, ...errors]} />
          </div>
        )}

        {form && rules && (emp || isNewWorker) && (
          <>
            <style>{FORM_GRID_CSS}</style>
            <div className="hrp-body" style={{ padding: '20px 24px' }}>
                <DraftBanner draft={formDraft} />
                <p style={{ ...sheetHint, margin: '0 0 16px' }}><Req /> required to save · ◦ needed for a Complete record · hover ⓘ to see why a field is asked for and what uses it.</p>
          {/* 1. Workforce information — photo on the left, fields fill the rest of the width */}
          <VisSection vis={vis} k="classification">
          <SheetSection icon="user" title={secTitle('classification', 1)}>
            <div style={{ display: 'flex', gap: 24, alignItems: 'flex-start', flexWrap: 'wrap' }}>
            <VisSection vis={vis} k="documents">
              <EmployeePhotoSlot owner={docOwner} name={isWorker ? form.full_name : emp?.name || ''} staged={staged} onStage={setStaged} refreshKey={docsTick}
                onChanged={() => { setDocsTick((t) => t + 1); refreshRecord() }} />
            </VisSection>
            <div className="hrp-body" style={{ flex: '1 1 560px', minWidth: 0 }}>
            <div className="hrp-row">
              {field('employee_code', <input style={sheetInput} {...inp('employee_code')} onChange={(e) => set('employee_code')(e.target.value.toUpperCase())} placeholder="e.g. 1001" autoFocus={isNewWorker} />, nameCol)}
              {/* One row: ID + name parts. Employee ID is HR's own number; the machine codes are the Attendance IDs below. */}
              {isWorker && <>
                {field('first_name', <input style={sheetInput} {...inp('first_name')} placeholder="As on Aadhaar" maxLength={60} />, nameCol)}
                {field('middle_name', <input style={sheetInput} {...inp('middle_name')} placeholder="If any" maxLength={60} />, nameCol)}
                {field('last_name', <input style={sheetInput} {...inp('last_name')} placeholder="Surname" maxLength={60} />, nameCol)}
              </>}
            </div>
            {/* Attendance ID: each machine numbers its users itself, so one box per machine (owner, 2026-12-08). */}
            <div className="hrp-row" data-tour="hr-prof-attendance-ids">
              {machines.length === 0 ? (
                <div style={{ minWidth: 0, gridColumn: 'span 2' }}>
                  <label style={{ ...sheetLabel, display: 'flex', alignItems: 'center', gap: 5 }}>
                    <span>Attendance ID</span>
                    <span title={ATT_ID_HELP} style={{ cursor: 'help', color: SHEET.MUTED, fontWeight: 400 }}>ⓘ</span>
                  </label>
                  <p style={{ ...sheetHint, marginTop: 8 }}>No biometric machine is approved yet. Once HR approves a machine (HR › Masters › Biometric Machines), a box for its User ID shows here.</p>
                </div>
              ) : !attPerMachine ? (
                <div style={{ minWidth: 0 }}>
                  <label style={{ ...sheetLabel, display: 'flex', alignItems: 'center', gap: 5 }}>
                    <span>Attendance ID</span>
                    <span title={ATT_ID_HELP} style={{ cursor: 'help', color: SHEET.MUTED, fontWeight: 400 }}>ⓘ</span>
                    {machines.length > 1 && (
                      <button type="button" onClick={() => setAttPerMachine(true)} title="Type a separate User ID for each machine"
                        style={{ marginLeft: 'auto', fontSize: 11, fontWeight: 500, padding: '1px 8px', borderRadius: 999, border: `1px solid ${SHEET.LINE}`, background: 'transparent', color: SHEET.MUTED, cursor: 'pointer' }}>
                        Per machine
                      </button>
                    )}
                  </label>
                  <input style={sheetInput} value={Object.values(attCodes).find(Boolean) || ''} maxLength={20} placeholder="User ID on the machines, e.g. 45"
                    aria-label="Attendance ID on every biometric machine"
                    onChange={(e) => { const v = e.target.value.toUpperCase(); setAttCodes(Object.fromEntries(machines.map((m) => [String(m.id), v]))) }} />
                  <p style={sheetHint}>
                    Applies to {machines.length === 1 ? `machine ${machines[0].name}` : `all ${machines.length} machines`} (and to any machine approved later).
                  </p>
                </div>
              ) : machines.map((m) => (
                <div key={m.id} style={{ minWidth: 0 }}>
                  <label style={{ ...sheetLabel, display: 'flex', alignItems: 'center', gap: 5, minWidth: 0 }}>
                    <span style={{ overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap' }} title={`${m.name}${m.serial && m.serial !== m.name ? ` (${m.serial})` : ''}`}>Attendance ID · {m.name}</span>
                    <span title={ATT_ID_HELP} style={{ cursor: 'help', color: SHEET.MUTED, fontWeight: 400, flexShrink: 0 }}>ⓘ</span>
                  </label>
                  <input style={sheetInput} value={attCodes[String(m.id)] || ''} maxLength={20} placeholder="User ID on this machine, e.g. 45"
                    aria-label={`Attendance ID on machine ${m.name}`}
                    onChange={(e) => { const v = e.target.value.toUpperCase(); setAttCodes((a) => ({ ...a, [String(m.id)]: v })) }} />
                  {!m.on && <p style={sheetHint}>This machine is switched off in the portal.</p>}
                </div>
              ))}
            </div>
            <div className="hrp-row">
              {field('worker_type', (
                <>
                <SearchableSelect typeIn value={form.worker_type} onChange={onWorkerTypeChange}
                  options={Object.entries(codedChoices('worker_type', { ...(rules.form_worker_types || rules.worker_types), ...(!isNewWorker && form.worker_type && rules.worker_types[form.worker_type] ? { [form.worker_type]: rules.worker_types[form.worker_type] } : {}) }, form.worker_type)).map(([k, v]) => ({ value: k, label: v }))} />
                <VisOptionValues vis={vis} dropdown="worker_type" />
                </>
              ), { flex: '0 1 220px', minWidth: 200 })}
              {form.worker_type === 'other' && otherBox('worker_type_other', 'Worker Category (type)', 'e.g. Security guard', 100)}
              {field('employment_type', <>{choice('employment_type', codedChoices('employment_type', typeOptions, form.employment_type))}<VisOptionValues vis={vis} dropdown="employment_type" /></>, { flex: '0 1 200px', minWidth: 180 })}
              {field('employment_status', choice('employment_status', statusOptions, ''), short, isWorker ? undefined : form.employment_status === 'exited'
                ? 'To rehire, raise a joining event in HR > Lifecycle.'
                : 'To record an exit, raise an exit event in HR > Lifecycle.')}
              {field('date_of_joining', <DateField value={form.date_of_joining} onChange={set('date_of_joining')} />, short)}
            </div>
            {/* Probation and work email sit with the workforce facts (owner, 2026-12-11). */}
            <div className="hrp-row">
              {field('probation_status', choice('probation_status', rules.probation_statuses, ''), short)}
              {/* One date (owner, 2026-12-04): probation ends on it and the person is confirmed from it.
                  Confirmed asks for the confirmation date by that name (owner, 2026-12-11). */}
              {field('probation_end_date', <DateField value={form.probation_end_date} onChange={set('probation_end_date')} />, short,
                form.probation_status === 'confirmed' ? 'The day the person was confirmed.' : undefined,
                form.probation_status === 'confirmed' ? 'Confirmation Date' : undefined)}
              {/* Work email connects the record to the portal account with that email (owner, 2026-12-11). */}
              {isWorker && field('work_email', <input style={sheetInput} {...inp('work_email')} placeholder="name@premnathrail.com" />, { flex: '1 1 260px', maxWidth: 340 },
                'If a portal account has this email, the record connects to it on save; otherwise at that person\'s first portal sign-in.')}
              {!isWorker && emp?.email && (
                <div style={cell({ flex: '1 1 260px', maxWidth: 340 })}>
                  <label style={sheetLabel}>Work Email</label>
                  <input style={{ ...sheetInput, background: 'rgba(15,23,42,.03)' }} value={emp.email} readOnly aria-label="Work email (portal account)" />
                  <p style={sheetHint}>Connected to this portal account.</p>
                </div>
              )}
            </div>
            <p style={{ ...sheetHint, margin: 0 }}>
              Worker category, employment type, employment status and probation status are separate on purpose — each answers one question.
            </p>
            </div>
            </div>
          </SheetSection>
          </VisSection>

          {/* 2. Employment & organisation */}
          <VisSection vis={vis} k="organization">
          <SheetSection icon="building" title={secTitle('organization', 2)}>
            <div className="hrp-row">
              {field('branch_id', (
                <>
                  <SearchableSelect typeIn value={placeValue} onChange={onPlaceChange} options={placeOptions} placeholder="— Select —"
                    onAdd={vis.preview ? undefined : startAdd('site')} addLabel="+ Add site" />
                  {addBox('site')}
                </>
              ), med, adding === 'site' ? 'Type the site name and Save — it is listed under Sites next time.' : undefined)}
              {field('department_id', (
                <>
                  <SearchableSelect typeIn value={form.department_id} onChange={set('department_id')} disabled={!form.branch_id && !form.work_site_id}
                    options={[{ value: '', label: '— None —' }, ...opts(departmentOptions, form.department_id)]} placeholder="— None —"
                    onAdd={vis.preview ? undefined : startAdd('department')} addLabel="+ Add department" />
                  {addBox('department')}
                </>
              ), med,
                !form.branch_id && !form.work_site_id ? 'Pick the plant / site first.'
                  : !form.department_id && emp?.user_department ? `Account currently says "${emp.user_department}". Pick the matching department.` : undefined)}
              {field('designation_id', (
                <>
                  {/* HR's designations + the standard list (same as CRM contacts); a standard name is added to
                      HR › Masters › Designations when picked, a new one is typed with '+ Add designation'. */}
                  <SearchableSelect typeIn value={form.designation_id} placeholder="— None —" disabled={addBusy}
                    onChange={(v) => {
                      if (v.startsWith('std:')) { saveAdd({ what: 'designation', name: v.slice(4) }); return }
                      set('designation_id')(v)
                    }}
                    options={designationOptions}
                    onAdd={vis.preview ? undefined : startAdd('designation')} addLabel="+ Add designation" />
                  {addBox('designation')}
                </>
              ), med, adding === 'designation' ? 'Type the designation and Save — it is listed next time.'
                : !form.designation_id && emp?.user_designation ? `Account currently says "${emp.user_designation}". Pick the matching designation.` : undefined)}
              {field('grade_id', choice('grade_id', Object.fromEntries(opts(lookups?.grades, form.grade_id).map((o) => [o.value, o.label])), '— None —'), short)}
              {field('shift_id', choice('shift_id', Object.fromEntries(opts(lookups?.shifts, form.shift_id, true).map((o) => [o.value, o.label])), '— None —'), short,
                lookups && !lookups.shifts?.length ? 'No shifts yet — add them under HR > Masters > Shifts.' : undefined)}
            </div>
            <div className="hrp-row">
              {field('reporting_manager_id', (
                <div style={{ display: 'flex', gap: 8, flexWrap: 'wrap' }}>
                  <div style={{ flex: '0 1 150px', minWidth: 130 }}>
                    <SearchableSelect typeIn value={supValue} onChange={set(supKey)} options={supByCode} placeholder="Employee ID" />
                  </div>
                  <div style={{ flex: '1 1 220px', minWidth: 200 }}>
                    <SearchableSelect typeIn value={supValue} onChange={set(supKey)} options={supByName} placeholder="Name" />
                  </div>
                </div>
              ), wide, isWorker
                ? "Pick from HR's employee records by Employee ID or by name — either box fills the other."
                : "Leave, attendance, travel and expense approvals go to this person, so only employees with a portal login and the directors are listed. Pick by Employee ID or name (a director shows 'Director' in place of the ID).")}
              {field('contract_start_date', <DateField value={form.contract_start_date} onChange={set('contract_start_date')} />, short)}
              {field('contract_end_date', <DateField value={form.contract_end_date} onChange={set('contract_end_date')} />, short)}
              {field('weekly_off', (
                <div style={{ display: 'flex', gap: 6, flexWrap: 'wrap' }}>
                  {WEEKDAYS.map(([k, v]) => {
                    const on = form.weekly_off.split(',').includes(k)
                    const toggle = () => {
                      const cur = form.weekly_off ? form.weekly_off.split(',') : []
                      const next = on ? cur.filter((d) => d !== k) : [...cur, k]
                      set('weekly_off')(WEEKDAYS.map(([d]) => d).filter((d) => next.includes(d)).join(','))
                    }
                    return (
                      <button key={k} type="button" onClick={toggle} style={chipBtnStyle(on)}>{v}</button>
                    )
                  })}
                </div>
              ), { flex: '1 1 340px' }, form.weekly_off ? 'Sunday is the default; tap days to change.' : 'None picked = the plant’s working days decide.')}
            </div>
            {!isWorker && <p style={{ ...sheetHint, margin: 0 }}>Department and plant are copied to the person&apos;s portal account, so approvals in other modules (e.g. P2P department-head routing) follow them.</p>}
          </SheetSection>
          </VisSection>

          {/* 3. Contact & personal */}
          {anyVisible(...PERSONAL_KEYS) && <VisSection vis={vis} k="personal"><SheetSection icon="users" title={secTitle('personal', 3)}>
            <div className="hrp-row">
              {field('personal_phone', <input style={sheetInput} {...inp('personal_phone')} placeholder="+91 98765 43210" />, short)}
              {field('personal_email', <input style={sheetInput} {...inp('personal_email')} placeholder="name@gmail.com" />, { flex: '1 1 240px', maxWidth: 320 })}
              {field('date_of_birth', <DateField value={form.date_of_birth} onChange={set('date_of_birth')} />, short)}
              {field('gender', choice('gender', Object.fromEntries(GENDERS)), short)}
              {form.gender === 'other' && otherBox('gender_other', 'Gender (type)', 'As the person states', 50)}
            </div>
            <div className="hrp-row">
              {field('father_name', <input style={sheetInput} {...inp('father_name')} placeholder="As on Aadhaar" />, { flex: '1 1 240px', maxWidth: 340 })}
              {field('blood_group', choice('blood_group', Object.fromEntries(BLOOD_GROUPS.map((b) => [b, b]))), { flex: '0 1 120px', minWidth: 110 })}
              {field('marital_status', choice('marital_status', Object.fromEntries(MARITAL)), short)}
              {form.marital_status === 'other' && otherBox('marital_status_other', 'Marital Status (type)', 'e.g. Separated', 50)}
            </div>
            <div className="hrp-row">
              {field('current_address', <textarea style={{ ...sheetInput, minHeight: 70, resize: 'vertical' }} {...inp('current_address')} />, wide)}
              {field('permanent_address', <textarea style={{ ...sheetInput, minHeight: 70, resize: 'vertical' }} {...inp('permanent_address')} />, wide)}
            </div>
            <div className="hrp-row">
              {field('emergency_contact_name', <input style={sheetInput} {...inp('emergency_contact_name')} />, med)}
              {field('emergency_contact_relation', choice('emergency_contact_relation', relationOptions), short, undefined, 'Relationship')}
              {form.emergency_contact_relation === 'Other' && visible('emergency_contact_relation') && otherBox('emergency_relation_other', 'Relationship (type)', 'e.g. Uncle', 50)}
              {field('emergency_contact_phone', <input style={sheetInput} {...inp('emergency_contact_phone')} />, short, undefined, 'Emergency Phone')}
            </div>
            {!featureHidden.has('family_members') && <FamilyMembersEditor rows={family} onChange={onFamilyChange} disabled={vis.preview} />}
          </SheetSection></VisSection>}

          {/* 4. Contractor */}
          {anyVisible('contractor_name') && (
            <VisSection vis={vis} k="contractor">
            <SheetSection icon="truck" title={secTitle('contractor', 4)}>
              <div className="hrp-row">
                {field('contractor_name', <input style={sheetInput} {...inp('contractor_name')} placeholder="Contractor firm name" />, med,
                  form.worker_type !== 'contract' ? 'Leave blank if they are on our own rolls.' : undefined)}
                {field('contractor_worker_id', <input style={sheetInput} {...inp('contractor_worker_id')} />, short)}
                {field('contractor_agreement_ref', <input style={sheetInput} {...inp('contractor_agreement_ref')} placeholder="WO-2026-014" />, short)}
                {field('contractor_verification', choice('contractor_verification', rules.verification_statuses), short)}
              </div>
              <div className="hrp-row">
                {field('contractor_contact_person', <input style={sheetInput} {...inp('contractor_contact_person')} />, med)}
                {field('contractor_contact_phone', <input style={sheetInput} {...inp('contractor_contact_phone')} placeholder="+91 98765 43210" />, short)}
              </div>
              {form.worker_type === 'contract' && <p style={{ ...sheetHint, margin: 0 }}>Contract dates, assigned plant / site and internal supervisor are in section 2.</p>}
            </SheetSection>
            </VisSection>
          )}

          {/* Statutory & compliance */}
          <VisSection vis={vis} k="compliance">
          <SheetSection icon="flag" title={secTitle('compliance', secNo.compliance)}>
            {/* Statutory IDs row: hideable per role on screen (Visibility); the 'Statutory IDs' feature blanks the data itself. */}
            <VisSection vis={vis} k="statutory_ids"><div className="hrp-row">
              {field('pan_number', <input style={sheetInput} {...inp('pan_number')} onChange={(e) => set('pan_number')(e.target.value.toUpperCase())} placeholder="ABCDE1234F" />, short)}
              {field('aadhaar_number', (
                <div style={{ display: 'flex', gap: 6 }}>
                  <input style={{ ...sheetInput, ...(showAadhaar ? {} : { WebkitTextSecurity: 'disc' } as React.CSSProperties) }} autoComplete="off" inputMode="numeric" placeholder="2345 6789 0123"
                    value={form.aadhaar_number} onChange={(e) => set('aadhaar_number')(e.target.value.replace(/[^\d ]/g, '').slice(0, 14))} />
                  <button type="button" aria-label={showAadhaar ? 'Hide Aadhaar number' : 'Show Aadhaar number'} title={showAadhaar ? 'Hide' : 'Show'} onClick={() => setShowAadhaar((v) => !v)}
                    style={{ ...smallSecondaryBtnStyle, width: 34, height: 34, minHeight: 34, padding: 0, flex: '0 0 34px', display: 'inline-flex', alignItems: 'center', justifyContent: 'center', color: SHEET.MUTED }}>
                    <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true"><path d="M2 12s3.5-7 10-7 10 7 10 7-3.5 7-10 7S2 12 2 12z" /><circle cx="12" cy="12" r="3" />{showAadhaar && <line x1="3" y1="3" x2="21" y2="21" />}</svg>
                  </button>
                </div>
              ), { flex: '0 1 210px', minWidth: 190 },
                !form.aadhaar_number && emp?.aadhaar_last4 ? `On record: XXXX XXXX ${emp.aadhaar_last4}. Enter the full 12-digit number.` : undefined)}
              {field('uan_number', <input style={sheetInput} {...inp('uan_number')} />, short)}
              {field('esic_number', <input style={sheetInput} {...inp('esic_number')} />, short)}
            </div></VisSection>
            <div className="hrp-row">
              {field('safety_induction_status', choice('safety_induction_status', rules.clearance_statuses.safety_induction_status), short)}
              {field('safety_induction_date', <DateField value={form.safety_induction_date} onChange={set('safety_induction_date')} />, short)}
              {field('medical_clearance_status', choice('medical_clearance_status', rules.clearance_statuses.medical_clearance_status), short)}
              {field('medical_fitness_date', <DateField value={form.medical_fitness_date} onChange={set('medical_fitness_date')} />, short)}
            </div>
            <p style={{ ...sheetHint, margin: 0 }}>Statutory IDs are visible to HR and the employee only. Payroll stays in ADP — these are kept for reference and compliance checks.</p>
          </SheetSection>
          </VisSection>

          {/* Exit */}
          {anyVisible('date_of_exit', 'exit_reason') && (
            <VisSection vis={vis} k="exit">
            <SheetSection icon="undo" title={secTitle('exit')}>
              <div className="hrp-row">
                {/* Account holders: the Last Working Day is set when the Exit event completes in HR > Lifecycle. */}
                {field('date_of_exit', exitLocked
                  ? <p style={{ ...sheetHint, margin: '10px 0 0' }}>Set when an Exit event is completed in HR &gt; Lifecycle.</p>
                  : <DateField value={form.date_of_exit} onChange={set('date_of_exit')} />, short,
                  !exitLocked && form.employment_status === 'exited' && !form.date_of_exit ? 'Blank = today, filled in on save.' : undefined)}
                {field('exit_reason', <input style={sheetInput} {...inp('exit_reason')} />, wide)}
                {field('exit_clearance_done', yesNo('exit_clearance_done'), short)}
              </div>
            </SheetSection>
            </VisSection>
          )}

            </div>
            <VisSection vis={vis} k="documents" frame={{ padding: '20px 24px 4px', borderTop: `1px solid ${SHEET.LINE}` }}>
          {/* Documents */}
          <SheetSection icon="doc" title={secTitle('documents', secNo.documents)}>
            {canFeature('hr', 'employees', 'documents', 'view')
              ? <JoiningDocumentsChecklist rules={rules} ctx={ctx} owner={docOwner} staged={staged} onStage={setStaged} onChanged={() => { refreshRecord(); setDocsTick((t) => t + 1) }} refreshKey={docsTick} />
              : <p style={{ ...sheetHint, margin: 0 }}>Your role doesn&apos;t include HR › Employees › Documents, so employee documents aren&apos;t shown here. Ask an admin to add it in Organization › Role &amp; Permissions if you need them.</p>}
          </SheetSection>

            </VisSection>
            <div className="hrp-body" style={{ padding: '20px 24px 4px', borderTop: `1px solid ${SHEET.LINE}` }}>
          {/* HR administration (last) */}
          <VisSection vis={vis} k="admin"><SheetSection icon="gear" title={secTitle('admin', secNo.admin)}>
            <div className="hrp-row">
              {field('notes', <textarea style={{ ...sheetInput, minHeight: 70, resize: 'vertical' }} {...inp('notes')} />, { flex: '1 1 420px', maxWidth: 720 })}
            </div>
            {!isWorker && (
              <label data-tour="hr-prof-org-lock" style={{ display: 'flex', alignItems: 'flex-start', gap: 8, fontSize: 13, color: TEXT.secondary, cursor: 'pointer', marginBottom: 10 }}>
                <input type="checkbox" style={{ marginTop: 2 }} checked={form.org_fields_locked} onChange={(e) => setForm({ ...form, org_fields_locked: e.target.checked })} />
                <span>
                  HR owns department, designation, manager and plant
                  <span style={{ display: 'block', fontSize: 11.5, color: TEXT.muted }}>When ticked, Azure AD login and &quot;Sync Azure Users&quot; won&apos;t overwrite these fields. Untick to let Azure keep them in step again.</span>
                </span>
              </label>
            )}
            <p style={{ ...sheetHint, margin: 0 }}>
              Record status: <b>{RECORD_STATUS_LABELS[emp?.record_status || ''] || (isNewWorker ? 'set on save' : '—')}</b>
              {emp?.has_profile && <> · Created {formatDate(emp.created_at?.slice(0, 10))}{emp.created_by_name ? ` by ${emp.created_by_name}` : ''} · Last updated {formatDate(emp.updated_at?.slice(0, 10))}{emp.updated_by_name ? ` by ${emp.updated_by_name}` : ''}. Every change is in the audit log.</>}
            </p>
          </SheetSection></VisSection>
            </div>
          </>
        )}
      </FormPage>

      <ConfirmDialog
        open={confirmLeave}
        title="Discard changes?"
        message="You have unsaved changes on this form. Leave without saving? Use Save Draft to keep them."
        confirmLabel="Discard"
        onConfirm={() => { setConfirmLeave(false); router.push(viewHref) }}
        onCancel={() => setConfirmLeave(false)}
      />
    </div>
  )
}
