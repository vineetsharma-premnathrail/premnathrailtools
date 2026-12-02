import { TourConfig } from '../types'

const config: TourConfig = {
  id: 'p2p-po-sent-detail',
  pageTitle: 'Sent to Accounts entry',
  steps: [
    {
      target: 'po-sent-detail-back',
      title: '← Back',
      purpose: 'Returns to Purchase Orders (All POs).',
    },
    {
      target: 'po-sent-tabs',
      title: 'Sections',
      purpose: 'One section at a time: Details (what the purchaser sent), Lines (awarded quantities), Documents (vendor papers) and Purchase orders (Upload PO, Move to GRN, Close PO).',
    },
    {
      target: 'po-sent-detail-meta',
      title: 'What the purchaser sent',
      purpose: 'The RFQ and requisition, the vendor and the terms agreed (payment, delivery, late-delivery clause), and any note from the purchaser.',
    },
    {
      target: 'po-sent-actions',
      title: 'Next step',
      purpose: 'Upload PO: attach the PO made in Tally (number and PDF) and check the lines and prices. The PO then goes to the purchaser, who adds the two terms pages; saving them sends it for approval. Ask to reopen: take the vendor back to the purchaser (needs Accounts and the purchaser to approve).',
      why: 'Anyone whose role has Create on Procurement › Purchase Orders can upload it, the purchaser included.',
    },
    {
      target: 'po-sent-papers',
      title: 'Papers checked (new vendors)',
      purpose: 'For a vendor no PO was ever made with, open the shared GST certificate and bank proof, then click Papers checked (add a note if useful). Your name and the date are kept.',
      why: 'When papers are required, Upload PO stays off until they are checked. Anyone with Create on Purchase Orders can check them.',
    },
    {
      target: 'po-sent-lines',
      title: 'Awarded lines',
      purpose: 'What was awarded to this vendor, how much is already on a PO and how much is left to order.',
    },
    {
      target: 'po-sent-documents',
      title: 'Documents shared by the purchaser',
      purpose: 'Vendor papers from the vendor master (GST certificate, cancelled cheque or bank letter) for setting a new vendor up in Tally. Click View to open one.',
    },
    {
      target: 'po-sent-reupload-btn',
      title: 'Upload corrected Tally PO',
      purpose: 'Shown on a PO an approver returned because of a mistake in the Tally PO. Fix wrong prices or quantities on the PO lines first if needed, then click it, enter the Tally PO number (the current one is filled in) and attach the corrected PDF. The PO number stays the same; after the upload the PO goes to the purchaser for the terms pages.',
      why: 'The approver\'s reason and comment are shown in the popup. Needs both Create and Edit on Procurement › Purchase Orders.',
    },
    {
      target: 'po-sent-pos',
      title: 'Purchase orders',
      purpose: 'The POs made for this vendor with their status ("Waiting for the purchaser’s terms" until the purchaser has added the terms pages; "Returned - Accounts to upload a corrected Tally PO" when an approver found a mistake in the Tally PO itself). Move to GRN appears once the PO is approved: until you click it, the store cannot receive the goods. Close PO writes off what will not be received.',
      after: 'Move to GRN tells the purchaser and the requester. Close PO asks for a reason and shows the balance per line first. The same buttons are on the PO itself (All POs, Accounts tab).',
    },
  ],
}

export default config
