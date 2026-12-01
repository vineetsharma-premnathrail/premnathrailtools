---
doc_id: ERP-MOD-P2P-004
title: Procurement - RFQ and quotations (raise, invite vendors, quote, compare, award, send to Accounts, reopen)
category: Module
status: Draft
version: 1.0
owner: Vineet Sharma (Project Lead)
audience: Purchase team, Accounts team, product owner, developers, administrators
last_verified: 2026-11-28
review_cycle: Monthly
source_commit: ff742397 plus uncommitted working-tree changes
sources: backend/app/modules/p2p/routes/rfq.py, backend/app/modules/p2p/routes/rfq_invites.py, backend/app/modules/p2p/routes/rfq_handoff.py, backend/app/modules/p2p/routes/mm_quotations.py, backend/app/modules/p2p/rfq_handoff.py, backend/app/modules/p2p/rfq_mail.py, backend/app/modules/p2p/rfq_notify_people.py, backend/app/modules/p2p/rfq_reopen.py, backend/app/modules/p2p/quotation_compare.py, backend/app/tasks/rfq_reminders.py, frontend/src/app/dashboard/p2p/rfq/
---

# Procurement - RFQ and quotations

This document covers the sourcing part of the Procurement module: how a buyer raises a request for quotation (RFQ) from an approved requisition, invites vendors by email, records the vendors' quotations, compares them, awards lines (including quantity splits), hands the awarded vendors to Accounts and, if needed, takes a vendor back. The vendor master is described in [vendors.md](vendors.md) and the rate lookups in [pricing-and-price-records.md](pricing-and-price-records.md). Generated references: [Procurement API](../../03-reference/api/p2p.md), [Procurement tables](../../03-reference/database/p2p.md), [permissions](../../03-reference/permissions.md), [approval types](../../03-reference/approval-types.md), [notification events](../../03-reference/notification-events.md), [scheduled jobs](../../03-reference/scheduled-jobs.md).

The Store module records goods against the purchase orders that follow from the awards here. See [receipts.md](../store/receipts.md) for the Store side.

## 1. Place in the business flow

The RFQ sits in the Store/Purchase step of the core flow. An RFQ is raised on one approved requisition, for one buyer and for that buyer's lines (`backend/app/modules/p2p/routes/rfq.py:462`). Its quotes are recorded against the requisition lines, and the awarded vendors go to Accounts, which makes the purchase order (`backend/app/modules/p2p/rfq_handoff.py:1`). A requisition can carry several RFQs, one per buyer (`backend/app/modules/p2p/routes/rfq.py:449`).

An RFQ can be raised only while the requisition is at procurement stage. The code defines this as the statuses `approved`, `vendor_quotations`, `technical_evaluation`, `commercial_evaluation`, `vendor_selected`, `po_drafted`, `po_raised`, `po_approved`, `partially_received` and `received` (`backend/app/modules/p2p/po_split.py:38`, `backend/app/modules/p2p/po_split.py:53`).

## 2. Screens

| Screen | Route | Purpose | Main actions | Source |
|---|---|---|---|---|
| Quotation requests (RFQ) | `/dashboard/p2p/rfq` | One table of requisitions that wait for an RFQ ("RFQ pending") and of RFQs already raised. Count chips: RFQ pending, RFQs, Single vendor, Draft, Closed | Start RFQ, search, filter | `frontend/src/app/dashboard/p2p/rfq/page.tsx:102`, `frontend/src/app/dashboard/p2p/rfq/page.tsx:104`, `frontend/src/app/dashboard/p2p/rfq/page.tsx:140` |
| Raise RFQ | `/dashboard/p2p/rfq/new` | Four sections: 1. Purchase Requisition, 2. Vendors to ask for a quotation, 3. Quote & terms, 4. Copy people | Save: creates the RFQ, saves vendors and dates, submits and emails the vendors | `frontend/src/app/dashboard/p2p/rfq/new/page.tsx:251`, `frontend/src/app/dashboard/p2p/rfq/new/page.tsx:264`, `frontend/src/app/dashboard/p2p/rfq/new/page.tsx:311`, `frontend/src/app/dashboard/p2p/rfq/new/page.tsx:367`, `frontend/src/app/dashboard/p2p/rfq/new/page.tsx:391` |
| RFQ detail | `/dashboard/p2p/rfq/[id]` | Summary and terms, Copied for information, Lines on this RFQ, Invited vendors, hand-off panel, Purchase orders of this RFQ | Add lines (draft), Change who is copied, Resend, Remind, Invite more vendors, Send to Accounts, Back to quotes, Ask to reopen, Admin Edit | `frontend/src/app/dashboard/p2p/rfq/[id]/page.tsx:372`, `frontend/src/app/dashboard/p2p/rfq/[id]/page.tsx:388`, `frontend/src/app/dashboard/p2p/rfq/[id]/page.tsx:406`, `frontend/src/app/dashboard/p2p/rfq/[id]/page.tsx:711`, `frontend/src/app/dashboard/p2p/rfq/[id]/page.tsx:620` |
| Line quotes and comparison | `/dashboard/p2p/rfq/[id]/comparison` | Record each vendor's quote per line, see the landed-cost comparison, award by quantity, export to Excel | Record a vendor quote, Edit, Save awards, Export | `frontend/src/app/dashboard/p2p/rfq/[id]/comparison/page.tsx:286`, `frontend/src/app/dashboard/p2p/rfq/[id]/comparison/page.tsx:483`, `frontend/src/app/dashboard/p2p/rfq/[id]/comparison/page.tsx:375` |

The screen texts are taken from the page code. The list page labels a locked RFQ "Closed - vendor chosen" (`frontend/src/app/dashboard/p2p/rfq/page.tsx:30`). The detail page labels the same status "Locked" (`frontend/src/app/dashboard/p2p/rfq/[id]/page.tsx:40`).

UI controls and the permission tick they need:

| Control | Needs | Source |
|---|---|---|
| Start RFQ (list), Raise RFQ form | `p2p:rfq:create` | `frontend/src/app/dashboard/p2p/rfq/page.tsx:37`, `frontend/src/app/dashboard/p2p/rfq/new/page.tsx:39` |
| Record a vendor quote | `p2p:rfq:edit` and `p2p:rfq.vendor_quotes:create`, and a requisition still being bought | `frontend/src/app/dashboard/p2p/rfq/[id]/comparison/page.tsx:146`, `frontend/src/app/dashboard/p2p/rfq/[id]/comparison/page.tsx:147` |
| Award quantity boxes and Save awards | `p2p:rfq:edit` and `p2p:rfq.award:edit` | `frontend/src/app/dashboard/p2p/rfq/[id]/comparison/page.tsx:148` |
| Export (comparison) | `p2p:rfq:export`, `p2p:rfq.comparison:export`, and either `p2p:rfq:edit` or `p2p:rfq.prices:view` | `frontend/src/app/dashboard/p2p/rfq/[id]/comparison/page.tsx:149`, `frontend/src/app/dashboard/p2p/rfq/[id]/comparison/page.tsx:150` |
| Send to Accounts | `p2p:rfq.send_to_accounts:edit`, and the RFQ's buyer or a person who may work all lines; disabled while a reopen request is pending | `frontend/src/app/dashboard/p2p/rfq/[id]/page.tsx:256` |
| Back to quotes | `p2p:rfq.award:edit`, and the buyer or the Purchase head | `frontend/src/app/dashboard/p2p/rfq/[id]/page.tsx:259` |
| Ask to reopen | `p2p:rfq.reopen:create` (buyer or Purchase head) or `p2p:purchase_orders:edit` | `frontend/src/app/dashboard/p2p/rfq/[id]/page.tsx:261` |
| Admin Edit | A user whose role is `admin`, on a locked RFQ | `frontend/src/app/dashboard/p2p/rfq/[id]/page.tsx:327` |
| Open comparison page | `p2p:rfq.comparison:view` and `p2p:rfq.vendor_quotes:view` | `frontend/src/app/dashboard/p2p/rfq/[id]/comparison/page.tsx:68` |

## 3. Workflow and statuses

### RFQ status

The RFQ header status has two values, `draft` and `locked` (`backend/app/modules/p2p/models/rfq.py:18`). The only code that sets `locked` is Submit (`backend/app/modules/p2p/routes/rfq.py:881`). The detail page also holds a label for `cancelled` (`frontend/src/app/dashboard/p2p/rfq/[id]/page.tsx:40`), and the code excludes `cancelled` RFQs from some queries (`backend/app/modules/p2p/routes/rfq.py:303`). No code path in `backend/app/modules/p2p` sets that value (see section 9).

### RFQ stage (Send to Accounts flow)

A new RFQ starts at stage `selection` (`backend/app/modules/p2p/routes/rfq.py:57`, `backend/app/modules/p2p/routes/rfq.py:470`). The stage values and their screen labels are `selection` "Vendor selection", `sent_to_accounts` "With Accounts", `po_uploaded` "PO uploaded", `released` "Sent to store" and `closed` "Closed" (`backend/app/modules/p2p/models/rfq.py:24`, `backend/app/modules/p2p/models/rfq.py:25`). A stage of NULL marks an older RFQ, or the internal RFQ behind a Before-PO receipt (`backend/app/modules/p2p/rfq_handoff.py:377`, `backend/app/modules/p2p/routes/rfq.py:546`).

One function writes the stage: `recompute`. It runs only for RFQs that already have a stage. The stage is the earliest across the awarded vendors. It is `selection` when no vendor was sent to Accounts, or when a vendor with an award has not been sent (`backend/app/modules/p2p/rfq_handoff.py:373`, `backend/app/modules/p2p/rfq_handoff.py:383`). Otherwise it follows the earliest hand-off state: `awaiting_po` gives `sent_to_accounts`; `draft`, `in_approval` and `approved` give `po_uploaded`; `released` and `closed` map to themselves (`backend/app/modules/p2p/rfq_handoff.py:69`, `backend/app/modules/p2p/rfq_handoff.py:387`).

