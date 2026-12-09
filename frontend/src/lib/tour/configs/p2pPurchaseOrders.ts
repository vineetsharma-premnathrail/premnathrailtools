import { TourConfig } from '../types'

const config: TourConfig = {
  id: 'p2p-purchase-orders',
  pageTitle: 'Purchase Orders',
  steps: [
    {
      target: 'p2p-nav-clipboard',
      title: 'Purchase Orders',
      purpose: 'The one place for POs: every PO with its status, and the vendors the purchasers sent to Accounts that have no PO yet. POs are not created here: Accounts make the PO in Tally and upload it from the Sent to Accounts entry; the purchaser then adds the terms pages and sends it for approval. PO approvals are done in My Approvals; an approver who returns a PO picks the reason (PO mistake or PR mistake).',
    },
    { target: 'po-view-all', title: 'All POs', purpose: 'Every PO from awaiting to closed — counts you can click (awaiting PO, in approval, approved, rejected, returned, with vendor, partly received, received, closed, overdue, due this week), search, a Filters popup (status, delivery, vendor, purchaser, project, dates, sort), and the full PO on a click. Accounts also Close PO or Ask to reopen from the PO.' },
    { target: 'po-add-terms-pages', title: 'Add terms pages', purpose: 'On a PO Accounts have uploaded, the purchaser (or the Purchase head) clicks Add terms pages, checks the two terms pages and clicks Save & send for approval. Until then the PO shows "Waiting for purchaser\'s terms".', why: 'The terms lock once sent; Send to vendor opens only after approval.' },
    { target: 'p2p-pot-reupload', title: 'Upload corrected Tally PO', purpose: 'On a PO an approver returned for a mistake in the Tally PO (status "Returned - Accounts to upload a corrected Tally PO"), Accounts click this, enter the Tally PO number and attach the corrected PDF. The PO number stays; the PO then goes to the purchaser for the terms pages.', why: 'Fix wrong prices or quantities on the PO lines first if needed. Needs both Create and Edit on Procurement › Purchase Orders.' },
    { target: 'p2p-pot-stats', title: 'Counts', purpose: 'How many POs are at each status: awaiting PO (with Accounts), in approval, approved, rejected, returned, with vendor, partly received, received (GRN done) and closed, plus how many are overdue or due within the next week. Open value is what vendors still owe you. Click a count to show only those rows; click it again to show all.' },
    { target: 'p2p-pot-search', title: 'Search', purpose: 'Type a PO number, vendor, item or requisition; the list narrows as you type.' },
    { target: 'p2p-pot-filter-btn', title: 'Filter', purpose: 'Opens the Filter panel: Status, Delivery (overdue / due in 7 days), Vendor, Purchaser, Project and Sort by. The PO date from / to boxes beside it set a range of PO dates.' },
    { target: 'p2p-pot-table', title: 'PO list', purpose: 'One row per purchase order, plus one row for each vendor sent to Accounts that has no PO yet (PO shows a dash and the RFQ number). Status says approved, rejected, returned, in approval, received (GRN done), partly received, with vendor or closed; "Sent to store" tells whether the store can receive it (as soon as the PO is approved), and "Reopen requested" shows a request to take the vendor back.', after: 'Click a PO to open it: Items, Receipts, Approval, Accounts (Close PO, Ask to reopen), Documents and Timeline. Click an awaiting row to open its Sent to Accounts entry.' },
    { target: 'p2p-pot-status-badge', title: 'Status badge', purpose: 'The true status of the PO — hover for what it means. A PO that is only sent for approval shows "In approval", not as an order with the vendor.' },
    { target: 'po-view-before_po', title: 'Before PO', purpose: 'Goods the store already received before a PO existed. Create requisition on a row makes a requisition for that vendor and those items; upload the Tally PO on it and the receipt then shows "PO created" in Store → Before PO.' },
  ],
}

export default config
