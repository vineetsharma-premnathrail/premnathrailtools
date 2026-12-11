'use client'

import { useEffect, useState } from 'react'
import { hrApi, HrLinkableRecord } from '@/lib/api'
import { User } from '@/types'
import { TEXT } from '@/lib/theme'
import { secondaryBtnStyle, DetailGroup, DetailRow } from '@/components/shared/ui'
import { FormSheet, SheetSection, SheetIcon, SHEET, sheetBtn, sheetLabel, sheetHint } from '@/components/shared/FormSheet'
import Select from '@/components/shared/Select'
import { extractErrorMessages } from '@/lib/validation'
import ReasonSheet from '@/components/shared/ReasonSheet'
import { orgRecordActionsApi } from '@/lib/orgRecordActionsApi'

const label = (r: HrLinkableRecord) => `${r.full_name || 'Unnamed record'}${r.employee_code ? ` · ID ${r.employee_code}` : ''}`

const nameWords = (s: string | null | undefined) => (s || '').toLowerCase().replace(/[^a-z0-9 ]/g, ' ').split(/\s+/).filter(Boolean)

/** How well an HR record matches the account (owner, 2026-12-11): same email, then same name,
 *  then same first name — those are listed first so the admin picks the right person. */
function matchOf(r: HrLinkableRecord, user: User): { rank: number; tag: string } {
  if (r.work_email && r.work_email.toLowerCase() === user.email.toLowerCase()) return { rank: 0, tag: 'same email' }
  const a = nameWords(r.full_name)
  const b = nameWords(user.name)
  if (a.length && b.length && a.join(' ') === b.join(' ')) return { rank: 1, tag: 'same name' }
  if (a.length && b.length && a[0] === b[0]) return { rank: 2, tag: 'similar name' }
  return { rank: 3, tag: '' }
}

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
  const [unlinking, setUnlinking] = useState(false)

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
            ? <span style={{ display: 'inline-flex', alignItems: 'center', gap: 10, flexWrap: 'wrap' }}>
                {label(linked)}
                <button type="button" style={{ ...secondaryBtnStyle, color: '#b91c1c' }} onClick={() => setUnlinking(true)}
                  title="Admin only: detach this account from the HR record (a link made by mistake)">Unlink (admin)</button>
              </span>
            : <span style={{ display: 'inline-flex', alignItems: 'center', gap: 10, flexWrap: 'wrap' }}>
                <span style={{ color: TEXT.muted }}>Not linked — this account has no attendance, leave or My HR yet.</span>
                <button type="button" style={secondaryBtnStyle} onClick={openPicker} disabled={!user.is_active}
                  title={user.is_active ? undefined : 'Activate the user first'}>Link HR employee</button>
              </span>}
      </DetailRow>

      <ReasonSheet open={unlinking} title="Unlink HR employee record" icon="shield"
        subtitle={linked ? `${label(linked)} ↔ ${user.email}` : ''}
        label="Reason for admin override" requireValue confirmLabel="Unlink" busyLabel="Unlinking…"
        message="The HR record keeps all its attendance, punches, leave and documents and becomes a record without a login again; this account loses its attendance, leave and My HR. Rows this account had before the link stay with the HR record. Refused while the record has pending leave, overtime or attendance-correction requests."
        hint="At least 10 characters. Recorded in the audit log."
        onConfirm={async (reason) => {
          if (reason.length < 10) return 'Write the reason for the admin override (at least 10 characters) — it is recorded in the audit log.'
          await orgRecordActionsApi.unlinkHrRecord(user.id, reason)
          setLinked(null)
          setUnlinking(false)
        }}
        onCancel={() => setUnlinking(false)} />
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
              {options
                .map((r) => ({ r, m: matchOf(r, user) }))
                .sort((x, y) => x.m.rank - y.m.rank) // stable: within a rank the server's ID order stays
                .map(({ r, m }) => (
                  <option key={r.id} value={String(r.id)}>
                    {label(r)}{r.work_email ? ` · ${r.work_email}` : ''}{m.tag ? ` (${m.tag})` : ''}
                  </option>
                ))}
            </Select>
            {loaded && options.length === 0 && (
              <p style={sheetHint}>Every HR record already has a portal account. HR adds a new record in HR › Employees › Add Employee.</p>
            )}
            <p style={sheetHint}>Records with the same email or name as {user.name} are listed first. Records already linked to an account are not offered.</p>
            <p style={sheetHint}>After linking, machine punches with this record&apos;s Employee ID, leave and My HR belong to {user.name}. Linking gives no role; roles stay under Roles &amp; Permissions.</p>
          </SheetSection>
        </FormSheet>
      )}
    </DetailGroup>
  )
}