```mermaid
stateDiagram-v2
    [*] --> selection: RFQ created (stage set at create)
    selection --> sent_to_accounts: every awarded vendor sent to Accounts
    sent_to_accounts --> po_uploaded: PO draft, in approval or approved
    po_uploaded --> released: PO sent to store
    released --> selection: reopen approved (nothing booked on the PO)
    released --> closed: PO closed
    sent_to_accounts --> selection: reopen approved or award changed
    po_uploaded --> selection: reopen approved
```

The diagram follows the mapping in `backend/app/modules/p2p/rfq_handoff.py:69` and the rule that an award on a vendor not yet sent returns the RFQ to `selection` (`backend/app/modules/p2p/rfq_handoff.py:383`, `backend/app/modules/p2p/routes/mm_quotations.py:396`). The stage is always computed from the earliest awarded vendor, so it can move to any earlier value when the hand-offs change.

### Hand-off state of one vendor

The state of a hand-off is derived from the vendor's live purchase orders and is never stored (`backend/app/modules/p2p/rfq_handoff.py:302`). The values and labels are:

| State | Label | Source |
|---|---|---|
| `awaiting_po` | Waiting for the PO | `backend/app/modules/p2p/rfq_handoff.py:60` |
| `draft` | PO draft | `backend/app/modules/p2p/rfq_handoff.py:61` |
| `in_approval` | PO in approval | `backend/app/modules/p2p/rfq_handoff.py:62` |
| `approved` | Approved - not yet sent to store | `backend/app/modules/p2p/rfq_handoff.py:63` |
| `released` | Sent to store | `backend/app/modules/p2p/rfq_handoff.py:64` |
| `closed` | Closed | `backend/app/modules/p2p/rfq_handoff.py:65` |
| `withdrawn` | Taken back | `backend/app/modules/p2p/rfq_handoff.py:67` |

When a vendor has several live POs, the earliest state in the order above applies (`backend/app/modules/p2p/rfq_handoff.py:309`). A PO state is `draft` for a draft PO, `in_approval` until its final approval, `closed` when it has a closing date, `approved` when Accounts must still move it to the store, otherwise `released` (`backend/app/modules/p2p/rfq_handoff.py:276`).

### Vendor invite statuses

The email status of an invite is `pending`, `sent` or `failed` (`backend/app/modules/p2p/models/rfq_invite.py:11`). Whether the vendor quoted is not stored. The screen status is derived: `quoted` when a quote exists for the vendor, `not_sent` when the email was not sent, `overdue` when the email was sent and today is after the quote-by date, otherwise `waiting` (`backend/app/modules/p2p/routes/rfq_invites.py:69`).

### Reopen request statuses

A reopen request is created as `pending` (`backend/app/modules/p2p/rfq_reopen.py:184`). A decision sets `approved` (`backend/app/modules/p2p/rfq_reopen.py:319`), `rejected`, `returned`, or `withdrawn` for any other outcome (`backend/app/modules/p2p/rfq_reopen.py:277`). A database index allows one pending request per RFQ (`backend/app/modules/p2p/models/rfq_reopen_request.py:27`).

### Main transitions

| From | To | Who or what triggers it | Source |
|---|---|---|---|
| (none) | RFQ `draft`, stage `selection` | Raise RFQ. A buyer's open draft on the requisition is reused with its lines replaced | `backend/app/modules/p2p/routes/rfq.py:449`, `backend/app/modules/p2p/routes/rfq.py:462` |
| `draft` | `locked` | Submit | `backend/app/modules/p2p/routes/rfq.py:881` |
| `locked` (stage `selection`) | hand-off created per vendor | Send to Accounts | `backend/app/modules/p2p/rfq_handoff.py:524`, `backend/app/modules/p2p/rfq_handoff.py:538` |
| Awards set | Awards cleared, stage `selection` | Back to quotes (before Send to Accounts) | `backend/app/modules/p2p/routes/rfq_handoff.py:134`, `backend/app/modules/p2p/routes/rfq_handoff.py:138` |
| Hand-off live | Hand-off withdrawn, awards cleared, POs cancelled | Reopen request approved | `backend/app/modules/p2p/rfq_reopen.py:303`, `backend/app/modules/p2p/rfq_reopen.py:312` |

## 4. How it works

### 4.1 Raising an RFQ

Raise RFQ calls the create route, then saves the header terms, then the invites, then submits. The page runs the four calls in one Save (`frontend/src/app/dashboard/p2p/rfq/new/page.tsx:227`, `frontend/src/app/dashboard/p2p/rfq/new/page.tsx:229`, `frontend/src/app/dashboard/p2p/rfq/new/page.tsx:234`, `frontend/src/app/dashboard/p2p/rfq/new/page.tsx:240`).

The create route checks, in this order:

| Check | Result | Source |
|---|---|---|
| Requisition exists | 404 "P2P request not found" | `backend/app/modules/p2p/routes/rfq.py:439` |
| Requisition inside the caller's Procurement data scope | 403 from the scope check | `backend/app/modules/p2p/routes/rfq.py:440` |
| `pr_item_ids` given but empty | 422 "Pick at least one requisition line for the RFQ - or leave the lines out to take all your ready lines." | `backend/app/modules/p2p/routes/rfq.py:441` |
| Requisition is at procurement stage (locked row, no wait) | 409 "An RFQ can only be raised on an approved requisition that is still being bought - ..." | `backend/app/modules/p2p/routes/rfq.py:443`, `backend/app/modules/p2p/routes/rfq.py:444` |
| Buyer is the caller, or the caller may work all lines | 403 "Only the Purchase head can raise an RFQ for another buyer. ..." | `backend/app/modules/p2p/routes/rfq.py:416` |
| Named buyer exists and is active | 422 "Buyer #... doesn't exist or is inactive - pick another buyer." | `backend/app/modules/p2p/routes/rfq.py:420` |
| The caller's "Assign to" rule allows that buyer | Error from the assignee rule | `backend/app/modules/p2p/routes/rfq.py:423` |

The requisition row is locked with `FOR UPDATE NOWAIT`. A second buyer working on the same requisition at the same moment gets a 409 asking to try again (`backend/app/modules/p2p/po_split.py:104`).

Each requisition line gets a verdict for this buyer (`backend/app/modules/p2p/routes/rfq.py:309`):

| Verdict | Meaning | HTTP status when the line is named explicitly | Source |
|---|---|---|---|
| `ok` | The line is this buyer's and has quantity left to order | accepted | `backend/app/modules/p2p/routes/rfq.py:337` |
| `claim` | The line has no buyer yet; a buyer or the Purchase head takes it by putting it on the RFQ | accepted; the buyer is written on the line and the requisition history records `line_buyer_claimed` | `backend/app/modules/p2p/routes/rfq.py:328`, `backend/app/modules/p2p/routes/rfq.py:406` |
| `wait` | The line still waits for the store-stock check (`fulfillment_status` `pending`) | 409 | `backend/app/modules/p2p/routes/rfq.py:314` |
| `gone` | The line was issued from store stock (`stock_issued`), or has nothing left to order | 409 | `backend/app/modules/p2p/routes/rfq.py:317`, `backend/app/modules/p2p/routes/rfq.py:320` |
| `busy` | The line is already an active line on another RFQ of the requisition that is not `cancelled` | 409 | `backend/app/modules/p2p/routes/rfq.py:323`, `backend/app/modules/p2p/routes/rfq.py:302` |
| `nobuyer` | No buyer and the caller may not claim | 409 | `backend/app/modules/p2p/routes/rfq.py:332` |
| `other` | The line belongs to another buyer | 403 | `backend/app/modules/p2p/routes/rfq.py:333`, `backend/app/modules/p2p/routes/rfq.py:361` |

A line id that is not on the requisition gives 422 (`backend/app/modules/p2p/routes/rfq.py:358`). When no line list is sent, the RFQ takes the buyer's `ok` lines; when there are none, it takes the unassigned `claim` lines. When nothing qualifies the route answers 409 with the reasons per line (`backend/app/modules/p2p/routes/rfq.py:366`, `backend/app/modules/p2p/routes/rfq.py:384`). The asked quantity of every line is the quantity still open to order at that moment (`backend/app/modules/p2p/routes/rfq.py:397`).

Who may claim a line without a buyer: a person who may work all lines, or a buyer, that is a person who holds the Purchase Desk tab and `p2p:rfq:create` (`backend/app/modules/p2p/po_split.py:76`, `backend/app/modules/p2p/po_split.py:98`).

After create, an audit row `created` is written on the RFQ and `rfq_created` on the requisition (`backend/app/modules/p2p/routes/rfq.py:477`, `backend/app/modules/p2p/routes/rfq.py:480`). The notification rule `rfq_create` ("RFQ Created") is called. Procurement settings define no such rule, so the call is forwarded to the role event `rfq_created` (`backend/app/modules/p2p/routes/rfq.py:482`, `backend/app/core/notify_rules.py:73`, `backend/app/core/notify_rules.py:98`, `backend/app/core/notify_rules.py:102`). When the Purchase head raised the RFQ for another buyer, that buyer gets a bell notice of type `rfq_raised_for_buyer` (`backend/app/modules/p2p/routes/rfq.py:485`).

On the Raise RFQ page the "Quote by" date defaults to today plus the setting `rfq_quote_days` (default 3, range 1 to 60), and the minimum vendor count comes from `rfq_min_vendors` (default 3, range 1 to 10) (`backend/app/modules/p2p/settings.py:36`, `backend/app/modules/p2p/settings.py:39`, `frontend/src/app/dashboard/p2p/rfq/new/page.tsx:113`).

