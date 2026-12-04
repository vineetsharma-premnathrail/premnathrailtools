'use client'

/** Finance popup for one OLD HR expense claim (claim entry was removed from HR
 *  on 2026-12-04). Shows the claim's accounting and lets Finance post the
 *  approval journal and pay it by voucher. Recreated from the former
 *  hr/admin/ClaimFinancePanel, trimmed to Finance needs. */
import { useEffect, useState } from 'react'
import { accountsApi, hrClaimFinanceApi } from '@/lib/api'
import { useCan } from '@/lib/permissions'
import { extractErrorMessages } from '@/lib/validation'
import Select from '@/components/shared/Select'
import DateField from '@/components/erp/DateField'
import { DetailGroup, DetailRow, Pill } from '@/components/shared/ui'
import { FormSheet, SHEET, SheetSection, SheetIcon, sheetBtn, sheetInput, sheetHint } from '@/components/shared/FormSheet'
import { SField, SRow, sw, sg } from '@/components/finance/financeSheet'
import { ErrorBanner, dmy, inr, secondaryBtnStyle, todayIso } from '@/components/finance/financeUi'

export type OldHrClaim = {
  id: number; claim_no: string; title: string; employee_name: string | null; claim_date: string | null
  total_amount: number; status: string; posted_je_number: string | null; payment_voucher_number: string | null
  posting_error: string | null; paid_on: string | null; payment_reference: string | null
}
type Bank = { id: number; bank_name: string; account_no?: string | null; account_kind: string; status: string }

const MODES = ['neft', 'rtgs', 'imps', 'upi', 'cheque', 'cash']

