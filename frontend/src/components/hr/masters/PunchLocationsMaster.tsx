'use client'

import Select from '@/components/shared/Select'
import { useCallback, useEffect, useMemo, useState } from 'react'
import { hrApi } from '@/lib/api'
import { HrLookups, HrPunchLocation } from '@/types'
import { TEXT } from '@/lib/theme'
import { SheetSection, SheetIcon, Req, SHEET, sheetBtn, sheetInput, sheetLabel, sheetHint } from '@/components/shared/FormSheet'
import ConfirmDialog from '@/components/erp/ConfirmDialog'
import { hrRecordActionsApi } from '@/lib/hrRecordActionsApi'
import MessageDialog from '@/components/erp/MessageDialog'
import { extractErrorMessages } from '@/lib/validation'
import { useCan } from '@/lib/permissions'
import { sectionStyle, tableWrapStyle, thStyle, tdStyle, linkActionStyle, mutedActionStyle, dangerActionStyle, ErrorBanner, ActiveBadge, Modal, MasterToolbar } from './masterUi'
import { RowCount } from '@/components/shared/ui'
import LocationMapPicker from '@/components/shared/LocationMapPicker'

type Form = { id: number | null; name: string; branch_id: string; latitude: string; longitude: string; radius_m: string; is_active: boolean }
const EMPTY: Form = { id: null, name: '', branch_id: '', latitude: '', longitude: '', radius_m: '200', is_active: true }

/** HR › Masters › Punch Locations: where a phone check-in counts at once.
 *  Within the radius = counts; outside every location = the employee gives a
 *  reason and the reporting manager approves. Sites added from the employee
 *  form appear here too; give them a map position to use them for punches. */
