---
doc_id: ERP-SRS-PRD-001
title: Production: requirements (SRS)
category: Requirements
status: Draft
version: 1.0
owner: Vineet Sharma (Project Lead)
audience: Product owner, analysts, developers, testers
last_verified: 2026-11-25
review_cycle: Monthly
---

# Production: requirements

## 1. Introduction
Scope: BOM and routing, workstations, work orders, shop floor, planning (MRP), costing and WIP, reports, RRV builds. Terms are in the [glossary](../../00-overview/glossary.md). Paths below are under `backend/app/modules/production/` unless stated.

## 2. Functional requirements
| ID | Requirement | Priority | Source | Verified in |
|---|---|---|---|---|
| FR-PRD-001 | The system shall keep versioned BOMs per product (draft, scheduled, active, obsolete); only a draft can be edited or deleted; at most one active version per product. | Must | Design rule | `routes/boms.py`, `effectivity.py` |
| FR-PRD-002 | The system shall let a user start a new draft version by copying any version; one open draft per product. | Must | | `routes/boms.py` new_bom_version |
| FR-PRD-003 | Activating a BOM shall go through the approval engine (type `production.bom_activation`); an approver activates in one click, others submit. | Must | Owner: central approval | `routes/boms.py`, `authz.py` |
| FR-PRD-004 | The system shall support BOM line categories stock, non-stock, text and document, and routing steps with control key (internal/external), confirmation (required/optional/none) and print-on-job-card. | Must | | `models/bom.py` |
| FR-PRD-005 | The system shall take the components of a released Design BOM revision into a draft Production BOM, refresh an open draft, keep Production's own lines and routing, and refuse activation while Design has a newer released revision. | Must | Design flow | `routes/boms.py` transfer_revision, `design_transfer.py` |
| FR-PRD-006 | The system shall merge an Electrical job BOM or a released Hydraulic BOM into a draft BOM, tagged by source, and re-merge without double counting. | Should | | `discipline.py` |
| FR-PRD-007 | The system shall show a multi-level explosion (15 levels, cycle marked) and standard cost of a BOM; cost fields blank without the costs grant. | Should | | `explosion.py`, `sensitive.py` |
| FR-PRD-008 | When an ECN is implemented, the system shall create a draft BOM with change number, valid-from or effective serial, and flag open work orders of the product until Production clears the flag with a note. | Must | Design/ECN | `ecm.py`, `effectivity.py` |
| FR-PRD-009 | The system shall manage workstations (type, plant, department, cost centre, capacity, hourly rate, status active/under maintenance/inactive). | Must | | `routes/workstations.py` |
| FR-PRD-010 | The system shall create a work order only from an active (or in-force scheduled) BOM whose product and components are active Store items, snapshotting materials and operations. | Must | | `routes/work_orders.py` create_work_order |
| FR-PRD-011 | Releasing a work order shall go through the approval engine (type `production.work_order_release`), need both store locations and at least one operation, pass the first article check, and reserve material. | Must | Owner: central approval | `routes/work_orders.py` |
| FR-PRD-012 | The system shall issue material against a work order (reservation first), post `issue` to the Store ledger, and allow extra items not on the BOM. | Must | Store ledger rule | `routes/work_orders.py` issue_materials |
| FR-PRD-013 | The system shall return unused material (`return_in`) at the rate the order was charged, never more than issued minus returned. | Must | | `routes/work_orders.py` return_materials, `costing.py` |
| FR-PRD-014 | The system shall receive finished goods against the order (whole units for serial items, serial in Batch / Serial), into Quality stock under a final lot when the product needs final inspection, else into Free stock; every gated step must be accepted first. | Must | Quality Phase 2 | `routes/work_orders.py` receive_output |
| FR-PRD-015 | The system shall complete a work order only when every operation is completed and output was received, release remaining reservations, and close a completed order. | Must | | `routes/work_orders.py` |
| FR-PRD-016 | The system shall cancel a work order with a reason only while nothing is issued and nothing received. | Must | | `routes/work_orders.py` cancel_work_order |
| FR-PRD-017 | The system shall create draft dependent work orders for every sub-assembly (a component with its own valid BOM) of an order. | Should | | `explosion.py`, `routes/work_orders.py` create_sub_orders |
| FR-PRD-018 | The shop floor shall start and complete operations, book time (hours, good, scrap) with the workstation rate snapshotted, and block a workstation that is not active. | Must | | `routes/shop_floor.py`, `routes/work_orders.py` |
| FR-PRD-019 | A gated operation shall request an in-process inspection lot in Quality; the next operation is held until the lot is decided. | Must | Quality Phase 2 | `routes/work_orders.py` request_inspection |
| FR-PRD-020 | An external (subcontracted) step shall be linked to a Store job-work challan before it starts, and be confirmed only once material is back. | Should | | `routing_control.py` |
| FR-PRD-021 | The system shall run MRP per plant or company-wide: net demand against stock and receipts, lowest BOM level first, create planned orders (make or buy), list exceptions, and keep firmed orders on re-run. | Must | | `mrp.py`, `routes/mrp.py` |
| FR-PRD-022 | A make planned order shall convert to a draft work order, and buy planned orders to a purchase requisition whose lines carry `store_item_id`. | Must | Owner: lines by item id | `routes/mrp.py` |
| FR-PRD-023 | The system shall write a dated, valued cost posting for every material issue, return and goods receipt, and compute order cost, WIP (issued minus returned plus labour minus relieved) and the WIP report as of a date. | Must | Periodic inventory (Finance) | `costing.py`, `routes/reports.py` |
| FR-PRD-024 | The system shall report output, estimated vs actual cost, workstation utilisation and scrap rate for a date range of at most 366 days. | Should | | `routes/reports.py` |
| FR-PRD-025 | The system shall keep an RRV build per vehicle with 12 gated stages, assignee and planned dates per stage, and block a stage until its gate messages are clear. | Must | | `models/rrv_build.py`, `service.py` |
| FR-PRD-026 | Stages RRV Completion and Handover shall go through the approval engine (type `production.rrv_signoff`); signer is the build manager or a production manager. | Must | Owner 2026-11-04 | `routes/rrv_builds.py` |
| FR-PRD-027 | The system shall record vehicle tests (13 types); a failed test shall raise a rework order automatically. | Must | | `routes/rrv_builds.py` |
| FR-PRD-028 | Rework shall run open > in progress > done > verified; the verifier must differ from the doer and the failed check must pass again. | Must | | `service.py` rework_verification_problem |
| FR-PRD-029 | A rejected in-process gate lot or failed final inspection on a build's order shall raise rework linked to the Quality record. | Should | | `service.py` rrv_on_inspection_result |
| FR-PRD-030 | RRV Completion shall create the machine in the registry (or fill the linked one); Handover shall set it live with delivery, handover, commissioning and warranty dates. | Must | | `service.py` register_rrv_machine, apply_rrv_handover |
| FR-PRD-031 | The handover certificate shall be a managed Word document of record; the PDF endpoint returns the Word version's PDF once it exists. | Must | Owner: Word first | `routes/rrv_builds.py`, `reports/rrv_handover_docx.py` |
| FR-PRD-032 | The system shall print a job card (pick list and routing) as an A4 PDF. | Should | | `reports/job_card_pdf.py` |
| FR-PRD-033 | The system shall let a work order carry a sales order line and a project unit and inherit them from its build or parent order. | Could | | `routing_control.py`, `order_project_links.py` |

