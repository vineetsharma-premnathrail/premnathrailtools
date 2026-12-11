'use client'

import { useState } from 'react'
import { hrApi } from '@/lib/api'
import { extractErrorMessages } from '@/lib/validation'
import { primaryBtnStyle, secondaryBtnStyle } from '@/components/shared/ui'
import { Banner, ErrorRows, downloadBlob, h3, hint, inputStyle, sectionStyle } from '@/components/hr/hcmUi'
import { MonthPicker, MONTH_NAMES } from '@/components/hr/attendance/AttendanceCalendar'

type Result = { dry_run: boolean; total_rows: number; created: number; updated: number; errors: { row: number; identifier: string; message: string }[] }

/** Attendance import (owner, 2026-12-11): a month sheet, one row per employee —
 *  the Employee ID in column A, then check_in / check_out under every day of the month.
 *  The older day-wise file (one row per employee per day) is still accepted. */
export default function AttendanceImportPanel() {
  const [file, setFile] = useState<File | null>(null)
  const [result, setResult] = useState<Result | null>(null)
  const [error, setError] = useState<string[]>([])
  const [busy, setBusy] = useState(false)
  const now = new Date()
  const [year, setYear] = useState(now.getFullYear())
  const [month, setMonth] = useState(now.getMonth() + 1)
  const ym = `${year}-${String(month).padStart(2, '0')}`
  const monthLabel = `${MONTH_NAMES[month - 1]} ${year}`

  const run = async (dryRun: boolean) => {
    if (!file) { setError(['Choose the attendance file (CSV) first — download the template to see the columns.']); return }
    setBusy(true)
    try { setResult(await hrApi.importAttendance(file, dryRun, ym)); setError([]) }
    catch (err) { setResult(null); setError(extractErrorMessages(err, "Couldn't import the attendance file.")) }
    finally { setBusy(false) }
  }

  const ok = result && !error.length
    ? (result.dry_run
      ? `Check only — nothing saved. ${result.total_rows} row(s) read: ${result.created} day(s) would be added, ${result.updated} changed, ${result.errors.length} row error(s).${result.errors.length ? ' Fix the rows below, then check again.' : ' Press Import to save.'}`
      : `${result.created} day(s) added and ${result.updated} changed from ${result.total_rows} row(s); ${result.errors.length} row(s) skipped with an error. Worked hours, late and overtime show at once in Time evaluation.`)
    : ''

  return (
    <div>
      <Banner errors={error} ok={ok} />
      <div style={sectionStyle}>
        <h3 style={h3}>Import a month of check-in / check-out</h3>
        <p style={hint}>
          Pick the month, download its <b>Template</b> and fill one row per employee: the <b>Employee ID</b> (e.g. PW189) or the machine <b>Attendance ID</b> (e.g. 1009) in column A, then the
          <b> check_in</b> and <b>check_out</b> time (24-hour HH:MM, e.g. 09:05 and 17:45) under each day. A day with a time is marked Present;
          leave a day empty to keep it as it is. A check-out earlier than the check-in counts as the next morning (e.g. in 19:45, out 04:25).
          Save the sheet as CSV (Comma delimited). Check the file first: nothing is saved and every wrong row is listed with its reason.
          Days on approved leave and months locked for payroll are never changed; leave itself comes from leave requests.
        </p>
        <div style={{ display: 'flex', gap: 10, alignItems: 'center', marginBottom: 10 }}>
          <span style={{ fontSize: 13, fontWeight: 600 }}>Month</span>
          <MonthPicker year={year} month={month} onChange={(y, m) => { setYear(y); setMonth(m); setResult(null) }} />
        </div>
        <div style={{ display: 'flex', gap: 10, flexWrap: 'wrap', alignItems: 'center' }}>
          <input type="file" accept=".csv" onChange={(e) => { setFile(e.target.files?.[0] || null); setResult(null) }} style={{ ...inputStyle, maxWidth: 320 }} />
          <button type="button" style={secondaryBtnStyle}
            onClick={async () => {
              try { downloadBlob(await hrApi.getAttendanceImportTemplate(ym), `attendance_${ym}.csv`) }
              catch (err) { setError(extractErrorMessages(err, "Couldn't download the template.")) }
            }}>Template ({monthLabel})</button>
          <button type="button" style={secondaryBtnStyle} disabled={busy} onClick={() => run(true)}>Check file</button>
          <button type="button" style={primaryBtnStyle} disabled={busy || !file} onClick={() => run(false)}>{busy ? 'Working…' : 'Import'}</button>
        </div>
        <ErrorRows rows={result?.errors ?? []} />
      </div>
    </div>
  )
}
