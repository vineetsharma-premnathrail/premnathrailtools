'use client'

// Vendor / requisition opened from a procurement table (owner, 2026-12-01): a right-side read-only panel on the
// same page instead of leaving the list. "Open full page" goes to the record itself. Closes with its X or Esc.
// Same shape as store/ItemQuickView.
import { useEffect, useState } from 'react'
import { createPortal } from 'react-dom'
import { useRouter } from 'next/navigation'
import { X } from '@phosphor-icons/react'
import { p2pApi, vendorsApi } from '@/lib/api'
import { P2PRequest, ProcurementVendor } from '@/types'
import { TEXT, Z } from '@/lib/theme'
import { Pill, DetailGroup, DetailRow } from '@/components/shared/ui'
import { extractErrorMessages } from '@/lib/validation'
import { formatDate } from '@/lib/format'

export type QuickKind = 'vendor' | 'pr'

const words = (s: string | null | undefined) => (s ? s.charAt(0).toUpperCase() + s.slice(1).replace(/_/g, ' ') : '')
const VENDOR_STATUS: Record<string, string> = { active: '#16a34a', inactive: '#78716c', blocked: '#dc2626' }
const PR_STATUS_HEX = (s: string) => (s === 'rejected' || s === 'cancelled' ? '#dc2626' : s === 'closed' || s === 'received' ? '#16a34a' : s === 'draft' ? '#64748b' : s === 'submitted' ? '#d97706' : '#2563eb')
const PURPOSE: Record<string, string> = {
  customer_order: 'Project', machine_project: 'Service', development: 'New development',
  department: 'Department OPEX', capital: 'Asset / capital purchase', stock: 'Store requirement',
}

