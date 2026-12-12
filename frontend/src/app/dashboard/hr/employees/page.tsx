'use client'

import { useEffect, useMemo, useState } from 'react'
import { useRouter } from 'next/navigation'
import { useRequireApp } from '@/hooks/useAuth'
import { useCan, viewScope } from '@/lib/permissions'
import { useAuthStore } from '@/store/authStore'
import { useVisibility } from '@/lib/visibility'
import { VisTd, VisTh } from '@/lib/visibilityComponents'
import { sampleEmployees } from '@/lib/hrPreviewSamples'
import { hrApi } from '@/lib/api'
import { HrEmployeeListItem, HrEmployeeListResponse, HrLookups } from '@/types'
import { TEXT, BORDER, GLASS, SHADOWS } from '@/lib/theme'
import { primaryBtnStyle, secondaryBtnStyle, pageBtnStyle, RowCount } from '@/components/shared/ui'
import FilterMenu from '@/components/shared/FilterMenu'
import HrNav from '@/components/hr/HrNav'
import { extractErrorMessages } from '@/lib/validation'
import {
  tableWrapStyle, thStyle, tdStyle, searchInputStyle, linkActionStyle, ErrorBanner, Avatar, StatusPill, formatDate,
  EMPLOYMENT_STATUS_LABELS, EMPLOYMENT_STATUS_HEX, EMPLOYMENT_TYPE_LABELS, WORKER_TYPE_LABELS, RECORD_STATUS_LABELS, RECORD_STATUS_HEX,
} from '@/components/hr/masters/masterUi'
import { recordPath } from '@/lib/recordRef'
import { todayIso } from '@/components/hr/admin/adminUi'
import EmployeeImportDialog from '@/components/hr/employee/EmployeeImportDialog'
import ScopeNote from '@/components/shared/ScopeNote'

const PAGE_SIZE = 50

const statCardStyle: React.CSSProperties = {
  borderRadius: 14, background: GLASS.card, backdropFilter: GLASS.blur, WebkitBackdropFilter: GLASS.blur,
  border: `1px solid ${GLASS.border}`, boxShadow: SHADOWS.glass(), padding: '12px 16px', minWidth: 150, cursor: 'pointer',
}

type SortKey = 'name' | 'employee_code' | 'department' | 'branch' | 'date_of_joining' | 'employment_status'

// `col` = the column's key in the role-wise visibility catalogue (core/features/hr.py, table "employees");
// Employee, Code and Status are always shown.
const COLUMNS: { key: SortKey | null; label: string; col?: string }[] = [
  { key: 'name', label: 'Employee' },
  { key: 'employee_code', label: 'Code' },
  { key: 'department', label: 'Department', col: 'department' },
  { key: 'branch', label: 'Plant', col: 'plant' },
  { key: null, label: 'Manager', col: 'manager' },
  { key: 'date_of_joining', label: 'Joined', col: 'joined' },
  { key: 'employment_status', label: 'Status' },
  { key: null, label: '' },
]

