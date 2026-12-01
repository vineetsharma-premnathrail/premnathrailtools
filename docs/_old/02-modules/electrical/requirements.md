---
doc_id: ERP-SRS-ELC-001
title: Electrical: requirements (SRS)
category: Requirements
status: Draft
version: 1.0
owner: Vineet Sharma (Project Lead)
audience: Product owner, analysts, developers, testers
last_verified: 2026-11-26
review_cycle: Monthly
---

# Electrical: requirements

## 1. Introduction
These requirements describe what the Electrical module does today (code state 2026-11-25). Items that exist only in the re-scope proposal are listed in section 7 and are not requirements of the built system. Terms: *job* = RRV Electrical Job; *stage* = one of the 20 scope stages; *gate* = the evidence a stage needs before it can be completed. See the [glossary](../../00-overview/glossary.md).

## 2. Functional requirements
Priority: Must / Should / Could. "Verified in" names the code read on 2026-11-25.

| ID | Requirement | Priority | Source | Verified in |
|---|---|---|---|---|
| FR-ELC-001 | The system shall create a job with a unique number `ELJ-YYYY-NNNN` (sequence per year, advisory-locked) and status Draft. | Must | Module design | `service.generate_job_number`, `routes/jobs.py create_job` |
| FR-ELC-002 | The system shall seed the 20 stages on job creation and let the job be linked to an ERP machine and to a Project / Unit; blank customer, RRV model and serial number are filled from them. | Must | Module design | `service.seed_stages`, `jobs.py` |
| FR-ELC-003 | The system shall hold the electrical requirement on the job (system voltage, battery, alternator / charger, applicable standards, customer spec ref., requirement text). | Must | Module design | `models/job.py` |
| FR-ELC-004 | The system shall block completion of a stage until its gate is met and shall return the open gate sentences to the user. | Must | Module design | `service.stage_gate_problems`, `jobs.py complete_stage` |
| FR-ELC-005 | The system shall let a non-mandatory stage be marked Not applicable with a reason, and let a done stage be reopened. | Must | Module design | `jobs.py mark_stage_not_applicable`, `reopen_stage` |
| FR-ELC-006 | The system shall allow a BOM line per component with category, description, optional Store item, make, part number, rating, specification, quantity, UOM, panel, estimated cost, selection and procurement status. | Must | Module design | `routes/bom.py`, `models/bom.py` |
| FR-ELC-007 | The system shall require make and part number before a line is marked Selected or Approved. | Must | Module design | `bom.py _require_selection_fields` |
| FR-ELC-008 | The system shall send a Selected line for approval through the approval engine and apply Approved when the approver decides. | Must | Owner: approvals via central engine | `bom.py submit_bom_selection`, `access._bom_decided` |
| FR-ELC-009 | The system shall let a user raise a PR from a BOM line (prefilled P2P form), link or unlink an existing live PR number, and require a PR before a line is PR Raised or Ordered. | Must | Module design | `bom.py link_purchase_requisition`, `_require_pr_for_status` |
| FR-ELC-010 | The system shall list open BOM lines across jobs on the Purchase Req. tab. | Should | Module design | `bom.py list_purchase_requirements` |
| FR-ELC-011 | The system shall keep a panel list and a cable schedule per job, with bulk status update for cables. | Must | Module design | `routes/panels.py`, `routes/cables.py` |
| FR-ELC-012 | The system shall keep a drawing register with revisions R0, R1 ..., one file per revision, and auto-number a drawing `<job number>-Exx` when no number is typed. | Must | Module design | `routes/drawings.py` |
| FR-ELC-013 | The system shall move a revision draft > submitted > approved / rejected, supersede the previously approved revision on approval, and require a file before submit. | Must | Module design | `drawings.py`, `access.apply_revision_approval` |
| FR-ELC-014 | The system shall require the approver of a revision to be someone other than its preparer. | Must | Four-eyes rule | `drawings.py approve_revision`, approval type default |
| FR-ELC-015 | The system shall record factory and commissioning tests with result pass or fail and let a failed test be cleared only by a retest. | Must | Module design | `routes/testing.py`, `service.open_failure_ids` |
| FR-ELC-016 | The system shall keep a troubleshooting log per job; resolving needs a root cause and corrective action; closing needs the issue resolved first. | Must | Module design | `routes/issues.py` |
| FR-ELC-017 | The system shall raise a final inspection in Quality from the job and read its status for the Inspection & QC stage. | Must | Module design | `jobs.py request_inspection` |
| FR-ELC-018 | The system shall record commissioning and handover details, move the job to Handed Over when the handover stage completes, and allow Close Job only from Handed Over with every stage done or N/A. | Must | Module design | `jobs.py complete_stage`, `close_job` |
| FR-ELC-019 | The system shall let a job be put on hold (freezes stage work), resumed, or cancelled with a reason; cancelling withdraws pending approvals. | Must | Module design | `jobs.py hold_job`, `resume_job`, `cancel_job` |
| FR-ELC-020 | The system shall store job documents by category in SharePoint and stream them through the backend. | Must | Module design | `routes/documents.py` |
| FR-ELC-021 | The system shall show a dashboard with job counts, overdue jobs, pending drawing approvals, open test failures, open and critical issues, purchase pending and QC awaiting. | Should | Module design | `routes/dashboard.py` |
| FR-ELC-022 | The system shall show registers across jobs for drawings, tests, issues and purchase requirements, limited to jobs in the user's data scope. | Should | RBAC design | `routes/*.py` list endpoints, `access.scope_jobs` |
| FR-ELC-023 | The system shall notify lead engineer, stage owners, approvers, preparers and Quality as listed in the workflows document. | Should | Notification rules | `core/events/electrical.py`, route code |
| FR-ELC-024 | The system shall let Production merge a job's electrical BOM into a draft Production BOM when the Electrical BOM stage is completed and every line has an Item Master code. | Should | Production design | `production/discipline.py` |
| FR-ELC-025 | The system shall hide BOM estimated unit costs and the job cost total from users without the BOM costs permission. | Must | Permission model | `service.can_see_costs`, `bom._drop_cost_unless_visible` |

