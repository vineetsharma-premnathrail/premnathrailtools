'use client'

import Select from '@/components/shared/Select'
import { useState } from 'react'
import { ApprovalDelegationInfo, ApprovalTransactionType, DirectoryUser } from '@/types'
import { FormSheet, SheetSection, SheetIcon, Optional, Req, SHEET, sheetBtn, sheetInput, sheetLabel, sheetHint } from '@/components/shared/FormSheet'
import DateField from '@/components/erp/DateField'
import UserChipsPicker from '@/components/organization/UserChipsPicker'
import { useFormDraft } from '@/lib/formDraft'
import DraftBanner from '@/components/shared/DraftBanner'

// Local date — toISOString() is UTC and gives yesterday before 05:30 IST.
const today = () => { const d = new Date(); return `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, '0')}-${String(d.getDate()).padStart(2, '0')}` }

const scopeOf = (d?: ApprovalDelegationInfo) => (d?.workflow_key ? `w:${d.workflow_key}` : d?.module_key ? `m:${d.module_key}` : '')

/**
 * New / edit delegation popup: who approves for whom, when, and for which module /
 * document type. `onSubmit` resolves `true` when saved (the popup closes) or
 * an error message, shown inside the popup.
 *
 * Edit (`initial` given) follows the ERP rule of the backend: before the start date
 * everything may change; once it runs only the end date and the reason. In edit mode
 * `onSubmit` gets only the changed fields.
 */