export default function OldHrClaimSheet({ claim, onClose, onChanged }: {
  claim: OldHrClaim; onClose: () => void; onChanged: (c: OldHrClaim) => void
}) {
  const { can } = useCan()
  const canPay = can('accounts', 'payments', 'create')
  const canPost = can('accounts', 'journal_vouchers', 'create')
  const [c, setC] = useState<OldHrClaim>(claim)
  const [error, setError] = useState<string[] | null>(null)
  const [busy, setBusy] = useState(false)
  const [banks, setBanks] = useState<Bank[]>([])
  const [form, setForm] = useState({ bank_account_id: '', payment_mode: 'neft', paid_on: todayIso(), payment_reference: '' })
  const payable = c.status === 'approved' && canPay

  useEffect(() => {
    if (!payable) return
    accountsApi.listBankAccounts()
      .then((rows) => setBanks((rows as Bank[]).filter((b) => b.status === 'active').sort((a, b) => a.id - b.id)))
      .catch((err) => setError(extractErrorMessages(err, "Couldn't load the bank / cash accounts. Reload the page; if it keeps failing, check Finance › Masters › Bank & cash accounts.")))
  }, [payable])

  const post = async () => {
    setBusy(true)
    try { const r = await hrClaimFinanceApi.post(c.id); setC(r); onChanged(r); setError(null) }
    catch (err) { setError(extractErrorMessages(err, `Couldn't post ${c.claim_no} to the books.`)) }
    finally { setBusy(false) }
  }
  const pay = async () => {
    if (!form.bank_account_id) { setError(['Pick the bank or cash account the money is paid from.']); return }
    setBusy(true)
    try {
      const r = await hrClaimFinanceApi.pay(c.id, { ...form, bank_account_id: Number(form.bank_account_id), payment_reference: form.payment_reference || null })
      setC(r); onChanged(r); setError(null)
    } catch (err) { setError(extractErrorMessages(err, `Couldn't record the payment for ${c.claim_no}.`)) }
    finally { setBusy(false) }
  }

  return (
    <FormSheet icon="rupee" iconColor="#16A34A" width={640} busy={busy} onClose={onClose} tour="fin-old-hr-claim-sheet"
      title={`${c.claim_no} — ${inr(c.total_amount)}`}
      subtitle={`${c.employee_name || 'Employee'} · ${c.title}`}
      footer={<>
        <button type="button" onClick={onClose} disabled={busy} style={sheetBtn('secondary', SHEET.INK, busy)}>{payable ? 'Cancel' : 'Close'}</button>
        {payable && (
          <button type="button" onClick={pay} disabled={busy} style={sheetBtn('primary', '#16A34A', busy)}>
            <SheetIcon name="check" size={16} />{busy ? 'Saving…' : 'Record payment'}
          </button>
        )}
      </>}>
      <div style={{ padding: '16px 24px' }}>
        <ErrorBanner error={error} />
        <DetailGroup title="Claim">
          <DetailRow label="Employee">{c.employee_name}</DetailRow>
          <DetailRow label="Claim date">{c.claim_date ? dmy(c.claim_date) : null}</DetailRow>
          <DetailRow label="Amount">{inr(c.total_amount)}</DetailRow>
          <DetailRow label="Status">{c.status === 'paid' ? <Pill label="Paid" hex="#16A34A" /> : <Pill label="Waiting for payment" hex="#F59E0B" />}</DetailRow>
        </DetailGroup>
        <DetailGroup title="Books" last={!payable}>
          <DetailRow label="Approval journal">{c.posted_je_number ? <Pill label={c.posted_je_number} hex="#16A34A" /> : <Pill label="Not posted" hex="#F59E0B" />}</DetailRow>
          <DetailRow label="Payment voucher">{c.payment_voucher_number ? <><Pill label={c.payment_voucher_number} hex="#16A34A" /> {dmy(c.paid_on)}</> : null}</DetailRow>
          {c.payment_reference && <DetailRow label="Bank reference">{c.payment_reference}</DetailRow>}
        </DetailGroup>
        {c.posting_error && !c.posted_je_number && (
          <p style={{ ...sheetHint, color: '#b91c1c', marginBottom: 10 }}>Couldn&apos;t post when it was approved: {c.posting_error}</p>
        )}
        {!c.posted_je_number && canPost && (
          <div style={{ marginBottom: 14 }}>
            <button type="button" style={secondaryBtnStyle} onClick={post} disabled={busy}>Post to books</button>
            <p style={sheetHint}>Posts Dr expense / Cr Employee reimbursements payable. Paying also posts it if it isn&apos;t posted yet.</p>
          </div>
        )}
        {payable && (
          <SheetSection icon="building" title="Pay this claim">
            <p style={{ ...sheetHint, margin: '0 0 12px' }}>Records a payment voucher: Dr Employee reimbursements payable / Cr the bank or cash account, numbered in the year&apos;s payment series.</p>
            <SField label="Bank / cash account" req style={{ marginBottom: 12 }}>
              <Select value={form.bank_account_id} style={sheetInput} onChange={(e) => {
                const b = banks.find((x) => String(x.id) === e.target.value)
                setForm({ ...form, bank_account_id: e.target.value, payment_mode: b?.account_kind === 'cash' ? 'cash' : form.payment_mode === 'cash' ? 'neft' : form.payment_mode })
              }}>
                <option value="">{banks.length ? 'Pick an account…' : 'No active bank / cash account — add one in Finance › Masters'}</option>
                {banks.map((b) => <option key={b.id} value={b.id}>{b.bank_name}{b.account_no ? ` — ${b.account_no}` : ''}</option>)}
              </Select>
            </SField>
            <SRow>
              <SField label="Mode" style={sw(140)}>
                <Select value={form.payment_mode} style={sheetInput} onChange={(e) => setForm({ ...form, payment_mode: e.target.value })}>
                  {MODES.map((m) => <option key={m} value={m}>{m.toUpperCase()}</option>)}
                </Select>
              </SField>
              <SField label="Paid on" req style={sw(170)}><DateField value={form.paid_on} onChange={(v) => setForm({ ...form, paid_on: v })} /></SField>
              <SField label="Bank reference" optional style={sg(180, 260)}>
                <input value={form.payment_reference} maxLength={100} onChange={(e) => setForm({ ...form, payment_reference: e.target.value })} style={sheetInput} />
              </SField>
            </SRow>
          </SheetSection>
        )}
      </div>
    </FormSheet>
  )
}
