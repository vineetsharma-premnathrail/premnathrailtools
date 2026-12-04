'use client'

import { useEffect, useRef, useState } from 'react'
import { organizationApi, usersApi } from '@/lib/api'
import { extractErrorMessages } from '@/lib/validation'
import { DirectoryUser } from '@/types'
import { TEXT, BORDER } from '@/lib/theme'
import { FormSheet, SheetSection, SheetIcon, SHEET, sheetBtn, sheetLabel, sheetHint, sheetInput } from '@/components/shared/FormSheet'
import Select from '@/components/shared/Select'
import TeamMemberPicker from '@/components/rnd/TeamMemberPicker'
import { secondaryBtnStyle, smallSecondaryBtnStyle, smallDangerBtnStyle, Pill } from '@/components/shared/ui'
import ConfirmDialog from '@/components/erp/ConfirmDialog'
import { useCan } from '@/lib/permissions'
import { RecordLink, useUserPath } from '@/components/crm/RecordLink'

type Partner = {
  id: number; name: string; email: string; designation?: string | null; is_active: boolean
  has_signature?: boolean; signature_uploaded_at?: string | null
  reports_to_id?: number | null
}

/** Directors in hierarchy order: each top-level Director followed by the ones under them, with their depth. */
function treeOrder(partners: Partner[]): { p: Partner; depth: number }[] {
  const ids = new Set(partners.map((p) => p.id))
  const kids = new Map<number | null, Partner[]>()
  for (const p of partners) {
    const parent = p.reports_to_id != null && ids.has(p.reports_to_id) ? p.reports_to_id : null
    kids.set(parent, [...(kids.get(parent) || []), p])
  }
  const out: { p: Partner; depth: number }[] = []
  const seen = new Set<number>()
  const walk = (parent: number | null, depth: number) => {
    for (const p of kids.get(parent) || []) {
      if (seen.has(p.id)) continue
      seen.add(p.id)
      out.push({ p, depth })
      walk(p.id, depth + 1)
    }
  }
  walk(null, 0)
  for (const p of partners) if (!seen.has(p.id)) out.push({ p, depth: 0 })
  return out
}

/**
 * The company's Partners — portal users (synced from Azure) who are the top
 * approval level: last step of the legacy PO approval chain, management
 * escalation for overdue PM milestones, P2P MIS access, and the default
 * signatory on letters and certificates. This is the only place partners are
 * set, so top-level authority is granted in exactly one place.
 *
 * Each Partner can also hold a signature image (owner, 2026-12-01): it is stamped
 * on the Tally PO a Partner gives the final approval to, at the position set in
 * Procurement › Settings. Shown to users as "Directors" (owner, 2026-12-02); the flag stays is_partner.
 *
 * The company stamp (one image for the whole company, 2026-12-02) is printed together with the
 * approving Director's signature on every page of an approved PO.
 */
