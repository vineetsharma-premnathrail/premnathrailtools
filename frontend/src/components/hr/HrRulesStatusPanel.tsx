'use client'

// HR › Settings › "Rules in force" (owner, 2026-12-11): every HR attendance / leave / overtime rule in one
// list — Active or Off, what it does now, since when and by whom — with Turn on / Turn off and a link to
// the setting. Reads and saves the same settings as the fields below (ModuleSettingsPage render prop).
import { useMemo, useState } from 'react'
import ConfirmDialog from '@/components/erp/ConfirmDialog'
import type { SettingsSectionCtx } from '@/components/shared/ModuleSettingsPage'
import { RowCount, StatChip, TableScroll } from '@/components/shared/ui'
import { sectionStyle, thStyle, tdStyle, linkActionStyle, dangerActionStyle, hintStyle } from '@/components/hr/masters/masterUi'
import { TEXT } from '@/lib/theme'

type V = Record<string, unknown>
type Opt = (key: string) => string

interface Rule {
  id: string
  area: 'Leave' | 'Attendance' | 'Overtime'
  title: string
  /** Settings that make up the rule; the first decides On / Off and is where "Set up" scrolls. */
  keys: string[]
  isOn: (v: V) => boolean
  summary: (v: V, opt: Opt) => string
  offValues?: V
  /** One-click Turn on; without it "Set up" opens the setting (a value has to be chosen). */
  onValues?: V
  /** Always in force (e.g. the overtime formula): no Turn off. */
  always?: boolean
  /** When a change takes effect — see EFFECT. */
  effect: 'live' | 'punch' | 'leave'
}

const EFFECT: Record<Rule['effect'], string> = {
  live: 'Worked out again on every screen, so a change shows at once — also for days already past.',
  punch: 'Sets the day status when a day is built from punches, so it applies to new punches and to days recalculated from now on; days already built keep their status until recalculated.',
  leave: 'Applies to new leave requests, and to pending requests when they are approved.',
}

const num = (x: unknown) => Number(x) || 0
const hm = (m: unknown) => {
  const t = num(m), h = Math.floor(t / 60), r = t % 60
  return h && r ? `${h} h ${r} min` : h ? `${h} h` : `${r} min`
}
const nth = (n: number) => `${n}${n % 10 === 1 && n % 100 !== 11 ? 'st' : n % 10 === 2 && n % 100 !== 12 ? 'nd' : n % 10 === 3 && n % 100 !== 13 ? 'rd' : 'th'}`