export default function PunchLocationsMaster() {
  const { can, canDelete } = useCan()
  const [rows, setRows] = useState<HrPunchLocation[]>([])
  const [lookups, setLookups] = useState<HrLookups | null>(null)
  const [loading, setLoading] = useState(true)
  const [loadError, setLoadError] = useState<string[]>([])
  const [search, setSearch] = useState('')
  const [showInactive, setShowInactive] = useState(true)
  const [form, setForm] = useState<Form | null>(null)
  const [saving, setSaving] = useState(false)
  const [formErrors, setFormErrors] = useState<string[]>([])
  const [toggleTarget, setToggleTarget] = useState<HrPunchLocation | null>(null)
  const [deleteTarget, setDeleteTarget] = useState<HrPunchLocation | null>(null)
  const [actionErrors, setActionErrors] = useState<string[]>([])
  const [locating, setLocating] = useState(false)
  const [locateNote, setLocateNote] = useState<{ ok: boolean; text: string } | null>(null)

  const load = useCallback(async () => {
    setLoading(true)
    try {
      const [list, lk] = await Promise.all([hrApi.listPunchLocations(), hrApi.getLookups()])
      setRows(list)
      setLookups(lk)
      setLoadError([])
    } catch (err) {
      setLoadError(extractErrorMessages(err, 'Could not load the punch locations.'))
    } finally {
      setLoading(false)
    }
  }, [])

  useEffect(() => { load() }, [load])

  const visible = useMemo(() => {
    const q = search.trim().toLowerCase()
    return rows.filter((r) => (showInactive || r.is_active) && (!q || r.name.toLowerCase().includes(q) || (r.branch_name || '').toLowerCase().includes(q)))
  }, [rows, search, showInactive])

  const openEdit = (r?: HrPunchLocation) => {
    setFormErrors([])
    setLocateNote(null)
    setForm(r ? {
      id: r.id, name: r.name, branch_id: r.branch_id ? String(r.branch_id) : '', latitude: r.latitude != null ? String(r.latitude) : '',
      longitude: r.longitude != null ? String(r.longitude) : '', radius_m: String(r.radius_m || 200), is_active: r.is_active,
    } : { ...EMPTY })
  }

  // Google Maps "28.6139, 77.2090" pasted into the latitude box fills both.
  const onLatitude = (v: string) => {
    if (!form) return
    const m = v.match(/^\s*(-?\d+(?:\.\d+)?)\s*,\s*(-?\d+(?:\.\d+)?)\s*$/)
    if (m) setForm({ ...form, latitude: m[1], longitude: m[2] })
    else setForm({ ...form, latitude: v.replace(/[^0-9.-]/g, '') })
  }

  // HR standing at the place: read this device's position into the form.
  const useMyLocation = () => {
    if (typeof navigator === 'undefined' || !('geolocation' in navigator)) {
      setLocateNote({ ok: false, text: 'This browser cannot read location. Pick the spot on the map instead.' })
      return
    }
    setLocating(true); setLocateNote(null)
    navigator.geolocation.getCurrentPosition(
      (pos) => {
        setLocating(false)
        const lat = Math.round(pos.coords.latitude * 1e7) / 1e7
        const lng = Math.round(pos.coords.longitude * 1e7) / 1e7
        setForm((f) => (f ? { ...f, latitude: String(lat), longitude: String(lng) } : f))
        const acc = Math.round(pos.coords.accuracy)
        setLocateNote(acc > 50
          ? { ok: false, text: `Position filled, but only accurate to about ${acc} m (a laptop usually guesses from Wi-Fi). Check the pin on the map and drag it to the right spot.` }
          : { ok: true, text: `Position filled (accurate to about ${acc} m). Check the pin on the map.` })
      },
      (err) => {
        setLocating(false)
        setLocateNote({
          ok: false,
          text: err.code === err.PERMISSION_DENIED
            ? 'Location is blocked for this site. Tap the lock icon next to the web address › Site settings › Location › Allow, then press the button again — or pick the spot on the map.'
            : 'Could not read the location. Turn on location (GPS) and try again, or pick the spot on the map.',
        })
      },
      { enableHighAccuracy: true, timeout: 20000, maximumAge: 0 },
    )
  }

  const save = async () => {
    if (!form) return
    const problems: string[] = []
    const lat = Number(form.latitude)
    const lng = Number(form.longitude)
    const radius = Number(form.radius_m || 200)
    if (!form.name.trim()) problems.push('Enter the location name (e.g. Plant 1 main gate, Customer yard Nagpur).')
    if (form.latitude === '' || Number.isNaN(lat) || lat < -90 || lat > 90) problems.push('Latitude must be a number between -90 and 90 (e.g. 28.6139). In Google Maps, long-press the spot and copy the two numbers shown.')
    if (form.longitude === '' || Number.isNaN(lng) || lng < -180 || lng > 180) problems.push('Longitude must be a number between -180 and 180 (e.g. 77.2090).')
    if (Number.isNaN(radius) || radius < 20 || radius > 5000) problems.push('Allowed distance must be between 20 and 5000 metres.')
    if (problems.length) { setFormErrors(problems); return }
    setSaving(true); setFormErrors([])
    const payload = { name: form.name.trim(), branch_id: form.branch_id ? Number(form.branch_id) : null, latitude: lat, longitude: lng, radius_m: radius }
    try {
      if (form.id) await hrApi.updatePunchLocation(form.id, { ...payload, is_active: form.is_active })
      else await hrApi.createPunchLocation(payload)
      setForm(null)
      load()
    } catch (err) {
      setFormErrors(extractErrorMessages(err, 'The punch location could not be saved.'))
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
      await hrRecordActionsApi.deletePunchLocation(t.id)
      load()
    } catch (err) {
      setActionErrors(extractErrorMessages(err, "Couldn't delete the location."))
    }
  }

  const doToggle = async () => {
    if (!toggleTarget) return
    const t = toggleTarget
    setToggleTarget(null)
    try {
      await hrApi.updatePunchLocation(t.id, { is_active: !t.is_active })
      load()
    } catch (err) {
      setActionErrors(extractErrorMessages(err, "Couldn't change the location's status."))
    }
  }

  return (
    <div data-tour="hr-mst-punchloc-section" style={sectionStyle}>
      <div style={{ marginBottom: 14 }}>
        <h3 style={{ fontSize: 15, fontWeight: 700, color: TEXT.heading, margin: '0 0 4px' }}>Punch Locations</h3>
        <p style={{ fontSize: 12.5, color: TEXT.muted, margin: 0 }}>
          Places where a phone check-in counts at once (My HR › Attendance). Within the allowed distance of any active location the punch counts; farther away the employee gives a reason and the reporting manager approves it.
        </p>
      </div>

      <MasterToolbar search={search} onSearch={setSearch} showInactive={showInactive} onToggleInactive={setShowInactive} addLabel="Add Location"
        onAdd={can('hr', 'masters', 'create') ? () => openEdit() : undefined} placeholder="Search location or plant…" />

      <ErrorBanner errors={loadError} />
      <MessageDialog open={actionErrors.length > 0} variant="error" title="Action Not Completed" message={actionErrors} onClose={() => setActionErrors([])} />
      <ConfirmDialog
        open={!!deleteTarget}
        title={`Delete ${deleteTarget?.name ?? 'this location'}?`}
        message={`"${deleteTarget?.name ?? ''}" is removed for good. Only a location no employee works at and no punch was recorded at can be deleted — otherwise deactivate it.`}
        confirmLabel="Delete"
        danger
        onConfirm={doDelete}
        onCancel={() => setDeleteTarget(null)}
      />
      <ConfirmDialog
        open={!!toggleTarget}
        title={toggleTarget?.is_active ? 'Deactivate this location?' : 'Reactivate this location?'}
        message={toggleTarget?.is_active
          ? `Phone punches at "${toggleTarget?.name}" will no longer count at once — they will need the manager's approval.`
          : `Phone punches at "${toggleTarget?.name}" will count at once again.`}
        confirmLabel={toggleTarget?.is_active ? 'Deactivate' : 'Reactivate'}
        danger={!!toggleTarget?.is_active}
        onConfirm={doToggle}
        onCancel={() => setToggleTarget(null)}
      />

      <Modal open={!!form} width={640} icon={form?.id ? 'edit' : 'location'} title={form?.id ? 'Edit Punch Location' : 'Add Punch Location'}
        subtitle="A phone check-in within the allowed distance of this point counts at once." onClose={() => setForm(null)} busy={saving}
        footer={<>
          <button type="button" onClick={() => setForm(null)} disabled={saving} style={sheetBtn('secondary', SHEET.INK, saving)}>Cancel</button>
          <button type="button" data-tour="hr-mst-punchloc-save-btn" onClick={save} disabled={saving} style={sheetBtn('primary', SHEET.BLUE, saving)}><SheetIcon name="check" size={16} />{saving ? 'Saving…' : 'Save Location'}</button>
        </>}>
        {form && (
          <>
            <ErrorBanner errors={formErrors} />
            <SheetSection icon="tag" title="Location">
              <div style={{ display: 'flex', gap: 12, flexWrap: 'wrap' }}>
                <div style={{ flex: '1 1 220px' }}>
                  <label style={sheetLabel}>Name <Req /></label>
                  <input style={sheetInput} value={form.name} maxLength={150} onChange={(e) => setForm({ ...form, name: e.target.value })} placeholder="Plant 1 main gate" />
                </div>
                <div style={{ flex: '1 1 200px' }}>
                  <label style={sheetLabel}>Plant</label>
                  <Select style={sheetInput} value={form.branch_id} onChange={(e) => setForm({ ...form, branch_id: e.target.value })}>
                    <option value="">— No plant (customer site) —</option>
                    {(lookups?.branches || []).map((b) => <option key={b.id} value={b.id}>{b.name}</option>)}
                  </Select>
                </div>
              </div>
            </SheetSection>
            <SheetSection icon="location" title="Map position">
              <div style={{ display: 'flex', alignItems: 'center', gap: 10, flexWrap: 'wrap', marginBottom: 10 }}>
                <button type="button" onClick={useMyLocation} disabled={locating || saving} style={sheetBtn('secondary', SHEET.INK, locating || saving)}>
                  <SheetIcon name="location" size={16} />{locating ? 'Reading location…' : 'Use my current location'}
                </button>
                <span style={{ fontSize: 12.5, color: TEXT.muted }}>or click the map / drag the pin</span>
              </div>
              {locateNote && (
                <p role="status" style={{ fontSize: 12.5, margin: '0 0 10px', color: locateNote.ok ? '#15803D' : '#B45309' }}>{locateNote.text}</p>
              )}
              <div style={{ marginBottom: 12 }}>
                <LocationMapPicker
                  latitude={form.latitude === '' ? null : Number(form.latitude)}
                  longitude={form.longitude === '' ? null : Number(form.longitude)}
                  radiusM={Number(form.radius_m) || 200}
                  onPick={(lat, lng) => { setLocateNote(null); setForm((f) => (f ? { ...f, latitude: String(lat), longitude: String(lng) } : f)) }}
                />
              </div>
              <div style={{ display: 'flex', gap: 12, flexWrap: 'wrap' }}>
                <div style={{ flex: '1 1 150px' }}>
                  <label style={sheetLabel}>Latitude <Req /></label>
                  <input style={sheetInput} inputMode="decimal" value={form.latitude} onChange={(e) => onLatitude(e.target.value)} placeholder="28.6139" />
                </div>
                <div style={{ flex: '1 1 150px' }}>
                  <label style={sheetLabel}>Longitude <Req /></label>
                  <input style={sheetInput} inputMode="decimal" value={form.longitude} onChange={(e) => setForm({ ...form, longitude: e.target.value.replace(/[^0-9.-]/g, '') })} placeholder="77.2090" />
                </div>
                <div style={{ flex: '0 1 150px' }}>
                  <label style={sheetLabel}>Allowed distance (m) <Req /></label>
                  <input style={sheetInput} inputMode="numeric" value={form.radius_m} onChange={(e) => setForm({ ...form, radius_m: e.target.value.replace(/[^0-9]/g, '') })} />
                </div>
              </div>
              <p style={{ ...sheetHint, margin: '8px 0 0' }}>
                The circle on the map is the allowed distance. You can also paste &quot;28.6139, 77.2090&quot; from Google Maps into Latitude to fill both boxes. 200 m suits most plants; use more for a large yard.
                {form.latitude && form.longitude && <> {' '}<a href={`https://www.google.com/maps?q=${form.latitude},${form.longitude}`} target="_blank" rel="noopener noreferrer" style={{ color: '#FF6A2A', fontWeight: 600 }}>Check on map</a></>}
              </p>
            </SheetSection>
            {form.id && (
              <SheetSection icon="check" title="Status">
                <label style={{ display: 'flex', alignItems: 'center', gap: 8, fontSize: 13, color: SHEET.BODY, cursor: 'pointer' }}>
                  <input type="checkbox" checked={form.is_active} onChange={(e) => setForm({ ...form, is_active: e.target.checked })} /> Active
                </label>
              </SheetSection>
            )}
          </>
        )}
      </Modal>

      <div data-tour="hr-mst-punchloc-table" style={tableWrapStyle}>
        <table style={{ width: '100%', borderCollapse: 'collapse', minWidth: 760 }}>
          <thead>
            <tr>{['Location', 'Plant', 'Map position', 'Allowed distance', 'Employees', 'Status', ''].map((h, hi) => <th key={h} style={thStyle}>{h}{hi === 0 && <RowCount count={visible.length} />}</th>)}</tr>
          </thead>
          <tbody>
            {loading && <tr><td colSpan={7} style={{ ...tdStyle, textAlign: 'center', color: TEXT.muted, padding: 24 }}>Loading…</td></tr>}
            {!loading && visible.length === 0 && (
              <tr><td colSpan={7} style={{ ...tdStyle, textAlign: 'center', color: TEXT.muted, padding: 24 }}>
                {rows.length === 0 ? 'No punch locations yet. Until one is added, every phone punch needs the manager’s approval.' : 'No locations match your search.'}
              </td></tr>
            )}
            {!loading && visible.map((r) => (
              <tr key={r.id} style={{ opacity: r.is_active ? 1 : 0.65 }}>
                <td style={{ ...tdStyle, fontWeight: 600 }}>{r.name}</td>
                <td style={{ ...tdStyle, color: TEXT.secondary }}>{r.branch_name || '—'}</td>
                <td style={tdStyle}>
                  {r.map_url
                    ? <a href={r.map_url} target="_blank" rel="noopener noreferrer" style={{ color: '#FF6A2A', fontWeight: 600 }}>{r.latitude?.toFixed(5)}, {r.longitude?.toFixed(5)}</a>
                    : <span style={{ color: '#B45309' }}>Not set — punches here need approval</span>}
                </td>
                <td style={{ ...tdStyle, color: TEXT.secondary }}>{r.radius_m} m</td>
                <td style={{ ...tdStyle, color: TEXT.secondary }}>{r.employees}</td>
                <td style={tdStyle}><ActiveBadge active={r.is_active} /></td>
                <td style={{ ...tdStyle, textAlign: 'right', whiteSpace: 'nowrap' }}>
                  <span style={{ display: 'inline-flex', gap: 14 }}>
                    {can('hr', 'masters', 'edit') && <button type="button" style={linkActionStyle} onClick={() => openEdit(r)}>{r.map_url ? 'Edit' : 'Set position'}</button>}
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
