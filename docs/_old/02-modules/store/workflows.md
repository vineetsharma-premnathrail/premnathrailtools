---
doc_id: ERP-WF-STO-001
title: Store (inventory): business processes and workflows
category: Workflow
status: Draft
version: 1.0
owner: Vineet Sharma (Project Lead)
audience: Business users, analysts, developers, auditors
last_verified: 2026-11-25
review_cycle: Monthly
---

# Store (inventory): business processes and workflows

## 1. Process map
```mermaid
flowchart LR
  PO[Procurement: PO] --> GRN[GRN or Before PO]
  GRN -->|Quality check on receipt| Q[Quality stock + inspection lot]
  GRN -->|store inspection| F[Free stock]
  Q -->|accept| F
  Q -->|reject| B[Blocked stock]
  F --> ISS[Issue / Job work / Dispatch]
  F --> TR[Transfer: approve, dispatch, receive]
  F --> RES[Reservation]
  ISS --> RET[Return]
  RET -->|good| F
  RET -->|damaged / rejected| B
  B --> CLR[Clear: scrap, vendor, release]
  F --> CNT[Physical count] --> ADJ[Adjustment, approved] --> F
```
Figure 1: Stock movements in Store. Text equivalent: each process below lists its steps.

State summary (who may change what):

| Document | States | Moved by |
|---|---|---|
| Stock adjustment | Pending approval > Approved or Rejected (or Cancelled) | Named approver (Adjustments > Approve), never the creator |
| Stock transfer | Pending approval > Approved ("to dispatch") > In transit > Received; or Rejected, Cancelled | Approver; sender with Transfers > Dispatch; receiver with Transfers > Receive; raiser may cancel before dispatch |
| Material return | Pending approval > Approved or Rejected; Cancelled | Approvers of each step |
| Physical count | Counting > Submitted > Posted; or Cancelled | Count creator/counters; Posted when the adjustment is approved; rejected adjustment puts it back to Counting |
| Reservation | Active > Fulfilled or Cancelled | Anyone with Reservations edit |
| Before-PO receipt | Waiting for PO > PO created > Closed; or Cancelled | Store (record, cancel while waiting); Procurement (PO) |
| Batch | Active, Blocked | Adjustments > Block / release a batch |
| GRN | Draft > Completed; Reversed | Inspection decision (GRN > Quality inspection decision) |

## 2. Process W1: Create and maintain an item
**Trigger:** a new material is needed. **Actors:** Store user with Item Master create. **Result:** an item with a global code.
| Step | Actor | Action | System response | Next |
|---|---|---|---|---|
| 1 | Store user | Open Inventory > Item Master, press Add Item (or Import) | Form opens; code is previewed, not reserved | 2 |
| 2 | Store user | Pick type, category, unit of measure; enter name, specification, unit-wise names, tax, planning and control flags | Server checks the rules in BR-STO-005 to 008 | 3 |
| 3 | Store user | Save, leaving the code blank | Next global number is assigned (typed code accepted if unique) | 4 |
| 4 | Item owner | If the item came from Before PO, open it and press Mark reviewed | Flag cleared, audited | End |
Exceptions: "Item code 'X' already exists - leave the code blank to auto-generate one." (409). "'<name>' already has stock movements in <unit>, so its unit can't be changed - create a new item for the new unit." (409). Delete: "'<name>' can't be deleted - it has ... Set its status to Inactive instead so it's no longer offered." Find duplicates lists items with the same name and specification.

## 3. Process W2: Receive goods (GRN and Before PO)
**Trigger:** goods arrive. **Actors:** store keeper, inspector, Procurement. **Result:** stock in Free or Quality.
| Step | Actor | Action | System response | Next |
|---|---|---|---|---|
| 1 | Store keeper | Inward > GRN & Quality check: record the GRN against a PO, with batch/heat or serial numbers where the item needs them | Checks batch split equals received quantity; GRN is Draft | 2 |
| 2a | System | Item flagged Quality check on receipt | Quantity goes to Quality stock; inspection lot opened (see [Quality workflows](../quality/workflows.md)) | 3a |
| 2b | Inspector | Item not flagged: record accepted and rejected split per line (needs GRN > Quality inspection decision) | Accepted to Free, rejected to Blocked; GRN Completed when every line is decided | End |
| 3a | Quality | Lot decision | Accepted to Free, rejected to Blocked; split written back to the GRN line | End |
| B1 | Store keeper | Goods came before the PO: Inward > Before PO, pick vendor (or type its name), store, items, rate | Stock posted at once (Free, or Quality + lot); status Waiting for PO | B2 |
| B2 | Procurement | Makes the PO against the receipt | Status PO created | B3 |
| B3 | Store keeper | Records the GRN against that PO | GRN settles the quantity; no second posting; receipt Closed when the PO is received in full | End |
Exceptions: "<item> is batch-tracked and a Before-PO receipt can't capture its heat / batch numbers..." (422). "Received date ... is in the future" (422). "Vendor <name> is <status> in the vendor master..." (409). Cancelling a receipt after the PO exists: ask Procurement to cancel the PO first. A period closed in Finance refuses the date with the fix.