export default function CompanyPartnersPanel({ sectionStyle }: { sectionStyle: React.CSSProperties }) {
  const { canFeature } = useCan()
  const userPath = useUserPath()
  const [partners, setPartners] = useState<Partner[]>([])
  const [users, setUsers] = useState<DirectoryUser[]>([])
  const [editing, setEditing] = useState(false)
  const [draft, setDraft] = useState<number[]>([])
  const [saving, setSaving] = useState(false)
  const [error, setError] = useState('')
  const [loading, setLoading] = useState(true)
  const canEdit = canFeature('organization', 'info', 'partners', 'edit')
  const [sigUrls, setSigUrls] = useState<Record<number, string>>({})
  const [sigBusy, setSigBusy] = useState<number | null>(null)
  const [removing, setRemoving] = useState<Partner | null>(null)
  const fileRef = useRef<HTMLInputElement>(null)
  const uploadFor = useRef<number | null>(null)
  // Company stamp: one image per company. The server answers 404 while none is saved, 403 to anyone who may not edit.
  const [stampUrl, setStampUrl] = useState<string | null>(null)
  const [stampBusy, setStampBusy] = useState(false)
  const [stampError, setStampError] = useState('')
  const [stampRemoving, setStampRemoving] = useState(false)
  const [stampTick, setStampTick] = useState(0)
  const stampFileRef = useRef<HTMLInputElement>(null)

  useEffect(() => {
    if (!canEdit) return
    let cancelled = false
    let made: string | null = null
    organizationApi.companyStampInfo()
      .then((info) => (info?.has_stamp ? organizationApi.companyStamp() : null))
      .then((blob: Blob | null) => {
        if (cancelled) return
        if (!blob) { setStampUrl(null); return }
        made = URL.createObjectURL(blob)
        setStampUrl(made)
      })
      .catch((err) => {
        if (cancelled) return
        setStampUrl(null)
        const status = err?.response?.status
        if (status !== 404 && status !== 403) setStampError(extractErrorMessages(err, 'Could not load the company stamp.').join(' '))
      })
    return () => { cancelled = true; if (made) URL.revokeObjectURL(made) }
  }, [canEdit, stampTick])

  const onStampFile = async (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0]
    e.target.value = ''
    if (!file) return
    setStampBusy(true)
    setStampError('')
    try {
      await organizationApi.uploadCompanyStamp(file)
      setStampTick((n) => n + 1)
    } catch (err) {
      setStampError(extractErrorMessages(err, 'Could not save the company stamp.').join(' '))
    } finally {
      setStampBusy(false)
    }
  }

  const removeStamp = async () => {
    setStampRemoving(false)
    setStampBusy(true)
    setStampError('')
    try {
      await organizationApi.deleteCompanyStamp()
      setStampUrl(null)
      setStampTick((n) => n + 1)
    } catch (err) {
      setStampError(extractErrorMessages(err, 'Could not remove the company stamp.').join(' '))
    } finally {
      setStampBusy(false)
    }
  }

  // Signature previews: only for people who may edit Partners (the server refuses others).
  const sigKey = partners.map((p) => `${p.id}:${p.signature_uploaded_at || ''}`).join(',')
  useEffect(() => {
    if (!canEdit) return
    let cancelled = false
    const made: string[] = []
    Promise.all(partners.filter((p) => p.has_signature).map(async (p) => {
      try {
        const url = URL.createObjectURL(await organizationApi.partnerSignature(p.id))
        made.push(url)
        return [p.id, url] as const
      } catch { return null }
    })).then((rows) => {
      if (cancelled) return
      setSigUrls(Object.fromEntries(rows.filter((r): r is readonly [number, string] => !!r)))
    })
    return () => { cancelled = true; made.forEach((u) => URL.revokeObjectURL(u)) }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [sigKey, canEdit])

  const pickSignature = (p: Partner) => {
    uploadFor.current = p.id
    fileRef.current?.click()
  }

  const onFile = async (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0]
    e.target.value = ''
    const id = uploadFor.current
    if (!file || id == null) return
    setSigBusy(id)
    setError('')
    try {
      setPartners(await organizationApi.uploadPartnerSignature(id, file))
    } catch (err) {
      setError(extractErrorMessages(err, 'Could not save the signature.').join(' '))
    } finally {
      setSigBusy(null)
    }
  }

  const removeSignature = async () => {
    const p = removing
    setRemoving(null)
    if (!p) return
    setSigBusy(p.id)
    setError('')
    try {
      setPartners(await organizationApi.deletePartnerSignature(p.id))
    } catch (err) {
      setError(extractErrorMessages(err, 'Could not remove the signature.').join(' '))
    } finally {
      setSigBusy(null)
    }
  }

  useEffect(() => {
    organizationApi.listCompanyPartners()
      .then(setPartners)
      .catch((err) => setError(extractErrorMessages(err, 'Could not load directors.').join(' ')))
      .finally(() => setLoading(false))
  }, [])

  const startEdit = () => {
    setError('')
    setDraft(partners.map((p) => p.id))
    setEditing(true)
    if (!users.length) {
      usersApi.directory()
        .then(setUsers)
        .catch((err) => setError(extractErrorMessages(err, 'Could not load the user list.').join(' ')))
    }
  }

  // Director hierarchy popup: one "Reports to" per Director.
  const [hierOpen, setHierOpen] = useState(false)
  const [hierDraft, setHierDraft] = useState<Record<number, number | null>>({})
  const openHierarchy = () => {
    setError('')
    setHierDraft(Object.fromEntries(partners.map((p) => [p.id, p.reports_to_id ?? null])))
    setHierOpen(true)
  }
  const saveHierarchy = async () => {
    setSaving(true)
    setError('')
    try {
      setPartners(await organizationApi.setDirectorHierarchy(partners.map((p) => ({ user_id: p.id, reports_to_id: hierDraft[p.id] ?? null }))))
      setHierOpen(false)
    } catch (err) {
      setError(extractErrorMessages(err, 'Could not save the Director hierarchy.').join(' '))
    } finally {
      setSaving(false)
    }
  }
  const nameOf = (id: number | null | undefined) => partners.find((x) => x.id === id)?.name

  const save = async () => {
    setSaving(true)
    setError('')
    try {
      setPartners(await organizationApi.setCompanyPartners(draft))
      setEditing(false)
    } catch (err) {
      setError(extractErrorMessages(err, 'Could not save directors.').join(' '))
    } finally {
      setSaving(false)
    }
  }

  return (
    <div style={sectionStyle} data-tour="org-info-partners-panel">
      <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', gap: 12, marginBottom: 6, flexWrap: 'wrap' }}>
        <h2 style={{ fontSize: 12, fontWeight: 700, color: TEXT.muted, textTransform: 'uppercase', margin: 0 }}>Directors</h2>
        {canEdit && (
          <span style={{ display: 'flex', gap: 8, flexWrap: 'wrap' }}>
            {partners.length > 1 && (
              <button type="button" data-tour="org-info-partners-hierarchy" onClick={openHierarchy} style={secondaryBtnStyle}>Set hierarchy</button>
            )}
            <button type="button" data-tour="org-info-partners-manage" onClick={startEdit} style={secondaryBtnStyle}>{partners.length ? 'Manage directors' : '+ Add directors'}</button>
          </span>
        )}
      </div>
      <p style={{ fontSize: 12.5, color: TEXT.secondary, margin: '0 0 14px', lineHeight: 1.5 }}>
        Directors are the company&apos;s top approval level: final approvers on purchase orders, escalation contacts for overdue PM milestones,
        and the default signatory on letters and certificates. Pick them from the users synced from Azure.
        A Director&apos;s signature is printed, together with the company stamp, on every page of the purchase orders they give the final approval to.
      </p>
      <input ref={fileRef} type="file" accept="image/png,image/jpeg" onChange={onFile} style={{ display: 'none' }} aria-hidden tabIndex={-1} />
      <ConfirmDialog
        open={!!removing}
        title={removing ? `Remove ${removing.name}'s signature?` : ''}
        message="Purchase orders this Director approves will go out without a signature until a new one is added."
        confirmLabel="Remove signature"
        onConfirm={removeSignature}
        onCancel={() => setRemoving(null)}
      />

      <input ref={stampFileRef} type="file" accept="image/png,image/jpeg" onChange={onStampFile} style={{ display: 'none' }} aria-hidden tabIndex={-1} />
      <ConfirmDialog
        open={stampRemoving}
        title="Remove the company stamp?"
        message="Purchase orders approved from now on will be printed without the stamp until a new one is added."
        confirmLabel="Remove stamp"
        onConfirm={removeStamp}
        onCancel={() => setStampRemoving(false)}
      />

      {hierOpen && (
        <FormSheet width={580} tour="org-info-partners-hierarchy-form" icon="users" title="Director hierarchy" subtitle="Who each Director reports to. Shown here and on the HR org chart." onClose={() => setHierOpen(false)} busy={saving}
          footer={<>
            <button type="button" onClick={() => setHierOpen(false)} disabled={saving} style={sheetBtn('secondary', SHEET.INK, saving)}>Cancel</button>
            <button type="button" onClick={saveHierarchy} disabled={saving} style={sheetBtn('primary', SHEET.BLUE, saving)}><SheetIcon name="check" size={16} />{saving ? 'Saving…' : 'Save hierarchy'}</button>
          </>}>
          <div style={{ padding: '20px 24px' }}>
            {error && (
              <div style={{ padding: '10px 14px', marginBottom: 16, borderRadius: 10, background: 'rgba(220,38,38,0.08)', border: '1px solid rgba(220,38,38,0.2)', color: '#b91c1c', fontSize: 13 }}>{error}</div>
            )}
            <SheetSection icon="users" title="Reports to">
              <div style={{ display: 'grid', gridTemplateColumns: 'minmax(140px, 1fr) minmax(180px, 1.3fr)', gap: '10px 14px', alignItems: 'center' }}>
                {partners.map((p) => (
                  <div key={p.id} style={{ display: 'contents' }}>
                    <label style={{ ...sheetLabel, margin: 0 }} htmlFor={`dir-rt-${p.id}`}>{p.name}</label>
                    <Select id={`dir-rt-${p.id}`} style={sheetInput} value={hierDraft[p.id] ?? ''}
                      onChange={(e) => setHierDraft((d) => ({ ...d, [p.id]: e.target.value ? Number(e.target.value) : null }))}>
                      <option value="">Top level</option>
                      {partners.filter((o) => o.id !== p.id).map((o) => <option key={o.id} value={o.id}>{o.name}</option>)}
                    </Select>
                  </div>
                ))}
              </div>
              <p style={sheetHint}>Example: set two Directors to report to the Chairman, and leave the Chairman at Top level. This sets the reporting line only. Any one Director can still give the final approval on purchase orders.</p>
            </SheetSection>
          </div>
        </FormSheet>
      )}

      {error && !editing && !hierOpen && <p style={{ fontSize: 12.5, color: '#b91c1c', margin: '0 0 10px' }}>{error}</p>}

      {canEdit && (
        <div data-tour="org-info-company-stamp" style={{ display: 'flex', alignItems: 'center', gap: 14, flexWrap: 'wrap', padding: '12px 14px', margin: '0 0 16px', borderRadius: 12, border: `1px solid ${BORDER.normal}`, background: 'rgba(255,255,255,0.55)' }}>
          <div style={{ minWidth: 220, flex: '1 1 260px' }}>
            <div style={{ fontSize: 13.5, fontWeight: 700, color: TEXT.heading }}>Company stamp</div>
            <p style={{ fontSize: 12.5, color: TEXT.secondary, margin: '2px 0 0', lineHeight: 1.45 }}>
              Printed with the approving Director&apos;s signature on every page of an approved PO.
            </p>
          </div>
          {stampUrl
            // eslint-disable-next-line @next/next/no-img-element -- a blob: URL of a private image; next/image can't load it
            ? <img src={stampUrl} alt="Company stamp" style={{ height: 64, maxWidth: 180, objectFit: 'contain', background: '#fff', border: `1px solid ${BORDER.normal}`, borderRadius: 8, padding: 4 }} />
            : <span style={{ fontSize: 12, color: TEXT.muted }}>No stamp yet</span>}
          <span style={{ display: 'flex', alignItems: 'center', gap: 8 }}>
            <button type="button" onClick={() => stampFileRef.current?.click()} disabled={stampBusy} style={smallSecondaryBtnStyle}
              title="PNG or JPG of the stamp on white paper, up to 2 MB. The white background is removed automatically.">
              {stampBusy ? 'Saving…' : stampUrl ? 'Replace stamp' : '+ Add stamp'}
            </button>
            {stampUrl && <button type="button" onClick={() => setStampRemoving(true)} disabled={stampBusy} style={smallDangerBtnStyle}>Remove</button>}
          </span>
          {stampError && <p role="alert" style={{ flexBasis: '100%', fontSize: 12.5, color: '#b91c1c', margin: 0 }}>{stampError}</p>}
        </div>
      )}

      {editing && (
        <FormSheet width={580} tour="org-info-partners-form" icon="users" title="Manage Directors" subtitle="The company's top approval level — pick them from the users synced from Azure." onClose={() => setEditing(false)} busy={saving}
          footer={<>
            <button type="button" onClick={() => setEditing(false)} disabled={saving} style={sheetBtn('secondary', SHEET.INK, saving)}>Cancel</button>
            <button type="button" onClick={save} disabled={saving} style={sheetBtn('primary', SHEET.BLUE, saving)}><SheetIcon name="check" size={16} />{saving ? 'Saving…' : 'Save directors'}</button>
          </>}>
          <div style={{ padding: '20px 24px' }}>
            {error && (
              <div style={{ padding: '10px 14px', marginBottom: 16, borderRadius: 10, background: 'rgba(220,38,38,0.08)', border: '1px solid rgba(220,38,38,0.2)', color: '#b91c1c', fontSize: 13 }}>{error}</div>
            )}
            <SheetSection icon="users" title="Directors">
              <label style={sheetLabel}>Director users</label>
              <TeamMemberPicker users={users} value={draft} onChange={setDraft} />
              {draft.length === 0 ? (
                <p style={{ fontSize: 12, color: '#b45309', margin: '8px 0 0' }}>
                  With no directors, nobody can give the final approval on purchase orders still waiting for a Director.
                </p>
              ) : (
                <p style={sheetHint}>Directors give the final approval on purchase orders, receive escalations, and are the default signatory on letters and certificates.</p>
              )}
            </SheetSection>
          </div>
        </FormSheet>
      )}

      {loading ? (
        <p style={{ fontSize: 13, color: TEXT.muted }}>Loading…</p>
      ) : partners.length === 0 ? (
        <p style={{ fontSize: 13, color: TEXT.muted }}>No directors set yet{canEdit ? ' — use “+ Add directors” to pick them from the user list.' : '.'}</p>
      ) : (
        <div style={{ borderTop: `1px solid ${BORDER.normal}` }}>
          {treeOrder(partners).map(({ p, depth }) => (
            <div key={p.id} style={{ display: 'flex', alignItems: 'center', gap: 10, padding: '8px 0', paddingLeft: depth * 24, borderBottom: `1px solid ${BORDER.normal}`, flexWrap: 'wrap', minHeight: 44 }}>
              {depth > 0 && <span aria-hidden style={{ color: TEXT.muted, fontSize: 13 }}>↳</span>}
              <span style={{ fontSize: 13.5, fontWeight: 600, color: TEXT.heading }}><RecordLink href={userPath(p)} style={{ color: TEXT.heading }} title="Open the user">{p.name}</RecordLink></span>
              {depth > 0 && nameOf(p.reports_to_id) && <span style={{ fontSize: 12, color: TEXT.muted }}>reports to {nameOf(p.reports_to_id)}</span>}
              {!p.is_active && <Pill label="Inactive" hex="#b91c1c" />}
              <span style={{ fontSize: 12.5, color: TEXT.secondary }}>{[p.designation, p.email].filter(Boolean).join(' · ')}</span>
              <span style={{ marginLeft: 'auto', display: 'flex', alignItems: 'center', gap: 8 }} data-tour="org-info-partner-signature">
                {p.has_signature ? (
                  sigUrls[p.id]
                    // eslint-disable-next-line @next/next/no-img-element -- a blob: URL of a private image; next/image can't load it
                    ? <img src={sigUrls[p.id]} alt={`Signature of ${p.name}`} style={{ height: 32, maxWidth: 140, objectFit: 'contain', background: '#fff', border: `1px solid ${BORDER.normal}`, borderRadius: 6, padding: '2px 6px' }} />
                    : <Pill label="Signature saved" hex="#15803d" />
                ) : (
                  <span style={{ fontSize: 12, color: TEXT.muted }}>No signature</span>
                )}
                {canEdit && p.is_active && (
                  <button type="button" onClick={() => pickSignature(p)} disabled={sigBusy === p.id} style={smallSecondaryBtnStyle}
                    title="PNG or JPG of the signature on white paper, up to 2 MB. The white background is removed automatically.">
                    {sigBusy === p.id ? 'Saving…' : p.has_signature ? 'Replace signature' : '+ Add signature'}
                  </button>
                )}
                {canEdit && p.has_signature && (
                  <button type="button" onClick={() => setRemoving(p)} disabled={sigBusy === p.id} style={smallDangerBtnStyle}>Remove</button>
                )}
              </span>
            </div>
          ))}
        </div>
      )}
    </div>
  )
}