### 4.2 Editing a draft

| Action | Rule | Source |
|---|---|---|
| Replace the lines of a draft | `p2p:rfq:edit`, the RFQ's own buyer or a person who may work all lines. A submitted RFQ answers 409 "RFQ ... is already submitted, so its lines are fixed. ..."; a requisition no longer being bought answers 409 "... - RFQ lines can't be changed now." | `backend/app/modules/p2p/routes/rfq.py:500`, `backend/app/modules/p2p/routes/rfq.py:505`, `backend/app/modules/p2p/routes/rfq.py:506`, `backend/app/modules/p2p/routes/rfq.py:511` |
| Update the header (reason, comments, payment terms, delivery lead time, late delivery clause, technical-evaluation flag, copy list) | `p2p:rfq:edit`. After Submit only an admin may edit, otherwise 409 "This RFQ has been submitted and is locked. Only an admin can edit it." | `backend/app/modules/p2p/schemas/rfq.py:61`, `backend/app/modules/p2p/routes/rfq.py:194` |
| Save invites (vendors, quote-by date, note) | Draft only. After sending, 409 "This RFQ was already sent — use “Invite more vendors” to add someone." The first check is the lock rule: a non-admin on a submitted RFQ gets 409 "This RFQ has been submitted and is locked. Only an admin can edit it.", and only an admin reaches the "already sent" text. A quote-by date in the past gives 400 | `backend/app/modules/p2p/routes/rfq_invites.py:140`, `backend/app/modules/p2p/routes/rfq_invites.py:142` |

Saving invites on a draft deletes the existing invite rows and creates one row per picked vendor (`backend/app/modules/p2p/routes/rfq_invites.py:145`, `backend/app/modules/p2p/routes/rfq_invites.py:148`).

The Add lines sheet on the detail page is available to the RFQ's buyer or a person who may work all lines, with `p2p:rfq:edit` (`frontend/src/app/dashboard/p2p/rfq/[id]/page.tsx:242`).

### 4.3 Vendor invites and vendor access

No vendor sign-in exists in the code (section 9). The RFQ reaches each vendor by email and the vendor replies by email. The email is sent from the buyer's own Microsoft 365 mailbox, so it appears in the buyer's Sent Items, and the footer says "Reply to this email — it reaches our buyer directly." (`backend/app/modules/p2p/rfq_mail.py:114`, `backend/app/modules/p2p/rfq_mail.py:97`). The buyer then records the reply as a line quotation (section 4.6).

A vendor can be invited only when it exists in the vendor master, has status `active` and has a contact email (`backend/app/modules/p2p/routes/rfq_invites.py:52`). The error texts are:

| Case | HTTP | Text begins | Source |
|---|---|---|---|
| Vendor id not in the master | 400 | "Vendor(s) #... are not in the vendor master" | `backend/app/modules/p2p/routes/rfq_invites.py:57` |
| Vendor not `active` | 400 | "... not Active in the vendor master, so they can't be asked to quote." | `backend/app/modules/p2p/routes/rfq_invites.py:60` |
| No contact email | 400 | "No email in the vendor master for ..." | `backend/app/modules/p2p/routes/rfq_invites.py:64` |

The email contains the subject "Request for Quotation <number> — Premnath Engineering Works (quote by <date>)" with "Reminder: " in front for a reminder, the lines of this RFQ with their quantity, the buyer's note, the "Late delivery clause", the vendor's own "Terms & conditions" from the vendor master (used on the RFQ only), and a list of what the vendor must include in the reply (`backend/app/modules/p2p/rfq_mail.py:19`, `backend/app/modules/p2p/rfq_mail.py:52`, `backend/app/modules/p2p/rfq_mail.py:113`, `backend/app/modules/p2p/rfq_mail.py:73`). The reply list asks for the unit rate and discount, GST % and HSN code, delivery time, payment terms, freight and packing, validity, and the quotation as a PDF quoting the RFQ number (`backend/app/modules/p2p/rfq_mail.py:75`).

The send results are kept on each invite row: `email_status`, `sent_at`, `send_error`, `reminder_sent_at` (`backend/app/modules/p2p/routes/rfq_invites.py:100`). A failed send never undoes the submit. Failure reasons the code writes:

| Case | Text begins | Source |
|---|---|---|
| Vendor has no email at send time | "<vendor> has no email in the vendor master — add it under Procurement › Vendors, then use Resend." | `backend/app/modules/p2p/rfq_mail.py:106` |
| Sending user has no email in the portal | "The RFQ is sent from the buyer's own mailbox, but this user has no email in the portal — ..." | `backend/app/modules/p2p/rfq_mail.py:109` |
| Microsoft 365 refuses (403, ErrorAccessDenied or 404) | "Microsoft 365 didn't let the portal send from <mailbox> ..." | `backend/app/modules/p2p/rfq_mail.py:116` |

Invite actions after the RFQ is locked:

| Action | Rule | Errors | Source |
|---|---|---|---|
| Invite more vendors | Locked RFQ only. Vendors already invited are skipped. They are emailed at once | 409 "Pick vendors on the draft RFQ form — this one hasn't been sent yet."; 400 when every picked vendor was already asked | `backend/app/modules/p2p/routes/rfq_invites.py:157`, `backend/app/modules/p2p/routes/rfq_invites.py:162`, `backend/app/modules/p2p/routes/rfq_invites.py:167` |
| Send pending emails | Sends every invite whose `email_status` is not `sent` | 409 when the RFQ is not locked; 400 when all were already emailed | `backend/app/modules/p2p/routes/rfq_invites.py:176`, `backend/app/modules/p2p/routes/rfq_invites.py:183` |
| Resend one vendor | Re-reads the vendor's email from the master and sends again | 409 when not locked; 404 when the invite is not on the RFQ | `backend/app/modules/p2p/routes/rfq_invites.py:189`, `backend/app/modules/p2p/routes/rfq_invites.py:111`, `backend/app/modules/p2p/routes/rfq_invites.py:197` |
| Remind all who have not quoted | Sends a reminder email to invites that are `sent` and have no quote | 400 "Nobody to remind — ..." | `backend/app/modules/p2p/routes/rfq_invites.py:202`, `backend/app/modules/p2p/routes/rfq_invites.py:208` |

Every one of these routes also needs `p2p:rfq:edit` and, except the invite listing, the RFQ's own buyer or a person who may work all lines (`backend/app/modules/p2p/routes/rfq_invites.py:158`, `backend/app/modules/p2p/routes/rfq_invites.py:161`).

Automatic reminders: a scheduled job runs every day at 09:00 in the Asia/Kolkata time zone (`backend/app/main.py:912`, `backend/app/main.py:954`). It does nothing when the setting `rfq_auto_reminder` is off. The default is on (`backend/app/tasks/rfq_reminders.py:53`, `backend/app/modules/p2p/settings.py:41`). It handles only locked RFQs whose requisition is still being bought and which still have an active line with quantity left to order (`backend/app/tasks/rfq_reminders.py:48`). For an RFQ whose quote-by date is tomorrow, it re-sends the email as a reminder to every invited vendor whose email status is `sent`, that has no quote and has had no earlier reminder (`backend/app/tasks/rfq_reminders.py:58`, `backend/app/tasks/rfq_reminders.py:62`). For an RFQ whose quote-by date was yesterday, it tells the RFQ's buyer once how many of the invited vendors quoted. The notification type is `rfq_quotes_due`, bell and Teams (`backend/app/tasks/rfq_reminders.py:72`, `backend/app/tasks/rfq_reminders.py:80`, `backend/app/tasks/rfq_reminders.py:85`, `backend/app/tasks/rfq_reminders.py:89`). The job sends the reminder from the user who started the RFQ (`backend/app/modules/p2p/routes/rfq_invites.py:106`).

### 4.4 Submitting the RFQ

Submit locks the RFQ. It needs `p2p:rfq:edit` (`backend/app/modules/p2p/routes/rfq.py:815`). The first call is the lock check `_assert_editable`: the RFQ's own buyer or a person who may work all lines, and for a non-admin on a submitted RFQ the 409 "This RFQ has been submitted and is locked. Only an admin can edit it." (`backend/app/modules/p2p/routes/rfq.py:820`, `backend/app/modules/p2p/routes/rfq.py:190`, `backend/app/modules/p2p/routes/rfq.py:195`). The checks that follow, in order:

| Check | HTTP | Text begins | Source |
|---|---|---|---|
| RFQ already submitted (only an admin gets here; a non-admin is stopped by the lock text above) | 409 | "RFQ ... is already submitted - record vendor quotes on its Quotations tab." | `backend/app/modules/p2p/routes/rfq.py:821` |
| No active lines | 409 | "RFQ ... has no lines. Add a line from your requisition, or discard the RFQ." | `backend/app/modules/p2p/routes/rfq.py:823` |
| Vendors invited, fewer than the minimum, and no reason written | 400 | "Only N vendor(s) picked — Procurement › Settings asks for at least M. ..." | `backend/app/modules/p2p/routes/rfq.py:830`, `backend/app/modules/p2p/routes/rfq.py:832` |
| Vendors invited, no quote-by date | 400 | "Set the quote-by date — the date vendors must reply by." | `backend/app/modules/p2p/routes/rfq.py:835` |
| Vendors invited, quote-by date in the past | 400 | "The quote-by date is in the past — pick today or a later date." | `backend/app/modules/p2p/routes/rfq.py:837` |
| Late delivery clause empty | 400 | "Late delivery clause is required — ..." | `backend/app/modules/p2p/routes/rfq.py:857` |
| Requisition no longer at procurement stage | 409 | "RFQ ... can't be submitted: ..." | `backend/app/modules/p2p/routes/rfq.py:865` |
| An active line has nothing left to order | 409 | "... has nothing left to order (issued from stock, on a PO or short-closed). Remove it from the RFQ's lines, then submit again." | `backend/app/modules/p2p/routes/rfq.py:872`, `backend/app/modules/p2p/routes/rfq.py:875` |

