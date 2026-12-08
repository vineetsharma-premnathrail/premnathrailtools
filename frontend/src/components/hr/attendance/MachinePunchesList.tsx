'use client'

import { useCallback, useEffect, useState } from 'react'
import { hrBiometricApi } from '@/lib/api'
import { extractErrorMessages } from '@/lib/validation'
import { secondaryBtnStyle, RowCount } from '@/components/shared/ui'
import DateField from '@/components/erp/DateField'
import { TEXT } from '@/lib/theme'
import NoLoginTag from '@/components/hr/attendance/NoLoginTag'
import { Banner, Pill, h3, hint, sectionStyle, tableWrap, td, th } from '@/components/hr/hcmUi'

type Row = {
  time: string; punched_at: string; code: string; machine_serial: string; machine_name: string
  state: string | null; verified_by: string | null; name_on_machine: string | null
  employee: { profile_id?: number; user_id: number | null; has_login?: boolean; login_active?: boolean; name: string; employee_code: string | null } | null
  counts?: boolean
}
type Result = { date: string; total: number; not_linked: number; items: Row[] }

function todayIso() {
  const d = new Date()
  return `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, '0')}-${String(d.getDate()).padStart(2, '0')}`
}

/** HR › Attendance › Biometric punches: every punch the machines sent for one day,
 *  exactly as recorded — including User IDs that match no employee. */
export default function MachinePunchesList() {
  const [day, setDay] = useState(todayIso)
  const [data, setData] = useState<Result | null>(null)
  const [error, setError] = useState<string[]>([])
  const [refreshing, setRefreshing] = useState(false)
  const [onlyUnlinked, setOnlyUnlinked] = useState(false)

  const fetchDay = useCallback(async (d: string): Promise<{ data?: Result; error?: string[] }> => {
    try { return { data: await hrBiometricApi.punches(d) } }
    catch (err) { return { error: extractErrorMessages(err, `Couldn't load the machine punches for ${d}.`) } }
  }, [])

  // Load when the day changes; state is set only once the answer arrives.
  useEffect(() => {
    if (!day) return
    let cancelled = false
    fetchDay(day).then((r) => {
      if (cancelled) return
      if (r.data) { setData(r.data); setError([]) } else setError(r.error ?? [])
    })
    return () => { cancelled = true }
  }, [day, fetchDay])

  const refresh = async () => {
    setRefreshing(true)
    const r = await fetchDay(day)
    if (r.data) { setData(r.data); setError([]) } else setError(r.error ?? [])
    setRefreshing(false)
  }
  const loading = refreshing || (!!day && data?.date !== day && error.length === 0)

  const shown = data && data.date === day ? data : null // never another day's list under this date
  const rows = (shown?.items ?? []).filter((r) => !onlyUnlinked || !r.employee)
  return (
    <div style={{ ...sectionStyle, marginBottom: 20 }}>
      <div style={{ display: 'flex', alignItems: 'center', gap: 10, flexWrap: 'wrap', marginBottom: 6 }}>
        <h3 style={{ ...h3, margin: 0, flex: 1 }}>All machine punches</h3>
        <div style={{ width: 160 }}><DateField value={day} onChange={(v) => { setOnlyUnlinked(false); setError([]); setDay(v) }} /></div>
        <button type="button" style={secondaryBtnStyle} disabled={loading || !day} onClick={refresh}>Refresh</button>
      </div>
      <p style={hint}>Every punch the biometric machines sent for the chosen day, as recorded on the machine. A punch counts in attendance only when its User ID is an employee&apos;s Attendance ID on that machine.</p>
      <Banner errors={error} />

      {shown && (
        <div style={{ display: 'flex', gap: 8, flexWrap: 'wrap', margin: '4px 0 10px' }}>
          <button type="button" onClick={() => setOnlyUnlinked(false)} style={{ border: 'none', background: 'none', padding: 0, cursor: 'pointer' }}>
            <Pill label={`All · ${shown.total}`} hex={onlyUnlinked ? '#64748B' : '#2563EB'} />
          </button>
          {shown.not_linked > 0 && (
            <button type="button" onClick={() => setOnlyUnlinked(!onlyUnlinked)} style={{ border: 'none', background: 'none', padding: 0, cursor: 'pointer' }}
              aria-pressed={onlyUnlinked}>
              <Pill label={`Not linked to an employee · ${shown.not_linked}`} hex={onlyUnlinked ? '#DC2626' : '#B45309'} />
            </button>
          )}
        </div>
      )}

      {loading && <div style={{ fontSize: 13, color: TEXT.muted, marginBottom: 8 }}>Loading…</div>}
      {shown && !loading && shown.total === 0 && (
        <div style={{ fontSize: 13, color: TEXT.muted }}>No punches arrived from a machine for this day.</div>
      )}
      {shown && !loading && rows.length > 0 && (
        <div style={{ ...tableWrap, maxHeight: 420 }}>
          <table style={{ width: '100%', borderCollapse: 'collapse', minWidth: 760 }}>
            <thead>
              <tr>{['Time', 'User ID on machine', 'Name on machine', 'Employee', 'In / Out', 'Verified by', 'Machine'].map((h, i) => (
                <th key={h} style={th}>{h}{i === 0 && <RowCount count={rows.length} />}</th>
              ))}</tr>
            </thead>
            <tbody>
              {rows.map((r) => (
                <tr key={`${r.machine_serial}-${r.code}-${r.punched_at}`}>
                  <td style={{ ...td, fontWeight: 600 }}>{r.time}</td>
                  <td style={td}>{r.code}</td>
                  <td style={td}>{r.name_on_machine || '—'}</td>
                  <td style={td}>
                    {r.employee
                      ? <>{r.employee.name}{r.employee.employee_code ? <span style={{ color: TEXT.muted }}> · {r.employee.employee_code}</span> : null}
                          <NoLoginTag who={r.employee} />
                          {r.counts === false && <span style={{ color: '#B45309' }}> — not counted in attendance</span>}</>
                      : <span style={{ color: '#B45309' }}>Not linked — {r.code} is nobody&apos;s Attendance ID on {r.machine_name}</span>}
                  </td>
                  <td style={td}>{r.state || '—'}</td>
                  <td style={td}>{r.verified_by || '—'}</td>
                  <td style={td}>{r.machine_name}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </div>
  )
}
