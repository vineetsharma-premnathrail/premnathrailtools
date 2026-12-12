'use client'

// Home page "Notifications" block (owner, 2026-12-11): the latest bells in a list; a click opens the
// whole notification in a popup (full message, time, what it is about) with "Open" to its record.
import { useCallback, useEffect, useMemo, useState } from 'react'
import { useRouter } from 'next/navigation'
import { notificationsApi } from '@/lib/api'
import type { Notification } from '@/types'
import { notificationHref } from '@/components/erp/NotificationBell'
import { FormSheet, SHEET, sheetBtn } from '@/components/shared/FormSheet'
import FilterMenu from '@/components/shared/FilterMenu'
import { extractErrorMessages } from '@/lib/validation'
import { formatDateTime } from '@/lib/format'
import { BRAND, TEXT, BORDER, DANGER } from '@/lib/theme'

// Which module a bell belongs to, read from the start of its notification_type.
const MODULE_PREFIXES: [string, string[]][] = [
  ['R&D', ['rnd_']],
  ['Procurement', ['p2p_', 'po_', 'pr_', 'rfq_', 'purchase_']],
  ['Project Management', ['pm_', 'project_', 'projects_', 'milestone_']],
  ['Design', ['design_', 'ecn_', 'ecr_', 'bom_']],
  ['CRM', ['crm_', 'activity_', 'inquiry_', 'tender_', 'quote_', 'library_']],
  ['Service', ['sr_', 'service_', 'erp_', 'machine_']],
  ['Maintenance', ['maintenance_']],
  ['Quality', ['quality_', 'inspection_']],
  ['Store', ['store_', 'grn_', 'stock_']],
  ['Finance & Accounting', ['accounts_', 'finance_', 'bank_']],
  ['HR', ['hr_', 'leave_', 'attendance_']],
  ['Electrical', ['electrical_', 'elec_']],
  ['Hydraulic & Pneumatic', ['hydraulic_', 'hyd_']],
  ['Production', ['production_', 'prod_']],
  ['Organization', ['organization_', 'org_', 'role_', 'approval_', 'security_', 'user_']],
]

function moduleOf(t: string): string {
  const s = (t || '').toLowerCase()
  for (const [label, prefixes] of MODULE_PREFIXES) if (prefixes.some((p) => s.startsWith(p))) return label
  return 'Other'
}

const RECEIVED: Record<string, number> = { today: 0, '7d': 7, '30d': 30 }

function receivedWithin(created: string | undefined, key: string): boolean {
  if (!key) return true
  if (!created) return false
  const d = new Date(created)
  const from = new Date()
  from.setHours(0, 0, 0, 0)
  from.setDate(from.getDate() - RECEIVED[key])
  return d >= from
}

/** "rnd_task_assigned_manager" → "Rnd task assigned manager" — the kind of bell, in plain words. */
function kindLabel(t: string): string {
  const s = (t || 'notification').replace(/_/g, ' ').trim()
  return s.charAt(0).toUpperCase() + s.slice(1)
}

