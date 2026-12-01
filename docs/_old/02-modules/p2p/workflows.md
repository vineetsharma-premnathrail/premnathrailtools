---
doc_id: ERP-WF-P2P-001
title: Procurement (P2P): business processes and workflows
category: Workflow
status: Draft
version: 1.0
owner: Vineet Sharma (Project Lead)
audience: Business users, analysts, developers, auditors
last_verified: 2026-11-26
review_cycle: Monthly
---

# Procurement (P2P): business processes and workflows

## 1. Process map
```mermaid
flowchart TD
  A[Raise requisition] -->|Save as Draft| A
  A -->|Submit| B{PR workflow on?}
  B -->|off| D[Approved]
  B -->|on| C[PR approval]
  C -->|return| A
  C -->|reject| X[Rejected]
  C -->|approve| D
  D --> E[Stock check per line]
  E -->|in stock| F[Issue from stock]
  E -->|not in stock| G[Sent to procurement]
  G --> H[RFQ per buyer] --> I[Quotes and comparison] --> J[Award by quantity]
  J --> K[Upload PO with Tally number and prices]
  K --> L[PO approval]
  L -->|return| K
  L -->|reject| J
  L -->|approve| M[PO released]
  M --> N[GRN or service entry] --> O[Closed]
  M --> P[Amendment]
```
Figure 1: Procurement flow. The text equivalent is the step tables below.

Requisition states and who may move them (set by the code; after approval the state is only a roll-up of the POs and RFQs):
| State | Meaning | Moved by |
|---|---|---|
| `draft` | Private to the requester | Requester: Submit, discard, edit |
| `submitted` | In PR approval | Approvers; requester may withdraw; cancel |
| `returned` | Sent back for changes (or withdrawn) | Requester: edit, Resubmit for Approval, or cancel |
| `approved` | Approved, nothing out for quotes | Roll-up; buyers |
| `vendor_quotations` | An RFQ is out for quotes (`vendor_selected` when only Before-PO RFQs) | Roll-up |
| `po_drafted` | A PO is still a draft | Roll-up |
| `po_raised` | A PO is in approval | Roll-up |
| `po_approved` | Every live PO released, nothing received | Roll-up |
| `partially_received`, `received` | Goods or services received in part or in full | Roll-up from GRNs and accepted service entries |
| `closed` | Closed or short-closed, or nothing left to buy | Purchase; automatic when every line was issued from stock or short-closed |
| `rejected`, `cancelled` | Terminal | Approver or Purchase (rejected before any PO); requester or Purchase (cancelled) |

## 2. Processes

### 2.1 Raise a requisition
**Trigger:** a person needs material or a service. **Actors:** requester. **Result:** requisition `P2P-YYYY-NNNN` in approval or draft.
| Step | Actor | Action | System response | Next |
|---|---|---|---|---|
| 1 | Requester | Purchase Requisitions > New requisition. Pick Purpose (first field). | Form offers the categories, item types and charged-to for that purpose | 2 |
| 2 | Requester | For Project or Service: type the project (for example PEW-17A) and pick the Project Head. Set Required Date, Priority (Standard or Urgent), Notify people (optional), Remarks. | Header saved | 3 |
| 3 | Requester | Item Details > Add Item. Pick the item from the Item Master, or type Category, Item name, Technical details and UOM when it is not yet there. Enter Make, Part Code, Qty, Ship To, files. | Each Item Master line keeps its item id; a typed line waits for Store to give it a code on the GRN | 4 |
| 4 | Requester | Save as Draft, or Submit. | Draft: private, light checks only. Submit: full checks; the stock snapshot is taken; the engine sends it to the approvers or approves it at once | 5 |
| 5 | System | Notify list people get a bell notice when submitted (not for drafts). | `p2p_request_notify` event | 2.2 |
**Exceptions and controls (real messages):**
| Message | Fix |
|---|---|
| "Choose the purpose of this requisition - ..." | Pick a Purpose |
| "Line 2 (...): choose Project or Inhouse." / "quantity must be more than 0." | Complete the line |
| "Line N: pick the item from the Item Master. If it's a new item, add it first in Store > Item Master, then select it here." | Pick an item (or type the item on the form) |
| "Line N: type the category ... it decides which buyer gets this line." / "type the unit (UOM)..." | Fill the typed line. Wording gap: with `BUYER_BY_CATEGORY_ENABLED = False` the category does not pick a buyer today (lines are saved without one and Purchase assigns them), so that sentence is not true for users |
| "... is a consumable item, which isn't bought on a ... requisition - pick an item of type: ..., or change the purpose." | Change the item or the purpose |
| "A <purpose> requisition needs the project of the machine being built." / "Pick the machine project this requisition is for." | Name the project |
| "Add at least one item line before submitting the requisition." | Add a line |
| "<number> can't be submitted yet - fill in ... Click Edit to complete the draft." | Edit the draft |
| "RFQ RFQ-... has been raised against this requisition, so it can no longer be edited. ..." | Ask the buyer to cancel and raise a new requisition |
**States:** draft > submitted > approved (or returned, rejected, cancelled). Edit allowed in draft, returned, submitted, approved until an RFQ, live PO or stock issue exists; editing a submitted or approved requisition withdraws its approval.
**Notifications:** see section 3.

