'use client'

import SearchableSelect from '@/components/erp/SearchableSelect'
import DateField from '@/components/erp/DateField'
import { SHEET, SheetIcon, sheetInput, sheetLabel, sheetHint } from '@/components/shared/FormSheet'
import { smallSecondaryBtnStyle } from '@/components/shared/ui'
import { TEXT } from '@/lib/theme'
import { formatDate } from '@/lib/format'
import { HrFamilyMember } from '@/types'

/** Same keys as backend schemas/employee_profile.FAMILY_RELATIONS. */
export const FAMILY_RELATIONS: [string, string][] = [
  ['father', 'Father'], ['mother', 'Mother'], ['spouse', 'Wife / Husband'], ['son', 'Son'], ['daughter', 'Daughter'],
  ['brother', 'Brother'], ['sister', 'Sister'], ['other', 'Other'],
]
export const FAMILY_RELATION_LABELS: Record<string, string> = Object.fromEntries(FAMILY_RELATIONS)
export const MAX_FAMILY_MEMBERS = 20

/** A row as the form holds it ('' = empty). Occupation, address and the emergency-contact /
 *  dependent ticks are no longer asked (owner, 2026-12-04). */
export type FamilyRow = { relation: string; relation_other: string; name: string; mobile: string; date_of_birth: string }

export const emptyFamilyRow = (relation = ''): FamilyRow => ({ relation, relation_other: '', name: '', mobile: '', date_of_birth: '' })

export const toFamilyRows = (list: HrFamilyMember[] | null | undefined): FamilyRow[] =>
  (list || []).map((m) => ({
    relation: m.relation || '', relation_other: m.relation_other || '', name: m.name || '', mobile: m.mobile || '', date_of_birth: m.date_of_birth || '',
  }))

/** Payload rows: blanks become null; fully empty rows are dropped. */
export const toFamilyPayload = (rows: FamilyRow[]) =>
  rows
    .filter((r) => r.relation || r.name.trim() || r.mobile.trim())
    .map((r) => ({
      relation: r.relation, relation_other: r.relation === 'other' ? r.relation_other.trim() || null : null,
      name: r.name.trim(), mobile: r.mobile.trim() || null, date_of_birth: r.date_of_birth || null,
    }))

/** 'Other' relation shown as what HR typed. */
export const familyRelationLabel = (m: { relation: string; relation_other?: string | null }) =>
  m.relation === 'other' && m.relation_other ? m.relation_other : FAMILY_RELATION_LABELS[m.relation] || m.relation

/** Plain-words problems before saving (the server checks the same). */
export function familyProblems(rows: FamilyRow[], today: string): string[] {
  const p: string[] = []
  toFamilyPayload(rows).forEach((r, i) => {
    const n = `Family member ${i + 1}`
    if (!r.relation) p.push(`${n}: pick the relation (Father, Mother, Wife / Husband…).`)
    if (r.relation === 'other' && !r.relation_other) p.push(`${n}: the relation is Other — type what it is (e.g. Uncle, Cousin).`)
    if (!r.name) p.push(`${n}: enter the name, or remove the row.`)
    if (r.mobile && !/^\+?[0-9][0-9\s-]{6,18}$/.test(r.mobile)) p.push(`${n}: '${r.mobile}' is not a valid mobile number.`)
    if (r.date_of_birth && r.date_of_birth > today) p.push(`${n}: date of birth cannot be in the future.`)
  })
  return p
}

/** Family members editor on the employee form: relation (Other = typed), name, mobile and date of birth.
 *  Each member is a card; its remove (×) button sits on the card's top-right border. */
