'use client'

import { useEffect, useRef, useState } from 'react'
import Link from 'next/link'
import { notificationsApi } from '@/lib/api'
import type { Notification } from '@/types'
import { useAuth } from '@/hooks/useAuth'
import { hrNotificationHref } from '@/components/hr/hrNotificationLink'
import { refOf } from '@/lib/recordRef'
import { extractErrorMessages } from '@/lib/validation'
import { Bell } from '@phosphor-icons/react'
import { formatDateTime } from '@/lib/format'
import DesktopRefreshButton from '@/components/shared/DesktopRefreshButton'
import { useRouter } from 'next/navigation'
import {
  DesktopState, desktopState, setDesktopPref, requestDesktopPermission, lastShownId, setLastShownId, portalInBackground, showDesktopNotification,
  desktopBridge,
} from '@/components/erp/desktopNotifications'

// Some notification types need a more specific link than their entity type
// alone gives (P2P approvals key their action buttons off ?from=).
const NOTIFICATION_TYPE_LINK: Record<string, (ref: string) => string> = {
  p2p_po_approval_pending: (ref) => `/dashboard/p2p/${ref}?from=po-approval`,
  p2p_po_approved: (ref) => `/dashboard/p2p/${ref}?from=po-approval`,
  // Project Management Milestones tab: milestone given / reopened / cancelled / done.
  pm_project_task: (ref) => `/dashboard/projects/${ref}?tab=Milestones`,
  // Milestone / sub-task given, done, remarks and due-date reminders — worked
  // in Project Management › My Tasks (each user's own work).
  pm_dept_task: () => '/dashboard/projects/my-tasks',
  pm_subtask: () => '/dashboard/projects/my-tasks',
  pm_task_remark: () => '/dashboard/projects/my-tasks',
  pm_goal_due_soon: () => '/dashboard/projects/my-tasks',
  pm_goal_due_today: () => '/dashboard/projects/my-tasks',
  pm_goal_overdue: () => '/dashboard/projects/my-tasks',
  pm_project_task_done: (ref) => `/dashboard/projects/${ref}?tab=Milestones`,
  // @mention bells from the removed requirement Discussion (old notifications only) — open the record itself.
  req_mention_crm_inquiry: (ref) => `/dashboard/crm/inquiries/${ref}`,
  req_mention_crm_tender: (ref) => `/dashboard/crm/tenders/${ref}`,
  req_mention_rnd_inquiry: (ref) => `/dashboard/rnd/requirements/inquiry/${ref}`,
  req_mention_rnd_tender: (ref) => `/dashboard/rnd/requirements/tender/${ref}`,
  // Pending HR requests moved to a new manager (entity = the requester, a user).
  hr_approval_rerouted: () => '/dashboard/hr/approvals',
}

