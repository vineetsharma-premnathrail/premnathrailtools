'use client'

// "Project Head" on a requisition / its PO (2026-12-01): shows who it is and lets the requester or
// a buyer add / change it after the PR was raised — e.g. a PO returned with "get it approved by the
// project manager". The PO approval's "Project head" stage goes to this person the next time the PO
// is sent for approval. Only Project, Service and Store requirement requisitions have one.

import { useEffect, useState } from 'react'
import { p2pApi, usersApi } from '@/lib/api'
import SearchableSelect from '@/components/erp/SearchableSelect'
import { FormSheet, SheetSection, SheetIcon, SheetError, Req, SHEET, sheetBtn, sheetLabel, sheetHint } from '@/components/shared/FormSheet'
import { extractErrorMessages } from '@/lib/validation'
import { p2pRecordActionsApi } from '@/lib/p2pRecordActionsApi'
import ConfirmDialog from '@/components/erp/ConfirmDialog'
import MessageDialog from '@/components/erp/MessageDialog'

export const PROJECT_HEAD_PURPOSES = ['customer_order', 'machine_project', 'stock']

type Person = { id: number; name: string; designation?: string | null; department?: string | null; is_project_head?: boolean }

export default function ProjectHeadPicker({ pr, canChange, onChanged, tour, hideLabel }: {
  pr: { id: number; p2p_number?: string | null; purpose?: string | null; project_head_id?: number | null; project_head_name?: string | null }
  /** Requester, or Edit on Purchase Orders — the server checks again. */
  canChange: boolean
  onChanged: () => void
  tour?: string
  /** Inside a label–value row that already says "Project Head". */
  hideLabel?: boolean
}) {
  const [open, setOpen] = useState(false)
  const [people, setPeople] = useState<Person[] | null>(null)
  const [pick, setPick] = useState('')
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState<string | string[]>('')
  // Remove the Project Head (2026-12-10) - refused by the server once they approved the requisition.
  const [confirmClear, setConfirmClear] = useState(false)
  const [clearError, setClearError] = useState<string | string[]>('')

  useEffect(() => {
    if (!open || people) return
    usersApi.directory()
      // Every active user; those marked Project head first (same list as the PR form).
      .then((all: Person[]) => setPeople([...all.filter((u) => u.is_project_head), ...all.filter((u) => !u.is_project_head)]))
      .catch((err) => setError(extractErrorMessages(err, 'The Project Heads could not be loaded. Close and try again.')))
  }, [open, people])

  if (!PROJECT_HEAD_PURPOSES.includes(pr.purpose || '')) return null

  const save = async () => {
    if (!pick) { setError('Pick the Project Head — the person who approves this purchase for the project.'); return }
    setBusy(true)
    setError('')
    try {
      await p2pApi.setProjectHead(pr.id, Number(pick))
      setOpen(false)
      onChanged()
    } catch (err) {
      setError(extractErrorMessages(err, 'The Project Head could not be saved.'))
    } finally {
      setBusy(false)
    }
  }

  return (
    <div data-tour={tour} style={{ minWidth: 0 }}>
      {!hideLabel && <span style={sheetLabel}>Project Head</span>}
      <div style={{ display: 'flex', alignItems: 'center', gap: 10, flexWrap: 'wrap', padding: '4px 0' }}>
        <span style={{ fontSize: 14, color: pr.project_head_name ? SHEET.INK : SHEET.MUTED }}>{pr.project_head_name || 'Not picked'}</span>
        {canChange && (
          <button type="button" onClick={() => { setPick(pr.project_head_id ? String(pr.project_head_id) : ''); setError(''); setOpen(true) }}
            style={{ ...sheetBtn('secondary', SHEET.INK), height: 28, padding: '0 10px', fontSize: 12 }}>
            <SheetIcon name={pr.project_head_name ? 'edit' : 'plus'} size={13} />{pr.project_head_name ? 'Change' : 'Add Project Head'}
          </button>
        )}
        {canChange && pr.project_head_id && (
          <button type="button" onClick={() => setConfirmClear(true)}
            style={{ ...sheetBtn('secondary', '#b91c1c'), height: 28, padding: '0 10px', fontSize: 12 }}>Remove</button>
        )}
      </div>
      <ConfirmDialog open={confirmClear} title="Remove the Project Head?" confirmLabel="Remove"
        message={`${pr.project_head_name || 'The Project Head'} is taken off ${pr.p2p_number || 'this requisition'}; the PO approval's Project head stage is skipped from now on. Not possible once they approved the requisition.`}
        onConfirm={async () => {
          setConfirmClear(false)
          try { await p2pRecordActionsApi.clearProjectHead(pr.id); onChanged() } catch (err) {
            setClearError(extractErrorMessages(err, 'The Project Head could not be removed.'))
          }
        }} onCancel={() => setConfirmClear(false)} />
      <MessageDialog open={!!clearError} variant="error" title="Project Head not removed" message={clearError} onClose={() => setClearError('')} />
      {open && (
        <FormSheet width={560} icon="user" title={pr.project_head_name ? 'Change Project Head' : 'Add Project Head'}
          subtitle={`${pr.p2p_number || 'This requisition'} — the PO's "Project head" approval goes to this person the next time it is sent for approval.`}
          onClose={() => setOpen(false)} busy={busy} onSubmit={save}
          footer={<>
            <button type="button" onClick={() => setOpen(false)} disabled={busy} style={sheetBtn('secondary', SHEET.INK, busy)}>Cancel</button>
            <button type="submit" disabled={busy} style={sheetBtn('primary', SHEET.BLUE, busy)}><SheetIcon name="check" size={16} />{busy ? 'Saving…' : 'Save'}</button>
          </>}>
          <div style={{ padding: '20px 24px' }}>
            <SheetError error={error} />
            <SheetSection icon="user" title="Project Head">
              <label style={sheetLabel}>Project Head <Req /></label>
              <SearchableSelect value={pick} onChange={setPick} ariaLabel="Project Head"
                placeholder={!people ? 'Loading people…' : 'Search Project Head…'}
                options={(people || []).map((u) => ({ value: String(u.id), label: u.name, description: [u.designation, u.department].filter(Boolean).join(' · ') || undefined }))} />
              <p style={sheetHint}>Not you or the requester. A PO waiting for approval keeps its approvers — add the head while the PO is a draft (returned for changes), then send it for approval again.</p>
            </SheetSection>
          </div>
        </FormSheet>
      )}
    </div>
  )
}
