'use client'

// "Copy people" on an RFQ (2026-11-26): people of any department who are told about the RFQ for their
// information (bell + email + Teams when it is sent) and may open it read-only. They never approve.
// Same picker as the requisition's Notify field: shared SearchableSelect + removable chips, at most 25.
// NotifyPeopleField is the field (new RFQ form); NotifyPeopleSheet is the popup the RFQ owner uses to change it later.

import { useEffect, useState } from 'react'
import { rfqApi, usersApi } from '@/lib/api'
import { DirectoryUser, RFQ, RFQNotifyPerson } from '@/types'
import SearchableSelect from '@/components/erp/SearchableSelect'
import { FormSheet, SheetIcon, SheetError, SHEET, sheetBtn, sheetLabel, sheetHint } from '@/components/shared/FormSheet'
import { extractErrorMessages } from '@/lib/validation'

export const MAX_NOTIFY_PEOPLE = 25

/** The signed-in directory (sorted by department, then name). null = loading. */
function useDirectory(): { people: DirectoryUser[] | null; error: string } {
  const [people, setPeople] = useState<DirectoryUser[] | null>(null)
  const [error, setError] = useState('')
  useEffect(() => {
    let alive = true
    usersApi.directory()
      .then((all) => { if (alive) setPeople([...all].sort((a, b) => (a.department || '').localeCompare(b.department || '') || a.name.localeCompare(b.name))) })
      .catch((err) => { if (alive) setError(extractErrorMessages(err, 'The list of people could not be loaded.').join(' ')) })
    return () => { alive = false }
  }, [])
  return { people, error }
}

export default function NotifyPeopleField({ value, onChange, excludeIds = [], known = [], disabled = false, hint, tour }: {
  value: number[]
  onChange: (ids: number[]) => void
  /** People who cannot be picked (the buyer / the signed-in user). */
  excludeIds?: number[]
  /** Names already known for the picked ids (RFQ's notify_people) so chips show a name before the directory loads. */
  known?: RFQNotifyPerson[]
  disabled?: boolean
  hint?: React.ReactNode
  tour?: string
}) {
  const { people, error } = useDirectory()
  const full = value.length >= MAX_NOTIFY_PEOPLE
  return (
    <div data-tour={tour}>
      <SearchableSelect
        value=""
        ariaLabel="Add a person to copy"
        onChange={(v) => { const id = Number(v); if (id && !value.includes(id)) onChange([...value, id]) }}
        disabled={disabled || !!error || people === null || full}
        options={(people || []).filter((u) => !excludeIds.includes(u.id) && !value.includes(u.id))
          .map((u) => ({ value: String(u.id), label: u.name, description: [u.designation, u.department].filter(Boolean).join(' · ') || undefined, group: u.department || 'No department' }))}
        placeholder={error ? 'People could not be loaded' : people === null ? 'Loading people…' : full ? `At most ${MAX_NOTIFY_PEOPLE} people` : 'Search a person of any department…'}
      />
      {error && <p role="alert" style={{ ...sheetHint, color: '#B91C1C' }}>{error} Reload the page to try again.</p>}
      {value.length > 0 && (
        <div style={{ display: 'flex', flexWrap: 'wrap', gap: 6, marginTop: 8 }}>
          {value.map((id) => {
            const u = people?.find((x) => x.id === id)
            const k = known.find((p) => p.user_id === id)
            const name = u?.name || k?.name || `User ${id}`
            const dept = u?.department
            return (
              // ui-audit-ignore-next-line custom-pill — picked-person chip (name + remove ×), not a status badge
              <span key={id} style={{ display: 'inline-flex', alignItems: 'center', gap: 6, fontSize: 12, padding: '4px 10px', borderRadius: 999, background: '#f1f5f9', color: SHEET.BODY, maxWidth: '100%' }}>
                <span style={{ overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap' }}>{name}{dept ? <span style={{ color: SHEET.MUTED }}> · {dept}</span> : null}</span>
                <button type="button" aria-label={`Don't copy ${name}`} disabled={disabled} onClick={() => onChange(value.filter((x) => x !== id))}
                  style={{ border: 'none', background: 'none', cursor: disabled ? 'not-allowed' : 'pointer', padding: 0, color: SHEET.MUTED, display: 'inline-flex' }}><SheetIcon name="x" size={12} /></button>
              </span>
            )
          })}
        </div>
      )}
      {hint !== null && <p style={sheetHint}>{hint ?? "They get a notification and an email that this RFQ was sent — for their information only, they don't approve anything. People who can open R.F.Q can also open it to read. Vendors never see who is copied."}</p>}
    </div>
  )
}

/** Popup for the RFQ's buyer: change who is copied, on a draft or a sent RFQ. People added to a sent RFQ are told at once. */
export function NotifyPeopleSheet({ rfq, onClose, onSaved }: {
  rfq: RFQ
  onClose: () => void
  onSaved: (rfq: RFQ) => void
}) {
  const [ids, setIds] = useState<number[]>((rfq.notify_people || []).map((p) => p.user_id))
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState<string | string[]>('')
  const close = () => { if (!busy) onClose() }

  const save = async () => {
    setBusy(true); setError('')
    try {
      onSaved(await rfqApi.setNotifyPeople(rfq.id, ids))
    } catch (err) {
      setError(extractErrorMessages(err, 'Could not change who is copied on this RFQ. Check the list and save again.'))
      setBusy(false)
    }
  }

  return (
    <FormSheet width={560} icon="users" title={`People copied — ${rfq.rfq_number}`}
      subtitle={rfq.status === 'locked' ? 'Anyone you add is told about this RFQ at once.' : 'They are told when the RFQ is sent.'}
      onClose={close} busy={busy}
      footer={<>
        <button type="button" onClick={close} disabled={busy} style={sheetBtn('secondary', SHEET.INK, busy)}>Cancel</button>
        <button type="button" data-tour="rfq-copy-save" onClick={save} disabled={busy} style={sheetBtn('primary', SHEET.BLUE, busy)}>
          <SheetIcon name="check" size={16} />{busy ? 'Saving…' : 'Save'}
        </button>
      </>}>
      <div style={{ padding: '20px 24px' }}>
        <SheetError error={error} />
        <label style={sheetLabel}>Copy (for information)</label>
        <NotifyPeopleField value={ids} onChange={setIds} excludeIds={rfq.buyer_id ? [rfq.buyer_id] : []} known={rfq.notify_people || []} disabled={busy} />
      </div>
    </FormSheet>
  )
}