An RFQ is marked as a single quotation (`is_single_quotation`) when fewer vendors were invited than the minimum (`backend/app/modules/p2p/routes/rfq.py:831`, `backend/app/modules/p2p/routes/rfq.py:880`). The minimum is the setting `rfq_min_vendors`, default 3 (`backend/app/modules/p2p/settings.py:39`).

A second path exists for an RFQ without invites: it needs vendor quotation files with tiers `L1` to `L4`, an `L1` file, payment terms and delivery lead time, and a reason and comments when only `L1` is attached (`backend/app/modules/p2p/routes/rfq.py:839`, `backend/app/modules/p2p/routes/rfq.py:853`, `backend/app/modules/p2p/models/rfq.py:20`). The upload route for these files exists (`backend/app/modules/p2p/routes/rfq.py:645`), but no frontend code calls it (`frontend/src/lib/api.ts:1800`). See section 9.

On success the RFQ becomes `locked` with `locked_by_id` and `locked_at`, an audit row `submitted` is written, the requisition's header field `rfq_number` is set to the comma-joined RFQ numbers of the requisition (cut to 100 characters), and the requisition status is recomputed (`backend/app/modules/p2p/routes/rfq.py:881`, `backend/app/modules/p2p/routes/rfq.py:884`, `backend/app/modules/p2p/routes/rfq.py:887`, `backend/app/modules/p2p/routes/rfq.py:889`, `backend/app/modules/p2p/routes/rfq.py:890`). After the commit, the people on the copy list are told, and then every invited vendor is emailed (`backend/app/modules/p2p/routes/rfq.py:896`, `backend/app/modules/p2p/routes/rfq.py:898`, `backend/app/modules/p2p/routes/rfq.py:900`).

### 4.5 Copy list (notify people)

The buyer can name people to be told that the RFQ went out. They are informed only. They are never asked to approve and never copied on the vendor mail (`backend/app/modules/p2p/rfq_notify_people.py:90`, `backend/app/modules/p2p/rfq_notify_people.py:111`).

| Rule | Source |
|---|---|
| At most 25 people per RFQ; more gives 400 "You picked N people to copy - at most 25 can be named on one RFQ. Remove a few." | `backend/app/modules/p2p/rfq_notify_people.py:29`, `backend/app/modules/p2p/rfq_notify_people.py:47` |
| The RFQ's buyer and its creator are dropped from the list | `backend/app/modules/p2p/rfq_notify_people.py:45` |
| An unknown person, an inactive person, or a person without View on R.F.Q gives 400 | `backend/app/modules/p2p/rfq_notify_people.py:53`, `backend/app/modules/p2p/rfq_notify_people.py:57`, `backend/app/modules/p2p/rfq_notify_people.py:60` |
| The notice goes out once, when the RFQ is submitted. A person added to a submitted RFQ is told at once. The type is `rfq_notify` (bell, email and Teams by default) | `backend/app/modules/p2p/rfq_notify_people.py:30`, `backend/app/modules/p2p/routes/rfq.py:638`, `backend/app/core/events/direct_supply_finance.py:77` |
| A person on the list may open the RFQ read-only, whatever their data scope says, on the GET routes. Prices still follow the Prices switch on R.F.Q. | `backend/app/modules/p2p/routes/rfq.py:82`, `backend/app/modules/p2p/routes/rfq.py:105` |

The list is changed on a draft through the header update, and on a submitted RFQ through `PUT /p2p/rfqs/{id}/notify-people` (`backend/app/modules/p2p/routes/rfq.py:621`).

### 4.6 Recording quotations

A vendor's quote is recorded against the RFQ's lines (a "line quotation"): one quote per vendor, with one price per requisition line. The routes are `GET`, `POST` and `PUT /p2p/rfqs/{id}/line-quotations` (`backend/app/modules/p2p/routes/mm_quotations.py:162`, `backend/app/modules/p2p/routes/mm_quotations.py:170`, `backend/app/modules/p2p/routes/mm_quotations.py:193`).

Who and when (`backend/app/modules/p2p/routes/mm_quotations.py:57`, texts at `backend/app/modules/p2p/routes/mm_quotations.py:63` and `backend/app/modules/p2p/routes/mm_quotations.py:66`): the RFQ's own buyer or the Purchase head, on a locked RFQ, for a requisition still being bought. A draft RFQ answers 409 "RFQ ... is still a draft. Quotes are recorded after the RFQ is submitted - submit it first." A requisition no longer being bought answers 409 "... it is not being bought any more, so quotes can't be changed on RFQ ...".

Fields of a quote (`backend/app/modules/p2p/schemas/mm_purchasing.py:10`, `backend/app/modules/p2p/schemas/mm_purchasing.py:43`):

| Field | Limit | Source |
|---|---|---|
| `vendor_id` | required, from the vendor master | `backend/app/modules/p2p/schemas/mm_purchasing.py:46` |
| `quote_ref`, `valid_until`, `delivery_time`, `payment_terms`, `remarks` | optional | `backend/app/modules/p2p/schemas/mm_purchasing.py:47` |
| `freight_total`, `packing_total` | 0 or more | `backend/app/modules/p2p/schemas/mm_purchasing.py:49` |
| Line `unit_price` | more than 0 | `backend/app/modules/p2p/schemas/mm_purchasing.py:14` |
| Line `quantity` ("Can supply") | more than 0; empty means the quantity the RFQ asks for | `backend/app/modules/p2p/schemas/mm_purchasing.py:13` |
| Line `discount_pct` | 0 or more, below 100 | `backend/app/modules/p2p/schemas/mm_purchasing.py:15` |
| Line `gst_rate` | 0 to 100 | `backend/app/modules/p2p/schemas/mm_purchasing.py:16` |
| Line `delivery_days` | 0 to 3650 | `backend/app/modules/p2p/schemas/mm_purchasing.py:17` |
| Line `make_offered`, `remarks` | optional text | `backend/app/modules/p2p/schemas/mm_purchasing.py:18` |

Checks when a quote is saved (`backend/app/modules/p2p/routes/mm_quotations.py:87`):

| Check | HTTP | Source |
|---|---|---|
| Vendor not in the master | 422 | `backend/app/modules/p2p/routes/mm_quotations.py:89` |
| Vendor not `active` | 409 "... is <status> in the vendor master, so its quote can't be recorded. ..." | `backend/app/modules/p2p/routes/mm_quotations.py:91` |
| The vendor already has a quote on this RFQ | 409 "... already has a quote on ... — edit that one instead of adding another." | `backend/app/modules/p2p/routes/mm_quotations.py:94` |
| No priced line | 422 "Enter a price for at least one requisition line the vendor quoted." | `backend/app/modules/p2p/routes/mm_quotations.py:97` |
| Line is not on the requisition, or not on this RFQ | 422 | `backend/app/modules/p2p/routes/mm_quotations.py:106`, `backend/app/modules/p2p/routes/mm_quotations.py:108` |
| Line has nothing left to buy | 409 | `backend/app/modules/p2p/routes/mm_quotations.py:110` |
| A line is priced twice | 422 | `backend/app/modules/p2p/routes/mm_quotations.py:112` |
| Quoted quantity above what the RFQ asks | 422 "... can't quote N ... — RFQ ... asks for M. Enter that quantity or less ..." | `backend/app/modules/p2p/routes/mm_quotations.py:116`, `backend/app/modules/p2p/routes/mm_quotations.py:118` |

The quote's total (`quoted_price`) is the sum of price after discount times quantity over the quoted lines, plus freight and packing. GST is not included (`backend/app/modules/p2p/routes/mm_quotations.py:158`, `backend/app/modules/p2p/routes/mm_quotations.py:159`).

Changing a recorded quote (`PUT`): it is refused when the vendor is already with Accounts (409 from the hand-off check) and when a line of the quote is on a live PO (409 "... quote is already on a PO — cancel that PO before changing the quote.") (`backend/app/modules/p2p/routes/mm_quotations.py:205`, `backend/app/modules/p2p/routes/mm_quotations.py:208`). The lines are updated in place by requisition line. A line that is no longer quoted is deleted, unless a live PO line uses it (409), and the PO lines of cancelled POs let go of it first (`backend/app/modules/p2p/routes/mm_quotations.py:69`, `backend/app/modules/p2p/routes/mm_quotations.py:131`). An award on a line that stays is capped at the new quantity (`backend/app/modules/p2p/routes/mm_quotations.py:153`).

A new quote fires the event `vendor_quote_received` (Procurement, "Vendor quotation recorded") (`backend/app/modules/p2p/routes/mm_quotations.py:187`, `backend/app/core/events/p2p.py:81`). The requisition history records `line_quotation_added` and `line_quotation_updated` (`backend/app/modules/p2p/routes/mm_quotations.py:183`, `backend/app/modules/p2p/routes/mm_quotations.py:211`).

The vendor's quotation PDFs are attached to a recorded quote through `POST /p2p/rfqs/{id}/line-quotations/{vq_id}/files`. The route needs `p2p:rfq:edit`, `p2p:rfq.vendor_quotes:create`, and the RFQ's buyer. It answers 400 when no file is chosen and 503 when SharePoint is not configured (`backend/app/modules/p2p/routes/rfq_invites.py:230`, `backend/app/modules/p2p/routes/rfq_invites.py:234`, `backend/app/modules/p2p/routes/rfq_invites.py:239`, `backend/app/modules/p2p/routes/rfq_invites.py:241`). The files are stored with tier `Q` (`backend/app/modules/p2p/routes/rfq_invites.py:247`). The quote file route does not check that the RFQ is locked or that the requisition is still being bought.

