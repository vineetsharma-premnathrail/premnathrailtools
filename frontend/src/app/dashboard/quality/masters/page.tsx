'use client'

import { useCallback, useEffect, useState } from 'react'
import { useRequireApp } from '@/hooks/useAuth'
import { qualityApi } from '@/lib/api'
import { QualityCharacteristic, QualityDefectCode, QualityDispositionCode } from '@/types'
import { TEXT } from '@/lib/theme'
import QualityNav from '@/components/quality/QualityNav'
import { Field, Section, inputStyle, primaryBtnStyle, secondaryBtnStyle, RowCount } from '@/components/shared/ui'
import { sheetInput, sheetLabel, sheetHint, Req, Optional, SheetIconName } from '@/components/shared/FormSheet'
import { useCan } from '@/lib/permissions'
import { Pill, PageHeader, ErrorBanner, ActionSheet, sheetGap, tableWrapStyle, thStyle, tdStyle, SEVERITY_HEX, DISPOSITION_TYPE_LABELS } from '@/components/quality/QualityBits'
import { extractErrorMessages } from '@/lib/validation'
import Select from '@/components/shared/Select'

type Tab = 'characteristics' | 'defect-codes' | 'disposition-codes' | 'sampling'
const TABS: { key: Tab; label: string }[] = [
  { key: 'characteristics', label: 'Inspection characteristics' },
  { key: 'defect-codes', label: 'Defect codes' },
  { key: 'disposition-codes', label: 'Disposition codes' },
  { key: 'sampling', label: 'Sampling (ISO 2859-1)' },
]
const DEFECT_CATEGORIES = ['dimensional', 'surface', 'material', 'assembly', 'functional', 'documentation']
type MasterKind = 'characteristics' | 'defect-codes' | 'disposition-codes'
const ADD_META: Record<MasterKind, { title: string; subtitle: string; icon: SheetIconName; button: string }> = {
  characteristics: { title: 'New Characteristic', subtitle: 'A dimension or check that inspection plans reuse.', icon: 'list', button: '+ New characteristic' },
  'defect-codes': { title: 'New Defect Code', subtitle: 'Failed results and NCRs are coded with it.', icon: 'alert', button: '+ New defect code' },
  'disposition-codes': { title: 'New Disposition Code', subtitle: 'What can be done with rejected stock.', icon: 'flag', button: '+ New disposition code' },
}
const pair: React.CSSProperties = { display: 'flex', gap: 12, flexWrap: 'wrap' }
const half: React.CSSProperties = { flex: '1 1 160px', minWidth: 0 }

const linkBtn: React.CSSProperties = { background: 'none', border: 'none', padding: 0, fontSize: 12, fontWeight: 600, cursor: 'pointer' }
// Standard incoming checklist (F/STR/01) parameters: only the specification (description), method and unit change.
const STANDARD_PREFIX = 'F-STR-01-'

function Toggle({ active, onClick }: { active: boolean; onClick: () => void }) {
  return <button type="button" onClick={onClick} style={{ ...linkBtn, color: active ? '#DC2626' : '#16A34A' }}>{active ? 'Retire' : 'Reactivate'}</button>
}

function EditLink({ onClick }: { onClick: () => void }) {
  return <button type="button" onClick={onClick} style={{ ...linkBtn, color: '#2563EB', marginRight: 12 }}>Edit</button>
}

type EditState =
  | { kind: 'characteristics'; id: number; code: string; form: { name: string; unit: string; method: string; gauge_type: string; classification: string; description: string } }
  | { kind: 'defect-codes'; id: number; code: string; form: { name: string; category: string; description: string } }
  | { kind: 'disposition-codes'; id: number; code: string; form: { name: string; description: string } }

