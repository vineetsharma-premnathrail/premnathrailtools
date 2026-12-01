---
doc_id: ERP-IO-RND-001
title: R&D: inputs and outputs
category: Input/Output
status: Draft
version: 1.0
owner: Vineet Sharma (Project Lead)
audience: Business users, analysts, developers, support
last_verified: 2026-11-25
review_cycle: Monthly
---

# R&D: inputs and outputs

## 1. Inputs

### 1.1 Forms
| Form | Field | Type | Required | Validation / limits | Notes |
|---|---|---|---|---|---|
| Accept (requirement) | Remarks | Text | No | Latest revision only; revision must be "submitted" | Confirm dialog, no browser dialog |
| Respond to BD | Remarks, files | Text, files | One of the two | Delay reason needed when answered after the due date | Files saved on the CRM record flagged shared via TOR |
| Respond to BD (after a question) | How BD told R&D (portal, phone, email, meeting), note | Choice, text | Yes while a BD answer is owed | Note at least 10 characters | R&D is not late for the waiting time |
| Ask BD for details | Question | Text | Yes | No files allowed | Request stays open |
| Close request | Reason | Text | Yes | At least 10 characters, up to 2000 | Revision becomes "Closed by R&D" |
| Create Task | Type | Choice | Yes | Requirement, Prototype or Project | Requirement must be accepted |
| Create Task | Requirement, project, PM project or machine | Picker | Yes | Only records the user may open | Prototype task needs a project lead, an admin, or a role with task Create inside the R&D Edit scope |
| Create Task | Task name (title) | Text | Yes | Up to 200 characters | |
| Create Task | Assignee | Picker | Yes | Active user; role "Assign to" rule applies | Gives the assignee access to the requirement |
| Create Task | Due date | Date | Yes | | Original due date is kept |
| Create Task | Start date, priority, remarks, checklist, attachments | Date, Standard or Urgent, text, steps, files | No | Checklist up to 50 steps of up to 300 characters | Checklist sets progress; roles can hide sections |
| Update task | Work status, ticked steps, progress, note, files | Choice, ticks, 0 to 100, text | No | Progress must be a whole number 0 to 100; typed progress refused when a checklist exists | Work status: Not started, In progress, On hold |
| Re-date task | Reason, new completion date | Text, date | Yes | Not in the past, after the current due date | |
| Complete task | Completion remarks, delay reason, files | Text, text, files | Remarks yes; delay reason when late | Checklist done, no open sub-tasks, no pending approval | Task becomes "Closed" |
| Ask for approval | Request text, files | Text, files | Text yes | One pending request per task | Decided by the giver or head |
| Approval decision | Decision, remarks | Choice, text | Remarks when rejecting | Task must be open | |
| Add Sub-task | Same as Create Task | | | One level only | |
| Technical Offer upload | File | .docx or .pdf | Yes | Up to 25 MB; content must match the type | |
| Technical Offer upload | Title, offer date, notes | Text, date, text | Title and date yes | Title under 255 characters | Date is printed on the quotation |
| Return offer | Reason | Text | Yes | | |
| Requirement document upload | File(s), category | Files, choice | Yes | One category per upload; Technical Offer not offered | Categories in section 1.4 |
| New project | Origin | Choice | Yes (new projects) | Existing Projects or New Project; a New Project needs a proof document in Attachments | Source record or reason per origin |
| New project | Reason (Existing Projects only) | Choice | Per origin | Customer complaint, NCR (non-conformance), Service report / field issue, Cost reduction, Production difficulty | |
| New project | Title, objective | Text | Yes | Cannot be blank; objective says what the project should achieve | |
| New project | Priority, start date, target end date | Choice, dates | No | Target not before start | Standard or Urgent |
| New project | Project leads, team members | Pickers | No | Active users; role "Assign to" rule | Adding yourself is never refused |
| New project | Budget | Finance budget or amount | No | A linked Finance budget must be Open or In progress and not held by another project; then the amount comes from Finance | Needs Edit (or Create) on Prototype / Research |
| New project | Remarks, attachments | Text, files | No | | |
| Feasibility study | Costs (material, labour, overhead), target selling price | Numbers | No | Cannot be negative | Unit cost and margin are calculated |
| Feasibility study | Ratings (costing, sourcing, process, quality) | Choice | No | Feasible, Conditional, Not feasible | With notes |
| Feasibility study | Recommendation, decision notes | Choice, text | Needed to leave Feasibility | Go, Conditional Go, No-Go | Stamps who set it |
| Change stage | Stage | Choice | Yes | Gates in [workflows](workflows.md), Process 4 | |
| Handover checklist | Final product specs, Approved BOM & routing, Process documentation, Quality standards, notes | Ticks, text | All four for Closed | | Manual statements |
| Calculators | Inputs per tool | Numbers, choices | Per tool | Validation per tool; errors give the reason | Not described here |
| Save calculation | Name | Text | No | Up to 255 characters; default "<Tool> #n" | |

### 1.2 Imports (Excel, CSV, ZIP)
The module has no import. Requirements arrive from CRM; there are no template files.

