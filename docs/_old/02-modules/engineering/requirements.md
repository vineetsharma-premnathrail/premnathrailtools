---
doc_id: ERP-SRS-ENG-001
title: Engineering BOM: requirements (SRS)
category: Requirements
status: Draft
version: 1.0
owner: Vineet Sharma (Project Lead)
audience: Product owner, analysts, developers, testers
last_verified: 2026-11-26
review_cycle: Monthly
---

# Engineering BOM: requirements

## 1. Introduction
The Engineering module is not built (see [overview](overview.md)). This document therefore has two parts. Requirements marked **Built** describe engineering-BOM behaviour that already exists in the Design, Production, Electrical and Hydraulic modules and can be verified in code. Requirements marked **Proposed** come from the owner's plan ([plan.md](plan.md), 2026-10-06, Draft) and are not part of the running system; they are written so the owner can accept, change or drop them. Terms: *master BOM* = the one BOM of an RRV model across all disciplines; *freeze* = release of the master revision; *push* = creating draft Production BOMs from a frozen master. See the [glossary](../../00-overview/glossary.md).

## 2. Functional requirements
| ID | Requirement | Priority | Status and source | Verified in |
|---|---|---|---|---|
| FR-ENG-001 | The system shall keep one BOM per product item with revisions R0, R1 ... | Must | Built (Design) | `design/models/bom.py` |
| FR-ENG-002 | The system shall release a Design BOM revision only after author, checker and approver are three different people. | Must | Built (Design) | `design/bom_service.py` `check_bom_review`, `check_bom_approve` |
| FR-ENG-003 | The system shall allow a new revision of a released Design BOM only under an approved engineering change notice that lists the BOM. | Must | Built (Design) | `design/routes/boms.py` `_validate_ecn_link` |
| FR-ENG-004 | The system shall show the multi-level explosion and where-used of a Design BOM. | Should | Built (Design) | `design/routes/boms.py`, `design/whereused.py` |
| FR-ENG-005 | The system shall let Production merge a released hydraulic BOM into a draft Production BOM, tagged with its source. | Should | Built (Production) | `production/discipline.py` |
| FR-ENG-006 | The system shall let Production merge a job's electrical BOM once its Electrical BOM stage is completed and every line has an Item Master code. | Should | Built (Production) | `production/discipline.py` |
| FR-ENG-007 | The system shall replace the earlier quantities when the same source is merged again, and keep the merge record on a new Production BOM version. | Should | Built (Production) | `discipline.merge_into`, `carry_merges`, `reapply_merges` |
| FR-ENG-008 | The system shall block a merge when the BOM is not released, a component has no Store item, or an item is inactive. | Must | Built (Production) | `discipline.py` |
| FR-ENG-009 | The system shall provide an Engineering app with its own navigation and permission rows. | Must | Proposed (plan section 3) | none |
| FR-ENG-010 | The system shall add discipline (mechanical, electrical, hydraulic, pneumatic, structural, general) and kind (assembly, system, RRV master) to the shared BOM tables so every discipline authors in the same engine. | Must | Proposed (plan 4.1) | none |
| FR-ENG-011 | The system shall add tag number, make, part number (from the item's approved makes), long-lead flag and discipline to BOM lines. | Must | Proposed (plan 4.1) | none |
| FR-ENG-012 | The system shall block release of an electrical BOM that has a Make line. | Must | Proposed (plan 5.2, owner rule that electrical items are bought out) | none |
| FR-ENG-013 | The system shall let a coordinator create one master BOM per RRV model with a section line per discipline system and show each section's live state. | Must | Proposed (plan 5.1) | none |
| FR-ENG-014 | The system shall let a discipline be declared Not applicable on a master revision with a reason; mechanical can never be N/A. | Must | Proposed (plan 4.2) | none |
| FR-ENG-015 | The system shall freeze a master revision only when every section is released or waived and every line passes the release checks, listing every blocker. | Must | Proposed (plan 5.3) | none |
| FR-ENG-016 | The system shall allow a revision of a frozen master or system BOM only under an ECN and shall flag a frozen master as "child revised" when a child BOM is released again. | Must | Proposed (plan 5.4) | none |
| FR-ENG-017 | The system shall preview a push of a frozen master to Production with a diff against the active Production BOM, then create draft Production BOMs, flattening system BOMs into the RRV assembly. | Should | Proposed (plan 5.5) | none |
| FR-ENG-018 | The system shall run a shortage check (gross need minus available stock minus open PO minus open PR) for N vehicles and save it as a numbered run. | Should | Proposed (plan 5.6) | none |
| FR-ENG-019 | The system shall raise a multi-line PR from selected shortage lines through the existing PR prefill and link the PR number back. | Should | Proposed (plan 5.6) | none |
| FR-ENG-020 | The system shall list long-lead items (lead time at or above 45 days by default) first with a "Buy now" mark. | Should | Proposed (plan 6) | none |
| FR-ENG-021 | The system shall report a cost roll-up per section and total on the basis last PO rate, then moving average, then standard cost, and list lines with no cost. | Could | Proposed (plan 6) | none |
| FR-ENG-022 | The system shall compare two revisions of a BOM at structure and flat level. | Could | Proposed (plan 6) | none |
| FR-ENG-023 | The system shall generate the master BOM as a managed Word document with PDF as secondary download. | Should | Proposed (plan 7.2, Word-first rule) | none |
| FR-ENG-024 | The system shall migrate electrical and hydraulic BOM data into the shared tables by an admin-run, idempotent, dry-run-first tool and keep lines it cannot map as new-item requests. | Should | Proposed (plan 12) | none |
| FR-ENG-025 | The system shall notify checkers, freeze approvers, planners and Store when masters are submitted, frozen or revised, with Teams only for approval requests and reminders. | Should | Proposed (plan 11) | none |

## 3. Business rules
| ID | Rule | Enforced by |
|---|---|---|
| BR-ENG-001 | Author, checker and approver of a Design BOM revision are different people (four-eyes). | Built: `design/bom_service.py` |
| BR-ENG-002 | A Design BOM revision under an ECN needs the ECN to be approved and to list the BOM. | Built: `_validate_ecn_link` |
| BR-ENG-003 | A hydraulic BOM can be merged only when Released; an electrical BOM only when its BOM stage is Completed; both only with Store items on every line. | Built: `production/discipline.py` |
| BR-ENG-004 | A Production BOM merge is added to a draft only; merging again replaces the earlier quantities. | Built: `merge_discipline_bom`, `_require_draft` |
| BR-ENG-005 | Release and engineering decisions are not Partner approvals; the freeze approver is the Design head by default (plan Q5). | Proposed |
| BR-ENG-006 | Only Item Master items can be BOM lines; a new item is requested through Store and blocks release until coded. | Built (Design new-item lines); Proposed for all disciplines |
| BR-ENG-007 | The same BOM style app-wide: revisions R0, R1 ... (plan Q6). | Proposed |
| BR-ENG-008 | Push is manual by default; a push never edits an active Production BOM. | Proposed (plan 5.5) |
| BR-ENG-009 | Discipline drawings are released by the discipline head or a user the head assigns (owner decision 2026-10-07); this decision did not cover the BOM approver. | Decision recorded in plan and Electrical / Hydraulic plans |
| BR-ENG-010 | A shortage run counts buy leaves only, and open PRs always reduce the shortage so a gap is not requested twice. | Proposed (plan 5.6) |

## 4. Non-functional requirements
| ID | Category | Requirement |
|---|---|---|
| NFR-ENG-001 | Security | When built, every Engineering route needs the app and tab permission; planners are read-only on BOMs. |
| NFR-ENG-002 | Audit | New models are registered in the audit trail; migration runs keep a report and a crosswalk (plan 12). |
| NFR-ENG-003 | Integrity | Take a database dump and check the database before any production migration run (owner rule after the 2026-10-05 reset). |
| NFR-ENG-004 | Usability | Freeze and release errors list every blocker with the line, item and what to do. |
| NFR-ENG-005 | Compatibility | Existing Design BOM data keeps working; added columns are nullable or defaulted. |
| NFR-ENG-006 | Documents | Generated documents are Word first. |

## 5. Acceptance criteria
| Requirement | Given | When | Then |
|---|---|---|---|
| FR-ENG-006 | An electrical job whose BOM stage is In Progress | A planner merges it into a draft Production BOM | The merge is refused: "The Electrical BOM stage of <job> is in progress. It must be completed (released by the Electrical head or the stage assignee) before Production can merge it." |
| FR-ENG-008 | A released hydraulic BOM with an unlinked component | The merge is run | Refused: "<BOM>: component(s) ... are not linked to an Item Master code. Link each component to its Store item in Hydraulics > Components, then merge again." |
| FR-ENG-003 | A released Design BOM and an ECN that does not list it | A new revision is started under that ECN | 400 "<ECN> doesn't list <BOM> as an affected BOM. Add it to the ECN first, or pick the right ECN." |
| FR-ENG-015 (proposed) | Master R0 with pneumatic neither released nor waived | Submit for freeze | Blocked with every section problem listed (acceptance wording from plan 5.3) |
| FR-ENG-018 (proposed) | A frozen master and 2 vehicles | A shortage run is made, a PR raised, then a second run | The second run shows the PR as open PR, so no double request |

## 6. Traceability
| Requirement | Workflow step | Screen / API | Test |
|---|---|---|---|
| FR-ENG-001 to 004, BR-ENG-001, 002 | Workflows 2.1 | Design > BOMs; `/design/boms*` | `test_design_phases.py` (named in the plan; verify) |
| FR-ENG-005 to 008, BR-ENG-003, 004 | Workflows 2.2 | Production > BOM; `/production/boms/{id}/merge-discipline` | `test_pp_bom_routing_wave2.py`, `test_visibility_production.py` |
| FR-ENG-009 to 025 | Workflows section 3 (proposed) | none | none (`test_engineering.py` planned) |

## Open points
- Owner decision needed: accept, change or drop each Proposed requirement (FR-ENG-009 to 025).
- verify: tests that cover the Design BOM four-eyes rules.

## Related documents
- [Overview](overview.md) · [Workflows](workflows.md) · [Inputs and outputs](io.md) · [plan.md](plan.md)
