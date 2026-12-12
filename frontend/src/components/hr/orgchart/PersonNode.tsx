'use client'

import { memo } from 'react'
import { Handle, Position, type NodeProps } from '@xyflow/react'
import { CaretDown, CaretUp } from '@phosphor-icons/react'
import { Pill } from '@/components/shared/ui'
import { TEXT } from '@/lib/theme'
import { useOrgChart } from './OrgChartContext'
import { CARD_H, CARD_W, type PersonNodeData } from './layout'
import { initials } from './tree'

const AVATAR_COLORS = ['#FF7A45', '#2563EB', '#16A34A', '#7C3AED', '#0891B2', '#DB2777', '#CA8A04', '#475569']

function hash(s: string): number {
  let h = 0
  for (let i = 0; i < s.length; i++) h = (h * 31 + s.charCodeAt(i)) | 0
  return Math.abs(h)
}

/** Photo, or initials when there is none (or while exporting a photo the browser may not read). */
export function PersonAvatar({ name, url, size = 44, seed }: { name: string; url?: string | null; size?: number; seed: string }) {
  const color = AVATAR_COLORS[hash(seed) % AVATAR_COLORS.length]
  if (url && /^(https?:|data:|blob:)/.test(url)) {
    // eslint-disable-next-line @next/next/no-img-element
    return <img src={url} alt="" draggable={false} style={{ width: size, height: size, borderRadius: '50%', objectFit: 'cover', flex: 'none', background: '#f1f5f9' }} />
  }
  return (
    <span aria-hidden="true" style={{ width: size, height: size, borderRadius: '50%', background: `${color}1f`, color, display: 'inline-flex', alignItems: 'center', justifyContent: 'center', fontSize: Math.round(size * 0.37), fontWeight: 700, flex: 'none', letterSpacing: '.02em' }}>
      {initials(name)}
    </span>
  )
}

export const cardBase: React.CSSProperties = {
  position: 'relative', width: CARD_W, height: CARD_H, boxSizing: 'border-box', borderRadius: 14,
  background: 'linear-gradient(180deg, rgba(255,255,255,.96), rgba(250,251,252,.92))',
  border: '1px solid rgba(15,23,42,.09)', boxShadow: '0 1px 2px rgba(15,23,42,.05)',
  display: 'flex', alignItems: 'center', gap: 12, padding: '0 14px', cursor: 'pointer', fontFamily: 'inherit',
}