export default function QualityMastersPage() {
  const { isAuthorized, isLoading } = useRequireApp('quality')
  const { can } = useCan()
  const canCreate = can('quality', 'masters', 'create')
  const canEdit = can('quality', 'masters', 'edit')
  const [adding, setAdding] = useState<MasterKind | null>(null)
  const [addError, setAddError] = useState<string | string[]>('')
  const [busy, setBusy] = useState(false)
  const [tab, setTab] = useState<Tab>('characteristics')
  const [error, setError] = useState<string | string[]>('')
  const [chars, setChars] = useState<QualityCharacteristic[]>([])
  const [defects, setDefects] = useState<QualityDefectCode[]>([])
  const [dispositions, setDispositions] = useState<QualityDispositionCode[]>([])
  const [charForm, setCharForm] = useState({ code: '', name: '', char_type: 'variable', unit: '', method: '', gauge_type: '', classification: 'minor', description: '' })
  const [editing, setEditing] = useState<EditState | null>(null)
  const [defForm, setDefForm] = useState({ code: '', name: '', category: 'dimensional' })
  const [dispForm, setDispForm] = useState({ code: '', name: '', disposition_type: 'rework' })
  const [severity, setSeverity] = useState('normal')
  const [aqlRows, setAqlRows] = useState<{ code_letter: string; aql: number; sample_size: number; accept_number: number; reject_number: number }[]>([])
  const [calc, setCalc] = useState({ lot_size: '500', aql: '1.0', level: 'II', severity: 'normal' })
  const [calcResult, setCalcResult] = useState<string>('')

  const load = useCallback(() => {
    qualityApi.listMaster('characteristics', { include_inactive: true }).then(setChars).catch((e) => setError(extractErrorMessages(e, 'Failed to load characteristics.')))
    qualityApi.listMaster('defect-codes', { include_inactive: true }).then(setDefects).catch(() => {})
    qualityApi.listMaster('disposition-codes', { include_inactive: true }).then(setDispositions).catch(() => {})
  }, [])

  useEffect(() => { if (isAuthorized) load() }, [isAuthorized, load])
  useEffect(() => {
    if (isAuthorized && tab === 'sampling') qualityApi.listAqlPlans(severity).then(setAqlRows).catch((e) => setError(extractErrorMessages(e, 'Failed to load the AQL table.')))
  }, [isAuthorized, tab, severity])

  const create = async (kind: MasterKind, payload: Record<string, unknown>, reset: () => void) => {
    setAddError('')
    setBusy(true)
    try {
      await qualityApi.createMaster(kind, payload)
      reset()
      setAdding(null)
      load()
    } catch (err) {
      setAddError(extractErrorMessages(err, 'Failed to save.'))
    } finally {
      setBusy(false)
    }
  }
  const submitAdd = () => {
    if (adding === 'characteristics') create('characteristics', charForm, () => setCharForm({ code: '', name: '', char_type: 'variable', unit: '', method: '', gauge_type: '', classification: 'minor', description: '' }))
    else if (adding === 'defect-codes') create('defect-codes', defForm, () => setDefForm({ code: '', name: '', category: 'dimensional' }))
    else if (adding === 'disposition-codes') create('disposition-codes', dispForm, () => setDispForm({ code: '', name: '', disposition_type: 'rework' }))
  }
  const toggle = async (kind: 'characteristics' | 'defect-codes' | 'disposition-codes', id: number, active: boolean) => {
    setError('')
    try {
      await qualityApi.updateMaster(kind, id, { is_active: !active })
      load()
    } catch (err) {
      setError(extractErrorMessages(err, 'Failed to update.'))
    }
  }
  const saveEdit = async () => {
    if (!editing) return
    if (!editing.form.name.trim()) { setAddError('Name is required.'); return }
    setAddError('')
    setBusy(true)
    try {
      const f = editing.form as Record<string, string>
      const payload: Record<string, unknown> = {}
      for (const [k, v] of Object.entries(f)) payload[k] = k === 'name' || k === 'classification' || k === 'category' ? v.trim() : (v.trim() || null)
      if (editing.kind === 'characteristics' && editing.code.startsWith(STANDARD_PREFIX)) {
        delete payload.name; delete payload.classification; delete payload.gauge_type
      }
      await qualityApi.updateMaster(editing.kind, editing.id, payload)
      setEditing(null)
      load()
    } catch (err) {
      setAddError(extractErrorMessages(err, 'The changes could not be saved.'))
    } finally {
      setBusy(false)
    }
  }
  const openEdit = (e: EditState) => { setAddError(''); setEditing(e) }
  const runCalc = async () => {
    setError('')
    try {
      const r = await qualityApi.calculateSample({ lot_size: Number(calc.lot_size), aql: Number(calc.aql), level: calc.level, severity: calc.severity })
      setCalcResult(`Sample ${r.sample_size}, accept ${r.accept_number}, reject ${r.reject_number} — ${r.basis}`)
    } catch (err) {
      setError(extractErrorMessages(err, 'Failed to calculate.'))
    }
  }

  if (isLoading || !isAuthorized) return null

  const letters = Array.from(new Set(aqlRows.map((r) => r.code_letter)))
  const aqls = Array.from(new Set(aqlRows.map((r) => r.aql))).sort((a, b) => a - b)

  return (
    <div>
      <QualityNav />
      <PageHeader title="Quality Masters">
        {canCreate && tab !== 'sampling' && (
          <button type="button" style={primaryBtnStyle} onClick={() => { setAddError(''); setAdding(tab as MasterKind) }}>{ADD_META[tab as MasterKind].button}</button>
        )}
      </PageHeader>
      <div style={{ display: 'flex', gap: 6, marginBottom: 16, flexWrap: 'wrap' }}>
        {TABS.map((t) => (
          <button key={t.key} type="button" onClick={() => setTab(t.key)}
            style={{ ...secondaryBtnStyle, ...(tab === t.key ? { borderColor: '#FF6A2A', color: '#FF6A2A' } : {}) }}>{t.label}</button>
        ))}
      </div>
      <ErrorBanner error={error} />

      {tab === 'characteristics' && (
        <>
          <div style={tableWrapStyle}>
            <table style={{ width: '100%', borderCollapse: 'collapse', minWidth: 860 }}>
              <thead><tr>{['Code', 'Name', 'Type', 'Unit', 'Method', 'Gauge type', 'Class', 'Description', 'Status', ''].map((h, i) => <th key={h} style={thStyle}>{h}{i === 0 && <RowCount count={chars.length} />}</th>)}</tr></thead>
              <tbody>
                {chars.length === 0 && <tr><td colSpan={10} style={{ ...tdStyle, textAlign: 'center', color: TEXT.muted }}>No characteristics yet.</td></tr>}
                {chars.map((c) => (
                  <tr key={c.id} style={{ opacity: c.is_active ? 1 : 0.55 }}>
                    <td style={{ ...tdStyle, fontWeight: 600 }}>{c.code}</td>
                    <td style={tdStyle}>{c.name}</td>
                    <td style={tdStyle}>{c.char_type === 'variable' ? 'Measured' : 'Pass/fail'}</td>
                    <td style={tdStyle}>{c.unit || '—'}</td>
                    <td style={tdStyle}>{c.method || '—'}</td>
                    <td style={tdStyle}>{c.gauge_type || '—'}</td>
                    <td style={tdStyle}><Pill text={c.classification} hex={SEVERITY_HEX[c.classification]} /></td>
                    <td style={tdStyle}>{c.description || '—'}</td>
                    <td style={tdStyle}>{c.is_active ? 'Active' : 'Retired'}</td>
                    <td style={{ ...tdStyle, whiteSpace: 'nowrap' }}>{canEdit && <>
                      <EditLink onClick={() => openEdit({ kind: 'characteristics', id: c.id, code: c.code, form: { name: c.name, unit: c.unit || '', method: c.method || '', gauge_type: c.gauge_type || '', classification: c.classification, description: c.description || '' } })} />
                      {!c.code.startsWith(STANDARD_PREFIX) && <Toggle active={c.is_active} onClick={() => toggle('characteristics', c.id, c.is_active)} />}
                    </>}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </>
      )}

      {tab === 'defect-codes' && (
        <>
          <div style={tableWrapStyle}>
            <table style={{ width: '100%', borderCollapse: 'collapse', minWidth: 600 }}>
              <thead><tr>{['Code', 'Name', 'Category', 'Status', ''].map((h, i) => <th key={h} style={thStyle}>{h}{i === 0 && <RowCount count={defects.length} />}</th>)}</tr></thead>
              <tbody>
                {defects.length === 0 && <tr><td colSpan={5} style={{ ...tdStyle, textAlign: 'center', color: TEXT.muted }}>No defect codes yet — results that fail need one.</td></tr>}
                {defects.map((d) => (
                  <tr key={d.id} style={{ opacity: d.is_active ? 1 : 0.55 }}>
                    <td style={{ ...tdStyle, fontWeight: 600 }}>{d.code}</td>
                    <td style={tdStyle}>{d.name}</td>
                    <td style={tdStyle}>{d.category}</td>
                    <td style={tdStyle}>{d.is_active ? 'Active' : 'Retired'}</td>
                    <td style={{ ...tdStyle, whiteSpace: 'nowrap' }}>{canEdit && <>
                      <EditLink onClick={() => openEdit({ kind: 'defect-codes', id: d.id, code: d.code, form: { name: d.name, category: d.category, description: d.description || '' } })} />
                      <Toggle active={d.is_active} onClick={() => toggle('defect-codes', d.id, d.is_active)} />
                    </>}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </>
      )}

      {tab === 'disposition-codes' && (
        <>
          <div style={tableWrapStyle}>
            <table style={{ width: '100%', borderCollapse: 'collapse', minWidth: 600 }}>
              <thead><tr>{['Code', 'Name', 'Acts as', 'Status', ''].map((h, i) => <th key={h} style={thStyle}>{h}{i === 0 && <RowCount count={dispositions.length} />}</th>)}</tr></thead>
              <tbody>
                {dispositions.map((d) => (
                  <tr key={d.id} style={{ opacity: d.is_active ? 1 : 0.55 }}>
                    <td style={{ ...tdStyle, fontWeight: 600 }}>{d.code}</td>
                    <td style={tdStyle}>{d.name}</td>
                    <td style={tdStyle}>{DISPOSITION_TYPE_LABELS[d.disposition_type] || d.disposition_type}</td>
                    <td style={tdStyle}>{d.is_active ? 'Active' : 'Retired'}</td>
                    <td style={{ ...tdStyle, whiteSpace: 'nowrap' }}>{canEdit && <>
                      <EditLink onClick={() => openEdit({ kind: 'disposition-codes', id: d.id, code: d.code, form: { name: d.name, description: d.description || '' } })} />
                      <Toggle active={d.is_active} onClick={() => toggle('disposition-codes', d.id, d.is_active)} />
                    </>}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </>
      )}

      {tab === 'sampling' && (
        <>
          <Section title="Sample size calculator" style={{ marginBottom: 16 }}>
            <div style={{ display: 'flex', flexWrap: 'wrap', gap: 12, alignItems: 'flex-end' }}>
              <div style={{ flex: '0 1 130px' }}><Field label="Lot size"><input type="number" min={1} style={inputStyle} value={calc.lot_size} onChange={(e) => setCalc({ ...calc, lot_size: e.target.value })} /></Field></div>
              <div style={{ flex: '0 1 110px' }}><Field label="AQL"><input style={inputStyle} value={calc.aql} onChange={(e) => setCalc({ ...calc, aql: e.target.value })} /></Field></div>
              <div style={{ flex: '0 1 120px' }}>
                <Field label="Level"><Select style={inputStyle} value={calc.level} onChange={(e) => setCalc({ ...calc, level: e.target.value })}><option>I</option><option>II</option><option>III</option></Select></Field>
              </div>
              <div style={{ flex: '0 1 140px' }}>
                <Field label="State"><Select style={inputStyle} value={calc.severity} onChange={(e) => setCalc({ ...calc, severity: e.target.value })}><option value="normal">Normal</option><option value="tightened">Tightened</option><option value="reduced">Reduced</option></Select></Field>
              </div>
              <button type="button" style={primaryBtnStyle} onClick={runCalc}>Calculate</button>
            </div>
            {calcResult && <p style={{ fontSize: 13, fontWeight: 600, color: TEXT.heading, margin: 0 }}>{calcResult}</p>}
          </Section>
          <div style={{ display: 'flex', gap: 10, alignItems: 'center', marginBottom: 10, flexWrap: 'wrap' }}>
            <span style={{ fontSize: 12, color: TEXT.muted }}>Single sampling plans (n / Ac / Re), arrows already resolved:</span>
            <Select style={{ ...inputStyle, width: 150 }} value={severity} onChange={(e) => setSeverity(e.target.value)}>
              <option value="normal">Normal (II-A)</option><option value="tightened">Tightened (II-B)</option><option value="reduced">Reduced (II-C)</option>
            </Select>
          </div>
          <div style={tableWrapStyle}>
            <table style={{ borderCollapse: 'collapse', minWidth: 900 }}>
              <thead><tr><th style={thStyle}>Code<RowCount count={letters.length} /></th>{aqls.map((a) => <th key={a} style={thStyle}>{a}</th>)}</tr></thead>
              <tbody>
                {letters.map((L) => (
                  <tr key={L}>
                    <td style={{ ...tdStyle, fontWeight: 700 }}>{L}</td>
                    {aqls.map((a) => {
                      const r = aqlRows.find((x) => x.code_letter === L && x.aql === a)
                      return <td key={a} style={{ ...tdStyle, fontSize: 11.5, whiteSpace: 'nowrap' }}>{r ? `${r.sample_size} / ${r.accept_number} / ${r.reject_number}` : '—'}</td>
                    })}
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </>
      )}
      {adding && canCreate && (
        <ActionSheet icon={ADD_META[adding].icon} title={ADD_META[adding].title} subtitle={ADD_META[adding].subtitle} onClose={() => setAdding(null)}
          onSubmit={submitAdd} busy={busy} error={addError} submitLabel="Add">
          {adding === 'characteristics' && (
            <>
              <div style={pair}>
                <div style={{ flex: '0 1 140px' }}><label style={sheetLabel}>Code <Req /></label><input style={sheetInput} value={charForm.code} onChange={(e) => setCharForm({ ...charForm, code: e.target.value })} autoFocus /></div>
                <div style={{ flex: '1 1 220px' }}><label style={sheetLabel}>Name <Req /></label><input style={sheetInput} value={charForm.name} onChange={(e) => setCharForm({ ...charForm, name: e.target.value })} /></div>
              </div>
              <div style={{ ...pair, ...sheetGap }}>
                <div style={half}>
                  <label style={sheetLabel}>Type</label>
                  <Select style={sheetInput} value={charForm.char_type} onChange={(e) => setCharForm({ ...charForm, char_type: e.target.value })}>
                    <option value="variable">Measured value</option><option value="attribute">Pass / fail</option>
                  </Select>
                </div>
                <div style={half}>
                  <label style={sheetLabel}>Class</label>
                  <Select style={sheetInput} value={charForm.classification} onChange={(e) => setCharForm({ ...charForm, classification: e.target.value })}>
                    <option value="critical">Critical</option><option value="major">Major</option><option value="minor">Minor</option>
                  </Select>
                </div>
              </div>
              <div style={{ ...pair, ...sheetGap }}>
                <div style={{ flex: '0 1 120px' }}><label style={sheetLabel}>Unit</label><input style={sheetInput} value={charForm.unit} onChange={(e) => setCharForm({ ...charForm, unit: e.target.value })} placeholder="mm" /></div>
                <div style={{ flex: '1 1 200px' }}><label style={sheetLabel}>Gauge type</label><input style={sheetInput} value={charForm.gauge_type} onChange={(e) => setCharForm({ ...charForm, gauge_type: e.target.value })} placeholder="Vernier, bore gauge…" /></div>
              </div>
              <label style={{ ...sheetLabel, ...sheetGap }}>Method <Optional /></label>
              <input style={sheetInput} value={charForm.method} onChange={(e) => setCharForm({ ...charForm, method: e.target.value })} />
              <label style={{ ...sheetLabel, ...sheetGap }}>Description / specification <Optional /></label>
              <input style={sheetInput} value={charForm.description} onChange={(e) => setCharForm({ ...charForm, description: e.target.value })} placeholder="e.g. As per drawing" />
            </>
          )}
          {adding === 'defect-codes' && (
            <>
              <div style={pair}>
                <div style={{ flex: '0 1 140px' }}><label style={sheetLabel}>Code <Req /></label><input style={sheetInput} value={defForm.code} onChange={(e) => setDefForm({ ...defForm, code: e.target.value })} autoFocus /></div>
                <div style={{ flex: '1 1 220px' }}><label style={sheetLabel}>Name <Req /></label><input style={sheetInput} value={defForm.name} onChange={(e) => setDefForm({ ...defForm, name: e.target.value })} /></div>
              </div>
              <label style={{ ...sheetLabel, ...sheetGap }}>Category</label>
              <Select style={sheetInput} value={defForm.category} onChange={(e) => setDefForm({ ...defForm, category: e.target.value })}>
                {DEFECT_CATEGORIES.map((c) => <option key={c} value={c}>{c}</option>)}
              </Select>
            </>
          )}
          {adding === 'disposition-codes' && (
            <>
              <div style={pair}>
                <div style={{ flex: '0 1 140px' }}><label style={sheetLabel}>Code <Req /></label><input style={sheetInput} value={dispForm.code} onChange={(e) => setDispForm({ ...dispForm, code: e.target.value })} autoFocus /></div>
                <div style={{ flex: '1 1 220px' }}><label style={sheetLabel}>Name <Req /></label><input style={sheetInput} value={dispForm.name} onChange={(e) => setDispForm({ ...dispForm, name: e.target.value })} /></div>
              </div>
              <label style={{ ...sheetLabel, ...sheetGap }}>Acts as</label>
              <Select style={sheetInput} value={dispForm.disposition_type} onChange={(e) => setDispForm({ ...dispForm, disposition_type: e.target.value })}>
                {Object.entries(DISPOSITION_TYPE_LABELS).map(([v, l]) => <option key={v} value={v}>{l}</option>)}
              </Select>
              <p style={sheetHint}>&ldquo;Acts as&rdquo; decides who must approve it and what happens to the Blocked stock.</p>
            </>
          )}
        </ActionSheet>
      )}
      {editing && canEdit && (() => {
        const std = editing.kind === 'characteristics' && editing.code.startsWith(STANDARD_PREFIX)
        const set = (patch: Record<string, string>) => setEditing({ ...editing, form: { ...editing.form, ...patch } } as EditState)
        const f = editing.form as Record<string, string>
        return (
          <ActionSheet icon="edit" title={`Edit ${editing.code}`} subtitle={editing.kind === 'characteristics' ? 'Inspection characteristic' : editing.kind === 'defect-codes' ? 'Defect code' : 'Disposition code'}
            onClose={() => { if (!busy) setEditing(null) }} onSubmit={saveEdit} busy={busy} error={addError} submitLabel="Save changes">
            <label style={sheetLabel}>Name <Req /></label>
            <input style={sheetInput} value={f.name} disabled={std} onChange={(e) => set({ name: e.target.value })} autoFocus={!std} />
            {std && <p style={sheetHint}>A parameter of the standard incoming checklist (F/STR/01): its code and name stay; you can change the specification, method and unit.</p>}
            {editing.kind === 'characteristics' && (
              <>
                <div style={{ ...pair, ...sheetGap }}>
                  <div style={half}>
                    <label style={sheetLabel}>Class</label>
                    <Select style={sheetInput} value={f.classification} disabled={std} onChange={(e) => set({ classification: e.target.value })}>
                      <option value="critical">Critical</option><option value="major">Major</option><option value="minor">Minor</option>
                    </Select>
                  </div>
                  <div style={{ flex: '0 1 120px' }}><label style={sheetLabel}>Unit</label><input style={sheetInput} value={f.unit} onChange={(e) => set({ unit: e.target.value })} /></div>
                </div>
                <label style={{ ...sheetLabel, ...sheetGap }}>Gauge type <Optional /></label>
                <input style={sheetInput} value={f.gauge_type} disabled={std} onChange={(e) => set({ gauge_type: e.target.value })} />
                <label style={{ ...sheetLabel, ...sheetGap }}>Method <Optional /></label>
                <input style={sheetInput} value={f.method} onChange={(e) => set({ method: e.target.value })} />
                <p style={sheetHint}>The type (measured / pass-fail) can&apos;t change — checklists already use it. Lots already created keep the values they were created with.</p>
              </>
            )}
            {editing.kind === 'defect-codes' && (
              <>
                <label style={{ ...sheetLabel, ...sheetGap }}>Category</label>
                <Select style={sheetInput} value={f.category} onChange={(e) => set({ category: e.target.value })}>
                  {DEFECT_CATEGORIES.map((c) => <option key={c} value={c}>{c}</option>)}
                </Select>
              </>
            )}
            {editing.kind === 'disposition-codes' && <p style={sheetHint}>&ldquo;Acts as&rdquo; can&apos;t change — open NCRs rely on it. Retire the code and add a new one instead.</p>}
            <label style={{ ...sheetLabel, ...sheetGap }}>{editing.kind === 'characteristics' ? 'Description / specification' : 'Description'} <Optional /></label>
            <textarea style={{ ...sheetInput, minHeight: 60 }} value={f.description} onChange={(e) => set({ description: e.target.value })} />
          </ActionSheet>
        )
      })()}
    </div>
  )
}
