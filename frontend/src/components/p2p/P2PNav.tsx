'use client'

import Link from 'next/link'
import { navScrollRef } from '@/components/shared/navScroll'
import { usePathname } from 'next/navigation'
import { useAuth } from '@/hooks/useAuth'
import { canFeature } from '@/lib/permissions'
import { canViewTab } from '@/lib/tabAccess'
import type { User as AuthUser } from '@/types'
import NotificationBell from '@/components/erp/NotificationBell'
import TourButton from '@/components/tour/TourButton'
import NavSettingsGear from '@/components/shared/NavSettingsGear'
import ColumnResize from '@/components/shared/ColumnResize'
import { ChartBar, CheckCircle, ClipboardText, FileText, Gear, Kanban, ListChecks, PaperPlaneTilt, Truck, User, type Icon } from '@phosphor-icons/react'

// Each tab shows on its own Role & Permissions tick (owner decision 2026-11-14); the
// Purchase Desk grant no longer decides visibility — it only widens which requisitions
// someone sees and works.
const TABS = [
  { href: '/dashboard/p2p', label: 'Purchase Requisitions', icon: 'file', subtabKey: 'purchase_requisitions' },
  // The buyer's worklist (requisition lines to quote, order, chase). Shown with Purchase Requisitions › My Lines tab › View.
  { href: '/dashboard/p2p/my-lines', label: 'My Lines', icon: 'list', subtabKey: 'purchase_requisitions' },
  { href: '/dashboard/p2p/rfq', label: 'R.F.Q', icon: 'send', subtabKey: 'rfq' },
  // All POs (tracking + Accounts work on POs sent by the buyers) and Before PO, as views of one tab (2026-11-27).
  { href: '/dashboard/p2p/purchase-orders', label: 'Purchase Orders', icon: 'clipboard', subtabKey: 'purchase_orders' },
  // Vendor + item prices, approved sources, price history (part of the vendor master).
  { href: '/dashboard/p2p/info-records', label: 'Item Rates', icon: 'chart', subtabKey: 'vendors' },
  { href: '/dashboard/p2p/mis', label: 'M.I.S Report', icon: 'chart', subtabKey: 'mis' },
  // Vendors last in the bar (owner, 2026-12-02): a master looked up less often than the daily work tabs.
  { href: '/dashboard/p2p/vendors', label: 'Vendors', icon: 'users', subtabKey: 'vendors' },
  // PR approval lives on the Purchase Requisitions page; the project is picked on the PR itself,
  // so there is no Project Work tab here (2026-10-07).
  { href: '/dashboard/p2p/settings', label: 'Settings', icon: 'gear', subtabKey: 'settings' },
] as const

// Tab icon key -> Phosphor icon (Regular weight). The key also feeds the
// tab's data-tour id, so keys stay as they are.
const TAB_ICONS: Record<string, Icon> = {
  file: FileText,
  list: ListChecks,
  check: CheckCircle,
  send: PaperPlaneTilt,
  clipboard: ClipboardText,
  truck: Truck,
  users: User,
  gear: Gear,
  'pm-work': Kanban,
  chart: ChartBar,
}

function TabIcon({ name }: { name: string }) {
  const Cmp = TAB_ICONS[name]
  return Cmp ? <Cmp size={15} /> : null
}

function p2pAllowedTabs(user: AuthUser | null | undefined) {
  return TABS.filter((tab) => {
    // Vendors: its own tab, or Finance (one shared vendor master).
    if (tab.href === '/dashboard/p2p/vendors') return canViewTab('p2p', 'vendors', user) || !!user?.apps?.includes('accounts')
    // My Lines: Purchase Requisitions › My Lines tab › View.
    if (tab.href === '/dashboard/p2p/my-lines') return canViewTab('p2p', 'purchase_requisitions', user) && canFeature(user, 'p2p', 'purchase_requisitions', 'my_lines', 'view')
    // Item Rates: Vendors › Item Rates tab › View.
    if (tab.href === '/dashboard/p2p/info-records') return canFeature(user, 'p2p', 'vendors', 'info_records', 'view')
    // Purchase Orders (All POs + Before PO; Accounts work on the Sent to Accounts entries happens inside): its own tab.
    if (tab.href === '/dashboard/p2p/purchase-orders') return canViewTab('p2p', 'purchase_orders', user)
    return canViewTab('p2p', tab.subtabKey, user)
  })
}

/**
 * Where "Procurement" takes `user`: its landing tab when the role may view it, else
 * the first tab they may open (owner, 2026-12-09: a role without the landing
 * tab's View hit a "You don't have access" banner). Same rule as crmHomeHref.
 */
export function p2pHomeHref(user: AuthUser | null | undefined): string | undefined {
  return p2pAllowedTabs(user)[0]?.href
}

export default function P2PNav() {
  const pathname = usePathname()
  const { user } = useAuth()
  const allowedTabs = p2pAllowedTabs(user)
  // Settings sits as a gear next to the bell, not in the tab row (same as R&D).
  const visibleTabs = allowedTabs.filter((t) => t.icon !== 'gear')
  const settingsTab = allowedTabs.find((t) => t.icon === 'gear')
  // The requisition pages (/dashboard/p2p, /new, /<ref>) keep the Purchase Requisitions tab lit.
  const otherTabMatches = TABS.some((t) => t.href !== '/dashboard/p2p' && pathname.startsWith(t.href))
  const isTabActive = (href: string) => (href === '/dashboard/p2p' ? pathname.startsWith(href) && !otherTabMatches : pathname.startsWith(href))

  return (
    <div style={{ display: 'flex', alignItems: 'center', gap: 12, marginBottom: 24, borderBottom: '1px solid rgba(0,0,0,0.08)' }}>
      {/* Every Procurement table: drag a header's edge to resize its columns (owner, 2026-12-01). */}
      <ColumnResize />
      <div className="nav-tabs-scroll" ref={navScrollRef} style={{ display: 'flex', gap: 4, flex: '1 1 auto', minWidth: 0, flexWrap: 'nowrap', overflowX: 'auto' }}>
        {visibleTabs.map((tab) => {
          const isActive = isTabActive(tab.href)
          return (
            <Link
              key={tab.href}
              href={tab.href}
              data-tour={`p2p-nav-${tab.icon}`}
              className="nav-tab-link"
              style={{
                display: 'flex',
                alignItems: 'center',
                gap: 6,
                padding: '10px 14px',
                marginBottom: -1,
                fontSize: 12.5,
                fontWeight: 600,
                letterSpacing: '.02em',
                textTransform: 'uppercase',
                color: isActive ? '#FF6A2A' : '#78716c',
                borderBottom: isActive ? '2px solid #FF6A2A' : '2px solid transparent',
                textDecoration: 'none',
                whiteSpace: 'nowrap',
              }}
            >
              <TabIcon name={tab.icon} />
              <span className="nav-tab-label">{tab.label}</span>
            </Link>
          )
        })}
      </div>
      <div className="nav-cluster" style={{ paddingBottom: 8, flex: 'none', display: 'flex', alignItems: 'center', gap: 8 }}>
        {settingsTab && (
          <NavSettingsGear href={settingsTab.href} active={isTabActive(settingsTab.href)} label="Purchase settings" tour="p2p-nav-settings" />
        )}
        <TourButton variant="icon" />
        <div data-tour="p2p-nav-bell">
          <NotificationBell />
        </div>
      </div>
    </div>
  )
}