### 4.7 Comparison

The comparison covers only the active lines of the RFQ that still have something left to buy (`backend/app/modules/p2p/quotation_compare.py:66`). A quote that prices only lines that have left the RFQ is not shown (`backend/app/modules/p2p/quotation_compare.py:72`).

Ranking basis, per line, is the landed unit cost excluding GST:

| Step | Formula | Source |
|---|---|---|
| Net unit | unit price x (1 - discount %) | `backend/app/modules/p2p/quotation_compare.py:31` |
| Charge share | (freight + packing) x line net value / quote net value | `backend/app/modules/p2p/quotation_compare.py:90` |
| Landed unit | net unit + charge share / quantity | `backend/app/modules/p2p/quotation_compare.py:91` |
| GST | shown per cell, not ranked | `backend/app/modules/p2p/quotation_compare.py:93` |

Ranks `L1`, `L2`, ... go to the eligible quotes of a line by ascending landed unit (`backend/app/modules/p2p/quotation_compare.py:116`). The overall `L1` is the lowest landed total among eligible vendors that quoted every line, so a partial quote cannot be the overall L1 (`backend/app/modules/p2p/quotation_compare.py:138`).

A quote is out of the ranking when: the RFQ requires technical evaluation and the quote is `disqualified`; its commercial status is `rejected`; or its validity date has passed ("quote expired on dd-mm-yyyy") (`backend/app/modules/p2p/quotation_compare.py:35`). The routes that set technical and commercial status are retired (section 9), so this applies to older rows only.

Each row also carries the last released purchase order price of the item (`backend/app/modules/p2p/quotation_compare.py:122`). See [pricing-and-price-records.md](pricing-and-price-records.md).

The Excel export has the columns Item code, Item, Qty, Unit, Last PO rate, then per vendor rate, landed unit, GST %, days and rank, then "L1 vendor" and "Awarded to", and a total row. The file is named `<rfq number>_comparison.xlsx` (`backend/app/modules/p2p/routes/mm_quotations.py:238`, `backend/app/modules/p2p/routes/mm_quotations.py:253`, `backend/app/modules/p2p/routes/mm_quotations.py:256`). The export refuses a user who does not see prices on R.F.Q with 403 "The comparison export is a sheet of quoted rates, and your role doesn't show prices on R.F.Q (p2p:rfq.prices:view). ..." (`backend/app/modules/p2p/routes/mm_quotations.py:229`).

### 4.8 Awards, including quantity splits

The award is made per quote line by quantity. The route is `POST /p2p/rfqs/{id}/awards`. It needs `p2p:rfq:edit`, `p2p:rfq.award:edit` and the RFQ's buyer (`backend/app/modules/p2p/routes/mm_quotations.py:266`, `backend/app/modules/p2p/routes/mm_quotations.py:268`, `backend/app/modules/p2p/routes/mm_quotations.py:278`, `backend/app/modules/p2p/routes/mm_quotations.py:280`). It runs under the requisition lock.

The quantity in an award entry has three meanings (`backend/app/modules/p2p/schemas/mm_purchasing.py:84`):

| `quantity` | Meaning | Source |
|---|---|---|
| empty | The whole remaining quantity of the line goes to this vendor, up to what the vendor quoted. The other awards of the line are cleared, down to the quantity already on POs | `backend/app/modules/p2p/routes/mm_quotations.py:336` |
| more than 0 | A split award of that quantity | `backend/app/modules/p2p/routes/mm_quotations.py:347` |
| 0 | The vendor's award is taken back | `backend/app/modules/p2p/routes/mm_quotations.py:320` |

The rules and their errors:

| Rule | HTTP | Source |
|---|---|---|
| The RFQ must be `locked` | 409 "RFQ ... is still a draft - submit it and record the quotes before awarding." | `backend/app/modules/p2p/routes/mm_quotations.py:283` |
| The requisition must be at procurement stage | 409 | `backend/app/modules/p2p/routes/mm_quotations.py:285` |
| The line must be on the RFQ | 422 | `backend/app/modules/p2p/routes/mm_quotations.py:304` |
| The quote line must belong to that requisition line | 422 | `backend/app/modules/p2p/routes/mm_quotations.py:317` |
| The line must have quantity left to order | 409 | `backend/app/modules/p2p/routes/mm_quotations.py:329` |
| The vendor's quote must be eligible (not expired, not disqualified or rejected) | 409 "... quote can't be awarded: ..." | `backend/app/modules/p2p/routes/mm_quotations.py:332` |
| An award may not exceed what the vendor quoted | 409 | `backend/app/modules/p2p/routes/mm_quotations.py:348` |
| An award may not go below the quantity already on live POs, and a withdrawal is refused while quantity is on a PO | 409 "Cancel or amend that PO first." | `backend/app/modules/p2p/routes/mm_quotations.py:321`, `backend/app/modules/p2p/routes/mm_quotations.py:352` |
| A vendor that is not the line's L1 needs a written reason of at least 5 characters | 422 "... is L2, not L1 (...) — write why it gets this line ..." | `backend/app/modules/p2p/routes/mm_quotations.py:356`, `backend/app/modules/p2p/routes/mm_quotations.py:358` |
| The awards of a line add up to at most what is still to order plus what its awards already put on POs | 409 "... awarded N is more than the M still to buy. Reduce an award by ..." | `backend/app/modules/p2p/routes/mm_quotations.py:313`, `backend/app/modules/p2p/routes/mm_quotations.py:368` |
| A vendor already with Accounts keeps its awards | 409 from the hand-off check | `backend/app/modules/p2p/routes/mm_quotations.py:373` |

The code first checks every line, then writes all changes. Each written award stores `awarded_qty`, `is_awarded`, the reason, `awarded_by_id` and `awarded_at` (`backend/app/modules/p2p/routes/mm_quotations.py:378`, `backend/app/modules/p2p/routes/mm_quotations.py:384`). The requisition history records `lines_awarded` and `award_cleared` (`backend/app/modules/p2p/routes/mm_quotations.py:393`, `backend/app/modules/p2p/routes/mm_quotations.py:395`). After the write, the stage is recomputed, so an award to a vendor not yet sent to Accounts puts the RFQ back at Vendor selection (`backend/app/modules/p2p/routes/mm_quotations.py:396`).

On the comparison page, a line with no saved award shows its whole open quantity on `L1` as an unsaved starting point. The buyer edits or splits it and presses Save awards (`frontend/src/app/dashboard/p2p/rfq/[id]/comparison/page.tsx:90`). The page blocks Save awards while nothing changed and sends a quantity of 0 for a vendor whose award is removed (`frontend/src/app/dashboard/p2p/rfq/[id]/comparison/page.tsx:177`, `frontend/src/app/dashboard/p2p/rfq/[id]/comparison/page.tsx:186`).

### 4.9 Send to Accounts

Send to Accounts hands each awarded vendor to Accounts, which makes the PO in Tally and uploads it. The preview route lists the Accounts users and, for each awarded vendor, its awarded lines, its vendor-master files, whether it is a new vendor and the papers a new vendor needs (`backend/app/modules/p2p/rfq_handoff.py:408`). A "new vendor" is one whose POs never went beyond draft or cancelled (`backend/app/modules/p2p/rfq_handoff.py:153`). A new vendor needs a `gst_certificate` (unless its registration type is `unregistered` or `overseas`) and one bank proof, `cancelled_cheque` or `bank_proof` (`backend/app/modules/p2p/rfq_handoff.py:74`, `backend/app/modules/p2p/rfq_handoff.py:199`). The papers are optional at the time of sending (`backend/app/modules/p2p/rfq_handoff.py:520`).

The send route needs `p2p:rfq:edit`, `p2p:rfq.send_to_accounts:edit` and the RFQ's buyer (`backend/app/modules/p2p/routes/rfq_handoff.py:49`, `backend/app/modules/p2p/routes/rfq_handoff.py:53`, `backend/app/modules/p2p/routes/rfq_handoff.py:55`). It validates every requested vendor and then creates all hand-offs, or none:

| Check | HTTP | Source |
|---|---|---|
| RFQ is still a draft | 409 | `backend/app/modules/p2p/rfq_handoff.py:450` |
| RFQ has no stage (an older RFQ): "so its PO is made the earlier way: finish it from the RFQ - upload the Tally PO there." | 409 | `backend/app/modules/p2p/rfq_handoff.py:454` |
| Requisition no longer being bought | 409 | `backend/app/modules/p2p/rfq_handoff.py:458` |
| No vendor picked | 422 | `backend/app/modules/p2p/rfq_handoff.py:461` |
| A reopen request is pending on the RFQ | 409 | `backend/app/modules/p2p/rfq_handoff.py:464` |
| Nobody is set up as an Accounts user | 409 "Nobody is set up to receive the PO work in Accounts. ..." | `backend/app/modules/p2p/rfq_handoff.py:467`, `backend/app/modules/p2p/rfq_handoff.py:99` |
| Quote id not on the RFQ, or a vendor listed twice | 422 | `backend/app/modules/p2p/rfq_handoff.py:473`, `backend/app/modules/p2p/rfq_handoff.py:477` |
| Nothing awarded to the vendor, or everything awarded is already on a PO | 409 | `backend/app/modules/p2p/rfq_handoff.py:481`, `backend/app/modules/p2p/rfq_handoff.py:485` |
| The vendor is already with Accounts | 409 "... is already with Accounts (sent dd-mm-yyyy by ...), so you can't send it again. Use 'Ask to reopen' ..." | `backend/app/modules/p2p/rfq_handoff.py:488`, `backend/app/modules/p2p/rfq_handoff.py:219` |
| The quote is not linked to a vendor in the master | 409 | `backend/app/modules/p2p/rfq_handoff.py:491` |
| The vendor is missing or not `active` | 409 (same rule as a PO) | `backend/app/modules/p2p/rfq_handoff.py:495`, `backend/app/modules/p2p/routes/rfq.py:726` |
| A shared file is not a file of that vendor | 422 | `backend/app/modules/p2p/rfq_handoff.py:500` |
| A new vendor registered for GST has no valid GSTIN on the master | 422 | `backend/app/modules/p2p/rfq_handoff.py:507` |

