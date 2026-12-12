'use client'

import { useCallback, useEffect, useRef, useState } from 'react'
import Select from '@/components/shared/Select'
import { hrApi, hrBiometricApi } from '@/lib/api'
import SearchableSelect from '@/components/erp/SearchableSelect'
import { extractErrorMessages } from '@/lib/validation'
import { secondaryBtnStyle, primaryBtnStyle, RowCount } from '@/components/shared/ui'
import { SheetSection, SheetIcon, SHEET, sheetBtn, sheetInput, sheetLabel, sheetHint } from '@/components/shared/FormSheet'
import { TEXT } from '@/lib/theme'
import { Banner, Pill, PortalModal, h3, hint, sectionStyle, tableWrap, td, th } from '@/components/hr/hcmUi'
import ConfirmDialog from '@/components/erp/ConfirmDialog'
import { useCan } from '@/lib/permissions'
import { hrRecordActionsApi } from '@/lib/hrRecordActionsApi'

type Test = { result: 'passed' | 'failed' | 'waiting'; seconds?: number; at: string; picked_up?: boolean } | null
type Device = {
  id: number; serial_no: string; name: string | null; direction: 'in' | 'out' | 'both'; is_active: boolean
  first_seen_at: string | null; last_seen_at: string | null; last_punch_upload_at: string | null; last_ip: string | null; approved: boolean
  state: 'online' | 'offline' | 'never' | 'switched_off'; seconds_since_seen: number | null; test: Test
}
type Status = { server_address: string; online_window_seconds: number; test_timeout_seconds: number; devices: Device[] }
type Code = {
  code: string; serial_no: string; device_id: number | null; device_name: string; machine_name: string | null; punches: number; last_punch: string | null
  employee: { name: string; employee_code: string | null } | null
}
type Person = { profile_id: number; user_id?: number | null; employee_code?: string | null; name: string; is_active: boolean }

const STATE: Record<Device['state'], { label: string; hex: string }> = {
  online: { label: 'Connected', hex: '#16A34A' },
  offline: { label: 'Not connected', hex: '#DC2626' },
  never: { label: 'Never connected', hex: '#64748B' },
  switched_off: { label: 'Switched off', hex: '#64748B' },
}
const DIRECTION_LABEL = { in: 'In only', out: 'Out only', both: 'In and out' }

function ago(sec: number | null) {
  if (sec == null) return 'never'
  if (sec < 60) return `${sec} sec ago`
  if (sec < 3600) return `${Math.floor(sec / 60)} min ago`
  if (sec < 86400) return `${Math.floor(sec / 3600)} hr ago`
  return `${Math.floor(sec / 86400)} day(s) ago`
}
function when(iso: string | null) {
  if (!iso) return '—'
  return new Date(iso).toLocaleString('en-IN', { day: '2-digit', month: 'short', hour: '2-digit', minute: '2-digit' })
}

function TestLine({ d }: { d: Device }) {
  const t = d.test
  if (!t) return null
  if (t.result === 'passed') return <span style={{ color: '#166534' }}>Connection check passed — the machine answered in {t.seconds} sec.</span>
  if (t.result === 'waiting') return <span style={{ color: TEXT.secondary }}>{t.picked_up ? 'Machine got the check, waiting for its answer…' : 'Waiting for the machine to pick up the check (about 10 sec)…'}</span>
  return (
    <span style={{ color: '#b91c1c' }}>
      {t.picked_up
        ? 'Connection check failed: the machine got the check but did not answer. Restart the machine and check again.'
        : 'Connection check failed: the machine did not contact the portal. Check its power, network cable / Wi-Fi and the Cloud Server (ADMS) address on the machine.'}
    </span>
  )
}

/** eSSL machines, in two places:
 *  - mode 'connection' = HR › Masters › Biometric Machines: is each machine connected, approve, check, edit;
 *  - mode 'punch_ids'  = HR › Attendance › Biometric punches: re-read punches, User IDs that match no employee. */