## 4. Process W3: Issue material
**Trigger:** material needed by production, project, maintenance, office, rework, testing, job work, scrap, customer sample, dispatch or service. **Actors:** store keeper. **Result:** stock leaves Free (or moves to With vendor for job work).
| Step | Actor | Action | System response | Next |
|---|---|---|---|---|
| 1 | Store keeper | Outward > Issues > new issue; pick store and issue type | Form shows only the fields that type needs | 2 |
| 2 | Store keeper | Add lines (item, quantity, bin, serials, batch); fill the type's fields | Checks plant access, mandatory fields, future date, bin and serial availability | 3 |
| 3 | System | Dispatch type only | Quality's final-inspection rule and Finance's credit check run | 4 |
| 4 | System | Posts one issue per line (job work: moves to With vendor) | Reservation-aware check on Free stock; batches picked first-in-first-out; service issues are booked on the service request | End |
Exceptions: "Dispatch blocked by Quality - ..." and "Dispatch blocked by Finance - ..." (409). "Issue type '<label>' needs Remarks: ..." for Scrap / Disposal (422). Not enough stock: the message gives on hand, reserved, available, requested and any quantity in Quality or Blocked. Issue types are fixed (Production, Maintenance, Project / Site, General / Office, Rework, Testing, Job Work / Subcontracting, Scrap / Disposal, Customer Sample / Trial, Dispatch to customer, Service / Spares to site); which ones a role may use is its Issue Type visibility list. Issuing PR lines from stock is done from the PR page by the PR's Store Manager (see [Procurement](../p2p/overview.md)).

## 5. Process W4: Return material
| Step | Actor | Action | System response | Next |
|---|---|---|---|---|
| 1 | Store keeper | Inward > Returns > new return; source (Against a Material Issue, or Other), store, lines with condition (Good, Damaged, Rejected) | Issue source forces the issuing store and caps each item at issued minus returned | 2 |
| 2 | System | Works out approver steps from source and conditions | No step needed: Approved and posted at once. Otherwise Pending approval; approvers notified | 3 |
| 3 | Approvers | Approve or reject (reason required on reject) | Every step approved: Approved, posts Good lines to Free and others to Blocked. Any rejection: Rejected | End |
Exceptions: nobody left to approve after removing the creator: return refused with who to set up. Job-work receipt: usable material returning against an outside-vendor issue goes to Quality stock under a job-work inspection lot when the item is inspection-controlled. verify: exact message texts and the Cancelled path in `material_returns.py`.