const ENTITY_LINK: Record<string, (ref: string) => string> = {
  access_review: () => '/dashboard/organization/access-reviews',
  job_run: () => '/dashboard/organization/monitor',
  p2p_request: (ref) => `/dashboard/p2p/${ref}?from=approval`,
  p2p_purchase_order: (ref) => `/dashboard/p2p/purchase-orders/${ref}`,
  rfq: (ref) => `/dashboard/p2p/rfq/${ref}`,
  po_desk_handoff: (ref) => `/dashboard/p2p/purchase-orders/sent/${ref}`,
  hyd_circuit: (ref) => `/dashboard/hydraulic/circuits/${ref}`,
  hyd_bom: (ref) => `/dashboard/hydraulic/bom/${ref}`,
  hyd_test: (ref) => `/dashboard/hydraulic/testing/${ref}`,
  electrical_drawing_revision: (ref) => `/dashboard/electrical/approval/electrical_drawing_revision/${ref}`,
  electrical_bom_item: (ref) => `/dashboard/electrical/approval/electrical_bom_item/${ref}`,
  service_request: (ref) => `/dashboard/erp/service-requests/${ref}`,
  project: (ref) => `/dashboard/projects/service-projects/${ref}`,
  erp_machine: (ref) => `/dashboard/projects/service-projects/${ref}`,
  organization: (ref) => `/dashboard/crm/organizations/${ref}`,
  inquiry: (ref) => `/dashboard/crm/inquiries/${ref}`,
  rnd_req_inquiry: (ref) => `/dashboard/rnd/requirements/inquiry/${ref}`,
  rnd_req_tender: (ref) => `/dashboard/rnd/requirements/tender/${ref}`,
  // Department requirement pages were removed with Share Department (2026-10-30). Old bells belong to the
  // R&D requirement, so they open R&D › Requirements (the share id can't point at the requirement itself).
  design_rnd_requirement: () => '/dashboard/rnd/requirements',
  electrical_rnd_requirement: () => '/dashboard/rnd/requirements',
  hydraulic_rnd_requirement: () => '/dashboard/rnd/requirements',
  tender: (ref) => `/dashboard/crm/tenders/${ref}`,
  activity: () => `/dashboard/crm/followups`,
  design_document: (ref) => `/dashboard/design/documents/${ref}`,
  design_ecn: (ref) => `/dashboard/design/change-notices/${ref}`,
  design_bom: (ref) => `/dashboard/design/boms/${ref}`,
  maintenance_request: (ref) => `/dashboard/maintenance/requests/${ref}`,
  maintenance_work_order: (ref) => `/dashboard/maintenance/work-orders/${ref}`,
  maintenance_pm_plan: (ref) => `/dashboard/maintenance/schedule/${ref}`,
  maintenance_spare: () => '/dashboard/maintenance/spares',
  maintenance_asset: (ref) => `/dashboard/maintenance/assets/${ref}`,
  // Sales Orders were retired 2026-10-30: old sales_* bells open the explanation page.
  sales_order: () => '/dashboard/sales',
  sales_amendment: () => '/dashboard/sales',
  crm_quotation: (ref) => `/dashboard/crm/quotations/${ref}`,
  crm_library_document: (ref) => `/dashboard/crm/library?doc=${ref}`,
  sales_extension: () => '/dashboard/sales',
  pm_project: (ref) => `/dashboard/projects/${ref}`,
  pm_milestone: (ref) => `/dashboard/projects/milestones/${ref}`,
  pm_task: (ref) => `/dashboard/projects/tasks/${ref}`,
  stock_adjustment: (ref) => `/dashboard/store/adjustments/${ref}`,
  material_return: (ref) => `/dashboard/store/returns/${ref}`,
  store_pre_po_receipt: () => '/dashboard/p2p/purchase-orders?view=before_po',
  production_bom: (ref) => `/dashboard/production/bom/${ref}`,
  production_work_order: (ref) => `/dashboard/production/work-orders/${ref}`,
  production_rrv_build: (ref) => `/dashboard/production/rrv-builds/${ref}`,
  quality_ncr: (ref) => `/dashboard/quality/ncr/${ref}`,
  quality_inspection_plan: (ref) => `/dashboard/quality/inspection-plans/${ref}`,
  quality_approved_vendor: (ref) => `/dashboard/quality/supplier-quality/${ref}`,
  quality_capa: (ref) => `/dashboard/quality/capa/${ref}`,
  quality_complaint: (ref) => `/dashboard/quality/complaints/${ref}`,
  quality_inspection_lot: (ref) => `/dashboard/quality/lots/${ref}`,
  quality_first_article: (ref) => `/dashboard/quality/first-articles/${ref}`,
  quality_inspection_call: (ref) => `/dashboard/quality/inspection-calls/${ref}`,
  // Finance & Accounting approvals (list pages; the record's row carries the Approval panel)
  accounts_journal_entry: () => '/dashboard/finance/ledger',
  accounts_vendor_invoice: () => '/dashboard/finance/purchase',
  accounts_ar_transaction: () => '/dashboard/finance/sales',
  accounts_party_note: () => '/dashboard/approvals',
  accounts_period_close: () => '/dashboard/finance/ledger',
  accounts_depreciation_run: () => '/dashboard/finance/assets',
  accounts_year_end_close: () => '/dashboard/finance/reports',
  accounts_bank_guarantee: () => '/dashboard/finance/banking?tab=guarantees',
  accounts_payment: () => '/dashboard/finance/payments',
  accounts_payment_proposal: () => '/dashboard/finance/payments/runs',
  accounts_credit_release: () => '/dashboard/finance/outstanding/credit',
  accounts_collection_note: () => '/dashboard/finance/outstanding/collections',
  accounts_dispute: () => '/dashboard/finance/outstanding/disputes',
  accounts_internal_order: () => '/dashboard/finance/masters',
  inventory_valuation: () => '/dashboard/finance/inventory',
  product_cost_estimate: () => '/dashboard/finance/costing',
  // Store
  stock_transfer: (ref) => `/dashboard/store/transfers/${ref}`,
  store_material_issue: (ref) => `/dashboard/store/issues/${ref}`,
  p2p_goods_receipt: (ref) => `/dashboard/store/grn/${ref}`,
  store_item: (ref) => `/dashboard/store/${ref}`,
  p2p_po_amendment: (ref) => `/dashboard/p2p/purchase-orders/amendments/${ref}`,
  electrical_job: (ref) => `/dashboard/electrical/jobs/${ref}`,
  erp_service_contract: (ref) => `/dashboard/erp/service-contracts/${ref}`,
  design_ecr: (ref) => `/dashboard/design/change-requests/${ref}`,
  design_request: (ref) => `/dashboard/design/requests/${ref}`,
  design_submission: (ref) => `/dashboard/design/reviews/submissions/${ref}`,
  // Final inspection raised from an Electrical job / RRV build (entity = the quality inspection).
  quality_inspection: (ref) => `/dashboard/quality/final-inspection/${ref}`,
  quality_gauge: () => '/dashboard/quality/gauges',
  // Supplier Quality's detail page is per approved-vendor entry — ratings / audits live on its list tabs.
  quality_supplier_scorecard: () => '/dashboard/quality/supplier-quality',
  quality_vendor_audit: () => '/dashboard/quality/supplier-quality',
  rnd_project: (ref) => `/dashboard/rnd/projects/${ref}`,
  // An R&D task on a Project Management project: its R&D work page, not the PM project page.
  rnd_pm_project: (ref) => `/dashboard/rnd/project-tasks/${ref}`,
  rnd_machine: (ref) => `/dashboard/rnd/machine-tasks/${ref}`,
  role: (ref) => `/dashboard/organization/roles/${ref}`,
  user: () => '/dashboard/organization/users',
  company: () => '/dashboard/organization/info',
}

