---
doc_id: ERP-SRS-DSN-001
title: Design: requirements (SRS)
category: Requirements
status: Draft
version: 1.0
owner: Vineet Sharma (Project Lead)
audience: Product owner, analysts, developers, testers
last_verified: 2026-11-26
review_cycle: Monthly
---

# Design: requirements

## 1. Introduction
This document lists what the Design module must do, as built on 2026-11-25: controlled drawings and documents with revisions, BOMs and BOM lines, customer approval, ECR and ECN, design requests, library, reports, team roles and settings. It implements BRD item BR-08 (Engineering Document Control). Terms: see the [glossary](../../00-overview/glossary.md). "Head" means a member of the Design team with role head (set in Design > Settings).

## 2. Functional requirements
| ID | Requirement | Priority | Source (decision, owner, standard) | Verified in |
|---|---|---|---|---|
| FR-DSN-001 | The system shall create a controlled document with a generated number `<TYPE>-YYYY-NNNN`, its R0 draft revision, type, discipline, optional links (project, machine, Item Master part, department, customer, standard, design request, legacy number). | Must | BRD BR-08 | `routes/documents.py`, `service.generate_document_number` |
| FR-DSN-002 | The system shall keep revisions R0, R1... per document, each with its own files, change summary, checker, approver and dates, and keep superseded revisions retrievable. | Must | BR-08, ISO 9001 7.5 | `models/document.py` |
| FR-DSN-003 | The system shall store each revision's files (controlled print, native CAD, supporting) in SharePoint, allow add and remove only while the revision is a draft, and stream them through the application. | Must | Security | `routes/revisions.py` `upload_files`, `get_file_content` |
| FR-DSN-004 | The system shall let the author, owner or an admin submit a draft revision after naming a checker and an approver, with at least one file and (from R1) a change summary. | Must | BR-08 | `routes/revisions.py` `submit_revision` |
| FR-DSN-005 | The system shall enforce four-eyes: the checker and approver are different active people with the Design app, neither is the author; with a team set up the checker is a reviewer or head and the approver is a head. | Must | Maker-checker rule | `service.validate_signatories`, `access.check_signatory_role` |
| FR-DSN-006 | The system shall let the named checker pass or return a revision (a comment is mandatory on return), recording answers to the active review checklist, and pass only when every item is answered and none is "Not OK". | Must | Design plan | `routes/revisions.py` `review_revision`, `checklists.record_answers` |
| FR-DSN-007 | The system shall let the named approver release or return a revision; releasing shall supersede the previously released revision in the same transaction. | Must | BR-08 | `release_revision` |
| FR-DSN-008 | The system shall hold a revision of a document flagged "customer approval required" at "Approved" after the internal approval until a customer submission records the customer's approval for exactly that revision. | Must | Design plan rule 6 | `approvals._doc_decided`, `release_customer_approved` |
| FR-DSN-009 | The system shall let the author recall a revision in review or approval back to draft, and discard a draft R1 or later. | Must | Design plan | `check_recall`, `check_discard_revision` |
| FR-DSN-010 | The system shall allow one open revision per document, and a new revision only from a released revision (or one the customer rejected) with a change summary. | Must | Design plan | `service.check_new_revision` |
| FR-DSN-011 | The system shall mark a released document obsolete (owner or admin, reason required, no open revision), let an admin reactivate it, and refuse to delete a document that was ever released or sent towards the customer. | Must | ISO 9001 7.5.3 | `check_obsolete`, `check_delete_document` |
| FR-DSN-012 | The system shall provide a document register with filters and display status (draft, in review, in approval, approved awaiting customer, released, released with revision in progress, rejected by customer, obsolete) and show only released documents to people who are not on the team. | Must | Role design | `service.display_status`, `routes/documents.py` |
| FR-DSN-013 | The system shall create an engineering BOM for an active Item Master product with revisions, lines by `store_item_id`, quantity, unit, optional drawing, make or buy, and remarks; a line can name a new item that Store must create. | Must | Item Master rule (owner 2026-10-11) | `routes/boms.py`, `models/bom.py` |
| FR-DSN-014 | The system shall load BOM lines from an Excel or CSV file into the form (nothing saved until the form is saved), up to 1000 lines per BOM level, and report row errors. | Should | Design plan | `import_bom_lines`, `test_design_bom_import_lines.py` |
| FR-DSN-015 | The system shall run BOM revisions through the same check and release flow as drawings and shall block release while a line has no item code, its item is not active, or its drawing is missing, obsolete or not released. | Must | Design plan | `bom_service.line_blockers`, `release_bom_revision` |
| FR-DSN-016 | The system shall freeze at release which drawing revision each BOM line was built to, and tell Store, Purchase and Production when a BOM is released. | Must | Design plan | `snapshot_drawing_revisions`, `release_bom_revision` |
| FR-DSN-017 | The system shall show a multi-level explosion of a BOM through its sub-assembly BOMs, export it as CSV for Store and Purchase, and show where an item or drawing is used. | Must | Design plan | `explode_bom`, `export_bom`, `where_used` |
| FR-DSN-018 | The system shall let anyone with the Design app raise an ECR that lists at least one released drawing or BOM, with source, urgency, reason and proposed change. | Must | Change design | `routes/change_requests.py` |
| FR-DSN-019 | The system shall let the Design team record an ECR's impact (stock, open orders, cost, delivery days) and set its change board, then let each board member vote Approve, Reject or Defer (comment needed unless Approve). | Must | Change design | `record_impact`, `vote` |
| FR-DSN-020 | The system shall let only the Design head decide an ECR (Approved, Rejected, Deferred) once every board member has voted; admin alone shall not suffice; a deferred ECR can be reopened. | Must | Owner decision 2026-11-04 | `decide`, `reopen`, `access.require_head_for_decision` |
| FR-DSN-021 | The system shall turn an approved ECR into an ECN that starts approved, copying the affected drawings and BOMs, with effectivity (immediate, date, serial, next order, project) and stock and WIP disposition (use up, rework, scrap, not applicable). | Must | Change design | `create_ecn` |
| FR-DSN-022 | The system shall allow revisions of affected drawings and BOMs to be raised under an open ECN, and mark the ECN "Released" only when every affected item has a released revision under it. | Must | BR-08 | `implement_change_notice` |
| FR-DSN-023 | The system shall ask the departments (production, purchase, store, quality, and project when linked) to acknowledge a released ECN and close it when all have acknowledged. | Must | Change design | `acknowledge_change_notice` |
| FR-DSN-024 | The system shall support an ECN without an ECR (draft, submitted, approved or rejected by the named approver) through the central approval engine. | Should | Legacy path | `approvals._ecn_decided`, `routes/change_notices.py` |
| FR-DSN-025 | The system shall let the Design team prepare a customer submission (TRN) of drawing revisions that are approved internally and waiting for the customer, let the head send it, and let the head record the customer's verdict per drawing (Approved, Approved with comments, Rejected). | Must | Customer approval design | `routes/submissions.py` |
| FR-DSN-026 | The system shall turn a customer comment into an action assigned to a designer, closable by the assignee or the head, and mark a rejected revision "Rejected by customer" so the fix goes out as the next revision. | Must | Customer approval design | `record_response`, `close_action` |
| FR-DSN-027 | The system shall take in design requests (DRQ) from BD, a project, R&D or inside Design, with a revisable technical requirement and a "changed since your review" flag for the lead designer. | Must | Design module decisions | `routes/requests.py` |
| FR-DSN-028 | The system shall let the head accept a request with a lead designer, start, hold (reason), resume, complete, cancel (reason) and reopen (reason) it, show who it waits on, and link drawings or BOMs as deliverables of a PM task. | Must | Design module decisions | `change_status`, `set_waiting`, `link_deliverable` |
| FR-DSN-029 | The system shall keep a library of standards (with file), standard parts, approved makes per item, templates and review checklists (one active checklist per document type and discipline). | Should | Design plan | `routes/library.py` |
| FR-DSN-030 | The system shall show everything waiting on the user (check, approve, release, returned drafts, ECN actions, ECR vote and decision, customer comments) and a dashboard of counts and recent releases. | Must | Design plan | `routes/dashboard.py` |
| FR-DSN-031 | The system shall provide reports: register summary (by type, discipline, status, releases by month, average cycle days, average returns), Master Document List CSV, revision history, change register, customer approvals, first-time-right, milestone status and workload. | Should | ISO 9001 7.5 | `routes/reports.py`, `routes/insights.py` |
| FR-DSN-032 | The system shall let a role hide form sections, page sections, register columns and coded values, and shall also refuse hidden values on the server. | Should | Feature permissions | `core/features/design.py` |
| FR-DSN-033 | The system shall remind about checks and approvals waiting too long, customer responses past due, requests past due, and ECN acknowledgements pending. | Should | Design plan | Job `design_reminders` |