The Accounts users are the active users picked in Procurement Settings under "Accounts users (make the PO)" who also hold `p2p:purchase_orders:create` (`backend/app/modules/p2p/rfq_handoff.py:84`, `backend/app/modules/p2p/settings.py:49`). The list is empty by default (`backend/app/modules/p2p/settings.py:49`).

On success the code writes a hand-off row per vendor with a snapshot of the shared vendor files, an audit row `sent_to_accounts`, and recomputes the stage (`backend/app/modules/p2p/rfq_handoff.py:524`, `backend/app/modules/p2p/rfq_handoff.py:529`, `backend/app/modules/p2p/rfq_handoff.py:535`, `backend/app/modules/p2p/rfq_handoff.py:538`). After the commit, every Accounts user gets a bell and Teams notice of type `p2p_po_desk_new`, then an email from the buyer's mailbox (`backend/app/modules/p2p/rfq_handoff.py:543`, `backend/app/modules/p2p/routes/rfq_handoff.py:62`, `backend/app/modules/p2p/routes/rfq_handoff.py:70`).

The Accounts email has the subject "RFQ <number>: make the PO for <vendor> (<requisition>)". It lists the remaining awarded lines with quantity, rate and GST, the terms, the vendor files and a link to Purchase Orders (`backend/app/modules/p2p/rfq_handoff.py:563`, `backend/app/modules/p2p/rfq_handoff.py:613`). Rules for the mail:

| Rule | Source |
|---|---|
| Files named `cancelled_cheque`, `bank_proof` and `pan` are never attached | `backend/app/modules/p2p/rfq_handoff.py:78`, `backend/app/modules/p2p/rfq_handoff.py:621` |
| Other files are attached only while all of them together stay within 3 MB; otherwise the mail carries names only | `backend/app/modules/p2p/rfq_handoff.py:56`, `backend/app/modules/p2p/rfq_handoff.py:625` |
| The rate column is blank for a recipient who does not see prices on Purchase Orders | `backend/app/modules/p2p/rfq_handoff.py:677` |
| The mail status on the hand-off is `sent`, `links_only`, `partial` or `failed`. A mail failure never undoes the send. Resend mail is available | `backend/app/modules/p2p/rfq_handoff.py:691`, `backend/app/modules/p2p/rfq_handoff.py:696`, `backend/app/modules/p2p/routes/rfq_handoff.py:80` |

