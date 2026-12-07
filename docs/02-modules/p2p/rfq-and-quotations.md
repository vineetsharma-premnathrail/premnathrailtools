---
doc_id: ERP-MOD-P2P-004
title: Procurement - RFQ and quotations (raise, invite vendors, quote, compare, award, send to Accounts, reopen)
category: Module
status: Draft
version: 1.0
owner: Vineet Sharma (Project Lead)
audience: Purchase team, Accounts team, product owner, developers, administrators
last_verified: 2026-12-07
review_cycle: Monthly
source_commit: 3cdd5ead plus uncommitted working-tree changes
sources: backend/app/modules/p2p/routes/rfq.py, backend/app/modules/p2p/routes/rfq_invites.py, backend/app/modules/p2p/routes/rfq_handoff.py, backend/app/modules/p2p/routes/mm_quotations.py, backend/app/modules/p2p/rfq_handoff.py, backend/app/modules/p2p/rfq_mail.py, backend/app/modules/p2p/rfq_notify_people.py, backend/app/modules/p2p/rfq_reopen.py, backend/app/modules/p2p/quotation_compare.py, backend/app/tasks/rfq_reminders.py, frontend/src/app/dashboard/p2p/rfq/
---

# Procurement - RFQ and quotations

This document covers the sourcing part of the Procurement module: how a purchaser raises a request for quotation (RFQ) from an approved requisition, invites vendors by email, records the vendors' quotations, compares them, awards lines (including quantity splits), hands the awarded vendors to Accounts and, if needed, takes a vendor back. The vendor master is described in [vendors.md](vendors.md) and the rate lookups in [pricing-and-price-records.md](pricing-and-price-records.md). Generated references: [Procurement API](../../03-reference/api/p2p.md), [Procurement tables](../../03-reference/database/p2p.md), [permissions](../../03-reference/permissions.md), [approval types](../../03-reference/approval-types.md), [notification events](../../03-reference/notification-events.md), [scheduled jobs](../../03-reference/scheduled-jobs.md).

The Store module records goods against the purchase orders that follow from the awards here. See [receipts.md](../store/receipts.md) for the Store side.

## 1. Place in the business flow

The RFQ sits in the Store/Purchase step of the core flow. An RFQ is raised on one approved requisition, for one purchaser and for that purchaser's lines (`backend/app/modules/p2p/routes/rfq.py:459`). Its quotes are recorded against the requisition lines, and the awarded vendors go to Accounts, which makes the purchase order (`backend/app/modules/p2p/rfq_handoff.py:1`). A requisition can carry several RFQs, one per purchaser (`backend/app/modules/p2p/routes/rfq.py:446`).

An RFQ can be raised only while the requisition is at procurement stage. The code defines this as the statuses `approved`, `vendor_quotations`, `technical_evaluation`, `commercial_evaluation`, `vendor_selected`, `po_drafted`, `po_raised`, `po_approved`, `partially_received` and `received` (`backend/app/modules/p2p/po_split.py:38`, `backend/app/modules/p2p/po_split.py:53`).

## 2. Screens

| Screen | Route | Purpose | Main actions | Source |
|---|---|---|---|---|
| Quotation requests (RFQ) | `/dashboard/p2p/rfq` | One table of requisitions that wait for an RFQ ("RFQ pending") and of RFQs already raised. Columns: PR No., RFQ No., Status, Purchaser, Vendor, Created On. Count chips: RFQ pending, RFQs, Single vendor, Draft, Closed. An RFQ row opens in place to show its lines (Item, Qty, Not yet ordered); the Open button goes to the RFQ | Start RFQ, search, filter, Open | `frontend/src/app/dashboard/p2p/rfq/page.tsx:156`, `frontend/src/app/dashboard/p2p/rfq/page.tsx:119`, `frontend/src/app/dashboard/p2p/rfq/page.tsx:123`, `frontend/src/app/dashboard/p2p/rfq/page.tsx:177` |
| Raise RFQ | `/dashboard/p2p/rfq/new` | Five sections: 1. Purchase Requisition, 2. Vendors to ask for a quotation, 3. Quote & terms, 4. CC, 5. Email to the vendors (the mail exactly as it will go: To, CC, subject, message, line files; the purchaser may edit the subject and the opening message). A requisition whose lines all already have an RFQ shows no form, only the reason per line | Save draft (keeps the RFQ unsent: no email, not locked; Raise RFQ on the same requisition opens the draft again); Raise RFQ: creates the RFQ, saves vendors, dates and mail wording, submits and emails the vendors. A failed send offers a Refresh or an Open RFQ button | `frontend/src/app/dashboard/p2p/rfq/new/page.tsx:342`, `frontend/src/app/dashboard/p2p/rfq/new/page.tsx:358`, `frontend/src/app/dashboard/p2p/rfq/new/page.tsx:405`, `frontend/src/app/dashboard/p2p/rfq/new/page.tsx:461`, `frontend/src/app/dashboard/p2p/rfq/new/page.tsx:481`, `frontend/src/app/dashboard/p2p/rfq/new/page.tsx:485`, `frontend/src/app/dashboard/p2p/rfq/new/page.tsx:296`, `frontend/src/app/dashboard/p2p/rfq/new/page.tsx:257`, `frontend/src/app/dashboard/p2p/rfq/new/page.tsx:271`, `frontend/src/app/dashboard/p2p/rfq/new/page.tsx:324` |
| RFQ detail | `/dashboard/p2p/rfq/[id]` | Three tabs: Details (summary, commercial terms, CC, Lines on this RFQ), Quotations (on a locked RFQ the tab is named "Quotations & POs": Invited vendors, the hand-off panel and the purchase orders of this RFQ) and With Accounts (shown once a vendor was sent to Accounts). Header buttons: Open <PR number>, PO (one PO opens, several list their numbers), Continue & send (a saved draft) | Add lines (draft), Resend, Remind, Invite more vendors, Send to Accounts for PO, Back to quotes, Ask to reopen, Revert awards (admin) | `frontend/src/app/dashboard/p2p/rfq/[id]/page.tsx:286`, `frontend/src/app/dashboard/p2p/rfq/[id]/page.tsx:290`, `frontend/src/app/dashboard/p2p/rfq/[id]/page.tsx:291`, `frontend/src/app/dashboard/p2p/rfq/[id]/page.tsx:306`, `frontend/src/app/dashboard/p2p/rfq/[id]/page.tsx:312`, `frontend/src/app/dashboard/p2p/rfq/[id]/page.tsx:318`, `frontend/src/app/dashboard/p2p/rfq/[id]/page.tsx:390`, `frontend/src/app/dashboard/p2p/rfq/[id]/page.tsx:700`, `frontend/src/app/dashboard/p2p/rfq/[id]/page.tsx:653` |
| Line quotes and comparison | `/dashboard/p2p/rfq/[id]/comparison` | Section "Vendor": one tab per invited vendor (and any vendor already quoted); a tab shows that vendor's quote form inline. Section "Comparison & award": the landed-cost comparison, award by quantity, export to Excel. When every line is awarded and saved, only an award summary shows, with a Change awards button. A section "Upload the PO" follows | Save quote, Save awards, Export Excel, Change awards | `frontend/src/app/dashboard/p2p/rfq/[id]/comparison/page.tsx:215`, `frontend/src/app/dashboard/p2p/rfq/[id]/comparison/page.tsx:226`, `frontend/src/app/dashboard/p2p/rfq/[id]/comparison/page.tsx:255`, `frontend/src/app/dashboard/p2p/rfq/[id]/comparison/page.tsx:258`, `frontend/src/app/dashboard/p2p/rfq/[id]/comparison/page.tsx:369`, `frontend/src/app/dashboard/p2p/rfq/[id]/comparison/page.tsx:374` |

The screen texts are taken from the page code. The list page shows the stage of an RFQ in plain words: "Draft - not sent", "Choosing vendor - no PO yet", "With Accounts - PO being made", "PO made", "PO made - sent to store" and "Closed"; an RFQ without a stage shows "Vendor chosen" or "Sent to vendors - no PO yet" (`frontend/src/app/dashboard/p2p/rfq/page.tsx:31`). The chip "Closed" counts locked RFQs, and the list page labels a locked RFQ "Closed - vendor chosen" in its status filter (`frontend/src/app/dashboard/p2p/rfq/page.tsx:28`). The detail page labels the same status "Locked" (`frontend/src/app/dashboard/p2p/rfq/[id]/page.tsx:42`).

UI controls and the permission tick they need:

| Control | Needs | Source |
|---|---|---|
| Start RFQ (list), Raise RFQ form, Continue & send | `p2p:rfq:create` | `frontend/src/app/dashboard/p2p/rfq/page.tsx:50`, `frontend/src/app/dashboard/p2p/rfq/new/page.tsx:40`, `frontend/src/app/dashboard/p2p/rfq/[id]/page.tsx:196` |
| Save quote (vendor tab) | `p2p:rfq:edit` and `p2p:rfq.vendor_quotes:create` to record, `p2p:rfq.vendor_quotes:edit` to change a recorded quote; otherwise the tab is view only; and a requisition still being bought | `frontend/src/app/dashboard/p2p/rfq/[id]/comparison/page.tsx:135`, `frontend/src/app/dashboard/p2p/rfq/[id]/comparison/page.tsx:136`, `frontend/src/app/dashboard/p2p/rfq/[id]/comparison/page.tsx:152` |
| Award quantity boxes and Save awards | `p2p:rfq:edit` and `p2p:rfq.award:edit` | `frontend/src/app/dashboard/p2p/rfq/[id]/comparison/page.tsx:137` |
| Export (comparison) | `p2p:rfq:export`, `p2p:rfq.comparison:export`, and either `p2p:rfq:edit` or `p2p:rfq.prices:view` | `frontend/src/app/dashboard/p2p/rfq/[id]/comparison/page.tsx:138`, `frontend/src/app/dashboard/p2p/rfq/[id]/comparison/page.tsx:139` |
| Send to Accounts for PO | `p2p:rfq.send_to_accounts:edit`, and the RFQ's purchaser or a person who may work all lines; disabled while a reopen request is pending | `frontend/src/app/dashboard/p2p/rfq/[id]/page.tsx:223` |
| Back to quotes | `p2p:rfq.award:edit`, and the purchaser or the Purchase head | `frontend/src/app/dashboard/p2p/rfq/[id]/page.tsx:226` |
| Ask to reopen | `p2p:rfq.reopen:create` (purchaser or Purchase head) or `p2p:purchase_orders:edit` | `frontend/src/app/dashboard/p2p/rfq/[id]/page.tsx:228` |
| Revert awards (admin) | A user whose role is `admin`, on a locked RFQ that has saved awards or a vendor with Accounts | `frontend/src/app/dashboard/p2p/rfq/[id]/page.tsx:80`, `frontend/src/app/dashboard/p2p/rfq/[id]/page.tsx:651` |
| Open comparison page | `p2p:rfq.comparison:view` and `p2p:rfq.vendor_quotes:view` | `frontend/src/app/dashboard/p2p/rfq/[id]/comparison/page.tsx:66` |

