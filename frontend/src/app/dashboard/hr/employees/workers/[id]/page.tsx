'use client'

import { useEffect, useMemo, useState } from 'react'
import { useParams, useRouter } from 'next/navigation'
import { useAuth, useRequireApp } from '@/hooks/useAuth'
import { useCan } from '@/lib/permissions'
import { hrApi } from '@/lib/api'
import { HrEmployeeProfile, HrFormRules } from '@/types'
import { TEXT } from '@/lib/theme'
import { primaryBtnStyle, secondaryBtnStyle, dangerBtnStyle } from '@/components/shared/ui'
import ConfirmDialog from '@/components/erp/ConfirmDialog'
import ReasonSheet from '@/components/shared/ReasonSheet'
import { hrRecordActionsApi } from '@/lib/hrRecordActionsApi'
import HrNav from '@/components/hr/HrNav'
import EmployeeProfileView, { EmployeeHeaderSummary } from '@/components/hr/employee/EmployeeProfileView'
import { extractErrorMessages } from '@/lib/validation'
import {
  sectionStyle, ErrorBanner, StatusPill, EMPLOYMENT_STATUS_LABELS, EMPLOYMENT_STATUS_HEX, WORKER_TYPE_LABELS, WORKER_TYPE_HEX,
} from '@/components/hr/masters/masterUi'
import { useRecordId } from '@/lib/recordRef'
import InvalidRecordLink from '@/components/erp/InvalidRecordLink'
import { EmployeeHeaderPhoto } from '@/components/hr/employee/EmployeePhotoSlot'
import JoiningDocumentsChecklist, { DocumentOwner, UploadFailedNotice } from '@/components/hr/employee/JoiningDocumentsChecklist'
import EmployeeHistorySection from '@/components/hr/employee/EmployeeHistorySection'
import EmployeeLeaveTab from '@/components/hr/employee/EmployeeLeaveTab'
import EmployeeAttendanceTab from '@/components/hr/employee/EmployeeAttendanceTab'

const WORKER_TABS = [
  { key: 'profile', label: 'Profile' },
  { key: 'leave', label: 'Leave' },
  { key: 'attendance', label: 'Attendance' },
] as const
type WorkerTabKey = (typeof WORKER_TABS)[number]['key']

/** An employee with no portal account (workshop / contract labour). Leave and
 *  attendance work on the HR record itself (profile id), exactly as for staff
 *  with a login; HR enters them. */