export default function DelegationForm({ users, types, forOthers, onSubmit, onClose, initial }: {
  users: DirectoryUser[]
  types: ApprovalTransactionType[]
  forOthers: boolean
  onSubmit: (payload: Record<string, unknown>) => Promise<true | string>
  onClose: () => void
  initial?: ApprovalDelegationInfo
}) {
  const editing = !!initial
  const running = initial?.state === 'active'
  const [delegator, setDelegator] = useState<number[]>(initial ? [initial.delegator_id] : [])
  const [delegate, setDelegate] = useState<number[]>(initial ? [initial.delegate_id] : [])
  const [start, setStart] = useState(initial ? initial.start_date.slice(0, 10) : today())
  const [end, setEnd] = useState(initial ? initial.end_date.slice(0, 10) : today())
  const [scope, setScope] = useState(scopeOf(initial))
  const [reason, setReason] = useState(initial?.reason || '')
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')
  const draft = useFormDraft(
    editing ? null : `org-delegation-new-${forOthers ? 'others' : 'self'}`,
    { delegator, delegate, start, end, scope, reason },
    (d: { delegator?: number[]; delegate?: number[]; start?: string; end?: string; scope?: string; reason?: string }) => {
      setDelegator(d.delegator || []); setDelegate(d.delegate || [])
      if (d.start) setStart(d.start)
      if (d.end) setEnd(d.end)
      setScope(d.scope || ''); setReason(d.reason || '')
    },
  )
  const modules = Array.from(new Map(types.map((t) => [t.module_key, t.module_label])).entries())

  const submit = async () => {
    const [kind, key] = scope.split(':')
    if (initial) {
      const changes: Record<string, unknown> = {}
      if (!delegate[0]) { setError('Pick the delegate.'); return }
      if (delegate[0] !== initial.delegate_id) changes.delegate_id = delegate[0]
      if (start !== initial.start_date.slice(0, 10)) changes.start_date = start
      if (end !== initial.end_date.slice(0, 10)) changes.end_date = end
      if (scope !== scopeOf(initial)) {
        changes.module_key = kind === 'm' ? key : null
        changes.workflow_key = kind === 'w' ? scope.slice(2) : null
      }
      if (reason.trim() !== (initial.reason || '')) changes.reason = reason
      if (!Object.keys(changes).length) { onClose(); return }
      setBusy(true); setError('')
      const out = await onSubmit(changes)
      setBusy(false)
      if (out === true) onClose()
      else setError(out)
      return
    }
    setBusy(true); setError('')
    const out = await onSubmit({
      delegator_id: forOthers ? delegator[0] : undefined, delegate_id: delegate[0], start_date: start, end_date: end,
      module_key: kind === 'm' ? key : undefined, workflow_key: kind === 'w' ? scope.slice(2) : undefined, reason,
    })
    setBusy(false)
    if (out === true) { draft.clear(); onClose() }
    else setError(out)
  }

  return (
    <FormSheet width={580} icon="users" title={editing ? 'Edit delegation' : 'New delegation'} busy={busy} onClose={onClose}
      subtitle={editing ? `${initial?.delegator_name || 'Delegator'} → ${initial?.delegate_name || 'delegate'}` : forOthers ? 'Someone else decides a person’s approvals while they are away' : 'Someone else decides your approvals while you are away'}
      footer={<>
        <button type="button" onClick={onClose} disabled={busy} style={sheetBtn('secondary', SHEET.INK, busy)}>Cancel</button>
        <button type="button" onClick={submit} disabled={busy} style={sheetBtn('primary', SHEET.BLUE, busy)}><SheetIcon name="check" size={16} />{busy ? 'Saving…' : editing ? 'Save changes' : 'Add delegation'}</button>
      </>}>
      <div style={{ padding: '20px 24px' }}>
        <DraftBanner draft={draft} />
        {running && (
          <div role="status" style={{ padding: '10px 14px', marginBottom: 16, borderRadius: 10, background: '#eff6ff', border: '1px solid #bfdbfe', color: '#1e3a8a', fontSize: 12.5 }}>
            This delegation is running, so only the end date and the reason can change (approvals may already have been decided under it). To change the delegate, dates from the start, or scope, click End now and add a new delegation.
          </div>
        )}
        {error && (
          <div style={{ padding: '10px 14px', marginBottom: 16, borderRadius: 10, background: 'rgba(220,38,38,0.08)', border: '1px solid rgba(220,38,38,0.2)', color: '#b91c1c', fontSize: 13 }}>
            {error}
          </div>
        )}
        <SheetSection icon="user" title="Who">
          {forOthers && !editing && (
            <div style={{ marginBottom: 14 }}>
              <label style={sheetLabel}>Whose approvals <Req /></label>
              <UserChipsPicker users={users} value={delegator} onChange={setDelegator} max={1} placeholder="Person going away…" />
            </div>
          )}
          <label style={sheetLabel}>Approved by (delegate) <Req /></label>
          {running
            ? <p style={{ fontSize: 13.5, color: SHEET.INK, margin: 0 }}>{initial?.delegate_name || `User #${initial?.delegate_id}`}</p>
            : <UserChipsPicker users={users} value={delegate} onChange={setDelegate} max={1} placeholder="Stand-in…" />}
          <p style={sheetHint}>The delegate still needs the module&apos;s Approve permission where the workflow requires it.</p>
        </SheetSection>
        <SheetSection icon="calendar" title="When and for what">
          <div style={{ display: 'flex', gap: 12, flexWrap: 'wrap' }}>
            <div style={{ flex: '0 1 170px', minWidth: 150 }}><label style={sheetLabel}>From <Req /></label>{running ? <p style={{ fontSize: 13.5, color: SHEET.INK, margin: '8px 0 0' }}>{start.split('-').reverse().join('-')}</p> : <DateField value={start} onChange={setStart} />}</div>
            <div style={{ flex: '0 1 170px', minWidth: 150 }}><label style={sheetLabel}>To <Req /></label><DateField value={end} onChange={setEnd} /></div>
          </div>
          <label style={{ ...sheetLabel, marginTop: 14 }}>For <Optional /></label>
          <Select style={sheetInput} value={scope} onChange={(e) => setScope(e.target.value)} disabled={running}>
            <option value="">All approvals</option>
            {modules.map(([k, l]) => <option key={k} value={`m:${k}`}>{l} — all</option>)}
            {types.map((t) => <option key={t.key} value={`w:${t.key}`}>{t.module_label} — {t.label}</option>)}
          </Select>
          <label style={{ ...sheetLabel, marginTop: 14 }}>Reason <Optional /></label>
          <input style={sheetInput} value={reason} onChange={(e) => setReason(e.target.value)} placeholder="e.g. On leave" />
        </SheetSection>
      </div>
    </FormSheet>
  )
}