export default function RecordQuickView({ kind, id, fullHref, onClose }: { kind: QuickKind; id: number; fullHref: string | null; onClose: () => void }) {
  const router = useRouter()
  const [vendor, setVendor] = useState<ProcurementVendor | null>(null)
  const [pr, setPr] = useState<P2PRequest | null>(null)
  const [error, setError] = useState('')

  useEffect(() => {
    let alive = true
    const what = kind === 'vendor' ? 'vendor' : 'requisition'
    const fail = (e: unknown) => {
      if (alive) setError(extractErrorMessages(e, `Could not open this ${what} — you may not have permission to view it, or it was deleted. Close this panel and try again.`).join(' '))
    }
    if (kind === 'vendor') vendorsApi.get(id).then((v) => { if (alive) setVendor(v) }).catch(fail)
    else p2pApi.get(id).then((r: P2PRequest) => { if (alive) setPr(r) }).catch(fail)
    return () => { alive = false }
  }, [kind, id])

  useEffect(() => {
    const onKey = (e: KeyboardEvent) => { if (e.key === 'Escape') onClose() }
    window.addEventListener('keydown', onKey)
    return () => window.removeEventListener('keydown', onKey)
  }, [onClose])

  const loaded = kind === 'vendor' ? vendor : pr
  const heading = vendor ? vendor.name : pr ? pr.p2p_number : '…'

  return createPortal(
    <aside role="dialog" aria-modal="false" aria-label={kind === 'vendor' ? `Vendor ${heading}` : `Requisition ${heading}`} style={{
      position: 'fixed', top: 0, right: 0, bottom: 0, width: 'min(480px, 100vw)', zIndex: Z.sheet + 1,
      background: '#fff', borderLeft: '1px solid rgba(15,23,42,0.10)', boxShadow: '-12px 0 32px rgba(15,23,42,0.12)',
      display: 'flex', flexDirection: 'column',
    }}>
      <div style={{ display: 'flex', alignItems: 'flex-start', justifyContent: 'space-between', gap: 12, padding: '16px 18px', borderBottom: '1px solid rgba(15,23,42,0.08)' }}>
        <div style={{ minWidth: 0 }}>
          <p style={{ fontSize: 11, fontWeight: 600, letterSpacing: '.05em', textTransform: 'uppercase', color: TEXT.muted, margin: '0 0 2px' }}>{kind === 'vendor' ? 'Vendor' : 'Purchase requisition'}</p>
          <div style={{ display: 'flex', alignItems: 'center', gap: 8, flexWrap: 'wrap' }}>
            <h2 style={{ fontSize: 18, fontWeight: 700, color: TEXT.heading, margin: 0, overflowWrap: 'anywhere' }}>{heading}</h2>
            {vendor && <Pill label={words(vendor.status)} hex={VENDOR_STATUS[vendor.status] || '#78716c'} />}
            {pr && <Pill label={words(pr.status)} hex={PR_STATUS_HEX(pr.status)} />}
            {pr?.priority && <Pill label={words(pr.priority)} hex={pr.priority === 'urgent' ? '#dc2626' : '#64748b'} />}
          </div>
        </div>
        <button type="button" onClick={onClose} aria-label="Close" title="Close" style={{
          width: 32, height: 32, flex: 'none', display: 'flex', alignItems: 'center', justifyContent: 'center',
          borderRadius: 8, border: '1px solid rgba(15,23,42,0.12)', background: '#fff', cursor: 'pointer', color: TEXT.body,
        }}><X size={16} /></button>
      </div>
      <div style={{ flex: 1, overflowY: 'auto', padding: '14px 18px' }}>
        {error ? <p role="alert" style={{ fontSize: 13, color: '#b91c1c', margin: 0 }}>{error}</p>
          : !loaded ? <p role="status" style={{ fontSize: 13, color: TEXT.muted, margin: 0 }}>Loading…</p>
          : vendor ? <>
            <DetailGroup title="Company">
              <DetailRow label="Code">{vendor.code}</DetailRow>
              <DetailRow label="GSTIN">{vendor.gstin}</DetailRow>
              <DetailRow label="Address">{[vendor.address, vendor.city, vendor.state, vendor.pin_code].filter(Boolean).join(', ') || null}</DetailRow>
              <DetailRow label="Website">{vendor.website}</DetailRow>
              <DetailRow label="Referred by">{vendor.referred_by_label}</DetailRow>
            </DetailGroup>
            <DetailGroup title="Contact persons" last>
              {(vendor.contacts || []).length === 0 && <DetailRow label="Contact">{null}</DetailRow>}
              {(vendor.contacts || []).map((c, i) => (
                <DetailRow key={i} label={i === 0 ? 'Main contact' : `Contact ${i + 1}`}>
                  <div>
                    <div style={{ fontWeight: 600 }}>{c.name}{c.designation ? ` · ${c.designation}` : ''}</div>
                    {c.phones.length > 0 && <div>{c.phones.join(', ')}</div>}
                    {c.emails.length > 0 && <div style={{ overflowWrap: 'anywhere' }}>{c.emails.join(', ')}</div>}
                  </div>
                </DetailRow>
              ))}
            </DetailGroup>
          </> : pr ? <>
            <DetailGroup title="Request">
              <DetailRow label="Purpose">{pr.purpose ? PURPOSE[pr.purpose] || words(pr.purpose) : null}</DetailRow>
              <DetailRow label="Charged to">{pr.rnd_project_label || pr.project_label || null}</DetailRow>
              <DetailRow label="Requested by">{pr.requested_by_name ? `${pr.requested_by_name}${pr.department ? ` · ${pr.department}` : ''}` : null}</DetailRow>
              <DetailRow label="Purchaser">{pr.assigned_buyer_name || null}</DetailRow>
              <DetailRow label="Request date">{formatDate(pr.request_date)}</DetailRow>
              <DetailRow label="Required by">{pr.required_date ? formatDate(pr.required_date) : null}</DetailRow>
            </DetailGroup>
            <DetailGroup title={`Items (${pr.items.length})`} last>
              {pr.items.map((it, i) => (
                <DetailRow key={it.id ?? i} label={`${i + 1}`}>
                  {`${it.item_code ? `${it.item_code} — ` : ''}${it.item_name} · ${it.quantity} ${it.unit || ''}`.trim()}
                </DetailRow>
              ))}
            </DetailGroup>
          </> : null}
      </div>
      {fullHref && (
        <div style={{ padding: '12px 18px', borderTop: '1px solid rgba(15,23,42,0.08)' }}>
          <button type="button" onClick={() => { onClose(); router.push(fullHref) }} style={{
            fontSize: 13, fontWeight: 600, color: '#2563eb', background: 'none', border: 'none', padding: 0, cursor: 'pointer',
          }}>Open full {kind === 'vendor' ? 'vendor' : 'requisition'} page →</button>
        </div>
      )}
    </aside>,
    document.body,
  )
}
