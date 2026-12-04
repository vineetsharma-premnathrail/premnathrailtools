'use client'

// Add / edit a vendor in the shared vendor master (Procurement → Vendors).
// Bank, credit and GL fields are Finance's (Finance › Masters & Setup › Vendors) and not here.

import { useEffect, useRef, useState } from 'react'
import { vendorsApi } from '@/lib/api'
import { useFormDraft } from '@/lib/formDraft'
import DraftBanner from '@/components/shared/DraftBanner'
import { ProcurementVendor } from '@/types'
import { useEscapeKey } from '@/hooks/useEscapeKey'
import { extractErrorMessages, isValidEmail, isValidPinCode, VALIDATION_MESSAGES } from '@/lib/validation'
import { formatDate } from '@/lib/format'
import SearchableSelect from '@/components/erp/SearchableSelect'
import SimilarRecordsHint from '@/components/typing-assist/SimilarRecordsHint'
import VendorReferralSection, { referralError, referralFromVendor, referralPayload } from '@/components/shared/VendorReferral'
import { FormSheet, SheetColumns, SheetSection, SheetIcon, Req, SHEET, sheetBtn, sheetInput, sheetLabel, sheetHint } from '@/components/shared/FormSheet'
import { AddMoreButton, RemoveValueButton, ValueRow, canAddMore } from '@/components/shared/MoreValuesButtons'
import { useCan } from '@/lib/permissions'
import { VendorContact } from '@/types'
import { INDIA_STATES, INDIA_CITIES_BY_STATE, GST_STATE_BY_CODE, PAN_RE } from '@/lib/indiaPlaces'

// Several contact people, each with several phones and emails (owner, 2026-12-01). The first is the main contact
// (RFQ / PO mails use its first email). Each contact keeps at least one phone box and one email box.
type ContactForm = { name: string; designation: string; phones: string[]; emails: string[] }
const blankContact = (): ContactForm => ({ name: '', designation: '', phones: [''], emails: [''] })
const contactsFromVendor = (v?: ProcurementVendor): ContactForm[] => {
  const out = (v?.contacts || []).map((c) => ({
    name: c.name || '', designation: c.designation || '',
    phones: c.phones?.length ? [...c.phones] : [''], emails: c.emails?.length ? [...c.emails] : [''],
  }))
  return out.length ? out : [blankContact()]
}
// Files picked on the form go up once the vendor is saved (same upload and file rules as the vendor's page).
type PendingDoc = { key: number; docType: string; file: File }
const DOC_ACCEPT = '.pdf,.jpg,.jpeg,.png,.docx,.xlsx'

type FieldKey = 'name' | 'address' | 'city' | 'state' | 'pin_code' | 'gstin' | 'pan' | 'website'
const FIELDS: { key: FieldKey; label: string; flex: string; max: number }[] = [
  { key: 'name', label: 'Company name', flex: '1 1 100%', max: 520 },
  { key: 'address', label: 'Address', flex: '1 1 100%', max: 640 },
  { key: 'city', label: 'City', flex: '0 1 150px', max: 220 },
  { key: 'state', label: 'State', flex: '0 1 150px', max: 220 },
  { key: 'pin_code', label: 'PIN', flex: '0 1 100px', max: 120 },
  { key: 'gstin', label: 'GSTIN', flex: '0 1 200px', max: 220 },
  { key: 'pan', label: 'PAN', flex: '0 1 150px', max: 180 },
  { key: 'website', label: 'Website', flex: '1 1 220px', max: 300 },
]
const STATE_OPTS = INDIA_STATES.map((s) => ({ value: s, label: s }))

const STATUS_OPTS = [{ value: 'active', label: 'Active' }, { value: 'inactive', label: 'Inactive' }, { value: 'blocked', label: 'Blocked' }]
const MSME_CAT_OPTS = [{ value: '', label: 'Not an MSME' }, { value: 'micro', label: 'Micro' }, { value: 'small', label: 'Small' }, { value: 'medium', label: 'Medium' }]
const MSME_ACT_OPTS = [{ value: '', label: '—' }, { value: 'manufacturing', label: 'Manufacturing' }, { value: 'services', label: 'Services' }, { value: 'trader', label: 'Trader' }]

