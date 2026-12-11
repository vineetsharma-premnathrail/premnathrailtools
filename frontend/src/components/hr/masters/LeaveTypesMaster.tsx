'use client'

import { useEffect, useMemo, useState } from 'react'
import { hrApi } from '@/lib/api'
import { HrLeaveType } from '@/types'
import { TEXT } from '@/lib/theme'
import { SheetSection, SheetIcon, Req, SHEET, sheetBtn, sheetInput, sheetLabel } from '@/components/shared/FormSheet'
import ConfirmDialog from '@/components/erp/ConfirmDialog'
import { hrRecordActionsApi } from '@/lib/hrRecordActionsApi'
import { extractErrorMessages } from '@/lib/validation'
import { useCan } from '@/lib/permissions'
import {
  sectionStyle, tableWrapStyle, thStyle, tdStyle, linkActionStyle, mutedActionStyle, dangerActionStyle,
  ErrorBanner, Modal, MasterToolbar,
} from './masterUi'
import { RowCount } from '@/components/shared/ui'

// 2026-12-04 (owner): the company uses one leave type, "Paid Leave". Every type
// is paid and has no per-type rules, so the form keeps code, name, annual
// quota, half days and order only (the server ignores anything else).
type Form = {
  id: number | null
  code: string
  name: string
  annual_quota: string
  allow_half_day: boolean
  sort_order: string
}
const EMPTY: Form = { id: null, code: '', name: '', annual_quota: '0', allow_half_day: true, sort_order: '0' }

function num(v: string | number | null | undefined) {
  const n = Number(v || 0)
  return Number.isInteger(n) ? String(n) : n.toFixed(1)
}
const decimalOnly = (v: string) => v.replace(/[^0-9.]/g, '').replace(/(\..*)\./g, '$1')
const intOnly = (v: string) => v.replace(/[^0-9]/g, '')

function Check({ label, checked, onChange, hint }: { label: string; checked: boolean; onChange: (v: boolean) => void; hint?: string }) {
  return (
    <label style={{ display: 'flex', alignItems: 'flex-start', gap: 8, fontSize: 13, color: TEXT.secondary, cursor: 'pointer', flex: '1 1 200px' }}>
      <input type="checkbox" checked={checked} onChange={(e) => onChange(e.target.checked)} style={{ marginTop: 3 }} />
      <span>{label}{hint && <span style={{ display: 'block', fontSize: 11.5, color: TEXT.muted }}>{hint}</span>}</span>
    </label>
  )
}

