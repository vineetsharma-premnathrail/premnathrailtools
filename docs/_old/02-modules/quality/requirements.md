---
doc_id: ERP-SRS-QUA-001
title: Quality (incoming inspection): requirements (SRS)
category: Requirements
status: Draft
version: 1.0
owner: Vineet Sharma (Project Lead)
audience: Product owner, analysts, developers, testers
last_verified: 2026-11-26
review_cycle: Monthly
---

# Quality (incoming inspection): requirements

## 1. Introduction
Scope: the live slice of Quality, incoming inspection (see the [overview](overview.md#1-purpose-and-place-in-the-core-flow)). Requirements for NCR, CAPA, inspection plans, gauges, in-process and final inspection, first articles, inspection calls, complaints, supplier quality, standards and documents are not written here because those parts are not live; their code exists and is not described as shipped. Stock types (Free, Quality, Blocked) are defined in the [Store overview](../store/overview.md#8-stock-types-batches-and-serials). Routes: [API reference](../../12-reference/api/quality.md).

## 2. Functional requirements
| ID | Requirement | Priority | Source | Verified in |
|---|---|---|---|---|
| FR-QUA-001 | The system shall open an incoming inspection lot automatically when a GRN line, or a Before-PO receipt line, of an item flagged Quality check on receipt is booked, and hold the quantity in Quality stock. | Must | Owner 2026-11-03 | `services/lots.py` `create_lot_for_grn_line` |
| FR-QUA-002 | The system shall attach to every incoming lot the item's approved incoming plan, or else the default F/STR/01 checklist, with the sample size worked out per characteristic. | Must | Owner 2026-11-06 | `services/lots.py` `attach_plan`, `services/standard_checklist.py` |
| FR-QUA-003 | The system shall let an authorised user raise a manual lot (stock re-inspection, sales return, in-process, job work, final, customer / third-party) but refuse a manual incoming or first-article lot. | Should | | `routes/inspection_lots.py` `create_manual_lot` |
| FR-QUA-004 | The system shall list lots with filters and search by lot number, item, source and vendor, showing at most the newest 500. | Must | | `routes/inspection_lots.py` `list_lots` |
| FR-QUA-005 | The system shall show on My Inspections the open lots assigned to the user and the open lots assigned to nobody, which any inspector may pick up. | Must | Owner 2026-11-14 | `list_lots` `mine` |
| FR-QUA-006 | The system shall let a Quality user assign or reassign the inspector of a lot, within the role's assign-to rule. | Should | | `lots.assign`, `authz.ensure_may_assign` |
| FR-QUA-007 | The system shall let the inspector start a lot, set its sampling state (Normal, Tightened, Reduced), and record results per characteristic (measured values, or defective count for pass/fail). | Must | | `lots.start`, `set_sampling_severity`, `record_results` |
| FR-QUA-008 | The system shall require a defect code for every failed characteristic, and refuse submission until every characteristic has a result. | Must | | `lots.record_results`, `submit_results` |
| FR-QUA-009 | The system shall record the test certificate or mill test certificate (MTC) number received on a lot and refuse acceptance of an item that needs one until it is marked received. | Must | | `lots.set_test_certificate`, `decide` |
| FR-QUA-010 | The system shall offer four usage decisions: Accept, Accept with deviation, Reject (full), Reject (partial), allowed only to a user with Usage decision > Approve. | Must | | `lots.decide` |
| FR-QUA-011 | The system shall, on the decision, move accepted quantity from Quality to Free stock and rejected quantity from Quality to Blocked stock. | Must | | `lots._stock` |
| FR-QUA-012 | The system shall write the accepted and rejected split back to the source GRN line. | Must | | `lots.decide` > `apply_quality_decision` |
| FR-QUA-013 | The system shall refuse a plain Accept of a lot with failures, and refuse Accept with deviation when nothing failed. | Must | | `lots.decide` |
| FR-QUA-014 | The system shall require a deviation reference for Accept with deviation, and for accepting part of a lot that has failures, and shall not let the person who recorded the results approve that deviation. | Must | | `lots._require_deviation_authority` |
| FR-QUA-015 | The system shall raise an NCR for rejected quantity or a deviation only when the Quality setting "Raise a non-conformance report (NCR)" is On (default Off). | Must | Owner 2026-11-06 | `lots.decide`, `settings.py` |
| FR-QUA-016 | The system shall let a decided lot be closed, and a manual lot with no stock be cancelled with a reason. | Should | | `lots.close`, `lots.cancel` |
| FR-QUA-017 | The system shall keep photo evidence on a lot (add, view, remove) with its own grant. | Should | | `routes/inspection_lots.py` photos |
| FR-QUA-018 | The system shall produce the Excel inspection report of a lot in the F/STR/01 layout, and the Inspection report and Test certificate documents from the lot page. | Should | | `routes/inspection_lots.py` `report.xlsx`, lot page Documents |
| FR-QUA-019 | The system shall show six count cards on the dashboard, each opening the lot list filtered the same way. | Must | Owner: clickable counts | `routes/dashboard.py`, `list_lots` `view` |
| FR-QUA-020 | The system shall maintain Masters: inspection characteristics, defect codes, disposition codes, with the six standard F/STR/01 characteristics protected from edit or delete. | Must | | `routes/masters.py` |
| FR-QUA-021 | The system shall provide a sample size calculator for ISO 2859-1 (code letters, AQL plans) and switch sampling state by the rules in Quality Settings. | Should | | `routes/masters.py`, `services/sampling.py` |
| FR-QUA-022 | The system shall provide Quality Settings as values only (no new keys by users) with validation and audit logging, and a Quality roles panel to grant a role's ticks to a user. | Must | No metadata customization decision | `services/settings.py`, `routes/settings.py` |
| FR-QUA-023 | The system shall show a Defect Pareto report by item and period. | Should | | `routes/analysis.py` |
| FR-QUA-024 | The system shall remind Quality engineers by bell (and Teams) about an open lot older than the configured days. | Should | | `services/lots._notify_new_lot`; job `quality_reminders` (daily 09:45, `backend/app/tasks/quality_reminders.py`, uses setting Lot waiting alert after (days), Teams notification) |
| FR-QUA-025 | The system shall answer a hidden (not live) Quality page address with the "Not live yet" message and a button to Incoming Inspection. | Must | Owner 2026-11-06 | `layout.tsx`, `qualityLive.ts` |

## 3. Business rules
| ID | Rule | Enforced by |
|---|---|---|
| BR-QUA-001 | A lot moves Created > In inspection > Results recorded > Decision made > Closed; Cancelled only from Created or In inspection on a manual lot with no stock. | `lots._require_status` |
| BR-QUA-002 | A lot is never edited after the decision; corrections are a new lot or an NCR. | Model note, `_require_status` |
| BR-QUA-003 | Quality stock is outside Free stock, so it cannot be issued, transferred, reserved or dispatched. | `stock_ledger.py` |
| BR-QUA-004 | Without an approved plan a lot cannot be inspected; for incoming lots the default F/STR/01 checklist is used. | `lots.attach_plan` |
| BR-QUA-005 | Default checklist: sample 5, zero defects accepted; Tightened state doubles the sample; skip-lot checks critical characteristics only. | `standard_checklist.py`, `sampling.py` |
| BR-QUA-006 | Results: measured characteristics need at least one value and no more than the sample size; pass/fail needs a defective count between 0 and the sample size. | `lots.record_results` |
| BR-QUA-007 | Partial: accepted plus rejected must equal the lot quantity, and both must be above zero. | `lots.decide` |
| BR-QUA-008 | Accepting a lot of an item from a Blocked vendor is refused (incoming, job work, first article lots). | `supplier_quality.blocked_problem` |
| BR-QUA-009 | With first-article control On, later lots of a new item, vendor or drawing revision cannot be accepted until the first article is approved. Default Off. | `first_article.ensure_released` |
| BR-QUA-010 | A lot with Quality stock cannot be cancelled. | `lots.cancel` |
| BR-QUA-011 | Blocked stock held by an open NCR moves only by that NCR; Store's Clear does not release it. | Store `clear_quarantine` |
| BR-QUA-012 | Vendor rating weights add up to 100; Blocked score is below On watch score. | `settings.save_settings` |
| BR-QUA-014 | A lot with a failed critical characteristic can never be accepted (in full, with deviation or in part); it must be rejected. | `lots._require_deviation_authority` |
| BR-QUA-013 | A prefix is 1 to 10 letters or digits and is stored uppercase. | `settings.coerce_setting` |

## 4. Non-functional requirements
| ID | Category | Requirement |
|---|---|---|
| NFR-QUA-001 | Security | Every route checks the role tick and data scope; a Store-only user cannot start, decide or open a lot or its report. |
| NFR-QUA-002 | Audit | Settings and master values are audit-logged (registered in the audit registry). The lot keeps who recorded, who decided, when. |
| NFR-QUA-003 | Security | Text that looks like a formula in the Excel report is written as text (no formula injection). |
| NFR-QUA-004 | Usability | Errors give the reason and how to fix it, including the exact tick to ask for. |
| NFR-QUA-005 | Performance | The lot list returns at most 500 rows, newest first. |
| NFR-QUA-006 | Compliance | Reports use the company letterhead; documents are Word first where managed documents apply (verify for Inspection report and Test certificate). |

## 5. Acceptance criteria
| Requirement | Given | When | Then |
|---|---|---|---|
| FR-QUA-001 | Item flagged Quality check on receipt | A GRN line of 50 is booked | 50 is in Quality stock; lot IL-2026-nnnn is created; the GRN line shows the lot |
| FR-QUA-010 | Lot in Results recorded | A user without Usage decision > Approve decides | 403: "Making the usage decision needs the tick Quality > Inspection Lots > Usage decision > Approve ..." |
| FR-QUA-011 | Lot of 50, partial 40 accepted and 10 rejected | The decision is saved | Free stock +40, Blocked stock +10, GRN line accepted 40 rejected 10 |
| FR-QUA-013 | One characteristic failed | Accept is chosen | Refused: "... a lot with failures can't be plainly accepted. Choose Accept with deviation or Reject." |
| FR-QUA-015 | NCR setting Off | A lot is rejected | Stock goes to Blocked, no NCR is raised |
| FR-QUA-025 | A user opens /dashboard/quality/ncr | The page loads | "Not live yet" message with Go to Incoming Inspection |

## 6. Traceability
| Requirement | Workflow step | Screen / API | Test (file) |
|---|---|---|---|
| FR-QUA-001, 002 | Q1 | GRN, lot page; `POST` from GRN | `test_quality_incoming_live.py`, `test_quality_phase1.py` |
| FR-QUA-003, 004, 005, 006 | Q1, Q2 | Incoming Inspection, My Inspections | `test_quality_phase1.py`, `test_quality_central_authorization.py` |
| FR-QUA-007, 008, 009 | Q2 | Lot page | `test_quality_incoming_live.py` |
| FR-QUA-010 to 015 | Q3 | Lot page Decision | `test_quality_incoming_live.py` |
| FR-QUA-016, 017, 018 | Q3, Q4 | Lot page | `test_quality_incoming_live.py` |
| FR-QUA-019 | Q5 | Dashboard | `test_quality_incoming_live.py` |
| FR-QUA-020, 021 | Q5 | Masters | `test_quality_incoming_live.py` |
| FR-QUA-022 | Q5 | Settings gear | `test_quality_phase1.py` (verify) |
| FR-QUA-023, 024, 025 | Q5 | Reports, layout | verify: no named test for FR-QUA-023 to 025 |

## Open points
- verify: test coverage for the Defect Pareto, the reminder and the Not-live page.
- verify: format and permission of the Inspection report and Test certificate documents.

## Related documents
- [Overview](overview.md) · [Workflows](workflows.md) · [Inputs and outputs](io.md)
- [API reference](../../12-reference/api/quality.md) · [Permissions](../../12-reference/permissions.md#quality-quality) · [Testing inventory](../../12-reference/testing-inventory.md)