### 2.2 Approve a requisition (PR) or a PO
**Trigger:** requisition or PO submitted. **Actors:** approvers named by the workflow. **Result:** approved, rejected, returned or withdrawn.
| Step | Actor | Action | System response | Next |
|---|---|---|---|---|
| 1 | System | Engine resolves approvers from the stages and conditions; refuses with the reason when a stage has nobody | Bell and Teams to approvers; email with Approve and Reject | 2 |
| 2 | Approver | Opens the requisition or PO (Approvals queue, "Waiting for me") and clicks Approve, Reject or returns it for changes | Comment mandatory on approve; reason mandatory on reject | 3 |
| 3 | System | PR: on last approval status `approved` and stock check runs. PO: that PO is released; its info rates and price history update; the requisition status is rolled up | Requester told | 2.3 or 2.7 |
**Approvals:** `p2p.purchase_requisition`, `p2p.purchase_order`, `p2p.po_amendment` (see [overview](overview.md) section 5). A PO rejection cancels only that PO and frees its quantity; a PO return puts only that PO back to draft; neither rejects the requisition.
**Exceptions (real messages):** "Give the reason for rejecting - the requester needs it to understand what to change." (422); "A PO of this requisition ... is awaiting approval - ask a PO approver to reject it (or the buyer to withdraw it) instead of cancelling the requisition." Older requisitions or POs still on the pre-workflow route are moved into the workflow the first time someone approves or rejects them, and the user is told to repeat the action.

### 2.3 Stock check and issue from stock
**Trigger:** requisition approved. **Actors:** system, Store Manager or admin, buyer.
| Step | Actor | Action | System response | Next |
|---|---|---|---|---|
| 1 | System | Re-checks free stock per line (on hand minus reserved, all warehouses) | Out-of-stock or unmatched lines become `sent_to_procurement`; fully available lines wait; partial lines wait for a split | 2 |
| 2 | Buyers | Told the result ("PR Approved - Stock Check Result", "Lines For You") | Bell, Teams for the main buyer | 3 |
| 3 | Authorised person | Runs Stock check on a pending line (feature `fulfilment`) | Shows the Ship To store and every warehouse with free stock, fullest first | 4 |
| 4 | Authorised person | Issue from Stock (comment, quantity, warehouse) or Send to Procurement | Material issue created and stock posted; partial issue splits the line and the rest goes to procurement; a fully issued requisition closes | 2.4 |
**Exceptions:** "Add a comment before issuing - e.g. who received it or where it was handed over."; "Only the Store Manager picked on this requisition can issue its items from store stock." (see [requirements](requirements.md) OP-1: this blocks non-admins on engine requisitions); "Stock can only be checked on an approved PR".