## 3. Workflow and statuses

### RFQ status

The RFQ header status has two values, `draft` and `locked` (`backend/app/modules/p2p/models/rfq.py:18`). The only code that sets `locked` is Submit (`backend/app/modules/p2p/routes/rfq.py:877`). The detail page also holds a label for `cancelled` (`frontend/src/app/dashboard/p2p/rfq/[id]/page.tsx:42`), and the code excludes `cancelled` RFQs from some queries (`backend/app/modules/p2p/routes/rfq.py:297`). No code path in `backend/app/modules/p2p` sets that value (see section 9).

### RFQ stage (Send to Accounts flow)

A new RFQ starts at stage `selection` (`backend/app/modules/p2p/routes/rfq.py:57`, `backend/app/modules/p2p/routes/rfq.py:467`). The stage values and their screen labels are `selection` "Vendor selection", `sent_to_accounts` "With Accounts", `po_uploaded` "PO uploaded", `released` "Sent to store" and `closed` "Closed" (`backend/app/modules/p2p/models/rfq.py:24`, `backend/app/modules/p2p/models/rfq.py:25`). A stage of NULL marks an older RFQ, or the internal RFQ behind a Before-PO receipt (`backend/app/modules/p2p/rfq_handoff.py:414`, `backend/app/modules/p2p/routes/rfq.py:543`).

One function writes the stage: `recompute`. It runs only for RFQs that already have a stage. The stage is the earliest across the awarded vendors. It is `selection` when no vendor was sent to Accounts, or when a vendor with an award has not been sent (`backend/app/modules/p2p/rfq_handoff.py:410`, `backend/app/modules/p2p/rfq_handoff.py:420`). Otherwise it follows the earliest hand-off state: `awaiting_po` gives `sent_to_accounts`; `reupload`, `draft`, `buyer_terms`, `in_approval` and `approved` give `po_uploaded`; `released` and `closed` map to themselves (`backend/app/modules/p2p/rfq_handoff.py:69`, `backend/app/modules/p2p/rfq_handoff.py:424`).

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
    released --> selection: admin reverts the awards (any stage)
