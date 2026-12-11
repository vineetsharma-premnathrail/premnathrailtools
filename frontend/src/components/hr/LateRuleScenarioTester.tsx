'use client'

// HR › Settings › "Try a late-coming scenario" (owner, 2026-12-11): lay out check-in times for a few days,
// pick the Repeated late coming policy (every Nth late day, per week or month, late after the grace time or
// after a clock time such as 10:00) and see which day becomes Half day / Absent. Apply saves that policy.
// Same rule as real punches (backend AttendanceRules.counts_late, routes/settings.late_scenario).
import { useEffect, useMemo, useState } from 'react'
import Select from '@/components/shared/Select'
import ConfirmDialog from '@/components/erp/ConfirmDialog'
import type { SettingsSectionCtx } from '@/components/shared/ModuleSettingsPage'
import { RuleStatusBar } from '@/components/hr/RuleStatusBar'
import { hrApi } from '@/lib/api'
import { TEXT, BORDER } from '@/lib/theme'
import { inputStyle, secondaryBtnStyle } from '@/components/shared/ui'
import { sectionStyle, ErrorBanner } from '@/components/hr/masters/masterUi'
import { extractErrorMessages } from '@/lib/validation'

type Kind = 'worked' | 'absent' | 'off'
type Day = { label: string; kind: Kind; check_in: string }
type Result = Awaited<ReturnType<typeof hrApi.lateScenario>>
type Policy = { action: string; every: number; period: string; after: string; after_time: string }

const w = (label: string, check_in: string): Day => ({ label, kind: 'worked', check_in })
const off = (label: string): Day => ({ label, kind: 'off', check_in: '' })
const ab = (label: string): Day => ({ label, kind: 'absent', check_in: '' })

const PRESETS: { name: string; days: Day[]; policy?: Partial<Policy> }[] = [
  {
    name: '1. 4th day after 10:00 in a month', policy: { action: 'half_day', every: 4, period: 'month', after: 'time', after_time: '10:00' },
    days: [w('Mon', '10:05'), w('Tue', '09:40'), w('Wed', '10:10'), w('Thu', '10:00'), w('Fri', '10:20'), w('Sat', '10:15')],
  },
  {
    name: '2. Week count restarts on Monday', policy: { action: 'half_day', every: 4, period: 'week', after: 'time', after_time: '10:00' },
    days: [w('Thu', '10:05'), w('Fri', '10:10'), w('Sat', '10:15'), off('Sun'), w('Mon', '10:20'), w('Tue', '10:25')],
  },
  {
    name: '3. Same days, counted per month', policy: { action: 'half_day', every: 4, period: 'month', after: 'time', after_time: '10:00' },
    days: [w('Thu', '10:05'), w('Fri', '10:10'), w('Sat', '10:15'), off('Sun'), w('Mon', '10:20'), w('Tue', '10:25')],
  },
  {
    name: '4. Late after grace time', policy: { action: 'half_day', every: 3, period: 'month', after: 'grace' },
    days: [w('Mon', '09:42'), w('Tue', '09:50'), ab('Wed'), w('Thu', '09:55'), w('Fri', '10:30')],
  },
]
const WEEK = ['Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat', 'Sun']
const nextLabel = (last?: string) => (last && WEEK.includes(last) ? WEEK[(WEEK.indexOf(last) + 1) % 7] : 'Day')
const labelSm: React.CSSProperties = { fontSize: 12, fontWeight: 600, color: TEXT.secondary }

