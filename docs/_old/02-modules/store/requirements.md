---
doc_id: ERP-SRS-STO-001
title: Store (inventory): requirements (SRS)
category: Requirements
status: Draft
version: 1.0
owner: Vineet Sharma (Project Lead)
audience: Product owner, analysts, developers, testers
last_verified: 2026-11-25
review_cycle: Monthly
---

# Store (inventory): requirements

## 1. Introduction
Scope: the Store module (`backend/app/modules/store`, `frontend/src/app/dashboard/store`) and the stock effects of goods receipts, which are recorded through the Procurement goods-receipt API but shown under Store > Inward. Out of scope: procurement documents, vendor invoices and Finance postings (see the [Procurement](../p2p/overview.md) and Finance documents). Terms: Free, Quality, Blocked, With vendor and Reserved stock are defined in the [overview](overview.md#8-stock-types-batches-and-serials). "Verified in" names the code that enforces the rule; routes and tables are in the generated [API](../../12-reference/api/store.md) and [database](../../12-reference/database/store.md) references.

## 2. Functional requirements
| ID | Requirement | Priority | Source | Verified in |
|---|---|---|---|---|
| FR-STO-001 | The system shall keep one Item Master where every item has a unique code taken from one global running number that is never reused. | Must | Owner 2026-10-30 | `store/service.py` `generate_item_code` |
| FR-STO-002 | The system shall let an item carry its own name per unit (plant that runs a store), one name per unit, searchable. | Should | Owner 2026-11-07 | `routes/items.py` `_clean_unit_names` |
| FR-STO-003 | The system shall import items from CSV or Excel, assign codes itself, skip rows that match an existing name and specification, and report rows with errors. | Should | Owner | `routes/item_import.py` |
| FR-STO-004 | The system shall keep stores per plant, with racks, shelves and bins, and refuse deletion of a store or bin that history refers to. | Must | | `routes/locations.py`, `routes/bins.py` |
| FR-STO-005 | The system shall limit which stores a user sees and posts into by the user's data scope for the Store module. | Must | RBAC decision 2026-10-08 | `services/plant_access.py` |
| FR-STO-006 | The system shall write every stock change as one ledger row through one function and update the balance in the same transaction. | Must | Core design | `services/stock_ledger.py` |
| FR-STO-007 | The system shall hold stock in Free, Quality, Blocked and With-vendor buckets and shall allow issue, transfer and reservation only from Free stock less Reserved. | Must | Quality design 2026-10 | `stock_ledger.py` `_STOCK_TYPE_MOVES` |
| FR-STO-008 | The system shall book goods received on a GRN into Free stock (store inspection) or into Quality stock with an inspection lot for items flagged Quality check on receipt. | Must | Owner 2026-11-03 | `p2p/routes/goods_receipts.py`, `quality/services/lots.py` |
| FR-STO-009 | The system shall let the store book goods that arrived before their PO, putting them into stock at once, and shall let the later GRN settle the quantity without posting it twice. | Must | Owner 2026-11-06 | `routes/pre_po_receipts.py` |
| FR-STO-010 | The system shall track batches by the vendor's heat number with mill test certificate, expiry, status Active or Blocked, and pick batches on issue first-in-first-out or by expiry. | Must | | `services/batches.py`, `routes/batches.py` |
| FR-STO-011 | The system shall track each unit of a serial-numbered item through its life and refuse to issue or transfer a serial that is not in stock. | Should | | `services/serials.py` |
| FR-STO-012 | The system shall issue material with one of eleven fixed issue types, each with its own mandatory fields, and shall clear fields the type does not list. | Must | Owner 2026-10-12 | `issue_forms.py` |
| FR-STO-013 | The system shall require a delivery challan for every issue that leaves the factory, and the vendor, process and expected return date for job work. | Must | GST job-work practice | `issue_forms.py` `leaves_factory` |
| FR-STO-014 | The system shall block a Dispatch to customer issue until Quality's final inspection and certificate rule, and Finance's credit check, pass. | Must | Quality rule 8 | `routes/material_issues.py` |
| FR-STO-015 | The system shall accept material returns against an issue only to the issuing store, capped at issued minus already returned, with usable returns to Free and damaged or rejected returns to Blocked. | Must | Review finding P1-STO-34 | `routes/material_returns.py` |
| FR-STO-016 | The system shall route a material return for approval by return source and condition through the approval engine, and shall exclude the creator from approvers. | Must | RBAC decision | `services/approvals.py` |
| FR-STO-017 | The system shall transfer stock between stores in four steps: raise and approve, dispatch (stock leaves the sender, in transit), receive (stock arrives at the receiver at the value it left with). | Must | | `routes/stock_transfers.py` |
| FR-STO-018 | The system shall generate a Stock Transfer Note as a managed Word document (Save & Edit in Word, PDF secondary) from approval on, and a GST delivery challan or tax invoice layout between plants, with an e-way bill number when goods cross a state border. | Must | Owner: Word documents | `routes/stock_transfers.py`, `services/transfer_gst.py` |
| FR-STO-019 | The system shall change book stock by adjustment only after approval by a named approver other than the creator, posting the difference stored at count time. | Must | Control C-09 | `routes/stock_adjustments.py` |
| FR-STO-020 | The system shall run a physical count of a store, bin, category or chosen items that freezes the counted items, supports blind counting and recounts, and sends differences as one adjustment for approval. | Must | | `routes/physical_counts.py` |
| FR-STO-021 | The system shall show items at or below reorder point using available stock plus quantities already on open PR lines and POs, with a suggested quantity. | Should | | `services/reorder.py` |
| FR-STO-022 | The system shall let a user reserve Free stock for a job, release it by cancel or fulfil, and import reservations from a file. | Should | | `routes/stock_reservations.py` |
| FR-STO-023 | The system shall let a goods receipt that was entered by mistake be reversed as a whole while untouched downstream, and goods that were really received be sent back through Return to Vendor. | Must | | `p2p/routes/goods_receipts.py`, `p2p/routes/vendor_returns.py` |
| FR-STO-024 | The system shall let a user with the grant clear Blocked stock as scrapped, returned to vendor, or released to usable stock, except quantity held by an open NCR. | Must | | `routes/stock.py` `clear_quarantine` |
| FR-STO-025 | The system shall load opening stock from a file, all rows or none, every row with reference and remark, never dated in the future. | Must | Owner 2026-11-02 | `routes/stock_import.py` |
| FR-STO-026 | The system shall report stock on any past date (opening, receipts, issues, closing per item and store) from the ledger, valued at the average of that date, with Excel export. | Should | | `services/stock_asof.py` |
| FR-STO-027 | The system shall value stock at a company-wide weighted average when valuation is on, and hide rates and values from users without the Stock value & rates grant. | Should | Foundation plan | `services/valuation.py`, `services/stock_values.py` |
| FR-STO-028 | The system shall refuse any stock movement dated in a period Finance has closed or a closed or locked financial year. | Must | | `services/posting_period.py` |
| FR-STO-029 | The system shall record job-work challans, keep material sent to a job worker as With-vendor stock, receive processed items back, and report on the GST ITC-04 return. | Should | | `routes/job_work.py`, `services/job_work.py` |
| FR-STO-030 | The system shall list the ledger as Movements with filters and Excel export, and print the inward, outward and issue registers and the bin inventory register. | Should | ISO registers | `routes/stock.py`, `services/iso_registers.py`, `routes/bin_stock.py` |

## 3. Business rules
| ID | Rule | Enforced by |
|---|---|---|
| BR-STO-001 | Quantity on a ledger row is always greater than zero and finite; direction comes from the transaction type. | `post_stock_transaction` |
| BR-STO-002 | No bucket may go negative; the error names item and store and any quantity held in Quality or Blocked. | `stock_ledger.py` |
| BR-STO-003 | Stock cannot be received into an inactive store. | `stock_ledger.py` |
| BR-STO-004 | Items under an open physical count are frozen at that store: movements are refused until the count is submitted or cancelled. | `stock_ledger.py` |
| BR-STO-005 | Unit of measure cannot change once the item has any ledger row. | `routes/items.py` `update_item` |
| BR-STO-006 | Item code, legacy code and the preferred vendor must be unique, valid or active respectively; HSN is 4, 6 or 8 digits and SAC is 6 digits starting 99. | `routes/items.py` |
| BR-STO-007 | Minimum stock must not exceed maximum; reorder level must not exceed maximum; safety stock must not exceed reorder level. | `routes/items.py` `_clean_erp_fields` |
| BR-STO-008 | Test certificate required needs Quality check on receipt; expiry control needs a shelf life. | `routes/items.py` |
| BR-STO-009 | Adjustments, transfers, reservations and issue dates cannot be in the future. | route validations |
| BR-STO-010 | The same item twice on an adjustment, a transfer (same batch) or a Before-PO receipt is refused. | route validations |
| BR-STO-011 | Multi-line documents post lines in item-then-store order so concurrent documents cannot deadlock. | `valuation.ledger_sort_key` |
| BR-STO-012 | A creator never approves their own adjustment, transfer or return, and an admin does not approve by role. | approval engine, `stock_adjustments.py` |
| BR-STO-013 | A transfer can be cancelled only before dispatch; shortage or damage at receipt is received in full and corrected by an adjustment at the receiving store. | `stock_transfers.py` |
| BR-STO-014 | A GRN cannot be reversed after Quality inspection, after a vendor return, when serials were issued, or when the vendor invoice already covers the goods. | `goods_receipts.py` `reverse_goods_receipt` |
| BR-STO-015 | A Before-PO receipt can be cancelled only while waiting for a PO, and its stock must still be there to take back. | `pre_po_receipts.py` |
| BR-STO-016 | Item lines on PR, PO, GRN and Before-PO carry `store_item_id`; matching by name is not allowed. | Owner 2026-10-11 |
| BR-STO-017 | Posting uses the average at posting time; valued units go out before unvalued units; a zero rate needs a remark. | `valuation.py` |
| BR-STO-018 | Blocked stock held by an open NCR moves only through that NCR's disposition. | `routes/stock.py` |

## 4. Non-functional requirements
| ID | Category | Requirement |
|---|---|---|
| NFR-STO-001 | Security | Every Store route checks the role tick and the data scope, and denies by default; the 403 says which tick or scope is missing. |
| NFR-STO-002 | Security | Item cost, average, last receipt rate, stock value and transfer dispatch value are blanked for users without Stock value & rates. |
| NFR-STO-003 | Audit | The ledger is append-only. Quality-flag changes, item reviews and item additions at inward are written to the audit log. Documents keep creator, approver and decision time. |
| NFR-STO-004 | Integrity | Balance rows are row-locked before reading; first posting for an item and store is created inside a savepoint; document numbers use database advisory locks. |
| NFR-STO-005 | Usability | Errors give the real reason and how to fix it. Lists with a code or number load sorted ascending. Create forms use the standard popup form. |
| NFR-STO-006 | Performance | The Item Master list loads related data in a few set-based queries (it once timed out at 10 seconds on the hosted database). Imports are limited to 5,000 rows. |
| NFR-STO-007 | Usability | Page links use signed record references, never raw ids (owner decision). |
| NFR-STO-008 | Compliance | Generated documents (Stock Transfer Note, job-work challan) are managed Word documents first, PDF second. |

## 5. Acceptance criteria
| Requirement | Given | When | Then |
|---|---|---|---|
| FR-STO-001 | Highest used code is 99 | A user saves an item with the code left blank | The item gets code 100; deleting it later does not free 100 |
| FR-STO-007 | 10 on hand, 4 reserved, 5 in Quality | An issue of 8 is posted | It is refused: "Not enough stock ... 10 on hand, 4 reserved (6 available), 8 requested. Also 5 is in Quality stock ..." |
| FR-STO-012 | Issue type Project / Site | The user saves without a challan number | Refused; the form lists the missing fields; project and challan are required |
| FR-STO-017 | An approved transfer of 20 | Sender dispatches, receiver receives | Sender stock falls 20 at dispatch, status In transit; receiver stock rises 20 at receipt; status Received |
| FR-STO-019 | A pending adjustment named to user B | The creator tries to approve | 403 "You raised ... so you can't approve it" |
| FR-STO-020 | An open count of item X at Main Store | An issue of X at Main Store is posted | Refused: "is being physically counted (PC-...)" |
| FR-STO-025 | A file with one bad row | The user uploads it | Nothing is posted; every bad row comes back with its row number |
| FR-STO-028 | Finance closed period Oct-2026 | A movement is dated 2026-10-20 | Refused with the period and the fix |

## 6. Traceability
| Requirement | Workflow | Screen / API | Test (file) |
|---|---|---|---|
| FR-STO-001, 002, 003 | W1 | Item Master, `/store/items` | `test_store_items.py`, `test_store_item_unit_names.py`, `test_store_item_import_masters.py` |
| FR-STO-004, 005 | W1 | Stores, Bins | `test_store_location_delete.py`, `test_store_bins_master.py`, `test_store_plant_access.py` |
| FR-STO-006, 007 | W0 | Stock, Movements | `test_store_stock_entries.py`, `test_store_valuation.py` (verify: ledger-level tests) |
| FR-STO-008, 009 | W2 | GRN & Quality check, Before PO | `test_pre_po_stock.py`, `test_pre_po_receipts.py`, `test_grn_quality_check_flag.py` |
| FR-STO-010, 011 | W2, W3 | Batches, Serial Nos. | `test_store_job_work_batches.py` |
| FR-STO-012, 013, 014 | W3 | Issues | `test_store_issue_form_standard.py`, `test_store_issue_dc_name.py`, `test_store_issue_import_lines.py` |
| FR-STO-015, 016 | W4 | Returns | `test_store_returns_approval.py` |
| FR-STO-017, 018 | W5 | Transfers | `test_store_transfer_flow.py` |
| FR-STO-019, 020 | W6 | Adjustments, Physical Count | `test_store_physical_count.py`, `test_store_rbac.py` |
| FR-STO-021, 022 | W7 | Reorder, Reservations | `test_store_reorder.py`, `test_store_reservation_bulk.py` |
| FR-STO-023, 024 | W8 | GRN, Stock | `test_p2p_vendor_returns.py` |
| FR-STO-025 | W9 | Stock import | `test_store_stock_import.py`, `test_store_manual_entry_removed.py` |
| FR-STO-026, 027, 028 | W10 | Stock on a date | `test_store_valuation.py` |
| FR-STO-029 | W11 | Job Work | `test_store_job_work_batches.py` |
| FR-STO-030 | W0 | Movements | `test_store_iso_registers.py` |
| NFR-STO-001 | all | all | `test_store_access_controls.py`, `test_store_quality_matrix_tick.py` |

## Open points
- verify: which test file covers the ledger and the reservation rules directly (none named for the ledger alone).
- verify: UI date format on every Store screen.
- verify: whether the Excel item import also supports photos (owner plan of 2026-11-14 names it as pending; the code accepts CSV and Excel files for item fields only).

## Related documents
- [Overview](overview.md) · [Workflows](workflows.md) · [Inputs and outputs](io.md)
- [API reference](../../12-reference/api/store.md) · [Database reference](../../12-reference/database/store.md) · [Permissions](../../12-reference/permissions.md) · [Testing inventory](../../12-reference/testing-inventory.md)
