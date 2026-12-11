'use client'

import { useCallback, useEffect, useState } from 'react'
import { approvalsApi } from '@/lib/api'
import { ApprovalEntityStatus, ApprovalRequestInfo } from '@/types'
import ApprovalStages from '@/components/shared/ApprovalStages'
import { BORDER, TEXT } from '@/lib/theme'
import { Section, dangerBtnStyle, inputStyle, primaryBtnStyle, secondaryBtnStyle, pillStyle } from '@/components/shared/ui'
import ConfirmDialog from '@/components/erp/ConfirmDialog'
import ReassignApproverForm from '@/components/shared/ReassignApproverForm'
import { FormSheet, SheetSection, SheetError, Req, SHEET, sheetBtn, sheetInput, sheetLabel, sheetHint } from '@/components/shared/FormSheet'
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

/** "Returned for changes" plus the reason the approver picked, when the request type asks for one. */
const statusText = (r: ApprovalRequestInfo) =>
  r.status === 'returned' && r.return_reason_label ? `Returned: ${r.return_reason_label}` : (REQ_LABEL[r.status] || r.status)

/**
 * Return popup for request types that ask for a reason (e.g. a purchase order: PO mistake / PR mistake). The reason decides who
 * fixes what, so one choice is required; the comment says what is wrong. Closes only via Cancel / X (2026-11-12).
 */
function ReturnReasonSheet({ req, comment, setComment, onDone, onClose }: {
  req: ApprovalRequestInfo
  comment: string
  setComment: (v: string) => void
  onDone: (out: ApprovalRequestInfo) => void
  onClose: () => void
}) {
  const reasons = req.return_reasons || []
  const [code, setCode] = useState('')
  // Where it goes after the fix (owner, 2026-12-03): back to me only (earlier approvals stand) or every approval again.
  const earlier = req.steps.some((s) => s.status === 'approved' && req.current_sequence != null && s.sequence < req.current_sequence)
  const [resubmitTo, setResubmitTo] = useState<'returner' | 'all'>('returner')
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState<string | string[]>('')

  const submit = async () => {
    if (reasons.length && !code) { setError('Choose a reason: it decides who fixes what.'); return }
    if (!comment.trim()) { setError('Write a comment saying what is wrong, so the person who fixes it knows what to change.'); return }
    setBusy(true); setError('')
    try {
      onDone(await approvalsApi.decide(req.id, 'return', comment, code || undefined, resubmitTo))
    } catch (err) {
      setError(extractErrorMessages(err, 'Could not return the request.'))
    } finally {
      setBusy(false)
    }
  }

  return (
    <FormSheet width={560} icon="undo" title="Return for changes" subtitle={req.reference || req.title} onClose={onClose} busy={busy} tour="approval-return-reason"
      footer={<>
        <button type="button" onClick={onClose} disabled={busy} style={sheetBtn('secondary', SHEET.INK, busy)}>Cancel</button>
        <button type="submit" disabled={busy} style={sheetBtn('primary', SHEET.BLUE, busy)}>{busy ? 'Returning…' : 'Return for changes'}</button>
      </>}
      onSubmit={submit}>
      <div style={{ padding: '20px 24px' }}>
        <SheetError error={error} />
        {reasons.length > 0 && <SheetSection icon="undo" title="Why is it being returned?">
          <div role="radiogroup" aria-label="Reason for returning" aria-required="true" style={{ display: 'flex', flexDirection: 'column', gap: 8 }}>
            {reasons.map((r) => {
              const on = code === r.key
              return (
                <label key={r.key} style={{ display: 'flex', gap: 10, alignItems: 'flex-start', padding: '10px 12px', borderRadius: 10, cursor: 'pointer',
                  border: `1px solid ${on ? SHEET.BLUE : SHEET.LINE}`, background: on ? 'rgba(37,99,235,0.06)' : '#fff' }}>
                  <input type="radio" name="return-reason" value={r.key} checked={on} onChange={() => { setCode(r.key); setError('') }} style={{ marginTop: 3, flex: 'none' }} />
                  <span style={{ minWidth: 0 }}>
                    <span style={{ display: 'block', fontSize: 13.5, fontWeight: 600, color: SHEET.INK }}>{r.label}</span>
                    {r.help && <span style={{ display: 'block', fontSize: 12.5, color: SHEET.MUTED, marginTop: 2, lineHeight: 1.45 }}>{r.help}</span>}
                  </span>
                </label>
              )
            })}
          </div>
        </SheetSection>}
        <SheetSection icon="chat" title="Comment">
          <label style={sheetLabel}>What is wrong <Req /></label>
          <textarea value={comment} onChange={(e) => setComment(e.target.value)} rows={4} aria-label="Comment" style={{ ...sheetInput, minHeight: 90, resize: 'vertical' }} />
          <p style={sheetHint}>Shown to the person who has to fix it.</p>
        </SheetSection>
        {earlier && (
          <SheetSection icon="send" title="After the fix, send it to">
            <div role="radiogroup" aria-label="After the fix, send it to" style={{ display: 'flex', flexDirection: 'column', gap: 8 }}>
              {([['returner', 'Back to me only', 'The approvals already given stay. After the change it comes straight to you.'],
                ['all', 'All approvers again', 'Every stage approves again from the start - use it when the change affects what they approved.']] as const).map(([k, label, help]) => {
                const on = resubmitTo === k
                return (
                  <label key={k} style={{ display: 'flex', gap: 10, alignItems: 'flex-start', padding: '10px 12px', borderRadius: 10, cursor: 'pointer',
                    border: `1px solid ${on ? SHEET.BLUE : SHEET.LINE}`, background: on ? 'rgba(37,99,235,0.06)' : '#fff' }}>
                    <input type="radio" name="resubmit-to" value={k} checked={on} onChange={() => setResubmitTo(k)} style={{ marginTop: 3, flex: 'none' }} />
                    <span style={{ minWidth: 0 }}>
                      <span style={{ display: 'block', fontSize: 13.5, fontWeight: 600, color: SHEET.INK }}>{label}</span>
                      <span style={{ display: 'block', fontSize: 12.5, color: SHEET.MUTED, marginTop: 2, lineHeight: 1.45 }}>{help}</span>
                    </span>
                  </label>
                )
              })}
            </div>
          </SheetSection>
        )}
      </div>
    </FormSheet>
  )
}