export function FamilyMembersEditor({ rows, onChange, disabled }: { rows: FamilyRow[]; onChange: (rows: FamilyRow[]) => void; disabled?: boolean }) {
  const update = (i: number, patch: Partial<FamilyRow>) => onChange(rows.map((r, j) => (j === i ? { ...r, ...patch } : r)))
  const remove = (i: number) => onChange(rows.filter((_, j) => j !== i))
  const add = () => {
    const taken = new Set(rows.map((r) => r.relation))
    const next = ['father', 'mother', 'spouse'].find((k) => !taken.has(k)) || ''
    onChange([...rows, emptyFamilyRow(next)])
  }

  return (
    <div data-tour="hr-prof-family-members">
      <div style={{ fontSize: 13, fontWeight: 700, color: SHEET.INK, margin: '4px 0 8px' }}>Family members</div>
      {rows.length === 0 && <p style={{ ...sheetHint, margin: '0 0 10px' }}>No family members added yet.</p>}
      {rows.map((r, i) => (
        <div key={i} style={{ position: 'relative', border: `1px solid ${SHEET.LINE}`, borderRadius: 12, padding: '14px 14px 12px', margin: '14px 0 10px', background: '#fff' }}>
          <button type="button" aria-label={`Remove family member ${i + 1}`} title="Remove this family member" disabled={disabled} onClick={() => remove(i)}
            style={{ ...smallSecondaryBtnStyle, position: 'absolute', top: -13, right: 12, width: 26, height: 26, minHeight: 26, padding: 0, borderRadius: 999,
              display: 'inline-flex', alignItems: 'center', justifyContent: 'center', background: '#fff' }}>
            <SheetIcon name="x" size={12} />
          </button>
          <div style={{ display: 'flex', gap: 12, flexWrap: 'wrap', alignItems: 'flex-end' }}>
            <div style={{ flex: '0 1 160px', minWidth: 140 }}>
              <label style={sheetLabel}>Relation</label>
              <SearchableSelect typeIn value={r.relation} disabled={disabled} onChange={(v) => update(i, { relation: v })} placeholder="— Select —"
                options={[{ value: '', label: '— Select —' }, ...FAMILY_RELATIONS.map(([k, l]) => ({ value: k, label: l }))]} />
            </div>
            {r.relation === 'other' && (
              <div style={{ flex: '0 1 160px', minWidth: 140 }}>
                <label style={sheetLabel}>Relation (type)</label>
                <input style={sheetInput} value={r.relation_other} disabled={disabled} maxLength={50} onChange={(e) => update(i, { relation_other: e.target.value })} placeholder="e.g. Uncle" />
              </div>
            )}
            <div style={{ flex: '1 1 200px', maxWidth: 300 }}>
              <label style={sheetLabel}>Name</label>
              <input style={sheetInput} value={r.name} disabled={disabled} onChange={(e) => update(i, { name: e.target.value })} placeholder="Full name" />
            </div>
            <div style={{ flex: '0 1 170px', minWidth: 150 }}>
              <label style={sheetLabel}>Mobile</label>
              <input style={sheetInput} value={r.mobile} disabled={disabled} inputMode="tel" onChange={(e) => update(i, { mobile: e.target.value })} placeholder="+91 98765 43210" />
            </div>
            <div style={{ flex: '0 1 160px', minWidth: 150 }}>
              <label style={sheetLabel}>Date of birth</label>
              <DateField value={r.date_of_birth} onChange={(v: string) => update(i, { date_of_birth: v })} />
            </div>
          </div>
        </div>
      ))}
      {rows.length < MAX_FAMILY_MEMBERS && (
        <button type="button" data-tour="hr-prof-family-add" disabled={disabled} onClick={add} style={{ ...smallSecondaryBtnStyle, display: 'inline-flex', alignItems: 'center', gap: 6 }}>
          <SheetIcon name="plus" size={13} />Add family member
        </button>
      )}
    </div>
  )
}

/** Read-only list on the employee page. */
export function FamilyMembersList({ members }: { members: HrFamilyMember[] | null | undefined }) {
  if (!members?.length) return <p style={{ fontSize: 13, color: TEXT.muted, margin: '6px 0' }}>No family members recorded.</p>
  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: 8, padding: '6px 0' }}>
      {members.map((m, i) => (
        <div key={i} style={{ border: '1px solid rgba(15,23,42,0.08)', borderRadius: 10, padding: '8px 12px' }}>
          <div style={{ fontSize: 13.5, color: TEXT.heading, fontWeight: 600 }}>
            {m.name} <span style={{ fontWeight: 400, color: TEXT.muted }}>· {familyRelationLabel(m)}</span>
            {m.is_emergency_contact && <span style={{ marginLeft: 8, fontSize: 11, fontWeight: 600, color: '#B45309' }}>Emergency contact</span>}
            {m.is_dependent && <span style={{ marginLeft: 8, fontSize: 11, fontWeight: 600, color: '#2563EB' }}>Dependent</span>}
          </div>
          <div style={{ fontSize: 12.5, color: TEXT.secondary, marginTop: 2 }}>
            {[m.mobile, m.date_of_birth ? `Born ${formatDate(m.date_of_birth)}` : null, m.occupation, m.address].filter(Boolean).join(' · ') || 'No other details'}
          </div>
        </div>
      ))}
    </div>
  )
}