const line = (extra: React.CSSProperties): React.CSSProperties => ({ overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap', margin: 0, ...extra })

export function TeamToggle({ nodeKey, count, expanded }: { nodeKey: string; count: number; expanded: boolean }) {
  const { onToggle } = useOrgChart()
  const Caret = expanded ? CaretUp : CaretDown
  return (
    // ui-audit-ignore-next-line custom-button — chart expand/collapse affordance on the card edge, not a form button
    <button
      type="button"
      className="nodrag nopan"
      aria-label={`${expanded ? 'Collapse' : 'Expand'} the team (${count})`}
      aria-expanded={expanded}
      title={`${expanded ? 'Hide' : 'Show'} ${count} direct report${count === 1 ? '' : 's'}`}
      onClick={(e) => { e.stopPropagation(); onToggle(nodeKey) }}
      onDoubleClick={(e) => e.stopPropagation()}
      style={{ position: 'absolute', left: '50%', bottom: -13, transform: 'translateX(-50%)', display: 'inline-flex', alignItems: 'center', justifyContent: 'center', gap: 3, height: 26, minWidth: 44, boxSizing: 'border-box', borderRadius: 13, border: '1px solid rgba(15,23,42,.14)', background: '#fff', color: '#475569', fontSize: 12, fontWeight: 600, cursor: 'pointer', fontFamily: 'inherit', boxShadow: '0 1px 2px rgba(15,23,42,.08)' }}
    >
      <Caret size={11} weight="bold" aria-hidden="true" />
      {count}
    </button>
  )
}

function PersonNodeBase({ data }: NodeProps) {
  const d = data as PersonNodeData
  const ctx = useOrgChart()
  const n = ctx.nodes.get(d.key)
  if (!n) return null
  const photo = ctx.photoOverride ? (ctx.photoOverride.get(n.key) ?? null) : n.photo_url
  const directCount = ctx.direct.get(n.key) ?? 0
  const totalCount = ctx.total.get(n.key) ?? 0
  // Department on top of the card, above the name (owner, 2026-12-11); the last line keeps ID · plant.
  const where = [n.employee_code, n.branch].filter(Boolean).join(' · ')
  const pending = n.hr?.pending_change_no
  const flags: React.ReactNode[] = []
  if (n.hr?.manager_left) flags.push(<Pill key="ml" label="Manager left" hex="#B45309" />)
  if (n.hr?.manager_not_in_hr) flags.push(<Pill key="mn" label="Manager not in HR" hex="#64748B" />)
  if (ctx.noManager.has(n.key) && !n.hr?.manager_left && !n.hr?.manager_not_in_hr) flags.push(<Pill key="nm" label="No manager set" hex="#B45309" title="Nobody is set as this person's manager, so they show on their own at the top. Set the manager on their employee record (HR › Employees › Edit)." />)
  if (n.hr?.structure_mismatch) flags.push(<Pill key="sm" label="Not in line with position" hex="#7C3AED" />)
  return (
    <div
      className="org-card"
      data-org-key={n.key}
      role="button"
      tabIndex={0}
      aria-label={`${n.name}${n.designation ? `, ${n.designation}` : ''}${directCount ? `, ${directCount} direct reports` : ''}. Enter opens the profile${d.hasKids ? ', Space opens or closes the team' : ''}.`}
      onKeyDown={(e) => {
        if (e.key === 'Enter') { e.preventDefault(); ctx.onSelect(n.key) }
        else if (e.key === ' ' && d.hasKids) { e.preventDefault(); ctx.onToggle(n.key) }
      }}
      style={cardBase}
    >
      <Handle type="target" position={Position.Top} isConnectable={false} style={{ opacity: 0, pointerEvents: 'none' }} />
      <Handle id="left" type="target" position={Position.Left} isConnectable={false} style={{ opacity: 0, pointerEvents: 'none', top: '50%' }} />
      <Handle type="source" position={Position.Bottom} isConnectable={false} style={{ opacity: 0, pointerEvents: 'none' }} />
      {pending && (
        <span style={{ position: 'absolute', top: -10, right: 12 }}>
          <Pill label={`Change pending ${pending}`} hex="#D97706" title="A reporting change is waiting for approval. The chart changes only after it is approved." />
        </span>
      )}
      <PersonAvatar name={n.name} url={photo} seed={n.key} />
      <div style={{ minWidth: 0, flex: 1 }}>
        <p style={line({ fontSize: 10.5, fontWeight: 700, letterSpacing: '.04em', textTransform: 'uppercase', color: n.department ? '#c2410c' : TEXT.muted, marginBottom: 1 })}
          title={n.department || 'No department set on the employee record'}>{n.department || 'No department'}</p>
        <p style={line({ fontSize: 13.5, fontWeight: 650, color: TEXT.heading, letterSpacing: '-.005em' })} title={n.name}>{n.name}</p>
        <p style={line({ fontSize: 12, color: '#475569', marginTop: 1 })} title={n.designation || undefined}>{n.designation || 'No designation'}</p>
        <p style={line({ fontSize: 11.5, color: TEXT.muted, marginTop: 1 })} title={where || undefined}>{where || '—'}</p>
        {flags.length > 0 && <div style={{ display: 'flex', gap: 4, marginTop: 3 }}>{flags}</div>}
      </div>
      {d.hasKids && <TeamToggle nodeKey={n.key} count={directCount} expanded={d.expanded} />}
      {d.hasKids && totalCount > directCount && (
        <span title={`${totalCount} people in this team in total`} style={{ position: 'absolute', right: 10, bottom: 6, fontSize: 10.5, color: TEXT.muted }}>{totalCount} total</span>
      )}
    </div>
  )
}

export default memo(PersonNodeBase)