export default function HrWorkerDetailPage() {
  const { isAuthorized, isLoading } = useRequireApp('hr')
  const { can, canFeature, canDelete } = useCan()
  const router = useRouter()
  const params = useParams<{ id: string }>()
  const { id: idResolved, error: linkError } = useRecordId(params?.id)
  const id = idResolved ?? 0

  const [emp, setEmp] = useState<HrEmployeeProfile | null>(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string[]>([])
  const [rules, setRules] = useState<HrFormRules | null>(null)
  const [deleteOpen, setDeleteOpen] = useState(false)
  const [deleting, setDeleting] = useState(false)
  // Admin override (2026-12-10): delete a record the normal Delete refuses (lifecycle events), never one with
  // attendance / leave / payroll history — the server decides and says why.
  const { user } = useAuth()
  const isAdmin = user?.role === 'admin'
  const [adminDeleteOpen, setAdminDeleteOpen] = useState(false)
  const owner: DocumentOwner = useMemo(() => (id ? { kind: 'worker', id } : null), [id])
  const [tab, setTab] = useState<WorkerTabKey>('profile')
  // Same sub-tabs (and role features) as the staff record page: Employees › Leave / Attendance.
  const tabs = WORKER_TABS.filter((t) => t.key === 'profile' || canFeature('hr', 'employees', t.key, 'view'))
  const tabAllowed = (t: string) => tabs.some((x) => x.key === t)
  useEffect(() => {
    const t = new URLSearchParams(window.location.search).get('tab')
    if (t === 'leave' || t === 'attendance') setTab(t)
  }, [])
  const switchTab = (t: WorkerTabKey) => {
    setTab(t)
    const url = new URL(window.location.href)
    if (t === 'profile') url.searchParams.delete('tab')
    else url.searchParams.set('tab', t)
    window.history.replaceState(null, '', url.toString())
  }

  useEffect(() => {
    if (!isAuthorized || !id) return
    Promise.all([hrApi.getWorker(id), hrApi.getWorkforceFormRules()])
      .then(([p, rl]) => { setEmp(p); setRules(rl); setError([]) })
      .catch((err) => setError(extractErrorMessages(err, "Couldn't load this employee.")))
      .finally(() => setLoading(false))
  }, [isAuthorized, id])

  const runDelete = async () => {
    if (deleting) return
    setDeleting(true)
    try {
      await hrApi.deleteWorker(id)
      router.push('/dashboard/hr/employees')
    } catch (err) {
      setDeleteOpen(false)
      setError(extractErrorMessages(err, "Couldn't delete this employee record."))
      window.scrollTo({ top: 0, behavior: 'smooth' })
    } finally {
      setDeleting(false)
    }
  }

  if (isLoading || !isAuthorized) return null
  if (linkError) return (<div><HrNav /><InvalidRecordLink message={linkError} listHref="/dashboard/hr/employees" listLabel="Back to employees" /></div>)
  if (!id) return <div><HrNav /></div>

  const statusKey = emp?.employment_status || ''
  const wt = emp?.worker_type || 'factory'

  return (
    <div>
      <HrNav />

      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start', gap: 16, marginBottom: 18, flexWrap: 'wrap' }}>
        <div style={{ display: 'flex', gap: 14, alignItems: 'center', minWidth: 0 }}>
          {emp && <EmployeeHeaderPhoto owner={owner} name={emp.name} />}
          <div style={{ minWidth: 0 }}>
            <p style={{ fontSize: 11.5, fontWeight: 600, letterSpacing: '.05em', textTransform: 'uppercase', color: TEXT.muted, margin: '0 0 4px' }}>
              HR &amp; Administration · Employee
            </p>
            <h1 style={{ fontSize: 24, fontWeight: 700, color: TEXT.heading, margin: '0 0 4px', display: 'flex', alignItems: 'center', gap: 10, flexWrap: 'wrap' }}>
              {emp?.name || (loading ? 'Loading…' : 'Employee')}
              {emp && <StatusPill label={EMPLOYMENT_STATUS_LABELS[statusKey] || statusKey} hex={EMPLOYMENT_STATUS_HEX[statusKey] || '#64748B'} />}
              {emp && <StatusPill label={WORKER_TYPE_LABELS[wt] || wt} hex={WORKER_TYPE_HEX[wt] || '#64748B'} />}
            </h1>
            {emp && <EmployeeHeaderSummary p={emp} extra={`No portal login${emp.contractor_name ? ` · via ${emp.contractor_name}` : ''}`} />}
          </div>
        </div>
        <div style={{ display: 'flex', gap: 10, alignItems: 'center' }}>
          {emp && can('hr', 'employees', 'edit') && (
            <button type="button" style={primaryBtnStyle} onClick={() => router.push(`/dashboard/hr/employees/workers/${params.id}/edit`)}>Edit Profile</button>
          )}
          {emp && canDelete('hr', 'employees', emp.created_by_id ?? null) && (
            <button type="button" data-tour="hr-employee-delete-btn" style={dangerBtnStyle} onClick={() => setDeleteOpen(true)} disabled={deleting}>Delete</button>
          )}
          {emp && isAdmin && (
            <button type="button" style={dangerBtnStyle} onClick={() => setAdminDeleteOpen(true)} disabled={deleting}>Delete (admin)</button>
          )}
          <button onClick={() => router.push('/dashboard/hr/employees')} type="button" style={secondaryBtnStyle}>← Back</button>
        </div>
      </div>

      <UploadFailedNotice />
      <ErrorBanner errors={error} />

      {emp && tabs.length > 1 && (
        <div style={{ display: 'flex', gap: 4, borderBottom: '1px solid rgba(0,0,0,0.08)', marginBottom: 18, flexWrap: 'wrap' }}>
          {tabs.map((t) => {
            const active = tab === t.key
            return (
              <button
                key={t.key}
                type="button"
                data-tour={`hr-worker-tab-${t.key}`}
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
      )}

      {emp && tab === 'leave' && tabAllowed('leave') && <EmployeeLeaveTab profileId={emp.profile_id ?? id} />}
      {emp && tab === 'attendance' && tabAllowed('attendance') && <EmployeeAttendanceTab profileId={emp.profile_id ?? id} />}

      {emp && (tab === 'profile' || !tabAllowed(tab)) && <EmployeeProfileView p={emp} audience="hr" />}

      {emp && rules && (tab === 'profile' || !tabAllowed(tab)) && canFeature('hr', 'employees', 'documents', 'view') && (
        <div style={sectionStyle}>
          <p style={{ fontSize: 12, fontWeight: 600, letterSpacing: '.05em', textTransform: 'uppercase', color: TEXT.secondary, margin: '0 0 14px' }}>Documents</p>
          <JoiningDocumentsChecklist
            rules={rules}
            ctx={{ worker_type: emp.worker_type || 'factory', employment_type: emp.employment_type, has_login: false }}
            owner={owner}
            staged={[]}
            onStage={() => { /* the record exists — files upload straight away */ }}
            onChanged={() => { hrApi.getWorker(id).then(setEmp).catch(() => { /* status refresh only */ }) }}
          />
        </div>
      )}

      {emp && isAdmin && (tab === 'profile' || !tabAllowed(tab)) && <EmployeeHistorySection profileId={emp.profile_id ?? id} reloadKey={`${emp.updated_at || ''}|${emp.documents_received?.length ?? 0}`} />}

      <ReasonSheet
        open={adminDeleteOpen}
        title={`Delete ${emp?.name || 'this employee'} (admin)?`}
        message="For a record the normal Delete refuses (for example it has lifecycle events). A record with attendance, punches, leave, overtime or corrections is never deleted — mark the person Exited instead. The audit log keeps the reason."
        label="Reason for admin override"
        placeholder="At least 10 characters, e.g. duplicate record created by the import of 05-12"
        confirmLabel="Delete (admin)"
        requireValue
        onConfirm={async (reason) => {
          await hrRecordActionsApi.adminDeleteRecord(id, reason)
          setAdminDeleteOpen(false)
          router.push('/dashboard/hr/employees')
        }}
        onCancel={() => setAdminDeleteOpen(false)}
      />
      <ConfirmDialog
        open={deleteOpen}
        danger
        title={`Delete ${emp?.name || 'this employee'}?`}
        message="Use this only for a record added by mistake (wrong import row, duplicate). The record, its biometric codes and its uploaded documents are removed; the audit log keeps a note. Someone who has left should be marked Exited instead."
        confirmLabel={deleting ? 'Deleting…' : 'Delete'}
        onConfirm={runDelete}
        onCancel={() => setDeleteOpen(false)}
      />
    </div>
  )
}