## 3. Business rules
| ID | Rule | Enforced by |
|---|---|---|
| BR-PRD-001 | A BOM needs at least one component to activate; components cannot repeat or be the product itself. | `routes/boms.py` `_activate`, `_validate_lines` |
| BR-PRD-002 | A version approved with a future valid-from becomes `scheduled`; the active one runs until the day before; a past valid-from moves to today. | `effectivity.py` |
| BR-PRD-003 | A work order starting outside a version's validity, or for a machine below its effective serial, is refused with the right version named. | `effectivity.py` check_bom_for_order |
| BR-PRD-004 | Planned quantity is locked once released; change it only in draft (the BOM is exploded again). | `routes/work_orders.py` update_work_order |
| BR-PRD-005 | Only a draft work order can be deleted; a draft waiting for approval cannot be edited, deleted or cancelled. | `authz.py` ensure_not_pending |
| BR-PRD-006 | Release is refused while an open first article for the product comes from another order. | `quality/services/first_article.py` |
| BR-PRD-007 | Reservation is made at release for the outstanding quantity up to free stock; a short line does not block release; "Top Up Reservation" retries. | `service.py` reserve_materials |
| BR-PRD-008 | Non-stock lines are never reserved; text and document lines carry no requirement. | `models/bom.py` |
| BR-PRD-009 | Output cannot exceed planned minus completed; a good quantity booked on an operation cannot exceed the order quantity. | `routes/work_orders.py`, `routes/shop_floor.py` |
| BR-PRD-010 | Time cannot be booked for a future date, nor after the operation or order is completed; time logs lock then. | `routes/shop_floor.py` |
| BR-PRD-011 | A return credits the order at its own issue rate, not today's average. | `costing.py` return_rate |
| BR-PRD-012 | A receipt carries its share of actual cost; the receipt that completes the order takes all remaining cost. | `costing.py` receipt_cost |
| BR-PRD-013 | A gated step cannot start while an earlier gate is undecided or rejected; booking time on a pending step applies the same hold. | `quality/services/production_gates.py`, `routes/shop_floor.py` |
| BR-PRD-014 | A build holds only one live main work order; a linked order must be on the same machine and on no other build. | `service.py` check_rrv_link |
| BR-PRD-015 | A stage can be reopened only by the build manager, a production manager or an admin, and only if no later stage is done. | `routes/rrv_builds.py` reopen_stage |
| BR-PRD-016 | Warranty starts at the handover date; end = handover plus warranty months (default 12), month-end clamped. | `service.py` apply_rrv_handover |
| BR-PRD-017 | The machine stays Active with lifecycle stage manufacturing from RRV Completion; Handover sets stage delivered (by owner decision on 2026-11-23). | `service.py` |
| BR-PRD-018 | A fresh MRP run deletes the previous run's open, unfirmed planned orders for the same plant scope; firmed and converted ones stay. | `mrp.py` |
| BR-PRD-019 | Priority is Standard or Urgent app-wide (by owner decision on 2026-10-30). | `core/priority.py` |