export default function HomeNotifications({ panelStyle, sectionLabel }: { panelStyle: React.CSSProperties; sectionLabel: React.CSSProperties }) {
  const router = useRouter()
  const [items, setItems] = useState<Notification[] | null>(null)
  const [err, setErr] = useState('')
  const [status, setStatus] = useState('')
  const [moduleF, setModuleF] = useState('')
  const [received, setReceived] = useState('')
  const [open, setOpen] = useState<Notification | null>(null)
  const [busy, setBusy] = useState(false)

  const load = useCallback(() => {
    notificationsApi.list()
      .then((r: Notification[]) => { setItems(r); setErr('') })
      .catch((e) => setErr(extractErrorMessages(e, 'Could not load your notifications — reload the page; if it keeps failing, tell your administrator the server may be down.').join(' ')))
  }, [])
  useEffect(() => { load() }, [load])

  const unread = (items ?? []).filter((n) => !n.is_read).length
  // Module choices = only the modules that actually have a bell in the list.
  const moduleOptions = useMemo(() => {
    const present = new Set((items ?? []).map((n) => moduleOf(n.notification_type)))
    return [...present].sort((a, b) => (a === 'Other' ? 1 : b === 'Other' ? -1 : a.localeCompare(b))).map((m) => ({ value: m, label: m }))
  }, [items])
  const shown = (items ?? []).filter((n) =>
    (!status || (status === 'unread' ? !n.is_read : n.is_read))
    && (!moduleF || moduleOf(n.notification_type) === moduleF)
    && receivedWithin(n.created_at, received))
  const clearFilters = () => { setStatus(''); setModuleF(''); setReceived('') }
  const setFilter = (key: string, value: string) => {
    if (key === 'status') setStatus(value)
    else if (key === 'module') setModuleF(value)
    else if (key === 'received') setReceived(value)
  }

  // Opening a notification marks it read (same as the bell).
  const openDetails = (n: Notification) => {
    setOpen(n)
    if (!n.is_read) {
      setItems((list) => (list ?? []).map((x) => (x.id === n.id ? { ...x, is_read: true } : x)))
      notificationsApi.markAsRead(n.id).catch(() => {})
    }
  }
  const markAll = async () => {
    setBusy(true)
    try {
      await notificationsApi.markAllRead()
      setItems((list) => (list ?? []).map((x) => ({ ...x, is_read: true })))
    } catch (e) {
      setErr(extractErrorMessages(e, 'Could not mark the notifications as read — try again.').join(' '))
    } finally { setBusy(false) }
  }

  let href: string | undefined
  try { href = open ? notificationHref(open) : undefined } catch { href = undefined }

  return (
    <section style={{ ...panelStyle, display: 'flex', flexDirection: 'column' }} aria-labelledby="home-notif-h" data-tour="home-notifications">
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: 10, gap: 8 }}>
        <h2 id="home-notif-h" style={{ ...sectionLabel, margin: 0 }}>
          NOTIFICATIONS
          {unread > 0 && (
            // Clickable count: toggles the Unread filter.
            <button type="button" onClick={() => setStatus((s) => (s === 'unread' ? '' : 'unread'))} aria-pressed={status === 'unread'}
              title={status === 'unread' ? 'Show all notifications' : 'Show only unread'}
              style={{ font: 'inherit', letterSpacing: 'inherit', color: status === 'unread' ? BRAND.primaryActive : 'inherit', background: 'none', border: 'none', padding: 0, marginLeft: 4, cursor: 'pointer', textDecoration: status === 'unread' ? 'underline' : 'none' }}>
              · {unread} UNREAD
            </button>
          )}
        </h2>
        <div style={{ display: 'flex', alignItems: 'center', gap: 10 }}>
          {unread > 0 && (
            <button type="button" onClick={markAll} disabled={busy}
              style={{ fontSize: 12.5, fontWeight: 600, color: BRAND.primaryActive, background: 'none', border: 'none', cursor: busy ? 'default' : 'pointer', padding: 0 }}>
              {busy ? 'Marking…' : 'Mark all read'}
            </button>
          )}
          {(items?.length ?? 0) > 0 && (
            <FilterMenu tourId="home-notifications-filter" onChange={setFilter} onClear={clearFilters} fields={[
              { key: 'status', label: 'Status', value: status, options: [{ value: 'unread', label: 'Unread' }, { value: 'read', label: 'Read' }] },
              { key: 'module', label: 'Module', value: moduleF, options: moduleOptions },
              { key: 'received', label: 'Received', value: received, allLabel: 'Any time', options: [
                { value: 'today', label: 'Today' }, { value: '7d', label: 'Last 7 days' }, { value: '30d', label: 'Last 30 days' }] },
            ]} />
          )}
        </div>
      </div>
      {err ? <p role="alert" style={{ fontSize: 12.5, color: DANGER.text, margin: '4px 0' }}>{err}</p>
        : items === null ? <p style={{ fontSize: 12.5, color: TEXT.muted, margin: '4px 0' }}>Loading…</p>
        : items.length === 0 ? <p style={{ fontSize: 12.5, color: TEXT.muted, margin: '4px 0' }}>No notifications yet.</p>
        : shown.length === 0 ? (
          <p style={{ fontSize: 12.5, color: TEXT.muted, margin: '4px 0' }}>
            No notification matches the filter.{' '}
            <button type="button" onClick={clearFilters} style={{ font: 'inherit', fontWeight: 600, color: BRAND.primaryActive, background: 'none', border: 'none', padding: 0, cursor: 'pointer' }}>Clear filter</button>
          </p>
        )
        : <div style={{ maxHeight: 340, overflowY: 'auto', overscrollBehavior: 'contain', marginRight: -6, paddingRight: 6 }}>
          {shown.map((n) => (
            // ui-audit-ignore-next-line custom-button — a whole clickable list row (like the home-row links above), not a pill button
            <button key={n.id} type="button" className="home-row" onClick={() => openDetails(n)} title="Open the full notification"
              style={{ display: 'flex', alignItems: 'flex-start', gap: 10, width: '100%', textAlign: 'left', padding: '8px 10px', borderRadius: 10, border: 'none', cursor: 'pointer',
                background: n.is_read ? 'transparent' : 'rgba(255,122,69,0.06)', fontFamily: 'inherit' }}>
              <span aria-hidden="true" style={{ width: 8, height: 8, borderRadius: 4, marginTop: 6, flex: 'none', background: n.is_read ? 'transparent' : BRAND.primary }} />
              <span style={{ flex: 1, minWidth: 0 }}>
                <span style={{ display: 'block', fontSize: 13, fontWeight: n.is_read ? 500 : 700, color: TEXT.heading, overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap' }}>{n.title}</span>
                <span style={{ display: 'block', fontSize: 12, color: TEXT.muted, overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap' }}>{n.message}</span>
              </span>
              <span className="home-meta" style={{ fontSize: 12, color: TEXT.muted, whiteSpace: 'nowrap' }}>{n.created_at ? formatDateTime(n.created_at) : ''}</span>
            </button>
          ))}
        </div>}

      {open && (
        <FormSheet width={560} icon="alert" title={open.title} subtitle={open.created_at ? formatDateTime(open.created_at) : undefined}
          onClose={() => setOpen(null)} busy={false} tour="home-notification-detail"
          footer={<>
            <button type="button" style={sheetBtn('secondary', SHEET.INK)} onClick={() => setOpen(null)}>Close</button>
            {href && (
              <button type="button" style={sheetBtn('primary', SHEET.BLUE)} onClick={() => { setOpen(null); router.push(href as string) }}>Open</button>
            )}
          </>}>
          <div style={{ padding: '20px 24px', display: 'grid', gap: 14 }}>
            <p style={{ fontSize: 14, lineHeight: 1.6, color: TEXT.body, margin: 0, whiteSpace: 'pre-wrap', overflowWrap: 'anywhere' }}>{open.message || 'No further details.'}</p>
            <div style={{ display: 'grid', gridTemplateColumns: 'auto 1fr', gap: '6px 14px', fontSize: 12.5, borderTop: `1px solid ${BORDER.light}`, paddingTop: 12 }}>
              <span style={{ color: TEXT.muted }}>Kind</span><span style={{ color: TEXT.body }}>{kindLabel(open.notification_type)}</span>
              <span style={{ color: TEXT.muted }}>Received</span><span style={{ color: TEXT.body }}>{open.created_at ? formatDateTime(open.created_at) : '—'}</span>
            </div>
            {!href && <p style={{ fontSize: 12.5, color: TEXT.muted, margin: 0 }}>This notification has no record page to open.</p>}
          </div>
        </FormSheet>
      )}
    </section>
  )
}