### 2.4 RFQ, quotes, comparison and award
**Trigger:** lines sent to procurement. **Actors:** buyer, purchase head. **Result:** awards by quantity per line.
| Step | Actor | Action | System response | Next |
|---|---|---|---|---|
| 1 | Buyer | On the requisition click Raise RFQ (or R.F.Q > new). Pick own lines (or the lines of a buyer if allowed). | One RFQ per requisition and buyer; a line already on another RFQ of the buyer is refused; a line with no buyer is claimed by the buyer who puts it on the RFQ | 2 |
| 2 | Buyer | Pick vendors to email, quote-by date (default today + setting days), note, late delivery clause, reason if fewer vendors than the minimum. Or attach quote files with L1 to L4 vendor tier and terms | Draft RFQ saved | 3 |
| 3 | Buyer | Submit the RFQ | Validations pass; the RFQ locks; invited vendors are emailed; requisition status rolls up to `vendor_quotations` | 4 |
| 4 | Buyer | Record each vendor's quote per line (prices, quantities, terms, vendor file); replace until a PO uses it | Quote saved | 5 |
| 5 | Buyer | Open Comparison | Lines by vendors with landed cost, L1 per line and overall; Excel export | 6 |
| 6 | Buyer | Award each line by quantity (whole or split); give a reason (5+ characters) when the vendor is not L1; 0 takes an award back | Awards saved under the requisition lock | 2.5 |
**Exceptions (real messages):** "Only N vendor(s) picked - Procurement > Settings asks for at least M. Add more vendors, or write the reason for a limited quotation."; "Set the quote-by date..."; "The quote-by date is in the past..."; "Late delivery clause is required - write the penalty agreed with the L1 vendor for late supply (it prints on the PO)."; "Reason for single quotation is required when only L1 is attached"; "RFQ ... is still a draft. Quotes are recorded after the RFQ is submitted - submit it first."; "... quote can't be awarded: <reason>."; "'<item>' has nothing left to order - it is already on POs or short-closed. Cancel a PO to award it again."; "Another buyer is changing this requisition right now ... Wait a few seconds, reload the page..." (409). The earlier header-level technical and commercial evaluation steps answer 410 "This step was replaced by line quotations and the quotation comparison (award per line)."
**Notifications:** vendor RFQ emails; reminder one day before the quote-by date; when the date passes the buyer is told how many quotes came in.

### 2.5 Upload PO and PO approval
**Trigger:** award made (or an RFQ with no quotes and a vendor picked from the master). **Actors:** buyer, PO approvers. **Result:** a released PO.
| Step | Actor | Action | System response | Next |
|---|---|---|---|---|
| 1 | Buyer | Make the PO in Tally and print it to PDF | Outside the portal | 2 |
| 2 | Buyer | On the requisition or RFQ click Upload PO: Tally PO number, PDF, vendor (a quote with awards, or an L1 to L4 file, or the vendor master), ship-to store, delivery date and terms, cost centre if needed, per line quantity, unit price and GST % | PO `PO-YYYY-NNNN` built from the awarded lines at the Tally prices; the PDF is stored; the PO goes straight to approval | 3 |
| 3 | System | Checks vendor Active and not blocked by Quality; builds the approval context with risk facts | Status `issued`; requisition rolled up to `po_raised` | 4 |
| 4 | PO approvers | Approve, reject, or return (2.2) | Released, cancelled, or back to draft | 5 |
| 5 | System | On release | Item rates and price history updated; requester told; PO may now be received | 2.7 |
A returned PO is edited as a draft (prices, delivery details) and sent again; a draft no longer wanted is discarded with a reason, which frees its quantity and its Tally number. Once released the PO is changed only by an amendment (2.6).
**Exceptions (real messages):** "Enter the Tally PO number - the voucher number of this PO in Tally."; "Tally PO <no> is already on <PO> - check the number in Tally; one Tally PO belongs to one portal PO."; "Attach the Tally PO as a PDF file (print it from Tally to PDF)."; "That file isn't a real PDF..."; "The PDF is larger than N MB - print it again at a lower quality."; "N PO line(s) have no GST / tax % - enter it as on the Tally PO (type 0 if the item is exempt) and upload again."; "Pick the store the goods are delivered to - ..."; "Enter a unit price for every line before sending the PO for approval - missing: ..."; "Vendor <name> is <status> in the vendor master, so no purchase order can be raised to it. Ask Purchase/Finance to set it Active in Procurement > Vendors, or pick another quoted vendor."; department running cost: "PO '...' is for a department running cost (...) but has no cost centre - pick the cost centre on the PO before sending it for approval...". A Before-PO receipt cancelled by Store during the upload stops the upload with an explanation.

