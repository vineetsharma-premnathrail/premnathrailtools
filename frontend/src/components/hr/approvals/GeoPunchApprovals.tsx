'use client'

import { useCallback, useEffect, useState } from 'react'
import { hrApi } from '@/lib/api'
import { HrGeoPunchApproval } from '@/types'
import { TEXT, GLASS, SHADOWS, BORDER } from '@/lib/theme'
import PromptDialog from '@/components/erp/PromptDialog'
import { smallSecondaryBtnStyle, RowCount } from '@/components/shared/ui'
import { extractErrorMessages } from '@/lib/validation'

const td: React.CSSProperties = { padding: '10px 14px', fontSize: 13, color: TEXT.body, borderTop: `1px solid ${BORDER.light}`, verticalAlign: 'top' }
const actionBtn = (color: string): React.CSSProperties => ({
  ...smallSecondaryBtnStyle, fontWeight: 700, borderRadius: 9999, border: `1px solid ${color}55`,
  background: `${color}14`, color, marginRight: 6,
})

function dmy(iso: string | null) {
  return iso ? `${iso.slice(8, 10)}/${iso.slice(5, 7)}/${iso.slice(0, 4)}` : '—'
}

// Phone check-ins / check-outs made outside every punch location, waiting for
// the signed-in user (the employee's reporting manager). Approving counts the
// punch in attendance; a rejected punch never counts.
export default function GeoPunchApprovals() {
  const [items, setItems] = useState<HrGeoPunchApproval[]>([])
  const [loaded, setLoaded] = useState(false)
  const [error, setError] = useState<string[]>([])
  const [notice, setNotice] = useState('')
  const [dialog, setDialog] = useState<{ kind: 'approve' | 'reject'; p: HrGeoPunchApproval } | null>(null)

  const load = useCallback(() => {
    hrApi.listGeoPunchesPendingForMe()
      .then(setItems)
      .catch((err) => setError(extractErrorMessages(err, 'Could not load punches waiting for approval.')))
      .finally(() => setLoaded(true))
  }, [])

  useEffect(() => { load() }, [load])

  const what = (p: HrGeoPunchApproval) => `${p.user_name || 'Employee'}'s ${p.direction === 'out' ? 'check-out' : 'check-in'} at ${p.time} on ${dmy(p.date)}`

  const decide = async (value: string) => {
    if (!dialog) return
    const { kind, p } = dialog
    if (kind === 'reject' && !value.trim()) {
      setError([`Give a reason for rejecting ${what(p)} so the employee knows why it does not count.`])
      setDialog(null)
      return
    }
    setDialog(null)
    setError([])
    try {
      if (kind === 'approve') await hrApi.approveGeoPunch(p.id, value.trim())
      else await hrApi.rejectGeoPunch(p.id, value.trim())
      setNotice(`${what(p)} ${kind === 'approve' ? 'approved — it now counts in attendance' : 'rejected'}.`)
      load()
    } catch (err) {
      setError(extractErrorMessages(err, `The punch could not be ${kind === 'approve' ? 'approved' : 'rejected'}.`))
    }
  }

  if (!loaded || (items.length === 0 && error.length === 0 && !notice)) return null

  return (
    <div style={{ marginBottom: 24 }} data-tour="hr-appr-geo-section">
      <h3 style={{ fontSize: 15, fontWeight: 700, color: TEXT.heading, margin: '0 0 10px' }}>
        Punches outside punch locations <span style={{ fontSize: 12, fontWeight: 700, color: '#F59E0B' }}>· {items.length} pending</span>
      </h3>
      {error.length > 0 && (
        <div style={{ padding: '10px 14px', marginBottom: 12, borderRadius: 10, background: 'rgba(220,38,38,0.08)', border: '1px solid rgba(220,38,38,0.2)', color: '#b91c1c', fontSize: 13 }}>
          {error.join(' ')}
        </div>
      )}
      {notice && (
        <div style={{ padding: '10px 14px', marginBottom: 12, borderRadius: 10, background: 'rgba(22,163,74,0.08)', border: '1px solid rgba(22,163,74,0.25)', color: '#166534', fontSize: 13 }}>
          {notice}
        </div>
      )}
      {items.length > 0 && (
        <div style={{ borderRadius: 18, background: GLASS.card, backdropFilter: GLASS.blur, WebkitBackdropFilter: GLASS.blur, border: `1px solid ${GLASS.border}`, boxShadow: SHADOWS.glass(), overflow: 'auto', maxHeight: 'calc(100vh - 320px)' }}>
          <table style={{ width: '100%', borderCollapse: 'collapse', minWidth: 880 }}>
            <thead>
              <tr>
                {['Employee', 'Punch', 'Where', 'Reason', ''].map((h, hi) => (
                  <th key={h} style={{ textAlign: 'left', padding: '10px 14px', fontSize: 11, fontWeight: 600, letterSpacing: '.03em', textTransform: 'uppercase', color: TEXT.muted, position: 'sticky', top: 0, background: '#fdf1e6', zIndex: 1 }}>{h}{hi === 0 && <RowCount count={items.length} />}</th>
                ))}
              </tr>
            </thead>
            <tbody>
              {items.map((p) => (
                <tr key={p.id}>
                  <td style={td}>
                    <div style={{ fontWeight: 600, color: TEXT.heading }}>{p.user_name}</div>
                    {p.employee_code && <div style={{ fontSize: 11.5, color: TEXT.muted }}>{p.employee_code}</div>}
                  </td>
                  <td style={td}>
                    <div style={{ fontWeight: 600 }}>{p.direction === 'out' ? 'Check-out' : 'Check-in'} · {p.time}</div>
                    <div style={{ fontSize: 11.5, color: TEXT.muted }}>{dmy(p.date)}</div>
                  </td>
                  <td style={td}>
                    <div>{p.location_name ? `${p.distance_m ?? '?'} m from ${p.location_name}` : 'No punch locations set up'}</div>
                    <div style={{ fontSize: 11.5, color: TEXT.muted }}>
                      {p.accuracy_m != null && `Phone accuracy ±${Math.round(p.accuracy_m)} m · `}
                      {p.map_url && <a href={p.map_url} target="_blank" rel="noopener noreferrer" style={{ color: '#FF6A2A', fontWeight: 600 }}>Open map</a>}
                    </div>
                  </td>
                  <td style={{ ...td, maxWidth: 260 }}>{p.reason || '—'}</td>
                  <td style={{ ...td, whiteSpace: 'nowrap' }}>
                    {p.can_decide && (
                      <>
                        <button type="button" data-tour="hr-appr-geo-approve" style={actionBtn('#16A34A')} onClick={() => { setNotice(''); setDialog({ kind: 'approve', p }) }}>Approve</button>
                        <button type="button" style={actionBtn('#DC2626')} onClick={() => { setNotice(''); setDialog({ kind: 'reject', p }) }}>Reject</button>
                      </>
                    )}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}

      <PromptDialog
        open={!!dialog}
        title={dialog?.kind === 'approve' ? 'Approve this punch?' : 'Reject this punch?'}
        message={dialog ? `${what(dialog.p)}.${dialog.kind === 'approve' ? ' It will count in their attendance.' : ' It will not count. A reason is required.'}` : ''}
        placeholder={dialog?.kind === 'approve' ? 'Optional remarks…' : 'Reason for rejecting (required)…'}
        confirmLabel={dialog?.kind === 'approve' ? 'Approve' : 'Reject'}
        danger={dialog?.kind === 'reject'}
        onConfirm={decide}
        onCancel={() => setDialog(null)}
      />
    </div>
  )
}