const RULES: Rule[] = [
  {
    id: 'sandwich', effect: 'leave', area: 'Leave', title: 'Sandwich rule', keys: ['leave_sandwich_rule', 'leave_sandwich_scope', 'leave_sandwich_half_day'],
    isOn: (v) => v.leave_sandwich_rule === true,
    summary: (_v, opt) => `${opt('leave_sandwich_scope')} · ${opt('leave_sandwich_half_day')}`,
    offValues: { leave_sandwich_rule: false }, onValues: { leave_sandwich_rule: true },
  },
  {
    id: 'late_repeat', effect: 'punch', area: 'Attendance', title: 'Repeated late coming',
    keys: ['att_late_count_action', 'att_late_count_days', 'att_late_count_period', 'att_late_count_after', 'att_late_count_after_time'],
    isOn: (v) => !!v.att_late_count_action && v.att_late_count_action !== 'off',
    summary: (v) => {
      const when = v.att_late_count_after === 'time' ? `after ${v.att_late_count_after_time}` : 'after the grace time'
      const mark = v.att_late_count_action === 'absent' ? 'Absent' : 'Half day'
      const n = num(v.att_late_count_days)
      return `Every ${nth(n)} day late ${when} in a ${v.att_late_count_period === 'week' ? 'week (Mon–Sun)' : 'month'} → ${mark}`
    },
    offValues: { att_late_count_action: 'off' }, onValues: { att_late_count_action: 'half_day' },
  },
  {
    id: 'half_late', effect: 'punch', area: 'Attendance', title: 'Half day when late by', keys: ['att_half_day_late_by_minutes'],
    isOn: (v) => num(v.att_half_day_late_by_minutes) > 0,
    summary: (v) => `Late by ${hm(v.att_half_day_late_by_minutes)} or more (after grace) → Half day`,
    offValues: { att_half_day_late_by_minutes: 0 },
  },
  {
    id: 'half_early', effect: 'punch', area: 'Attendance', title: 'Half day when leaving early by', keys: ['att_half_day_early_by_minutes'],
    isOn: (v) => num(v.att_half_day_early_by_minutes) > 0,
    summary: (v) => `Leaving ${hm(v.att_half_day_early_by_minutes)} or more early (after grace) → Half day`,
    offValues: { att_half_day_early_by_minutes: 0 },
  },
  {
    id: 'off_day_absent', effect: 'live', area: 'Attendance', title: 'Weekly off / holiday counted absent', keys: ['att_off_day_absent'],
    isOn: (v) => !!v.att_off_day_absent && v.att_off_day_absent !== 'off',
    summary: (_v, opt) => opt('att_off_day_absent'),
    offValues: { att_off_day_absent: 'off' },
  },
  {
    id: 'grace', effect: 'live', area: 'Attendance', title: 'Grace time', keys: ['att_grace_from', 'att_late_grace_minutes', 'att_early_grace_minutes'],
    isOn: () => true, always: true,
    summary: (v) => v.att_grace_from === 'setting'
      ? `${hm(v.att_late_grace_minutes)} for late coming, ${hm(v.att_early_grace_minutes)} for early going (every shift)`
      : "Each shift's own grace time (HR › Masters › Shifts)",
  },
  {
    id: 'ignore_last_in', effect: 'punch', area: 'Attendance', title: 'Ignore the last IN punch when the OUT is missed', keys: ['att_ignore_last_in_punch'],
    isOn: (v) => v.att_ignore_last_in_punch === true,
    summary: () => 'IN 9:00, OUT 13:00, IN 13:30 and no OUT → check-out 13:00',
    offValues: { att_ignore_last_in_punch: false }, onValues: { att_ignore_last_in_punch: true },
  },
  {
    id: 'early_coming', effect: 'live', area: 'Attendance', title: 'Count time before the shift start', keys: ['att_count_early_coming'],
    isOn: (v) => v.att_count_early_coming === true,
    summary: () => 'Worked time starts at the check-in, even before the shift',
    offValues: { att_count_early_coming: false }, onValues: { att_count_early_coming: true },
  },
  {
    id: 'late_going', effect: 'live', area: 'Attendance', title: 'Count time after the shift end', keys: ['att_count_late_going'],
    isOn: (v) => v.att_count_late_going === true,
    summary: () => 'Worked time runs to the check-out, even after the shift',
    offValues: { att_count_late_going: false }, onValues: { att_count_late_going: true },
  },
  {
    id: 'rest', effect: 'live', area: 'Attendance', title: 'Rest interval deducted', keys: ['rest_interval_minutes'],
    isOn: (v) => num(v.rest_interval_minutes) > 0,
    summary: (v) => `${hm(v.rest_interval_minutes)} deducted when check-in to check-out is over 5 h`,
    offValues: { rest_interval_minutes: 0 },
  },
  {
    id: 'ot_formula', effect: 'live', area: 'Overtime', title: 'Overtime formula', keys: ['ot_formula', 'ot_daily_threshold_minutes', 'ot_weekly_threshold_minutes'],
    isOn: () => true, always: true,
    summary: (v, opt) => v.ot_formula === 'statutory'
      ? `Beyond ${hm(v.ot_daily_threshold_minutes)} a day or ${hm(v.ot_weekly_threshold_minutes)} a week`
      : opt('ot_formula'),
  },
  {
    id: 'ot_min', effect: 'live', area: 'Overtime', title: 'Ignore small overtime', keys: ['ot_minimum_minutes'],
    isOn: (v) => num(v.ot_minimum_minutes) > 0,
    summary: (v) => `A day's overtime under ${hm(v.ot_minimum_minutes)} is not counted`,
    offValues: { ot_minimum_minutes: 0 },
  },
  {
    id: 'ot_daily_cap', effect: 'live', area: 'Overtime', title: 'Daily overtime limit', keys: ['ot_daily_cap_minutes'],
    isOn: (v) => num(v.ot_daily_cap_minutes) > 0,
    summary: (v) => `At most ${hm(v.ot_daily_cap_minutes)} of overtime counted in a day`,
    offValues: { ot_daily_cap_minutes: 0 },
  },
  {
    id: 'ot_quarter_cap', effect: 'live', area: 'Overtime', title: 'Quarterly overtime limit', keys: ['ot_quarter_cap_minutes', 'ot_quarter_cap_action'],
    isOn: (v) => num(v.ot_quarter_cap_minutes) > 0,
    summary: (v) => `${hm(v.ot_quarter_cap_minutes)} a quarter · ${v.ot_quarter_cap_action === 'warn' ? 'warn only' : 'blocked beyond it'}`,
    offValues: { ot_quarter_cap_minutes: 0 },
  },
]