### 2.6 Amend a released PO
**Trigger:** price, quantity, tax, delivery or terms change after release. **Actors:** buyer with `purchase_orders:amendments`; approvers.
| Step | Actor | Action | System response | Next |
|---|---|---|---|---|
| 1 | Buyer | Purchase Orders > PO > Amend PO: change lines, add or delete lines, set delivery and reason | Form shows received, invoiced and service-entry floors | 2 |
| 2 | Buyer | Send for approval | Floors checked; quantity added to a requisition line checked under the lock; amendment goes to the `p2p.po_amendment` workflow | 3 |
| 3 | Approvers | Approve | Floors checked again; changes applied; amendment number and revision bump; the PO document is rebuilt as "Amendment N"; item rates updated | End |
Buyer may withdraw a pending amendment. **Messages:** "'<item>': quantity can't go below N - that much has already been received. Set it to N or more."; "'<item>' can't be deleted from PO ...: part of it has already been received/invoiced... Reduce its quantity to N instead (short-close the balance)."; "'<item>': the price can't change - Finance has already booked an invoice ... Settle the difference with a debit / credit note in Finance instead."

### 2.7 Receive goods and services
**Trigger:** goods arrive. **Actors:** Store receiver, quality inspector, requester.
| Step | Actor | Action | System response | Next |
|---|---|---|---|---|
| 1 | Store | Store > GRN: pick an Upcoming PO, store, received quantity per line (never above outstanding), batches or serials where the item needs them, delivery documents | PO row locked; GRN `GRN-YYYY-NNNN` created | 2 |
| 2a | System | Item flagged Quality check on receipt | Quality stock plus an incoming inspection lot; Quality's usage decision writes accepted and rejected back | 3 |
| 2b | System | Any other stock item | Free stock at the PO rate; line accepted; GRN completes on save; requester told | 3 |
| 2c | System | Asset line | Receipt and inspection recorded; no stock quantity or value (Finance capitalises) | 3 |
| 3 | Inspector | Inspect: Passed, Failed or Partial (accepted plus rejected equals received) | Accepted quantity posts to stock; PO becomes `partially_fulfilled` or `fulfilled`; requisition rolls up | 4 |
| 4 | System | Short receipt | Audit line "received less than ordered ... Pending from <vendor>"; PO creator told; PO stays open for the balance | End |
Other receiving processes:
- **Before PO receipt:** Store records goods that arrive before a PO. Stock posts at once (Free, or Quality stock plus a lot). Procurement sees it in Purchase Orders > Before PO, creates the requisition, uploads the PO, and the later GRN only settles that quantity.
- **Reverse a GRN:** reason mandatory; allowed only if not invoiced, not returned and without a Quality lot.
- **Return to vendor:** against a GRN line: reason (Rejected in inspection, Damaged in transit / on receipt, Wrong item supplied, Excess quantity supplied, Other); accepted stock leaves Free stock at the PO rate, the vendor owes a replacement, a pending debit note goes to Finance when invoiced. Rejected material under an NCR goes back through the NCR.
- **Service entry:** for service lines record quantity and period, then accept; acceptance counts as receipt and is what the invoice line matches. Statuses draft, accepted, cancelled.
- **Delivery costs:** planned PO charges (Freight, Packing & forwarding, Transit insurance, Customs duty, Clearing & handling, Other delivery cost; spread by line value or quantity) or a landed-cost voucher billed later; amounts are before GST.
**Exceptions (real messages):** "Requisition ... was closed on <date> - goods can't be received on it, and a closed requisition can't be reopened. Raise a new requisition for what is still needed."; "PO '...' is still waiting for its approvers. Goods can be received against it once its own approval is complete..."; "Received quantity for '<item>' exceeds what's still outstanding on the PO (N remaining)"; "'<item>' is under Quality inspection (...) - its accepted/rejected split comes from the lot's usage decision in Quality > Inspection Lots, not from the GRN."; "GRN ... went through Quality inspection (...), so it can't be reversed. ..."; "Say why this GRN is being reversed (e.g. 'entered against the wrong PO')...".

