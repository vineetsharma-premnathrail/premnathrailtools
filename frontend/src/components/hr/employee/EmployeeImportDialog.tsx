'use client'

import { useRef, useState } from 'react'
import { hrApi } from '@/lib/api'
import { extractErrorMessages } from '@/lib/validation'
import { TEXT } from '@/lib/theme'
import { FormSheet, SheetSection, SheetIcon, SHEET, sheetBtn } from '@/components/shared/FormSheet'
import { RowCount, StatChip } from '@/components/shared/ui'
import type { HrEmployeeImportResult } from '@/types'

type Filter = 'all' | 'ok' | 'error'

const th: React.CSSProperties = { textAlign: 'left', padding: '8px 10px', fontSize: 10.5, fontWeight: 700, letterSpacing: '.05em', textTransform: 'uppercase', color: TEXT.muted, background: '#fdf1e6', position: 'sticky', top: 0, whiteSpace: 'nowrap', zIndex: 1 }
const td: React.CSSProperties = { padding: '8px 10px', fontSize: 12.5, color: TEXT.body, borderTop: '1px solid rgba(0,0,0,0.05)', verticalAlign: 'top' }

/** HR › Employees › Import from Excel: download the template, upload it, check every row
 *  (nothing saved), then import the rows that passed. Rows with a problem are skipped and listed. */
