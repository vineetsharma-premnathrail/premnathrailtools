---
doc_id: ERP-SRS-P2P-001
title: Procurement (P2P): requirements (SRS)
category: Requirements
status: Draft
version: 1.0
owner: Vineet Sharma (Project Lead)
audience: Product owner, analysts, developers, testers
last_verified: 2026-11-25
review_cycle: Monthly
---

# Procurement (P2P): requirements

## 1. Introduction
Scope: requisition to goods receipt and returns inside Procurement. Vendor master requirements are in [vendor requirements](../vendor/requirements.md). Invoice matching belongs to Finance. Terms are in the [glossary](../../00-overview/glossary.md). "Buyer" means a user who works requisition lines into RFQs and POs. "Purchase head" means a user with the feature `all_lines` (All buyers' lines). Each requirement was read from code on 2026-11-25; the last column names the file. Tests named in section 6 were not run.

## 2. Functional requirements
| ID | Requirement | Priority | Source | Verified in |
|---|---|---|---|---|
| FR-P2P-001 | The system shall let a user raise a requisition by choosing a Purpose first (Project, Service, New development, Department running cost, Asset / capital purchase, Store stock refill); the purpose decides the allowed categories, requirement types, item types and line project mode. | Must | Owner 2026-10-23 | `p2p/purpose.py`, `routes/p2p_requests.py` `create_p2p_request` |
| FR-P2P-002 | The system shall carry what the requisition is charged to (project, service machine project, R&D project with its internal order, department, asset internal order, stock) and number it `P2P-YYYY-NNNN`. | Must | Owner 2026-10-23, 2026-10-27 | `purpose.py`, `service.py` |
| FR-P2P-003 | Each requisition line shall be an Item Master item (`store_item_id`) or, for now, a typed line that Store links to an item on the GRN. | Must | Owner 2026-10-11, 2026-11-18 | `item_link.py`, `schemas/p2p_request.py` |
| FR-P2P-004 | The system shall save a requisition as a private draft, allow edit until an RFQ is raised, and allow discard of a draft only. | Must | Owner 2026-10-13 | `p2p_requests.py` `edit_p2p_request`, `discard_draft` |
| FR-P2P-005 | A requester shall be able to name people to notify; they get a bell notice and may open the requisition read only. | Should | Owner 2026-11-23 | `pr_notify_people.py`, `access.py` `notified_expr` |
| FR-P2P-006 | The system shall send a submitted requisition and each submitted PO through the central approval engine, and approve at once when the workflow is off. | Must | Owner 2026-10-08 | `approvals.py` `submit_pr`, `submit_po` |
| FR-P2P-007 | An approver shall approve, reject, or return for changes; a comment is mandatory on approve and a reason on reject. | Must | Owner 2026-09-30 | `approvals.py` (`comment_required_on_approve`), `p2p_requests.py` `reject_p2p_request` |
| FR-P2P-008 | After approval the system shall re-check store stock per line, route out-of-stock lines to procurement, and wait for a person to issue in-stock lines. | Must | Owner 2026-09 | `p2p_requests.py` `_route_lines_on_approval` |
| FR-P2P-009 | The system shall let an authorised person issue a line (whole or part) from store stock, creating a material issue; a partial issue splits the line and a fully issued requisition closes by itself. | Must | Owner 2026-09 | `issue_item_from_stock`, `po_split._rollup_without_pos` |
| FR-P2P-010 | A buyer shall raise one RFQ per requisition and buyer for chosen lines; one line is on one live RFQ of a buyer at a time. | Must | Owner 2026-10-31 | `routes/rfq.py` `create_rfq` |
| FR-P2P-011 | The buyer shall invite vendors by email with a quote-by date, resend, remind, and add vendors after the RFQ went out; a daily job reminds vendors one day before the date. | Should | Owner 2026-11 | `routes/rfq_invites.py`, `tasks/rfq_reminders.py` |
| FR-P2P-012 | The buyer shall record each vendor's quote per line, replace it until a PO uses it, and attach the vendor's file. | Must | Owner 2026-10-31 | `routes/mm_quotations.py` |
| FR-P2P-013 | The system shall show a comparison (lines by vendors, landed cost, lowest quote L1 per line) with Excel export. | Should | Owner 2026-10-31 | `quotation_compare.py`, `mm_quotations.py` |
| FR-P2P-014 | The buyer shall award each line by quantity, split across vendors; a vendor that is not L1 needs a written reason of at least 5 characters. | Must | Owner 2026-10-31 | `mm_quotations.py` `award_lines` |
| FR-P2P-015 | The buyer shall upload the PO made in Tally with one vendor, ship-to store, Tally number, PDF and per line quantity, unit price and GST %; the PO goes straight into approval. | Must | Owner 2026-10-27, 2026-10-30 | `rfq.py` `upload_po` |
| FR-P2P-016 | The system shall refuse a PO to a vendor that is not Active in the vendor master and to a vendor Quality has blocked for the item. | Must | Owner 2026-10 | `rfq.py` `_ensure_vendor_can_get_po`, `supplier_quality.ensure_po_allowed` |
| FR-P2P-017 | A PO returned for changes shall go back to draft; a draft shall be discardable with a reason of at least 5 characters, freeing its quantity and its Tally number. | Must | Owner 2026-10-31 | `rfq.py` `discard_po_draft`, `approvals._split_po_decided` |
| FR-P2P-018 | A released PO shall change only by an amendment (quantity, price, tax, delivery date, new or deleted lines, header terms) approved on the engine, with floors for received and invoiced quantity. | Must | Owner 2026-10 | `po_amendments.py` |
| FR-P2P-019 | One requisition shall support several POs; quantity ordered per line across live POs shall never exceed what is left to buy. | Must | Owner 2026-10-31 | `po_split.ensure_qty_fits` |
| FR-P2P-020 | The system shall record a goods receipt only against a PO that is released, never above the outstanding quantity, and post stock by `store_item_id`. | Must | ERP review C-04, C-21 | `routes/goods_receipts.py` |
| FR-P2P-021 | Items flagged "Quality check on receipt" shall go to Quality stock with an incoming inspection lot; all other stock items shall go to Free stock and the GRN completes on save. | Must | Owner 2026-11-03 | `goods_receipts.py` (`needs_inspection_on_receipt`), `quality/services/lots.py` |
| FR-P2P-022 | Store shall be able to record goods that arrive before a PO (Before PO receipt); the PO made later settles that quantity without posting twice. | Must | Owner 2026-11-06 | `pre_po.py`, `grn_posting.py` |
| FR-P2P-023 | The system shall let a user reverse a wrongly entered GRN (untouched downstream only) and return goods to a vendor (reason, debit note, replacement owed). | Must | Owner 2026-10 | `goods_receipts.py` `reverse_goods_receipt`, `routes/vendor_returns.py` |
| FR-P2P-024 | A service line shall be received by a service entry sheet (draft, accepted, cancelled), never through a GRN. | Must | Owner 2026-10 | `routes/service_entries.py` |
| FR-P2P-025 | Delivery costs (freight, packing, insurance, customs, clearing, other) shall load into stock value either as planned PO charges or as a landed-cost voucher billed later. | Should | Owner 2026-10 | `landed_cost.py` |
| FR-P2P-026 | A buyer or the purchase head shall short-close the not-yet-ordered quantity of a line with a reason; Purchase shall close a received requisition or short-close a part-received one with a reason. | Must | Owner 2026-10-31 | `routes/pr_lines.py`, `p2p_requests.py` `close_p2p_request` |
| FR-P2P-027 | The system shall let the requester or a permitted person cancel a requisition, cancelling its draft and approved POs when nothing is received, and refuse while a PO is in approval or part received. | Must | ERP review C-43 | `p2p_requests.py` `cancel_p2p_request` |
| FR-P2P-028 | The requester shall see a tracker per line (stock decision, buyer, RFQ, PO, PO approval, GRN) without money. | Should | Owner 2026-10-31 | `pr_lines.py` `get_tracker`, `line_progress.py` |
| FR-P2P-029 | A buyer shall see My Lines: lines to quote, order or chase, filterable by state, urgent and overdue, with the purchase head able to see all buyers' and unassigned lines. | Should | Owner 2026-10-31, 2026-11-18 | `routes/my_lines.py` |
| FR-P2P-030 | The system shall track every PO's true stage (Draft, In approval, With vendor, Partly received, Received, Short-closed, Closed, Cancelled), list open PO items, show PO history per line, and remind the buyer daily of overdue POs. | Should | Owner 2026-11 | `po_tracking.py`, `routes/po_reports.py`, `tasks/po_overdue_reminders.py` |
| FR-P2P-031 | The system shall keep item rates per vendor and item, update them when a PO is released or an amendment approved, and show price history and approved vendors per item. | Should | Owner 2026-10-14 | `info_records.py`, `routes/info_records.py` |
| FR-P2P-032 | The system shall export and import requisitions (one row per line; rows with one `pr_ref` make one requisition through the same path as the form). | Could | Owner 2026-10 | `routes/pr_transfer.py` |
| FR-P2P-033 | The system shall give a M.I.S summary and Excel export to authorised users. | Could | Owner 2026-09 | `routes/mis.py` |

## 3. Business rules
| ID | Rule | Enforced by |
|---|---|---|
| BR-P2P-001 | Requisition status is a roll-up from RFQs and POs after approval; only `is_procurement_open` may gate on it. | `po_split.py` |
| BR-P2P-002 | A requisition can be edited only until an RFQ, a live PO or a stock issue exists; a requisition raised from a service request is edited on the service request. | `p2p_requests._edit_block_reason` |
| BR-P2P-003 | `PATCH` on a requisition cannot name status, approver slots or project type; `PATCH` on a PO changes only expected delivery, delivery terms and its internal order. | `_PR_LOCKED_FIELDS`, `schemas/purchase_order.py` |
| BR-P2P-004 | A line to buy = quantity - issued from stock - short-closed; ordered quantity on live POs never exceeds it (409 with the amount left). | `po_split.ensure_qty_fits` |
| BR-P2P-005 | Section "Project head": for Project and Service purposes the form names a Project Head, used by the approval stage "Project head"; the server does not insist (mobile callers). | `p2p_requests._apply_project_head` |
| BR-P2P-006 | Overhead purposes (New development, Department, Asset, Store stock) make every line Inhouse. | `purpose.INHOUSE_ONLY` |
| BR-P2P-007 | An RFQ needs at least one line, a late delivery clause, and either invited vendors with a future quote-by date or an attached L1 quote with payment terms and lead time. Fewer vendors than the minimum setting needs a written reason. | `rfq.submit_rfq` |
| BR-P2P-008 | One RFQ belongs to one buyer and one requisition; a locked RFQ changes only by admin; a buyer cannot work another buyer's RFQ without `all_lines` edit. | `rfq.ensure_rfq_owner` |
| BR-P2P-009 | Awards add up to at most what is left to order plus what is already on POs; no award above the quoted quantity or below what a PO already took. | `award_lines` |
| BR-P2P-010 | Issue from store stock needs a comment, quantity not above the line, and (in code) the Store Manager named on the requisition or an admin. See open point OP-1. | `_check_can_issue` |
| BR-P2P-011 | A PO upload needs the Tally number (unique, up to 100 characters), a real PDF (size-limited), ship-to store, a unit price above 0 and a GST % (0 allowed) on every line. | `rfq.upload_po`, `_check_tally_pdf` |
| BR-P2P-012 | A department running-cost PO needs a cost centre (or internal order) before it goes for approval. | `purpose.check_po_charge` |
| BR-P2P-013 | PO approval: stage conditions include PO value, quantity above requisition, not-L1 vendor and single or limited quotation; the PO title shows these risks to the approver. | `approvals.po_risk_flags` |
| BR-P2P-014 | A PO rejection cancels only that PO and frees its quantity; a return puts only that PO back to draft; the requisition is never rejected by a PO decision. | `approvals._split_po_decided` |
| BR-P2P-015 | Goods can be received only against a released PO (its own approval complete), never on a closed requisition, never above the outstanding quantity. | `goods_receipts._po_approval_block_reason` |
| BR-P2P-016 | Inspection: accepted + rejected must equal received; Passed has no rejected, Failed no accepted, Partial needs both. | `goods_receipts.inspect_goods_receipt` |
| BR-P2P-017 | A GRN can be reversed only if it is not invoiced, not returned, and has no Quality lot; the reason is mandatory. | `reverse_goods_receipt` |
| BR-P2P-018 | A PO amendment cannot take quantity below received or invoiced, cannot change price or tax once invoiced, cannot delete a line with receipt, service entry or invoice. | `po_amendments._check_floors` |
| BR-P2P-019 | Short-close of a requisition needs a reason and no GRN awaiting inspection; the unreceived quantity is written off and no more goods can be received. | `close_p2p_request` |
| BR-P2P-020 | Prices, values and totals are blanked for users without the `prices` switch. | `p2p/pricing.py` |

## 4. Non-functional requirements
| ID | Category | Requirement |
|---|---|---|
| NFR-P2P-001 | Security | Every route has a permission check and a data-scope check, deny by default; a record outside scope answers 403 naming the scope. |
| NFR-P2P-002 | Security | Page links use signed record references; an edited link shows "Invalid link". |
| NFR-P2P-003 | Audit | Each state change writes an audit line on the requisition (`_write_audit`) or RFQ; a PO's Tally PDF is kept per audit step. |
| NFR-P2P-004 | Concurrency | RFQ submit, award, PO upload, reassign, short-close, close and amendments take the requisition row lock (`FOR UPDATE NOWAIT`); a second user gets a 409 with plain advice. No `await` sits between the lock and the commit. |
| NFR-P2P-005 | Concurrency | Number series use a Postgres advisory lock per prefix; the Tally number has a unique index. |
| NFR-P2P-006 | Reliability | Create forms use the Idempotency-Key middleware and drafts (platform rule); PO upload removes the stored PDF if the save fails. |
| NFR-P2P-007 | Usability | Errors give the reason and the fix. No SAP words in user-visible text. Popups close only through Cancel or X. |
| NFR-P2P-008 | Performance | Line progress, PO tracking and My Lines run in a fixed number of queries per batch (chunks of 200 to 500 ids). |
| NFR-P2P-009 | Integrity | PR, PO and GRN lines carry the item id; stock is posted against it, never matched by name. |
| NFR-P2P-010 | Notifications | Teams only for approvals and reminders; all else bell. |

## 5. Acceptance criteria
| Requirement | Given | When | Then |
|---|---|---|---|
| FR-P2P-001 | A user with Create on Purchase Requisitions | They submit without a Purpose | Refused: "Choose the purpose of this requisition - project, service, new development, department running cost, asset / capital purchase or store stock refill." |
| FR-P2P-006 | The PR workflow is on with two approvers | The requester submits | Status `submitted`; both approvers get a bell and Teams notice; last approval moves it to `approved` and runs the stock check |
| FR-P2P-006 | The PR workflow is off | The requester submits | Requisition is `approved` at once |
| FR-P2P-014 | A line of 100 NOS, two quotes | Buyer awards 60 to vendor A and 40 to vendor B (B is not L1, reason given) | Both awards saved; split proposal shows one PO per vendor |
| FR-P2P-015 | An RFQ with an award for vendor A | Buyer uploads the Tally PO with number, PDF, store, price and GST per line | PO built from awarded lines, status `issued`, goes to approval; an unpriced line is refused with "Enter a unit price for every line..." |
| FR-P2P-020 | A PO still in approval | Store opens a GRN for it | Refused: "PO '...' is still waiting for its approvers..." |
| FR-P2P-021 | Item without the Quality check flag | GRN saved | Stock in Free stock, GRN `completed`, requester told "the goods are in Free stock" |
| FR-P2P-021 | Item with the flag | GRN saved | Quality stock plus an incoming inspection lot; line `in_quality`; decision comes from the lot |
| FR-P2P-026 | Requisition `partially_received` | Purchase closes without a reason | Refused: "Only part of this order has been received. Give a reason to short-close it..." |
| FR-P2P-027 | A PO of the requisition is in approval | Requester cancels | Refused: ask a PO approver to reject it or the buyer to withdraw it |

## 6. Traceability
| Requirement | Workflow step | Screen / API | Test (file under `backend/app/tests/`) |
|---|---|---|---|
| FR-P2P-001 to 005 | Raise requisition (workflows 2.1) | New requisition; `POST /p2p/requests` | `test_p2p_pr_purpose.py`, `test_p2p_pr_purpose_item_types.py`, `test_p2p_pr_draft_edit.py`, `test_p2p_manual_pr_lines.py`, `test_p2p_pr_notify_people.py`, `test_p2p_purpose_rules.py` |
| FR-P2P-006, 007 | PR and PO approval (2.2) | Approvals; `/approve`, `/approve-po`, `/reject` | `test_p2p_central_approvals.py`, `test_p2p_approval_controls_nov.py`, `test_p2p_tick_decides.py` |
| FR-P2P-008, 009 | Stock check (2.3) | PR detail; `/items/{id}/issue-from-stock` | `test_p2p_requests.py`, `test_p2p_review_fixes.py` |
| FR-P2P-010 to 014 | RFQ, quotes, award (2.4) | R.F.Q; `/p2p/rfqs/...` | `test_p2p_multi_buyer_rfq.py`, `test_p2p_multi_buyer_fixes_rfq.py`, `test_p2p_rfq_email.py`, `test_mm_po_split_amend_quotes.py` |
| FR-P2P-015 to 019 | PO upload and approval (2.5), amendments (2.6) | Purchase Orders; `/upload-po`, `/purchase-orders/...` | `test_p2p_upload_po.py`, `test_p2p_tally_po_required.py`, `test_po_draft_quantity.py`, `test_mm_po_split_amend_quotes.py` |
| FR-P2P-020 to 025 | Receive (2.7) | Store GRN; `/p2p/goods-receipts`, `/vendor-returns`, service entries | `test_grn_quality_check_flag.py`, `test_p2p_multi_buyer_receiving.py`, `test_pre_po_receipts.py`, `test_pre_po_stock.py`, `test_p2p_vendor_returns.py`, `test_mm_grn_serials_bins.py` |
| FR-P2P-026, 027 | Close and cancel (2.8) | PR detail; `/close`, `/cancel`, line short-close | `test_p2p_pr_lines.py`, `test_p2p_multi_buyer_core.py` |
| FR-P2P-028 to 030 | Tracking (2.9) | Tracker, My Lines, PO Tracking | `test_p2p_pr_lines.py`, `test_p2p_po_tracking.py`, `test_p2p_line_buyers.py` |
| FR-P2P-031 to 033 | Rates, import, MIS | Item Rates, M.I.S Report | `test_p2p_settings_vendors.py`, `test_p2p_item_master_link.py` |

## 7. Control findings (ERP review) and their state in the code
Ids are from `docs/erp-review/05-summary-and-roadmap.md`, first recorded in the overview of 2026-10-07. State checked in code on 2026-11-25.
| ID | Control | State in code today | Detail |
|---|---|---|---|
| C-02 | No self-approval of PRs | **Waived by design on the PR, closed on the PO** | PR type allows self-approval and does not require distinct approvers (`approvals.py`, owner decision 2026-09-30). PO type forbids self-approval and requires distinct approvers. Service requisitions are created already `approved` (no PR approval). Whether the owner changed the 2026-10-07 "undecided" note: verify. |
| C-03 | No status overrides | Closed | PR `PATCH` refuses status and approver keys; PO `PATCH` is delivery fields only; the PR-less ad-hoc PO route and the legacy `create-po` route are gone (no such route in `backend/app/modules`); GRN checks the PO's own approval. |
| C-04 | Priced PO and real 3-way match | Closed on the PO side | Every uploaded line needs unit price above 0 and a GST %; PO value is derived from lines. Invoice match rules live in Finance and were not re-read; verify in [finance](../finance/overview.md). |
| C-14 | Notify PO approvers | Closed | The engine notifies approvers by bell and Teams; the PO email goes after commit. |
| C-15 | Access mismatch GRN | Mostly closed | GRN API needs the `store:grn` tick plus Procurement or Store module access (`_grn_tab`); pages sit under Store. verify: frontend gate. |
| C-21 | GRN stock integrity | Closed for name matching; one gap open | GRN lines post by `store_item_id`; typed PR lines are linked on the GRN first. A GRN may still be saved with no store (`store_location_id` optional in the schema); verify the outcome for stock lines. |
| C-30 | SR to PR integration | Partly open | A service request PR still skips PR approval (created `approved`) and, with buyer routing off, has no line buyer. |
| C-31 | Hard-coded buyers | Closed | The email map is gone; buyers come from Buyer responsibility, which is switched off (see overview section 9). |
| C-32 | Approval identity | Closed for new items | Engine steps carry approver and decider ids; old approval tables are read only history. |
| C-43 | Cancel cascade | Closed | Cancel from `po_approved` cancels the PO with the requisition, needs `purchase_orders:cancel` and a reason, and is refused when a GRN awaits inspection; refused in `po_raised` and when part received. |
| C-44 | Concurrency | Largely closed | The requisition row lock covers RFQ submit, award, upload, discard, send, reassign, short-close, close and amendments. verify: engine decide path for two approvers deciding at once. |
| - | Service PRs and issue from stock | **Gap, new** | Issue from stock requires the Store Manager "picked on the requisition" (`_check_can_issue` reads old `p2p_request_approvals`). No code writes those rows now (engine approvals), so for every new requisition only an admin can issue. Same for service PRs. Business effect: the permission text "only the PR's Store Manager or an admin" cannot be met by a Store Manager. See OP-1. |
| - | Legacy `create-po` path | Closed | Route removed. |
| - | PO approval segregation | Closed by default | PO type: `allow_self_approval=False`, `distinct_approvers=True`. An admin can edit stages; verify stored workflow flags on production. |
| - | Vendor master link | Partly open | PO vendor is picked from the master and checked for status Active, but `p2p_purchase_orders.vendor_id` is a plain integer (no foreign key). |
| - | Plant access | Partly open | GRN respects Store plant access; verify issue-from-stock. |
| - | Reminders | Closed for deliveries and RFQ | Daily PO overdue and RFQ quote reminders exist. No reminder for approvals that are waiting (engine escalation not checked here): verify. |

## Open points
- OP-1: issue from stock is blocked for non-admins on engine requisitions (see section 7). Needs a code decision: use the `fulfilment` feature tick plus Store Manager of the plant, or a Store Manager picker. Not a documentation fix.
- OP-2: confirm the test files listed in section 6 pass; they were not run (documentation task).
- OP-3: verify: that `FR-P2P-032` import still matches the form (typed lines).
- OP-4: verify: that stage names shown to users match the Approval workflows screen.

## Related documents
- [Overview](overview.md) · [Workflows](workflows.md) · [Inputs and outputs](io.md)
- [Permissions](../../12-reference/permissions.md) · [Approval types](../../12-reference/approval-types.md) · [API reference: p2p](../../12-reference/api/p2p.md) · [Database dictionary: p2p](../../12-reference/database/p2p.md)
