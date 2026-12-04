'use client'

import Link from 'next/link'
import { X } from '@phosphor-icons/react'
import { Pill, smallSecondaryBtnStyle } from '@/components/shared/ui'
import { linkActionStyle } from '@/components/hr/masters/masterUi'
import { TEXT } from '@/lib/theme'
import { recordPath } from '@/lib/recordRef'
import { PersonAvatar } from './PersonNode'
import { formatDMY, type OrgTree } from './tree'
import type { OrgCan, OrgNode } from './types'

const row: React.CSSProperties = { display: 'flex', justifyContent: 'space-between', gap: 12, padding: '7px 0', borderBottom: '1px solid rgba(15,23,42,.06)', fontSize: 13 }
const label: React.CSSProperties = { color: TEXT.muted, flex: 'none' }
const value: React.CSSProperties = { color: TEXT.heading, textAlign: 'right', minWidth: 0, wordBreak: 'break-word' }

function Row({ k, children }: { k: string; children: React.ReactNode }) {
  if (children === null || children === undefined || children === false || children === '') return null
  return <div style={row}><span style={label}>{k}</span><span style={value}>{children}</span></div>
}

function safePath(base: string, n: OrgNode, key: 'user_id' | 'profile_id'): string | null {
  try { return recordPath(base, n as unknown as object, key) } catch { return null }
}

export default function ProfilePanel({ node, tree, can, onClose, onSelect, onFocusTeam, overlay }: {
  node: OrgNode | null
  tree: OrgTree
  can: OrgCan
  onClose: () => void
  onSelect: (key: string) => void
  onFocusTeam: (key: string) => void
  /** Phone width: the panel covers the chart. */
  overlay: boolean
}) {
  const shell: React.CSSProperties = overlay
    ? { position: 'absolute', inset: 0, zIndex: 6, borderRadius: 16 }
    : { width: 344, flex: 'none', borderRadius: 16 }

  const header = (title: string, sub?: string) => (
    <div style={{ display: 'flex', alignItems: 'flex-start', gap: 8, marginBottom: 6 }}>
      <div style={{ flex: 1, minWidth: 0 }}>
        <h2 style={{ fontSize: 17, fontWeight: 700, color: TEXT.heading, margin: 0, wordBreak: 'break-word' }}>{title}</h2>
        {sub && <p style={{ fontSize: 12.5, color: TEXT.muted, margin: '2px 0 0' }}>{sub}</p>}
      </div>
      <button type="button" aria-label="Close the panel" title="Close" onClick={onClose}
        style={{ width: 30, height: 30, flex: 'none', border: 'none', background: 'none', color: TEXT.muted, cursor: 'pointer', display: 'inline-flex', alignItems: 'center', justifyContent: 'center', borderRadius: 8 }}>
        <X size={18} />
      </button>
    </div>
  )

  const box = (children: React.ReactNode) => (
    <aside data-tour="hr-org-panel" aria-label="Details" style={{ ...shell, background: '#fff', border: '1px solid rgba(15,23,42,.08)', boxShadow: '0 4px 16px rgba(15,23,42,.06)', overflowY: 'auto', padding: 18, boxSizing: 'border-box' }}>
      {children}
    </aside>
  )

  if (!node) return null

  const manager = tree.parent.get(node.key) ? tree.byKey.get(tree.parent.get(node.key) as string) : null
  const direct = tree.direct.get(node.key) ?? 0
  const total = tree.total.get(node.key) ?? 0
  const reports = (tree.children.get(node.key) || []).map((k) => tree.byKey.get(k)).filter(Boolean) as OrgNode[]

  // ---- Person --------------------------------------------------------------
  const hr = node.hr
  const fullRecord = can.view_hr_extras
    ? node.has_login === false || !node.user_id ? safePath('/dashboard/hr/employees/workers', node, 'profile_id') : safePath('/dashboard/hr/employees', node, 'user_id')
    : null
  return box(
    <>
      <div style={{ display: 'flex', gap: 12, alignItems: 'flex-start', marginBottom: 10 }}>
        <PersonAvatar name={node.name} url={node.photo_url} seed={node.key} size={60} />
        <div style={{ flex: 1, minWidth: 0 }}>
          {header(node.name, [node.employee_code, node.designation].filter(Boolean).join(' · ') || undefined)}
        </div>
      </div>
      <div style={{ display: 'flex', gap: 6, flexWrap: 'wrap', marginBottom: 8 }}>
        {hr?.manager_left && <Pill label="Manager left" hex="#B45309" />}
        {hr && node.has_login === false && <Pill label="No portal login" hex="#64748B" />}
        {hr?.manager_not_in_hr && <Pill label="Manager not in HR" hex="#64748B" />}
      </div>
      <Row k="Department">{node.department}</Row>
      <Row k="Plant">{node.branch}</Row>
      <Row k="Reports to">{manager ? <button type="button" style={linkActionStyle} onClick={() => onSelect(manager.key)}>{manager.name}</button> : 'Nobody (top of the chart)'}</Row>
      <Row k="Team">{direct || total ? `${direct} direct · ${total} in total` : 'No direct reports'}</Row>
      <Row k="Work email">{node.work_email ? <a href={`mailto:${node.work_email}`} style={{ color: '#2563eb' }}>{node.work_email}</a> : null}</Row>

      {hr && (
        <div data-tour="hr-org-panel-hr" style={{ marginTop: 14 }}>
          <div style={{ fontSize: 11.5, fontWeight: 700, letterSpacing: '.05em', textTransform: 'uppercase', color: TEXT.muted, marginBottom: 2 }}>HR details</div>
          <Row k="Grade">{hr.grade}</Row>
          <Row k="Date of joining">{formatDMY(hr.date_of_joining)}</Row>
          <Row k="Status">{hr.employment_status}</Row>
          <Row k="Worker type">{hr.worker_type}</Row>
        </div>
      )}

      {reports.length > 0 && (
        <div style={{ marginTop: 14 }}>
          <div style={{ fontSize: 11.5, fontWeight: 700, letterSpacing: '.05em', textTransform: 'uppercase', color: TEXT.muted, marginBottom: 4 }}>Direct reports ({direct})</div>
          <div style={{ display: 'flex', flexDirection: 'column', gap: 2 }}>
            {reports.slice(0, 12).map((r) => (
              <button key={r.key} type="button" onClick={() => onSelect(r.key)} style={{ ...linkActionStyle, background: 'none', textAlign: 'left', color: TEXT.body, fontWeight: 500, fontSize: 13, padding: '3px 0' }}>
                {r.name}
                <span style={{ color: TEXT.muted, fontWeight: 400 }}>{r.kind === 'person' && r.designation ? ` · ${r.designation}` : ''}</span>
              </button>
            ))}
            {reports.length > 12 && <span style={{ fontSize: 12, color: TEXT.muted }}>and {reports.length - 12} more (open the team on the chart)</span>}
          </div>
        </div>
      )}

      <div style={{ display: 'flex', gap: 8, flexWrap: 'wrap', marginTop: 16 }}>
        {reports.length > 0 && <button type="button" data-tour="hr-org-focus" style={smallSecondaryBtnStyle} onClick={() => onFocusTeam(node.key)}>Focus on this team</button>}
        {fullRecord && <Link href={fullRecord} data-tour="hr-org-open-record" style={{ ...smallSecondaryBtnStyle, textDecoration: 'none' }}>Open full record</Link>}
      </div>

    </>,
  )
}