export default function BiometricMachinesPanel({ mode }: { mode: 'connection' | 'punch_ids' }) {
  const connection = mode === 'connection'
  const [status, setStatus] = useState<Status | null>(null)
  const [error, setError] = useState<string[]>([])
  const [ok, setOk] = useState('')
  const [busy, setBusy] = useState(false)
  const [edit, setEdit] = useState<{ d: Device; name: string; direction: Device['direction']; is_active: boolean } | null>(null)
  const [codes, setCodes] = useState<{ not_linked: number; items: Code[] } | null>(null)
  const [showCodes, setShowCodes] = useState(false)
  // Linking a machine User ID to an employee (their Attendance ID on that machine).
  const [linking, setLinking] = useState<{ c: Code; profileId: string } | null>(null)
  const [people, setPeople] = useState<Person[] | null>(null)
  const timer = useRef<ReturnType<typeof setTimeout> | null>(null)
  // Delete a machine that never sent a punch (HR › Attendance › Biometric punches › Delete);
  // take a machine User ID away from the wrong employee (Biometric punches › Import, like Link).
  const { canFeature } = useCan()
  const canDeleteDevice = canFeature('hr', 'attendance', 'punches', 'delete')
  const canUnlink = canFeature('hr', 'attendance', 'punches', 'import')
  const [deleting, setDeleting] = useState<Device | null>(null)
  const [unlinking, setUnlinking] = useState<Code | null>(null)
  const [showLinked, setShowLinked] = useState(false)

  const load = useCallback(async () => {
    try { setStatus(await hrBiometricApi.status()); setError([]) }
    catch (err) { setError(extractErrorMessages(err, "Couldn't load the biometric machines.")) }
  }, [])
  const loadCodes = useCallback(async () => {
    try { setCodes(await hrBiometricApi.codes()) } catch { /* the codes list is extra; the main status shows any error */ }
  }, [])

  // Connection view refreshes every 30 s; every 3 s while a connection check is waiting.
  const waiting = !!status?.devices.some((d) => d.test?.result === 'waiting')
  useEffect(() => {
    if (connection) load(); else loadCodes()
  }, [connection, load, loadCodes])
  useEffect(() => {
    if (!connection) return
    timer.current = setTimeout(load, waiting ? 3000 : 30000)
    return () => { if (timer.current) clearTimeout(timer.current) }
  }, [connection, status, waiting, load])

  const check = async (d: Device) => {
    setBusy(true); setOk('')
    try { await hrBiometricApi.testConnection(d.id); await load() }
    catch (err) { setError(extractErrorMessages(err, `Couldn't start the connection check for ${d.name || d.serial_no}.`)) }
    finally { setBusy(false) }
  }
  const approve = async (d: Device) => {
    setBusy(true); setOk('')
    try {
      const r = await hrBiometricApi.approveDevice(d.id)
      setOk(`Machine ${d.serial_no} approved. It sends its stored punches again within a minute; they then show in attendance.${r.reprocess.added ? ` ${r.reprocess.added} punch(es) received earlier are now in attendance.` : ''}`)
      setError([]); await load()
    } catch (err) { setError(extractErrorMessages(err, `Couldn't approve machine ${d.serial_no}.`)) }
    finally { setBusy(false) }
  }
  const save = async () => {
    if (!edit) return
    setBusy(true)
    try {
      await hrBiometricApi.updateDevice(edit.d.id, { name: edit.name.trim() || null, direction: edit.direction, is_active: edit.is_active })
      setEdit(null); setOk('Machine saved.'); await load()
    } catch (err) { setError(extractErrorMessages(err, "Couldn't save the machine.")) }
    finally { setBusy(false) }
  }
  const reread = async () => {
    setBusy(true); setOk('')
    try {
      const r = await hrBiometricApi.reprocess()
      setOk(`Machine punches re-read: ${r.added} new punch(es) added, ${r.duplicates} already there, ${r.days_evaluated} day(s) updated.`
        + (r.unlinked_punches ? ` ${r.unlinked_punches} punch(es) still have a User ID that is nobody's Attendance ID on that machine (${r.unlinked_codes.slice(0, 10).join(', ')}).` : ''))
      setError([]); await loadCodes()
    } catch (err) { setError(extractErrorMessages(err, "Couldn't re-read the machine punches.")) }
    finally { setBusy(false) }
  }

  const openLink = async (c: Code) => {
    setLinking({ c, profileId: '' })
    if (people) return
    try { setPeople(((await hrApi.getLookups({ include_inactive: false })).people || []).filter((p) => p.profile_id != null) as Person[]) }
    catch (err) { setLinking(null); setError(extractErrorMessages(err, "Couldn't load the employee list.")) }
  }
  const saveLink = async () => {
    if (!linking?.profileId || linking.c.device_id == null) return
    setBusy(true); setOk('')
    try {
      const r = await hrBiometricApi.linkCode({ device_id: linking.c.device_id, code: linking.c.code, profile_id: Number(linking.profileId) })
      setOk(`User ID ${linking.c.code} on ${linking.c.device_name} is now ${r.employee.name}'s Attendance ID.`
        + (r.added != null ? ` ${r.added} stored punch(es) moved into attendance.` : ' Its punches now count in attendance.'))
      setLinking(null); setError([]); await loadCodes()
    } catch (err) { setError(extractErrorMessages(err, `Couldn't link User ID ${linking.c.code}.`)) }
    finally { setBusy(false) }
  }

  const doDeleteDevice = async () => {
    const d = deleting
    setDeleting(null)
    if (!d) return
    setBusy(true); setOk('')
    try {
      await hrRecordActionsApi.deleteBiometricDevice(d.id)
      setEdit(null); setOk(`Machine ${d.name || d.serial_no} deleted. If it contacts the portal again it shows up as a new machine waiting for approval.`)
      setError([]); await load()
    } catch (err) { setEdit(null); setError(extractErrorMessages(err, `Couldn't delete machine ${d.name || d.serial_no}.`)) }
    finally { setBusy(false) }
  }
  const doUnlink = async () => {
    const c = unlinking
    setUnlinking(null)
    if (!c || c.device_id == null) return
    setBusy(true); setOk('')
    try {
      await hrRecordActionsApi.unlinkBiometricCode({ device_id: c.device_id, code: c.code })
      setOk(`User ID ${c.code} on ${c.device_name} is no longer ${c.employee?.name ?? 'the employee'}'s Attendance ID. Punches already in attendance stay; new ones wait as not linked.`)
      setError([]); await loadCodes()
    } catch (err) { setError(extractErrorMessages(err, `Couldn't unlink User ID ${c.code}.`)) }
    finally { setBusy(false) }
  }

  const devices = status?.devices ?? []
  const linkedCodes = (codes?.items ?? []).filter((c) => !!c.employee && c.device_id != null)
  const notLinked = (codes?.items ?? []).filter((c) => !c.employee)
  return (
    <div style={{ marginBottom: 20 }}>
      <Banner errors={error} ok={ok} />
      <div style={sectionStyle}>
        <div style={{ display: 'flex', alignItems: 'center', gap: 10, flexWrap: 'wrap', marginBottom: 6 }}>
          <h3 style={{ ...h3, margin: 0, flex: 1 }}>{connection ? 'Biometric machines' : 'Machine punches'}</h3>
          <button type="button" style={secondaryBtnStyle} disabled={busy} onClick={() => (connection ? load() : loadCodes())}>Refresh</button>
          {!connection && <button type="button" style={secondaryBtnStyle} disabled={busy} onClick={reread}>Re-read machine punches</button>}
        </div>
        <p style={hint}>
          {connection
            ? <>Machines send punches to the portal by themselves. Connected = the machine contacted the portal in the last {Math.round((status?.online_window_seconds ?? 180) / 60)} minutes. Punches go straight into attendance.</>
            : <>Punches from the biometric machines arrive here by themselves. Each machine numbers its users itself: a punch counts for the employee whose Attendance ID on that machine is the User ID (set on the employee record, next to Employee ID, or with Link below). Machines are added and checked in HR › Masters › Biometric Machines.</>}
        </p>

        {connection && status && !devices.length && (
          <div style={{ ...sectionStyle, marginBottom: 12 }}>
            <strong>No machine has connected yet.</strong> On the machine open Comm. › Cloud Server Setting (ADMS) and enter
            server address <b>{status.server_address}</b>, port 443 with HTTPS on (or 80), then restart the machine. It appears here within a minute.
          </div>
        )}

        {connection && devices.map((d) => {
          const s = STATE[d.state]
          return (
            <div key={d.id} style={{ border: '1px solid rgba(15,23,42,.08)', borderRadius: 10, padding: '12px 14px', marginBottom: 10 }}>
              <div style={{ display: 'flex', alignItems: 'center', gap: 10, flexWrap: 'wrap' }}>
                <strong style={{ fontSize: 14 }}>{d.name || d.serial_no}</strong>
                {d.name && <span style={{ fontSize: 12, color: TEXT.muted }}>{d.serial_no}</span>}
                <Pill label={s.label} hex={s.hex} />
                {!d.approved && <Pill label="New — waiting for approval" hex="#D97706" />}
                <span style={{ flex: 1 }} />
                {!d.approved && (
                  <button type="button" style={primaryBtnStyle} disabled={busy} onClick={() => approve(d)}>Approve machine</button>
                )}
                <button type="button" style={primaryBtnStyle} disabled={busy || !d.is_active || d.test?.result === 'waiting'} onClick={() => check(d)}>
                  {d.test?.result === 'waiting' ? 'Checking…' : 'Check connection'}
                </button>
                <button type="button" style={secondaryBtnStyle} disabled={busy} onClick={() => setEdit({ d, name: d.name || '', direction: d.direction, is_active: d.is_active })}>Edit</button>
              </div>
              <div style={{ display: 'flex', gap: 18, flexWrap: 'wrap', fontSize: 12.5, color: TEXT.secondary, marginTop: 8 }}>
                <span>Last contact: <b>{ago(d.seconds_since_seen)}</b></span>
                <span>Last punches received: <b>{when(d.last_punch_upload_at)}</b></span>
                <span>Direction: <b>{DIRECTION_LABEL[d.direction]}</b></span>
              </div>
              {!d.approved && (
                <div style={{ fontSize: 12.5, marginTop: 6, color: '#92400E' }}>
                  A new machine contacted the portal{d.last_ip ? ` from network ${d.last_ip}` : ''}. Approve it only if serial no. {d.serial_no} is on one of our machines (label on the back / Menu › System Info). Until then nothing it sends is saved: its punches stay in the machine and are sent again once you approve.
                </div>
              )}
              {d.test && <div style={{ fontSize: 12.5, marginTop: 6 }}><TestLine d={d} /></div>}
            </div>
          )
        })}

        {!connection && codes && codes.items.length === 0 && (
          <div style={{ fontSize: 12.5, color: TEXT.muted }}>No punches have arrived from a machine yet.</div>
        )}
        {!connection && codes && codes.items.length > 0 && (
          <div style={{ fontSize: 12.5, marginTop: 4 }}>
            {notLinked.length
              ? <button type="button" style={{ ...secondaryBtnStyle, color: '#b91c1c' }} onClick={() => setShowCodes(!showCodes)}>{notLinked.length} machine User ID(s) match no employee {showCodes ? '▲' : '▼'}</button>
              : <span style={{ color: '#166534' }}>All {codes.items.length} User IDs on the machines match an employee.</span>}
          </div>
        )}
        {!connection && canUnlink && linkedCodes.length > 0 && (
          <div style={{ fontSize: 12.5, marginTop: 8 }}>
            <button type="button" style={secondaryBtnStyle} onClick={() => setShowLinked(!showLinked)}>{linkedCodes.length} linked User ID(s) {showLinked ? '▲' : '▼'}</button>
          </div>
        )}
        {!connection && canUnlink && showLinked && linkedCodes.length > 0 && (
          <div style={{ ...tableWrap, maxHeight: 280, marginTop: 10 }}>
            <table style={{ width: '100%', borderCollapse: 'collapse', minWidth: 480 }}>
              <thead><tr><th style={th}>User ID on machine <RowCount count={linkedCodes.length} /></th><th style={th}>Machine</th><th style={th}>Employee</th><th style={th}>Punches</th><th style={th} /></tr></thead>
              <tbody>
                {linkedCodes.map((c) => (
                  <tr key={`${c.serial_no}-${c.code}`}>
                    <td style={td}>{c.code}</td><td style={td}>{c.device_name}</td>
                    <td style={td}>{c.employee?.name}{c.employee?.employee_code ? ` (${c.employee.employee_code})` : ''}</td>
                    <td style={td}>{c.punches}</td>
                    <td style={{ ...td, textAlign: 'right' }}>
                      <button type="button" style={secondaryBtnStyle} disabled={busy} onClick={() => setUnlinking(c)}>Unlink</button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
        <ConfirmDialog open={!!unlinking} title={unlinking ? `Unlink User ID ${unlinking.code}?` : ''}
          message={unlinking ? `User ID ${unlinking.code} on ${unlinking.device_name} stops being ${unlinking.employee?.name ?? 'the employee'}'s Attendance ID. Punches already in attendance stay; new punches with this User ID wait as not linked until you link it again.` : ''}
          confirmLabel="Unlink" onConfirm={doUnlink} onCancel={() => setUnlinking(null)} />
        <ConfirmDialog open={!!deleting} title={deleting ? `Delete machine ${deleting.name || deleting.serial_no}?` : ''}
          message="Only a machine that never sent a punch can be deleted (a wrong serial or a test unit) — otherwise switch it off. Its Attendance ID links are removed too. If it contacts the portal again it shows up as a new machine waiting for approval."
          confirmLabel="Delete machine" onConfirm={doDeleteDevice} onCancel={() => setDeleting(null)} />
        {!connection && showCodes && notLinked.length > 0 && (
          <>
            <p style={{ ...hint, marginTop: 10 }}>These punches are kept but not in attendance. Press Link and pick the employee: the User ID becomes their Attendance ID on that machine and their stored punches move into attendance.</p>
            <div style={{ ...tableWrap, maxHeight: 280 }}>
              <table style={{ width: '100%', borderCollapse: 'collapse', minWidth: 480 }}>
                <thead><tr><th style={th}>User ID on machine <RowCount count={notLinked.length} /></th><th style={th}>Machine</th><th style={th}>Name on machine</th><th style={th}>Punches</th><th style={th}>Last punch</th><th style={th} /></tr></thead>
                <tbody>
                  {notLinked.map((c) => (
                    <tr key={`${c.serial_no}-${c.code}`}>
                      <td style={td}>{c.code}</td><td style={td}>{c.device_name}</td><td style={td}>{c.machine_name || '—'}</td>
                      <td style={td}>{c.punches}</td><td style={td}>{c.last_punch || '—'}</td>
                      <td style={{ ...td, textAlign: 'right' }}>
                        {c.device_id != null && <button type="button" style={secondaryBtnStyle} disabled={busy} onClick={() => openLink(c)}>Link</button>}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </>
        )}
      </div>

      <PortalModal open={!!linking} icon="user" title={linking ? `Link User ID ${linking.c.code}` : ''}
        subtitle={linking ? `Machine ${linking.c.device_name}${linking.c.machine_name ? ` · name on machine: ${linking.c.machine_name}` : ''}` : ''}
        onClose={() => setLinking(null)} busy={busy}
        footer={<>
          <button type="button" style={sheetBtn('secondary', SHEET.INK)} onClick={() => setLinking(null)}>Cancel</button>
          <button type="button" style={sheetBtn('primary', SHEET.BLUE)} disabled={busy || !linking?.profileId} onClick={saveLink}><SheetIcon name="check" size={16} />Link</button>
        </>}>
        {linking && (
          <SheetSection icon="user" title="Employee">
            <label style={sheetLabel}>Whose User ID is this?</label>
            <SearchableSelect typeIn value={linking.profileId} onChange={(v) => setLinking({ ...linking, profileId: v })}
              placeholder={people ? '— Select employee —' : 'Loading…'}
              options={(people || []).map((p) => ({ value: String(p.profile_id), label: `${p.name}${p.employee_code ? ` · ${p.employee_code}` : ''}` }))} />
            <p style={sheetHint}>The User ID becomes this employee&apos;s Attendance ID on {linking.c.device_name}. It can be changed later on the employee record, next to Employee ID.</p>
          </SheetSection>
        )}
      </PortalModal>

      <PortalModal open={!!edit} icon="edit" title={edit ? `Machine ${edit.d.serial_no}` : ''} subtitle="Name it after where it is, and say whether it is for coming in, going out, or both."
        onClose={() => setEdit(null)} busy={busy}
        footer={<>
          {canDeleteDevice && edit && <button type="button" style={{ ...sheetBtn('secondary', '#b91c1c'), color: '#b91c1c', marginRight: 'auto' }} disabled={busy} onClick={() => setDeleting(edit.d)}><SheetIcon name="trash" size={15} />Delete machine</button>}
          <button type="button" style={sheetBtn('secondary', SHEET.INK)} onClick={() => setEdit(null)}>Cancel</button>
          <button type="button" style={sheetBtn('primary', SHEET.BLUE)} disabled={busy} onClick={save}><SheetIcon name="check" size={16} />Save</button>
        </>}>
        {edit && (
          <SheetSection icon="edit" title="Machine">
            <label style={sheetLabel}>Name</label>
            <input style={sheetInput} value={edit.name} maxLength={100} placeholder="e.g. Main gate" onChange={(e) => setEdit({ ...edit, name: e.target.value })} />
            <label style={{ ...sheetLabel, marginTop: 12 }}>Direction</label>
            <Select value={edit.direction} onValueChange={(v) => setEdit({ ...edit, direction: v as Device['direction'] })}>
              <option value="both">In and out (first punch = in, last = out)</option>
              <option value="in">In only</option>
              <option value="out">Out only</option>
            </Select>
            <label style={{ ...sheetLabel, marginTop: 12 }}>Accept punches</label>
            <Select value={edit.is_active ? 'on' : 'off'} onValueChange={(v) => setEdit({ ...edit, is_active: v === 'on' })}>
              <option value="on">On — punches go into attendance</option>
              <option value="off">Off — refuse this machine</option>
            </Select>
            <p style={sheetHint}>A new direction applies to punches received from now on.</p>
          </SheetSection>
        )}
      </PortalModal>
    </div>
  )
}