// R&D requirement review bells (entity_type rnd_req_inquiry / rnd_req_tender, entity_id = the
// inquiry or tender id). Accepted / returned go to BD, who open the CRM record (it shows the
// R&D answer and the Re-send button); the review reminder goes to R&D, who open the requirement.
function rndRequirementHref(n: Notification): string | undefined {
  if (!n.entity_id) return undefined
  const source = (n.entity_type || '').includes('tender') ? 'tender' : 'inquiry'
  const ref = refOf(n, 'entity_id')
  switch (n.notification_type) {
    case 'rnd_requirement_accepted':
    case 'rnd_requirement_returned':
      return source === 'tender' ? `/dashboard/crm/tenders/${ref}` : `/dashboard/crm/inquiries/${ref}`
    case 'rnd_review_reminder':
      return `/dashboard/rnd/requirements/${source}/${ref}`
    default:
      return undefined
  }
}

// Deleted entities 404 on their normal detail route (soft-deleted rows are excluded
// from the GET-by-id queries) — send these straight to the recycle bin instead.
const DELETED_TYPE_LINK: Record<string, string> = {
  sr_deleted: '/dashboard/erp/recycle-bin',
  project_deleted: '/dashboard/erp/recycle-bin',
  // CRM has no recycle bin page yet — open the matching list instead of a 404.
  organization_deleted: '/dashboard/crm/organizations',
  inquiry_deleted: '/dashboard/crm/inquiries?type=inquiry',
  tender_deleted: '/dashboard/crm/inquiries?type=tender',
}

/** Page a bell opens: type-specific link, else the record's own page, else none. */
export function notificationHref(n: Notification): string | undefined {
  return DELETED_TYPE_LINK[n.notification_type] ?? rndRequirementHref(n) ?? (n.entity_id ? NOTIFICATION_TYPE_LINK[n.notification_type]?.(refOf(n, 'entity_id')) : undefined) ?? (n.entity_type && n.entity_id ? ENTITY_LINK[n.entity_type]?.(refOf(n, 'entity_id')) : undefined) ?? hrNotificationHref(n)
    ?? (n.notification_type === 'approval' ? '/dashboard/approvals' : undefined)
}

