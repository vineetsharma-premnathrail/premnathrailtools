import { TourConfig, TourStep } from '../types'

const steps: TourStep[] = [
  {
    target: 'rfq-detail-back',
    title: '← Back',
    purpose: 'Returns to the R.F.Q list.',
  },
  {
    target: 'rfq-detail-invites',
    title: 'Invited vendors',
    purpose: 'Emailed RFQs: every vendor the RFQ was emailed to, the quote-by date (a red "passed" chip once it is over) and how many have quoted so far.',
    why: 'Vendors reply by email; this shows at a glance who still owes a quote, so nobody is chased twice or forgotten.',
  },
  {
    target: 'rfq-detail-invites-table',
    title: 'Email and quote status',
    purpose: 'Per vendor: the email used, whether the email went (Sent with time, or Failed with the reason), the last reminder, and the quote status (Quoted with amount / Waiting / Overdue / Not sent).',
    after: '"Resend" re-reads the vendor’s email from the vendor master and sends again — fix a failed address in Procurement › Vendors first. "Record quote" opens the comparison page with that vendor picked.',
  },
  {
    target: 'rfq-detail-send-pending',
    title: 'Send pending emails',
    purpose: 'Shown when some vendors have not been emailed yet (or the email failed) — sends the RFQ to all of them in one go.',
  },
  {
    target: 'rfq-detail-remind-all',
    title: 'Remind all who haven’t quoted',
    purpose: 'Emails a reminder to every vendor who was sent the RFQ but has no quote recorded yet.',
  },
  {
    target: 'rfq-detail-invite-more',
    title: 'Invite more vendors',
    purpose: 'Pick more vendors from the vendor master; the RFQ is emailed to them as soon as you save. Vendors without an email in the master can’t be picked.',
  },
  {
    target: 'rfq-detail-record-quotes-btn',
    title: 'Record quotes & compare',
    purpose: 'The next step on an emailed RFQ: record each vendor’s reply line by line (rate, GST, delivery, validity, payment terms, freight) with their PDF attached.',
    after: 'The comparison ranks L1/L2/L3 automatically; award the lines there, make the PO in Tally and upload it on the requisition (Upload PO).',
  },
  {
    target: 'rfq-detail-vendor-quotations',
    title: 'Supplier / Vendor Quotations',
    purpose: 'Older RFQs only (raised with attached quotations): every vendor quotation attached when this RFQ was raised, one card per vendor (L1–L4 Vendor), each with its own document link.',
  },
  {
    target: 'rfq-detail-stage',
    title: 'Where the RFQ is',
    purpose: 'Vendor selection, With Accounts, PO uploaded, Sent to store or Closed. It follows the least advanced vendor, so it moves on only when every awarded vendor has.',
  },
  {
    target: 'rfq-detail-send-accounts-btn',
    title: 'Send to Accounts for PO',
    purpose: 'After you award the lines, hand each vendor to Accounts. Pick the vendors, tick the vendor documents Accounts need (a new vendor needs the GST certificate and a cancelled cheque or bank letter; you can upload them here) and add a note.',
    why: 'Accounts make the PO in Tally, so the purchaser no longer uploads it. Accounts get an email from your mailbox, a notification and the entry in Procurement > Purchase Orders.',
    after: 'The vendor appears under "With Accounts" with its status. The RFQ becomes "With Accounts".',
  },
  {
    target: 'rfq-detail-back-to-quotes-btn',
    title: 'Back to quotes',
    purpose: 'Clears the awards of vendors that are not with Accounts yet so you can choose again. It needs a reason but no approval.',
    after: 'A vendor already with Accounts cannot be taken back here: use Ask to reopen.',
  },
  {
    target: 'rfq-detail-reopen-btn',
    title: 'Ask to reopen',
    purpose: 'Take a vendor back from Accounts, even after its PO was uploaded. The PO is cancelled (cancel it in Tally too), the awards are cleared and the RFQ goes back to vendor selection.',
    why: 'It needs the approval of Accounts and of the RFQ purchaser. If goods were received or a bill was booked on the PO it is not possible: Accounts close the PO short instead.',
  },
  {
    target: 'rfq-detail-reopen-banner',
    title: 'Reopen request waiting',
    purpose: 'Shown while a request to take a vendor back is waiting for approval. The person who asked can withdraw it. Meanwhile Accounts cannot upload, move or close that vendor’s PO.',
  },
  {
    target: 'rfq-detail-handoffs',
    title: 'With Accounts',
    purpose: 'Per vendor sent to Accounts: where it is (waiting for PO, draft, in approval, approved, sent to store, closed), the PO numbers, who sent it and whether the email to Accounts went. Resend email tries again. Accounts users (not the purchaser) also see Open in Purchase Orders, which jumps to the entry where they upload the PO.',
  },
  {
    target: 'rfq-detail-copy',
    title: 'People copied',
    purpose: 'People told about this RFQ for their information (bell, email and Teams when it was sent). They can open it to read but never approve. The RFQ’s purchaser can change the list.',
    after: 'Vendors never see who is copied.',
  },
  {
    target: 'rfq-detail-po-create-btn',
    title: 'Open requisition to upload PO',
    purpose: 'The next step once the quotations are in: make the PO in Tally, then open the requisition and press Upload PO.',
    why: 'POs are made in Tally, not in the portal. Uploading the Tally PO on the requisition builds the PO from its lines, so the store receives it (GRN) at the PO price.',
    after: 'On the requisition, Upload PO asks for the Tally PO number + PDF, the vendor (L1 by default; another needs a reason), the delivery store and each line’s price, and sends it for approval.',
  },
  {
    target: 'rfq-detail-po-view-approval-btn',
    title: 'View Approval Status',
    purpose: 'Once the PO has been sent for approval, opens the requisition\'s own PO Approval section to see who has signed off so far.',
  },
  {
    target: 'rfq-detail-single-quotation',
    title: 'Single Quotation',
    purpose: 'Shown only when this RFQ was raised with just one vendor quotation — the reason and comments recorded to justify that.',
  },
  {
    target: 'rfq-detail-commercial-terms',
    title: 'Commercial Terms',
    purpose: 'The late delivery clause — and, on older RFQs, the payment terms and delivery lead time agreed with L1 Vendor. On emailed RFQs payment terms and delivery come with each vendor’s quote.',
  },
  {
    target: 'rfq-detail-meta',
    title: 'Details',
    purpose: 'Who created this RFQ, when, and when it was locked.',
  },
  {
    target: 'rfq-detail-continue-draft',
    title: 'Continue & send',
    purpose: 'Only on a saved draft. Opens it on the RFQ form with its lines, vendors and dates filled in, to finish and send it.',
  },
]

const config: TourConfig = {
  id: 'p2p-rfq-detail',
  pageTitle: 'RFQ Detail',
  steps,
}

export default config
