'use client'

import { useCallback, useEffect, useState } from 'react'
import { approvalsApi } from '@/lib/api'
import { ApprovalEntityStatus, ApprovalRequestInfo } from '@/types'
import ApprovalStages from '@/components/shared/ApprovalStages'
import { BORDER, TEXT } from '@/lib/theme'
import { Section, dangerBtnStyle, inputStyle, primaryBtnStyle, secondaryBtnStyle, pillStyle } from '@/components/shared/ui'
import ConfirmDialog from '@/components/erp/ConfirmDialog'
import ReassignApproverForm from '@/components/shared/ReassignApproverForm'
import { useAuth } from '@/hooks/useAuth'
import { extractErrorMessages } from '@/lib/validation'

const REQ_LABEL: Record<string, string> = { pending: 'Waiting for approval', approved: 'Approved', rejected: 'Rejected', returned: 'Returned for changes', cancelled: 'Cancelled' }
const REQ_HEX: Record<string, string> = { pending: '#F59E0B', approved: '#16A34A', rejected: '#DC2626', returned: '#7c3aed', cancelled: '#78716c' }

function fmt(d?: string | null) {
  if (!d) return ''
  const x = new Date(d)
  return `${x.toLocaleDateString('en-GB')} ${x.toLocaleTimeString('en-GB', { hour: '2-digit', minute: '2-digit' })}`
}

function Pill({ text, hex }: { text: string; hex: string }) {
  return <span style={pillStyle(hex)}>{text}</span>
}

function StageList({ req }: { req: ApprovalRequestInfo }) {
  return <ApprovalStages steps={req.steps} currentSequence={req.status === 'pending' ? req.current_sequence : null} />
}

/**
 * Approval status + actions for one record, from the central approval engine.
 * Drop it on any record page: <ApprovalPanel entityType="p2p_request" entityId={id} onChanged={reload} />
 * `onChanged` fires after a decision/cancel so the page can reload its own status.
 */
