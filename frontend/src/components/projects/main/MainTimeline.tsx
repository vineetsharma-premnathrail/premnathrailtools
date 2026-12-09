'use client'

// Timeline of a main project: one bar per sub project, from its start to its target date. Plain divs, no chart library.
import Link from 'next/link'
import { formatDate } from '@/lib/format'
import { TEXT } from '@/lib/theme'
import { recordPath } from '@/lib/recordRef'
import { DetailCard } from '@/components/shared/ui'
import { ErrorBanner, Notice, PROJECT_HEX, PROJECT_LABELS } from '@/components/projects/work/pmUi'
import type { MainSubsResponse } from './types'

const day = (iso?: string | null): number | null => {
  if (!iso) return null
  const t = Date.parse(`${iso.slice(0, 10)}T00:00:00`)
  return Number.isNaN(t) ? null : t
}
const DAY = 86400000

export default function MainTimeline({ subs, loading, error }: { subs: MainSubsResponse | null; loading: boolean; error: string | string[] }) {
  if (loading && !subs) return <p style={{ fontSize: 13, color: TEXT.muted }}>Loading…</p>
  if (error) return <ErrorBanner error={error} />
  const rows = (subs?.subs || []).map((s) => ({ s, a: day(s.start_date), b: day(s.target_handover_date) }))
  const dated = rows.filter((x) => x.a !== null || x.b !== null)
  if (rows.length === 0) return <DetailCard><p style={{ fontSize: 13, color: TEXT.muted, margin: 0 }}>No sub projects yet, so there is nothing to draw. Add or attach a sub project first.</p></DetailCard>

  const points = dated.flatMap((x) => [x.a, x.b]).filter((v): v is number => v !== null)
  const today = new Date(); today.setHours(0, 0, 0, 0)
  const nowT = today.getTime()
  const minT = Math.min(...points, nowT)
  const maxT = Math.max(...points, nowT)
  const span = Math.max(maxT - minT, DAY)
  const pct = (t: number) => ((t - minT) / span) * 100

  return (
    <DetailCard tour="pm-main-timeline">
      <p style={{ fontSize: 13, color: TEXT.secondary, margin: '0 0 14px' }}>
        One bar per sub project, from its start date to its target date. The vertical line is today.
      </p>
      <div style={{ display: 'flex', justifyContent: 'space-between', fontSize: 11.5, color: TEXT.muted, margin: '0 0 6px 230px' }}>
        <span>{formatDate(new Date(minT))}</span><span>{formatDate(new Date(maxT))}</span>
      </div>
      <div style={{ display: 'flex', flexDirection: 'column', gap: 8 }}>
        {rows.map(({ s, a, b }) => {
          const from = a ?? b
          const to = b ?? a
          const hex = PROJECT_HEX[s.status] || '#64748b'
          return (
            <div key={s.id} style={{ display: 'flex', alignItems: 'center', gap: 12 }}>
              <div style={{ flex: '0 0 218px', minWidth: 0, fontSize: 12.5, overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap' }} title={`${s.project_code} ${s.name}`}>
                <Link href={recordPath('/dashboard/projects', s)} style={{ color: '#2563eb', fontWeight: 700, textDecoration: 'none' }}>{s.project_code}</Link>{' '}
                <span style={{ color: TEXT.secondary }}>{s.name}</span>
              </div>
              <div style={{ position: 'relative', flex: 1, height: 22, background: '#f1f5f9', borderRadius: 6 }}>
                <div aria-hidden="true" style={{ position: 'absolute', top: 0, bottom: 0, left: `${pct(nowT)}%`, width: 2, background: '#ef4444', opacity: 0.55 }} />
                {from !== null && to !== null ? (
                  <div
                    title={`${s.project_code}: ${a ? formatDate(s.start_date) : 'no start date'} to ${b ? formatDate(s.target_handover_date) : 'no target date'} · ${PROJECT_LABELS[s.status] || s.status} · ${s.progress_percent}% done`}
                    style={{ position: 'absolute', top: 3, bottom: 3, left: `${pct(from)}%`, width: `max(${Math.max(pct(to) - pct(from), 0)}%, 6px)`, background: hex, borderRadius: 4, opacity: s.status === 'cancelled' ? 0.4 : 0.85, overflow: 'hidden' }}
                  >
                    <div style={{ width: `${Math.max(0, Math.min(100, s.progress_percent || 0))}%`, height: '100%', background: 'rgba(255,255,255,0.35)' }} />
                  </div>
                ) : (
                  <span style={{ position: 'absolute', left: 8, top: 3, fontSize: 11.5, color: TEXT.muted }}>No dates set</span>
                )}
              </div>
            </div>
          )
        })}
      </div>
      {!!subs?.hidden_sub_count && (
        <div style={{ marginTop: 14 }}>
          <Notice tone="info">+{subs.hidden_sub_count} sub project{subs.hidden_sub_count === 1 ? '' : 's'} you can&apos;t open are not drawn.</Notice>
        </div>
      )}
    </DetailCard>
  )
}