function fmtDate(iso: string | null | undefined): string {
  if (!iso) return ''
  const d = new Date(iso)
  return Number.isNaN(d.getTime()) ? '' : `${String(d.getDate()).padStart(2, '0')}-${String(d.getMonth() + 1).padStart(2, '0')}-${d.getFullYear()}`
}

export const SETTINGS_TOUR_PREFIX = 'hr-settings'
export function scrollToSetting(key: string) {
  const el = document.querySelector(`[data-tour="${SETTINGS_TOUR_PREFIX}-field-${key}"]`)
  if (el) el.scrollIntoView({ behavior: 'smooth', block: 'center' })
}

export default function HrRulesStatusPanel({ ctx }: { ctx: SettingsSectionCtx }) {
  const { payload, canEdit, unsaved, saveValues } = ctx
  const [filter, setFilter] = useState<'' | 'on' | 'off'>('')
  const [ask, setAsk] = useState<{ rule: Rule; turnOn: boolean } | null>(null)
  const [busy, setBusy] = useState(false)

  const known = useMemo(() => new Set(payload.specs.map((s) => s.key)), [payload.specs])
  const rules = useMemo(() => RULES.filter((r) => r.keys.every((k) => known.has(k))), [known])
  const opt: Opt = (key) => {
    const spec = payload.specs.find((s) => s.key === key)
    const v = payload.values[key]
    return spec?.options?.find((o) => o.value === String(v))?.label || String(v ?? '—')
  }
  const since = (r: Rule) => {
    const changed = r.keys.map((k) => payload.meta[k]).filter((m) => m?.updated_at)
      .sort((a, b) => String(b?.updated_at).localeCompare(String(a?.updated_at)))[0]
    return changed ? { date: fmtDate(changed.updated_at), by: changed.updated_by_name || '' } : null
  }
  const activeCount = rules.filter((r) => r.isOn(payload.values)).length
  const shown = rules.filter((r) => !filter || (filter === 'on') === r.isOn(payload.values))

  const confirm = async () => {
    if (!ask) return
    const { rule, turnOn } = ask
    setAsk(null)
    setBusy(true)
    await saveValues((turnOn ? rule.onValues : rule.offValues) || {}, `${rule.title} turned ${turnOn ? 'on' : 'off'}.`)
    setBusy(false)
  }

  return (
    <div style={sectionStyle} data-tour="hr-settings-rules-status">
      <div style={{ display: 'flex', alignItems: 'center', gap: 10, flexWrap: 'wrap', marginBottom: 6 }}>
        <h2 style={{ fontSize: 15, fontWeight: 700, color: TEXT.heading, margin: 0 }}>Rules in force</h2>
        <StatChip label="Active" value={activeCount} color="#15803d" active={filter === 'on'} onClick={() => setFilter(filter === 'on' ? '' : 'on')} />
        <StatChip label="Off" value={rules.length - activeCount} color="#64748b" active={filter === 'off'} onClick={() => setFilter(filter === 'off' ? '' : 'off')} />
      </div>
      <p style={{ ...hintStyle, margin: '0 0 12px' }}>
        Which attendance, leave and overtime rules apply right now, since when, and when a change takes effect.
        {unsaved > 0 && <b style={{ color: '#b45309' }}> Save or discard the {unsaved} unsaved change{unsaved === 1 ? '' : 's'} below before turning a rule on or off here.</b>}
      </p>
      <TableScroll maxHeight="none">
        <table style={{ width: '100%', borderCollapse: 'collapse' }}>
          <thead>
            <tr>
              <th style={thStyle}>Rule <RowCount count={shown.length} /></th>
              <th style={thStyle}>Status</th>
              <th style={thStyle}>What it does now</th>
              <th style={thStyle}>Since</th>
              <th style={thStyle} aria-label="Actions" />
            </tr>
          </thead>
          <tbody>
            {shown.map((r) => {
              const on = r.isOn(payload.values)
              const s = since(r)
              const lockedOff = !canEdit || unsaved > 0 || busy
              return (
                <tr key={r.id}>
                  <td style={tdStyle}>
                    <div style={{ fontWeight: 650, color: TEXT.heading }}>{r.title}</div>
                    <div style={{ fontSize: 11.5, color: TEXT.muted }}>{r.area}</div>
                  </td>
                  <td style={tdStyle}>
                    <span style={{
                      fontSize: 11.5, fontWeight: 700, padding: '2px 10px', borderRadius: 9999, whiteSpace: 'nowrap',
                      background: on ? '#dcfce7' : '#f1f5f9', color: on ? '#15803d' : '#64748b',
                    }}>{r.always ? 'Always on' : on ? 'Active' : 'Off'}</span>
                  </td>
                  <td style={{ ...tdStyle, color: on ? TEXT.body : TEXT.muted }}>
                    {on ? r.summary(payload.values, opt) : 'Not applied'}
                    <div style={{ fontSize: 11.5, color: TEXT.muted, marginTop: 2 }}>{EFFECT[r.effect]}</div>
                  </td>
                  <td style={{ ...tdStyle, whiteSpace: 'nowrap', fontSize: 12.5 }}>
                    {s ? <>{s.date}{s.by && <div style={{ fontSize: 11.5, color: TEXT.muted }}>by {s.by}</div>}</> : <span style={{ color: TEXT.muted }}>Built-in default</span>}
                  </td>
                  <td style={{ ...tdStyle, whiteSpace: 'nowrap', textAlign: 'right' }}>
                    <div style={{ display: 'inline-flex', gap: 14 }}>
                      {canEdit && !r.always && on && r.offValues && (
                        <button type="button" style={{ ...dangerActionStyle, opacity: lockedOff ? 0.5 : 1 }} disabled={lockedOff}
                          onClick={() => setAsk({ rule: r, turnOn: false })}>Turn off</button>
                      )}
                      {canEdit && !on && r.onValues && (
                        <button type="button" style={{ ...linkActionStyle, opacity: lockedOff ? 0.5 : 1 }} disabled={lockedOff}
                          onClick={() => setAsk({ rule: r, turnOn: true })}>Turn on</button>
                      )}
                      <button type="button" style={linkActionStyle} onClick={() => scrollToSetting(r.keys[0])}>
                        {!on && !r.onValues && canEdit ? 'Set up ↓' : 'Setting ↓'}
                      </button>
                    </div>
                  </td>
                </tr>
              )
            })}
          </tbody>
        </table>
      </TableScroll>
      {!canEdit && <p style={hintStyle}>Only people allowed to edit HR settings can turn rules on or off.</p>}
      <ConfirmDialog
        open={!!ask}
        title={ask ? `Turn ${ask.turnOn ? 'on' : 'off'} "${ask.rule.title}"?` : ''}
        message={ask ? (ask.turnOn
          ? `${ask.rule.summary({ ...payload.values, ...(ask.rule.onValues || {}) }, opt)}. ${EFFECT[ask.rule.effect]}`
          : `The rule stops applying. ${EFFECT[ask.rule.effect]}`) : ''}
        confirmLabel={ask?.turnOn ? 'Turn on' : 'Turn off'}
        danger={!ask?.turnOn}
        onConfirm={confirm}
        onCancel={() => setAsk(null)}
      />
    </div>
  )
}