## 3. Business rules
| ID | Rule | Enforced by |
|---|---|---|
| BR-DSN-001 | Only a released revision is controlled; at most one revision of a document is released at a time. | `release_revision` with row lock |
| BR-DSN-002 | The checker and approver are two different people; neither is the author. Only the named checker or approver (or, when the engine is on, a delegate or escalation target) can decide; an admin has no exemption and reassigns a stuck step in My Approvals instead. | `service.check_review`, `check_approve`, `approvals.can_decide` |
| BR-DSN-003 | Returning a revision always needs a comment; returning increments `returned_count` and sets it back to draft. | `review_revision`, `approvals._doc_decided` |
| BR-DSN-004 | A document has one open revision at a time; a new revision needs a released one (or a customer rejection) and a change summary. | `check_new_revision` |
| BR-DSN-005 | Files of a revision change only while it is a draft; released files are permanent. A second file with the same name on a revision is refused. | `check_manage_draft`, `upload_files` |
| BR-DSN-006 | A document that was ever released cannot be deleted, only made obsolete; obsolete needs a reason and no open revision; only an admin reactivates. | `check_delete_document`, `check_obsolete`, `check_reactivate` |
| BR-DSN-007 | Document type fixes the number prefix and cannot change after creation. | `models/document.py` |
| BR-DSN-008 | With no team set up, every Design user acts as designer and head; with a team set up at least one head is required. | `access.is_head`, `routes/settings.py` |
| BR-DSN-009 | Head-for-decision actions (decide an ECR, reopen a deferred ECR, release a held revision, record a customer response) need a real team head; admin is not enough. A release of a held revision may also be done by the revision's named approver. | `access.is_head_for_decision`, `check_release` |
| BR-DSN-010 | A revision of a document flagged "customer approval required" is released only after a submission records "Approved" or "Approved with comments" for that exact revision. | `release_customer_approved` |
| BR-DSN-011 | A revision can be submitted on a customer submission only if it is approved internally; one open submission per revision; one revision per drawing per submission. | `submissions._validate_lines` |
| BR-DSN-012 | Customer responses are final per line; a comment is mandatory for "Approved with comments" and "Rejected". A submission with an answered line cannot be cancelled. | `record_response`, `cancel_submission` |
| BR-DSN-013 | A BOM line carries `store_item_id`; an item is never matched by name. A new-item line blocks release until Store creates the code and the line is linked. | `bom_service.line_blockers` |
| BR-DSN-014 | An assembly BOM cannot contain its own product; one level holds at most 1000 lines. | `_build_lines`, `import_bom_lines` |
| BR-DSN-015 | An ECR lists only released drawings or BOMs; an unreleased item is changed in draft. | `change_requests._set_items` |
| BR-DSN-016 | The ECR board votes only after the impact check; the head decides only after every board member voted; only an approved ECR becomes an ECN, and one active ECN per ECR. | `check_vote`, `decide`, `create_ecn` |
| BR-DSN-017 | A revision linked to an ECN needs that ECN open (approved) and listing the document or BOM. An ECN with a released revision under it cannot be cancelled; one with revisions in flight needs those recalled or settled first. | `validate_ecn_link`, `check_ecn_cancel` |
| BR-DSN-018 | An ECN is released only when every affected document and BOM has a released revision under it; effectivity is fixed once released. | `implement_change_notice`, `update_effectivity` |
| BR-DSN-019 | Only people named in Settings, or holders of the department's app, acknowledge for that department; admin is not enough. | `can_acknowledge` |
| BR-DSN-020 | A request is accepted only with a lead designer; hold, cancel and reopen need a reason. | `change_status` |
| BR-DSN-021 | Cost impact of ECRs is hidden from roles without `change_notices.cost_impact`. | `_responses`, `record_impact` |
| BR-DSN-022 | A library standard cited by drawings cannot be deleted, only marked "not current"; one active checklist per document type and discipline. | `library.delete_standard`, `_ensure_unique` |
| BR-DSN-023 | A page link to a Design record uses a signed record reference. | `recordPath`, `useRecordId` |