## 6. Process W5: Transfer stock between stores
| Step | Actor | Action | System response | Next |
|---|---|---|---|---|
| 1 | Raiser | Outward > Transfers > new transfer; from, to, lines with bins/serials | Availability checked now; Pending approval; serials booked | 2 |
| 2 | Approver | Approves (sending store's manager or Transfers > Approve holder) | Approved - to dispatch; note available | 3 |
| 3 | Sender | Dispatch: vehicle, transporter, driver, e-way bill, transfer rate between plants | Stock leaves sender; In transit (on neither store); GST type decided (delivery challan or tax invoice, e-way bill when crossing state) | 4 |
| 4 | Receiver | Receive, picking bins | Stock arrives at the value it left with; Received | End |
Exceptions: "Only X <uom> of '<item>' is available in <store> ..." (409). Cancel after dispatch: "only a transfer that hasn't been dispatched can be cancelled." Shortage or damage on arrival: receive in full, then raise an adjustment at the receiving store. Document: Stock Transfer Note (Word first); it is re-issued at dispatch and at receipt.

## 7. Process W6: Adjustment and physical count
| Step | Actor | Action | System response | Next |
|---|---|---|---|---|
| 1 | Counter | Physical Count > start a count (store, bin, category or chosen items; blind or open) | Book stock snapshot; counted items frozen; PC number | 2 |
| 2 | Counters | Enter counted quantity (0 for not found); add an item found on the shelf; recounts keep the first count | Blind count hides book stock from counters | 3 |
| 3 | Counter | Submit and name an approver | Differences go as one adjustment, Pending approval. No differences: count closes as Posted | 4 |
| 4 | Approver | Approve or reject with reason | Approve posts the stored differences and closes the count; reject returns the count to Counting for recount | End |
Direct adjustment: Adjustments > new adjustment, store and lines with actual quantity, named approver. The existing quantity is read from the live balance under lock; the same item twice is refused. Messages: "You can't approve your own stock adjustment - pick a different approver." (400). "Give a reason for rejecting the adjustment, so the store keeper knows what to recount or fix." Cancelling a count needs a reason and is possible only while Counting.

## 8. Process W7: Reorder and reservations
Reorder: the page lists items whose available stock plus quantity on order is at or below reorder level (or below minimum when no reorder level is set), per plant where plant rows exist; suggested quantity tops up to maximum, else reorder quantity, rounded to minimum order quantity. A role event fires when available stock first falls to the level. Raising a PR from the list is a Procurement step.
Reservations: create (RES number; fails if available stock is short), then Cancel or Fulfil (both release the earmark). Fulfil does not consume stock. Bulk create and import from a file exist.

## 9. Process W8: Reverse a GRN, return to vendor, clear Blocked stock
| Step | Actor | Action | System response | Next |
|---|---|---|---|---|
| R1 | User with GRN > Reverse | Open a GRN, give a reason | Takes accepted stock out at the PO rate; PO opens again; refused after Quality inspection, vendor return, issued serials, or invoice coverage | End |
| V1 | User with Return to vendor | Return goods of a completed GRN | Stock leaves at the PO rate; debit note raised for Finance when the invoice is posted | End |
| C1 | User with Adjustments > Create | Stock > Clear on a Blocked line; choose Scrap, Returned to vendor, or Release | Posts Blocked out (and Free in for Release) | End |
Exceptions: "GRN <no> went through Quality inspection (<lots>), so it can't be reversed. Rejected material is sent back through its NCR; accepted material through Return to Vendor." Clear: "<n> of '<item>' in quarantine is blocked by Quality under <NCR> ..." (409).

## 10. Process W9: Opening stock import
Download the template; fill item_code, warehouse (store code or name), quantity, optional rate, batch_number, reference_number, transaction_date, remarks; upload. All rows are checked first; one error means nothing posts and each error is returned with its row number, so the corrected file is uploaded whole. Needs Adjustments > Create. Posts `manual_in` with entry type opening stock.

## 11. Process W10: Stock on a date and valuation
User with Stock > Stock on a date picks to-date, optional from-date (default 1st of the month), store and item; the report rebuilds quantities from the ledger and values closing stock at the average as on that date. Excel export is a separate grant. Future dates are refused.

## 12. Process W11: Job work
Issue type Job Work / Subcontracting (needs Issues > Job work > Create): vendor, process, expected return date, challan number. Stock moves to With vendor. The challan is a Word document. Receive processed items back (Job Work page): returned stock goes Free, to Quality for a job-work inspection lot, or Blocked; material used up at the vendor is consumed at the average. ITC-04 report lists challans and quantities at vendors. verify: receipt screen steps and the output-items import template.

## 13. Notifications raised
| Event | Who | Channel |
|---|---|---|
| Adjustment submitted | Named approver | Bell and Teams (approval request) |
| Adjustment approved, rejected or returned | Creator and role subscribers | Bell |
| Transfer submitted | Approvers | Bell and Teams |
| Transfer approved, dispatched, received | Raiser, receiving store's manager | Bell |
| Physical count submitted | Approver | Bell and Teams |
| Return awaiting approval | Every approver of every step | Bell and Teams |
| Stock at reorder level, material into Blocked stock | Role subscribers | Bell (and Teams where the role chose it) |
Channel rules are by owner decision of 2026-11-03: approvals and reminders on bell and Teams, results on the bell; per-role choices are in the Role editor's Notifications tab. See [notification events](../../12-reference/notification-events.md).

## Open points
- verify: Return screen messages and the Cancelled return path.
- verify: Job Work receipt screen steps.
- verify: whether Teams is on for transfer events (check [notification events](../../12-reference/notification-events.md)).
- verify: GRN statuses shown in the UI (Draft, Completed, Reversed are the code values).

## Related documents
- [Overview](overview.md) · [Requirements](requirements.md) · [Inputs and outputs](io.md)
- [Quality workflows](../quality/workflows.md) · [Procurement overview](../p2p/overview.md)
- [API reference](../../12-reference/api/store.md)