function ErrorBox({ error }: { error: string }) {
  const ref = useRef<HTMLDivElement>(null)
  useEffect(() => { if (error) ref.current?.scrollIntoView({ block: 'nearest', behavior: 'smooth' }) }, [error])
  return error
    ? <div ref={ref} role="alert" style={{ padding: '10px 14px', marginBottom: 16, borderRadius: 10, background: 'rgba(220,38,38,0.08)', border: '1px solid rgba(220,38,38,0.2)', color: '#b91c1c', fontSize: 13 }}>{error}</div>
    : null
}

export default function VendorFormDialog({ vendor, onClose, onSaved }: {
  vendor?: ProcurementVendor
  onClose: () => void
  onSaved: (v: ProcurementVendor) => void
}) {
  const [form, setForm] = useState<Record<string, string>>(() => {
    const out: Record<string, string> = {}
    for (const f of FIELDS) out[f.key] = (vendor?.[f.key] as string | null | undefined) || ''
    out.terms_conditions = vendor?.terms_conditions || ''
    out.status = vendor?.status || 'active'
    // MSME (MSMED Act): Udyam no. + category; payment days capped at 45 for an MSME.
    const m = (vendor || {}) as Record<string, unknown>
    for (const k of ['msme_category', 'udyam_number', 'msme_activity']) out[k] = (m[k] as string | null) || ''
    out.payment_days = m.payment_days != null ? String(m.payment_days) : ''
    return out
  })
  const [referral, setReferral] = useState(() => referralFromVendor(vendor))
  const [contacts, setContacts] = useState<ContactForm[]>(() => contactsFromVendor(vendor))
  const [pendingDocs, setPendingDocs] = useState<PendingDoc[]>([])
  const [docType, setDocType] = useState('')
  const [docTypes, setDocTypes] = useState<{ value: string; label: string }[]>([])
  const fileRef = useRef<HTMLInputElement>(null)
  // A new vendor that saved but whose files failed: the next Save updates it and retries the files (never a 2nd vendor).
  const [created, setCreated] = useState<ProcurementVendor | null>(null)
  const { canFeature } = useCan()
  const canUpload = canFeature('p2p', 'vendors', 'documents', 'create')
  const [saving, setSaving] = useState(false)
  const [error, setError] = useState('')
  // A new vendor's typed data survives a refresh / network failure (lib/formDraft.ts). Picked files cannot be kept.
  const draft = useFormDraft(vendor ? null : 'p2p-vendor-new', { form, referral, contacts }, (d) => {
    if (d.form) setForm((s) => ({ ...s, ...d.form }))
    if (d.referral) setReferral(d.referral)
    if (d.contacts?.length) setContacts(d.contacts)
  })
  useEffect(() => {
    if (!canUpload) return
    vendorsApi.meta()
      .then((m) => { setDocTypes(m.doc_types); setDocType((t) => t || m.doc_types[0]?.value || '') })
      .catch(() => { /* the type list stays empty and Choose files stays off */ })
  }, [canUpload])

  const setContact = (i: number, patch: Partial<ContactForm>) => setContacts((cs) => cs.map((c, j) => (j === i ? { ...c, ...patch } : c)))
  const setValue = (i: number, k: 'phones' | 'emails', j: number, v: string) =>
    setContacts((cs) => cs.map((c, x) => (x === i ? { ...c, [k]: c[k].map((o, y) => (y === j ? v : o)) } : c)))
  const addValue = (i: number, k: 'phones' | 'emails') =>
    setContacts((cs) => cs.map((c, x) => (x === i && canAddMore(c[k].slice(1), c[k][0]) ? { ...c, [k]: [...c[k], ''] } : c)))
  const removeValue = (i: number, k: 'phones' | 'emails', j: number) =>
    setContacts((cs) => cs.map((c, x) => (x === i ? { ...c, [k]: c[k].filter((_, y) => y !== j) } : c)))
  const lastNamed = !!contacts[contacts.length - 1]?.name.trim()
  const pickFiles = (files: File[]) => {
    if (!files.length) return
    if (!docType) { setError('Choose the document type first, then pick the files.'); return }
    setPendingDocs((p) => [...p, ...files.map((file, n) => ({ key: Date.now() + n, docType, file }))])
  }
  const close = () => { if (!saving) onClose() }
  useEscapeKey(true, close)
  const set = (k: string, v: string) => setForm((s) => ({ ...s, [k]: v }))
  const isMsme = !!form.msme_category
  // GSTIN carries the PAN (characters 3-12) and the state (first 2 digits): fill them when they are blank
  // or still hold the value an earlier GSTIN filled in.
  const setGstin = (raw: string) => setForm((s) => {
    const g = raw.toUpperCase().replace(/\s/g, '')
    const next: Record<string, string> = { ...s, gstin: g }
    const oldPan = s.gstin.length === 15 ? s.gstin.slice(2, 12) : ''
    const oldState = GST_STATE_BY_CODE[s.gstin.slice(0, 2)] || ''
    if (g.length === 15) {
      if (!s.pan || s.pan === oldPan) next.pan = g.slice(2, 12)
      const st = GST_STATE_BY_CODE[g.slice(0, 2)]
      if (st && (!s.state || s.state === oldState)) {
        next.state = st
        if (s.state !== st && s.city && !(INDIA_CITIES_BY_STATE[st] || []).includes(s.city)) next.city = ''
      }
    }
    return next
  })
  const setState = (st: string) => setForm((s) => ({
    ...s, state: st, city: s.city && (INDIA_CITIES_BY_STATE[st] || []).includes(s.city) ? s.city : (st === s.state ? s.city : ''),
  }))
  const stateOpts = form.state && !INDIA_STATES.includes(form.state) ? [{ value: form.state, label: form.state }, ...STATE_OPTS] : STATE_OPTS
  const cityOpts = [...new Set([...(form.city ? [form.city] : []), ...(INDIA_CITIES_BY_STATE[form.state] || []).slice().sort((a, b) => a.localeCompare(b))])]
    .map((c) => ({ value: c, label: c }))
  const textField = (key: FieldKey, label: string) => (
    <div key={key} style={{ minWidth: 0 }}>
      <label style={sheetLabel}>{label}</label>
      <input value={form[key]} onChange={(e) => set(key, e.target.value)} style={sheetInput} />
    </div>
  )

  const save = async () => {
    if (!form.name.trim()) { setError('Company name is required — type the vendor\'s registered name.'); return }
    for (const [i, c] of contacts.entries()) {
      const who = `Contact ${i + 1}${c.name.trim() ? ` (${c.name.trim()})` : ''}`
      const filled = c.phones.some((p) => p.trim()) || c.emails.some((e) => e.trim()) || c.designation.trim()
      if (filled && !c.name.trim()) { setError(`${who}: type the contact person's name, or remove this contact.`); return }
      const bad = c.emails.find((e) => e.trim() && !isValidEmail(e.trim()))
      if (bad) { setError(`${who}, email '${bad.trim()}': ${VALIDATION_MESSAGES.email}`); return }
    }
    if (form.gstin.trim() && form.gstin.trim().length !== 15) { setError(`GSTIN: ${VALIDATION_MESSAGES.gst}`); return }
    const pan = form.pan.trim().toUpperCase()
    if (pan && !PAN_RE.test(pan)) { setError(`PAN '${pan}' is not valid — a PAN is 10 characters: 5 letters, 4 digits, 1 letter (e.g. AAACP1234C).`); return }
    if (pan && form.gstin.trim().length === 15 && form.gstin.trim().toUpperCase().slice(2, 12) !== pan) {
      setError(`PAN ${pan} does not match the GSTIN — characters 3 to 12 of GSTIN ${form.gstin.trim().toUpperCase()} are ${form.gstin.trim().toUpperCase().slice(2, 12)}. Correct the PAN or the GSTIN.`); return
    }
    if (form.pin_code.trim() && !isValidPinCode(form.pin_code)) { setError(`PIN: ${VALIDATION_MESSAGES.pin}`); return }
    if (form.msme_category && form.payment_days.trim() !== '' && Number(form.payment_days) > 45) { setError('MSME vendors must be paid within 45 days — enter 45 or less.'); return }
    // Required for a new vendor; an older vendor with nothing recorded can be edited without it.
    const refErr = referralError(referral, !vendor || !!vendor.referral_type)
    if (refErr) { setError(refErr); return }
    setSaving(true)
    setError('')
    try {
      const payload: Record<string, unknown> = {}
      for (const [k, v] of Object.entries(form)) payload[k] = v.trim() || null
      payload.status = form.status
      payload.payment_days = form.payment_days.trim() === '' ? null : Number(form.payment_days)
      Object.assign(payload, referralPayload(referral))
      payload.contacts = contacts.map((c): VendorContact => ({
        name: c.name.trim(), designation: c.designation.trim() || null,
        phones: c.phones.map((p) => p.trim()).filter(Boolean), emails: c.emails.map((e) => e.trim()).filter(Boolean),
      })).filter((c) => c.name || c.phones.length || c.emails.length)
      const target = vendor || created
      const saved = target ? await vendorsApi.update(target.id, payload) : await vendorsApi.create(payload)
      draft.clear()
      if (!target) setCreated(saved)
      // Picked files: one upload per document type. A failure keeps the form open with the files still listed.
      const byType = new Map<string, PendingDoc[]>()
      for (const d of pendingDocs) byType.set(d.docType, [...(byType.get(d.docType) || []), d])
      for (const [type, docs] of byType) {
        try {
          await vendorsApi.uploadDocuments(saved.id, type, docs.map((d) => d.file))
          setPendingDocs((p) => p.filter((x) => !docs.includes(x)))
        } catch (err) {
          setError(`Vendor ${saved.name} is saved, but its files were not uploaded: ${extractErrorMessages(err, 'the upload failed.').join(' ')} Remove or replace that file and click Save again.`)
          return
        }
      }
      onSaved(saved)
    } catch (err) {
      setError(extractErrorMessages(err, 'Could not save the vendor — try again.').join(' '))
    } finally {
      setSaving(false)
    }
  }

  return (
    <FormSheet width={1160} icon={vendor ? 'edit' : 'building'} title={vendor ? `Edit ${vendor.name}` : 'Add vendor'}
      onClose={close} busy={saving}
      footer={<>
        <button type="button" onClick={close} disabled={saving} style={sheetBtn('secondary', SHEET.INK, saving)}>Cancel</button>
        <button type="button" onClick={save} disabled={saving} style={sheetBtn('primary', SHEET.BLUE, saving)}><SheetIcon name={vendor ? 'check' : 'plus'} size={16} />{saving ? 'Saving…' : vendor ? 'Save changes' : 'Add vendor'}</button>
      </>}>
      <SheetColumns
        left={<>
          <ErrorBox error={error} />
          <DraftBanner draft={draft} />
          <SheetSection icon="building" title="Company">
            <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 12, alignItems: 'start' }}>
              <div style={{ minWidth: 0 }}>
                <label style={sheetLabel}>Company name <Req /></label>
                <input value={form.name} onChange={(e) => set('name', e.target.value)} style={sheetInput} autoFocus />
                {!vendor && <SimilarRecordsHint kind="vendor" name={form.name} />}
              </div>
              <VendorReferralSection bare value={referral} onChange={setReferral} required={!vendor || !!vendor.referral_type} tour="vendor-form-referred-by"
                current={vendor?.referred_by_user_id ? { id: vendor.referred_by_user_id, name: vendor.referred_by_user_name || 'Former employee' } : null} />
              <div style={{ minWidth: 0 }}>
                <label style={sheetLabel}>GSTIN</label>
                <input value={form.gstin} maxLength={15} placeholder="15 characters" onChange={(e) => setGstin(e.target.value)} aria-label="GSTIN" style={sheetInput} />
              </div>
              <div style={{ minWidth: 0 }} data-tour="vendor-form-pan">
                <label style={sheetLabel}>PAN</label>
                <input value={form.pan} maxLength={10} placeholder="AAACP1234C" aria-label="PAN"
                  onChange={(e) => set('pan', e.target.value.toUpperCase().replace(/\s/g, ''))} style={sheetInput} />
              </div>
              {textField('website', 'Website')}
            </div>
            <p style={sheetHint}>Typing the GSTIN fills the PAN and the State automatically.</p>
          </SheetSection>
          <SheetSection icon="contact" title="Contact persons">
            {contacts.map((c, i) => (
              <div key={i} data-tour={i === 0 ? 'vendor-form-contacts' : undefined}
                style={{ border: `1px solid ${SHEET.LINE}`, borderRadius: 12, padding: 12, marginBottom: 10 }}>
                <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', gap: 8, marginBottom: 8 }}>
                  <span style={{ fontSize: 12.5, fontWeight: 700, color: SHEET.INK }}>{i === 0 ? 'Main contact' : `Contact ${i + 1}`}</span>
                  {contacts.length > 1 && <RemoveValueButton onClick={() => setContacts((cs) => cs.filter((_, j) => j !== i))} label={`Remove contact ${i + 1}`} />}
                </div>
                <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 12, alignItems: 'start' }}>
                  <div style={{ minWidth: 0 }}>
                    <label style={sheetLabel}>Name</label>
                    <input value={c.name} onChange={(e) => setContact(i, { name: e.target.value })} aria-label={`Contact ${i + 1} name`} style={sheetInput} />
                  </div>
                  <div style={{ minWidth: 0 }}>
                    <label style={sheetLabel}>Designation</label>
                    <input value={c.designation} onChange={(e) => setContact(i, { designation: e.target.value })} aria-label={`Contact ${i + 1} designation`} placeholder="e.g. Sales manager" style={sheetInput} />
                  </div>
                  {(['phones', 'emails'] as const).map((k) => (
                    <div key={k} style={{ minWidth: 0 }}>
                      <label style={sheetLabel}>{k === 'phones' ? 'Phone' : 'Email'}</label>
                      {c[k].map((val, j) => (
                        <div key={j} style={{ marginTop: j ? 6 : 0 }}>
                          <ValueRow button={j === 0
                            ? <AddMoreButton onClick={() => addValue(i, k)} label={k === 'phones' ? 'Add another phone' : 'Add another email'} extras={c[k].slice(1)} primary={c[k][0]} />
                            : <RemoveValueButton onClick={() => removeValue(i, k, j)} label={k === 'phones' ? 'Remove this phone' : 'Remove this email'} />}>
                            <input value={val} onChange={(e) => setValue(i, k, j, e.target.value)} type={k === 'phones' ? 'tel' : 'email'}
                              aria-label={`Contact ${i + 1} ${k === 'phones' ? 'phone' : 'email'} ${j + 1}`} style={sheetInput} />
                          </ValueRow>
                        </div>
                      ))}
                    </div>
                  ))}
                </div>
              </div>
            ))}
            <button type="button" data-tour="vendor-form-add-contact" onClick={() => setContacts((cs) => [...cs, blankContact()])} disabled={!lastNamed}
              title={lastNamed ? 'Add another contact person' : 'Fill in the name of the last contact first'}
              style={sheetBtn('secondary', SHEET.BLUE, !lastNamed)}><SheetIcon name="plus" size={14} />Add contact person</button>
          </SheetSection>
          <SheetSection icon="location" title="Address">
            <div style={{ display: 'grid', gridTemplateColumns: 'repeat(3, 1fr)', gap: 12 }}>
              <div style={{ gridColumn: '1 / -1' }}>{textField('address', 'Address')}</div>
              <div style={{ minWidth: 0 }} data-tour="vendor-form-state">
                <label style={sheetLabel}>State</label>
                <SearchableSelect value={form.state} onChange={setState} options={stateOpts} placeholder="Pick state" ariaLabel="State" />
              </div>
              <div style={{ minWidth: 0 }} data-tour="vendor-form-city">
                <label style={sheetLabel}>City</label>
                <SearchableSelect value={form.city} onChange={(v: string) => set('city', v)} onKeepTyped={(t) => set('city', t)} typeIn
                  options={cityOpts} disabled={!form.state} placeholder={form.state ? 'Pick or type city' : 'Pick state first'} ariaLabel="City" />
              </div>
              {textField('pin_code', 'PIN')}
            </div>
          </SheetSection>
        </>}
        right={<>
          {vendor && (
            <SheetSection icon="clock" title="Record">
              <p style={{ ...sheetHint, margin: 0 }}>Created by {vendor.created_by_name || '—'}{vendor.created_at ? ` on ${formatDate(vendor.created_at)}` : ''}</p>
            </SheetSection>
          )}
          <SheetSection icon="shield" title="MSME & Payment">
            <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 12 }}>
              <div style={{ minWidth: 0 }}>
                <label style={sheetLabel}>MSME category</label>
                <SearchableSelect value={form.msme_category} onChange={(v: string) => set('msme_category', v)} options={MSME_CAT_OPTS} placeholder="Not an MSME" ariaLabel="MSME category" />
              </div>
              <div style={{ minWidth: 0 }}>
                <label style={sheetLabel}>MSME activity</label>
                <SearchableSelect value={form.msme_activity} onChange={(v: string) => set('msme_activity', v)} options={MSME_ACT_OPTS} disabled={!isMsme} placeholder="—" ariaLabel="MSME activity" />
              </div>
              <div style={{ minWidth: 0 }}>
                <label style={sheetLabel}>Udyam registration no.</label>
                <input value={form.udyam_number} placeholder="UDYAM-HR-05-0012345" disabled={!isMsme} aria-label="Udyam registration number" onChange={(e) => set('udyam_number', e.target.value)} style={{ ...sheetInput, ...(isMsme ? {} : { opacity: 0.6, cursor: 'not-allowed' }) }} />
              </div>
              <div style={{ minWidth: 0 }}>
                <label style={sheetLabel}>Payment days</label>
                <input type="number" min={0} value={form.payment_days} onChange={(e) => set('payment_days', e.target.value)} style={sheetInput} />
              </div>
            </div>
            {!isMsme && <p style={sheetHint}>Choose an MSME category (Micro, Small or Medium) to fill the activity and Udyam number.</p>}
            {isMsme && (
              <p style={sheetHint}>
                MSMED Act: pay within the agreed days, at most 45 days from acceptance (15 days if none agreed). Micro / small dues unpaid
                past the limit at 31 March are disallowed under sec. 43B(h) — see Finance › Outstanding › MSME dues.
              </p>
            )}
          </SheetSection>
          <SheetSection icon="doc" title="Vendor's terms & conditions">
            <textarea value={form.terms_conditions} rows={4} onChange={(e) => set('terms_conditions', e.target.value)} aria-label="Vendor's terms and conditions"
              placeholder="e.g. 30 days credit, prices ex-works Pune, freight extra" style={{ ...sheetInput, resize: 'vertical' }} />
          </SheetSection>
          {canUpload && (
            <SheetSection icon="doc" title="Documents">
              <div data-tour="vendor-form-documents" style={{ display: 'flex', gap: 8, alignItems: 'flex-start' }}>
                <div style={{ flex: 1, minWidth: 0 }}>
                  <SearchableSelect value={docType} onChange={(v: string) => setDocType(v)} options={docTypes} placeholder="Document type" ariaLabel="Document type" />
                </div>
                <button type="button" onClick={() => fileRef.current?.click()} disabled={!docType} style={sheetBtn('secondary', SHEET.BLUE, !docType)}>
                  <SheetIcon name="plus" size={14} />Choose files
                </button>
                <input ref={fileRef} type="file" multiple hidden accept={DOC_ACCEPT} onChange={(e) => { pickFiles(Array.from(e.target.files || [])); e.target.value = '' }} />
              </div>
              {pendingDocs.map((d) => (
                <div key={d.key} style={{ display: 'flex', alignItems: 'center', gap: 8, marginTop: 8, fontSize: 12.5 }}>
                  <span style={{ flex: 1, minWidth: 0, overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap' }} title={d.file.name}>
                    {d.file.name} <span style={{ color: '#78716c' }}>· {docTypes.find((t) => t.value === d.docType)?.label || d.docType}</span>
                  </span>
                  <RemoveValueButton onClick={() => setPendingDocs((p) => p.filter((x) => x.key !== d.key))} label={`Remove ${d.file.name}`} />
                </div>
              ))}
              <p style={sheetHint}>PDF, JPG, PNG, DOCX or XLSX, up to 10 MB each. The files are uploaded when you save; the vendor&apos;s page lists them.</p>
            </SheetSection>
          )}
          <SheetSection icon="flag" title="Status">
            <SearchableSelect value={form.status} onChange={(v: string) => set('status', v)} options={STATUS_OPTS} placeholder="Status" ariaLabel="Status" />
          </SheetSection>
        </>}
      />
    </FormSheet>
  )
}
