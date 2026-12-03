import { TourConfig } from '../types'

const config: TourConfig = {
  id: 'p2p-requests-list',
  pageTitle: 'Purchase Requisitions',
  steps: [
    {
      target: 'p2p-nav-file',
      title: 'Purchase Requisitions tab',
      purpose: 'Your own Purchase Requisitions (PRs) — the request to buy something. Every purchase in the company starts here.',
      why: 'A PR is the formal "I need this" before money is committed. It is approved by the right heads first, so nobody buys without sanction and every purchase can be traced back to who asked and why.',
    },
    {
      target: 'p2p-nav-users',
      title: 'Vendors tab',
      purpose: 'The vendor master (shared with Finance): company, contact, GST, documents, catalog of items and prices, and the vendor\'s terms. RFQs pick their vendors from here.',
    },
    {
      target: 'p2p-nav-send',
      title: 'R.F.Q tab',
      purpose: 'Request for Quotation — the purchase team asks several vendors for prices against an approved PR and compares them. Shown to roles with View on Procurement › R.F.Q.',
      why: 'Getting more than one quote before ordering is basic purchase control: it proves the price was competitive and protects against favouritism.',
    },
    {
      target: 'p2p-nav-clipboard',
      title: 'Purchase Orders tab',
      purpose: 'Create the PO for a requisition whose RFQ is done, approve it (PO approvers, then any one Director) and track its delivery — all in one tab.',
    },
    {
      target: 'p2p-nav-chart',
      title: 'M.I.S Report tab',
      purpose: 'Management summary of PRs and POs for a period — counts, trends, and who is sitting on pending approvals. Exportable to Excel.',
    },
    {
      target: 'p2p-nav-settings',
      title: 'Settings (gear)',
      purpose: 'Who approves PRs and POs (a preview — set in Organization › Approval Workflows), the company\'s standard terms & conditions, and which events notify whom.',
    },
    {
      target: 'p2p-view-approvedByMe',
      title: 'Approved by me',
      purpose: 'Every requisition you approved, whatever happened after: still waiting for the next approver, approved, or already with Procurement. The status shows where it stands now. Shown to PR approvers.',
    },
    {
      target: 'p2p-view-mine',
      title: 'My requisitions',
      purpose: 'Every requisition you raised, in any status: drafts, ones waiting for approval, ones returned to you for changes, and approved ones. Open a returned one to edit and submit it again.',
    },
    {
      target: 'p2p-view-all',
      title: 'All PRs',
      purpose: 'Every requisition your data access allows you to see. Use "Raised by me" in Filters to see only the ones you raised.',
    },
    {
      target: 'p2p-export-btn',
      title: 'Export',
      purpose: 'Downloads requisitions to Excel (one row per item): All, optionally between two request dates, or Selective.',
    },
    {
      target: 'p2p-import-btn',
      title: 'Import',
      purpose: 'Raise several requisitions from one CSV / Excel sheet — rows with the same PR Ref become one requisition.',
    },
    {
      target: 'p2p-nav-bell',
      title: 'Notifications',
      purpose: 'Bell alerts for approvals you need to give and for changes on your requisitions.',
    },
    {
      target: 'p2p-new-btn',
      title: '+ New Purchase Requisition',
      purpose: 'Opens the form to raise a brand-new Purchase Requisition (PR).',
      after: 'Takes you to a separate New Purchase Requisition page — its own guided tour covers every field there.',
    },
    {
      target: 'p2p-stats',
      title: 'Counters',
      purpose: 'Requisitions shown, how many wait for approval, how many are in progress (approved through receiving) and how many are closed. They follow the search and filters.',
    },
    {
      target: 'p2p-list-search',
      title: 'Search',
      purpose: 'Type a PR number, category, project, requester or purchaser — the list narrows as you type.',
    },
    {
      target: 'p2p-filter-btn',
      title: 'Filter',
      purpose: 'Opens the Filter panel (status, category, purchaser, project, Raised by me). Choices apply at once; the button shows how many filters are on, and "Clear filters" removes them.',
      required: false,
      options: [
        { value: 'Status', meaning: 'Only PRs in one status, for example Pending Approval or PO Raised.' },
        { value: 'All categories', meaning: 'No category filter — every PR is shown.' },
        { value: 'A category (e.g. Raw Material)', meaning: 'Only PRs raised under that purchase category.' },
        { value: 'All purchasers', meaning: 'No purchaser filter.' },
        { value: 'A purchaser name', meaning: 'Only PRs the purchase team has assigned to that purchaser to handle.' },
        { value: 'No purchaser assigned', meaning: 'PRs the purchase team has not picked up yet — useful to spot requests nobody is working on.' },
        { value: 'Raised by me', meaning: 'Switch on to show only the requisitions you raised yourself.' },
        { value: 'Project', meaning: 'Only PRs raised for one project. Lists only the projects that have a requisition.' },
      ],
    },
    {
      target: 'p2p-list-table',
      title: 'Purchase Requisition Number / Category / Project / Required Date / Priority / Status',
      purpose: 'Every PR you have raised, with its category, linked project, required date, priority, and current status at a glance.',
    },
    {
      target: 'p2p-list-status',
      title: 'Status badge',
      purpose: 'Where the PR is in its life cycle.',
      options: [
        { value: 'Submitted', meaning: 'Raised and waiting for the assigned heads to approve. Nobody has signed yet.' },
        { value: 'Partially Approved', meaning: 'Some of the assigned approvers have signed, others are still pending.' },
        { value: 'Approved', meaning: 'All approvers have signed. The purchase team can now get quotes (RFQ) and raise a PO.' },
        { value: 'PO Raised', meaning: 'A Purchase Order has been created for this PR and is waiting for PO approval.' },
        { value: 'PO Approved', meaning: 'The PO is approved and can be sent to the vendor.' },
        { value: 'Partially Received', meaning: 'Some of the material has arrived at the store (GRN done for part of the quantity).' },
        { value: 'Received', meaning: 'All material has arrived at the store.' },
        { value: 'Closed', meaning: 'Finished — nothing more will happen on this PR.' },
        { value: 'Rejected', meaning: 'An approver turned it down. Open it to see the reason; raise a fresh PR if still needed.' },
        { value: 'Cancelled', meaning: 'Withdrawn — no longer needed.' },
      ],
    },
    {
      target: 'p2p-list-table',
      title: 'See a PR\'s lines',
      purpose: 'Click a row to open it in place: its lines appear under it with item, quantity, unit, project, category, purchaser and each line\'s own buying status. Click the row again to close it. Click the PR number to open the full requisition (approval, RFQ & PO, history).',
    },
    {
      target: 'p2p-list-approve',
      title: 'Approve (PO)',
      purpose: 'Shown only to PO approvers on a PR whose Purchase Order is waiting for their signature — approve the PO straight from the list.',
    },
    {
      target: 'p2p-list-reject',
      title: 'Reject (PO)',
      purpose: 'Rejects the waiting Purchase Order. You can type a reason so the purchaser knows what to fix.',
    },
  ],
}

export default config
