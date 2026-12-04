'use client'

/** Old HR claims: expense claims approved in HR before claim entry was removed
 *  (2026-12-04). Finance posts them to the books and pays them here. No new
 *  claims can be raised anywhere. */
import { useCallback, useEffect, useState } from 'react'
import { useRouter } from 'next/navigation'
import { useRequireApp } from '@/hooks/useAuth'
import { useCan } from '@/lib/permissions'
import { hrClaimFinanceApi } from '@/lib/api'
import { TEXT } from '@/lib/theme'
import { extractErrorMessages } from '@/lib/validation'
import FinanceNav from '@/components/finance/FinanceNav'
import OldHrClaimSheet, { OldHrClaim } from '@/components/finance/OldHrClaimSheet'
import { Pill, RowCount } from '@/components/shared/ui'
import {
  secondaryBtnStyle, linkBtnStyle, thStyle, tdStyle, numTd, numTh, inr, dmy, ErrorBanner, PageHeader, TableWrap, EmptyRow, SubTabs,
} from '@/components/finance/financeUi'

const TABS = ['Waiting for payment', 'Paid in the last 90 days'] as const
type Tab = typeof TABS[number]

const byClaimNo = (a: OldHrClaim, b: OldHrClaim) => a.claim_no.localeCompare(b.claim_no, undefined, { numeric: true })

export default function OldHrClaimsPage() {
  const { isAuthorized, isLoading } = useRequireApp('accounts')
  const { can } = useCan()
  const router = useRouter()
  // Same gate as the backend list (/accounts/hr-claims): Finance › Payments & Receipts › View.
  const seePage = can('accounts', 'payments', 'view')
  const [tab, setTab] = useState<Tab>('Waiting for payment')
  const [rows, setRows] = useState<OldHrClaim[]>([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string[] | null>(null)
  const [open, setOpen] = useState<OldHrClaim | null>(null)

  const load = useCallback(async () => {
    setLoading(true)
    try {
      const status = tab === 'Waiting for payment' ? 'approved' : 'paid'
      setRows(((await hrClaimFinanceApi.list(status)) as OldHrClaim[]).sort(byClaimNo))
      setError(null)
    } catch (err) {
      setError(extractErrorMessages(err, "Couldn't load the old HR claims. Reload the page; if it keeps failing, tell the admin."))
    } finally { setLoading(false) }
  }, [tab])

  useEffect(() => { if (isAuthorized && seePage) load() }, [isAuthorized, seePage, load])

  if (isLoading || !isAuthorized) return null
  if (!seePage) return (
    <div>
      <FinanceNav />
      <p style={{ fontSize: 13, color: TEXT.muted }}>
        Old HR claims needs &apos;View&apos; on Finance &amp; Accounting › Payments &amp; Receipts — ask an admin to add it to one of your roles in Organization › Role &amp; Permissions.
      </p>
    </div>
  )

  const waiting = tab === 'Waiting for payment'
  return (
    <div>
      <FinanceNav />
      <PageHeader
        title="Old HR claims"
        subtitle="Expense claims that were approved in HR before claims were removed. Post them to the books and pay them here. New claims can no longer be raised."
        actions={<button type="button" style={secondaryBtnStyle} onClick={() => router.push('/dashboard/finance/payments')}>← Back</button>}
      />
      <ErrorBanner error={error} />
      <SubTabs tabs={TABS} value={tab} onChange={setTab} />
      <TableWrap minWidth={900} tour="fin-old-hr-claims-table">
        <thead>
          <tr>
            <th style={thStyle}>Claim no. <RowCount count={loading ? 0 : rows.length} /></th>
            <th style={thStyle}>Employee</th><th style={thStyle}>Title</th><th style={thStyle}>Claim date</th>
            <th style={numTh}>Amount (₹)</th><th style={thStyle}>Journal</th>
            <th style={thStyle}>{waiting ? 'Payment' : 'Voucher'}</th><th style={thStyle}></th>
          </tr>
        </thead>
        <tbody>
          {loading ? <EmptyRow colSpan={8} text="Loading old claims…" />
            : rows.length === 0 ? <EmptyRow colSpan={8} text={waiting ? 'No old claims waiting for payment.' : 'No old claims were paid in the last 90 days.'} />
            : rows.map((c) => (
              <tr key={c.id} onClick={() => setOpen(c)} style={{ cursor: 'pointer' }}>
                <td style={{ ...tdStyle, fontWeight: 700 }}>{c.claim_no}</td>
                <td style={tdStyle}>{c.employee_name || '—'}</td>
                <td style={tdStyle}>{c.title}</td>
                <td style={tdStyle}>{c.claim_date ? dmy(c.claim_date) : '—'}</td>
                <td style={numTd}>{inr(c.total_amount)}</td>
                <td style={tdStyle}>{c.posted_je_number ? c.posted_je_number : <Pill label={c.posting_error ? 'Posting failed' : 'Not posted'} hex={c.posting_error ? '#DC2626' : '#F59E0B'} />}</td>
                <td style={tdStyle}>{c.payment_voucher_number ? `${c.payment_voucher_number} · ${dmy(c.paid_on)}` : <Pill label="Waiting" hex="#F59E0B" />}</td>
                <td style={tdStyle} onClick={(e) => e.stopPropagation()}>
                  <button type="button" style={linkBtnStyle} onClick={() => setOpen(c)}>{waiting && can('accounts', 'payments', 'create') ? 'Pay' : 'View'}</button>
                </td>
              </tr>
            ))}
        </tbody>
      </TableWrap>
      {open && (
        <OldHrClaimSheet claim={open} onClose={() => { setOpen(null); load() }}
          onChanged={(c) => setRows((rs) => rs.map((r) => (r.id === c.id ? c : r)))} />
      )}
    </div>
  )
}