## 4. Non-functional requirements
| ID | Category | Requirement |
|---|---|---|
| NFR-DSN-001 | Security | Every route needs the `design` app; list routes need the tab; actions need the tab action, feature and record rules (default deny). Records follow the central data scope (own, assigned, wider); a viewer sees only released records. |
| NFR-DSN-002 | Security | Files are streamed through the application token with a server-derived content type; only PDF and common images open inline, all else downloads. |
| NFR-DSN-003 | Audit | Every state change writes a `design_events` row (timeline) and the ORM audit trail records field changes; approvals are kept by the engine. |
| NFR-DSN-004 | Concurrency | Every state change row-locks the revision, BOM, ECR, ECN or submission and returns 409 if the status already moved; BOMs use an optimistic lock version; number generation uses an advisory lock on PostgreSQL. |
| NFR-DSN-005 | Usability | Error messages name the record and say what to do next (for example "DWG-2026-0004 R1 is in review ... only the named checker can pass or return it ..."). |
| NFR-DSN-006 | Usability | Forms use the popup standard; the detail pages offer only the actions the server lists as allowed. |
| NFR-DSN-007 | Performance | The ECR list is capped at 1000 rows; BOM import at 1000 lines; register queries are filtered on indexed status, type and owner. |
| NFR-DSN-008 | Compliance | The Master Document List export and the retained superseded revisions support ISO 9001 7.5 audits. |