## 3. Business rules
| ID | Rule | Enforced by |
|---|---|---|
| BR-ELC-001 | Stages Electrical Requirement, Electrical BOM, Electrical Testing and RRV Electrical Handover cannot be marked Not applicable. | `service.MANDATORY_STAGES`, `jobs.py` (400) |
| BR-ELC-002 | Stage gates: Requirement needs system voltage and requirement text; Schematics an approved schematic or single line diagram; Component Selection every line Selected with make and part number; Electrical BOM one line; Cable design one cable; Panel design one panel; Component Specification a rating or specification on every line; Drawing / Revision every drawing approved and no open revision; Purchase Requirement no line still To Buy; Wiring installation every cable installed or later; Panel assembly every panel assembled or later; Testing one factory test and no open failure; Inspection & QC passed or conditionally passed inspection; Troubleshooting no open or investigating issue; Commissioning date, one commissioning test and no open failure; Final documentation a test report, commissioning report or O&M manual and no open revision; Handover every other stage done plus handed-over-to name and date; As-built an approved drawing flagged As-built. | `service.stage_gate_problems` |
| BR-ELC-003 | Job status: draft > in progress > handed over > closed; on hold and cancelled are side states. Starting or completing a stage moves a draft to in progress. | `models/job.py`, `service.mark_job_started` |
| BR-ELC-004 | Stage work and child edits are allowed only while the job is draft, in progress or handed over. On hold, closed or cancelled returns 409. | `service.require_working` |
| BR-ELC-005 | Only a draft job with no stage progress can be deleted; otherwise cancel it. | `jobs.py delete_job` |
| BR-ELC-006 | Only a draft or in-progress job can be put on hold; only a draft, in-progress or on-hold job can be cancelled. | `jobs.py` |
| BR-ELC-007 | While a component selection waits for approval its make, part number and selection status cannot change. | `bom._require_not_awaiting` |
| BR-ELC-008 | A BOM line already ordered, received or issued cannot be deleted. | `bom.py delete_bom_item` |
| BR-ELC-009 | An approved drawing cannot be deleted; only the preparer (or admin) can submit a revision; an open revision must be finished or discarded before another starts; the only revision of a drawing cannot be discarded. | `drawings.py` |
| BR-ELC-010 | A passed test needs no retest; a failed test can have one retest; a test with a retest cannot be deleted before the retest; a test with a linked issue cannot be deleted. | `testing.py` |
| BR-ELC-011 | A failure is cleared only when the last test in its retest chain passes. | `service.open_failure_ids` |
| BR-ELC-012 | A failed inspection can be requested again; one that is pending, in progress or passed cannot. | `jobs.py request_inspection` |
| BR-ELC-013 | Only the uploader (or admin) can delete a document; only the logger (or admin) can delete an issue. | `documents.py`, `issues.py` |
| BR-ELC-014 | A selected priority must be one the user's role offers; a lead engineer or stage owner must be allowed by the role's "Assign to" rule. | `jobs.py`, `core/assignee_rules` |
| BR-ELC-015 | Target handover date cannot be before the planned start date; stage end cannot be before its start. | `jobs.py _validate`, `update_stage` |

