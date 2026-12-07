'use client'

// PO approval on the Accounts page (owner, 2026-12-03): as soon as the Tally PO is uploaded, show who approves it.
// Before the purchaser sends it for approval: the planned stages and names (same rules as the real submit, with the
// reason when a stage will be skipped). Once it is in approval: the live approval panel (decisions, comments, who is next).

import { useEffect, useState } from 'react'
import { approvalsApi, poTermsApi } from '@/lib/api'
import ApprovalPanel from '@/components/shared/ApprovalPanel'
import { TEXT, BORDER } from '@/lib/theme'
import { extractErrorMessages } from '@/lib/validation'
import { poLabel } from '@/components/p2p/PoNo'

type Planned = Awaited<ReturnType<typeof poTermsApi.approvalPreview>>['stages']

export default function PoApprovalSection({ poId, poNumber, tallyPoNumber, refreshKey }: { poId: number; poNumber: string; tallyPoNumber?: string | null; refreshKey?: unknown }) {
  const label = poLabel(poNumber, tallyPoNumber)
  const [hasRequest, setHasRequest] = useState<boolean | null>(null)
  const [planned, setPlanned] = useState<Planned | null>(null)
  const [error, setError] = useState('')

  useEffect(() => {
    let live = true
    approvalsApi.entity('p2p_purchase_order', poId)
      .then((d) => {
        if (!live) return
        setError('')
        const any = !!d.current || d.history.length > 0
        setHasRequest(any)
        if (!any) poTermsApi.approvalPreview(poId).then((p) => { if (live) setPlanned(p.stages) })
          .catch((e) => { if (live) setError(extractErrorMessages(e, 'Could not work out the PO approvers.').join(' ')) })
      })
      .catch(() => { if (live) setHasRequest(false) })
    return () => { live = false }
  }, [poId, refreshKey])

  if (hasRequest) return <ApprovalPanel entityType="p2p_purchase_order" entityId={poId} title={`PO approval — ${label}`} />
  if (hasRequest === null) return null
  return (
    <div data-tour="po-approval-planned" style={{ marginTop: 14 }}>
      <h3 style={{ fontSize: 13, fontWeight: 700, letterSpacing: '.04em', textTransform: 'uppercase', color: TEXT.secondary, margin: '0 0 4px' }}>PO approval — {label}</h3>
      <p style={{ fontSize: 12.5, color: TEXT.muted, margin: '0 0 10px' }}>Not sent yet - it goes for approval when the purchaser saves the terms pages. These people will approve it:</p>
      {error && <p role="alert" style={{ fontSize: 12.5, color: '#b91c1c', margin: 0 }}>{error}</p>}
      {planned && planned.length === 0 && !error && <p style={{ fontSize: 12.5, color: TEXT.muted, margin: 0 }}>No approval workflow applies (Organization › Approval Workflows › Purchase order).</p>}
      {planned && planned.length > 0 && (
        <div style={{ display: 'flex', gap: 10, flexWrap: 'wrap' }}>
          {planned.map((st) => (
            <div key={st.sequence} style={{ flex: '1 1 200px', minWidth: 0, border: `1px solid ${BORDER.light}`, borderRadius: 12, padding: '10px 12px', background: '#fff' }}>
              <div style={{ fontSize: 13, fontWeight: 700, color: TEXT.heading }}>{st.sequence}. {st.name}</div>
              {st.approvers.length > 0 ? (
                <div style={{ fontSize: 12.5, color: TEXT.body, marginTop: 4 }}>
                  <span style={{ color: TEXT.muted }}>{st.approvers.length > 1 ? (st.approval_mode === 'all' ? 'Everyone of: ' : 'Any one of: ') : ''}</span>
                  <b style={{ fontWeight: 600 }}>{st.approvers.join(', ')}</b>
                </div>
              ) : (
                <div style={{ fontSize: 12.5, color: st.skipped ? TEXT.muted : '#b91c1c', marginTop: 4, wordBreak: 'break-word' }}>
                  {st.skipped ? 'Will be skipped' : 'Blocks sending'}{st.problem ? `: ${st.problem}` : ''}
                </div>
              )}
            </div>
          ))}
        </div>
      )}
    </div>
  )
}
