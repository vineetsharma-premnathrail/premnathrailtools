---
doc_id: ERP-MOD-DSN-001
title: Design: overview
category: Module
status: Draft
version: 2.0
owner: Vineet Sharma (Project Lead)
audience: Product owner, developers, analysts, administrators
last_verified: 2026-11-25
review_cycle: Monthly
---

# Design: overview

## 1. Purpose and place in the business flow
Design is the step after R&D in the core flow: **Customer > BD > R&D > Design/EHP > BOM > Store/Purchase > Production > QC > Dispatch > Commissioning > Machine > Service > Finance.**
It is the controlled register of engineering documents (drawings, specifications, calculations, datasheets, schematics and similar) and of engineering BOMs. One rule drives the module: **only a released revision is the controlled revision.** Every released revision was checked by one named person and approved by a different one; every earlier revision is kept, marked superseded, and can still be opened. Design also takes in design requests (from BD, projects, R&D or inside Design), sends released drawings to customers for approval, and runs engineering changes (ECR then ECN) across Production, Purchase, Store, Quality and projects.

This version replaces the 2026-09-29 overview (`version 1.0`), which covered only documents, a five-tab menu and a simple ECN. BOMs, ECRs, customer submissions, the team roles, requests, the library and the approval-engine hand-over were added later.

## 2. Scope
| In scope | Out of scope / deferred |
|---|---|
| Drawings and documents with revisions R0, R1... (files in SharePoint), check and approval, supersede, obsolete, reactivate | In-browser CAD viewing or markup (PDF and images preview; CAD files download) |
| Engineering BOMs with revisions, lines by Item Master code, explosion, CSV export, new-item requests to Store | Automatic release of a changed Production BOM (an ECN release asks Production to raise a draft revision of its BOM and flags open work orders; a person completes it, see Open points) |
| Customer submissions (transmittals), customer response, comment actions, held revisions waiting for the customer | Customer portal; emails to the customer (the Design head sends the transmittal by the usual channel and records the answer) |
| ECR (change request) with impact check, change board vote and decision; ECN with effectivity and stock or WIP disposition; department acknowledgements | Linking a calculation of R&D to a drawing |
| Design requests (incoming work) with lead designer, revisable requirement, deliverables and PM task link | Planning and time tracking (PM owns tasks) |
| Library: standards, standard parts, approved makes, templates, review checklists | Electrical and Hydraulic & Pneumatic drawing registers (they have their own modules; Design carries a `discipline` column) |
| Reports and Master Document List export | |
| Design team roles and Settings | |

## 3. Screens and navigation
Tab names are those of the Role editor and the screen menu. The gear next to the bell opens **Settings**.

| Tab / screen | Route | Purpose | Main actions |
|---|---|---|---|
| Dashboard | `/dashboard/design` | Counts (active documents, in review, in approval, released), waiting on me, recent releases | Open a waiting item |
| Requests | `/dashboard/design/project-work`, `/requests/[id]` | Incoming design work, status, lead designer | Raise request, accept, start, hold, complete, cancel, revise requirement |
| My Work | `/dashboard/design/tasks` | Everything waiting on me: check, approve, release, returned drafts, ECN approve, implement, acknowledge, ECR vote and decide, customer comments; also PM tasks of the designer with linked deliverables | Open the record and act |
| Drawings | `/dashboard/design/documents`, `/new`, `/[id]` | Document register and drawing page (revisions, files, workflow bar, history, where used, submissions, timeline) | New document, edit, upload files, submit, check, approve, release, recall, new revision, obsolete |
| BOMs | `/dashboard/design/boms`, `/new`, `/[id]` | BOM register and BOM page (revisions, lines, explosion, export) | New BOM, edit lines, import lines from Excel, submit, check, release, export |
| Reviews & Approvals | `/dashboard/design/reviews`, `/reviews/submissions/new`, `/[id]` | Customer submissions: prepare, send, record response, comment actions | New submission, Send, record response, close action |
| Changes | `/dashboard/design/change-notices`, `/change-requests/new`, `/[id]` | ECR and ECN registers | Raise ECR, impact check, vote, decide, create ECN, release ECN, acknowledge |
| Library | `/dashboard/design/library` | Standards, standard parts, approved makes, templates, review checklists | Add, edit, delete; attach files |
| Reports | `/dashboard/design/reports` | Register summary and reports | Open report, export Master Document List (CSV) |
| Settings (gear) | `/dashboard/design/settings` | Team, change board, ECN acknowledgers, default approver, response and overdue days | Edit if allowed |