export default function LateRuleScenarioTester({ ctx }: { ctx?: SettingsSectionCtx }) {
  const vals = ctx?.payload.values
  const saved: Policy = useMemo(() => ({
    action: String(vals?.att_late_count_action ?? 'off'),
    every: Number(vals?.att_late_count_days ?? 3) || 3,
    period: String(vals?.att_late_count_period ?? 'month'),
    after: String(vals?.att_late_count_after ?? 'grace'),
    after_time: String(vals?.att_late_count_after_time ?? '10:00'),
  }), [vals])
  const ruleOn = saved.action !== 'off'

  const [preset, setPreset] = useState(0)
  const [days, setDays] = useState<Day[]>(PRESETS[0].days)
  const [policy, setPolicy] = useState<Policy>({ ...saved, action: ruleOn ? saved.action : 'half_day', ...PRESETS[0].policy } as Policy)
  const [everyText, setEveryText] = useState(String(policy.every))
  const [shiftStart, setShiftStart] = useState('09:30')
  const [graceText, setGraceText] = useState('')
  const [result, setResult] = useState<Result | null>(null)
  const [error, setError] = useState<string[]>([])
  const [ask, setAsk] = useState<'apply' | 'off' | null>(null)

  const body = useMemo(() => {
    const g = graceText.trim()
    return {
      days: days.map((d) => ({ label: d.label, check_in: d.kind === 'worked' ? d.check_in : '', off: d.kind === 'off' })),
      shift_start: shiftStart, ...(g !== '' && Number.isFinite(Number(g)) ? { grace: Number(g) } : {}),
      action: policy.action, every: policy.every, period: policy.period, after: policy.after,
      ...(policy.after === 'time' ? { after_time: policy.after_time } : {}),
    }
  }, [days, shiftStart, graceText, policy])

  useEffect(() => {
    let cancelled = false
    const t = setTimeout(() => {
      hrApi.lateScenario(body)
        .then((r) => { if (!cancelled) { setResult(r); setError([]) } })
        .catch((err) => { if (!cancelled) setError(extractErrorMessages(err, "Couldn't check this scenario — check the times (HH:MM) and try again.")) })
    }, 250)
    return () => { cancelled = true; clearTimeout(t) }
  }, [body])

  const setDay = (i: number, patch: Partial<Day>) => { setPreset(-1); setDays((ds) => ds.map((x, j) => (j === i ? { ...x, ...patch } : x))) }
  const setPol = (patch: Partial<Policy>) => { setPreset(-1); setPolicy((p) => ({ ...p, ...patch })) }
  const applyPreset = (i: number) => {
    setPreset(i)
    setDays(PRESETS[i].days)
    const p = { ...policy, ...PRESETS[i].policy }
    setPolicy(p)
    setEveryText(String(p.every))
  }

  const same = ruleOn && policy.action === saved.action && policy.every === saved.every && policy.period === saved.period
    && policy.after === saved.after && (policy.after !== 'time' || policy.after_time === saved.after_time)
  const meta = ctx ? ['att_late_count_action', 'att_late_count_days', 'att_late_count_period', 'att_late_count_after', 'att_late_count_after_time']
    .map((k) => ctx.payload.meta[k]).filter((m) => m?.updated_at)
    .sort((a, b) => String(b?.updated_at).localeCompare(String(a?.updated_at)))[0] : undefined
  const describe = (p: Policy) => `every ${p.every} days late ${p.after === 'time' ? `after ${p.after_time}` : 'after the grace time'} in a ${p.period === 'week' ? 'week (Mon–Sun)' : 'month'} → ${p.action === 'absent' ? 'Absent' : 'Half day'}`
  const doSave = async () => {
    if (!ctx) return
    const what = ask
    setAsk(null)
    await ctx.saveValues(what === 'off' ? { att_late_count_action: 'off' } : {
      att_late_count_action: policy.action, att_late_count_days: policy.every, att_late_count_period: policy.period,
      att_late_count_after: policy.after, ...(policy.after === 'time' ? { att_late_count_after_time: policy.after_time } : {}),
    }, what === 'off' ? 'Repeated late coming turned off.' : 'Repeated late coming applied with the policy picked in the tester.')
  }

  return (
    <div style={{ ...sectionStyle, marginTop: 20 }} data-tour="hr-settings-late-tester">
      <h3 style={{ fontSize: 15, fontWeight: 700, color: TEXT.heading, margin: '0 0 4px' }}>Try a late-coming scenario</h3>
      <p style={{ fontSize: 12.5, color: TEXT.muted, margin: '0 0 14px' }}>
        Pick a ready scenario or type check-in times, then see which day the Repeated late coming rule marks Half day or Absent.
        A day named Mon starts a new week. Nothing is saved until you press Apply.
      </p>
      {ctx && (
        <RuleStatusBar on={ruleOn} name="Repeated late coming" meta={meta}
          detail={ruleOn ? describe(saved) : 'Late days do not change the day status.'}
          canEdit={ctx.canEdit} unsaved={ctx.unsaved}
          applyLabel={same ? null : ruleOn ? 'Apply the policy picked below' : 'Turn on with the policy picked below'}
          onApply={() => setAsk('apply')} onTurnOff={ruleOn ? () => setAsk('off') : undefined} tour="hr-settings-late-status" />
      )}

      <div style={{ display: 'flex', gap: 6, flexWrap: 'wrap', marginBottom: 14 }}>
        {PRESETS.map((p, i) => (
          <button key={p.name} type="button" onClick={() => applyPreset(i)}
            style={{ ...secondaryBtnStyle, fontSize: 12, padding: '4px 10px', ...(preset === i ? { borderColor: '#FF7A45', color: '#C2410C', background: '#FFF7ED' } : {}) }}>
            {p.name}
          </button>
        ))}
      </div>

      <div style={{ display: 'flex', gap: 14, flexWrap: 'wrap', marginBottom: 14, alignItems: 'flex-end' }}>
        <div style={{ width: 150 }}>
          <label style={labelSm} htmlFor="late-t-action">Mark the day</label>
          <Select id="late-t-action" value={policy.action === 'absent' ? 'absent' : 'half_day'} onChange={(e) => setPol({ action: e.target.value })} style={{ ...inputStyle, marginTop: 4 }}>
            <option value="half_day">Half day</option>
            <option value="absent">Absent</option>
          </Select>
        </div>
        <div style={{ width: 110 }}>
          <label style={labelSm} htmlFor="late-t-every">Every (late days)</label>
          <input id="late-t-every" inputMode="numeric" value={everyText} style={{ ...inputStyle, marginTop: 4 }}
            onChange={(e) => {
              setEveryText(e.target.value)
              const n = Number(e.target.value)
              if (Number.isInteger(n) && n >= 1 && n <= 31) setPol({ every: n })
            }} />
        </div>
        <div style={{ width: 200 }}>
          <label style={labelSm} htmlFor="late-t-period">Counted per</label>
          <Select id="late-t-period" value={policy.period} onChange={(e) => setPol({ period: e.target.value })} style={{ ...inputStyle, marginTop: 4 }}>
            <option value="month">Month</option>
            <option value="week">Week (Mon–Sun)</option>
          </Select>
        </div>
        <div style={{ width: 230 }}>
          <label style={labelSm} htmlFor="late-t-after">A day counts as late when</label>
          <Select id="late-t-after" value={policy.after} onChange={(e) => setPol({ after: e.target.value })} style={{ ...inputStyle, marginTop: 4 }}>
            <option value="grace">After shift start + grace</option>
            <option value="time">After a clock time</option>
          </Select>
        </div>
        {policy.after === 'time' && (
          <div style={{ width: 120 }}>
            <label style={labelSm} htmlFor="late-t-time">Clock time</label>
            <input id="late-t-time" type="time" value={policy.after_time} onChange={(e) => setPol({ after_time: e.target.value })} style={{ ...inputStyle, marginTop: 4 }} />
          </div>
        )}
        <div style={{ width: 120 }}>
          <label style={labelSm} htmlFor="late-t-shift">Shift starts</label>
          <input id="late-t-shift" type="time" value={shiftStart} onChange={(e) => setShiftStart(e.target.value)} style={{ ...inputStyle, marginTop: 4 }} />
        </div>
        <div style={{ width: 130 }}>
          <label style={labelSm} htmlFor="late-t-grace">Grace (min)</label>
          <input id="late-t-grace" inputMode="numeric" value={graceText} placeholder={result ? String(result.grace) : ''}
            onChange={(e) => setGraceText(e.target.value)} style={{ ...inputStyle, marginTop: 4 }} />
        </div>
      </div>

      <div style={{ display: 'flex', gap: 10, flexWrap: 'wrap', alignItems: 'stretch' }}>
        {days.map((day, i) => {
          const r = result?.days[i]
          const hit = !!r?.marked
          return (
            <div key={i} style={{ width: 170, border: `1px solid ${hit ? '#FDBA74' : BORDER.light}`, background: hit ? '#FFF7ED' : '#fff', borderRadius: 12, padding: 10 }}>
              <div style={{ display: 'flex', gap: 6, alignItems: 'center', marginBottom: 6 }}>
                <input aria-label={`Day ${i + 1} name`} value={day.label} maxLength={30} onChange={(e) => setDay(i, { label: e.target.value })}
                  style={{ ...inputStyle, flex: 1, fontWeight: 600 }} />
                <button type="button" aria-label={`Remove ${day.label || `day ${i + 1}`}`} disabled={days.length <= 1}
                  onClick={() => { setPreset(-1); setDays((ds) => ds.filter((_, j) => j !== i)) }}
                  style={{ ...secondaryBtnStyle, width: 34, padding: 0, justifyContent: 'center' }}>×</button>
              </div>
              <Select aria-label={`${day.label || `Day ${i + 1}`} type`} value={day.kind}
                onChange={(e) => setDay(i, { kind: e.target.value as Kind, check_in: e.target.value === 'worked' ? (day.check_in || '09:30') : '' })} style={inputStyle}>
                <option value="worked">Came in at</option>
                <option value="absent">Absent</option>
                <option value="off">Weekly off / holiday</option>
              </Select>
              {day.kind === 'worked' && (
                <input type="time" aria-label={`${day.label || `Day ${i + 1}`} check-in`} value={day.check_in}
                  onChange={(e) => setDay(i, { check_in: e.target.value })} style={{ ...inputStyle, marginTop: 6 }} />
              )}
              <p style={{ fontSize: 12, margin: '8px 0 0', color: hit ? '#C2410C' : r?.counts ? '#b45309' : TEXT.muted, fontWeight: hit ? 650 : 400 }}>
                {r ? r.result : '…'}
              </p>
            </div>
          )
        })}
        <button type="button" disabled={days.length >= 31}
          onClick={() => { setPreset(-1); setDays((ds) => [...ds, w(nextLabel(ds[ds.length - 1]?.label), '10:05')]) }}
          style={{ ...secondaryBtnStyle, alignSelf: 'center' }}>+ Add day</button>
      </div>

      <ErrorBanner errors={error} />
      {result && (
        <div style={{ marginTop: 14, padding: '10px 14px', borderRadius: 10, background: result.marked ? '#FFF7ED' : '#F1F5F9' }}>
          <p style={{ fontSize: 13.5, fontWeight: 650, color: TEXT.heading, margin: 0 }}>{result.verdict}</p>
          {!result.rule_on && (
            <p style={{ fontSize: 12, color: TEXT.muted, margin: '4px 0 0' }}>
              Repeated late coming is OFF, so real attendance is not marked this way until it is applied.
            </p>
          )}
        </div>
      )}
      <ConfirmDialog open={!!ask} danger={ask === 'off'}
        title={ask === 'off' ? 'Turn off Repeated late coming?' : 'Apply this late-coming policy?'}
        message={ask === 'off'
          ? 'Late days stop changing the day status. Days already built from punches keep their status until they are recalculated.'
          : `Repeated late coming ON: ${describe(policy)}. It applies to days built from punches from now on (new punches or a recalculation); days already built keep their status until recalculated.`}
        confirmLabel={ask === 'off' ? 'Turn off' : 'Apply'} onConfirm={doSave} onCancel={() => setAsk(null)} />
    </div>
  )
}