function StageList({ req }: { req: ApprovalRequestInfo }) {
  return <ApprovalStages steps={req.steps} currentSequence={req.status === 'pending' ? req.current_sequence : null} />
}

/**
 * Approval status + actions for one record, from the central approval engine.
 * Drop it on any record page: <ApprovalPanel entityType="p2p_request" entityId={id} onChanged={reload} />
 * `onChanged` fires after a decision/cancel so the page can reload its own status.
 */
export default function ApprovalPanel({ entityType, entityId, onChanged, title = 'Approval', forbiddenNote, forbiddenContent }: {
  entityType: string
  entityId: number
  onChanged?: (req: ApprovalRequestInfo) => void
  title?: string
  /** Shown in grey instead of the red error when the viewer may not see this record's approval details (403). */
  forbiddenNote?: string
  /** Shown under forbiddenNote on a 403: what this viewer may still see (e.g. the stages and who it waits for, no amounts). */
  forbiddenContent?: React.ReactNode
}) {
  const [data, setData] = useState<ApprovalEntityStatus | null>(null)
  const [comment, setComment] = useState('')
  const [error, setError] = useState<string | string[]>('')
  const [forbidden, setForbidden] = useState(false)
  const [busy, setBusy] = useState(false)
  const [confirmCancel, setConfirmCancel] = useState(false)
  const [confirmDecision, setConfirmDecision] = useState<'approve' | 'reject' | null>(null)
  const [showHistory, setShowHistory] = useState(false)
  const [showReassign, setShowReassign] = useState(false)
  const [showReturn, setShowReturn] = useState(false)
  const { user } = useAuth()

  const load = useCallback(() => {
    approvalsApi.entity(entityType, entityId).then(setData).catch((e) => {
      if (forbiddenNote && e?.response?.status === 403) setForbidden(true)
      else setError(extractErrorMessages(e, 'Failed to load the approval status.'))
    })
  }, [entityType, entityId, forbiddenNote])
  useEffect(() => { load() }, [load])

  if (forbidden) return <Section title={title} style={{ marginBottom: 16 }}>{forbiddenContent ?? <div style={{ color: TEXT.muted, fontSize: 13 }}>{forbiddenNote}</div>}</Section>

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
            <Pill text={statusText(req)} hex={REQ_HEX[req.status] || '#78716c'} />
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
            <button type="button" style={primaryBtnStyle} disabled={busy} onClick={() => setConfirmDecision('approve')}>Approve</button>
            <button type="button" style={secondaryBtnStyle} disabled={busy} onClick={() => setShowReturn(true)}>Return for changes</button>
            <button type="button" style={dangerBtnStyle} disabled={busy} onClick={() => setConfirmDecision('reject')}>Reject</button>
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
      {showReturn && req && (
        <ReturnReasonSheet req={req} comment={comment} setComment={setComment}
          onClose={() => setShowReturn(false)}
          onDone={(out) => { setShowReturn(false); setComment(''); load(); onChanged?.(out) }} />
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
                <Pill text={statusText(h)} hex={REQ_HEX[h.status] || '#78716c'} />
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
      <ConfirmDialog
        open={!!confirmDecision}
        danger={confirmDecision === 'reject'}
        title={confirmDecision === 'reject' ? 'Reject this request?' : 'Approve this request?'}
        message={req ? `${confirmDecision === 'reject' ? 'Reject' : 'Approve'} ${req.title}${req.acting_for ? ` on behalf of ${req.acting_for}` : ''}? A decision is final.` : ''}
        confirmLabel={confirmDecision === 'reject' ? 'Reject' : 'Approve'}
        onConfirm={() => { const d = confirmDecision; setConfirmDecision(null); if (req && d) act(() => approvalsApi.decide(req.id, d, comment)) }}
        onCancel={() => setConfirmDecision(null)}
      />
    </Section>
  )
}
