'use client'

import { Suspense, useEffect, useMemo, useState } from 'react'
import { useRouter, useSearchParams } from 'next/navigation'
import { useRequireApp } from '@/hooks/useAuth'
import { hrApi } from '@/lib/api'
import { HrLifecycleEventType, HrLifecycleMeta } from '@/types'
import { extractErrorMessages } from '@/lib/validation'
import { FormPage, SheetColumns, SheetSection, SheetIcon, Req, SHEET, sheetBtn, sheetInput, sheetLabel, sheetHint } from '@/components/shared/FormSheet'
import SearchableSelect from '@/components/erp/SearchableSelect'
import HrNav from '@/components/hr/HrNav'
import EventFields, { EMPTY_EVENT_FORM, EventFormState, formToPayload } from '@/components/hr/lifecycle/EventFields'
import { recordPath, useRecordId } from '@/lib/recordRef'
import InvalidRecordLink from '@/components/erp/InvalidRecordLink'
import { useFormDraft } from '@/lib/formDraft'
import DraftBanner from '@/components/shared/DraftBanner'

const TYPES: { value: HrLifecycleEventType; label: string; hint: string; hex: string }[] = [
  { value: 'joining', label: 'Joining', hint: 'New hire or rehire — onboarding checklist', hex: '#16A34A' },
  { value: 'confirmation', label: 'Confirmation', hint: 'Probation completed → confirmed', hex: '#0891B2' },
  { value: 'transfer', label: 'Transfer', hint: 'Department, plant or manager change', hex: '#2563EB' },
  { value: 'promotion', label: 'Promotion', hint: 'New designation or grade', hex: '#7C3AED' },
  { value: 'exit', label: 'Exit', hint: 'Resignation, termination… — offboarding', hex: '#DC2626' },
]