## 5. Acceptance criteria
| Requirement | Given | When | Then |
|---|---|---|---|
| FR-DSN-004 | A draft R1 without a change summary | The author submits | 400 "... needs a change summary - say what changed from the previous revision and why." |
| FR-DSN-004 | A draft without files | The author submits | 400 "... has no files yet. Upload the drawing/document itself before submitting it for review." |
| FR-DSN-005 | The author is also picked as checker | Signatories are saved | 400 "... wrote this revision, so they can't also be its checker - pick another engineer." |
| FR-DSN-006 | A checklist with an item marked Not OK | The checker presses pass | 400 "... has n checklist item(s) marked Not OK ... Return it to the author instead of passing it." |
| FR-DSN-007 | R0 released, R1 approved | The approver releases R1 | R1 is released, R0 is superseded, owner and author told |
| FR-DSN-008 | A document needs customer approval | The approver approves R1 | R1 stays "Approved", owner and heads told to add it to a customer submission |
| FR-DSN-008 | R1 is "Approved" with no submission answer | The head releases it | 409 "... needs the customer's approval before release, and no customer submission has recorded it yet ..." |
| FR-DSN-010 | R1 is open | Someone starts R2 | 409 "... is already open (...). Finish or discard it before starting another revision." |
| FR-DSN-011 | A document was released | Someone deletes it | 409 "... has been released, so it's a controlled record and can't be deleted. Mark it obsolete instead." |
| FR-DSN-015 | A BOM line has no item code | The approver releases | 409 "... can't be released yet: Line n (...) has no item code yet ..." |
| FR-DSN-020 | An ECR has a board member who has not voted | The head decides | 409 "Waiting for the change board: names haven't voted ..." |
| FR-DSN-020 | An admin who is not a team head | Decides an ECR | 403 "Only the Design head (chair of the change board) decides an ECR - being an admin is not enough ..." |
| FR-DSN-022 | One affected document has no released revision | Someone releases the ECN | 409 "ECN-... can't be marked implemented yet - these documents don't have a released revision under it: ..." |
| FR-DSN-025 | A revision is "approved" and not on an open submission | The Design team adds it to a submission | It is accepted; a revision in another state is refused with its status |
| FR-DSN-026 | A line is "Rejected" without a comment | The head records the response | 400 "Write down the customer's comments for ... - the designer needs them for the next revision." |

## 6. Traceability
| Requirement | Workflow step | Screen / API | Test (file) |
|---|---|---|---|
| FR-DSN-001 to 012 | Workflow 1 | Drawings; `/design/documents`, `/design/revisions` | `test_design.py`, `test_design_phases.py`, `test_design_review_fixes.py`, `test_design_review_fixes_2.py` |
| FR-DSN-006 | Workflow 1, steps 4 and 5 | Check panel; `/design/revisions/{id}/review` | `test_design_phases.py` |
| FR-DSN-007, 008 | Workflow 1 and 2 | `/design/revisions/{id}/approve`, `/release` | `test_design_central_approvals.py`, `test_design_phases.py` |
| FR-DSN-013 to 017 | Workflow 3 | BOMs; `/design/boms` | `test_design_phases.py`, `test_design_bom_import_lines.py`, `test_design_central_approvals.py` |
| FR-DSN-018 to 024 | Workflow 4 | Changes; `/design/change-requests`, `/design/change-notices` | `test_design_phases.py`, `test_design.py` |
| FR-DSN-025, 026 | Workflow 2 | Reviews & Approvals; `/design/submissions` | `test_design_phases.py` |
| FR-DSN-027, 028 | Workflow 5 | Requests; `/design/requests` | `test_design_phases.py` (verify) |
| FR-DSN-029 | Workflow 6 | Library; `/design/library` | verify: no dedicated test found |
| FR-DSN-030, 031 | Workflow 7 | Dashboard, My Work, Reports | verify: no dedicated test found |
| FR-DSN-032 | n/a | Role editor, Visibility and features | `test_design_features.py` |
| FR-DSN-033 | Workflow 7 | Job `design_reminders` | `test_design_phases.py::test_library_reports_dashboard_and_reminders`, `test_design_review_fixes.py::test_bom_stuck_in_review_gets_reminder_and_dashboard_flag` |

## Open points
- verify: test-file mapping for requests, library and reports was done by file name; open the files to confirm coverage.
- verify: acceptance messages are from the code and may drift; re-check before quoting.
- verify: whether `design.document_revision` approval workflow is switched on in production (see overview, Open points). If it is off, a submit releases at once, which contradicts FR-DSN-006 and FR-DSN-007.

## Related documents
- [Overview](overview.md) · [Workflows](workflows.md) · [Inputs and outputs](io.md)
- [API: design](../../12-reference/api/design.md) · [Permissions](../../12-reference/permissions.md)
