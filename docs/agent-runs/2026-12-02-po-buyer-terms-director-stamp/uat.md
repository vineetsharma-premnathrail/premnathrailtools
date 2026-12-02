# UAT script - PO buyer terms, return reasons, Director stamp (dev data, demo users)

1. Buyer (DEMO Buyer): open an approved requisition with an awarded vendor, click "Send to Accounts for PO", fill delivery days (e.g. 7), attach vendor papers. Expect: the vendor shows as sent to Accounts.
2. Accounts (DEMO Accounts Executive): open the Sent to Accounts entry; for a new vendor tick "Papers checked"; upload the Tally PO number + PDF. Expect: PO shows "Waiting for buyer's terms" - NOT in approval. No approver gets a bell/email.
3. Buyer: bell "PO ... uploaded - add the terms pages". Open the requisition > Procurement > PO > "Add terms pages". Expect: Payment terms from the quote, Delivery "Within 7 days of the PO date (by dd/mm/yyyy)", rest from the standard terms, all editable; fields in the company order (Page 2, then Page 3 General Terms).
4. Accounts: open the same PO's terms. Expect: readable, no Save; message says only the buyer or the Purchase head can change them.
5. Buyer: change Freight, click "Save & send for approval". Expect: PO in approval; terms read-only; Send to vendor not available yet.
6. Approver: click Return. Expect: a popup asks the reason - choose "PO mistake".
7. Accounts: bell "PO returned - upload a corrected Tally PO". Click "Upload corrected Tally PO", new Tally number + PDF. Expect: same portal PO number; PO goes back to the buyer.
8. Buyer: "Add terms pages" > "Save & send for approval". Expect: approval starts again from the first approver.
9. Approver: Return as "PR mistake". Expect: no Accounts re-upload; buyer + requester told with the reason; buyer adjusts terms and sends again.
10. Purchase head (DEMO Purchase Manager): on a waiting PO, do the "Add terms pages" step for an absent buyer. Expect: works.
11. Four-eyes: the buyer and the Accounts uploader are never asked to approve their own PO.
12. Director (final approver): approve. Expect: Send to vendor opens; the PDF shows company stamp + Director signature + "Approved by <Director>, <date>" on EVERY page (Tally pages + both terms pages); terms pages: no letterhead, bordered box, "Page 2 of N", Test Certificate block, General Terms numbered 01.
13. Admin: Organization > Info > Directors: upload / replace the Company stamp and each Director's signature. A plain user is refused.
14. Wording: approval steps read "Director (final approval)"; Organization > Info tab "Directors"; old flag reads "Senior manager".