// At most this many separate Windows popups per poll; more become one summary popup.
const MAX_POPUPS = 3

export default function NotificationBell() {
  const { user, fetchUser } = useAuth()
  const router = useRouter()
  const [desktop, setDesktop] = useState<DesktopState>('unsupported')
  const lastCountRef = useRef<number | null>(null)
  const [open, setOpen] = useState(false)
  const [unreadCount, setUnreadCount] = useState(0)
  const [notifications, setNotifications] = useState<Notification[]>([])
  const [loading, setLoading] = useState(false)
  const [loadError, setLoadError] = useState('')
  const [savingPref, setSavingPref] = useState(false)
  const ref = useRef<HTMLDivElement>(null)
  const notificationsEnabled = user?.notifications_enabled !== false

  const toggleNotificationsEnabled = async () => {
    setSavingPref(true)
    try {
      await notificationsApi.updatePreferences(!notificationsEnabled)
      await fetchUser()
    } finally {
      setSavingPref(false)
    }
  }

  // eslint-disable-next-line react-hooks/set-state-in-effect -- one-time client-only check (Notification API)
  useEffect(() => { setDesktop(desktopState()) }, [])

  // Windows app: unread count → taskbar badge and tray tooltip. Only after a
  // real poll answer: the bell remounts on every page, and its starting 0
  // would blank the badge for 30 s on each navigation.
  const [countKnown, setCountKnown] = useState(false)
  useEffect(() => {
    if (!countKnown) return
    try { desktopBridge()?.setUnreadCount(unreadCount) } catch { /* not the Windows app */ }
  }, [unreadCount, countKnown])

  const openFromPopup = (n: Notification) => {
    notificationsApi.markAsRead(n.id).then(refreshCount).catch(() => {})
    let href: string | undefined
    try { href = notificationHref(n) } catch { href = undefined }
    router.push(href ?? '/dashboard')
  }

  // New unread bells → Windows popups, only while the person is not looking at the portal.
  const popNewBells = async (count: number) => {
    const prevCount = lastCountRef.current
    const firstPoll = prevCount === null
    const grew = !firstPoll && count > (prevCount ?? 0)
    lastCountRef.current = count
    if (desktopState() !== 'on') return
    const last = lastShownId()
    if (!grew && !(firstPoll && (last === null || count > 0))) return
    let list: Notification[]
    try {
      list = await notificationsApi.list()
    } catch (err) {
      // Portal locked (app password): only the count is readable, so say how
      // many arrived and nothing about them (owner, 2026-11-26).
      const status = (err as { response?: { status?: number } })?.response?.status
      if (status === 423 && grew && portalInBackground()) {
        const added = count - (prevCount ?? 0)
        showDesktopNotification(added === 1 ? '1 new notification' : `${added} new notifications`,
          'Unlock the portal with your app password to see them.', `pn-locked-${count}`)
      }
      return
    }
    const maxId = list.reduce((m, n) => Math.max(m, n.id), 0)
    const seen = lastShownId()
    // First run on this device: remember where we are, pop nothing old.
    if (seen === null) { setLastShownId(maxId); return }
    const fresh = list.filter((n) => !n.is_read && n.id > seen).sort((a, b) => a.id - b.id)
    setLastShownId(maxId)
    if (fresh.length === 0 || !portalInBackground()) return
    if (fresh.length > MAX_POPUPS) {
      showDesktopNotification(`${fresh.length} new notifications`, fresh.slice(-MAX_POPUPS).map((n) => n.title).join(' · '),
        `pn-batch-${maxId}`, () => router.push('/dashboard'))
      return
    }
    for (const n of fresh) showDesktopNotification(n.title, n.message, `pn-${n.id}`, () => openFromPopup(n))
  }

  const refreshCount = () => {
    notificationsApi.getUnreadCount().then((r) => {
      setUnreadCount(r.count)
      setCountKnown(true)
      void popNewBells(r.count)
    }).catch(() => {})
  }

  const toggleDesktop = async () => {
    if (desktop === 'on') { setDesktopPref(false); setDesktop('off'); return }
    if (desktop === 'ask') {
      const result = await requestDesktopPermission()
      if (result !== 'granted') { setDesktop(desktopState()); return }
    }
    setDesktopPref(true)
    setDesktop('on')
    showDesktopNotification('Windows popups are on',
      'New portal notifications will pop up here while the portal is open, also when it is minimised.', 'pn-test')
  }

  // Only poll while actually signed in — otherwise this fires every 30s
  // against a protected endpoint with no session, and enough stacked 401s
  // (e.g. right after a refresh, before /auth/me settles, or while genuinely
  // signed out) can trip the backend's anti-abuse IP ban and lock the user
  // out of logging back in.
  useEffect(() => {
    if (!user) return
    refreshCount()
    const interval = setInterval(refreshCount, 30000)
    return () => clearInterval(interval)
  }, [user])

  useEffect(() => {
    const handleClickOutside = (e: MouseEvent) => {
      if (ref.current && !ref.current.contains(e.target as Node)) setOpen(false)
    }
    document.addEventListener('mousedown', handleClickOutside)
    return () => document.removeEventListener('mousedown', handleClickOutside)
  }, [])

  const toggleOpen = async () => {
    const next = !open
    setOpen(next)
    if (next) {
      setLoading(true)
      setLoadError('')
      try {
        setNotifications(await notificationsApi.list())
      } catch (err) {
        setLoadError(extractErrorMessages(err, 'Could not load your notifications — check your connection and open the bell again.').join(' '))
      } finally {
        setLoading(false)
      }
    }
  }

  const markAllRead = async () => {
    await notificationsApi.markAllRead()
    setUnreadCount(0)
    setNotifications((prev) => prev.map((n) => ({ ...n, is_read: true })))
  }

  const handleClickNotification = async (n: Notification) => {
    if (!n.is_read) {
      await notificationsApi.markAsRead(n.id)
      setNotifications((prev) => prev.map((x) => (x.id === n.id ? { ...x, is_read: true } : x)))
      setUnreadCount((c) => Math.max(0, c - 1))
    }
  }

  return (
    <div ref={ref} style={{ position: 'relative', display: 'flex', alignItems: 'center', gap: 8 }}>
      <DesktopRefreshButton />
      <button
        onClick={toggleOpen}
        style={{
          position: 'relative',
          width: 36,
          height: 36,
          borderRadius: '50%',
          border: '1px solid rgba(0,0,0,0.1)',
          background: '#fff',
          cursor: 'pointer',
          display: 'flex',
          alignItems: 'center',
          justifyContent: 'center',
        }}
        aria-label="Notifications"
      >
        <Bell size={17} color="#57534e" />
        {unreadCount > 0 && (
          <span
            style={{
              position: 'absolute',
              top: -2,
              right: -2,
              minWidth: 16,
              height: 16,
              borderRadius: 9999,
              background: '#dc2626',
              color: '#fff',
              fontSize: 9.5,
              fontWeight: 700,
              display: 'flex',
              alignItems: 'center',
              justifyContent: 'center',
              padding: '0 3px',
            }}
          >
            {unreadCount > 9 ? '9+' : unreadCount}
          </span>
        )}
      </button>

      {open && (
        <div
          style={{
            position: 'absolute',
            right: 0,
            top: 44,
            width: 340,
            background: '#fff',
            borderRadius: 14,
            border: '1px solid rgba(0,0,0,0.08)',
            boxShadow: '0 12px 32px rgba(0,0,0,0.12)',
            zIndex: 60,
            overflow: 'hidden',
          }}
        >
        <div style={{ maxHeight: 420, overflowY: 'auto' }}>
          <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', padding: '12px 16px', borderBottom: '1px solid rgba(0,0,0,0.06)' }}>
            <span style={{ fontSize: 13, fontWeight: 600, color: '#1f1108' }}>Notifications</span>
            <div style={{ display: 'flex', alignItems: 'center', gap: 10 }}>
              {unreadCount > 0 && (
                <button onClick={markAllRead} style={{ fontSize: 11.5, fontWeight: 600, color: '#FF7A45', background: 'none', border: 'none', cursor: 'pointer' }}>
                  Mark all read
                </button>
              )}
              <button
                onClick={toggleNotificationsEnabled}
                disabled={savingPref}
                title={notificationsEnabled ? 'Turn notifications off' : 'Turn notifications on'}
                aria-label={notificationsEnabled ? 'Turn notifications off' : 'Turn notifications on'}
                style={{
                  fontSize: 11,
                  fontWeight: 600,
                  color: notificationsEnabled ? '#78716c' : '#a8a29e',
                  background: 'none',
                  border: '1px solid rgba(0,0,0,0.1)',
                  borderRadius: 8,
                  padding: '3px 8px',
                  cursor: savingPref ? 'default' : 'pointer',
                  opacity: savingPref ? 0.6 : 1,
                }}
              >
                {notificationsEnabled ? 'On' : 'Off'}
              </button>
            </div>
          </div>

          {!notificationsEnabled && (
            <div style={{ padding: '8px 16px', fontSize: 11.5, color: '#a8a29e', background: '#fafaf9', borderBottom: '1px solid rgba(0,0,0,0.04)' }}>
              Notifications are turned off. You won&apos;t receive new alerts here or in Teams until you turn them back on.
            </div>
          )}

          {notificationsEnabled && desktop !== 'unsupported' && (
            <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', gap: 10, padding: '8px 16px', fontSize: 11.5, color: '#78716c', background: '#fafaf9', borderBottom: '1px solid rgba(0,0,0,0.04)' }}>
              <span>
                {desktop === 'blocked'
                  ? 'Windows popups are blocked for this site. Allow them from the lock icon next to the address bar › Notifications, then reload.'
                  : 'Windows popups for new notifications on this computer'}
              </span>
              {desktop !== 'blocked' && (
                <button
                  onClick={toggleDesktop}
                  title={desktop === 'on' ? 'Turn Windows popups off on this computer' : 'Turn Windows popups on for this computer'}
                  aria-label={desktop === 'on' ? 'Turn Windows popups off' : 'Turn Windows popups on'}
                  style={{
                    flex: 'none', fontSize: 11, fontWeight: 600, borderRadius: 8, padding: '3px 8px', cursor: 'pointer',
                    color: desktop === 'on' ? '#78716c' : '#FF7A45', background: 'none', border: '1px solid rgba(0,0,0,0.1)',
                  }}
                >
                  {desktop === 'on' ? 'On' : desktop === 'ask' ? 'Turn on' : 'Off'}
                </button>
              )}
            </div>
          )}

          {loading ? (
            <p style={{ fontSize: 12.5, color: '#a8a29e', padding: 16, margin: 0 }}>Loading…</p>
          ) : loadError ? (
            <p style={{ fontSize: 12.5, color: '#b91c1c', padding: 16, margin: 0 }}>{loadError}</p>
          ) : notifications.length === 0 ? (
            <p style={{ fontSize: 12.5, color: '#a8a29e', padding: 16, margin: 0 }}>No notifications yet.</p>
          ) : (
            notifications.map((n) => {
              const href = notificationHref(n)
              const content = (
                <div
                  onClick={() => handleClickNotification(n)}
                  style={{
                    padding: '10px 16px',
                    borderBottom: '1px solid rgba(0,0,0,0.04)',
                    background: n.is_read ? '#fff' : 'rgba(244,113,59,0.04)',
                    cursor: 'pointer',
                  }}
                >
                  <p style={{ fontSize: 12.5, fontWeight: 600, color: '#1f1108', margin: '0 0 2px' }}>{n.title}</p>
                  <p style={{ fontSize: 12, color: '#78716c', margin: 0 }}>{n.message}</p>
                  {n.created_at && (
                    <p style={{ fontSize: 10.5, color: '#a8a29e', margin: '4px 0 0' }}>{formatDateTime(n.created_at)}</p>
                  )}
                </div>
              )
              return href ? (
                <Link key={n.id} href={href} style={{ textDecoration: 'none', display: 'block' }} onClick={() => setOpen(false)}>
                  {content}
                </Link>
              ) : (
                <div key={n.id}>{content}</div>
              )
            })
          )}
        </div>
        </div>
      )}
    </div>
  )
}