## 4. Roles and access
Permission ids follow `module:tab:action`; the catalogue is in [Permissions](../../12-reference/permissions.md), section Design. A Design role is a team role set in Settings, separate from the permission matrix; both must allow an action.

| Role / grant | Can do | Data scope |
|---|---|---|
| **Designer** (team) | Creates drawings and BOMs, revises, uploads files, submits, impact-checks ECRs, takes tasks | Central data scope: own or assigned (author, checker, approver, owner, lead designer, board member) unless the role is wider |
| **Reviewer** (team) | Can be named checker; everything a designer can | Same |
| **Head** (team) | Can be named approver; accepts requests; sends and records customer submissions; decides ECRs; creates ECNs; releases held revisions; manages library standards and templates | Same |
| **Viewer** (Design app, not on the team) | Sees released drawings and BOMs; opens released files; raises an ECR; comments | Released records only |
| **Admin** | Manages and sees everything; stands in as manager of a draft; reactivates obsolete records; does **not** decide: the head-for-decision actions need a real team head (owner decision on 2026-11-04) | All |
| No team set up yet | Every Design user acts as designer and head; anyone may be named checker or approver. Switching the team on is a deliberate step in Settings | |
| Feature grants | `documents.check_release`, `boms.check_release`, `change_notices.ecr_*`, `ecn_*`, `cost_impact`, `reviews.customer_*`, `project_work.*`, library sub-tabs, "Assign to" pickers (owner, checker, lead designer, comment actions) | Gate applies only to roles that hold the tab; record rules stay |

Four-eyes rules: the checker and the approver are two different active people with the Design app; neither is the author; with a team set up, the checker must be a reviewer or head and the approver a head.

## 5. Approvals
Workflows are maintained in Organization > Approval workflows. See [Approval types](../../12-reference/approval-types.md); workflows start switched **off**.

| Document type | Approver rule | Setting that controls it |
|---|---|---|
| `design.document_revision` Drawing / document revision release | Stage "Check" = the checker named at submission; stage "Approval" = the approver named at submission; four-eyes enforced; held at "Approved" when the customer must approve | Approval workflow switch; permission `design:documents:approve` / feature `check_release` |
| `design.bom_revision` BOM revision release | Same, with release blockers checked first | Same, `design:boms:approve` |
| `design.change_notice` ECN without an ECR | The approver named on the ECN | `design:change_notices:approve` |
| ECR decision and ECN made from an approved ECR | Not in the engine: the change board votes, the Design head decides, the ECN starts approved | Settings > Change board |
| Customer submission response | Design head records it | Feature `reviews.customer_response` |

Important: with the workflow switched off, submitting a revision approves it at once in the engine, so the revision is released on submit with no check (see Open points).

## 6. Data
Full columns: [Database dictionary: design](../../12-reference/database/design.md) (29 tables).

| Number series | Format (year in the number, running count of four digits) | Source |
|---|---|---|
| Document | `<TYPE>-YYYY-NNNN`; TYPE: GA, DWG, ASM, SCH, SPC, CAL, DS, PRC, MAN, BOM, WD, HRN, HYC, PNC, PNL, DOC | `service.generate_document_number` |
| Revision | `R0`, `R1`... (BOM revisions are labelled in the same way) | `service.revision_label` |
| BOM | `BOM-YYYY-NNNN` | `routes/boms.py` |
| ECR | `ECR-YYYY-NNNN` | `routes/change_requests.py` |
| ECN | `ECN-YYYY-NNNN` | `service.generate_ecn_number` |
| Design request | `DRQ-YYYY-NNNN` | `routes/requests.py` |
| Customer submission | `TRN-YYYY-NNNN` | `routes/submissions.py` |

