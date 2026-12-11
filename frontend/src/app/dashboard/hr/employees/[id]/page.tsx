'use client'

import { useEffect, useState } from 'react'
import { useParams, useRouter } from 'next/navigation'
import { useAuth, useRequireApp } from '@/hooks/useAuth'
import ReasonSheet from '@/components/shared/ReasonSheet'
import { hrRecordActionsApi } from '@/lib/hrRecordActionsApi'
import { useCan } from '@/lib/permissions'
import { hrApi } from '@/lib/api'
import { HrEmployeeProfile } from '@/types'
import { TEXT } from '@/lib/theme'
import { dangerBtnStyle, primaryBtnStyle, secondaryBtnStyle } from '@/components/shared/ui'
import HrNav from '@/components/hr/HrNav'
import EmployeeProfileView, { EmployeeHeaderSummary } from '@/components/hr/employee/EmployeeProfileView'
import EmployeeDocumentsTab from '@/components/hr/employee/EmployeeDocumentsTab'
import EmployeeLifecycleTab from '@/components/hr/employee/EmployeeLifecycleTab'
import EmployeeLeaveTab from '@/components/hr/employee/EmployeeLeaveTab'
import EmployeeAttendanceTab from '@/components/hr/employee/EmployeeAttendanceTab'
import EmployeeAssetsTab from '@/components/hr/employee/EmployeeAssetsTab'
import EmployeeAssignmentTab from '@/components/hr/employee/EmployeeAssignmentTab'
import EmployeeHistorySection from '@/components/hr/employee/EmployeeHistorySection'
import { extractErrorMessages } from '@/lib/validation'
import { EmployeeHeaderPhoto } from '@/components/hr/employee/EmployeePhotoSlot'
import { sectionStyle, ErrorBanner, StatusPill, EMPLOYMENT_STATUS_LABELS, EMPLOYMENT_STATUS_HEX } from '@/components/hr/masters/masterUi'
import { useRecordId } from '@/lib/recordRef'
import { useVisibility } from '@/lib/visibility'
import { VisSection } from '@/lib/visibilityComponents'
import { sampleEmployee } from '@/lib/hrPreviewSamples'
import InvalidRecordLink from '@/components/erp/InvalidRecordLink'
import { UploadFailedNotice } from '@/components/hr/employee/JoiningDocumentsChecklist'

const TABS = [
  { key: 'profile', label: 'Profile' },
  { key: 'assignment', label: 'Assignment history' },
  { key: 'documents', label: 'Documents' },
  { key: 'lifecycle', label: 'Lifecycle' },
  { key: 'leave', label: 'Leave' },
  { key: 'attendance', label: 'Attendance' },
  { key: 'assets', label: 'Assets' },
] as const
type TabKey = (typeof TABS)[number]['key']