export default function LeaveTypesMaster() {
  const { can, canDelete } = useCan()
  const [rows, setRows] = useState<HrLeaveType[]>([])
  const [loading, setLoading] = useState(true)
  const [loadError, setLoadError] = useState('')
  const [search, setSearch] = useState('')
  const [showInactive, setShowInactive] = useState(true)
  const [form, setForm] = useState<Form | null>(null)
  const [saving, setSaving] = useState(false)
  const [formErrors, setFormErrors] = useState<string[]>([])
  const [toggleTarget, setToggleTarget] = useState<HrLeaveType | null>(null)
  const [deleteTarget, setDeleteTarget] = useState<HrLeaveType | null>(null)
  const [actionErrors, setActionErrors] = useState<string[]>([])

  const load = async () => {
    setLoading(true)
    try {
      setRows(await hrApi.listLeaveTypes({ include_inactive: true }))
      setLoadError('')
    } catch (err) {
      setLoadError(extractErrorMessages(err, "Couldn't load leave types.").join(' '))
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => { load() }, [])

  const visible = useMemo(() => {
    const q = search.trim().toLowerCase()
    return rows.filter((r) => (showInactive || r.is_active) && (!q || r.name.toLowerCase().includes(q) || r.code.toLowerCase().includes(q)))
  }, [rows, search, showInactive])

  const openEdit = (r?: HrLeaveType) => {
    setFormErrors([])
    setForm(r ? {
      id: r.id, code: r.code, name: r.name, annual_quota: num(r.annual_quota), allow_half_day: r.allow_half_day,
      sort_order: String(r.sort_order),
    } : { ...EMPTY, sort_order: String((rows.reduce((m, t) => Math.max(m, t.sort_order), 0) || 0) + 1) })
  }

  const save = async () => {
    if (!form) return
    const problems: string[] = []
    if (!form.code.trim()) problems.push('Code is required (e.g. "PL").')
    if (!form.name.trim()) problems.push('Name is required (e.g. "Paid Leave").')
    const quota = Number(form.annual_quota || 0)
    if (Number.isNaN(quota) || quota < 0 || quota > 365 || (quota * 2) % 1 !== 0) problems.push('Annual quota must be 0–365 in steps of 0.5.')
    if (problems.length) { setFormErrors(problems); return }
    setSaving(true)
    setFormErrors([])
    const payload = {
      code: form.code.trim().toUpperCase(), name: form.name.trim(), annual_quota: quota,
      allow_half_day: form.allow_half_day, sort_order: Number(form.sort_order || 0),
    }
    try {
      if (form.id) await hrApi.updateLeaveType(form.id, payload)
      else await hrApi.createLeaveType(payload)
      setForm(null)
      load()
    } catch (err) {
      setFormErrors(extractErrorMessages(err, "Couldn't save the leave type."))
    } finally {
      setSaving(false)
    }
  }

  // Delete only when never used; the server says why otherwise (then deactivate instead).
  const doDelete = async () => {
    if (!deleteTarget) return
    const t = deleteTarget
    setDeleteTarget(null)
    try {
      await hrRecordActionsApi.deleteLeaveType(t.id)
      load()
    } catch (err) {
      setActionErrors(extractErrorMessages(err, "Couldn't delete the leave type."))
    }
  }

  const doToggle = async () => {
    if (!toggleTarget) return
    const t = toggleTarget
    setToggleTarget(null)
    try {
      await hrApi.updateLeaveType(t.id, { is_active: !t.is_active })
      load()
    } catch (err) {
      setActionErrors(extractErrorMessages(err, "Couldn't change the leave type's status."))
    }
  }

  return (
    <div data-tour="hr-mst-lt-section" style={sectionStyle}>
      <div style={{ marginBottom: 14 }}>
        <h3 style={{ fontSize: 15, fontWeight: 700, color: TEXT.heading, margin: '0 0 4px' }}>Leave Types</h3>
        <p style={{ fontSize: 12.5, color: TEXT.muted, margin: 0 }}>
          The company uses one leave type, Paid Leave. Its annual quota is what &quot;Allot year&quot; on the Leave page gives each active employee.
        </p>
      </div>

      <MasterToolbar search={search} onSearch={setSearch} showInactive={showInactive} onToggleInactive={setShowInactive} addLabel="Add Leave Type" onAdd={can('hr', 'masters', 'create') ? () => openEdit() : undefined} placeholder="Search code or name…" />

      <ErrorBanner errors={loadError} />
      <ErrorBanner errors={actionErrors} />
      <ConfirmDialog
        open={!!deleteTarget}
        title={`Delete ${deleteTarget ? `${deleteTarget.code} — ${deleteTarget.name}` : 'this leave type'}?`}
        message={`"${deleteTarget?.name ?? ''}" is removed for good. Only a leave type with no balances allotted and no leave applied can be deleted — otherwise deactivate it.`}
        confirmLabel="Delete"
        danger
        onConfirm={doDelete}
        onCancel={() => setDeleteTarget(null)}
      />
      <ConfirmDialog
        open={!!toggleTarget}
        title={toggleTarget?.is_active ? 'Deactivate this leave type?' : 'Reactivate this leave type?'}
        message={toggleTarget?.is_active
          ? `Employees can no longer apply for "${toggleTarget?.name}" and it is skipped when allotting a year. Existing balances and requests are kept.`
          : `"${toggleTarget?.name}" will be available to apply for again.`}
        confirmLabel={toggleTarget?.is_active ? 'Deactivate' : 'Reactivate'}
        danger={!!toggleTarget?.is_active}
        onConfirm={doToggle}
        onCancel={() => setToggleTarget(null)}
      />

      <Modal open={!!form} icon={form?.id ? 'edit' : 'plus'} title={form?.id ? 'Edit Leave Type' : 'Add Leave Type'}
        subtitle="Annual quota and whether half days may be taken." onClose={() => setForm(null)} busy={saving} width={620}
        footer={<>
          <button type="button" data-tour="hr-mst-lt-cancel-btn" onClick={() => setForm(null)} disabled={saving} style={sheetBtn('secondary', SHEET.INK, saving)}>Cancel</button>
          <button type="button" data-tour="hr-mst-lt-save-btn" onClick={save} disabled={saving} style={sheetBtn('primary', SHEET.BLUE, saving)}><SheetIcon name="check" size={16} />{saving ? 'Saving…' : 'Save Leave Type'}</button>
        </>}>
        {form && (
          <>
            <ErrorBanner errors={formErrors} />
            <SheetSection icon="tag" title="Leave Type">
            <div style={{ display: 'flex', gap: 12, flexWrap: 'wrap', marginBottom: 14 }}>
              <div data-tour="hr-mst-lt-code" style={{ flex: '0 1 100px', minWidth: 90 }}>
                <label style={sheetLabel}>Code <Req /></label>
                <input style={sheetInput} value={form.code} onChange={(e) => setForm({ ...form, code: e.target.value.toUpperCase() })} placeholder="CL" maxLength={20} />
              </div>
              <div data-tour="hr-mst-lt-name" style={{ flex: '1 1 200px', maxWidth: 300 }}>
                <label style={sheetLabel}>Name <Req /></label>
                <input style={sheetInput} value={form.name} onChange={(e) => setForm({ ...form, name: e.target.value })} placeholder="Casual Leave" />
              </div>
              <div data-tour="hr-mst-lt-quota" style={{ flex: '0 1 120px', minWidth: 110 }}>
                <label style={sheetLabel}>Annual quota</label>
                <input style={sheetInput} inputMode="decimal" value={form.annual_quota} onChange={(e) => setForm({ ...form, annual_quota: decimalOnly(e.target.value) })} />
              </div>
              <div data-tour="hr-mst-lt-order" style={{ flex: '0 1 90px', minWidth: 80 }}>
                <label style={sheetLabel}>Order</label>
                <input style={sheetInput} inputMode="numeric" value={form.sort_order} onChange={(e) => setForm({ ...form, sort_order: intOnly(e.target.value) })} />
              </div>
            </div>
            </SheetSection>

            <SheetSection icon="shield" title="Policy">
            <div data-tour="hr-mst-lt-flags" style={{ display: 'flex', gap: 12, flexWrap: 'wrap', marginBottom: 6 }}>
              <Check label="Half days allowed" hint="Employees may apply for the first or second half of a day" checked={form.allow_half_day} onChange={(v) => setForm({ ...form, allow_half_day: v })} />
            </div>
            </SheetSection>
          </>
        )}
      </Modal>

      <div data-tour="hr-mst-lt-table" style={tableWrapStyle}>
        <table style={{ width: '100%', borderCollapse: 'collapse', minWidth: 560 }}>
          <thead>
            <tr>{['Code', 'Name', 'Quota / yr', 'Half days', ''].map((h, hi) => <th key={h || 'actions'} style={thStyle}>{h}{hi === 0 && <RowCount count={visible.length} />}</th>)}</tr>
          </thead>
          <tbody>
            {loading && <tr><td colSpan={5} style={{ ...tdStyle, textAlign: 'center', color: TEXT.muted, padding: 24 }}>Loading…</td></tr>}
            {!loading && visible.length === 0 && (
              <tr><td colSpan={5} style={{ ...tdStyle, textAlign: 'center', color: TEXT.muted, padding: 24 }}>
                {rows.length === 0 ? 'No leave types yet. Add Paid Leave to get started.' : 'No leave types match your search.'}
              </td></tr>
            )}
            {!loading && visible.map((r) => (
              <tr key={r.id} style={{ opacity: r.is_active ? 1 : 0.65 }}>
                <td style={{ ...tdStyle, fontWeight: 600 }}>{r.code}</td>
                <td style={tdStyle}>{r.name}{!r.is_active && <span style={{ fontSize: 12, color: TEXT.muted }}> (not in use)</span>}</td>
                <td style={tdStyle}>{num(r.annual_quota)}</td>
                <td style={tdStyle}>{r.allow_half_day ? 'Allowed' : 'Full days only'}</td>
                <td style={{ ...tdStyle, textAlign: 'right', whiteSpace: 'nowrap' }}>
                  <span data-tour="hr-mst-lt-row-actions" style={{ display: 'inline-flex', gap: 14 }}>
                    {can('hr', 'masters', 'edit') && <button type="button" style={linkActionStyle} onClick={() => openEdit(r)}>Edit</button>}
                    {can('hr', 'masters', 'edit') && <button type="button" style={mutedActionStyle} onClick={() => setToggleTarget(r)}>{r.is_active ? 'Deactivate' : 'Activate'}</button>}
                    {canDelete('hr', 'masters', null) && <button type="button" style={dangerActionStyle} onClick={() => setDeleteTarget(r)}>Delete</button>}
                  </span>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  )
}
