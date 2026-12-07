'use client'

// RFQ page: where each vendor stands with Accounts after "Send to Accounts" - sub-state,
// PO numbers, whether the email to Accounts went (with Resend) and a link into the Sent to Accounts entry.

import Link from 'next/link'
import { RFQHandoff, RFQHandoffState } from '@/types'
import { TEXT, GLASS, SHADOWS, BORDER } from '@/lib/theme'
import { Pill, RowCount } from '@/components/shared/ui'
import { formatDate } from '@/lib/format'
import { recordPath } from '@/lib/recordRef'
import { poLabel } from '@/components/p2p/PoNo'

export const HANDOFF_STATE_HEX: Record<RFQHandoffState | 'withdrawn', string> = {
  awaiting_po: '#d97706', reupload: '#f59e0b', buyer_terms: '#f59e0b', draft: '#64748b', in_approval: '#2563eb', approved: '#7c3aed', released: '#16a34a', closed: '#475569', withdrawn: '#94a3b8',
}
const MAIL_LABEL: Record<string, { label: string; hex: string; title: string }> = {
  sent: { label: 'Email sent', hex: '#16a34a', title: 'Accounts were emailed (with the vendor files attached).' },
  partial: { label: 'Email partly sent', hex: '#d97706', title: 'Some Accounts users could not be emailed. Use Resend.' },
  links_only: { label: 'Email sent (files as links)', hex: '#16a34a', title: 'The files were over 3 MB together, so the email carries links; Accounts open them in the portal.' },
  failed: { label: 'Email failed', hex: '#dc2626', title: 'Accounts still see it in Procurement › Purchase Orders. Use Resend to email again.' },
}

const th: React.CSSProperties = { textAlign: 'left', padding: '8px 10px', fontSize: 11, fontWeight: 600, textTransform: 'uppercase', color: TEXT.muted, whiteSpace: 'nowrap', borderBottom: `1px solid ${BORDER.normal}` }
const td: React.CSSProperties = { padding: '8px 10px', fontSize: 12.5, color: TEXT.body, borderBottom: `1px solid ${BORDER.normal}`, verticalAlign: 'top' }
const linkBtn: React.CSSProperties = { background: 'none', border: 'none', padding: 0, cursor: 'pointer', color: '#2563eb', fontSize: 12.5, fontWeight: 600 }

export default function RfqHandoffPanel({ handoffs, canResend, resendBusyId, onResend, canOpenDesk, notice }: {
  handoffs: RFQHandoff[]
  canResend: boolean
  resendBusyId: number | null
  onResend: (h: RFQHandoff) => void
  /** An Accounts user (Create on Procurement › Purchase Orders) who is not the RFQ's buyer: the row links to its Sent to Accounts entry. */
  canOpenDesk: boolean
  notice?: React.ReactNode
}) {
  const rows = [...handoffs].sort((a, b) => a.vendor_name.localeCompare(b.vendor_name))
  return (
    <div data-tour="rfq-detail-handoffs" style={{ borderRadius: 18, background: GLASS.card, backdropFilter: GLASS.blur, WebkitBackdropFilter: GLASS.blur, border: `1px solid ${GLASS.border}`, boxShadow: SHADOWS.glass(), padding: 20, marginBottom: 20 }}>
      <h2 style={{ fontSize: 15, fontWeight: 700, color: TEXT.heading, margin: '0 0 4px' }}>With Accounts</h2>
      <p style={{ fontSize: 12.5, color: TEXT.muted, margin: '0 0 12px' }}>Vendors you sent to Accounts. Accounts upload the Tally PO; it then goes for approval as usual, and the store can receive it once Accounts click Move to GRN.</p>
      {notice}
      <div style={{ overflowX: 'auto' }}>
        <table style={{ width: '100%', borderCollapse: 'collapse', minWidth: 720 }}>
          <thead><tr>{['Vendor', 'Where it is', 'PO', 'Sent', 'Email to Accounts', ''].map((h, i) => <th key={i} style={th}>{h}{i === 0 && <RowCount count={rows.length} />}</th>)}</tr></thead>
          <tbody>
            {rows.map((h) => {
              const gone = !!h.withdrawn_at
              const mail = h.mail_status ? MAIL_LABEL[h.mail_status] : null
              const deskHref = canOpenDesk && !gone ? (() => { try { return recordPath('/dashboard/p2p/purchase-orders/sent', h) } catch { return null } })() : null
              return (
                <tr key={h.id} style={gone ? { opacity: 0.6 } : undefined}>
                  <td style={{ ...td, fontWeight: 600, color: TEXT.heading }}>
                    {h.vendor_name}{h.is_new_vendor && <span style={{ marginLeft: 6 }}><Pill label="New vendor" hex="#d97706" /></span>}
                  </td>
                  <td style={td}>
                    {gone ? <Pill label="Taken back" hex={HANDOFF_STATE_HEX.withdrawn} title="Taken back from Accounts; the vendor can be awarded again." /> : <Pill label={h.state_label} hex={HANDOFF_STATE_HEX[h.state] || '#64748b'} />}
                    {h.reopen_pending && !gone && <span style={{ marginLeft: 6 }}><Pill label="Reopen requested" hex="#dc2626" title="A request to take this vendor back is waiting for approval." /></span>}
                  </td>
                  <td style={{ ...td, whiteSpace: 'nowrap' }}>{h.po_numbers.length ? h.po_numbers.map((n, i) => poLabel(n, h.tally_po_numbers?.[i])).join(', ') : <span style={{ color: TEXT.muted }}>{gone ? '—' : 'not uploaded yet'}</span>}</td>
                  <td style={{ ...td, whiteSpace: 'nowrap' }}>{formatDate(h.sent_at)}{h.sent_by_name ? <div style={{ fontSize: 11.5, color: TEXT.muted }}>by {h.sent_by_name}</div> : null}</td>
                  <td style={td}>
                    {mail ? <Pill label={mail.label} hex={mail.hex} title={mail.title} /> : <span style={{ color: TEXT.muted }}>—</span>}
                    {h.mail_status === 'failed' || h.mail_status === 'partial' ? <div style={{ fontSize: 11.5, color: '#b91c1c', marginTop: 4, maxWidth: 260 }}>{h.mail_error || 'No reason was given by the mail server.'}</div> : null}
                  </td>
                  <td style={{ ...td, textAlign: 'right', whiteSpace: 'nowrap' }}>
                    <div style={{ display: 'inline-flex', gap: 12, alignItems: 'center' }}>
                      {canResend && !gone && (
                        <button type="button" disabled={resendBusyId === h.id} onClick={() => onResend(h)} style={{ ...linkBtn, opacity: resendBusyId === h.id ? 0.6 : 1 }}
                          title="Email Accounts again from your mailbox">{resendBusyId === h.id ? 'Sending…' : 'Resend email'}</button>
                      )}
                      {deskHref && <Link href={deskHref} style={{ ...linkBtn, textDecoration: 'none' }}>Open in Purchase Orders</Link>}
                    </div>
                  </td>
                </tr>
              )
            })}
          </tbody>
        </table>
      </div>
    </div>
  )
}
