'use client'

import Select from '@/components/shared/Select'
import { useCallback, useEffect, useState } from 'react'
import { useAuth } from '@/hooks/useAuth'
import { useCan } from '@/lib/permissions'
import { hrApi } from '@/lib/api'
import { extractErrorMessages } from '@/lib/validation'
import type { HrTravelRequest } from '@/types'
import HrNav from '@/components/hr/HrNav'
import MyHrTabs from '@/components/hr/MyHrTabs'
import PromptDialog from '@/components/erp/PromptDialog'
import { TravelFormDialog, TravelDetailDialog, travelDates, TRAVEL_MODE_LABELS, TRAVEL_STATUS_LABELS, TRAVEL_STATUS_HEX } from '@/components/hr/admin/TravelDialogs'
import {
  PageHeader, ErrorBanner, SuccessBanner, Pill, EmptyRow, primaryActionStyle, filterInputStyle,
  tableWrapStyle, thStyle, tdStyle, linkActionStyle, fmtINR,
} from '@/components/hr/admin/adminUi'
import { TEXT } from '@/lib/theme'
import { RowCount } from '@/components/shared/ui'

export default function MyTravelPage() {
  // Self-service: any logged-in user.
  const { user, isLoading } = useAuth()
  // Self-service: My HR create / edit (hr:me:*), not the HR-team tabs.
  const { can } = useCan()
  const [rows, setRows] = useState<HrTravelRequest[]>([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string[]>([])
  const [notice, setNotice] = useState('')
  const [status, setStatus] = useState('')
  const [formOpen, setFormOpen] = useState(false)
  const [editing, setEditing] = useState<HrTravelRequest | null>(null)
  const [cancelling, setCancelling] = useState<HrTravelRequest | null>(null)
  const [viewing, setViewing] = useState<HrTravelRequest | null>(null)
  // Files that failed to attach to a request that was itself submitted.
  const [uploadNote, setUploadNote] = useState('')

  const load = useCallback(() => {
    setLoading(true)
    hrApi.myTravel(status ? { status } : {})
      .then((r) => { setRows(r); setError([]) })
      .catch((err) => setError(extractErrorMessages(err, 'Your travel requests could not be loaded.')))
      .finally(() => setLoading(false))
  }, [status])

  useEffect(() => { if (user) load() }, [user, load])

  const doCancel = async (remarks: string) => {
    if (!cancelling) return
    const t = cancelling
    setCancelling(null)
    try {
      await hrApi.cancelTravel(t.id, remarks)
      setNotice(`${t.request_no} cancelled.`)
      load()
    } catch (err) {
      setError(extractErrorMessages(err, 'The travel request could not be cancelled.'))
    }
  }

  if (isLoading || !user) return null

  return (
    <div>
      <HrNav />
      <MyHrTabs />

      <PageHeader
        title="My Travel"
        subtitle="Request approval for business trips and keep the tickets, bookings and approval letters with the request."
        actions={can('hr', 'me', 'create') ? <button type="button" data-tour="hr-mytravel-new-btn" style={primaryActionStyle} onClick={() => { setEditing(null); setFormOpen(true) }}>+ New Travel Request</button> : undefined}
      />

      <ErrorBanner error={uploadNote ? [...error, uploadNote] : error} />
      <SuccessBanner message={notice} />

      <div style={{ display: 'flex', gap: 10, marginBottom: 14, flexWrap: 'wrap' }}>
        <Select data-tour="hr-mytravel-status-filter" style={{ ...filterInputStyle, flex: '0 1 170px' }} value={status} onChange={(e) => setStatus(e.target.value)}>
          <option value="">All statuses</option>
          {Object.entries(TRAVEL_STATUS_LABELS).map(([k, v]) => <option key={k} value={k}>{v}</option>)}
        </Select>
      </div>

      <div data-tour="hr-mytravel-table" style={tableWrapStyle}>
        <table style={{ width: '100%', borderCollapse: 'collapse', minWidth: 940 }}>
          <thead>
            <tr>{['Request', 'Trip', 'Dates', 'Mode', 'Est. cost', 'Approver', 'Status', ''].map((h, hi) => <th key={h} style={thStyle}>{h}{hi === 0 && <RowCount count={rows.length} />}</th>)}</tr>
          </thead>
          <tbody>
            {loading ? <EmptyRow colSpan={8} text="Loading…" /> : rows.length === 0 ? (
              <EmptyRow colSpan={8} text={status ? 'No travel requests with this status.' : 'You have not raised any travel requests yet.'} />
            ) : rows.map((t) => (
              <tr key={t.id} onClick={() => setViewing(t)} style={{ cursor: 'pointer' }}>
                <td style={{ ...tdStyle, fontWeight: 600, color: TEXT.heading, whiteSpace: 'nowrap' }}>
                  {t.request_no}
                  {(t.attachments || []).length > 0 && <div style={{ fontSize: 11.5, fontWeight: 400, color: TEXT.muted }}>{(t.attachments || []).length} file{(t.attachments || []).length === 1 ? '' : 's'}</div>}
                </td>
                <td style={tdStyle}>
                  <div style={{ fontWeight: 600 }}>{t.from_city} → {t.to_city}</div>
                  <div style={{ fontSize: 12, color: TEXT.muted, maxWidth: 280 }}>{t.purpose}</div>
                </td>
                <td style={{ ...tdStyle, whiteSpace: 'nowrap' }}>{travelDates(t)}</td>
                <td style={tdStyle}>{TRAVEL_MODE_LABELS[t.travel_mode] || t.travel_mode}</td>
                <td style={{ ...tdStyle, whiteSpace: 'nowrap' }}>
                  {fmtINR(t.estimated_cost)}
                  {Number(t.advance_required) > 0 && <div style={{ fontSize: 12, color: TEXT.muted }}>Advance {fmtINR(t.advance_required)}</div>}
                </td>
                <td style={tdStyle}>
                  {t.decided_by_name || t.approver_name || (t.status === 'pending' ? 'HR' : '—')}
                  {t.decision_remarks && <div style={{ fontSize: 12, color: TEXT.muted, whiteSpace: 'pre-wrap', maxWidth: 240 }}>“{t.decision_remarks}”</div>}
                </td>
                <td style={tdStyle}><Pill hex={TRAVEL_STATUS_HEX[t.status] || '#64748B'} label={TRAVEL_STATUS_LABELS[t.status] || t.status} /></td>
                <td style={{ ...tdStyle, whiteSpace: 'nowrap' }} onClick={(e) => e.stopPropagation()}>
                  <div style={{ display: 'flex', gap: 10 }}>
                    <button type="button" data-tour="hr-mytravel-open" style={linkActionStyle} onClick={() => setViewing(t)}>{t.can_attach ? 'Files' : 'View'}</button>
                    {t.can_edit && <button type="button" style={linkActionStyle} onClick={() => { setEditing(t); setFormOpen(true) }}>Edit</button>}
                    {t.can_cancel && <button type="button" style={{ ...linkActionStyle, color: '#DC2626' }} onClick={() => setCancelling(t)}>Cancel</button>}
                  </div>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      <TravelFormDialog
        open={formOpen}
        request={editing}
        onClose={() => setFormOpen(false)}
        onSaved={(t, note) => {
          setFormOpen(false)
          setNotice(editing ? `${t.request_no} updated.` : `${t.request_no} submitted${t.approver_name ? ` to ${t.approver_name}` : ' to HR'} for approval.`)
          setUploadNote(note || '')
          load()
        }}
      />
      <TravelDetailDialog request={viewing} onClose={() => setViewing(null)} onChanged={() => load()} />
      <PromptDialog
        open={!!cancelling}
        title={`Cancel ${cancelling?.request_no || ''}?`}
        message={cancelling?.status === 'approved' ? 'This trip is already approved; your approver will be told it is cancelled.' : 'The request will be withdrawn.'}
        placeholder="Reason (optional)…"
        confirmLabel="Cancel request"
        cancelLabel="Keep it"
        onConfirm={doCancel}
        onCancel={() => setCancelling(null)}
      />
    </div>
  )
}
