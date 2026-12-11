'use client'

// HR › Settings › "Try a sandwich scenario": lay out a few days, pick the policy, see what the sandwich
// rule charges. Uses the same rule as real leave requests (backend services/leave.sandwich_charged).
import { useEffect, useMemo, useState } from 'react'
import Select from '@/components/shared/Select'
import { hrApi } from '@/lib/api'
import { TEXT, BORDER } from '@/lib/theme'
import { inputStyle, secondaryBtnStyle } from '@/components/shared/ui'
import { sectionStyle, ErrorBanner } from '@/components/hr/masters/masterUi'
import { extractErrorMessages } from '@/lib/validation'
import ConfirmDialog from '@/components/erp/ConfirmDialog'
import type { SettingsSectionCtx } from '@/components/shared/ModuleSettingsPage'
import { RuleStatusBar } from '@/components/hr/RuleStatusBar'

type Day = { label: string; status: string }
type Result = Awaited<ReturnType<typeof hrApi.sandwichScenario>>

const STATUSES: [string, string][] = [
  ['leave_full', 'Leave — full day'],
  ['leave_first_half', 'Leave — first half'],
  ['leave_second_half', 'Leave — second half'],
  ['present', 'Present'],
  ['half_present', 'Half-day present'],
  ['holiday', 'Holiday'],
  ['weekly_off', 'Weekly off'],
  ['holiday_worked', 'Holiday — worked'],
  ['weekly_off_worked', 'Weekly off — worked'],
]
const SCOPES: [string, string][] = [
  ['', 'Saved setting'],
  ['both_sides', 'Only between two leaves'],
  ['flanked', 'Also a leave between non-working days'],
  ['either_side', 'Any off day next to a leave'],
]
const HALVES: [string, string][] = [
  ['', 'Saved setting'],
  ['adjacent_half', 'Half next to the off days counts'],
  ['any_half', 'Any half day counts'],
  ['full_only', 'Only full days count'],
]

const d = (label: string, status: string): Day => ({ label, status })
const PRESETS: { name: string; days: Day[] }[] = [
  { name: '1. Sat leave, Sun off, Mon leave', days: [d('Sat', 'leave_full'), d('Sun', 'weekly_off'), d('Mon', 'leave_full')] },
  { name: '2. Fri leave, Sat holiday, Sun off, Mon leave', days: [d('Fri', 'leave_full'), d('Sat', 'holiday'), d('Sun', 'weekly_off'), d('Mon', 'leave_full')] },
  { name: '3. Fri holiday, Sat leave, Sun off', days: [d('Thu', 'present'), d('Fri', 'holiday'), d('Sat', 'leave_full'), d('Sun', 'weekly_off'), d('Mon', 'present')] },
  { name: '4. Half day on both sides', days: [d('Fri', 'leave_second_half'), d('Sat', 'holiday'), d('Sun', 'weekly_off'), d('Mon', 'leave_first_half')] },
  { name: '5. Half day + full day', days: [d('Fri', 'leave_second_half'), d('Sat', 'holiday'), d('Sun', 'weekly_off'), d('Mon', 'leave_full')] },
  { name: '6. No leave (present)', days: [d('Fri', 'present'), d('Sat', 'holiday'), d('Sun', 'weekly_off'), d('Mon', 'present')] },
  { name: '7. Half-day present', days: [d('Fri', 'half_present'), d('Sat', 'holiday'), d('Sun', 'weekly_off'), d('Mon', 'present')] },
]
const WEEK = ['Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat', 'Sun']
const nextLabel = (last?: string) => (last && WEEK.includes(last) ? WEEK[(WEEK.indexOf(last) + 1) % 7] : `Day`)