export default function HrEmployeesPage() {
  const { isAuthorized, isLoading } = useRequireApp('hr')
  const { can } = useCan()
  const authUser = useAuthStore((st) => st.user)
  const scopeLimited = !!authUser && viewScope(authUser, 'hr') !== 'organization'
  const router = useRouter()
  // Role-wise visibility (Organization › Role & Permissions › HR › Employees › Visibility): hidden list columns.
  // In the Role editor's "Preview & choose" (vis.preview) the list draws 3 made-up rows and every column, with toggles.
  const vis = useVisibility('hr:employees')
  const showCol = (col?: string) => !col || vis.preview || vis.showColumn('employees', col)
  const columns = COLUMNS.filter((c) => showCol(c.col))

  const [lookups, setLookups] = useState<HrLookups | null>(null)
  const [data, setData] = useState<HrEmployeeListResponse | null>(vis.preview ? {
    items: sampleEmployees, total: sampleEmployees.length, page: 1, page_size: PAGE_SIZE,
    total_users: sampleEmployees.length, with_profile: sampleEmployees.length, without_profile: 0,
  } : null)
  const [loading, setLoading] = useState(!vis.preview)
  const [error, setError] = useState<string[]>([])

  const [searchText, setSearchText] = useState('')
  const [search, setSearch] = useState('')
  const [departmentName, setDepartmentName] = useState('')
  const [branchId, setBranchId] = useState('')
  const [employmentStatus, setEmploymentStatus] = useState('')
  const [employmentType, setEmploymentType] = useState('')
  const [workerType, setWorkerType] = useState('')
  const [userStatus, setUserStatus] = useState('active')
  const [sort, setSort] = useState<SortKey>('name')
  const [order, setOrder] = useState<'asc' | 'desc'>('asc')
  const [page, setPage] = useState(1)
  const [importOpen, setImportOpen] = useState(false)
  const [reloadKey, setReloadKey] = useState(0)

  // debounce the search box
  useEffect(() => {
    const t = setTimeout(() => { setSearch(searchText.trim()); setPage(1) }, 300)
    return () => clearTimeout(t)
  }, [searchText])

  useEffect(() => {
    if (!isAuthorized || vis.preview) return
    hrApi.getLookups({ include_inactive: true }).then(setLookups).catch((err) => setError(extractErrorMessages(err, "Couldn't load the filter lists.")))
  }, [isAuthorized, vis.preview])

  useEffect(() => {
    if (!isAuthorized || vis.preview) return
    let cancelled = false
    setLoading(true)
    const params: Record<string, unknown> = { page, page_size: PAGE_SIZE, sort, order, user_status: userStatus }
    if (search) params.search = search
    if (departmentName) params.department_name = departmentName
    if (branchId) params.branch_id = branchId
    if (employmentStatus) params.employment_status = employmentStatus
    if (employmentType) params.employment_type = employmentType
    if (workerType) params.worker_type = workerType
    // HR records only: portal (Azure) accounts without an HR record are not employees here (owner, 2026-12-03).
    params.has_profile = true
    hrApi.listEmployees(params)
      .then((res) => { if (!cancelled) { setData(res); setError([]) } })
      .catch((err) => { if (!cancelled) setError(extractErrorMessages(err, "Couldn't load employees.")) })
      .finally(() => { if (!cancelled) setLoading(false) })
    return () => { cancelled = true }
  }, [isAuthorized, vis.preview, page, sort, order, search, departmentName, branchId, employmentStatus, employmentType, workerType, userStatus, reloadKey])

  const resetPage = <T,>(setter: (v: T) => void) => (v: T) => { setter(v); setPage(1) }

  const toggleSort = (key: SortKey) => {
    if (sort === key) setOrder(order === 'asc' ? 'desc' : 'asc')
    else { setSort(key); setOrder('asc') }
    setPage(1)
  }

  const filtersActive = !!(search || departmentName || branchId || employmentStatus || employmentType || workerType || userStatus !== 'active')
  const clearFilters = () => {
    setSearchText(''); setSearch(''); setDepartmentName(''); setBranchId('')
    setEmploymentStatus(''); setEmploymentType(''); setWorkerType(''); setUserStatus('active'); setPage(1)
  }

  // Every plant has its own department rows (e.g. "HR & Admin" in Unit 1 and Unit 2): list each name once,
  // only the chosen plant's departments when a plant is picked. The server matches the name in every plant.
  const deptOptions = useMemo(() => {
    const seen = new Map<string, string>()
    for (const d of lookups?.departments || []) {
      if (branchId && d.branch_id && String(d.branch_id) !== branchId) continue
      const k = d.name.trim().toLowerCase()
      if (!seen.has(k)) seen.set(k, d.name.trim())
    }
    return [...seen.values()].sort((a, b) => a.localeCompare(b)).map((n) => ({ value: n, label: n }))
  }, [lookups, branchId])

  const items: HrEmployeeListItem[] = data?.items || []
  const today = todayIso()
  const total = data?.total || 0
  const pages = Math.max(1, Math.ceil(total / PAGE_SIZE))
  const from = total ? (page - 1) * PAGE_SIZE + 1 : 0
  const to = Math.min(page * PAGE_SIZE, total)

  if (isLoading || !isAuthorized) return null

  return (
    <div>
      {!vis.preview && <HrNav />}

      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start', gap: 16, marginBottom: 16, flexWrap: 'wrap' }}>
        <div>
          <p style={{ fontSize: 11.5, fontWeight: 600, letterSpacing: '.05em', textTransform: 'uppercase', color: TEXT.muted, margin: '0 0 4px' }}>
            HR &amp; Administration
          </p>
          <h1 style={{ fontSize: 24, fontWeight: 700, color: TEXT.heading, margin: '0 0 4px' }}>Employees</h1>
          <p style={{ fontSize: 13.5, color: TEXT.muted, margin: 0 }}>{vis.preview ? 'Columns are shown with sample data.' : 'Employees added in HR. Use + Add Employee to add someone; open a row to view or edit their record.'}</p>
        </div>
        {!vis.preview && <div style={{ display: 'flex', gap: 10, alignItems: 'center', flexWrap: 'wrap' }}>
          {can('hr', 'employees', 'create') && (
            <button type="button" data-tour="hr-emp-add-worker-btn" style={primaryBtnStyle} onClick={() => router.push('/dashboard/hr/employees/workers/new')}
              title="Dynamic workforce form — office, workshop, housekeeping or contract labour, with or without a portal account">
              + Add Employee
            </button>
          )}
          {can('hr', 'employees', 'create') && (
            <button type="button" data-tour="hr-emp-import-btn" style={secondaryBtnStyle} onClick={() => setImportOpen(true)}
              title="Bulk-add employees of any worker category from an Excel file">
              Import from Excel
            </button>
          )}
          <button type="button" data-tour="hr-emp-orgchart-btn" style={secondaryBtnStyle} onClick={() => router.push('/dashboard/hr/org-chart')}>View Org Chart</button>
        </div>}
      </div>

      {data && (
        <div data-tour="hr-emp-stats" style={{ display: 'flex', gap: 12, flexWrap: 'wrap', marginBottom: 16 }}>
          <div style={statCardStyle} onClick={() => { clearFilters() }} title="Click to clear the filters">
            <p style={{ fontSize: 11, fontWeight: 600, letterSpacing: '.05em', textTransform: 'uppercase', color: TEXT.muted, margin: '0 0 4px' }}>Employees</p>
            <p style={{ fontSize: 22, fontWeight: 700, color: TEXT.heading, margin: 0 }}>{data.with_profile}</p>
          </div>
        </div>
      )}

      <div style={{ display: 'flex', gap: 10, flexWrap: 'wrap', alignItems: 'center', marginBottom: 14 }}>
        <input data-tour="hr-emp-search" style={searchInputStyle} value={searchText} onChange={(e) => setSearchText(e.target.value)} placeholder="Search name, email, employee code or attendance ID…" />
        <FilterMenu
          tourId="hr-emp-filter"
          fields={[
            { key: 'department', label: 'Department', value: departmentName, allLabel: 'All departments', options: deptOptions },
            { key: 'branch', label: 'Plant', value: branchId, allLabel: 'All plants', options: (lookups?.branches || []).map((b) => ({ value: String(b.id), label: b.name })) },
            { key: 'status', label: 'Employment status', value: employmentStatus, allLabel: 'Any status', options: Object.entries(EMPLOYMENT_STATUS_LABELS).map(([k, v]) => ({ value: k, label: v })) },
            { key: 'type', label: 'Employment type', value: employmentType, allLabel: 'Any type', options: Object.entries(EMPLOYMENT_TYPE_LABELS).map(([k, v]) => ({ value: k, label: v })) },
            { key: 'worker', label: 'Worker category', value: workerType, allLabel: 'Any worker category', options: Object.entries(WORKER_TYPE_LABELS).filter(([k]) => k !== 'contract').map(([k, v]) => ({ value: k, label: v })) },
            { key: 'account', label: 'Portal account', value: userStatus, defaultValue: 'active', allLabel: 'Active accounts', options: [{ value: 'inactive', label: 'Deactivated accounts' }, { value: 'all', label: 'All accounts' }] },
          ]}
          onChange={(key, v) => {
            const set = { department: setDepartmentName, branch: setBranchId, status: setEmploymentStatus, type: setEmploymentType, worker: setWorkerType, account: setUserStatus }[key]
            if (set) resetPage(set)(v)
          }}
          onClear={clearFilters}
        />
      </div>

      <ErrorBanner errors={error} />

      {!vis.preview && <ScopeNote module="hr" empty={!loading && items.length === 0} />}
      <div data-tour="hr-emp-table" style={tableWrapStyle}>
        <table style={{ width: '100%', borderCollapse: 'collapse', minWidth: 1100 }}>
          <thead>
            <tr>
              {columns.map((c, ci) => c.col ? (
                // A hideable column: VisTh draws the show / hide toggle in "Preview & choose".
                <VisTh key={c.label} vis={vis} table="employees" k={c.col}
                  style={{ ...thStyle, cursor: c.key ? 'pointer' : 'default', userSelect: 'none' }}
                  onClick={() => c.key && !vis.preview && toggleSort(c.key)} title={c.key ? 'Sort' : undefined}>
                  {c.label}{c.key && sort === c.key ? (order === 'asc' ? ' ▲' : ' ▼') : ''}
                </VisTh>
              ) : (
                <th
                  key={c.label || 'view'}
                  style={{ ...thStyle, cursor: c.key ? 'pointer' : 'default', userSelect: 'none' }}
                  onClick={() => c.key && !vis.preview && toggleSort(c.key)}
                  title={c.key ? 'Sort' : undefined}
                >
                  {c.label}{c.key && sort === c.key ? (order === 'asc' ? ' ▲' : ' ▼') : ''}{ci === 0 && <RowCount count={total} />}
                </th>
              ))}
            </tr>
          </thead>
          <tbody>
            {loading && <tr><td colSpan={columns.length} style={{ ...tdStyle, textAlign: 'center', color: TEXT.muted, padding: 24 }}>Loading…</td></tr>}
            {!loading && items.length === 0 && (
              <tr><td colSpan={columns.length} style={{ ...tdStyle, textAlign: 'center', color: TEXT.muted, padding: 24 }}>
                {filtersActive ? 'Nobody matches these filters.' : scopeLimited ? 'Nobody within your data access — see the note above.' : 'No employees yet. Use + Add Employee to add the first one.'}
              </td></tr>
            )}
            {!loading && items.map((e) => {
              // People with no portal account are opened by their HR profile id.
              const href = e.has_login === false ? recordPath('/dashboard/hr/employees/workers', e, 'profile_id') : recordPath('/dashboard/hr/employees', e, 'user_id')
              return (
              <tr key={e.user_id ?? `w${e.profile_id}`} onClick={() => { if (!vis.preview) router.push(href) }} style={{ cursor: vis.preview ? 'default' : 'pointer', opacity: e.is_active ? 1 : 0.6 }}>
                <td style={tdStyle}>
                  <div style={{ display: 'flex', alignItems: 'center', gap: 10 }}>
                    <Avatar name={e.name} url={e.profile_photo_url} id={e.user_id ?? e.profile_id ?? undefined} />
                    <div style={{ minWidth: 0 }}>
                      <div style={{ fontWeight: 600, color: TEXT.heading }}>{e.name}</div>
                      <div style={{ fontSize: 11.5, color: TEXT.muted }}>
                        {e.has_login === false
                          ? `${WORKER_TYPE_LABELS[e.worker_type || ''] || 'Worker'}${e.contractor_name ? ` · ${e.contractor_name}` : ''} · no portal login`
                          : `${e.email}${e.worker_type && e.worker_type !== 'office' ? ` · ${WORKER_TYPE_LABELS[e.worker_type]}` : ''}`}
                      </div>
                    </div>
                  </div>
                </td>
                <td style={{ ...tdStyle, color: TEXT.secondary, whiteSpace: 'nowrap' }}>{e.employee_code || '—'}</td>
                <VisTd vis={vis} table="employees" k="department" style={{ ...tdStyle, color: TEXT.secondary }}>{e.department_name || '—'}</VisTd>
                <VisTd vis={vis} table="employees" k="plant" style={{ ...tdStyle, color: TEXT.secondary }}>{e.branch_name || '—'}</VisTd>
                <VisTd vis={vis} table="employees" k="manager" style={{ ...tdStyle, color: TEXT.secondary }}>{e.reporting_manager_name || '—'}</VisTd>
                <VisTd vis={vis} table="employees" k="joined" style={{ ...tdStyle, color: TEXT.secondary, whiteSpace: 'nowrap' }}>{formatDate(e.date_of_joining)}</VisTd>
                <td style={tdStyle} data-tour="hr-emp-status-badge">
                  {!e.has_profile
                    ? <StatusPill label="No HR profile" hex="#D97706" />
                    : <StatusPill label={EMPLOYMENT_STATUS_LABELS[e.employment_status || ''] || e.employment_status || '—'} hex={EMPLOYMENT_STATUS_HEX[e.employment_status || ''] || '#64748B'} />}
                  {!e.is_active && e.has_login !== false && <div style={{ fontSize: 10.5, color: TEXT.muted, marginTop: 3 }}>Account deactivated</div>}
                  {e.record_status && e.record_status !== 'complete' && (
                    <div style={{ fontSize: 10.5, fontWeight: 700, color: RECORD_STATUS_HEX[e.record_status] || TEXT.muted, marginTop: 3 }}>
                      {RECORD_STATUS_LABELS[e.record_status] || e.record_status} record
                    </div>
                  )}
                  {e.contract_end_date && e.contract_end_date < today && e.employment_status !== 'exited' && (
                    <div style={{ fontSize: 10.5, fontWeight: 700, color: '#DC2626', marginTop: 3 }} title="Nobody should work past their contract — renew it or record the exit">
                      Contract expired {formatDate(e.contract_end_date)}
                    </div>
                  )}
                </td>
                <td style={{ ...tdStyle, textAlign: 'right', whiteSpace: 'nowrap' }} data-tour="hr-emp-row-action" onClick={(ev) => ev.stopPropagation()}>
                  {!e.has_profile && can('hr', 'employees', 'create') ? <span style={{ ...linkActionStyle, cursor: 'pointer' }} onClick={() => router.push(`${href}/edit`)}>Create profile</span> : null}
                </td>
              </tr>
              )
            })}
          </tbody>
        </table>
      </div>

      <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', gap: 12, marginTop: 12, flexWrap: 'wrap' }}>
        <span style={{ fontSize: 12.5, color: TEXT.muted }}>{total ? `Showing ${from}–${to} of ${total}` : ''}</span>
        {pages > 1 && (
          <div data-tour="hr-emp-pagination" style={{ display: 'flex', alignItems: 'center', gap: 8 }}>
            <button type="button" style={pageBtnStyle(page <= 1)} disabled={page <= 1} onClick={() => setPage(page - 1)}>‹ Prev</button>
            <span style={{ fontSize: 12.5, color: TEXT.secondary }}>Page {page} of {pages}</span>
            <button type="button" style={pageBtnStyle(page >= pages)} disabled={page >= pages} onClick={() => setPage(page + 1)}>Next ›</button>
          </div>
        )}
      </div>

      {can('hr', 'employees', 'create') && (
        <EmployeeImportDialog open={importOpen} onClose={() => setImportOpen(false)} onImported={() => setReloadKey((k) => k + 1)} />
      )}
    </div>
  )
}