### 2.8 Short-close, close and cancel
| Step | Actor | Action | System response |
|---|---|---|---|
| Short-close a line | Line buyer or purchase head | Short-close on the line with a reason | The not-yet-ordered quantity is written off; bell to requester and buyer (`p2p_line_short_closed`) |
| Move a line to another buyer | Purchase head | Move to another buyer | The not-ordered quantity moves; old, new buyer and requester told |
| Close | Purchase (`close` feature) | Close on a `received` requisition | Status `closed`; requester told |
| Short-close requisition | Purchase | Close on a `partially_received` requisition with a reason | Unreceived and never-ordered quantity written off line by line; no more goods can be received |
| Cancel | Requester or person whose Edit scope covers it | Cancel Requisition | Draft POs cancel with it; an approved PO needs `purchase_orders:cancel`, a reason, and no GRN awaiting inspection |
**Messages:** "Only part of this order has been received. Give a reason to short-close it (e.g. the vendor won't supply the balance); the unreceived quantity is written off and no more goods can be received against this PO."; "PO ... of this requisition is still a draft or waiting for approval, so it can't be closed yet. ..."; "Goods receipt ... is still awaiting quality inspection. Finish its inspection first, then short-close the requisition."; "Part of this order has already been received, so the requisition can't be cancelled. ... Purchase can short-close it: Close Requisition with a reason."

### 2.9 Track and follow up
- **Requester tracker:** per line, stock decision, buyer, RFQ, PO, PO approval, GRNs; no money; vendor name only for people who may see PO commercials. Line states: Waiting for stock check, Issued from stock, With buyer - RFQ not sent yet, Waiting for vendor quotes, Vendor chosen - PO to upload (or "PO rejected, upload again"), PO in approval, With vendor, Partly received, Received, Closed short.
- **My Lines:** buyer worklist, sorted by requisition number then line; filters for state, search, urgent, overdue; the purchase head sees every buyer and the unassigned lines.
- **PO Tracking:** each PO with its stage, delivered percent, days to delivery, open value; filters for stage, delivery (Overdue, Due in 7 days), vendor, buyer; sort options.
- **PO history and open items:** per PO line every GRN, return, service entry and invoice; open items report with Excel export.
- **Item Rates:** vendor and item rates (rate contract, last PO and quoted prices), approved vendors per item, price history of released POs.

## 3. Notifications raised
Teams only for approvals and reminders; the rest is bell. Role channels are set in Organization > Roles > Notifications. Source: [notification events](../../12-reference/notification-events.md).
| Event | Who | Channel |
|---|---|---|
| Requisition raised, awaiting approval | Approvers of the current stage | Bell, Teams, email |
| `p2p_request_notify` | People on the Notify list | Bell |
| `p2p_request_approved` / `p2p_request_rejected` / returned | Requester | Bell |
| `p2p_stock_routing` | Main buyer and buyers of lines | Bell, Teams |
| `p2p_request_item_issued_from_stock` | Requester | Bell |
| `p2p_request_buyer_assigned` | Assigned buyer | Bell, Teams |
| `p2p_line_buyer_reassigned`, `p2p_line_short_closed` | Buyers and requester | Bell |
| PO awaiting approval; `p2p_po_approval_pending` | PO approvers; Partners except the one who acted | Bell, Teams, email |
| `p2p_po_approved` | Requester | Bell |
| `p2p_po_rejected`, `p2p_po_returned` | PO buyer and requester, with the reason | Bell |
| `p2p_po_discarded` | Requester, RFQ buyer, line buyers | Bell |
| `p2p_ev_pre_po_receipt_recorded` | Buyer of the items | Bell, Teams |
| `p2p_grn_recorded` (short supply called out), `p2p_grn_completed` | PO creator; requester | Bell |
| `p2p_request_closed`, `p2p_request_cancelled` | Requester | Bell |
| PO overdue (`po_overdue_reminders`) | PO's buyer, daily while overdue | Bell, email |
| RFQ quote reminder (`rfq_reminders`) | Vendors by email; buyer when the date passes | Email, bell |

## Open points
- Wording gap: the typed-line category message in `item_link.py` still says the category decides the buyer (see 2.1); change it while buyer routing is off.
- verify: Teams delivery for "PO overdue" and "RFQ quote reminder" (job code read, channel not confirmed).
- verify: the step "Return" label on the approval screen in the browser.
- OP-1 from [requirements](requirements.md): issue from stock for non-admins.
- verify: the exact Word-document output for a PO (see [io](io.md) section 2.1).

## Related documents
- [Overview](overview.md) · [Requirements](requirements.md) · [Inputs and outputs](io.md)
- [Vendor master workflows](../vendor/workflows.md)
- [API reference: p2p](../../12-reference/api/p2p.md) · [Approval types](../../12-reference/approval-types.md)