function NewEventInner() {
  const { isAuthorized, isLoading, user } = useRequireApp('hr')
  const router = useRouter()
  const search = useSearchParams()

  const initialType = (TYPES.find((t) => t.value === search.get('type'))?.value || 'joining') as HrLifecycleEventType
  const [type, setType] = useState<HrLifecycleEventType>(initialType)
  const [meta, setMeta] = useState<HrLifecycleMeta | null>(null)
  const [metaError, setMetaError] = useState<string[]>([])
  const [subjectMode, setSubjectMode] = useState<'candidate' | 'user'>(search.get('user_id') ? 'user' : 'candidate')
  // ?user_id= carries a signed record ref (lib/recordRef.ts).
  const { id: presetUserId, error: userLinkError, loading: userLinkLoading } = useRecordId(search.get('user_id'))
  // ?profile_id= (signed ref) presets an HR employee record — also people without a portal login.
  const { id: presetProfileId, error: profileLinkError, loading: profileLinkLoading } = useRecordId(search.get('profile_id'))
  const [userId, setUserId] = useState('')
  const [profileId, setProfileId] = useState('')
  // URL presets fill the pickers once their refs resolve — state adjusted while rendering, not in an effect.
  const [appliedPreset, setAppliedPreset] = useState('|')
  const presetKey = `${presetUserId ?? ''}|${presetProfileId ?? ''}`
  if (presetKey !== appliedPreset) {
    setAppliedPreset(presetKey)
    if (presetUserId) setUserId(String(presetUserId))
    if (presetProfileId) setProfileId(String(presetProfileId))
  }
  const linkLoading = userLinkLoading || profileLinkLoading
  const [form, setForm] = useState<EventFormState>(EMPTY_EVENT_FORM)
  const [saving, setSaving] = useState(false)
  const [error, setError] = useState<string[]>([])

  const draft = useFormDraft(
    !linkLoading && (!presetUserId || userId) && (!presetProfileId || profileId) ? 'hr-lifecycle-event-new' : null,
    { type, subjectMode, userId, profileId, form },
    (d: { type?: HrLifecycleEventType; subjectMode?: 'candidate' | 'user'; userId?: string; profileId?: string; form?: EventFormState }) => {
      if (d.type) setType(d.type)
      if (d.subjectMode) setSubjectMode(d.subjectMode)
      if (d.userId !== undefined) setUserId(d.userId)
      if (d.profileId !== undefined) setProfileId(d.profileId)
      if (d.form) setForm({ ...EMPTY_EVENT_FORM, ...d.form })
    },
  )

  useEffect(() => {
    if (!isAuthorized || linkLoading) return
    const params: { include_user_id?: number; include_profile_id?: number } = {}
    if (presetUserId) params.include_user_id = presetUserId
    if (presetProfileId) params.include_profile_id = presetProfileId
    hrApi.getLifecycleMeta(params).then(setMeta).catch((err) => setMetaError(extractErrorMessages(err, 'Could not load the form lists.')))
  }, [isAuthorized, presetUserId, presetProfileId, linkLoading])

  // Joining of someone who already has a portal account: pick the account.
  const userOptions = useMemo(
    () => (meta?.users || []).filter((u) => u.id !== user?.id).map((u) => ({
      value: String(u.id), label: u.employee_code ? `${u.name} (${u.employee_code})` : u.name, description: u.email,
    })),
    [meta, user],
  )
  // Every other event: pick from all HR employee records, with or without a login.
  const employees = useMemo(() => (meta?.employees || []).filter((e) => !e.user_id || e.user_id !== user?.id), [meta, user])
  // "Name (WF-00001)"; the list searches the label (name + Employee ID) and the second line.
  const employeeOptions = useMemo(
    () => employees.map((e) => ({
      value: String(e.profile_id),
      label: e.employee_code ? `${e.name} (${e.employee_code})` : e.name,
      description: [e.department, e.branch, e.has_login ? null : 'no portal login'].filter(Boolean).join(' · ') || undefined,
    })),
    [employees],
  )
  // ?user_id= preset (from the Employee page) → that person's HR record, once the list has loaded.
  const presetRecordId = presetUserId ? employees.find((x) => x.user_id === presetUserId)?.profile_id : undefined
  const [appliedRecord, setAppliedRecord] = useState<number | undefined>(undefined)
  if (presetRecordId !== appliedRecord) {
    setAppliedRecord(presetRecordId)
    if (presetRecordId && !profileId) setProfileId(String(presetRecordId))
  }
  // A joining opened from an HR record (?profile_id=) is that record's rehire.
  const pickEmployee = type !== 'joining' || !!presetProfileId
  const pickedEmployee = employees.find((e) => String(e.profile_id) === profileId)
  const pickedUser = meta?.users.find((u) => String(u.id) === userId)
  const picked = pickEmployee
    ? (pickedEmployee ? { name: pickedEmployee.name, code: pickedEmployee.employee_code, designation: null, department: pickedEmployee.department } : undefined)
    : (pickedUser ? { name: pickedUser.name, code: pickedUser.employee_code || null, designation: pickedUser.designation, department: pickedUser.department } : undefined)
  const needsUser = pickEmployee || subjectMode === 'user'
  const candidateMode = !pickEmployee && type === 'joining' && subjectMode === 'candidate'

  const submit = async (status: 'draft' | 'in_progress') => {
    setError([])
    if (pickEmployee && !profileId) { setError(['Pick the employee this event is for.']); return }
    if (!pickEmployee && needsUser && !userId) { setError(['Pick the portal account of the person joining.']); return }
    if (candidateMode && !form.candidate_name.trim()) {
      setError(["Enter the new joiner's name."]); return
    }
    if (candidateMode && form.candidate_email.trim() && !/^\S+@\S+\.\S+$/.test(form.candidate_email.trim())) {
      setError(["The work email doesn't look right — check it, or leave it blank."]); return
    }
    if (type === 'exit' && !form.last_working_day) { setError(['Enter the last working day.']); return }
    setSaving(true)
    try {
      const payload: Record<string, unknown> = { ...formToPayload(type, form), event_type: type, status }
      if (pickEmployee) {
        payload.profile_id = Number(profileId)
        if (pickedEmployee?.user_id) payload.user_id = pickedEmployee.user_id
      } else if (needsUser) payload.user_id = Number(userId)
      if (type === 'joining' && !candidateMode) { payload.candidate_name = null; payload.candidate_email = null }
      const ev = await hrApi.createLifecycleEvent(payload)
      draft.clear()
      router.push(recordPath('/dashboard/hr/lifecycle', ev))
    } catch (err) {
      setError(extractErrorMessages(err, 'Could not create the lifecycle event.'))
      setSaving(false)
    }
  }

  if (isLoading || !isAuthorized) return null
  const linkError = userLinkError || profileLinkError
  if (linkError) return (<div><HrNav /><InvalidRecordLink message={linkError} listHref="/dashboard/hr/lifecycle" listLabel="Back to lifecycle" /></div>)
  if (linkLoading) return <div><HrNav /></div>

  const activeType = TYPES.find((t) => t.value === type) || TYPES[0]

  return (
    <div>
      <FormPage nav={<HrNav />} tour="hr-lcn-form" icon="flag" iconColor={activeType.hex} title="New Lifecycle Event"
        subtitle="The checklist is copied from the templates in HR > Masters > Checklist Templates."
        onBack={() => router.push('/dashboard/hr/lifecycle')} backTour="hr-lcn-back"
        footer={<>
          <button type="button" style={sheetBtn('secondary', SHEET.INK, saving)} disabled={saving} onClick={() => router.push('/dashboard/hr/lifecycle')}>Cancel</button>
          <button type="button" data-tour="hr-lcn-draft-btn" disabled={saving || !meta} onClick={() => submit('draft')} style={sheetBtn('secondary', SHEET.INK, saving || !meta)}><SheetIcon name="doc" size={15} />Save as draft</button>
          <button type="button" data-tour="hr-lcn-start-btn" disabled={saving || !meta} onClick={() => submit('in_progress')} style={sheetBtn('primary', SHEET.BLUE, saving || !meta)}>
            <SheetIcon name="check" size={16} />{saving ? 'Creating…' : 'Create & start checklist'}
          </button>
        </>}>
        <SheetColumns
          left={<>
            <DraftBanner draft={draft} />
            {(error.length > 0 || metaError.length > 0) && (
              <div style={{ padding: '10px 14px', marginBottom: 16, borderRadius: 10, background: 'rgba(220,38,38,0.08)', border: '1px solid rgba(220,38,38,0.2)', color: '#b91c1c', fontSize: 13 }}>
                {[...metaError, ...error].join(' ')}
              </div>
            )}

            <SheetSection icon="flag" title="Event Type">
              <div data-tour="hr-lcn-type" style={{ display: 'flex', flexWrap: 'wrap', gap: 10 }}>
                {TYPES.map((t) => {
                  const active = t.value === type
                  return (
                    // ui-audit-ignore-next-line custom-button — selectable event-type tile (title + hint card), not a pill
                    <button
                      key={t.value}
                      type="button"
                      onClick={() => setType(t.value)}
                      style={{
                        flex: '1 1 150px', maxWidth: 220, textAlign: 'left', padding: '10px 12px', borderRadius: 12, cursor: 'pointer', fontFamily: 'inherit',
                        border: active ? `1.5px solid ${t.hex}` : `1px solid ${SHEET.LINE}`,
                        background: active ? `${t.hex}12` : '#fff',
                      }}
                    >
                      <div style={{ fontSize: 13.5, fontWeight: 700, color: active ? t.hex : SHEET.INK }}>{t.label}</div>
                      <div style={{ fontSize: 11.5, color: SHEET.MUTED, marginTop: 2 }}>{t.hint}</div>
                    </button>
                  )
                })}
              </div>
            </SheetSection>

            <SheetSection icon="user" title={type === 'joining' ? 'New Joiner' : 'Employee'}>
              {candidateMode ? (
                <>
                  <div style={{ display: 'flex', flexWrap: 'wrap', gap: 12 }}>
                    <div data-tour="hr-lcn-candidate-name" style={{ flex: '1 1 240px', maxWidth: 340 }}>
                      <label style={sheetLabel}>Full name <Req /></label>
                      <input style={sheetInput} value={form.candidate_name} onChange={(e) => setForm({ ...form, candidate_name: e.target.value })} placeholder="As on the offer letter" />
                    </div>
                    <div data-tour="hr-lcn-candidate-email" style={{ flex: '1 1 260px', maxWidth: 340 }}>
                      <label style={sheetLabel}>Work email</label>
                      <input style={sheetInput} value={form.candidate_email} onChange={(e) => setForm({ ...form, candidate_email: e.target.value })} placeholder="name@premnathrail.com" />
                    </div>
                  </div>
                  <p style={sheetHint}>
                    Completing the joining creates the person&apos;s HR employee record. A portal (Microsoft) login, if any, stays separate.
                  </p>
                </>
              ) : (
                <div data-tour="hr-lcn-employee" style={{ maxWidth: 420 }}>
                  <label style={sheetLabel}>Employee <Req /></label>
                  {pickEmployee ? (
                    <SearchableSelect value={profileId} onChange={setProfileId} options={employeeOptions} placeholder={meta ? 'Search by name or Employee ID…' : 'Loading…'} />
                  ) : (
                    <SearchableSelect value={userId} onChange={setUserId} options={userOptions} placeholder={meta ? 'Search by name, Employee ID or email…' : 'Loading…'} />
                  )}
                  {pickEmployee && meta && employeeOptions.length === 0 ? (
                    <p style={{ ...sheetHint, color: '#B45309' }}>
                      No HR employee records to pick from yet. Add employees in HR › Employees first, then raise the event here.
                    </p>
                  ) : pickEmployee && <p style={sheetHint}>All employees — with or without a portal login.</p>}
                </div>
              )}
            </SheetSection>

            <SheetSection icon="list" title="Details">
              {meta ? (
                <EventFields type={type} form={form} setForm={setForm} meta={meta}
                  subjectUserId={pickEmployee ? (pickedEmployee?.user_id ?? null) : (needsUser && userId ? Number(userId) : null)} />
              ) : (
                <p style={{ fontSize: 13, color: SHEET.MUTED, margin: 0 }}>{metaError.length ? 'The form lists could not be loaded.' : 'Loading…'}</p>
              )}
            </SheetSection>
          </>}
          right={<>
            <SheetSection icon="flag" title="Summary" color={activeType.hex}>
              <div style={{ fontSize: 13, color: SHEET.BODY, display: 'flex', flexDirection: 'column', gap: 8 }}>
                <div><span style={{ color: SHEET.MUTED }}>Type: </span><b style={{ color: activeType.hex }}>{activeType.label}</b> — {activeType.hint}</div>
                <div>
                  <span style={{ color: SHEET.MUTED }}>{candidateMode ? 'Joiner: ' : 'Employee: '}</span>
                  <b style={{ color: SHEET.INK }}>{candidateMode ? (form.candidate_name.trim() || '—') : (picked?.name || '—')}</b>
                </div>
                {picked?.code && needsUser && (
                  <div><span style={{ color: SHEET.MUTED }}>Employee ID: </span>{picked.code}</div>
                )}
                {picked && needsUser && (
                  <div><span style={{ color: SHEET.MUTED }}>Currently: </span>{[picked.designation, picked.department].filter(Boolean).join(' · ') || 'no designation or department on record'}</div>
                )}
              </div>
            </SheetSection>
            <SheetSection icon="list" title="What Happens Next">
              <ul style={{ margin: 0, paddingLeft: 18, fontSize: 12.5, color: SHEET.MUTED, lineHeight: 1.6 }}>
                <li><b>Create &amp; start checklist</b> copies the {activeType.label.toLowerCase()} checklist and notifies each task owner.</li>
                <li><b>Save as draft</b> keeps the event without starting the checklist.</li>
              </ul>
            </SheetSection>
          </>}
        />
      </FormPage>
    </div>
  )
}

export default function HrLifecycleNewPage() {
  return (
    <Suspense fallback={null}>
      <NewEventInner />
    </Suspense>
  )
}