export default function ApprovalPanel({ entityType, entityId, onChanged, title = 'Approval', forbiddenNote }: {
  entityType: string
  entityId: number
  onChanged?: (req: ApprovalRequestInfo) => void
  title?: string
  /** Shown in grey instead of the red error when the viewer may not see this record's approval details (403). */
  forbiddenNote?: string
}) {
  const [data, setData] = useState<ApprovalEntityStatus | null>(null)
  const [comment, setComment] = useState('')
  const [error, setError] = useState<string | string[]>('')
  const [forbidden, setForbidden] = useState(false)
  const [busy, setBusy] = useState(false)
  const [confirmCancel, setConfirmCancel] = useState(false)
  const [showHistory, setShowHistory] = useState(false)
  const [showReassign, setShowReassign] = useState(false)
  const { user } = useAuth()

  const load = useCallback(() => {
    approvalsApi.entity(entityType, entityId).then(setData).catch((e) => {
      if (forbiddenNote && e?.response?.status === 403) setForbidden(true)
      else setError(extractErrorMessages(e, 'Failed to load the approval status.'))
    })
  }, [entityType, entityId, forbiddenNote])
  useEffect(() => { load() }, [load])

  if (forbidden) return <Section title={title} style={{ marginBottom: 16 }}><div style={{ color: TEXT.muted, fontSize: 13 }}>{forbiddenNote}</div></Section>

  if (!data || (!data.current && data.history.length === 0)) return error ? <Section title={title}><div style={{ color: '#b91c1c', fontSize: 13 }}>{Array.isArray(error) ? error.join(' ') : error}</div></Section> : null
  const req = data.current

  const act = async (fn: () => Promise<ApprovalRequestInfo>) => {
    setError('')
    setBusy(true)
    try {
      const out = await fn()
      setComment('')
      load()
      onChanged?.(out)
    } catch (err) {
      setError(extractErrorMessages(err, 'The approval action failed.'))
    } finally {
      setBusy(false)
    }
  }
  // Only named approvers / delegates decide; an admin may only reassign (2026-11-04).
  const canAct = !!req && req.status === 'pending' && req.can_decide

  return (
    <Section title={title} style={{ marginBottom: 16 }}>
      {req && (
        <>
          <div style={{ display: 'flex', gap: 10, alignItems: 'center', flexWrap: 'wrap', marginBottom: 12 }}>
            <Pill text={REQ_LABEL[req.status] || req.status} hex={REQ_HEX[req.status] || '#78716c'} />
            <span style={{ fontSize: 12.5, color: TEXT.muted }}>
              Submitted by {req.requester_name || '—'} on {fmt(req.submitted_at)}{req.revision > 1 ? ` · submission #${req.revision}` : ''}
            </span>
          </div>
          <StageList req={req} />
        </>
      )}

      {error && (
        <div style={{ padding: '10px 14px', margin: '12px 0 0', borderRadius: 10, background: 'rgba(220,38,38,0.08)', border: '1px solid rgba(220,38,38,0.2)', color: '#b91c1c', fontSize: 13 }}>
          {Array.isArray(error) ? error.join(' ') : error}
        </div>
      )}

      {req && canAct && (
        <div style={{ marginTop: 14, display: 'flex', flexDirection: 'column', gap: 10 }}>
          {req.acting_for && <div style={{ fontSize: 12.5, color: TEXT.muted }}>You are deciding on behalf of {req.acting_for}.</div>}
          <textarea style={{ ...inputStyle, minHeight: 60, resize: 'vertical' }} value={comment} onChange={(e) => setComment(e.target.value)}
            placeholder="Comment (required to reject or return)" />
          <div style={{ display: 'flex', gap: 8, flexWrap: 'wrap' }}>
            <button type="button" style={primaryBtnStyle} disabled={busy} onClick={() => act(() => approvalsApi.decide(req.id, 'approve', comment))}>Approve</button>
            <button type="button" style={secondaryBtnStyle} disabled={busy} onClick={() => act(() => approvalsApi.decide(req.id, 'return', comment))}>Return for changes</button>
            <button type="button" style={dangerBtnStyle} disabled={busy} onClick={() => act(() => approvalsApi.decide(req.id, 'reject', comment))}>Reject</button>
          </div>
        </div>
      )}

      {req && req.status === 'pending' && (req.can_cancel || req.can_reassign) && (
        <div style={{ marginTop: 12, display: 'flex', gap: 8, flexWrap: 'wrap', alignItems: 'center' }}>
          {req.can_reassign && (
            <button type="button" style={secondaryBtnStyle} disabled={busy} onClick={() => setShowReassign(true)}
              title="Approver away or left? Hand this step to someone else — an admin never decides it">Reassign approver</button>
          )}
          {req.can_cancel && <button type="button" style={secondaryBtnStyle} disabled={busy} onClick={() => setConfirmCancel(true)}>Withdraw approval request</button>}
        </div>
      )}
      {showReassign && req && (
        <ReassignApproverForm req={req} currentUserId={user?.id}
          onClose={() => setShowReassign(false)}
          onDone={(out) => { setShowReassign(false); load(); onChanged?.(out) }} />
      )}

      {data.history.length > 0 && (
        <div style={{ marginTop: 14 }}>
          <span style={{ fontSize: 12.5, fontWeight: 600, color: '#FF6A2A', cursor: 'pointer' }} onClick={() => setShowHistory((v) => !v)}>
            {showHistory ? 'Hide' : 'Show'} earlier submissions ({data.history.length})
          </span>
          {showHistory && data.history.map((h) => (
            <div key={h.id} style={{ marginTop: 10, paddingTop: 10, borderTop: `1px solid ${BORDER.light}` }}>
              <div style={{ display: 'flex', gap: 8, alignItems: 'center', marginBottom: 6 }}>
                <Pill text={REQ_LABEL[h.status] || h.status} hex={REQ_HEX[h.status] || '#78716c'} />
                <span style={{ fontSize: 12, color: TEXT.muted }}>Submission #{h.revision} · {fmt(h.submitted_at)}</span>
              </div>
              <StageList req={h} />
            </div>
          ))}
        </div>
      )}

      <ConfirmDialog
        open={confirmCancel}
        title="Withdraw approval request?"
        message="The approvers will no longer see it. You can submit it again later."
        confirmLabel="Withdraw"
        onConfirm={() => { setConfirmCancel(false); if (req) act(() => approvalsApi.cancel(req.id)) }}
        onCancel={() => setConfirmCancel(false)}
      />
    </Section>
  )
}
