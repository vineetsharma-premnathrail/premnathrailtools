import { TourConfig } from '../types'

const config: TourConfig = {
  id: 'p2p-request-detail',
  pageTitle: 'Purchase Requisition Detail',
  steps: [
    {
      target: 'pr-detail-status',
      title: 'Status',
      purpose: 'Where this requisition is right now.',
      options: [
        { value: 'Submitted', meaning: 'Waiting for its approvers (the Approval panel shows who).' },
        { value: 'Returned for changes', meaning: 'An approver sent it back (or you withdrew it) — fix it and Resubmit, or cancel it.' },
        { value: 'Partially Approved', meaning: 'Some approvers have signed, others are still pending.' },
        { value: 'Approved', meaning: 'Fully approved — store issues what is in stock, purchase buys the rest.' },
        { value: 'PO Raised / PO Approved', meaning: 'A Purchase Order exists for this requisition / has been approved.' },
        { value: 'Partially Received / Received', meaning: 'Some / all material has arrived at the store.' },
        { value: 'Closed', meaning: 'Finished.' },
        { value: 'Rejected / Cancelled', meaning: 'Stopped — see the Approval section for who and why.' },
      ],
    },
    {
      target: 'pr-detail-back',
      title: '← Back',
      purpose: 'Returns to the Purchase Requisitions list.',
    },
    {
      target: 'pr-detail-tabs',
      title: 'Sections',
      purpose: 'The requisition is split into tabs: Details, Approval, Items, Procurement (RFQs, POs, goods received), Attachments and History. Click a tab to see that part. A tab with nothing in it is not shown.',
    },
    {
      target: 'pr-detail-request-info',
      title: 'Request Details',
      purpose: 'Purpose, what it is charged to, requester, purchaser, request and required dates, and remarks — everything entered when this requisition was raised.',
    },
    {
      target: 'pr-detail-tracker',
      title: 'Procurement progress',
      purpose: 'Where every line of this requisition is, for the requester and every purchaser: who approved the requisition, then per line the purchaser, the RFQ, the PO and who approved it and when, the goods received (GRN), and the quantities requested, ordered, received and still pending. Click the arrow on a line to see each PO of that line with its approval steps and goods received. A line shown "Over-ordered" has more on POs than the requisition needs.',
      why: 'Requesters no longer have to ask the purchaser where their material is. Prices are not shown here.',
    },
    {
      target: 'pr-tracker-add-terms',
      title: 'Add terms pages',
      purpose: 'Shown to the purchaser when Accounts have uploaded the Tally PO: it waits for you. Opens the two terms pages (commercial terms; force majeure, cancellation, acceptance and general terms) with Payment terms and Delivery already filled from the vendor’s quote and the delivery days. Save & send for approval stores them and sends the PO to the approvers.',
      why: 'The terms lock once sent, so what the approvers approve is exactly what goes to the vendor. Save keeps a draft without sending. If the purchaser is away, the Purchase head can do this step.',
      after: 'The PO moves to In approval. If an approver returns it, the reason (PO mistake or PR mistake) tells who fixes what.',
    },
    {
      target: 'pr-tracker-summary',
      title: 'Summary',
      purpose: 'One line that says how far the requisition has got, e.g. "3 of 5 lines ordered · 1 waiting for an RFQ · 1 PO in approval". The status next to it is where the requisition is at its furthest point.',
    },
    {
      target: 'pr-detail-open-rfq',
      title: 'Open RFQ',
      purpose: 'Once an RFQ is raised on this requisition, a button for it appears at the top of the page. Open takes you to the RFQ to record quotes and award lines.',
      why: 'One requisition can have several purchasers (by item type). Each purchaser quotes and orders only their own lines, so one purchaser never blocks another.',
    },
    {
      target: 'pr-detail-raise-rfq',
      title: 'Raise RFQ',
      purpose: 'Opens the RFQ form for this requisition. You pick which of your own lines go on it (all ready lines are ticked); lines that wait for the stock check or belong to another purchaser are not offered.',
    },
    {
      target: 'pr-detail-upload-po',
      title: 'Upload PO',
      purpose: 'On an RFQ that has been sent to vendors, the purchaser who owns it (or the Purchase head) uploads the PO made in Tally. One upload is one vendor: pick the vendor, tick the lines it supplies and lower a quantity if less is ordered, then enter the Tally PO number, the PDF, the delivery store and each line’s price. Each PO goes for its own approval. Repeat for the next vendor.',
      why: 'Splitting by vendor and quantity lets one RFQ end in several POs, and the tracker follows each one.',
    },
    {
      target: 'pr-detail-po-info',
      title: 'Purchase Order',
      purpose: 'Shown once a Purchase Order has been raised against this requisition — its PO number, vendor, and the PO document itself.',
    },
    {
      target: 'pr-detail-vendor-quotations',
      title: 'Vendor Quotations',
      purpose: 'The vendor quotation attachments collected on an RFQ of this requisition, one per vendor tier (L1–L4). Each RFQ with files has its own block, named after the RFQ.',
    },
    {
      target: 'pr-detail-po-approval',
      title: 'PO Approval',
      purpose: 'Shown once this requisition reaches the RFQ stage. Once a PO is sent for approval this panel lists each stage of the "Purchase order" workflow (Organization › Approval Workflows), who approved and their comment; if you are the current approver you Approve, Return or Reject right here. When several POs wait at once, each PO has its own panel with its own Approve and Reject: a decision on one PO never changes the others, and a rejected PO does not reject the requisition. Older POs show their old approval chain.',
    },
    {
      target: 'pr-detail-approval',
      title: 'PR approval',
      purpose: 'Who approves this requisition, stage by stage (the "Purchase requisition" workflow), who has signed and their comments. If you are the current approver (or their delegate) you Approve, Return for changes or Reject here; the requester can withdraw it while it waits. Older requisitions show their originally assigned approvers.',
    },
    {
      target: 'pr-detail-approve',
      title: 'Approve',
      purpose: 'Approves this requisition on your behalf. Only shown when you are looking at it from the P.R Approval list and are one of its pending approvers (or an admin).',
    },
    {
      target: 'pr-detail-approve-po',
      title: 'Approve PO',
      purpose: 'Approves the Purchase Order raised against this requisition. Only shown from the P.O Approval list when you are a pending PO approver.',
    },
    {
      target: 'pr-detail-reject',
      title: 'Reject',
      purpose: 'Rejects this requisition (or its PO) with an optional reason — visible on the requisition afterward.',
      why: 'Rejecting cannot be undone from here; the requester would need to raise a fresh requisition.',
    },
    {
      target: 'pr-detail-items',
      title: 'Item Details',
      purpose: 'Every line item on this requisition — description, make, part code, unit, quantity, and any per-item attachments. Each still-undecided line runs its store stock check automatically and shows the result inline. Only the Store Manager picked on this requisition (or an admin) can issue from stock: pick the store to Issue From (defaults to the Ship To store, else the one with the most stock) and a comment is required. If stock covers only part of the quantity, the button issues what is available and only the shortfall goes to procurement on this same requisition. The Purchase team sends lines with no or too little stock to procurement.',
    },
    {
      target: 'pr-detail-issue-from',
      title: 'Issue From',
      purpose: 'Store Manager only. The store location to issue this line from — each option shows how much is available there.',
      whatToEnter: 'Pick the store that physically holds the stock. Defaults to the Ship To store, else the store with the most stock.',
      why: 'Using stock already on the shelf before buying more avoids tying up money in duplicate inventory.',
    },
    {
      target: 'pr-detail-issue-qty',
      title: 'Issue Qty',
      purpose: 'How many to issue from stock now. Defaults to the most that store can give, up to the requested quantity.',
      whatToEnter: 'A number from 0 up to the smaller of requested qty and available stock.',
      validExample: 'Requested 10, available 6 → 6',
      invalidExample: 'Requested 10, available 6 → 8 (more than is in stock)',
    },
    {
      target: 'pr-detail-issue-btn',
      title: 'Issue from Stock / Issue & Buy',
      purpose: 'Issues the quantity above from the chosen store. If stock covers only part, the label reads "Issue X & Buy Y" — Y is the shortfall that goes to procurement on this same requisition.',
      after: 'You are asked for a comment (required). The stock is reduced and the line shows as issued.',
    },
    {
      target: 'pr-detail-send-procurement-btn',
      title: 'Send to Procurement',
      purpose: 'Shown to roles with Edit on Purchase Requisitions and its Stock check & issue from stock feature, when stock does not fully cover the line. Marks this line to be bought from a vendor instead of issued from stock.',
      after: 'After you confirm, the line goes to the RFQ/PO process.',
    },
    {
      target: 'pr-detail-attachments',
      title: 'Attachments',
      purpose: 'Supporting and specification documents uploaded when this requisition was created.',
    },
    {
      target: 'pr-detail-history',
      title: 'History',
      purpose: 'Everything that happened on this requisition, newest first. Each uploaded Tally PO keeps its own PDF here (Open PO PDF), even if it was uploaded again later.',
    },
  ],
}

export default config
