'use client'

import Select from '@/components/shared/Select'
import { useCallback, useEffect, useMemo, useState } from 'react'
import { useRequireApp } from '@/hooks/useAuth'
import { useCan } from '@/lib/permissions'
import { hrApi } from '@/lib/api'
import { extractErrorMessages } from '@/lib/validation'
import type { HrTravelRequest } from '@/types'
import HrNav from '@/components/hr/HrNav'
import DateField from '@/components/erp/DateField'
import PromptDialog from '@/components/erp/PromptDialog'
import { TravelDetailDialog, travelDates, TRAVEL_MODE_LABELS, TRAVEL_STATUS_LABELS, TRAVEL_STATUS_HEX } from '@/components/hr/admin/TravelDialogs'
import {
  PageHeader, ErrorBanner, SuccessBanner, Pill, EmptyRow, filterInputStyle,
  tableWrapStyle, thStyle, tdStyle, linkActionStyle, fmtDate, fmtINR,
} from '@/components/hr/admin/adminUi'
import { TEXT } from '@/lib/theme'
import { personLabel } from '@/components/hr/masters/masterUi'
import { RowCount } from '@/components/shared/ui'

type TravelAction = { kind: 'approve' | 'reject' | 'complete'; t: HrTravelRequest }

export default function HrTravelPage() {
  const { isAuthorized, isLoading } = useRequireApp('hr')
  const { canFeature } = useCan()

  const [error, setError] = useState<string[]>([])
  const [notice, setNotice] = useState('')
  const [search, setSearch] = useState('')
  const [debounced, setDebounced] = useState('')
  const [dateFrom, setDateFrom] = useState('')
  const [dateTo, setDateTo] = useState('')

  const [travelStatus, setTravelStatus] = useState('')
  const [travel, setTravel] = useState<HrTravelRequest[]>([])
  const [travelLoading, setTravelLoading] = useState(true)
  const [action, setAction] = useState<TravelAction | null>(null)

  const [viewing, setViewing] = useState<HrTravelRequest | null>(null)

  useEffect(() => {
    const t = setTimeout(() => setDebounced(search), 300)
    return () => clearTimeout(t)
  }, [search])

  const common = useMemo(() => {
    const p: Record<string, unknown> = {}
    if (debounced.trim()) p.search = debounced.trim()
    if (dateFrom) p.date_from = dateFrom
    if (dateTo) p.date_to = dateTo
    return p
  }, [debounced, dateFrom, dateTo])

  const loadTravel = useCallback(() => {
    setTravelLoading(true)
    hrApi.listTravel({ ...common, ...(travelStatus ? { status: travelStatus } : {}) })
      .then((r) => { setTravel(r); setError([]) })
      .catch((err) => setError(extractErrorMessages(err, 'Travel requests could not be loaded.')))
      .finally(() => setTravelLoading(false))
  }, [common, travelStatus])

  useEffect(() => { if (isAuthorized) loadTravel() }, [isAuthorized, loadTravel])

  const runAction = async (remarks: string) => {
    if (!action) return
    const { kind, t } = action
    setAction(null)
    try {
      if (kind === 'approve') await hrApi.approveTravel(t.id, remarks)
      if (kind === 'reject') await hrApi.rejectTravel(t.id, remarks)
      if (kind === 'complete') await hrApi.completeTravel(t.id, remarks)
      setNotice(`${t.request_no} ${kind === 'complete' ? 'marked completed' : kind === 'approve' ? 'approved' : 'rejected'}.`)
      loadTravel()
    } catch (err) {
      setError(extractErrorMessages(err, 'The travel request could not be updated.'))
    }
  }

  if (isLoading || !isAuthorized) return null

  return (
    <div>
      <HrNav />

      <PageHeader
        title="Travel"
        subtitle="Every employee's travel requests with their tickets and bookings. Click a request to see its details and files. Approvals for your own reports also appear under Approvals."
      />

      <ErrorBanner error={error} />
      <SuccessBanner message={notice} />

      <div style={{ display: 'flex', gap: 10, marginBottom: 14, flexWrap: 'wrap', alignItems: 'center' }}>
        <input
          data-tour="hr-travel-search"
          style={{ ...filterInputStyle, flex: '1 1 220px', maxWidth: 320 }}
          placeholder="Search no., employee, city, purpose…"
          value={search}
          onChange={(e) => setSearch(e.target.value)}
        />
        <Select data-tour="hr-travel-status-filter" style={{ ...filterInputStyle, flex: '0 1 160px' }} value={travelStatus} onChange={(e) => setTravelStatus(e.target.value)}>
          <option value="">All statuses</option>
          {Object.entries(TRAVEL_STATUS_LABELS).map(([k, v]) => <option key={k} value={k}>{v}</option>)}
        </Select>
        <span style={{ fontSize: 12, color: TEXT.muted }}>Departing</span>
        <div data-tour="hr-travel-date-from" style={{ flex: '0 1 150px' }}><DateField value={dateFrom} onChange={setDateFrom} /></div>
        <span style={{ fontSize: 12, color: TEXT.muted }}>to</span>
        <div data-tour="hr-travel-date-to" style={{ flex: '0 1 150px' }}><DateField value={dateTo} onChange={setDateTo} /></div>
        {(search || dateFrom || dateTo || travelStatus) && (
          <button type="button" style={linkActionStyle} onClick={() => { setSearch(''); setDateFrom(''); setDateTo(''); setTravelStatus('') }}>Clear filters</button>
        )}
      </div>

      <div data-tour="hr-travel-table" style={tableWrapStyle}>
          <table style={{ width: '100%', borderCollapse: 'collapse', minWidth: 1080 }}>
            <thead>
              <tr>{['Request', 'Employee', 'Trip', 'Dates', 'Mode', 'Est. / Advance', 'Approver', 'Status', ''].map((h, hi) => <th key={h} style={thStyle}>{h}{hi === 0 && <RowCount count={travel.length} />}</th>)}</tr>
            </thead>
            <tbody>
              {travelLoading ? <EmptyRow colSpan={9} text="Loading…" /> : travel.length === 0 ? <EmptyRow colSpan={9} text="No travel requests match these filters." /> : travel.map((t) => (
                <tr key={t.id} onClick={() => setViewing(t)} style={{ cursor: 'pointer' }}>
                  <td style={{ ...tdStyle, fontWeight: 600, color: TEXT.heading, whiteSpace: 'nowrap' }}>
                    {t.request_no}
                    {(t.attachments || []).length > 0 && <div style={{ fontSize: 11.5, fontWeight: 400, color: TEXT.muted }}>{(t.attachments || []).length} file{(t.attachments || []).length === 1 ? '' : 's'}</div>}
                  </td>
                  <td style={tdStyle}>
                    <div>{personLabel(t.user_name, t.employee_code)}</div>
                    {t.user_department && <div style={{ fontSize: 12, color: TEXT.muted }}>{t.user_department}</div>}
                  </td>
                  <td style={tdStyle}>
                    <div style={{ fontWeight: 600 }}>{t.from_city} → {t.to_city}</div>
                    <div style={{ fontSize: 12, color: TEXT.muted, maxWidth: 260 }}>{t.purpose}</div>
                  </td>
                  <td style={{ ...tdStyle, whiteSpace: 'nowrap' }}>{travelDates(t)}</td>
                  <td style={tdStyle}>{TRAVEL_MODE_LABELS[t.travel_mode] || t.travel_mode}{t.accommodation_required ? <div style={{ fontSize: 12, color: TEXT.muted }}>+ stay</div> : null}</td>
                  <td style={{ ...tdStyle, whiteSpace: 'nowrap' }}>{fmtINR(t.estimated_cost)}{Number(t.advance_required) > 0 && <div style={{ fontSize: 12, color: TEXT.muted }}>Adv. {fmtINR(t.advance_required)}</div>}</td>
                  <td style={tdStyle}>
                    {t.decided_by_name || t.approver_name || 'HR (no manager)'}
                    {t.decision_remarks && <div style={{ fontSize: 12, color: TEXT.muted, whiteSpace: 'pre-wrap', maxWidth: 220 }}>“{t.decision_remarks}”</div>}
                  </td>
                  <td data-tour="hr-travel-status-badge" style={tdStyle}><Pill hex={TRAVEL_STATUS_HEX[t.status] || '#64748B'} label={TRAVEL_STATUS_LABELS[t.status] || t.status} /></td>
                  <td style={{ ...tdStyle, whiteSpace: 'nowrap' }} onClick={(e) => e.stopPropagation()}>
                    <div data-tour="hr-travel-row-actions" style={{ display: 'flex', gap: 10 }}>
                      <button type="button" style={linkActionStyle} onClick={() => setViewing(t)}>{t.can_attach ? 'Files' : 'View'}</button>
                      {t.can_decide && <button type="button" style={linkActionStyle} onClick={() => setAction({ kind: 'approve', t })}>Approve</button>}
                      {t.can_decide && <button type="button" style={{ ...linkActionStyle, color: '#DC2626' }} onClick={() => setAction({ kind: 'reject', t })}>Reject</button>}
                      {t.status === 'approved' && canFeature('hr', 'travel', 'complete_trip', 'edit') && <button type="button" style={linkActionStyle} onClick={() => setAction({ kind: 'complete', t })}>Mark completed</button>}
                    </div>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>

      <PromptDialog
        open={!!action}
        title={action ? `${action.kind === 'approve' ? 'Approve' : action.kind === 'reject' ? 'Reject' : 'Mark completed —'} ${action.t.request_no}?` : ''}
        message={action ? (action.kind === 'reject'
          ? `${action.t.user_name}'s trip ${action.t.from_city} → ${action.t.to_city}. Say why (required) so they can re-plan.`
          : action.kind === 'approve'
            ? `${action.t.user_name}'s trip ${action.t.from_city} → ${action.t.to_city} on ${fmtDate(action.t.depart_date)}.`
            : 'Closes the trip once it is over.') : undefined}
        placeholder={action?.kind === 'reject' ? 'Reason for rejection…' : 'Remarks (optional)…'}
        confirmLabel={action?.kind === 'approve' ? 'Approve' : action?.kind === 'reject' ? 'Reject' : 'Mark completed'}
        cancelLabel="Back"
        danger={action?.kind === 'reject'}
        onConfirm={runAction}
        onCancel={() => setAction(null)}
      />
      <TravelDetailDialog request={viewing} onClose={() => setViewing(null)} onChanged={() => loadTravel()} />
    </div>
  )
}