export default function SandwichScenarioTester({ ctx }: { ctx?: SettingsSectionCtx }) {
  const [days, setDays] = useState<Day[]>(PRESETS[0].days)
  const [preset, setPreset] = useState(0)
  const [scope, setScope] = useState('')
  const [half, setHalf] = useState('')
  const [result, setResult] = useState<Result | null>(null)
  const [error, setError] = useState<string[]>([])
  const [ask, setAsk] = useState<'apply' | 'off' | null>(null)

  const body = useMemo(() => ({ days, ...(scope ? { scope } : {}), ...(half ? { half_day: half } : {}) }), [days, scope, half])
  useEffect(() => {
    let cancelled = false
    const t = setTimeout(() => {
      hrApi.sandwichScenario(body)
        .then((r) => { if (!cancelled) { setResult(r); setError([]) } })
        .catch((err) => { if (!cancelled) setError(extractErrorMessages(err, "Couldn't check this scenario — try again.")) })
    }, 200)
    return () => { cancelled = true; clearTimeout(t) }
  }, [body])

  const setDay = (i: number, patch: Partial<Day>) => { setPreset(-1); setDays((ds) => ds.map((x, j) => (j === i ? { ...x, ...patch } : x))) }
  const applyPreset = (i: number) => { setPreset(i); setDays(PRESETS[i].days) }
  const scopeName = (v?: string) => SCOPES.find(([k]) => k === v)?.[1] || v
  const halfName = (v?: string) => HALVES.find(([k]) => k === v)?.[1] || v

  // Saved policy (from the settings page) vs the one picked here.
  const vals = ctx?.payload.values
  const ruleOn = vals?.leave_sandwich_rule === true
  const savedScope = String(vals?.leave_sandwich_scope ?? '')
  const savedHalf = String(vals?.leave_sandwich_half_day ?? '')
  const pickScope = scope || savedScope
  const pickHalf = half || savedHalf
  const sameAsSaved = ruleOn && pickScope === savedScope && pickHalf === savedHalf
  const meta = ctx ? ['leave_sandwich_rule', 'leave_sandwich_scope', 'leave_sandwich_half_day']
    .map((k) => ctx.payload.meta[k]).filter((m) => m?.updated_at)
    .sort((a, b) => String(b?.updated_at).localeCompare(String(a?.updated_at)))[0] : undefined
  const doSave = async () => {
    if (!ctx) return
    const what = ask
    setAsk(null)
    const ok = await ctx.saveValues(what === 'off' ? { leave_sandwich_rule: false }
      : { leave_sandwich_rule: true, leave_sandwich_scope: pickScope, leave_sandwich_half_day: pickHalf },
    what === 'off' ? 'Sandwich rule turned off.' : 'Sandwich rule applied with the policy picked in the tester.')
    if (ok) { setScope(''); setHalf('') }
  }

  return (
    <div style={{ ...sectionStyle, marginTop: 20 }} data-tour="hr-settings-sandwich-tester">
      <h3 style={{ fontSize: 15, fontWeight: 700, color: TEXT.heading, margin: '0 0 4px' }}>Try a sandwich scenario</h3>
      <p style={{ fontSize: 12.5, color: TEXT.muted, margin: '0 0 14px' }}>
        Pick a ready scenario or set each day yourself, then see which weekly offs and holidays the sandwich rule counts as leave.
        Nothing is saved until you press Apply.
      </p>
      {ctx && (
        <RuleStatusBar on={ruleOn} name="Sandwich rule" meta={meta}
          detail={ruleOn ? `${scopeName(savedScope)} · ${halfName(savedHalf)}` : 'Leave requests count working days only.'}
          canEdit={ctx.canEdit} unsaved={ctx.unsaved}
          applyLabel={sameAsSaved ? null : ruleOn ? 'Apply the policy picked below' : 'Turn on with the policy picked below'}
          onApply={() => setAsk('apply')} onTurnOff={ruleOn ? () => setAsk('off') : undefined} tour="hr-settings-sandwich-status" />
      )}

      <div style={{ display: 'flex', gap: 6, flexWrap: 'wrap', marginBottom: 14 }}>
        {PRESETS.map((p, i) => (
          <button key={p.name} type="button" onClick={() => applyPreset(i)}
            style={{ ...secondaryBtnStyle, fontSize: 12, padding: '4px 10px', ...(preset === i ? { borderColor: '#FF7A45', color: '#C2410C', background: '#FFF7ED' } : {}) }}>
            {p.name}
          </button>
        ))}
      </div>

      <div style={{ display: 'flex', gap: 14, flexWrap: 'wrap', marginBottom: 14 }}>
        <div style={{ minWidth: 260 }}>
          <label style={{ fontSize: 12, fontWeight: 600, color: TEXT.secondary }}>Which off days count</label>
          <Select value={scope} onChange={(e) => setScope(e.target.value)} style={{ ...inputStyle, marginTop: 4 }}>
            {SCOPES.map(([k, v]) => <option key={k} value={k}>{v}</option>)}
          </Select>
        </div>
        <div style={{ minWidth: 260 }}>
          <label style={{ fontSize: 12, fontWeight: 600, color: TEXT.secondary }}>Half-day leave</label>
          <Select value={half} onChange={(e) => setHalf(e.target.value)} style={{ ...inputStyle, marginTop: 4 }}>
            {HALVES.map(([k, v]) => <option key={k} value={k}>{v}</option>)}
          </Select>
        </div>
      </div>

      <div style={{ display: 'flex', gap: 10, flexWrap: 'wrap', alignItems: 'stretch' }}>
        {days.map((day, i) => {
          const r = result?.days[i]
          const hit = !!r?.sandwich
          return (
            <div key={i} style={{ width: 190, border: `1px solid ${hit ? '#FDBA74' : BORDER.light}`, background: hit ? '#FFF7ED' : '#fff', borderRadius: 12, padding: 10 }}>
              <div style={{ display: 'flex', gap: 6, alignItems: 'center', marginBottom: 6 }}>
                <input aria-label={`Day ${i + 1} name`} value={day.label} maxLength={30} onChange={(e) => setDay(i, { label: e.target.value })}
                  style={{ ...inputStyle, flex: 1, fontWeight: 600 }} />
                <button type="button" aria-label={`Remove ${day.label || `day ${i + 1}`}`} disabled={days.length <= 1}
                  onClick={() => { setPreset(-1); setDays((ds) => ds.filter((_, j) => j !== i)) }}
                  style={{ ...secondaryBtnStyle, width: 34, padding: 0, justifyContent: 'center' }}>×</button>
              </div>
              <Select aria-label={`${day.label || `Day ${i + 1}`} status`} value={day.status} onChange={(e) => setDay(i, { status: e.target.value })} style={inputStyle}>
                {STATUSES.map(([k, v]) => <option key={k} value={k}>{v}</option>)}
              </Select>
              <p style={{ fontSize: 12, margin: '8px 0 0', color: hit ? '#C2410C' : TEXT.muted, fontWeight: hit ? 650 : 400 }}>
                {!r ? '…' : hit ? 'Counted as leave (sandwich)' : r.leave ? `Leave: ${r.leave} day` : 'Not counted'}
              </p>
            </div>
          )
        })}
        <button type="button" disabled={days.length >= 31} onClick={() => { setPreset(-1); setDays((ds) => [...ds, d(nextLabel(ds[ds.length - 1]?.label), 'present')]) }}
          style={{ ...secondaryBtnStyle, alignSelf: 'center' }}>+ Add day</button>
      </div>

      <ErrorBanner errors={error} />
      <ConfirmDialog open={!!ask} danger={ask === 'off'}
        title={ask === 'off' ? 'Turn off the Sandwich rule?' : 'Apply this sandwich policy?'}
        message={ask === 'off'
          ? 'Weekly offs and holidays between leaves stop being counted as leave. Applies to new leave requests, and to pending requests when they are approved.'
          : `Sandwich rule ON: ${scopeName(pickScope)} · ${halfName(pickHalf)}. Applies to new leave requests, and to pending requests when they are approved. Leave already approved is not changed.`}
        confirmLabel={ask === 'off' ? 'Turn off' : 'Apply'} onConfirm={doSave} onCancel={() => setAsk(null)} />
      {result && (
        <div style={{ marginTop: 14, padding: '10px 14px', borderRadius: 10, background: result.sandwich_days ? '#FFF7ED' : '#F1F5F9' }}>
          <p style={{ fontSize: 13.5, fontWeight: 650, color: TEXT.heading, margin: 0 }}>{result.verdict}</p>
          <p style={{ fontSize: 12, color: TEXT.muted, margin: '4px 0 0' }}>
            Policy: {scopeName(result.scope)} · {halfName(result.half_day)}
            {!result.rule_on && ' · The Sandwich rule is OFF, so real leave requests are not charged this way until it is applied.'}
          </p>
        </div>
      )}
    </div>
  )
}
