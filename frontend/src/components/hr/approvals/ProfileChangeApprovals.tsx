'use client'

import { useCallback, useEffect, useState } from 'react'
import { hrApi } from '@/lib/api'
import { HrProfileChange } from '@/types'
import { TEXT, GLASS, SHADOWS, BORDER } from '@/lib/theme'
import PromptDialog from '@/components/erp/PromptDialog'
import { smallSecondaryBtnStyle, RowCount } from '@/components/shared/ui'
import { extractErrorMessages } from '@/lib/validation'
import { formatDateTime } from '@/lib/format'

const td: React.CSSProperties = { padding: '10px 14px', fontSize: 13, color: TEXT.body, borderTop: `1px solid ${BORDER.light}`, verticalAlign: 'top' }
const actionBtn = (color: string): React.CSSProperties => ({
  ...smallSecondaryBtnStyle, fontWeight: 700, borderRadius: 9999, border: `1px solid ${color}55`,
  background: `${color}14`, color, marginRight: 6,
})

// Employees' own profile changes (owner, 2026-12-09): they can't edit their HR record, they ask; HR decides here.
// Approving writes the new values on the record; rejecting changes nothing.
export default function ProfileChangeApprovals() {
  const [items, setItems] = useState<HrProfileChange[]>([])
  const [loaded, setLoaded] = useState(false)
  const [error, setError] = useState<string[]>([])
  const [notice, setNotice] = useState('')
  const [dialog, setDialog] = useState<{ kind: 'approve' | 'reject'; c: HrProfileChange } | null>(null)

  const load = useCallback(() => {
    hrApi.listProfileChangesPendingForMe()
      .then(setItems)
      .catch((err) => setError(extractErrorMessages(err, 'Could not load profile change requests.')))
      .finally(() => setLoaded(true))
  }, [])

  useEffect(() => { load() }, [load])

  const decide = async (value: string) => {
    if (!dialog) return
    const { kind, c } = dialog
    if (kind === 'reject' && !value.trim()) {
      setError([`Give a reason for rejecting ${c.employee_name || 'the employee'}'s change, so they know what to correct.`])
      setDialog(null)
      return
    }
    setDialog(null)
    setError([])
    try {
      if (kind === 'approve') await hrApi.approveProfileChange(c.id, value.trim())
      else await hrApi.rejectProfileChange(c.id, value.trim())
      setNotice(`${c.employee_name || 'The employee'}'s profile change ${kind === 'approve' ? 'approved — the record is updated' : 'rejected — nothing changed'}.`)
      load()
    } catch (err) {
      setError(extractErrorMessages(err, `The request could not be ${kind === 'approve' ? 'approved' : 'rejected'}.`))
    }
  }

  if (!loaded || (items.length === 0 && error.length === 0 && !notice)) return null

  return (
    <div style={{ marginBottom: 24 }} data-tour="hr-appr-profile-section">
      <h3 style={{ fontSize: 15, fontWeight: 700, color: TEXT.heading, margin: '0 0 10px' }}>
        Profile changes <span style={{ fontSize: 12, fontWeight: 700, color: '#F59E0B' }}>· {items.length} pending</span>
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
                {['Employee', 'Change (now → asked)', 'Reason', ''].map((h, hi) => (
                  <th key={h} style={{ textAlign: 'left', padding: '10px 14px', fontSize: 11, fontWeight: 600, letterSpacing: '.03em', textTransform: 'uppercase', color: TEXT.muted, position: 'sticky', top: 0, background: '#fdf1e6', zIndex: 1 }}>{h}{hi === 0 && <RowCount count={items.length} />}</th>
                ))}
              </tr>
            </thead>
            <tbody>
              {items.map((c) => (
                <tr key={c.id}>
                  <td style={td}>
                    <div style={{ fontWeight: 600, color: TEXT.heading }}>{c.employee_name}</div>
                    <div style={{ fontSize: 11.5, color: TEXT.muted }}>{[c.employee_code, formatDateTime(c.created_at)].filter(Boolean).join(' · ')}</div>
                  </td>
                  <td style={td}>
                    {c.changes.map((x) => (
                      <div key={x.field} style={{ marginBottom: 4 }}>
                        <span style={{ fontWeight: 600 }}>{x.label}:</span>{' '}
                        <span style={{ color: TEXT.muted, textDecoration: 'line-through' }}>{x.old || '—'}</span>{' → '}
                        <span style={{ fontWeight: 600, color: TEXT.heading }}>{x.new || '—'}</span>
                      </div>
                    ))}
                  </td>
                  <td style={{ ...td, maxWidth: 260 }}>{c.reason || '—'}</td>
                  <td style={{ ...td, whiteSpace: 'nowrap' }}>
                    {c.can_decide && (
                      <>
                        <button type="button" data-tour="hr-appr-profile-approve" style={actionBtn('#16A34A')} onClick={() => { setNotice(''); setDialog({ kind: 'approve', c }) }}>Approve</button>
                        <button type="button" style={actionBtn('#DC2626')} onClick={() => { setNotice(''); setDialog({ kind: 'reject', c }) }}>Reject</button>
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
        title={dialog?.kind === 'approve' ? 'Approve this profile change?' : 'Reject this profile change?'}
        message={dialog ? `${dialog.c.employee_name || 'The employee'}: ${dialog.c.changes.map((x) => x.label).join(', ')}.${dialog.kind === 'approve' ? ' The new values are written on the HR record.' : ' Nothing changes. A reason is required.'}` : ''}
        placeholder={dialog?.kind === 'approve' ? 'Optional remarks…' : 'Reason for rejecting (required)…'}
        confirmLabel={dialog?.kind === 'approve' ? 'Approve' : 'Reject'}
        danger={dialog?.kind === 'reject'}
        onConfirm={decide}
        onCancel={() => setDialog(null)}
      />
    </div>
  )
}
