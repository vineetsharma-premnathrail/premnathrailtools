'use client'

import { TEXT } from '@/lib/theme'
import { secondaryBtnStyle, StatChip } from '@/components/shared/ui'

export interface HeaderChip {
  key: string
  label: string
  value: number
  color: string
  onClick: () => void
  active?: boolean
}

/** Title block + count chips. Every chip filters or switches the view when clicked (click again to undo). */
export default function OrgChartHeader({ title, subtitle, chips, onBack, backLabel = '← Back', rightExtra, banner }: {
  title: string
  subtitle?: React.ReactNode
  chips?: HeaderChip[]
  onBack?: () => void
  backLabel?: string
  rightExtra?: React.ReactNode
  banner?: React.ReactNode
}) {
  return (
    <div style={{ marginBottom: 12 }}>
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start', gap: 16, flexWrap: 'wrap', marginBottom: 12 }}>
        <div style={{ minWidth: 0 }}>
          <p style={{ fontSize: 11.5, fontWeight: 600, letterSpacing: '.05em', textTransform: 'uppercase', color: TEXT.muted, margin: '0 0 4px' }}>HR &amp; Administration</p>
          <h1 data-tour="hr-org-title" style={{ fontSize: 24, fontWeight: 700, color: TEXT.heading, margin: '0 0 3px', letterSpacing: '-.01em' }}>{title}</h1>
          {subtitle && <p style={{ fontSize: 13.5, color: TEXT.muted, margin: 0 }}>{subtitle}</p>}
        </div>
        <div style={{ display: 'flex', alignItems: 'center', gap: 8, flexWrap: 'wrap' }}>
          {rightExtra}
          {onBack && <button type="button" data-tour="hr-org-back" onClick={onBack} style={secondaryBtnStyle}>{backLabel}</button>}
        </div>
      </div>
      {banner}
      <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'flex-end', gap: 12, flexWrap: 'wrap' }}>
        {chips && chips.length > 0 && (
          <div data-tour="hr-org-counts" style={{ display: 'flex', gap: 8, flexWrap: 'wrap', alignItems: 'center' }}>
            {chips.map((c) => <StatChip key={c.key} label={c.label} value={c.value} color={c.color} onClick={c.onClick} active={c.active} />)}
          </div>
        )}
      </div>
    </div>
  )
}