export default function HrEmployeeDetailPage() {
  const { isAuthorized, isLoading } = useRequireApp('hr')
  const { can, canFeature } = useCan()
  const router = useRouter()
  const params = useParams<{ id: string }>()
  // Role editor "Preview & choose" (vis.preview): a made-up record, no link resolved, nothing loaded, no nav / Back / Edit.
  const vis = useVisibility('hr:employees')
  const { id: idResolved, error: linkError } = useRecordId(vis.preview ? null : params?.id)
  const id = vis.preview ? -1 : (idResolved ?? 0)

  const [emp, setEmp] = useState<HrEmployeeProfile | null>(vis.preview ? sampleEmployee : null)
  // Admin override (2026-12-10): delete the HR record of a person with a portal account (normally set Exited).
  // Refused by the server when the record has attendance / leave / payroll history. The account itself stays.
  const { user: me } = useAuth()
  const [adminDeleteOpen, setAdminDeleteOpen] = useState(false)
  const [loading, setLoading] = useState(!vis.preview)
  const [error, setError] = useState<string[]>([])
  const [tab, setTab] = useState<TabKey>('profile')

  // remember the tab in the URL (?tab=documents) so a refresh/back keeps it
  // Record sub-tabs a role may not get (Organization › Role & Permissions ›
  // HR › Employees features); Profile is the base view.
  const tabs = TABS.filter((t) => t.key === 'profile' || (!vis.preview && canFeature('hr', 'employees', t.key, 'view')))
  const tabAllowed = (t: string) => tabs.some((x) => x.key === t)
  useEffect(() => {
    const t = new URLSearchParams(window.location.search).get('tab')
    if (t && tabAllowed(t)) setTab(t as TabKey)
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [])
  const switchTab = (t: TabKey) => {
    setTab(t)
    const url = new URL(window.location.href)
    if (t === 'profile') url.searchParams.delete('tab')
    else url.searchParams.set('tab', t)
    window.history.replaceState(null, '', url.toString())
  }

  useEffect(() => {
    if (!isAuthorized || !id || vis.preview) return
    setLoading(true)
    hrApi.getEmployee(id)
      .then((p) => { setEmp(p); setError([]) })
      .catch((err) => setError(extractErrorMessages(err, "Couldn't load this employee.")))
      .finally(() => setLoading(false))
  }, [isAuthorized, id, vis.preview])

  if (isLoading || !isAuthorized) return null
  if (linkError && !vis.preview) return (<div><HrNav /><InvalidRecordLink message={linkError} listHref="/dashboard/hr/employees" listLabel="Back to employees" /></div>)
  if (!id) return <div><HrNav /></div>

  const statusKey = emp?.employment_status || ''

  return (
    <div>
      {!vis.preview && <HrNav />}

      <VisSection vis={vis} k="detail_header">
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start', gap: 16, marginBottom: 18, flexWrap: 'wrap' }}>
        <div style={{ display: 'flex', gap: 14, alignItems: 'center', minWidth: 0 }}>
          {emp && <EmployeeHeaderPhoto owner={id > 0 ? { kind: 'user', id } : null} name={emp.name} fallbackUrl={emp.profile_photo_url} />}
          <div style={{ minWidth: 0 }}>
            <p style={{ fontSize: 11.5, fontWeight: 600, letterSpacing: '.05em', textTransform: 'uppercase', color: TEXT.muted, margin: '0 0 4px' }}>
              HR &amp; Administration · Employee
            </p>
            <h1 data-tour="hr-emp-header" style={{ fontSize: 24, fontWeight: 700, color: TEXT.heading, margin: '0 0 4px', display: 'flex', alignItems: 'center', gap: 10, flexWrap: 'wrap' }}>
              {emp?.name || (loading ? 'Loading…' : 'Employee')}
              {emp && (emp.has_profile
                ? <StatusPill label={EMPLOYMENT_STATUS_LABELS[statusKey] || statusKey} hex={EMPLOYMENT_STATUS_HEX[statusKey] || '#64748B'} />
                : <StatusPill label="No HR profile" hex="#D97706" />)}
              {emp && !emp.is_active && <StatusPill label="Account deactivated" hex="#64748B" />}
            </h1>
            {emp && <EmployeeHeaderSummary p={emp} />}
          </div>
        </div>
        {!vis.preview && <div style={{ display: 'flex', gap: 10, alignItems: 'center' }}>
          {emp && can('hr', 'employees', emp.has_profile ? 'edit' : 'create') && (
            <button type="button" data-tour="hr-emp-edit-btn" style={primaryBtnStyle} onClick={() => router.push(`/dashboard/hr/employees/${params.id}/edit`)}>
              {emp.has_profile ? 'Edit Profile' : 'Create HR Profile'}
            </button>
          )}
          {emp && emp.has_profile && emp.profile_id && me?.role === 'admin' && (
            <button type="button" style={dangerBtnStyle} onClick={() => setAdminDeleteOpen(true)}>Delete (admin)</button>
          )}
          <button data-tour="hr-emp-back-btn" onClick={() => router.push('/dashboard/hr/employees')} type="button" style={secondaryBtnStyle}>← Back</button>
        </div>}
      </div>
      </VisSection>

      <UploadFailedNotice />
      <ErrorBanner errors={error} />

      {emp && (
        <>
          <div style={{ display: 'flex', gap: 4, borderBottom: '1px solid rgba(0,0,0,0.08)', marginBottom: 18, flexWrap: 'wrap' }}>
            {tabs.map((t) => {
              const active = tab === t.key
              return (
                <button
                  key={t.key}
                  type="button"
                  data-tour={`hr-emp-tab-${t.key}`}
                  onClick={() => switchTab(t.key)}
                  style={{
                    background: 'none', border: 'none', cursor: 'pointer', padding: '9px 14px', fontSize: 13, fontWeight: 600,
                    color: active ? '#E85A1F' : TEXT.muted, borderBottom: active ? '2px solid #FF7A45' : '2px solid transparent', marginBottom: -1,
                  }}
                >
                  {t.label}
                </button>
              )
            })}
          </div>

          {tab === 'profile' && (
            <>
              {!emp.has_profile && (
                <div style={{ ...sectionStyle, display: 'flex', justifyContent: 'space-between', alignItems: 'center', gap: 16, flexWrap: 'wrap' }}>
                  <div>
                    <h3 style={{ fontSize: 15, fontWeight: 700, color: TEXT.heading, margin: '0 0 4px' }}>No HR profile yet</h3>
                    <p style={{ fontSize: 13, color: TEXT.muted, margin: 0 }}>
                      Only the details synced from Azure are shown below. Use Create HR Profile (top right) to record employee code, grade, shift, employment type, statutory IDs and emergency contact.
                    </p>
                  </div>
                </div>
              )}
              <EmployeeProfileView p={emp} audience="hr" />
              {!vis.preview && me?.role === 'admin' && <EmployeeHistorySection profileId={emp.profile_id} reloadKey={emp.updated_at} />}
            </>
          )}
          {tab === 'assignment' && tabAllowed('assignment') && <EmployeeAssignmentTab userId={id} />}
          {tab === 'documents' && tabAllowed('documents') && <EmployeeDocumentsTab userId={id} />}
          {tab === 'lifecycle' && tabAllowed('lifecycle') && <EmployeeLifecycleTab userId={id} userRef={params.id} />}
          {tab === 'leave' && tabAllowed('leave') && <EmployeeLeaveTab userId={id} profileId={emp.profile_id} />}
          {tab === 'attendance' && tabAllowed('attendance') && <EmployeeAttendanceTab userId={id} profileId={emp.profile_id} />}
          {tab === 'assets' && tabAllowed('assets') && <EmployeeAssetsTab userId={id} />}
        </>
      )}
      <ReasonSheet
        open={adminDeleteOpen}
        title={`Delete the HR record of ${emp?.name || 'this employee'} (admin)?`}
        message="Normally a person with a portal account is marked Exited instead. Their portal account is NOT deleted — it simply has no HR record afterwards; documents filed on the account stay on it. A record with attendance, punches, leave, overtime or corrections is never deleted. The audit log keeps the reason."
        label="Reason for admin override"
        placeholder="At least 10 characters, e.g. HR record created twice for the same person"
        confirmLabel="Delete (admin)"
        requireValue
        onConfirm={async (reason) => {
          if (!emp?.profile_id) return 'This person has no HR record to delete.'
          await hrRecordActionsApi.adminDeleteRecord(emp.profile_id, reason)
          setAdminDeleteOpen(false)
          router.push('/dashboard/hr/employees')
        }}
        onCancel={() => setAdminDeleteOpen(false)}
      />
    </div>
  )
}