### 1.3 Uploads
| Upload | Allowed content | Limit | Stored in | Who can view |
|---|---|---|---|---|
| Project attachments and R&D documents | Any file type (type taken from the file name) | verify: no size limit found in `routes/documents.py` (SharePoint's own limit applies) | SharePoint, `RnD-media/<user>/RnD/<project number>` | R&D app users with Documents or project view |
| Task files | Files with a task | verify | SharePoint under the requirement or project | Giver, assignee, head |
| Requirement documents | Any file, one category per upload | verify | SharePoint `CRM-media`, folder `rnd`, not shown on the CRM Documents tab | Per requirement access (view and download) |
| R&D response files | Any file | verify | SharePoint `CRM-media/.../rnd-response` | Both CRM and R&D, flagged shared via TOR |
| Technical Offer | .docx or .pdf only | 25 MB | SharePoint `CRM-media/.../technical-offers` as a CRM document of category Technical Offer | Offer team, head, BD team after release |

If file storage is not set up the server answers 503 and says to ask IT to set `SHAREPOINT_SITE_ID`.

### 1.4 Document categories
Customer Specification, Technical Specification, Reference Standard, Drawing, Calculation, Test Report, Datasheet, Other; Technical Offer is set by the system. Project documents also keep an older type list (specification, drawing, test report, research note, process document, other).

## 2. Outputs

### 2.1 Documents (Word first; PDF secondary)
| Document | Built from | Numbering | Who can generate / edit |
|---|---|---|---|
| Technical Offer | Uploaded Word or PDF file (not generated by the portal) | `TO-<CRM number>[-Rn]` | Offer team, head upload; head releases. Offers written in Word before 2026-10-30 keep a read-only managed Word document |
| R&D response to BD | Typed remarks and uploaded files | none (linked to the CRM request) | R&D head or allowed responder |
| Calculator reports | Posted inputs, recalculated at download | file name from the tool | Any user with the tool tab. Word for Hydraulic, Qmax, Load Distribution, Tractive Effort, Vehicle Performance and Spline; PDF for Braking, Hydraulic and Spline. These are plain downloads, **not** "Save & Edit in Word" managed documents (see Open points) |

### 2.2 Reports and exports
| Report / export | Columns | Filters | Permission |
|---|---|---|---|
| Requirements list | R&D ID, revision, source, customer, product or tender, quantity, required by, priority, BD owner, last sent by, send count, R&D response, status | Search, source, mine, needs my review, status | `rnd:requirements:view` or a task on the requirement; columns hidden per role visibility |
| R&D Tasks board | Parent, title, assignee, department, status, priority, due date, progress | Type, requirement, project, PM project, machine, assignee, department, status, priority, due range, progress band, search, given by me | `rnd:tasks:view` |
| Task analytics | Total, pending, completed, overdue, average progress; by person; by project or requirement | Same filters | `tasks.analytics` for all tasks |
| Projects list | Project number, title, origin, priority, lead, stage, target end | Stage, status, priority, type, search | `rnd:projects:view` |
| Project history | Everything on the project, newest first | none | `rnd:projects:view` |
| Project budget card | Budget, committed, actual, available | none | Budget & costs or project edit |
| Dashboard | Active projects, projects by stage, recently updated projects | none | `rnd:dashboard:view` |
| Calculation history | Name, tool, date | Tool; admin: user | Own rows; admin all users |

No CSV or Excel export exists in R&D.

### 2.3 Notifications and emails
See the full table in [workflows](workflows.md), section 8, and [notification events](../../12-reference/notification-events.md).
| Trigger | Recipient | Channel | Content |
|---|---|---|---|
| BD sends or re-sends | R&D head | Bell, Teams | New requirement, revision code, what changed |
| Requirement waiting for review | R&D head, reviewers | Bell, Teams | Reminder after 2 working days, then every 3 days |
| Task given, reopened | Assignee | Bell, Teams | Task, requirement reference, due date |
| Approval requested | Giver or head | Bell, Teams | The request text |
| Technical Offer uploaded | R&D head | Bell, Teams | Offer waits for release |
| Task due or overdue | Assignee, escalation people | Bell, Teams | Daily or every 3 days |

The approval and BD emails with Approve and Reject links belong to the central approval engine and do not apply to R&D, which has no engine document type.

## 3. Data flow
```mermaid
flowchart LR
  CRM[CRM inquiry or tender] --> INT[R&D intake: R&D ID, revisions]
  INT --> TASK[Tasks and approvals]
  INT --> OFF[Technical Offer upload]
  TASK --> FILES[(SharePoint)]
  OFF --> FILES
  OFF --> BD[Offer to BD]
  INT --> RESP[Response to CRM record]
  PRJ[Prototype / Research project] --> FIN[Finance budget]
  CALC[Calculators] --> HIST[History snapshots]
```
Figure 1: R&D data flow. Requirement data is read from CRM and not copied; files go to SharePoint; responses and offers are written back to the CRM record.

## Open points
- verify: upload size limits for project files, task files and requirement documents (none found in the R&D routes).
- verify: calculator reports are not managed Word documents. If the owner wants "Save & Edit in Word" for them it is a code change, not a documentation change.
- verify: exact column list of the Requirements list under role visibility (`core/features/rnd.py`): Revision, Source, Customer, Product / Tender, R&D Response, BD Owner, Last Received.
- verify: field labels on the New project form were read from schemas and visibility sections, not from `projects/new/page.tsx`.

## Related documents
- [Overview](overview.md) · [Requirements](requirements.md) · [Workflows](workflows.md)
- [API: rnd](../../12-reference/api/rnd.md) · [Database: rnd](../../12-reference/database/rnd.md)
