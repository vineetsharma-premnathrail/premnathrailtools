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
      target: 'po-sent-detail-meta',
      title: 'What the buyer sent',
      purpose: 'The RFQ and requisition, the vendor and the terms agreed (payment, delivery, late-delivery clause), and any note from the buyer.',
    },
    {
      target: 'po-sent-actions',
      title: 'Next step',
      purpose: 'Upload PO: attach the PO made in Tally (number and PDF), check the lines and prices, and send it for approval. Ask to reopen: take the vendor back to the buyer (needs Accounts and the buyer to approve).',
      why: 'The buyer who chose the vendor cannot upload its PO (separation of duties): another Accounts user does it.',
    },
    {
      target: 'po-sent-papers',
      title: 'Papers checked (new vendors)',
      purpose: 'For a vendor no PO was ever made with, open the shared GST certificate and bank proof, then click Papers checked (add a note if useful). Your name and the date are kept.',
      why: 'Upload PO stays off until the papers are checked. The person who sent the vendor cannot check it; another Accounts user does.',
    },
    {
      target: 'po-sent-lines',
      title: 'Awarded lines',
      purpose: 'What was awarded to this vendor, how much is already on a PO and how much is left to order.',
    },
    {
      target: 'po-sent-documents',
      title: 'Documents shared by the buyer',
      purpose: 'Vendor papers from the vendor master (GST certificate, cancelled cheque or bank letter) for setting a new vendor up in Tally. Click View to open one.',
    },
    {
      target: 'po-sent-pos',
      title: 'Purchase orders',
      purpose: 'The POs made for this vendor with their status. Move to GRN appears once the PO is approved: until you click it, the store cannot receive the goods. Close PO writes off what will not be received.',
      after: 'Move to GRN tells the buyer and the requester. Close PO asks for a reason and shows the balance per line first. The same buttons are on the PO itself (All POs, Accounts tab).',
    },
  ],
}

export default config
