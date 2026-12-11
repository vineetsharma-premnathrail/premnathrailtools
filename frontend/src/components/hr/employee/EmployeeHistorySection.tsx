'use client'

import { useEffect, useState } from 'react'
import { hrApi } from '@/lib/api'
import { HrEmployeeHistoryEntry } from '@/types'
import { TEXT, BORDER } from '@/lib/theme'
import { formatDateTime } from '@/lib/format'
import { useCan } from '@/lib/permissions'
import { extractErrorMessages } from '@/lib/validation'
import { sectionStyle, ErrorBanner } from '@/components/hr/masters/masterUi'

const KIND_LABEL: Record<HrEmployeeHistoryEntry['kind'], { label: string; hex: string }> = {
  record: { label: 'Record', hex: '#2563EB' },
  lifecycle: { label: 'Lifecycle', hex: '#7C3AED' },
  document: { label: 'Document', hex: '#0F766E' },
}

const PAGE = 20

/**
 * History — the last section of an employee record (owner, 2026-12-04): every change
 * to the record (who, what, from → to, when), lifecycle events and document actions,
 * newest first. Read-only; built from the audit trail. `reloadKey` refreshes it after a save.
 */
export default function EmployeeHistorySection({ profileId, reloadKey }: { profileId: number | null | undefined; reloadKey?: string | null }) {
  const { canFeature } = useCan()
  const allowed = canFeature('hr', 'employees', 'history', 'view')
  const [rows, setRows] = useState<HrEmployeeHistoryEntry[] | null>(null)
  const [error, setError] = useState<string[]>([])
  const [shown, setShown] = useState(PAGE)

  useEffect(() => {
    if (!profileId || !allowed) return
    let cancelled = false
    hrApi.getEmployeeHistory(profileId)
      .then((r) => { if (!cancelled) { setRows(r); setError([]) } })
      .catch((err) => { if (!cancelled) setError(extractErrorMessages(err, "Couldn't load the history of this record.")) })
    return () => { cancelled = true }
  }, [profileId, allowed, reloadKey])

  if (!profileId || !allowed) return null

  return (
    <div style={sectionStyle} data-tour="hr-emp-history">
      <p style={{ fontSize: 12, fontWeight: 600, letterSpacing: '.05em', textTransform: 'uppercase', color: TEXT.secondary, margin: '0 0 4px' }}>History</p>
      <p style={{ fontSize: 12.5, color: TEXT.muted, margin: '0 0 14px' }}>Every change to this record — who changed what, and when. Newest first.</p>
      <ErrorBanner errors={error} />
      {rows === null && !error.length && <p style={{ fontSize: 13, color: TEXT.muted, margin: 0 }}>Loading…</p>}
      {rows && rows.length === 0 && <p style={{ fontSize: 13, color: TEXT.muted, margin: 0 }}>No changes recorded yet.</p>}
      {rows && rows.length > 0 && (
        <ol style={{ listStyle: 'none', margin: 0, padding: 0 }}>
          {rows.slice(0, shown).map((r, i) => {
            const k = KIND_LABEL[r.kind] || KIND_LABEL.record
            return (
              <li key={r.id} style={{ display: 'flex', gap: 12, padding: '10px 0', borderTop: i ? `1px solid ${BORDER.light}` : 'none' }}>
                <span aria-hidden="true" style={{ width: 8, height: 8, borderRadius: 4, background: k.hex, marginTop: 6, flexShrink: 0 }} />
                <div style={{ minWidth: 0, flex: 1 }}>
                  <div style={{ display: 'flex', justifyContent: 'space-between', gap: 12, flexWrap: 'wrap' }}>
                    <span style={{ fontSize: 13, fontWeight: 600, color: TEXT.heading }}>
                      {r.title}
                      <span style={{ marginLeft: 8, fontSize: 10.5, fontWeight: 700, color: k.hex, textTransform: 'uppercase', letterSpacing: '.04em' }}>{k.label}</span>
                    </span>
                    <span style={{ fontSize: 12, color: TEXT.muted, whiteSpace: 'nowrap' }}>{formatDateTime(r.at)} · {r.by}</span>
                  </div>
                  {r.changes.length > 0 && (
                    <ul style={{ margin: '6px 0 0', padding: 0, listStyle: 'none', display: 'flex', flexDirection: 'column', gap: 3 }}>
                      {r.changes.map((c, ci) => c.note ? (
                        <li key={ci} style={{ fontSize: 12.5, color: TEXT.body }}>{c.note}</li>
                      ) : (
                        <li key={ci} style={{ fontSize: 12.5, color: TEXT.body }}>
                          <span style={{ color: TEXT.muted }}>{c.field}:</span>{' '}
                          <span style={{ textDecoration: c.from === '—' ? 'none' : 'line-through', color: TEXT.muted }}>{c.from}</span>
                          {' → '}
                          <span style={{ fontWeight: 600 }}>{c.to}</span>
                        </li>
                      ))}
                    </ul>
                  )}
                </div>
              </li>
            )
          })}
        </ol>
      )}
      {rows && rows.length > shown && (
        <button type="button" onClick={() => setShown((n) => n + PAGE)}
          style={{ marginTop: 10, background: 'none', border: 'none', padding: 0, color: '#E85A1F', fontSize: 13, fontWeight: 600, cursor: 'pointer' }}>
          Show older changes ({rows.length - shown} more)
        </button>
      )}
    </div>
  )
}