export default function EmployeeImportDialog({ open, onClose, onImported }: { open: boolean; onClose: () => void; onImported: () => void }) {
  const fileRef = useRef<HTMLInputElement>(null)
  const [file, setFile] = useState<File | null>(null)
  const [busy, setBusy] = useState<'' | 'template' | 'preview' | 'commit'>('')
  const [error, setError] = useState('')
  const [preview, setPreview] = useState<HrEmployeeImportResult | null>(null)
  const [result, setResult] = useState<HrEmployeeImportResult | null>(null)
  const [filter, setFilter] = useState<Filter>('all')

  const reset = () => { setFile(null); setError(''); setPreview(null); setResult(null); setFilter('all'); if (fileRef.current) fileRef.current.value = '' }
  const close = () => {
    if (busy) return
    reset()
    onClose()
  }
  if (!open) return null

  const downloadTemplate = async () => {
    setBusy('template'); setError('')
    try {
      const blob = await hrApi.getEmployeeImportTemplate()
      const url = URL.createObjectURL(blob)
      const a = document.createElement('a')
      a.href = url
      a.download = 'employee_import_template.xlsx'
      a.click()
      URL.revokeObjectURL(url)
    } catch (err) {
      setError(extractErrorMessages(err, "Couldn't download the template. Check your connection and try again.").join(' '))
    } finally {
      setBusy('')
    }
  }

  const check = async () => {
    if (!file) { setError('Choose the filled Excel file (.xlsx) first.'); return }
    setBusy('preview'); setError('')
    try {
      setPreview(await hrApi.previewEmployeeImport(file))
      setFilter('all')
    } catch (err) {
      setError(extractErrorMessages(err, "Couldn't check the file. Check your connection and try again.").join(' '))
    } finally {
      setBusy('')
    }
  }

  const commit = async () => {
    if (!file || !preview) return
    setBusy('commit'); setError('')
    try {
      const res = await hrApi.commitEmployeeImport(file)
      setResult(res)
      setFilter('all')
      if (res.created) onImported()
    } catch (err) {
      setError(extractErrorMessages(err, "Couldn't import the employees. Nothing was saved — check your connection and try again.").join(' '))
    } finally {
      setBusy('')
    }
  }

  const shown = result || preview
  const rows = (shown?.rows || []).filter((r) => filter === 'all' || r.status === filter)
  const toggle = (f: Filter) => setFilter((cur) => (cur === f ? 'all' : f))

  let footer: React.ReactNode
  if (result) {
    footer = <>
      <button type="button" style={sheetBtn('secondary', SHEET.INK)} onClick={reset}>Import another file</button>
      <button type="button" style={sheetBtn('primary', SHEET.BLUE)} onClick={close}><SheetIcon name="check" size={16} />Done</button>
    </>
  } else if (preview) {
    footer = <>
      <button type="button" style={sheetBtn('secondary', SHEET.INK, !!busy)} onClick={close} disabled={!!busy}>Cancel</button>
      <button type="button" style={sheetBtn('secondary', SHEET.INK, !!busy)} onClick={() => { setPreview(null); setFile(null); setFilter('all'); if (fileRef.current) fileRef.current.value = '' }} disabled={!!busy}>Choose another file</button>
      <button type="button" style={sheetBtn('primary', SHEET.BLUE, !!busy || preview.ok === 0)} onClick={commit} disabled={!!busy || preview.ok === 0}
        title={preview.ok === 0 ? 'No row is ready to import — fix the file and check it again' : undefined}>
        <SheetIcon name="upload" size={16} />{busy === 'commit' ? 'Importing…' : `Import ${preview.ok} employee${preview.ok === 1 ? '' : 's'}`}
      </button>
    </>
  } else {
    footer = <>
      <button type="button" style={sheetBtn('secondary', SHEET.INK, !!busy)} onClick={close} disabled={!!busy}>Cancel</button>
      <button type="button" style={sheetBtn('primary', SHEET.BLUE, !!busy || !file)} onClick={check} disabled={!!busy || !file}>
        <SheetIcon name="check" size={16} />{busy === 'preview' ? 'Checking…' : 'Check file'}
      </button>
    </>
  }

  return (
    <FormSheet width={shown ? 900 : 600} icon="upload" title="Import Employees from Excel"
      subtitle="Bulk-add employees of any worker category. Every row is checked before anything is saved." onClose={close} busy={!!busy}
      footer={footer}>
      <div style={{ padding: '20px 24px' }}>
        {error && (
          <div role="alert" style={{ padding: '10px 14px', marginBottom: 16, borderRadius: 10, background: 'rgba(220,38,38,0.08)', border: '1px solid rgba(220,38,38,0.2)', color: '#b91c1c', fontSize: 13 }}>{error}</div>
        )}
        {!shown ? (
          <>
            <SheetSection icon="doc" title="1. Download the template">
              <p style={{ fontSize: 13, color: SHEET.BODY, margin: '0 0 12px', lineHeight: 1.6 }}>
                One employee per row. Columns marked <b style={{ color: '#be123c' }}>*</b> are needed for everyone; the Instructions sheet lists which other columns each worker category needs,
                the allowed values, and your plants, departments, grades and shifts. Dates as <b>DD-MM-YYYY</b>. Every row needs its own Employee ID — there is no automatic number.
                Imported employees have no portal login and get no email.
              </p>
              <button type="button" onClick={downloadTemplate} disabled={!!busy} style={sheetBtn('secondary', SHEET.INK, !!busy)}>
                <SheetIcon name="doc" size={15} />{busy === 'template' ? 'Downloading…' : 'Download template'}
              </button>
            </SheetSection>
            <SheetSection icon="upload" title="2. Choose the filled file">
              <div role="button" tabIndex={0} onClick={() => fileRef.current?.click()}
                onKeyDown={(e) => { if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); fileRef.current?.click() } }}
                style={{ border: '1.5px dashed #cbd5e1', borderRadius: 12, padding: '18px 14px', textAlign: 'center', cursor: 'pointer', fontSize: 13, color: file ? SHEET.INK : SHEET.MUTED }}>
                <SheetIcon name="clip" size={22} color={SHEET.BLUE} />
                <div style={{ marginTop: 6 }}>{file ? file.name : <>Click to choose an Excel file (<b>.xlsx</b>)</>}</div>
              </div>
              <input ref={fileRef} type="file" accept=".xlsx" style={{ display: 'none' }} onChange={(e) => { setFile(e.target.files?.[0] || null); setError('') }} />
            </SheetSection>
          </>
        ) : (
          <SheetSection icon="list" title={result ? 'Import result' : 'Check result — nothing saved yet'}>
            <p style={{ fontSize: 13, color: SHEET.MUTED, margin: '0 0 12px' }}>
              {result
                ? `${result.created} employee${result.created === 1 ? '' : 's'} added${result.errors ? ` · ${result.errors} row${result.errors === 1 ? '' : 's'} skipped because of a problem (fix them in the file and import those rows again)` : ''}.`
                : `${file?.name || 'File'}: ${preview!.total} row${preview!.total === 1 ? '' : 's'}. ${preview!.errors ? 'Rows with a problem will be skipped — fix them in the file and choose it again, or import the ready rows now.' : 'Every row is ready.'}`}
            </p>
            {shown.unknown_columns.length > 0 && (
              <div style={{ padding: '10px 14px', marginBottom: 12, borderRadius: 10, background: 'rgba(217,119,6,0.08)', border: '1px solid rgba(217,119,6,0.25)', color: '#92400e', fontSize: 12.5 }}>
                These columns are not in the template and were ignored: {shown.unknown_columns.join(', ')}.
              </div>
            )}
            <div style={{ display: 'flex', gap: 8, flexWrap: 'wrap', marginBottom: 12 }}>
              <StatChip label={result ? 'added' : 'ready'} value={shown.ok} color="#15803d" active={filter === 'ok'} onClick={() => toggle('ok')} />
              <StatChip label={result ? 'skipped' : 'with a problem'} value={shown.errors} color="#dc2626" active={filter === 'error'} onClick={() => toggle('error')} />
            </div>
            <div style={{ maxHeight: 380, overflow: 'auto', border: '1px solid rgba(0,0,0,0.08)', borderRadius: 10 }}>
              <table style={{ width: '100%', borderCollapse: 'collapse' }}>
                <thead><tr>
                  <th style={th}>Row <RowCount count={rows.length} /></th><th style={th}>Name</th><th style={th}>Worker category</th>
                  {result && <th style={th}>Employee ID</th>}<th style={th}>Status</th>
                </tr></thead>
                <tbody>
                  {rows.length === 0 && <tr><td colSpan={result ? 5 : 4} style={{ ...td, textAlign: 'center', color: TEXT.muted, padding: 18 }}>No rows in this view.</td></tr>}
                  {rows.map((r) => (
                    <tr key={r.row}>
                      <td style={td}>{r.row}</td>
                      <td style={{ ...td, fontWeight: 600 }}>{r.name || '—'}</td>
                      <td style={td}>{r.worker_type_label || '—'}</td>
                      {result && <td style={{ ...td, fontWeight: 700 }}>{r.status === 'ok' ? r.employee_code || '—' : '—'}</td>}
                      <td style={td}>
                        {r.status === 'ok'
                          ? <span style={{ color: '#15803d', fontWeight: 700 }}>{result ? 'Added' : 'Ready'}</span>
                          : (
                            <div>
                              <span style={{ color: '#dc2626', fontWeight: 700 }}>{result ? 'Skipped' : 'Problem'}</span>
                              <ul style={{ margin: '4px 0 0', paddingLeft: 18, color: TEXT.body }}>
                                {r.errors.map((e, i) => <li key={i} style={{ marginBottom: 2 }}>{e.column ? <b>{e.column}: </b> : null}{e.message}</li>)}
                              </ul>
                            </div>
                          )}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </SheetSection>
        )}
      </div>
    </FormSheet>
  )
}