## 4. Non-functional requirements
| ID | Category | Requirement |
|---|---|---|
| NFR-PRD-001 | Security | Every route needs the `production` app plus tab or feature action; record routes check data scope (`scope_path_record`); deny by default. |
| NFR-PRD-002 | Security | Cost and value fields are blanked in responses for users without the costs grant; stored data unchanged. |
| NFR-PRD-003 | Audit | Models are audited; approvals keep their engine history; builds keep an append-only timeline. |
| NFR-PRD-004 | Integrity | Changing records lock the row (`with_for_update`); number series use advisory locks; BOMs carry an optimistic lock version. |
| NFR-PRD-005 | Usability | Errors give the real reason and how to fix; reasons are collected in dialogs, never browser prompts; links use signed record references. |
| NFR-PRD-006 | Performance | Reports limit the range to 366 days; time-log list returns at most 500 rows. |

## 5. Acceptance criteria
| Requirement | Given | When | Then |
|---|---|---|---|
| FR-PRD-011 | A draft order with both stores set and an approver configured | A user with only Submit presses Submit for Release | An approval request is created, the order stays Draft; after approval it is Released and material is reserved |
| FR-PRD-011 | A draft order without "Receive output into" | Release is pressed | 400: "Set the 'Receive output into' store location(s) on WO-... before releasing it to the shop floor." |
| FR-PRD-014 | A product that needs final inspection and all gates accepted | Receive Output | Quantity goes to Quality stock under a final lot; the order quantity completed rises |
| FR-PRD-013 | 5 issued, 0 returned | Return 6 | 400 naming the 5 currently issued |
| FR-PRD-026 | Stage gates clear, user is not build manager | Complete RRV Completion | Request goes to the build manager or production managers; stage stays open |
| FR-PRD-027 | A required test | A fail is recorded with observed text | A rework order RW-... is raised and the build manager is notified |
| FR-PRD-030 | A completed build with no linked machine | RRV Completion is approved | A machine with the vehicle serial is created; a duplicate serial gives 409 asking to link that machine |

## 6. Traceability
| Requirement | Workflow step | Screen / API | Test (file) |
|---|---|---|---|
| FR-PRD-001..008 | Workflow 1 | BOM & Routing; `/production/boms` | `test_production.py`, `test_production_costing_ebom.py` |
| FR-PRD-009 | Workflow 2 | Workstations; `/production/workstations` | `test_production.py` |
| FR-PRD-010..017 | Workflow 2 | Work Orders; `/production/work-orders` | `test_production.py`, `test_production_review_fixes.py` |
| FR-PRD-018..020 | Workflow 3 | Shop Floor; `/production/shop-floor`, `/production/time-logs` | `test_production.py` |
| FR-PRD-021, 022 | Workflow 4 | Planning; `/production/mrp` | `test_production_mrp.py` |
| FR-PRD-023, 024 | Workflow 5 | Reports; `/production/reports` | `test_production.py` (verify: cost postings coverage) |
| FR-PRD-025..032 | Workflow 6 | RRV Builds; `/production/rrv-builds` | `test_rrv_builds.py` |

## Open points
- verify: test coverage of WIP and cost postings (named files not opened in full).
- verify: acceptance texts quote messages as read in code; re-check after the next release.

## Related documents
- [Overview](overview.md) · [Workflows](workflows.md) · [Inputs and outputs](io.md)
- [API reference](../../12-reference/api/production.md) · [Permissions](../../12-reference/permissions.md) · [Testing inventory](../../12-reference/testing-inventory.md)
