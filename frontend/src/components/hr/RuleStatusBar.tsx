'use client'

// Status strip at the top of an HR › Settings scenario tester: is the rule Active or Off, since when and
// by whom, plus Apply (the policy picked in the tester) and Turn off.
import { primaryBtnStyle, secondaryBtnStyle } from '@/components/shared/ui'
import { TEXT } from '@/lib/theme'

function fmtDate(iso: string | null | undefined): string {
  if (!iso) return ''
  const d = new Date(iso)
  return Number.isNaN(d.getTime()) ? '' : `${String(d.getDate()).padStart(2, '0')}-${String(d.getMonth() + 1).padStart(2, '0')}-${d.getFullYear()}`
}

export function RuleStatusBar({ on, name, detail, meta, canEdit, unsaved, applyLabel, onApply, onTurnOff, tour }: {
  on: boolean
  name: string
  detail: string
  meta?: { updated_by_name: string | null; updated_at: string | null }
  canEdit: boolean
  unsaved: number
  /** null = the picked policy is already the saved one (nothing to apply). */
  applyLabel: string | null
  onApply: () => void
  onTurnOff?: () => void
  tour?: string
}) {
  const since = meta?.updated_at ? `${on ? 'Active' : 'Off'} since ${fmtDate(meta.updated_at)}${meta.updated_by_name ? ` (by ${meta.updated_by_name})` : ''}` : 'Built-in default, never changed'
  const blocked = unsaved > 0
  return (
    <div data-tour={tour} style={{
      display: 'flex', alignItems: 'center', gap: 12, flexWrap: 'wrap', padding: '10px 14px', borderRadius: 10, marginBottom: 14,
      background: on ? '#f0fdf4' : '#f8fafc', border: `1px solid ${on ? '#bbf7d0' : '#e2e8f0'}`,
    }}>
      <span style={{
        fontSize: 11.5, fontWeight: 700, padding: '2px 10px', borderRadius: 9999,
        background: on ? '#dcfce7' : '#e2e8f0', color: on ? '#15803d' : '#475569',
      }}>{on ? 'Active' : 'Off'}</span>
      <div style={{ flex: 1, minWidth: 220 }}>
        <div style={{ fontSize: 13, fontWeight: 650, color: TEXT.heading }}>{name}: {detail}</div>
        <div style={{ fontSize: 11.5, color: TEXT.muted }}>{since}</div>
        {canEdit && blocked && (
          <div style={{ fontSize: 11.5, color: '#b45309' }}>Save or discard the unsaved changes above first.</div>
        )}
      </div>
      {canEdit && applyLabel && (
        <button type="button" style={{ ...primaryBtnStyle, opacity: blocked ? 0.6 : 1 }} disabled={blocked} onClick={onApply}>{applyLabel}</button>
      )}
      {canEdit && onTurnOff && (
        <button type="button" style={{ ...secondaryBtnStyle, opacity: blocked ? 0.6 : 1 }} disabled={blocked} onClick={onTurnOff}>Turn off</button>
      )}
      {!canEdit && <span style={{ fontSize: 11.5, color: TEXT.muted }}>Only people allowed to edit HR settings can apply a policy.</span>}
    </div>
  )
}
