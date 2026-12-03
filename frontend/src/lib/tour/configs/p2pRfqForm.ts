import { TourConfig } from '../types'

const config: TourConfig = {
  id: 'p2p-rfq-form',
  pageTitle: 'Raise RFQ',
  steps: [
    {
      target: 'rfq-new-pr',
      title: 'Purchase Requisition',
      purpose: 'The approved Purchase Requisition this RFQ is being raised for.',
      required: true,
      whatToEnter: 'Search by PR number or category. Only requisitions that still have lines you buy, not yet on an RFQ, are listed.',
    },
    {
      target: 'rfq-new-lines',
      title: 'Lines for this RFQ',
      purpose: 'The requisition lines this RFQ asks vendors to quote. Every open line is ticked, including lines of other purchasers and lines with no purchaser; sending the RFQ makes them yours. Lines waiting for the stock check or already on an RFQ are shown greyed with the reason.',
      required: true,
      why: 'Any purchaser may raise the RFQ for any open line, so a requisition is never stuck waiting for a purchaser to be assigned; untick the lines you are not buying.',
    },
    {
      target: 'rfq-vendors',
      title: 'Vendors to ask',
      purpose: 'Pick every vendor you want a quotation from. Each one gets the RFQ by email.',
      required: true,
      whatToEnter: 'Search active vendors from Procurement › Vendors. Each vendor needs an email in the vendor master — a vendor without one is flagged in red and blocks sending.',
      why: 'Procurement › Settings sets the minimum number of vendors to ask. Fewer than that needs a written reason.',
      after: 'Vendors reply to your mailbox. Record each reply on the RFQ\'s comparison page — it ranks L1/L2/L3 automatically.',
    },
    {
      target: 'rfq-vendor-suggestions',
      title: 'Catalog suggestions',
      purpose: 'Vendors whose catalog already lists these items — most items first, then lowest catalog price. Click one to add it to the list.',
    },
    {
      target: 'rfq-quote-by',
      title: 'Quote by',
      purpose: 'The last day vendors can send their quotation. It is printed in the RFQ email.',
      required: true,
      why: 'Defaults to today plus the quote window in Procurement › Settings. It cannot be in the past.',
    },
    {
      target: 'rfq-invite-note',
      title: 'Note to vendors',
      purpose: 'An optional message added to the RFQ email — urgency, site, special conditions.',
      required: false,
      validExample: 'Urgent — needed at site by 5 Nov',
    },
    {
      target: 'rfq-single-reason',
      title: 'Reason for a limited quotation',
      purpose: 'Only shown when fewer vendors are picked than Procurement › Settings asks for. Explains why more vendors were not asked.',
      required: true,
    },
    {
      target: 'rfq-new-copy',
      title: 'CC',
      purpose: 'Optional. People of any department who should see this RFQ. When it is sent they are in CC of every vendor email (with the line files attached), get a bell / Teams notice, and can open the RFQ to read; they never approve anything.',
      after: 'The vendors see them in CC.',
    },
    {
      target: 'rfq-new-save-draft',
      title: 'Save draft',
      purpose: 'Keeps the RFQ unsent: no email goes out and nothing is locked. Raise RFQ on the same requisition (or Continue & send on the draft) opens it again with everything filled in.',
    },
    {
      target: 'rfq-new-save',
      title: 'Send RFQ',
      purpose: 'Checks every required field, saves the RFQ, emails it to every picked vendor and locks it.',
      why: 'If an email fails to go out, the RFQ is still saved — the failure is shown per vendor on the RFQ page, where you can resend.',
      after: 'On success you land on this RFQ\'s own detail page.',
    },
    {
      target: 'rfq-new-cancel',
      title: 'Cancel',
      purpose: 'Discards this RFQ and returns to the R.F.Q list.',
    },
    {
      target: 'rfq-new-back',
      title: '← Back',
      purpose: 'Returns to the R.F.Q list without saving — same as Cancel.',
    },
  ],
}

export default config