A person who chose a vendor (the RFQ's buyer, the sender, or whoever awarded its lines) may not upload that vendor's PO themselves: the PO draft routes answer 403 "You chose this vendor as the RFQ's buyer, so another Accounts user must upload its PO (separation of duties)." (`backend/app/modules/p2p/rfq_handoff.py:162`, `backend/app/modules/p2p/rfq_handoff.py:175`, `backend/app/modules/p2p/routes/rfq.py:157`). The PO steps themselves are described in the purchase order documents of this module set.

The split proposal route `GET /p2p/rfqs/{id}/split-proposal` lists one proposed PO per vendor from the awarded quantities that are not yet on a PO, and the RFQ's lines with no award. It needs `p2p:purchase_orders:view` (`backend/app/modules/p2p/routes/mm_quotations.py:401`, `backend/app/modules/p2p/routes/mm_quotations.py:402`).

### 4.10 Back to quotes

Before a vendor is sent to Accounts, the buyer can clear its awards without any approval. The route needs `p2p:rfq:edit`, `p2p:rfq.award:edit` and the buyer (`backend/app/modules/p2p/routes/rfq_handoff.py:98`, `backend/app/modules/p2p/routes/rfq_handoff.py:102`, `backend/app/modules/p2p/routes/rfq_handoff.py:104`).

| Check | HTTP | Source |
|---|---|---|
| A reason of at least 5 characters | 422 | `backend/app/modules/p2p/routes/rfq_handoff.py:106` |
| Quote ids not on the RFQ | 422 | `backend/app/modules/p2p/routes/rfq_handoff.py:114` |
| Nothing is awarded | 409 | `backend/app/modules/p2p/routes/rfq_handoff.py:120` |
| A vendor is already with Accounts: "use 'Ask to reopen' (needs Accounts' and the buyer's approval)" | 409 | `backend/app/modules/p2p/routes/rfq_handoff.py:124` |
| Part of the award is already on a PO | 409 | `backend/app/modules/p2p/routes/rfq_handoff.py:129` |

The awards are cleared, the audit row `awards_cleared` is written on the RFQ and the requisition, and the stage is recomputed. When another user did it, the buyer gets a bell notice of type `p2p_rfq_awards_cleared` (`backend/app/modules/p2p/routes/rfq_handoff.py:135`, `backend/app/modules/p2p/routes/rfq_handoff.py:136`, `backend/app/modules/p2p/routes/rfq_handoff.py:139`, `backend/app/modules/p2p/rfq_reopen.py:256`).

### 4.11 Ask to reopen (take a vendor back from Accounts)

After a vendor is with Accounts, its awards cannot change. A reopen request, decided on the approval engine, takes the vendor back.

Who may ask (`backend/app/modules/p2p/rfq_reopen.py:114`): the RFQ's buyer or a person who may work all lines, with `p2p:rfq.reopen:create`; or Accounts, meaning a person with `p2p:purchase_orders:edit`. Everyone else gets 403 "Only the RFQ's buyer (with 'Ask to reopen after Send to Accounts' on R.F.Q), the Purchase head, or Accounts (Edit on Procurement > Purchase Orders) can ask to take a vendor back from Accounts. ..." (`backend/app/modules/p2p/rfq_reopen.py:128`). The route itself needs `p2p:rfq:view` (`backend/app/modules/p2p/routes/rfq_handoff.py:158`).

Checks at the request (`backend/app/modules/p2p/rfq_reopen.py:123`):

| Check | HTTP | Source |
|---|---|---|
| Reason of at least 10 characters (`MIN_REASON`) | 422 | `backend/app/modules/p2p/rfq_reopen.py:43`, `backend/app/modules/p2p/rfq_reopen.py:133` |
| At least one vendor picked | 422 | `backend/app/modules/p2p/rfq_reopen.py:137` |
| Another request is already pending | 409 | `backend/app/modules/p2p/rfq_reopen.py:139` |
| A picked quote is not on the RFQ | 422 | `backend/app/modules/p2p/rfq_reopen.py:147` |
| A picked vendor is not with Accounts | 409 "... is not with Accounts on RFQ ... Before a vendor is sent, use 'Back to quotes' ..." | `backend/app/modules/p2p/rfq_reopen.py:150` |
| Goods received, vendor bill, service entry, payment, bank guarantee, Before-PO receipt, landed-cost voucher or an amendment waiting for approval is booked on a PO of the vendor | 409 "... can't be taken back. Ask Accounts to close the PO with a short-close (Procurement > Purchase Orders) instead." | `backend/app/modules/p2p/rfq_reopen.py:49`, `backend/app/modules/p2p/rfq_reopen.py:87` |
| No Accounts user is set up | 409 | `backend/app/modules/p2p/rfq_reopen.py:158` |
| The RFQ's buyer is missing or inactive | 409 | `backend/app/modules/p2p/rfq_reopen.py:162` |
| The workflow `p2p.rfq_reopen` is switched off | 409 "The approval 'RFQ reopen after Send to Accounts' is switched off ... Ask an admin to switch it on in Organization > Approval Workflows." | `backend/app/modules/p2p/rfq_reopen.py:166` |
| The only Accounts user is the RFQ's buyer, or the asker is both the buyer and an Accounts user | 409 | `backend/app/modules/p2p/rfq_reopen.py:175`, `backend/app/modules/p2p/rfq_reopen.py:179` |
| The approval engine finds nobody to approve | 409 | `backend/app/modules/p2p/rfq_reopen.py:196` |

When the request is approved, under the requisition lock the code (`backend/app/modules/p2p/rfq_reopen.py:291`):

1. re-runs the blockers (a GRN or bill may have been booked since the request);
2. sets each live PO of the vendor to `cancelled` and cancels its approval request;
3. returns a Before-PO receipt behind such a PO to waiting for a PO;
4. clears the vendor's awards, and sets `withdrawn_at` and `withdrawn_reason` on the hand-off;
5. recomputes the RFQ stage and the requisition status;
6. notifies the asker, the buyer, the requisition's requester and the Accounts users (type `p2p_rfq_reopen_decided`); the Partners get a bell notice (type `p2p_po_cancelled_after_approval`) when a fully approved PO was cancelled. When a PO has a Tally number the notice tells the reader to cancel it in Tally too.

(`backend/app/modules/p2p/rfq_reopen.py:297`, `backend/app/modules/p2p/rfq_reopen.py:303`, `backend/app/modules/p2p/rfq_reopen.py:306`, `backend/app/modules/p2p/rfq_reopen.py:312`, `backend/app/modules/p2p/rfq_reopen.py:323`, `backend/app/modules/p2p/rfq_reopen.py:329`, `backend/app/modules/p2p/rfq_reopen.py:334`, `backend/app/modules/p2p/rfq_reopen.py:327`.) A rejection, return or withdrawal leaves the vendor with Accounts and clears the link between the request and the hand-offs (`backend/app/modules/p2p/rfq_reopen.py:276`, `backend/app/modules/p2p/rfq_reopen.py:281`).

Only the person who asked can withdraw a pending request (403 otherwise) (`backend/app/modules/p2p/rfq_reopen.py:213`). While a request is pending, the detail page tells the reader that Accounts cannot upload, move or close the PO of that vendor (`frontend/src/app/dashboard/p2p/rfq/[id]/page.tsx:348`).

### 4.12 Other RFQ routes

| Route | Permission and behaviour | Source |
|---|---|---|
| `PATCH /p2p/rfqs/{id}/attachments/{attachment_id}` | `p2p:rfq:edit` and `p2p:rfq.vendor_quotes:edit`, and the lock rule (draft, or admin). Changes the vendor name, contact or vendor of a legacy quotation file. A vendor taken from the master must be `active` (400), and its name then comes from the master. The contact (phone, else email) also comes from the master, unless the request sends a contact. 404 "Attachment not found" | `backend/app/modules/p2p/routes/rfq.py:700`, `backend/app/modules/p2p/routes/rfq.py:708`, `backend/app/modules/p2p/routes/rfq.py:709`, `backend/app/modules/p2p/routes/rfq.py:710`, `backend/app/modules/p2p/routes/rfq.py:716`, `backend/app/modules/p2p/routes/rfq.py:717`, `backend/app/modules/p2p/routes/rfq.py:718`, `backend/app/modules/p2p/routes/rfq.py:713` |
| `GET /p2p/rfqs/{id}/attachments/{attachment_id}/preview` | `p2p:rfq:view` and `p2p:rfq.vendor_quotes:view`; the RFQ must be readable by the user (people copied and Accounts PO makers included). Returns a short-lived viewer link (`getUrl`). 404 "This file is no longer on the R.F.Q — refresh the page to see its current files."; 503 when SharePoint is not configured | `backend/app/modules/p2p/routes/rfq.py:766`, `backend/app/modules/p2p/routes/rfq.py:774`, `backend/app/modules/p2p/routes/rfq.py:776`, `backend/app/modules/p2p/routes/rfq.py:780`, `backend/app/modules/p2p/routes/rfq.py:789` |
| `GET /p2p/rfqs/{id}/attachments/{attachment_id}/content` | Same checks. Returns the file bytes; the content type and file name come from the stored file name, not from the uploader | `backend/app/modules/p2p/routes/rfq.py:792`, `backend/app/modules/p2p/routes/rfq.py:804`, `backend/app/modules/p2p/routes/rfq.py:806` |
| `GET /p2p/rfqs/{id}/vendor-quotations` | `p2p:rfq:view` and `p2p:rfq.vendor_quotes:view`. Read-only list of the quotations on the RFQ (older rows and line quotations); prices masked by the R.F.Q switch | `backend/app/modules/p2p/routes/rfq.py:930`, `backend/app/modules/p2p/routes/rfq.py:938`, `backend/app/modules/p2p/routes/rfq.py:941` |
| `GET /p2p/rfqs/{id}/line-quotations/{vq_id}/files` | `p2p:rfq:view` and `p2p:rfq.vendor_quotes:view`; RFQ readable by the user. Lists the files attached to that quote. 404 "That quotation isn't on this RFQ — refresh the page." | `backend/app/modules/p2p/routes/rfq_invites.py:221`, `backend/app/modules/p2p/routes/rfq_invites.py:223`, `backend/app/modules/p2p/routes/rfq_invites.py:217` |
| `GET /p2p/rfqs/{id}/reopen-requests` | `p2p:rfq:view`; RFQ readable by the user (without the copied-person route). Lists the reopen requests of the RFQ, newest first | `backend/app/modules/p2p/routes/rfq_handoff.py:148`, `backend/app/modules/p2p/routes/rfq_handoff.py:150`, `backend/app/modules/p2p/routes/rfq_handoff.py:152` |

### 4.13 Admin edit of a locked RFQ

An admin can correct the commercial terms of a locked RFQ. The route is the header update. The audit action is `admin_edited` after Submit and `updated` on a draft (`backend/app/modules/p2p/routes/rfq.py:612`, `backend/app/modules/p2p/routes/rfq.py:613`). The edit sheet is titled "Admin Edit — <number>" (`frontend/src/app/dashboard/p2p/rfq/[id]/page.tsx:645`).

## 5. Who can do what

Permission ids have the form `module:tab:action` for tabs and `module:tab.feature:action` for features (`backend/app/core/permissions.py:90`, `backend/app/core/permissions.py:118`). The tab `rfq` is labelled "R.F.Q" and has the actions view, create, edit, delete and export (`backend/app/core/permission_registry.py:102`). A feature action that a role never customised is inherited from a tab action: `vendor_quotes` view from view, create and edit from edit, delete from delete; `comparison` view from view, export from export; `award`, `send_to_accounts` view from view and edit from edit; `reopen` view from view and create from edit; `prices` view from view (`backend/app/core/features/p2p.py:59`, `backend/app/core/features/p2p.py:62`, `backend/app/core/features/p2p.py:64`, `backend/app/core/features/p2p.py:66`, `backend/app/core/features/p2p.py:68`, `backend/app/core/features/p2p.py:71`).

| Action | Permission | Record rule and data scope | Source |
|---|---|---|---|
| List RFQs | `p2p:rfq:view` | Procurement data scope: own = who started it, assigned = the RFQ's buyer. Another buyer's RFQ appears only as number, status, buyer and lines; quotes, files, vendors and terms are emptied, unless the reader may see all lines or approves the requisition | `backend/app/modules/p2p/routes/rfq.py:537`, `backend/app/modules/p2p/access.py:81`, `backend/app/modules/p2p/routes/rfq.py:558` |
| Open an RFQ | `p2p:rfq:view` | Data scope; or on GET routes a person copied on a submitted RFQ, or an Accounts PO maker once a vendor was sent to Accounts. Then `ensure_rfq_readable`: own buyer, a person who may see all lines, a requisition approver, an Accounts PO maker or a copied person; otherwise 403 "This RFQ belongs to ... — only ... or the Purchase head can open its quotes." | `backend/app/modules/p2p/routes/rfq.py:93`, `backend/app/modules/p2p/routes/rfq.py:167` |
| Raise an RFQ | `p2p:rfq:create` | Requisition in the data scope; own lines, or any buyer's with the Purchase head right | `backend/app/modules/p2p/routes/rfq.py:432`, `backend/app/modules/p2p/routes/rfq.py:440` |
| Change lines, header, copy list | `p2p:rfq:edit` | The RFQ's own buyer, or a person who may work all lines (admin, or `p2p:purchase_requisitions.all_lines:edit`) | `backend/app/modules/p2p/routes/rfq.py:132`, `backend/app/modules/p2p/po_split.py:65` |
| Submit | `p2p:rfq:edit` | Own buyer or head | `backend/app/modules/p2p/routes/rfq.py:815` |
| Invites (save, add, send, resend, remind) | `p2p:rfq:edit` | Own buyer or head | `backend/app/modules/p2p/routes/rfq_invites.py:136`, `backend/app/modules/p2p/routes/rfq_invites.py:158` |
| See invites | `p2p:rfq:view` | As "Open an RFQ" | `backend/app/modules/p2p/routes/rfq_invites.py:129` |
| See quotes | `p2p:rfq:view` and `p2p:rfq.vendor_quotes:view` | As "Open an RFQ" | `backend/app/modules/p2p/routes/mm_quotations.py:163` |
| Record or change a quote, attach quote files | `p2p:rfq:edit` and `p2p:rfq.vendor_quotes:create` (record, files) or `:edit` (change) | Own buyer or head | `backend/app/modules/p2p/routes/mm_quotations.py:172`, `backend/app/modules/p2p/routes/mm_quotations.py:196` |
| See the comparison | `p2p:rfq:view` and `p2p:rfq.comparison:view` | As "Open an RFQ" | `backend/app/modules/p2p/routes/mm_quotations.py:219` |
| Export the comparison | `p2p:rfq:export`, `p2p:rfq.comparison:export`, prices visible on R.F.Q | As "Open an RFQ" without the copied-person route | `backend/app/modules/p2p/routes/mm_quotations.py:227`, `backend/app/modules/p2p/routes/mm_quotations.py:236` |
| Award, split award, Back to quotes | `p2p:rfq:edit` and `p2p:rfq.award:edit` | Own buyer or head | `backend/app/modules/p2p/routes/mm_quotations.py:268`, `backend/app/modules/p2p/routes/rfq_handoff.py:98` |
| Preview Send to Accounts | `p2p:rfq:view` and `p2p:rfq.send_to_accounts:view` | RFQ readable by the user | `backend/app/modules/p2p/routes/rfq_handoff.py:40` |
| Send to Accounts, Resend mail | `p2p:rfq:edit` and `p2p:rfq.send_to_accounts:edit` | Own buyer or head | `backend/app/modules/p2p/routes/rfq_handoff.py:49`, `backend/app/modules/p2p/routes/rfq_handoff.py:81` |
| Ask to reopen | `p2p:rfq:view`, then `p2p:rfq.reopen:create` as buyer or head, or `p2p:purchase_orders:edit` as Accounts | See 4.11 | `backend/app/modules/p2p/rfq_reopen.py:114` |
| Withdraw a reopen request | `p2p:rfq:view` | Only the person who asked | `backend/app/modules/p2p/rfq_reopen.py:213` |
| Delete a vendor quotation file (older RFQs) | `p2p:rfq:view`, `p2p:rfq.vendor_quotes:delete`, then the company delete rule: `p2p:rfq:delete` and a file you uploaded yourself (admins any) | RFQ draft, or admin | `backend/app/modules/p2p/routes/rfq.py:751`, `backend/app/modules/p2p/routes/rfq.py:753`, `backend/app/modules/p2p/routes/rfq.py:760` |

Buyer-related terms (`backend/app/modules/p2p/po_split.py`): a person who may work all lines (the Purchase head) is an admin or holds `p2p:purchase_requisitions.all_lines:edit` (`backend/app/modules/p2p/po_split.py:65`). A person who may see all lines is the head, a buyer (Purchase Desk tab plus `p2p:rfq:create`) or holds `p2p:purchase_requisitions.all_lines:view` (`backend/app/modules/p2p/po_split.py:86`).

The error text of the record rule for an RFQ that belongs to another buyer is "This RFQ belongs to <name>. Only <name> or the Purchase head can <action> it - ask <name>, or ask the Purchase head to move the lines to you." (`backend/app/modules/p2p/routes/rfq.py:142`).

## 6. Approvals

| Document | Approval type | Approver | Source |
|---|---|---|---|
| Reopen request (take a vendor back from Accounts) | `p2p.rfq_reopen`, labelled "RFQ reopen after Send to Accounts" | Default stages in the approval type: "Accounts" (the Accounts users), then "RFQ buyer" (`backend/app/modules/p2p/rfq_reopen.py:361`). The stored default workflow names its first stage "Accounts users (make the PO)" (`backend/app/modules/p2p/default_access.py:271`, `backend/app/modules/p2p/default_access.py:272`). The person who asks is one of the two parties, so that stage is skipped. A stage with no approver is skipped. Self-approval is not allowed. A comment is required on approval | `backend/app/modules/p2p/rfq_reopen.py:346`, `backend/app/modules/p2p/rfq_reopen.py:360`, `backend/app/modules/p2p/rfq_reopen.py:364` |

The RFQ itself, its quotes and its awards have no approval step in the code. The purchase order that follows is approved in the purchase order process. See the [approval types reference](../../03-reference/approval-types.md). The reopen workflow can be switched off in Organization; the code refuses requests while it is off (`backend/app/modules/p2p/rfq_reopen.py:167`). Which setting the live system has is not known from the code.

## 7. Numbering and generated documents

| Item | Format | Source |
|---|---|---|
| RFQ number | `RFQ-<year>-<4 digits>`, for example the pattern `RFQ-2026-0001`. The sequence restarts every calendar year. A database lock per prefix prevents two requests getting the same number | `backend/app/modules/p2p/service.py:62`, `backend/app/modules/p2p/service.py:14` |
| Requisition header summary | The RFQ numbers of the requisition, comma separated, at most 100 characters | `backend/app/modules/p2p/routes/rfq.py:889` |
| RFQ email to a vendor | HTML email, subject "Request for Quotation <number> — Premnath Engineering Works (quote by <date>)" | `backend/app/modules/p2p/rfq_mail.py:52` |
| Mail to Accounts | HTML email, subject "RFQ <number>: make the PO for <vendor> (<requisition>)" | `backend/app/modules/p2p/rfq_handoff.py:613` |
| Comparison export | Excel file `<rfq number>_comparison.xlsx` | `backend/app/modules/p2p/routes/mm_quotations.py:256` |

The code generates no RFQ PDF or Word document.

## 8. Rules and limits

| Rule | Source |
|---|---|
| One RFQ belongs to one requisition, one buyer and an explicit set of requisition lines | `backend/app/modules/p2p/models/rfq.py:46`, `backend/app/modules/p2p/routes/rfq.py:462` |
| A line can be an active line of only one non-cancelled RFQ of the requisition at a time | `backend/app/modules/p2p/routes/rfq.py:300` |
| A buyer's open draft on a requisition is reused, so a retried call never leaves a second draft | `backend/app/modules/p2p/routes/rfq.py:449` |
| After Submit, the lines of an RFQ are fixed; only the Purchase head moves a line to another buyer | `backend/app/modules/p2p/routes/rfq.py:506` |
| Requisition changes (RFQ, quote, award, send, upload) run under a row lock without waiting; a concurrent change gives 409 asking to retry | `backend/app/modules/p2p/po_split.py:104` |
| The RFQ list returns 200 rows by default and at most 1000 (`limit` 1 to 1000), and omits Before-PO RFQs unless a requisition is named | `backend/app/modules/p2p/routes/rfq.py:535`, `backend/app/modules/p2p/routes/rfq.py:546` |
| The Late delivery clause is mandatory at Submit | `backend/app/modules/p2p/routes/rfq.py:857` |
| Only vendors with status `active` can be invited, quoted, or sent to Accounts | `backend/app/modules/p2p/routes/rfq_invites.py:58`, `backend/app/modules/p2p/routes/mm_quotations.py:91`, `backend/app/modules/p2p/rfq_handoff.py:495` |
| Prices are blanked in responses for a user without the R.F.Q Prices switch, unless the user holds Edit on R.F.Q | `backend/app/modules/p2p/pricing.py:37`, `backend/app/modules/p2p/pricing.py:41`, `backend/app/modules/p2p/pricing.py:100` |
| Attachment upload needs SharePoint: 503 "SharePoint site is not configured" | `backend/app/modules/p2p/routes/rfq.py:666` |
| Deleting a vendor-quotation file (older RFQs) follows the company delete rule | `backend/app/modules/p2p/routes/rfq.py:760` |

## 9. Not built or switched off

| Item | What the code shows | Source |
|---|---|---|
| Header-level quote steps, technical evaluation, commercial evaluation, select vendor quotation | Retired. The routes answer HTTP 410 "This step was replaced by line quotations and the quotation comparison (award per line). Record quotes on the RFQ's Quotations tab." Old rows keep their data | `backend/app/modules/p2p/routes/rfq.py:915`, `backend/app/modules/p2p/routes/rfq.py:925`, `backend/app/modules/p2p/routes/rfq.py:949`, `backend/app/modules/p2p/routes/rfq.py:969` |
| Technical status `disqualified` and commercial status `rejected` | Still used in the ranking, but the routes that set them answer 410, so only older rows can hold them | `backend/app/modules/p2p/quotation_compare.py:37`, `backend/app/modules/p2p/quotation_compare.py:39` |
| Legacy L1-L4 quotation files | The upload route exists; the frontend has an API method but no caller. The detail page still shows such files for an RFQ with no invites | `backend/app/modules/p2p/routes/rfq.py:645`, `frontend/src/lib/api.ts:1800`, `frontend/src/app/dashboard/p2p/rfq/[id]/page.tsx:545` |
| Buyer's own PO upload for an RFQ with a stage | Refused with 409 "From now on the PO of an RFQ is made by Accounts: ..."; only RFQs with stage NULL take it | `backend/app/modules/p2p/routes/rfq.py:1211` |
| RFQ status `cancelled` | A label and some filters exist; no code in `backend/app/modules/p2p` sets the value, and the model lists only `draft` and `locked` | `backend/app/modules/p2p/models/rfq.py:18`, `frontend/src/app/dashboard/p2p/rfq/[id]/page.tsx:40` |
| Delete or discard an RFQ | No delete route for an RFQ exists in `backend/app/modules/p2p/routes/rfq.py`; the only delete route there removes a quotation file. The submit error text still says "or discard the RFQ" | `backend/app/modules/p2p/routes/rfq.py:746`, `backend/app/modules/p2p/routes/rfq.py:824` |
| Vendor sign-in or vendor upload page | The code has no vendor-facing portal. A search for `vendor_portal`, `vendor_token` and `vendor_access` in `backend/app` and `frontend/src` found no match. Vendors only receive and answer email | Search result; the vendor email and its reply footer are in `backend/app/modules/p2p/rfq_mail.py:49`, `backend/app/modules/p2p/rfq_mail.py:97` |
| RFQ PDF or Word document | Not generated | section 7 |
| Unused helpers | `line_l1` in the comparison module, `quote_due_default` in the RFQ mail module and `_receiving_from_pr` in the quotation routes are defined; a search of `backend/app` outside the tests found no caller | `backend/app/modules/p2p/quotation_compare.py:150`, `backend/app/modules/p2p/rfq_mail.py:122`, `backend/app/modules/p2p/routes/mm_quotations.py:449` |

Known inconsistency: the comparison page shows the button "Open requisition to upload PO →" after awards are saved (`frontend/src/app/dashboard/p2p/rfq/[id]/comparison/page.tsx:389`). For an RFQ with a stage the upload route answers 409 (`backend/app/modules/p2p/routes/rfq.py:1211`), because Accounts uploads the PO after Send to Accounts.

## Open questions

1. Reminder timing. The job runs at 09:00 Asia/Kolkata and reminds vendors one day before the quote-by date. Looked at `backend/app/tasks/rfq_reminders.py` and `backend/app/main.py`. The code does not show whether the owner expects a reminder on the quote-by date itself.
2. Older RFQs with stage NULL. The code keeps a separate path for them (buyer uploads the PO). Looked at `backend/app/modules/p2p/routes/rfq.py` and `backend/app/modules/p2p/rfq_handoff.py`. The code cannot tell whether any such RFQ is still open in the live system.
3. Single-quotation reason for emailed RFQs. The Raise RFQ page copies the reason into `comments` as well (`frontend/src/app/dashboard/p2p/rfq/new/page.tsx:231`). The code does not say whether this duplicate is intended.
4. Quote-file upload on an RFQ that is not locked. The upload route does not check the RFQ status (`backend/app/modules/p2p/routes/rfq_invites.py:230`). The code does not say whether this is intended.
5. Live setting of the reopen workflow and of the Accounts users list. The defaults are an active workflow and an empty list (`backend/app/modules/p2p/rfq_reopen.py:166`, `backend/app/modules/p2p/settings.py:49`). Which values the live system holds cannot be read from the code.
