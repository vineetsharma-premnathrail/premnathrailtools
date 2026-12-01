---
doc_id: ERP-IO-PRJ-001
title: Project Management: inputs and outputs
category: Input/Output
status: Draft
version: 1.0
owner: Vineet Sharma (Project Lead)
audience: Business users, analysts, developers, support
last_verified: 2026-11-25
review_cycle: Monthly
---

# Project Management: inputs and outputs

## 1. Inputs
### 1.1 Forms
| Form | Field | Type | Required | Validation / limits | Notes |
|---|---|---|---|---|---|
| Add New Project | Project name | text | Yes | Not blank | Machine Identity tab |
| | Serial No. (project number) | text | Yes | PEW-<number> or a repeat PEW-40-A / PEW-40-1; not used by another project, build or machine | Same value is the project code |
| | Client company, Customer PO number | text | Yes | PO at most 100 characters | Other machine fields: see [Service inputs](../service-commissioning/io.md) |
| | Project manager, priority, dates, SO number | | No | Defaults: creator, Standard, empty | Set later on Overview |
| Project Overview edit | Project code | text | | Only in Planning | Machine serial follows it |
| | Name, Customer | text | Yes | Not empty | |
| | Customer PO, SO number | text | Once sent, not blank | 100 characters | |
| | Description | text | No | | |
| | Project manager | choice | Yes | Active user | |
| | Start date, Target handover date | date | Yes when saved | Handover not before start | |
| | Priority | choice | | Standard or Urgent | |
| | Finance budget | choice | No | Open or In progress, free budget; management only | |
| | Closure note, Lessons learned | text | Closure note to close | Editable after Closed | Go into the Final Project Report |
| Stage change | Stage, Reason | choice, text | Reason for back moves and Cancelled | | Project page |
| Create / Edit Milestone | Milestone Name | text | Yes | | Button "Save Milestone" / "Create Milestone" |
| | Department, owner, co-owners | choice | Owner yes | Owner must be in the department; "Assign to" role rules; at most 10 people on tasks | |
| | Start date, End date (due) | date | Due yes | Due not in the past on create; start not after due | |
| | Status, On hold reason | choice, text | No | Not started, In progress, On hold; reason for On hold | Done, cancel and reopen use their own actions |
| | Colour, icon | choice | No | From the fixed palette and list | Timeline look |
| Task | Name, description, assignee, collaborators, start, due, priority, labels | | Name, assignee, due | Due not after the milestone; labels at most 10; collaborators at most 10 | |
| Checklist item | Text | text | Yes | Under 255 characters; task must not be Done | |
| Task update | Comment, @ tags, files, hours (date, hours, note) | | | | |

### 1.2 Imports (Excel, CSV, ZIP)
All Projects > Import registers machines (past projects) with the machine sheet; rules and columns are in [Service inputs and outputs](../service-commissioning/io.md) section 1.2. No other project import exists.

### 1.3 Uploads
Project documents (types drawing, report, certificate, specification, contract, other), task files, milestone evidence and chat files go to SharePoint under Projects-media/projects/<project code> through the backend. Who can view: Documents tab view tick, or task and milestone access. Size limit: verify.

## 2. Outputs
### 2.1 Documents (Word first; PDF secondary)
| Document | Built from | Numbering | Who can generate / edit |
|---|---|---|---|
| Final Project Report | Project, milestones (or WBS), effort, variance to target, closure note, lessons learned | One per project | Overview view tick to read; Overview edit and project authority to prepare; a managed Word document in the SharePoint folder Projects/<code> |

### 2.2 Reports and exports
| Report / export | Columns | Filters | Permission |
|---|---|---|---|
| All Projects Excel | Machine columns (see Service document) | Search, status, stage, selected ids, date field | All Projects > Export |
| Project Dashboard | Counts by status and health; overdue items | | Dashboard > View |
| Project history tabs | Store issues, purchases, tasks of the project | | History features |

### 2.3 Notifications and emails
| Trigger | Recipient | Channel | Content |
|---|---|---|---|
| Manager assigned | New manager | Bell, Teams | Project number and name |
| Milestone given, reopened, cancelled, done | Owner, PM, creator | Bell | Title, due date, reason |
| Hold, resume, cancel | People on open work | Bell | Reason |
| Daily reminders 09:15 | Owners, assignees, PM, heads, Directors | Bell, Teams | Due and overdue lists |

No emails are sent by this module in the code read (verify).

## 3. Data flow
```mermaid
flowchart LR
  F[Add New Project] --> P[(pm_projects)]
  F --> M[(erp_projects machine)]
  P --> L[Stage mirrored to machine]
  P --> T[Milestones and tasks]
  P --> B[Finance budget link]
  P --> H[History: purchases, store issues, tasks]
  T --> R[Reminders]
  P --> C[Closure + Final Project Report Word]
```
Figure 1: Project inputs and outputs. The stage flows to the machine; the budget and history are read from other modules.

## Open points
- verify: upload size limit.
- verify: Excel export column set for projects only versus machines.
- verify: whether any project email exists (approval emails, if workflows are switched on).

## Related documents
- [Overview](overview.md) · [Requirements](requirements.md) · [Workflows](workflows.md)
- [API: projects](../../12-reference/api/projects.md) · [Database: projects](../../12-reference/database/projects.md)