| Table group | Tables |
|---|---|
| Documents | `design_documents`, `design_document_revisions`, `design_revision_files`, `design_review_results`, `design_events` |
| BOMs | `design_boms`, `design_bom_revisions`, `design_bom_lines` (each line carries `store_item_id`, never an item name) |
| Changes | `design_change_requests`, `design_change_request_items`, `design_ecr_votes`, `design_change_notices`, `design_change_notice_documents`, `design_change_notice_boms`, `design_ecn_acknowledgements` |
| Customer | `design_customer_submissions`, `design_submission_lines`, `design_submission_comments` |
| Requests | `design_requests`, `design_requirement_revisions`, `design_task_deliverables` |
| Library and settings | `design_standards`, `design_standard_parts`, `design_item_approved_makes`, `design_templates`, `design_checklists`, `design_checklist_items`, `design_settings` (single row), `design_team_members` |

Files are stored in SharePoint under `Design-media/<document number>/<revision>/`; only metadata and history are in the database. Page links use signed record references.

## 7. Interfaces
- API: [API reference: design](../../12-reference/api/design.md) (139 operations). Routers: `documents`, `revisions`, `boms`, `change_requests`, `change_notices`, `submissions`, `requests`, `library`, `lookups`, `reports`/`insights`, `dashboard`, `settings`.
- Notifications: [events](../../12-reference/notification-events.md), group `design`. Approval requests, change-board votes and overdue reminders go to bell and Teams; results go to the bell.
- Jobs: [scheduled jobs](../../12-reference/scheduled-jobs.md): `design_reminders` (customer response overdue weekly, review overdue, request overdue daily, ECN acknowledgement pending after 3 days).
- Other modules:

| Module | Link |
|---|---|
| CRM | A design request can point to a CRM inquiry or tender; documents and submissions point to a CRM customer organization |
| R&D | A design request can come from R&D (source `rnd`); R&D tasks may go to Design engineers; no data is shared yet |
| Project Management | Documents, BOMs, ECRs, ECNs and submissions can link a PM project or a machine; requests can link a project WBS; PM tasks can link a drawing or BOM as deliverable |
| Store / Item Master | BOM products and lines, document part link, standard parts, approved makes; unknown parts become new-item requests to Store |
| Purchase, Store, Production | Told when a BOM is released; Production BOM and open work orders are updated or flagged when an ECN is released |
| Quality | An ECR can cite an NCR or CAPA |
| Sales orders (Order Projects) | The first customer approval of the drawings of an order can bring its drawing-approval billing milestone due; a confirmed order can open a design request |
| Approval engine | Drawing, BOM and ECN approvals |

## 8. Settings (gear icon)
| Switch | Default | Effect |
|---|---|---|
| Team (designer, reviewer, head) | empty | Empty = everyone is designer and head. Once set: checker must be reviewer or head, approver must be head, viewers see released records only. At least one head is required |
| Change board | none | Members asked to vote on each ECR (copied at impact check; the impact check can change the list for that ECR) |
| ECN acknowledgers (production, purchase, store, quality, project) | none | Named people acknowledge for their department; without names the department's app users are told |
| Default approver | none | Receives head alerts while no head is on the team |
| Customer response days | 14 | Days a customer submission may wait before the response is overdue |
| Review overdue days | 7 | Days a check or approval may wait before the reminder |
| Approval workflows (Organization) | off | Whether the check and approval stages apply |

## 9. Known limits and deferred items
- No in-browser CAD viewing.
- No customer portal or email to the customer.
- An ECN can start without an ECR (older route); the approval engine covers only that path.
- An unreleased drawing needs no ECR (it is simply changed in draft).

## Open points
- verify: with the approval workflow for `design.document_revision` switched off, `engine.submit` finishes the request approved at once and the route releases the revision on submit. Confirm the production setting and whether this is intended.
- verify: Production BOM update on ECN release (`production/ecm.py` `on_ecn_implemented`) was named in code but not read; check the real behaviour before describing it to users.
- verify: the Order Project billing hook (`on_customer_approval`) was read by name only.
- verify: `core/events/design.py` role events and reminder cadences were taken from the generated notification list, not re-read.
- verify: the team-role label "viewer" has no row in `design_team_members`; it means "holds the Design app but is not on the team".

## Related documents
- [Requirements](requirements.md) · [Workflows](workflows.md) · [Inputs and outputs](io.md)
- [API: design](../../12-reference/api/design.md) · [Database: design](../../12-reference/database/design.md) · [Permissions](../../12-reference/permissions.md) · [Approval types](../../12-reference/approval-types.md) · [Notification events](../../12-reference/notification-events.md)
- [R&D overview](../rnd/overview.md)