## 4. Non-functional requirements
| ID | Category | Requirement |
|---|---|---|
| NFR-ELC-001 | Security | Every route requires the Electrical app; tab and feature permissions are deny by default (admins always pass; `restricted_subtabs` in `core/permission_registry.py`). Record access follows data scope and returns 403 naming the user's scope. |
| NFR-ELC-002 | Security | Files are streamed through the backend; raw SharePoint links are never exposed; content responses carry `nosniff`. |
| NFR-ELC-003 | Audit | Every electrical model is registered in the audit trail. |
| NFR-ELC-004 | Integrity | Job mutations lock the job row (`FOR UPDATE` on PostgreSQL); number generation uses advisory locks so two creates cannot draw the same number. |
| NFR-ELC-005 | Usability | Errors state the reason and the fix (for example "Complete (or mark N/A) every earlier stage first"). Gate messages name the tab to use. |
| NFR-ELC-006 | Usability | Create and edit forms use the FormSheet pattern; page links use signed record references. |
| NFR-ELC-007 | Performance | Gates are computed from one aggregate snapshot per job so the job page needs a handful of queries, not one per stage. |
| NFR-ELC-008 | Reliability | Storage not configured returns 503 with the administrator action. |

## 5. Acceptance criteria
| Requirement | Given | When | Then |
|---|---|---|---|
| FR-ELC-004 | A job whose Electrical BOM stage has no BOM lines | The user clicks complete on that stage | 409 "'Electrical BOM' can't be completed yet. Add at least one component line on the BOM tab." |
| FR-ELC-005 / BR-ELC-001 | Any job | The user marks Electrical Testing Not applicable | 400 "'Electrical Testing' is required on every RRV electrical job and can't be marked not applicable." |
| FR-ELC-008 | A line with make and part number, status Selected | The user submits it | The approval request is created; Make and Part Number cannot change until it is decided |
| FR-ELC-013 / FR-ELC-014 | A draft revision with a file, prepared by user A | User A tries to approve it | 403 "You prepared this revision, so someone else has to approve it (four-eyes check)..." |
| FR-ELC-015 | A failed factory test | The tester records a passing retest | The failure no longer counts and the Electrical Testing gate clears |
| FR-ELC-017 | A job in progress | The user requests QC inspection | A pending final inspection exists with batch number = job number and Quality users are notified |
| FR-ELC-018 | All 19 other stages done or N/A and handover details filled | The user completes RRV Electrical Handover | Job status becomes Handed Over; Close Job is offered |

## 6. Traceability
| Requirement | Workflow step | Screen / API | Test (file under `backend/app/tests/`) |
|---|---|---|---|
| FR-ELC-001, 002, 004, 005, 018, 019 | Workflows 2.1, 2.2, 2.9 | RRV Jobs; `/electrical/jobs*` | `test_electrical.py`, `test_cov_electrical_jobs_drawings.py` |
| FR-ELC-006 to 010, 025 | Workflows 2.3, 2.4 | Job > BOM; `/electrical/jobs/{id}/bom*` | `test_cov_electrical_bom_cables_tests.py`, `test_electrical_central_authz.py` |
| FR-ELC-011 | Workflow 2.2 | Job > Panels, Cables | `test_cov_electrical_bom_cables_tests.py` |
| FR-ELC-012 to 014 | Workflow 2.5 | Job > Drawings; Drawings tab | `test_cov_electrical_jobs_drawings.py`, `test_electrical_central_authz.py` |
| FR-ELC-015 | Workflow 2.6 | Job > Tests; Testing tab | `test_electrical.py`, `test_cov_electrical_bom_cables_tests.py` |
| FR-ELC-016 | Workflow 2.7 | Job > Troubleshooting | `test_electrical.py` |
| FR-ELC-017 | Workflow 2.8 | Job > QC & Handover | `test_electrical.py` |
| NFR-ELC-001 | all | all routes | `test_electrical_access_gates.py`, `test_idor_rnd_electrical.py` |
| BR-ELC-014 | 2.1 | Job form pickers | `test_assignee_rules_design_electrical_hydraulic.py` |
| FR-ELC-024 | 2.10 | Production BOM merge | `test_pp_bom_routing_wave2.py`, `test_visibility_production.py` |

## 7. Proposed, not built (from the re-scope plan)
Not requirements of the current system; kept so the owner can decide. Source: [rescope-plan.md](rescope-plan.md), owner decision 2026-10-07 on drawing release authority.
- Reduce 20 stages to 8; retire system design, panel design and assembly, troubleshooting, commissioning and handover from Electrical.
- Move drawings to the Design register; electrical drawings released by the Electrical head or a user the head assigns (decided 2026-10-07).
- Move BOM lines to the shared BOM tables with mandatory Item Master code.
- Link a job to an RRV Build and gate Production's Electrical Integration stage on the package, with an installation checklist.
- Reports and Settings tabs.

## Open points
- verify: acceptance texts were taken from code messages; confirm wording in the browser before sign-off.
- verify: a test exists for FR-ELC-021 (dashboard).
- Owner decision needed: whether the re-scope (section 7) is still wanted, since the Hydraulic module has already retired features while Electrical has not.

## Related documents
- [Overview](overview.md) · [Workflows](workflows.md) · [Inputs and outputs](io.md)
- [Electrical API](../../12-reference/api/electrical.md) · [Permissions](../../12-reference/permissions.md)
