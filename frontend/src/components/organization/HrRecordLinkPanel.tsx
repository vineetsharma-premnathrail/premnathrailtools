'use client'

import { useEffect, useState } from 'react'
import { hrApi, HrLinkableRecord } from '@/lib/api'
import { User } from '@/types'
import { TEXT } from '@/lib/theme'
import { secondaryBtnStyle, DetailGroup, DetailRow } from '@/components/shared/ui'
import { FormSheet, SheetSection, SheetIcon, SHEET, sheetBtn, sheetLabel, sheetHint } from '@/components/shared/FormSheet'
import Select from '@/components/shared/Select'
import { extractErrorMessages } from '@/lib/validation'

const label = (r: HrLinkableRecord) => `${r.full_name || 'Unnamed record'}${r.employee_code ? ` · ID ${r.employee_code}` : ''}`

/** Organization › Users › user › User Details: the HR employee record this
 *  account belongs to. Only a portal admin links one (owner, 2026-12-05);
 *  linking gives no role. From then on the record's machine punches, leave
 *  and My HR belong to this account. */
export default function HrRecordLinkPanel({ user }: { user: User }) {
  const [linked, setLinked] = useState<HrLinkableRecord | null | undefined>(undefined)
  const [loadError, setLoadError] = useState('')
  const [open, setOpen] = useState(false)
  const [loaded, setLoaded] = useState(false)
  const [options, setOptions] = useState<HrLinkableRecord[]>([])
  const [picked, setPicked] = useState<HrLinkableRecord | null>(null)
  const [saving, setSaving] = useState(false)
  const [error, setError] = useState<string[]>([])

  useEffect(() => {
    let cancelled = false
    hrApi.hrRecordOfAccount(user.id)
      .then((r) => { if (!cancelled) setLinked(r) })
      .catch((err) => { if (!cancelled) setLoadError(extractErrorMessages(err, 'Could not load the linked HR record.').join(' ')) })
    return () => { cancelled = true }
  }, [user.id])

  // All HR records without an account, loaded when the popup opens; the dropdown searches them.
  useEffect(() => {
    if (!open) return
    let cancelled = false
    hrApi.linkableHrRecords()
      .then((rows) => { if (!cancelled) { setOptions(rows); setLoaded(true) } })
      .catch((err) => { if (!cancelled) setError(extractErrorMessages(err, 'Could not load HR records.')) })
    return () => { cancelled = true }
  }, [open])

  const openPicker = () => { setPicked(null); setError([]); setOptions([]); setLoaded(false); setOpen(true) }

  const save = async () => {
    if (!picked) { setError(['Pick the HR employee record that belongs to this person.']); return }
    setSaving(true); setError([])
    try {
      await hrApi.linkHrRecord(picked.id, user.id)
      setLinked(picked)
      setOpen(false)
    } catch (err) {
      setError(extractErrorMessages(err, 'The HR record could not be linked.'))
    } finally {
      setSaving(false)
    }
  }

  return (
    <DetailGroup title="HR employee record" last>
      <DetailRow label="Linked record">
        {linked === undefined
          ? (loadError ? <span style={{ color: '#b91c1c' }}>{loadError}</span> : 'Loading…')
          : linked
            ? label(linked)
            : <span style={{ display: 'inline-flex', alignItems: 'center', gap: 10, flexWrap: 'wrap' }}>
                <span style={{ color: TEXT.muted }}>Not linked — this account has no attendance, leave or My HR yet.</span>
                <button type="button" style={secondaryBtnStyle} onClick={openPicker} disabled={!user.is_active}
                  title={user.is_active ? undefined : 'Activate the user first'}>Link HR employee</button>
              </span>}
      </DetailRow>

      {open && (
        <FormSheet icon="link" title="Link HR employee" subtitle={`${user.name} · ${user.email}`} width={560}
          onClose={() => setOpen(false)} busy={saving} onSubmit={save}
          footer={<>
            <button type="button" style={sheetBtn('secondary', SHEET.INK, saving)} disabled={saving} onClick={() => setOpen(false)}>Cancel</button>
            <button type="submit" style={sheetBtn('primary', SHEET.BLUE, saving)} disabled={saving}>
              <SheetIcon name="link" size={16} />{saving ? 'Linking…' : 'Link'}
            </button>
          </>}>
          <SheetSection icon="idcard" title="HR record">
            {error.length > 0 && (
              <div role="alert" style={{ padding: '10px 14px', marginBottom: 12, borderRadius: 10, background: 'rgba(220,38,38,0.08)', border: '1px solid rgba(220,38,38,0.2)', color: '#b91c1c', fontSize: 13 }}>
                {error.join(' ')}
              </div>
            )}
            <label htmlFor="hr-link-record" style={sheetLabel}>Employee record</label>
            <Select id="hr-link-record" searchable value={picked ? String(picked.id) : ''} placeholder="Pick the person's HR record…"
              onValueChange={(v) => setPicked(options.find((r) => String(r.id) === v) || null)}>
              <option value="">Pick the person&apos;s HR record…</option>
              {options.map((r) => (
                <option key={r.id} value={String(r.id)}>
                  {label(r)}{r.work_email ? ` · ${r.work_email}` : ''}{r.work_email && r.work_email.toLowerCase() === user.email.toLowerCase() ? ' (same email)' : ''}
                </option>
              ))}
            </Select>
            {loaded && options.length === 0 && (
              <p style={sheetHint}>Every HR record already has a portal account. HR adds a new record in HR › Employees › Add Employee.</p>
            )}
            <p style={sheetHint}>After linking, machine punches with this record&apos;s Employee ID, leave and My HR belong to {user.name}. Linking gives no role; roles stay under Roles &amp; Permissions.</p>
          </SheetSection>
        </FormSheet>
      )}
    </DetailGroup>
  )
}