```

The diagram follows the mapping in `backend/app/modules/p2p/rfq_handoff.py:69` and the rule that an award on a vendor not yet sent returns the RFQ to `selection` (`backend/app/modules/p2p/rfq_handoff.py:420`, `backend/app/modules/p2p/routes/mm_quotations.py:396`). The stage is always computed from the earliest awarded vendor, so it can move to any earlier value when the hand-offs change. An admin can also send the RFQ back to `selection` at any stage (section 4.14).

### Hand-off state of one vendor

The state of a hand-off is derived from the vendor's live purchase orders and is never stored (`backend/app/modules/p2p/rfq_handoff.py:339`, `backend/app/modules/p2p/rfq_handoff.py:318`). The values and labels are:

| State | Label | Source |
|---|---|---|
| `awaiting_po` | Waiting for the PO | `backend/app/modules/p2p/rfq_handoff.py:59` |
| `reupload` | Returned - upload a corrected Tally PO | `backend/app/modules/p2p/rfq_handoff.py:60` |
| `draft` | PO draft | `backend/app/modules/p2p/rfq_handoff.py:61` |
| `buyer_terms` | Waiting for the purchaser's terms pages | `backend/app/modules/p2p/rfq_handoff.py:62` |
| `in_approval` | PO in approval | `backend/app/modules/p2p/rfq_handoff.py:63` |
| `approved` | Approved - not yet sent to store | `backend/app/modules/p2p/rfq_handoff.py:63` |
| `released` | Sent to store | `backend/app/modules/p2p/rfq_handoff.py:64` |
| `closed` | Closed | `backend/app/modules/p2p/rfq_handoff.py:65` |
| `withdrawn` | Taken back | `backend/app/modules/p2p/rfq_handoff.py:67` |

When a vendor has several live POs, the earliest state in the order above applies (`backend/app/modules/p2p/rfq_handoff.py:354`). A PO state is `draft` for a draft PO, `reupload` for a draft that Accounts must upload again after the Tally PO was returned as wrong, `buyer_terms` for a draft that Accounts uploaded and that waits for the purchaser's terms pages, `in_approval` until its final approval, `closed` when it has a closing date, `approved` when Accounts must still move it to the store, otherwise `released` (`backend/app/modules/p2p/rfq_handoff.py:318`).

### Vendor invite statuses

The email status of an invite is `pending`, `sent` or `failed` (`backend/app/modules/p2p/models/rfq_invite.py:11`). Whether the vendor quoted is not stored. The screen status is derived: `quoted` when a quote exists for the vendor, `not_sent` when the email was not sent, `overdue` when the email was sent and today is after the quote-by date, otherwise `waiting` (`backend/app/modules/p2p/routes/rfq_invites.py:84`).

### Reopen request statuses

A reopen request is created as `pending` (`backend/app/modules/p2p/rfq_reopen.py:184`). A decision sets `approved` (`backend/app/modules/p2p/rfq_reopen.py:319`), `rejected`, `returned`, or `withdrawn` for any other outcome (`backend/app/modules/p2p/rfq_reopen.py:277`). A database index allows one pending request per RFQ (`backend/app/modules/p2p/models/rfq_reopen_request.py:27`).

### Main transitions

| From | To | Who or what triggers it | Source |
|---|---|---|---|
| (none) | RFQ `draft`, stage `selection` | Raise RFQ or Save draft. A purchaser's open draft on the requisition is reused with its lines replaced | `backend/app/modules/p2p/routes/rfq.py:446`, `backend/app/modules/p2p/routes/rfq.py:459` |
| `draft` | `locked` | Submit | `backend/app/modules/p2p/routes/rfq.py:877` |
| `locked` (stage `selection`) | hand-off created per vendor | Send to Accounts for PO | `backend/app/modules/p2p/rfq_handoff.py:584`, `backend/app/modules/p2p/rfq_handoff.py:598` |
| Awards set | Awards cleared, stage `selection` | Back to quotes (before Send to Accounts) | `backend/app/modules/p2p/routes/rfq_handoff.py:135`, `backend/app/modules/p2p/routes/rfq_handoff.py:139` |
| Hand-off live | Hand-off withdrawn, awards cleared, POs cancelled | Reopen request approved | `backend/app/modules/p2p/rfq_reopen.py:303`, `backend/app/modules/p2p/rfq_reopen.py:312` |
| Awards saved or vendor with Accounts | Awards cleared, live POs cancelled, hand-offs withdrawn, stage `selection` | Revert awards (admin), any stage | `backend/app/modules/p2p/rfq_reopen.py:368`, `backend/app/modules/p2p/routes/rfq_handoff.py:149` |

## 4. How it works

### 4.1 Raising an RFQ

Raise RFQ calls the create route, then saves the header terms, then the invites (with the vendor mail subject and opening message), then submits. The page runs the four calls in one Save (`frontend/src/app/dashboard/p2p/rfq/new/page.tsx:257`, `frontend/src/app/dashboard/p2p/rfq/new/page.tsx:259`, `frontend/src/app/dashboard/p2p/rfq/new/page.tsx:263`, `frontend/src/app/dashboard/p2p/rfq/new/page.tsx:271`). Save draft runs only the first three calls and stops before the submit, so nothing is emailed and the RFQ stays a `draft` (`frontend/src/app/dashboard/p2p/rfq/new/page.tsx:296`, `frontend/src/app/dashboard/p2p/rfq/new/page.tsx:308`). When the same purchaser opens Raise RFQ on that requisition again, the page reads their open draft back into the form (`frontend/src/app/dashboard/p2p/rfq/new/page.tsx:140`).

The create route checks, in this order:

| Check | Result | Source |
|---|---|---|
| Requisition exists | 404 "P2P request not found" | `backend/app/modules/p2p/routes/rfq.py:436` |
| Requisition inside the caller's Procurement data scope | 403 from the scope check | `backend/app/modules/p2p/routes/rfq.py:437` |
| `pr_item_ids` given but empty | 422 "Pick at least one requisition line for the RFQ - or leave the lines out to take all your ready lines." | `backend/app/modules/p2p/routes/rfq.py:438` |
| Requisition is at procurement stage (locked row, no wait) | 409 "An RFQ can only be raised on an approved requisition that is still being bought - ..." | `backend/app/modules/p2p/routes/rfq.py:440`, `backend/app/modules/p2p/routes/rfq.py:441` |
| Purchaser is the caller, or the caller may work all lines | 403 "Only the Purchase head can raise an RFQ for another purchaser. ..." | `backend/app/modules/p2p/routes/rfq.py:413` |
| Named purchaser exists and is active | 422 "Purchaser #... doesn't exist or is inactive - pick another purchaser." | `backend/app/modules/p2p/routes/rfq.py:417` |
| The caller's "Assign to" rule allows that purchaser | Error from the assignee rule | `backend/app/modules/p2p/routes/rfq.py:420` |

The requisition row is locked with `FOR UPDATE NOWAIT`. A second purchaser working on the same requisition at the same moment gets a 409 asking to try again (`backend/app/modules/p2p/po_split.py:104`).

Each requisition line gets a verdict for this purchaser (`backend/app/modules/p2p/routes/rfq.py:303`). The classifier checks, in order: stock check pending, issued from stock, nothing left to order, on another RFQ, and last whether the line is already this purchaser's (`backend/app/modules/p2p/routes/rfq.py:308`, `backend/app/modules/p2p/routes/rfq.py:321`):

| Verdict | Meaning | HTTP status when the line is named explicitly | Source |
|---|---|---|---|
| `ok` | The line is this purchaser's and has quantity left to order | accepted | `backend/app/modules/p2p/routes/rfq.py:322` |
| `claim` | Every other open line: it has no purchaser yet, or it belongs to another purchaser. Whoever may raise an RFQ (`p2p:rfq:create`, checked by the route) takes the line by putting it on the RFQ; no Purchase Desk grant is needed | accepted; the purchaser of the RFQ is written on the line and the requisition history records `line_buyer_claimed`, with the previous purchaser when there was one. A requisition with no main purchaser gets the first purchaser who raises an RFQ on it | `backend/app/modules/p2p/routes/rfq.py:324`, `backend/app/modules/p2p/routes/rfq.py:328`, `backend/app/modules/p2p/routes/rfq.py:397`, `backend/app/modules/p2p/routes/rfq.py:405` |
| `wait` | The line still waits for the store-stock check (`fulfillment_status` `pending`) | 409 | `backend/app/modules/p2p/routes/rfq.py:308` |
| `gone` | The line was issued from store stock (`stock_issued`), or has nothing left to order | 409 | `backend/app/modules/p2p/routes/rfq.py:311`, `backend/app/modules/p2p/routes/rfq.py:314` |
| `busy` | The line is already an active line on another RFQ of the requisition that is not `cancelled`. It stays with that RFQ: its purchaser has to take it off first | 409 | `backend/app/modules/p2p/routes/rfq.py:317`, `backend/app/modules/p2p/routes/rfq.py:296` |
| `nobuyer`, `other` | Codes that the create and lines routes still handle (409 and 403), but the classifier no longer returns them: the line goes to `claim` instead | 409, 403 | `backend/app/modules/p2p/routes/rfq.py:351`, `backend/app/modules/p2p/routes/rfq.py:363` |

A line id that is not on the requisition gives 422 (`backend/app/modules/p2p/routes/rfq.py:349`). When no line list is sent, the RFQ takes the purchaser's `ok` lines; when there are none, it takes the `claim` lines. When nothing qualifies the route answers 409 with the reasons per line (`backend/app/modules/p2p/routes/rfq.py:357`, `backend/app/modules/p2p/routes/rfq.py:375`). The asked quantity of every line is the quantity still open to order at that moment (`backend/app/modules/p2p/routes/rfq.py:388`).

The helper `can_claim_line` in `backend/app/modules/p2p/po_split.py:98` (Purchase Desk tab plus `p2p:rfq:create`) is no longer called by the RFQ routes; a search of `backend/app` found no caller outside its definition (section 9).

After create, an audit row `created` is written on the RFQ and `rfq_created` on the requisition (`backend/app/modules/p2p/routes/rfq.py:474`, `backend/app/modules/p2p/routes/rfq.py:477`). The notification rule `rfq_create` ("RFQ Created") is called. Procurement settings define no such rule, so the call is forwarded to the role event `rfq_created` (`backend/app/modules/p2p/routes/rfq.py:479`, `backend/app/core/notify_rules.py:73`, `backend/app/core/notify_rules.py:98`, `backend/app/core/notify_rules.py:102`). When the Purchase head raised the RFQ for another purchaser, that purchaser gets a bell notice of type `rfq_raised_for_buyer` (`backend/app/modules/p2p/routes/rfq.py:482`).

On the Raise RFQ page the "Quote by" date defaults to today plus the setting `rfq_quote_days` (default 3, range 1 to 60), and the minimum vendor count comes from `rfq_min_vendors` (default 3, range 1 to 10) (`backend/app/modules/p2p/settings.py:21`, `backend/app/modules/p2p/settings.py:24`, `frontend/src/app/dashboard/p2p/rfq/new/page.tsx:114`).

### 4.2 Editing a draft

| Action | Rule | Source |
|---|---|---|
| Replace the lines of a draft | `p2p:rfq:edit`, the RFQ's own purchaser or a person who may work all lines. A submitted RFQ answers 409 "RFQ ... is already submitted, so its lines are fixed. ..."; a requisition no longer being bought answers 409 "... - RFQ lines can't be changed now." | `backend/app/modules/p2p/routes/rfq.py:497`, `backend/app/modules/p2p/routes/rfq.py:502`, `backend/app/modules/p2p/routes/rfq.py:503`, `backend/app/modules/p2p/routes/rfq.py:508` |
| Update the header (reason, comments, payment terms, delivery lead time, late delivery clause, technical-evaluation flag, CC list) | `p2p:rfq:edit`. After Submit only an admin may edit, otherwise 409 "This RFQ has been submitted and is locked. Only an admin can edit it." The portal screens no longer offer this edit to an admin (section 9) | `backend/app/modules/p2p/schemas/rfq.py:61`, `backend/app/modules/p2p/routes/rfq.py:184`, `backend/app/modules/p2p/routes/rfq.py:592` |
| Save invites (vendors, quote-by date, note, mail subject, mail opening message) | Draft only. After sending, 409 "This RFQ was already sent — use “Invite more vendors” to add someone." The first check is the lock rule: a non-admin on a submitted RFQ gets 409 "This RFQ has been submitted and is locked. Only an admin can edit it.", and only an admin reaches the "already sent" text. A quote-by date in the past gives 400 | `backend/app/modules/p2p/routes/rfq_invites.py:211`, `backend/app/modules/p2p/routes/rfq_invites.py:217`, `backend/app/modules/p2p/routes/rfq_invites.py:228` |

Saving invites on a draft deletes the existing invite rows and creates one row per picked vendor (`backend/app/modules/p2p/routes/rfq_invites.py:221`, `backend/app/modules/p2p/routes/rfq_invites.py:224`).

The Add lines sheet on the detail page is available to the RFQ's purchaser or a person who may work all lines, with `p2p:rfq:edit`, while the RFQ is a draft (`frontend/src/app/dashboard/p2p/rfq/[id]/page.tsx:207`, `frontend/src/app/dashboard/p2p/rfq/[id]/page.tsx:414`).

### 4.3 Vendor invites and vendor access

No vendor sign-in exists in the code (section 9). The RFQ reaches each vendor by email and the vendor replies by email. The email is sent from the purchaser's own Microsoft 365 mailbox, so it appears in the purchaser's Sent Items, and the footer says "Reply to this email — it reaches our purchaser directly." (`backend/app/modules/p2p/rfq_mail.py:194`, `backend/app/modules/p2p/rfq_mail.py:122`). The purchaser then records the reply as a line quotation (section 4.6).

A vendor can be invited only when it exists in the vendor master, has status `active` and has a contact email (`backend/app/modules/p2p/routes/rfq_invites.py:67`). The error texts are:

| Case | HTTP | Text begins | Source |
|---|---|---|---|
| Vendor id not in the master | 400 | "Vendor(s) #... are not in the vendor master" | `backend/app/modules/p2p/routes/rfq_invites.py:72` |
| Vendor not `active` | 400 | "... not Active in the vendor master, so they can't be asked to quote." | `backend/app/modules/p2p/routes/rfq_invites.py:75` |
| No contact email | 400 | "No email in the vendor master for ..." | `backend/app/modules/p2p/routes/rfq_invites.py:79` |

The email has the subject "Request for Quotation — Premnath Engineering Works (quote by <date>)" unless the purchaser typed another subject on the Raise RFQ form; the RFQ number is added in square brackets when the subject does not contain it, and "Reminder: " is put in front for a reminder (`backend/app/modules/p2p/rfq_mail.py:53`, `backend/app/modules/p2p/rfq_mail.py:64`). It contains the opening message (the purchaser's own text, else "Please send us your best quotation for the items below by <date>."), the lines of this RFQ with their quantity, the purchaser's note, the "Late delivery clause" when the RFQ still holds one (older RFQs; the clause is no longer asked, section 4.4), the vendor's own "Terms & conditions" from the vendor master (used on the RFQ only), and a list of what the vendor must include in the reply (`backend/app/modules/p2p/rfq_mail.py:19`, `backend/app/modules/p2p/rfq_mail.py:59`, `backend/app/modules/p2p/rfq_mail.py:73`, `backend/app/modules/p2p/rfq_mail.py:86`, `backend/app/modules/p2p/rfq_mail.py:98`). The reply list asks for the unit rate and discount, GST % and HSN code, delivery time, payment terms, freight and packing, validity, and the quotation as a PDF quoting the RFQ number (`backend/app/modules/p2p/rfq_mail.py:100`).

The first mail to a vendor also carries the requisition files of the RFQ's lines (drawings, specifications), read once for every vendor, and has the RFQ's CC people in CC. Files are attached only while all of them together stay within 3 MB; the others are named in the RFQ audit row as not attached. A reminder carries neither files nor CC (`backend/app/modules/p2p/rfq_mail.py:129`, `backend/app/modules/p2p/rfq_mail.py:144`, `backend/app/modules/p2p/rfq_mail.py:174`, `backend/app/modules/p2p/routes/rfq_invites.py:122`, `backend/app/modules/p2p/routes/rfq_invites.py:145`). The Raise RFQ page shows the mail before it is sent (To, CC, subject, message, files, and a warning when the files exceed the limit) through the preview route `POST /p2p/rfqs/mail-preview`, which needs `p2p:rfq:create`, the requisition inside the caller's data scope and at least one ticked line, and which saves and sends nothing (`backend/app/modules/p2p/routes/rfq_invites.py:156`, `frontend/src/components/p2p/RfqMailBox.tsx:40`).

The send results are kept on each invite row: `email_status`, `sent_at`, `send_error`, `reminder_sent_at` (`backend/app/modules/p2p/routes/rfq_invites.py:115`, `backend/app/modules/p2p/routes/rfq_invites.py:136`). A failed send never undoes the submit. Failure reasons the code writes:

| Case | Text begins | Source |
|---|---|---|
| Vendor has no email at send time | "<vendor> has no email in the vendor master — add it under Procurement › Vendors, then use Resend." | `backend/app/modules/p2p/rfq_mail.py:187` |
| Sending user has no email in the portal | "The RFQ is sent from the purchaser's own mailbox, but this user has no email in the portal — ..." | `backend/app/modules/p2p/rfq_mail.py:190` |
| Microsoft 365 refuses (403, ErrorAccessDenied or 404) | "Microsoft 365 didn't let the portal send from <mailbox> ..." | `backend/app/modules/p2p/rfq_mail.py:198` |

Invite actions after the RFQ is locked:

| Action | Rule | Errors | Source |
|---|---|---|---|
| Invite more vendors | Locked RFQ only. Vendors already invited are skipped. They are emailed at once | 409 "Pick vendors on the draft RFQ form — this one hasn't been sent yet."; 400 when every picked vendor was already asked | `backend/app/modules/p2p/routes/rfq_invites.py:235`, `backend/app/modules/p2p/routes/rfq_invites.py:240`, `backend/app/modules/p2p/routes/rfq_invites.py:244` |
| Send pending emails | Sends every invite whose `email_status` is not `sent` | 409 when the RFQ is not locked; 400 when all were already emailed | `backend/app/modules/p2p/routes/rfq_invites.py:254`, `backend/app/modules/p2p/routes/rfq_invites.py:261` |
| Resend one vendor | Re-reads the vendor's email from the master and sends again | 409 when not locked; 404 when the invite is not on the RFQ | `backend/app/modules/p2p/routes/rfq_invites.py:267`, `backend/app/modules/p2p/routes/rfq_invites.py:131`, `backend/app/modules/p2p/routes/rfq_invites.py:274` |
| Remind all who have not quoted | Sends a reminder email to invites that are `sent` and have no quote | 400 "Nobody to remind — ..." | `backend/app/modules/p2p/routes/rfq_invites.py:280`, `backend/app/modules/p2p/routes/rfq_invites.py:286` |

Every one of these routes also needs `p2p:rfq:edit` and, except the invite listing, the RFQ's own purchaser or a person who may work all lines (`backend/app/modules/p2p/routes/rfq_invites.py:238`, `backend/app/modules/p2p/routes/rfq_invites.py:256`). The backend does not stop these routes after awards are saved; only the detail page shows them unclickable while awards are saved (`frontend/src/app/dashboard/p2p/rfq/[id]/page.tsx:231`, `frontend/src/app/dashboard/p2p/rfq/[id]/page.tsx:694`).

Automatic reminders: a scheduled job runs every day at 09:00 in the Asia/Kolkata time zone (`backend/app/main.py:967`, `backend/app/main.py:969`). It does nothing when the setting `rfq_auto_reminder` is off. The default is on (`backend/app/tasks/rfq_reminders.py:53`, `backend/app/modules/p2p/settings.py:26`). It handles only locked RFQs whose requisition is still being bought and which still have an active line with quantity left to order (`backend/app/tasks/rfq_reminders.py:48`). For an RFQ whose quote-by date is tomorrow, it re-sends the email as a reminder to every invited vendor whose email status is `sent`, that has no quote and has had no earlier reminder (`backend/app/tasks/rfq_reminders.py:58`, `backend/app/tasks/rfq_reminders.py:62`). For an RFQ whose quote-by date was yesterday, it tells the RFQ's purchaser once how many of the invited vendors quoted. The notification type is `rfq_quotes_due`, bell and Teams (`backend/app/tasks/rfq_reminders.py:72`, `backend/app/tasks/rfq_reminders.py:80`, `backend/app/tasks/rfq_reminders.py:85`, `backend/app/tasks/rfq_reminders.py:89`). The job sends the reminder from the user who started the RFQ (`backend/app/modules/p2p/routes/rfq_invites.py:120`).

### 4.4 Submitting the RFQ

Submit locks the RFQ. It needs `p2p:rfq:edit` (`backend/app/modules/p2p/routes/rfq.py:812`). The first call is the lock check `_assert_editable`: the RFQ's own purchaser or a person who may work all lines, and for a non-admin on a submitted RFQ the 409 "This RFQ has been submitted and is locked. Only an admin can edit it." (`backend/app/modules/p2p/routes/rfq.py:817`, `backend/app/modules/p2p/routes/rfq.py:184`, `backend/app/modules/p2p/routes/rfq.py:189`). The checks that follow, in order:

| Check | HTTP | Text begins | Source |
|---|---|---|---|
| RFQ already submitted (only an admin gets here; a non-admin is stopped by the lock text above) | 409 | "RFQ ... is already submitted - record vendor quotes on its Quotations tab." | `backend/app/modules/p2p/routes/rfq.py:819` |
| No active lines | 409 | "RFQ ... has no lines. Add a line from your requisition, or discard the RFQ." | `backend/app/modules/p2p/routes/rfq.py:821` |
| Vendors invited, fewer than the minimum, and no reason written | 400 | "Only N vendor(s) picked — Procurement › Settings asks for at least M. ..." | `backend/app/modules/p2p/routes/rfq.py:827`, `backend/app/modules/p2p/routes/rfq.py:830` |
| Vendors invited, no quote-by date | 400 | "Set the quote-by date — the date vendors must reply by." | `backend/app/modules/p2p/routes/rfq.py:833` |
| Vendors invited, quote-by date in the past | 400 | "The quote-by date is in the past — pick today or a later date." | `backend/app/modules/p2p/routes/rfq.py:835` |
| Requisition no longer at procurement stage | 409 | "RFQ ... can't be submitted: ..." | `backend/app/modules/p2p/routes/rfq.py:862` |
| An active line has nothing left to order | 409 | "... has nothing left to order (issued from stock, on a PO or short-closed). Remove it from the RFQ's lines, then submit again." | `backend/app/modules/p2p/routes/rfq.py:868`, `backend/app/modules/p2p/routes/rfq.py:872` |

The Late delivery clause is no longer asked or checked at Submit: the Raise RFQ form has no such field and the route holds only a comment saying so (`backend/app/modules/p2p/routes/rfq.py:854`, `frontend/src/app/dashboard/p2p/rfq/new/page.tsx:461`). An RFQ raised earlier keeps its clause, which still shows on its detail page, in the vendor mail and in the mail to Accounts (`frontend/src/app/dashboard/p2p/rfq/[id]/page.tsx:378`, `backend/app/modules/p2p/rfq_mail.py:86`, `backend/app/modules/p2p/rfq_handoff.py:648`).

An RFQ is marked as a single quotation (`is_single_quotation`) when fewer vendors were invited than the minimum (`backend/app/modules/p2p/routes/rfq.py:828`, `backend/app/modules/p2p/routes/rfq.py:876`). The minimum is the setting `rfq_min_vendors`, default 3 (`backend/app/modules/p2p/settings.py:24`).

A second path exists for an RFQ without invites: it needs vendor quotation files with tiers `L1` to `L4`, an `L1` file, payment terms and delivery lead time, and a reason and comments when only `L1` is attached (`backend/app/modules/p2p/routes/rfq.py:836`, `backend/app/modules/p2p/routes/rfq.py:850`, `backend/app/modules/p2p/models/rfq.py:20`). The upload route for these files exists (`backend/app/modules/p2p/routes/rfq.py:642`), but no frontend code calls it (`frontend/src/lib/api.ts:1807`). See section 9.

On success the RFQ becomes `locked` with `locked_by_id` and `locked_at`, an audit row `submitted` is written, the requisition's header field `rfq_number` is set to the comma-joined RFQ numbers of the requisition (cut to 100 characters), and the requisition status is recomputed (`backend/app/modules/p2p/routes/rfq.py:877`, `backend/app/modules/p2p/routes/rfq.py:880`, `backend/app/modules/p2p/routes/rfq.py:883`, `backend/app/modules/p2p/routes/rfq.py:885`, `backend/app/modules/p2p/routes/rfq.py:886`). After the commit, the people in CC are told by bell and Teams, and then every invited vendor is emailed, with the CC people in CC of that mail (`backend/app/modules/p2p/routes/rfq.py:892`, `backend/app/modules/p2p/routes/rfq.py:894`, `backend/app/modules/p2p/routes/rfq.py:896`).

### 4.5 CC list (notify people)

The purchaser can name people under "4. CC" on the Raise RFQ form. They are put in CC of the RFQ email to every vendor, and they get a notice that the RFQ went out. They are informed only and are never asked to approve (`backend/app/modules/p2p/rfq_mail.py:174`, `backend/app/modules/p2p/rfq_notify_people.py:90`, `backend/app/modules/p2p/rfq_notify_people.py:111`). The module comment of `rfq_notify_people.py` still says they are never copied on the vendor mail, which is no longer true (`backend/app/modules/p2p/rfq_notify_people.py:3`).

| Rule | Source |
|---|---|
| At most 25 people per RFQ; more gives 400 "You picked N people to copy - at most 25 can be named on one RFQ. Remove a few." | `backend/app/modules/p2p/rfq_notify_people.py:29`, `backend/app/modules/p2p/rfq_notify_people.py:47` |
| The RFQ's purchaser and its creator are dropped from the list | `backend/app/modules/p2p/rfq_notify_people.py:45` |
| An unknown person or an inactive person gives 400. A person without View on R.F.Q is accepted and is told without a link to the RFQ | `backend/app/modules/p2p/rfq_notify_people.py:53`, `backend/app/modules/p2p/rfq_notify_people.py:57`, `backend/app/modules/p2p/rfq_notify_people.py:60`, `backend/app/modules/p2p/rfq_notify_people.py:122` |
| The notice goes out once, when the RFQ is submitted. A person added to a submitted RFQ is told at once. The type is `rfq_notify` ("RFQ sent (you are in CC)"; bell and Teams by default, no email because the person is in CC of the vendor mail) | `backend/app/modules/p2p/rfq_notify_people.py:33`, `backend/app/modules/p2p/routes/rfq.py:636`, `backend/app/core/events/direct_supply_finance.py:82` |
| A person on the list may open the RFQ read-only, whatever their data scope says, on the GET routes. Prices still follow the Prices switch on R.F.Q. | `backend/app/modules/p2p/routes/rfq.py:82`, `backend/app/modules/p2p/routes/rfq.py:105` |

The list is saved with the RFQ when it is created or updated as a draft. The route `PUT /p2p/rfqs/{id}/notify-people` still changes it on a submitted RFQ (`backend/app/modules/p2p/routes/rfq.py:618`), but the detail page no longer offers "Change who is copied"; the list is shown there under "CC" read-only (`frontend/src/app/dashboard/p2p/rfq/[id]/page.tsx:390`, section 9). Someone added after the vendors were emailed is not put into the CC of that mail; they get only the notice.

### 4.6 Recording quotations

A vendor's quote is recorded against the RFQ's lines (a "line quotation"): one quote per vendor, with one price per requisition line. On the comparison page each invited vendor has its own tab in the section "Vendor", with the quote form inline (no popup); the form no longer shows a "Quote ref." box, although the field is still accepted by the route. A tab with a recorded quote shows the vendor's quotation files, and a user without the Edit tick on the quotes feature sees it view only (`frontend/src/app/dashboard/p2p/rfq/[id]/comparison/page.tsx:152`, `frontend/src/app/dashboard/p2p/rfq/[id]/comparison/page.tsx:226`, `frontend/src/app/dashboard/p2p/rfq/[id]/comparison/page.tsx:404`). The routes are `GET`, `POST` and `PUT /p2p/rfqs/{id}/line-quotations` (`backend/app/modules/p2p/routes/mm_quotations.py:162`, `backend/app/modules/p2p/routes/mm_quotations.py:170`, `backend/app/modules/p2p/routes/mm_quotations.py:193`).

Who and when (`backend/app/modules/p2p/routes/mm_quotations.py:57`, texts at `backend/app/modules/p2p/routes/mm_quotations.py:63` and `backend/app/modules/p2p/routes/mm_quotations.py:66`): the RFQ's own purchaser or the Purchase head, on a locked RFQ, for a requisition still being bought. A draft RFQ answers 409 "RFQ ... is still a draft. Quotes are recorded after the RFQ is submitted - submit it first." A requisition no longer being bought answers 409 "... it is not being bought any more, so quotes can't be changed on RFQ ...".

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

The vendor's quotation PDFs are attached to a recorded quote (the page uploads the chosen files when the quote is saved, `frontend/src/app/dashboard/p2p/rfq/[id]/comparison/page.tsx:468`) through `POST /p2p/rfqs/{id}/line-quotations/{vq_id}/files`. The route needs `p2p:rfq:edit`, `p2p:rfq.vendor_quotes:create`, and the RFQ's purchaser. It answers 400 when no file is chosen and 503 when SharePoint is not configured (`backend/app/modules/p2p/routes/rfq_invites.py:307`, `backend/app/modules/p2p/routes/rfq_invites.py:311`, `backend/app/modules/p2p/routes/rfq_invites.py:316`, `backend/app/modules/p2p/routes/rfq_invites.py:318`). The files are stored with tier `Q` (`backend/app/modules/p2p/routes/rfq_invites.py:324`). The quote file route does not check that the RFQ is locked or that the requisition is still being bought.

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

The award is made per quote line by quantity. The route is `POST /p2p/rfqs/{id}/awards`. It needs `p2p:rfq:edit`, `p2p:rfq.award:edit` and the RFQ's purchaser (`backend/app/modules/p2p/routes/mm_quotations.py:266`, `backend/app/modules/p2p/routes/mm_quotations.py:268`, `backend/app/modules/p2p/routes/mm_quotations.py:278`, `backend/app/modules/p2p/routes/mm_quotations.py:280`). It runs under the requisition lock.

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

On the comparison page, a line with no saved award shows its whole open quantity on `L1` as an unsaved starting point. The purchaser edits or splits it and presses Save awards (`frontend/src/app/dashboard/p2p/rfq/[id]/comparison/page.tsx:88`). When every line is awarded in full and saved, the grid is replaced by an award summary (Item, Quantity, Awarded to) with the button "Change awards" ("Show comparison" for a user who cannot award) that shows the grid again (`frontend/src/app/dashboard/p2p/rfq/[id]/comparison/page.tsx:150`, `frontend/src/app/dashboard/p2p/rfq/[id]/comparison/page.tsx:258`). The page blocks Save awards while nothing changed and sends a quantity of 0 for a vendor whose award is removed (`frontend/src/app/dashboard/p2p/rfq/[id]/comparison/page.tsx:163`, `frontend/src/app/dashboard/p2p/rfq/[id]/comparison/page.tsx:172`).

### 4.9 Send to Accounts for PO

The button and the dialog are named "Send to Accounts for PO" (`frontend/src/components/p2p/SendToAccountsDialog.tsx:115`). Send to Accounts hands each awarded vendor to Accounts, which makes the PO in Tally and uploads it. The preview route lists the Accounts users and, for each awarded vendor, its awarded lines, its vendor-master files, whether it is a new vendor and the papers a new vendor needs (`backend/app/modules/p2p/rfq_handoff.py:454`, `backend/app/modules/p2p/rfq_handoff.py:241`). A "new vendor" is one whose POs never went beyond draft or cancelled (`backend/app/modules/p2p/rfq_handoff.py:207`). A new vendor needs a `gst_certificate` (unless its registration type is `unregistered` or `overseas`) and one bank proof, `cancelled_cheque` or `bank_proof` (`backend/app/modules/p2p/rfq_handoff.py:75`, `backend/app/modules/p2p/rfq_handoff.py:76`, `backend/app/modules/p2p/rfq_handoff.py:241`). The papers are optional at the time of sending, and the Accounts step "Papers checked" is not required: the switch `NEW_VENDOR_PAPERS_REQUIRED` is `False` (`backend/app/modules/p2p/rfq_handoff.py:86`, `backend/app/modules/p2p/rfq_handoff.py:577`, `backend/app/modules/p2p/po_desk.py:210`). See [purchase-orders.md](purchase-orders.md) for the Accounts side.

The send route needs `p2p:rfq:edit`, `p2p:rfq.send_to_accounts:edit` and the RFQ's purchaser (`backend/app/modules/p2p/routes/rfq_handoff.py:49`, `backend/app/modules/p2p/routes/rfq_handoff.py:54`, `backend/app/modules/p2p/routes/rfq_handoff.py:56`). It validates every requested vendor and then creates all hand-offs, or none:

| Check | HTTP | Source |
|---|---|---|
| RFQ is still a draft | 409 | `backend/app/modules/p2p/rfq_handoff.py:496` |
| RFQ has no stage (an older RFQ): "so its PO is made the earlier way: finish it from the RFQ - upload the Tally PO there." | 409 | `backend/app/modules/p2p/rfq_handoff.py:500` |
| Requisition no longer being bought | 409 | `backend/app/modules/p2p/rfq_handoff.py:504` |
| No vendor picked | 422 | `backend/app/modules/p2p/rfq_handoff.py:507` |
| A reopen request is pending on the RFQ | 409 | `backend/app/modules/p2p/rfq_handoff.py:510` |
| Nobody is set up as an Accounts user | 409 "Nobody is set up to receive the PO work in Accounts. Ask the admin to tick 'Accounts: make the PO' for the Accounts role in Organization > Role & Permissions > Procurement > Purchase Orders ..." | `backend/app/modules/p2p/rfq_handoff.py:513`, `backend/app/modules/p2p/rfq_handoff.py:106` |
| Quote id not on the RFQ, or a vendor listed twice | 422 | `backend/app/modules/p2p/rfq_handoff.py:520`, `backend/app/modules/p2p/rfq_handoff.py:523` |
| Nothing awarded to the vendor, or everything awarded is already on a PO | 409 | `backend/app/modules/p2p/rfq_handoff.py:527`, `backend/app/modules/p2p/rfq_handoff.py:531` |
| The vendor is already with Accounts | 409 "... is already with Accounts (sent dd-mm-yyyy by ...), so you can't send it again. Use 'Ask to reopen' ..." | `backend/app/modules/p2p/rfq_handoff.py:534`, `backend/app/modules/p2p/rfq_handoff.py:261` |
| The delivery time taken from the quote is outside 0 to 730 days | 422 "The delivery time for ... must be between 0 and 730 days (the quote says ...). Correct the delivery days on its quote ..." | `backend/app/modules/p2p/rfq_handoff.py:546`, `backend/app/modules/p2p/rfq_handoff.py:82` |
| The quote is not linked to a vendor in the master | 409 | `backend/app/modules/p2p/rfq_handoff.py:550` |
| The vendor is missing or not `active` | 409 (same rule as a PO) | `backend/app/modules/p2p/rfq_handoff.py:554`, `backend/app/modules/p2p/routes/rfq.py:723` |
| A shared file is not a file of that vendor | 422 | `backend/app/modules/p2p/rfq_handoff.py:559` |
| A new vendor registered for GST has no valid GSTIN on the master | 422 | `backend/app/modules/p2p/rfq_handoff.py:565` |

The delivery time is no longer asked in the dialog. The server takes the longest `delivery_days` among the vendor's awarded quote lines, which the purchaser recorded on the quote; when the quote holds none, the value stays empty and Accounts type the date at PO upload. A value that a client still sends is used as it is (`backend/app/modules/p2p/rfq_handoff.py:537`, `backend/app/modules/p2p/rfq_handoff.py:540`, `backend/app/modules/p2p/rfq_handoff.py:545`, `frontend/src/components/p2p/SendToAccountsDialog.tsx:104`). The dialog also has no per-vendor note any more; the route still accepts one (`backend/app/modules/p2p/rfq_handoff.py:586`).

The Accounts users are the active users whose role (or own extras) holds the explicit tick "Accounts: make the PO", the permission id `p2p:purchase_orders.accounts_desk:edit`. An admin is not an Accounts user by being admin. The earlier Procurement setting "Accounts users (make the PO)" is no longer read (`backend/app/modules/p2p/rfq_handoff.py:91`, `backend/app/modules/p2p/rfq_handoff.py:94`, `backend/app/core/features/p2p.py:107`, `backend/app/modules/p2p/settings.py:28`). Uploading the PO still needs Create on Purchase Orders. The mail text sent to Accounts when nobody is set up still names the removed Procurement Settings list (`backend/app/modules/p2p/rfq_handoff.py:714`).

On success the code writes a hand-off row per vendor with a snapshot of the shared vendor files, an audit row `sent_to_accounts`, and recomputes the stage (`backend/app/modules/p2p/rfq_handoff.py:584`, `backend/app/modules/p2p/rfq_handoff.py:595`, `backend/app/modules/p2p/rfq_handoff.py:598`). After the commit, every Accounts user gets a bell and Teams notice of type `p2p_po_desk_new`, then an email from the purchaser's mailbox (`backend/app/modules/p2p/rfq_handoff.py:603`, `backend/app/modules/p2p/routes/rfq_handoff.py:63`, `backend/app/modules/p2p/routes/rfq_handoff.py:72`).

The Accounts email has the subject "RFQ <number>: make the PO for <vendor> (<requisition>)". It lists the remaining awarded lines with quantity, ship-to plant, rate and GST, the terms (delivery days from the quote, payment terms, delivery, the late delivery clause of an older RFQ, the purchaser's note), the vendor files and a link to Purchase Orders. Replies go to the sender (`backend/app/modules/p2p/rfq_handoff.py:623`, `backend/app/modules/p2p/rfq_handoff.py:646`, `backend/app/modules/p2p/rfq_handoff.py:677`, `backend/app/modules/p2p/rfq_handoff.py:745`). The mail of a new vendor still tells Accounts to click "Papers checked" before uploading the PO, although that step is not required (`backend/app/modules/p2p/rfq_handoff.py:662`). Rules for the mail:

| Rule | Source |
|---|---|
| Files named `cancelled_cheque`, `bank_proof` and `pan` are never attached | `backend/app/modules/p2p/rfq_handoff.py:79`, `backend/app/modules/p2p/rfq_handoff.py:685` |
| Other files are attached only while all of them together stay within 3 MB; otherwise the mail carries names only | `backend/app/modules/p2p/rfq_handoff.py:54`, `backend/app/modules/p2p/rfq_handoff.py:689`, `backend/app/modules/p2p/rfq_handoff.py:701` |
| The rate column is blank for a recipient who does not see prices on Purchase Orders | `backend/app/modules/p2p/rfq_handoff.py:633`, `backend/app/modules/p2p/rfq_handoff.py:741` |
| The mail status on the hand-off is `sent`, `links_only`, `partial` or `failed`. A mail failure never undoes the send. Resend mail is available | `backend/app/modules/p2p/rfq_handoff.py:755`, `backend/app/modules/p2p/rfq_handoff.py:760`, `backend/app/modules/p2p/routes/rfq_handoff.py:81` |

The ship-to address that Accounts put on the Tally PO is looked up from the line's ship-to plant: the plant's primary address in Organization > Branches, else the address of one of its store locations (`backend/app/modules/p2p/rfq_handoff.py:135`, `backend/app/modules/p2p/rfq_handoff.py:157`).

There is no separation-of-duties block on the Accounts steps any more: the permission tick alone decides who uploads or changes a PO, including the purchaser who chose the vendor. The helper functions that raised the earlier 403 are gone (`backend/app/modules/p2p/rfq_handoff.py:216`, `backend/app/modules/p2p/routes/rfq.py:152`). The PO steps themselves are described in the purchase order documents of this module set.

The split proposal route `GET /p2p/rfqs/{id}/split-proposal` lists one proposed PO per vendor from the awarded quantities that are not yet on a PO, and the RFQ's lines with no award. It needs `p2p:purchase_orders:view` (`backend/app/modules/p2p/routes/mm_quotations.py:401`, `backend/app/modules/p2p/routes/mm_quotations.py:402`).

### 4.10 Back to quotes

Before a vendor is sent to Accounts, the purchaser can clear its awards without any approval. The route needs `p2p:rfq:edit`, `p2p:rfq.award:edit` and the purchaser (`backend/app/modules/p2p/routes/rfq_handoff.py:99`, `backend/app/modules/p2p/routes/rfq_handoff.py:103`, `backend/app/modules/p2p/routes/rfq_handoff.py:105`).

| Check | HTTP | Source |
|---|---|---|
| A reason of at least 5 characters | 422 | `backend/app/modules/p2p/routes/rfq_handoff.py:107` |
| Quote ids not on the RFQ | 422 | `backend/app/modules/p2p/routes/rfq_handoff.py:115` |
| Nothing is awarded | 409 | `backend/app/modules/p2p/routes/rfq_handoff.py:121` |
| A vendor is already with Accounts: "use 'Ask to reopen' (needs Accounts' and the purchaser's approval)" | 409 | `backend/app/modules/p2p/routes/rfq_handoff.py:125` |
| Part of the award is already on a PO | 409 | `backend/app/modules/p2p/routes/rfq_handoff.py:130` |

The awards are cleared, the audit row `awards_cleared` is written on the RFQ and the requisition, and the stage is recomputed. When another user did it, the purchaser gets a bell notice of type `p2p_rfq_awards_cleared` (`backend/app/modules/p2p/routes/rfq_handoff.py:136`, `backend/app/modules/p2p/routes/rfq_handoff.py:137`, `backend/app/modules/p2p/routes/rfq_handoff.py:140`, `backend/app/modules/p2p/rfq_reopen.py:256`). The detail page offers the button only for a locked RFQ with awards and no vendor with Accounts; once awards are saved, the invited-vendor actions and the line-quotes link are shown but unclickable until Back to quotes is used (`frontend/src/app/dashboard/p2p/rfq/[id]/page.tsx:231`, `frontend/src/app/dashboard/p2p/rfq/[id]/page.tsx:623`).

### 4.11 Ask to reopen (take a vendor back from Accounts)

After a vendor is with Accounts, its awards cannot change. A reopen request, decided on the approval engine, takes the vendor back.

Who may ask (`backend/app/modules/p2p/rfq_reopen.py:114`): the RFQ's purchaser or a person who may work all lines, with `p2p:rfq.reopen:create`; or Accounts, meaning a person with `p2p:purchase_orders:edit`. Everyone else gets 403 "Only the RFQ's purchaser (with 'Ask to reopen after Send to Accounts' on R.F.Q), the Purchase head, or Accounts (Edit on Procurement > Purchase Orders) can ask to take a vendor back from Accounts. ..." (`backend/app/modules/p2p/rfq_reopen.py:128`). The route itself needs `p2p:rfq:view` (`backend/app/modules/p2p/routes/rfq_handoff.py:174`).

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
| The RFQ's purchaser is missing or inactive | 409 | `backend/app/modules/p2p/rfq_reopen.py:162` |
| The workflow `p2p.rfq_reopen` is switched off | 409 "The approval 'RFQ reopen after Send to Accounts' is switched off ... Ask an admin to switch it on in Organization > Approval Workflows." | `backend/app/modules/p2p/rfq_reopen.py:166` |
| The only Accounts user is the RFQ's purchaser, or the asker is both the purchaser and an Accounts user | 409. The first message still sends the reader to "Procurement > Settings (gear) > Accounts users (make the PO)", a setting that is no longer read (section 9) | `backend/app/modules/p2p/rfq_reopen.py:175`, `backend/app/modules/p2p/rfq_reopen.py:179` |
| The approval engine finds nobody to approve | 409 | `backend/app/modules/p2p/rfq_reopen.py:196` |

When the request is approved, under the requisition lock the code (`backend/app/modules/p2p/rfq_reopen.py:291`):

1. re-runs the blockers (a GRN or bill may have been booked since the request);
2. sets each live PO of the vendor to `cancelled` and cancels its approval request;
3. returns a Before-PO receipt behind such a PO to waiting for a PO;
4. clears the vendor's awards, and sets `withdrawn_at` and `withdrawn_reason` on the hand-off;
5. recomputes the RFQ stage and the requisition status;
6. notifies the asker, the purchaser, the requisition's requester and the Accounts users (type `p2p_rfq_reopen_decided`); the Directors (the users flagged `is_partner`; the flag keeps its old name) get a bell notice (type `p2p_po_cancelled_after_approval`) when a fully approved PO was cancelled. When a PO has a Tally number the notice tells the reader to cancel it in Tally too.

(`backend/app/modules/p2p/rfq_reopen.py:297`, `backend/app/modules/p2p/rfq_reopen.py:303`, `backend/app/modules/p2p/rfq_reopen.py:306`, `backend/app/modules/p2p/rfq_reopen.py:312`, `backend/app/modules/p2p/rfq_reopen.py:323`, `backend/app/modules/p2p/rfq_reopen.py:329`, `backend/app/modules/p2p/rfq_reopen.py:334`, `backend/app/modules/p2p/rfq_reopen.py:327`.) A rejection, return or withdrawal leaves the vendor with Accounts and clears the link between the request and the hand-offs (`backend/app/modules/p2p/rfq_reopen.py:276`, `backend/app/modules/p2p/rfq_reopen.py:281`).

Only the person who asked can withdraw a pending request (403 otherwise) (`backend/app/modules/p2p/rfq_reopen.py:213`). While a request is pending, the detail page tells the reader that Accounts cannot upload, move or close the PO of that vendor (`frontend/src/app/dashboard/p2p/rfq/[id]/page.tsx:342`). The Ask to reopen dialog says, before a PO exists, that Accounts stop making the PO, and, once a PO exists, that the PO is cancelled and must be cancelled in Tally too; its button stays clickable and a click on an incomplete form says what is missing (`frontend/src/components/p2p/ReopenRequestDialog.tsx:1`).

### 4.12 Other RFQ routes

| Route | Permission and behaviour | Source |
|---|---|---|
| `PATCH /p2p/rfqs/{id}/attachments/{attachment_id}` | `p2p:rfq:edit` and `p2p:rfq.vendor_quotes:edit`, and the lock rule (draft, or admin). Changes the vendor name, contact or vendor of a legacy quotation file. A vendor taken from the master must be `active` (400), and its name then comes from the master. The contact (phone, else email) also comes from the master, unless the request sends a contact. 404 "Attachment not found" | `backend/app/modules/p2p/routes/rfq.py:697`, `backend/app/modules/p2p/routes/rfq.py:705`, `backend/app/modules/p2p/routes/rfq.py:706`, `backend/app/modules/p2p/routes/rfq.py:707`, `backend/app/modules/p2p/routes/rfq.py:713`, `backend/app/modules/p2p/routes/rfq.py:714`, `backend/app/modules/p2p/routes/rfq.py:715`, `backend/app/modules/p2p/routes/rfq.py:710` |
| `GET /p2p/rfqs/{id}/attachments/{attachment_id}/preview` | `p2p:rfq:view` and `p2p:rfq.vendor_quotes:view`; the RFQ must be readable by the user (people copied and Accounts PO makers included). Returns a short-lived viewer link (`getUrl`). 404 "This file is no longer on the R.F.Q — refresh the page to see its current files."; 503 when SharePoint is not configured | `backend/app/modules/p2p/routes/rfq.py:763`, `backend/app/modules/p2p/routes/rfq.py:771`, `backend/app/modules/p2p/routes/rfq.py:773`, `backend/app/modules/p2p/routes/rfq.py:777`, `backend/app/modules/p2p/routes/rfq.py:786` |
| `GET /p2p/rfqs/{id}/attachments/{attachment_id}/content` | Same checks. Returns the file bytes; the content type and file name come from the stored file name, not from the uploader | `backend/app/modules/p2p/routes/rfq.py:789`, `backend/app/modules/p2p/routes/rfq.py:801`, `backend/app/modules/p2p/routes/rfq.py:803` |
| `GET /p2p/rfqs/{id}/vendor-quotations` | `p2p:rfq:view` and `p2p:rfq.vendor_quotes:view`. Read-only list of the quotations on the RFQ (older rows and line quotations); prices masked by the R.F.Q switch | `backend/app/modules/p2p/routes/rfq.py:926`, `backend/app/modules/p2p/routes/rfq.py:934`, `backend/app/modules/p2p/routes/rfq.py:937` |
| `GET /p2p/rfqs/{id}/line-quotations/{vq_id}/files` | `p2p:rfq:view` and `p2p:rfq.vendor_quotes:view`; RFQ readable by the user. Lists the files attached to that quote. 404 "That quotation isn't on this RFQ — refresh the page." | `backend/app/modules/p2p/routes/rfq_invites.py:298`, `backend/app/modules/p2p/routes/rfq_invites.py:300`, `backend/app/modules/p2p/routes/rfq_invites.py:294` |
| `GET /p2p/rfqs/{id}/reopen-requests` | `p2p:rfq:view`; RFQ readable by the user (without the copied-person route). Lists the reopen requests of the RFQ, newest first | `backend/app/modules/p2p/routes/rfq_handoff.py:164`, `backend/app/modules/p2p/routes/rfq_handoff.py:166`, `backend/app/modules/p2p/routes/rfq_handoff.py:168` |

### 4.13 Admin edit of a locked RFQ (route only)

The header update route still lets an admin change the commercial terms of a locked RFQ; the audit action is `admin_edited` after Submit and `updated` on a draft (`backend/app/modules/p2p/routes/rfq.py:609`, `backend/app/modules/p2p/routes/rfq.py:610`). The portal screen for it, "Admin Edit", was removed: the detail page holds only a comment saying so, and a search of `frontend/src` finds no other caller of `rfqApi.update` than the Raise RFQ form (`frontend/src/app/dashboard/p2p/rfq/[id]/page.tsx:189`, `frontend/src/app/dashboard/p2p/rfq/new/page.tsx:259`).

### 4.14 Revert awards (admin)

An admin can take the awards of an RFQ back at any stage, with no approval. The route is `POST /p2p/rfqs/{id}/admin-revert-awards`; it needs `p2p:rfq:view` and then the function checks that the user is an admin, otherwise 403 "Only a portal admin can revert awards after they are saved or sent to Accounts. ..." (`backend/app/modules/p2p/routes/rfq_handoff.py:149`, `backend/app/modules/p2p/rfq_reopen.py:368`). It runs under the requisition lock. The detail page shows the button "Revert awards (admin)" to a user whose role is `admin`, on a locked RFQ that has saved awards or a vendor with Accounts, and opens the sheet "Revert awards (admin)" with the vendors to revert and a reason (`frontend/src/app/dashboard/p2p/rfq/[id]/page.tsx:651`, `frontend/src/components/p2p/AdminRevertAwardsDialog.tsx:58`).

| Check | HTTP | Source |
|---|---|---|
| Reason of at least 10 characters (`MIN_REASON`) | 422 | `backend/app/modules/p2p/rfq_reopen.py:43`, `backend/app/modules/p2p/rfq_reopen.py:383` |
| RFQ is still a draft | 409 | `backend/app/modules/p2p/rfq_reopen.py:387` |
| A picked quote is not on the RFQ | 422 | `backend/app/modules/p2p/rfq_reopen.py:392` |
| Nothing is awarded and nothing is with Accounts for the picked vendors | 409 | `backend/app/modules/p2p/rfq_reopen.py:402` |
| Goods received, vendor bill, service entry, payment, bank guarantee, Before-PO receipt, landed-cost voucher or an amendment waiting for approval is booked on a live PO of the vendor | 409 (same text as in 4.11: Accounts close the PO with a short-close instead) | `backend/app/modules/p2p/rfq_reopen.py:410`, `backend/app/modules/p2p/rfq_reopen.py:87` |

When the checks pass, the function (`backend/app/modules/p2p/rfq_reopen.py:368`):

1. cancels a pending "Ask to reopen" request of the RFQ, because the admin's decision overtakes it;
2. sets every live PO behind the picked vendors to `cancelled` (both the POs Accounts made from a hand-off and the POs of an older RFQ whose lines point at the quote lines), cancels their approval requests and returns a Before-PO receipt behind such a PO to waiting for a PO;
3. withdraws the live hand-offs, with the reason "Awards reverted by <admin> (admin): <reason>";
4. clears the awards of the picked vendors;
5. recomputes the RFQ stage, which returns to `selection`, and the requisition status;
6. writes the audit row `awards_reverted_admin` on the RFQ and `po_cancelled_award_reverted` on the requisition for each cancelled PO;
7. notifies the RFQ's purchaser (type `p2p_rfq_awards_cleared`), the requisition's requester and the Accounts users (type `p2p_rfq_reopen_decided`), and the Directors (users flagged `is_partner`, type `p2p_po_cancelled_after_approval`, bell) when a fully approved PO was cancelled. When a PO has a Tally number the notice tells the reader to cancel it in Tally too.

(`backend/app/modules/p2p/rfq_reopen.py:414`, `backend/app/modules/p2p/rfq_reopen.py:428`, `backend/app/modules/p2p/rfq_reopen.py:436`, `backend/app/modules/p2p/rfq_reopen.py:441`, `backend/app/modules/p2p/rfq_reopen.py:449`, `backend/app/modules/p2p/rfq_reopen.py:451`, `backend/app/modules/p2p/rfq_reopen.py:453`, `backend/app/modules/p2p/rfq_reopen.py:456`, `backend/app/modules/p2p/rfq_reopen.py:461`.) The purchaser can then record quotes, invite another vendor and award again.

## 5. Who can do what

Permission ids have the form `module:tab:action` for tabs and `module:tab.feature:action` for features (`backend/app/core/permissions.py:90`, `backend/app/core/permissions.py:118`). The tab `rfq` is labelled "R.F.Q" and has the actions view, create, edit, delete and export. The features `send_to_accounts` and `reopen` are labelled "Send to Accounts for PO" and "Ask to reopen after Send to Accounts for PO" in Role & Permissions (`backend/app/core/features/p2p.py:66`, `backend/app/core/features/p2p.py:68`) (`backend/app/core/permission_registry.py:102`). A feature action that a role never customised is inherited from a tab action: `vendor_quotes` view from view, create and edit from edit, delete from delete; `comparison` view from view, export from export; `award`, `send_to_accounts` view from view and edit from edit; `reopen` view from view and create from edit; `prices` view from view (`backend/app/core/features/p2p.py:59`, `backend/app/core/features/p2p.py:62`, `backend/app/core/features/p2p.py:64`, `backend/app/core/features/p2p.py:66`, `backend/app/core/features/p2p.py:68`, `backend/app/core/features/p2p.py:71`).

| Action | Permission | Record rule and data scope | Source |
|---|---|---|---|
| List RFQs | `p2p:rfq:view` | Procurement data scope: own = who started it, assigned = the RFQ's purchaser. Another purchaser's RFQ appears only as number, status, purchaser and lines; quotes, files, vendors and terms are emptied, unless the reader may see all lines or approves the requisition | `backend/app/modules/p2p/routes/rfq.py:534`, `backend/app/modules/p2p/access.py:81`, `backend/app/modules/p2p/routes/rfq.py:555` |
| Open an RFQ | `p2p:rfq:view` | Data scope; or on GET routes a person copied on a submitted RFQ, or an Accounts PO maker once a vendor was sent to Accounts. Then `ensure_rfq_readable`: own purchaser, a person who may see all lines, a requisition approver, an Accounts PO maker or a copied person; otherwise 403 "This RFQ belongs to ... — only ... or the Purchase head can open its quotes." | `backend/app/modules/p2p/routes/rfq.py:93`, `backend/app/modules/p2p/routes/rfq.py:161` |
| Raise an RFQ | `p2p:rfq:create` | Requisition in the data scope; the purchaser's own lines, or any other purchaser's open line, which the RFQ takes over (4.1). An RFQ for another purchaser needs the Purchase head right | `backend/app/modules/p2p/routes/rfq.py:429`, `backend/app/modules/p2p/routes/rfq.py:437` |
| Change lines, header, CC list | `p2p:rfq:edit` | The RFQ's own purchaser, or a person who may work all lines (admin, or `p2p:purchase_requisitions.all_lines:edit`) | `backend/app/modules/p2p/routes/rfq.py:132`, `backend/app/modules/p2p/po_split.py:65` |
| Submit | `p2p:rfq:edit` | Own purchaser or head | `backend/app/modules/p2p/routes/rfq.py:812` |
| Invites (save, add, send, resend, remind) | `p2p:rfq:edit` | Own purchaser or head | `backend/app/modules/p2p/routes/rfq_invites.py:211`, `backend/app/modules/p2p/routes/rfq_invites.py:235` |
| See invites | `p2p:rfq:view` | As "Open an RFQ" | `backend/app/modules/p2p/routes/rfq_invites.py:204` |
| See quotes | `p2p:rfq:view` and `p2p:rfq.vendor_quotes:view` | As "Open an RFQ" | `backend/app/modules/p2p/routes/mm_quotations.py:163` |
| Record or change a quote, attach quote files | `p2p:rfq:edit` and `p2p:rfq.vendor_quotes:create` (record, files) or `:edit` (change) | Own purchaser or head | `backend/app/modules/p2p/routes/mm_quotations.py:172`, `backend/app/modules/p2p/routes/mm_quotations.py:196` |
| See the comparison | `p2p:rfq:view` and `p2p:rfq.comparison:view` | As "Open an RFQ" | `backend/app/modules/p2p/routes/mm_quotations.py:219` |
| Export the comparison | `p2p:rfq:export`, `p2p:rfq.comparison:export`, prices visible on R.F.Q | As "Open an RFQ" without the copied-person route | `backend/app/modules/p2p/routes/mm_quotations.py:227`, `backend/app/modules/p2p/routes/mm_quotations.py:236` |
| Award, split award, Back to quotes | `p2p:rfq:edit` and `p2p:rfq.award:edit` | Own purchaser or head | `backend/app/modules/p2p/routes/mm_quotations.py:268`, `backend/app/modules/p2p/routes/rfq_handoff.py:99` |
| Revert awards (admin) | `p2p:rfq:view`, then the user must be an admin | Any stage; no approval | `backend/app/modules/p2p/routes/rfq_handoff.py:149`, `backend/app/modules/p2p/rfq_reopen.py:378` |
| Preview the RFQ email | `p2p:rfq:create` | Requisition in the data scope | `backend/app/modules/p2p/routes/rfq_invites.py:156` |
| Preview Send to Accounts | `p2p:rfq:view` and `p2p:rfq.send_to_accounts:view` | RFQ readable by the user | `backend/app/modules/p2p/routes/rfq_handoff.py:41` |
| Send to Accounts for PO, Resend mail | `p2p:rfq:edit` and `p2p:rfq.send_to_accounts:edit` | Own purchaser or head | `backend/app/modules/p2p/routes/rfq_handoff.py:50`, `backend/app/modules/p2p/routes/rfq_handoff.py:82` |
| Ask to reopen | `p2p:rfq:view`, then `p2p:rfq.reopen:create` as purchaser or head, or `p2p:purchase_orders:edit` as Accounts | See 4.11 | `backend/app/modules/p2p/rfq_reopen.py:114` |
| Withdraw a reopen request | `p2p:rfq:view` | Only the person who asked | `backend/app/modules/p2p/rfq_reopen.py:213` |
| Delete a vendor quotation file (older RFQs) | `p2p:rfq:view`, `p2p:rfq.vendor_quotes:delete`, then the company delete rule: `p2p:rfq:delete` and a file you uploaded yourself (admins any) | RFQ draft, or admin | `backend/app/modules/p2p/routes/rfq.py:748`, `backend/app/modules/p2p/routes/rfq.py:750`, `backend/app/modules/p2p/routes/rfq.py:757` |

Purchaser-related terms (`backend/app/modules/p2p/po_split.py`): a person who may work all lines (the Purchase head) is an admin or holds `p2p:purchase_requisitions.all_lines:edit` (`backend/app/modules/p2p/po_split.py:65`). A person who may see all lines is the head, a purchaser (Purchase Desk tab plus `p2p:rfq:create`) or holds `p2p:purchase_requisitions.all_lines:view` (`backend/app/modules/p2p/po_split.py:86`).

The error text of the record rule for an RFQ that belongs to another purchaser is "This RFQ belongs to <name>. Only <name> or the Purchase head can <action> it - ask <name>, or ask the Purchase head to move the lines to you." (`backend/app/modules/p2p/routes/rfq.py:142`).

## 6. Approvals

| Document | Approval type | Approver | Source |
|---|---|---|---|
| Reopen request (take a vendor back from Accounts) | `p2p.rfq_reopen`, labelled "RFQ reopen after Send to Accounts" | Default stages in the approval type: "Accounts" (the Accounts users), then "RFQ purchaser" (`backend/app/modules/p2p/rfq_reopen.py:487`). The stored default workflow names its first stage "Accounts users (make the PO)" (`backend/app/modules/p2p/default_access.py:271`, `backend/app/modules/p2p/default_access.py:272`). The person who asks is one of the two parties, so that stage is skipped. A stage with no approver is skipped. Self-approval is not allowed. A comment is required on approval | `backend/app/modules/p2p/rfq_reopen.py:471`, `backend/app/modules/p2p/rfq_reopen.py:485`, `backend/app/modules/p2p/rfq_reopen.py:489` |

The RFQ itself, its quotes and its awards have no approval step in the code. The purchase order that follows is approved in the purchase order process. See the [approval types reference](../../03-reference/approval-types.md). The reopen workflow can be switched off in Organization; the code refuses requests while it is off (`backend/app/modules/p2p/rfq_reopen.py:167`). Which setting the live system has is not known from the code.

## 7. Numbering and generated documents

| Item | Format | Source |
|---|---|---|
| RFQ number | `RFQ-<year>-<4 digits>`, for example the pattern `RFQ-2026-0001`. The sequence restarts every calendar year. A database lock per prefix prevents two requests getting the same number | `backend/app/modules/p2p/service.py:62`, `backend/app/modules/p2p/service.py:14` |
| Requisition header summary | The RFQ numbers of the requisition, comma separated, at most 100 characters | `backend/app/modules/p2p/routes/rfq.py:885` |
| RFQ email to a vendor | HTML email, subject "Request for Quotation — Premnath Engineering Works (quote by <date>)" or the purchaser's own subject, always carrying the RFQ number | `backend/app/modules/p2p/rfq_mail.py:53`, `backend/app/modules/p2p/rfq_mail.py:64` |
| Mail to Accounts | HTML email, subject "RFQ <number>: make the PO for <vendor> (<requisition>)" | `backend/app/modules/p2p/rfq_handoff.py:655` |
| Comparison export | Excel file `<rfq number>_comparison.xlsx` | `backend/app/modules/p2p/routes/mm_quotations.py:256` |

The code generates no RFQ PDF or Word document.

## 8. Rules and limits

| Rule | Source |
|---|---|
| One RFQ belongs to one requisition, one purchaser and an explicit set of requisition lines | `backend/app/modules/p2p/models/rfq.py:46`, `backend/app/modules/p2p/routes/rfq.py:459` |
| A line can be an active line of only one non-cancelled RFQ of the requisition at a time | `backend/app/modules/p2p/routes/rfq.py:294` |
| A purchaser's open draft on a requisition is reused, so a retried call never leaves a second draft | `backend/app/modules/p2p/routes/rfq.py:446` |
| After Submit, the lines of an RFQ are fixed; only the Purchase head moves a line to another purchaser | `backend/app/modules/p2p/routes/rfq.py:503` |
| Requisition changes (RFQ, quote, award, send, upload) run under a row lock without waiting; a concurrent change gives 409 asking to retry | `backend/app/modules/p2p/po_split.py:104` |
| The RFQ list returns 200 rows by default and at most 1000 (`limit` 1 to 1000), and omits Before-PO RFQs unless a requisition is named | `backend/app/modules/p2p/routes/rfq.py:532`, `backend/app/modules/p2p/routes/rfq.py:543` |
| The Late delivery clause is no longer asked at Submit; an older RFQ keeps the one it has | `backend/app/modules/p2p/routes/rfq.py:854` |
| Only vendors with status `active` can be invited, quoted, or sent to Accounts | `backend/app/modules/p2p/routes/rfq_invites.py:73`, `backend/app/modules/p2p/routes/mm_quotations.py:91`, `backend/app/modules/p2p/rfq_handoff.py:532` |
| Prices are blanked in responses for a user without the R.F.Q Prices switch, unless the user holds Edit on R.F.Q | `backend/app/modules/p2p/pricing.py:37`, `backend/app/modules/p2p/pricing.py:41`, `backend/app/modules/p2p/pricing.py:100` |
| Attachment upload needs SharePoint: 503 "SharePoint site is not configured" | `backend/app/modules/p2p/routes/rfq.py:663` |
| Deleting a vendor-quotation file (older RFQs) follows the company delete rule | `backend/app/modules/p2p/routes/rfq.py:757` |

## 9. Not built or switched off

| Item | What the code shows | Source |
|---|---|---|
| Header-level quote steps, technical evaluation, commercial evaluation, select vendor quotation | Retired. The routes answer HTTP 410 "This step was replaced by line quotations and the quotation comparison (award per line). Record quotes on the RFQ's Quotations tab." Old rows keep their data | `backend/app/modules/p2p/routes/rfq.py:911`, `backend/app/modules/p2p/routes/rfq.py:921`, `backend/app/modules/p2p/routes/rfq.py:945`, `backend/app/modules/p2p/routes/rfq.py:965` |
| Technical status `disqualified` and commercial status `rejected` | Still used in the ranking, but the routes that set them answer 410, so only older rows can hold them | `backend/app/modules/p2p/quotation_compare.py:37`, `backend/app/modules/p2p/quotation_compare.py:39` |
| Legacy L1-L4 quotation files | The upload route exists; the frontend has an API method but no caller. The detail page still shows such files for an RFQ with no invites | `backend/app/modules/p2p/routes/rfq.py:642`, `frontend/src/lib/api.ts:1807`, `frontend/src/app/dashboard/p2p/rfq/[id]/page.tsx:519` |
| Purchaser's own PO upload for an RFQ with a stage | Refused with 409 "From now on the PO of an RFQ is made by Accounts: ..."; only RFQs with stage NULL take it | `backend/app/modules/p2p/routes/rfq.py:1207` |
| RFQ status `cancelled` | A label and some filters exist; no code in `backend/app/modules/p2p` sets the value, and the model lists only `draft` and `locked` | `backend/app/modules/p2p/models/rfq.py:18`, `frontend/src/app/dashboard/p2p/rfq/[id]/page.tsx:42` |
| Delete or discard an RFQ | No delete route for an RFQ exists in `backend/app/modules/p2p/routes/rfq.py`; the only delete route there removes a quotation file. The submit error text still says "or discard the RFQ" | `backend/app/modules/p2p/routes/rfq.py:743`, `backend/app/modules/p2p/routes/rfq.py:821` |
| Vendor sign-in or vendor upload page | The code has no vendor-facing portal. A search for `vendor_portal`, `vendor_token` and `vendor_access` in `backend/app` and `frontend/src` found no match. Vendors only receive and answer email | Search result; the vendor email and its reply footer are in `backend/app/modules/p2p/rfq_mail.py:73`, `backend/app/modules/p2p/rfq_mail.py:97` |
| RFQ PDF or Word document | Not generated | section 7 |
| Admin Edit and Change who is copied (screens) | Removed from the RFQ detail page. The routes behind them still exist: the header update for a locked RFQ and `PUT /p2p/rfqs/{id}/notify-people`; the frontend keeps the unused `NotifyPeopleSheet` component and `setNotifyPeople` method | `frontend/src/app/dashboard/p2p/rfq/[id]/page.tsx:189`, `frontend/src/app/dashboard/p2p/rfq/[id]/page.tsx:396`, `frontend/src/components/p2p/NotifyPeopleField.tsx:80`, `frontend/src/lib/api.ts:1914`, `backend/app/modules/p2p/routes/rfq.py:618` |
| Setting "Accounts users (make the PO)" | Removed; the old row is no longer read. Accounts users now come from the tick "Accounts: make the PO". Three texts still name the removed setting: the mail-failure text of the Accounts mail, the reopen error for a single Accounts user, and the reopen error when no approver is found | `backend/app/modules/p2p/settings.py:28`, `backend/app/modules/p2p/rfq_handoff.py:714`, `backend/app/modules/p2p/rfq_reopen.py:178`, `backend/app/modules/p2p/rfq_reopen.py:198` |
| Unused helpers | `line_l1` in the comparison module, `quote_due_default` in the RFQ mail module, `_receiving_from_pr` in the quotation routes and `can_claim_line` in `po_split` are defined; a search of `backend/app` outside the tests found no caller | `backend/app/modules/p2p/quotation_compare.py:150`, `backend/app/modules/p2p/rfq_mail.py:203`, `backend/app/modules/p2p/routes/mm_quotations.py:449` |

Known inconsistencies: the comparison page shows the button "Open requisition to upload PO →" after awards are saved (`frontend/src/app/dashboard/p2p/rfq/[id]/comparison/page.tsx:384`). For an RFQ with a stage the upload route answers 409 (`backend/app/modules/p2p/routes/rfq.py:1207`), because Accounts uploads the PO after Send to Accounts. Also, the module comment of `rfq_notify_people.py` says the CC people are never copied on the vendor mail, while the vendor mail puts them in CC (4.5).

## Open questions

1. Reminder timing. The job runs at 09:00 Asia/Kolkata and reminds vendors one day before the quote-by date. Looked at `backend/app/tasks/rfq_reminders.py` and `backend/app/main.py`. The code does not show whether the owner expects a reminder on the quote-by date itself.
2. Older RFQs with stage NULL. The code keeps a separate path for them (purchaser uploads the PO). Looked at `backend/app/modules/p2p/routes/rfq.py` and `backend/app/modules/p2p/rfq_handoff.py`. The code cannot tell whether any such RFQ is still open in the live system.
3. Single-quotation reason for emailed RFQs. The Raise RFQ page copies the reason into `comments` as well (`frontend/src/app/dashboard/p2p/rfq/new/page.tsx:261`). The code does not say whether this duplicate is intended.
4. Quote-file upload on an RFQ that is not locked. The upload route does not check the RFQ status (`backend/app/modules/p2p/routes/rfq_invites.py:307`). The code does not say whether this is intended.
5. Live setting of the reopen workflow and which roles hold the tick "Accounts: make the PO". The workflow is active by default and no role holds the tick by default in the code read (`backend/app/modules/p2p/rfq_reopen.py:166`, `backend/app/modules/p2p/rfq_handoff.py:94`). Which values the live system holds cannot be read from the code.
6. Mail to Accounts for a new vendor still says to click "Papers checked" although the step is not required (`backend/app/modules/p2p/rfq_handoff.py:662`, `backend/app/modules/p2p/rfq_handoff.py:86`). The code does not say whether the sentence should go.
