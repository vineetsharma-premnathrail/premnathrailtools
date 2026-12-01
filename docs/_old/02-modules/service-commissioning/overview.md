---
doc_id: ERP-MOD-SVC-001
title: Service and Commissioning: overview
category: Module
status: Draft
version: 2.0
owner: Vineet Sharma (Project Lead)
audience: Product owner, developers, analysts, administrators
last_verified: 2026-11-26
review_cycle: Monthly
---

# Service and Commissioning: overview

Replaces the earlier overview of 2026-10-07 (same file name, version 1). The sibling files `permissions.md`, `api.md`, `ui.md`, `testing.md` and `user-stories.md` are Deprecated; see section 9.

## 1. Purpose and place in the business flow
This module looks after every machine delivered to a customer and every service job done on it. In the core flow (Customer > BD > R&D > Design/EHP > BOM > Store/Purchase > Production > QC > Dispatch > **Commissioning > Machine > Service** > Finance) it owns the three steps after dispatch. Code area: backend `app/modules/erp`, frontend `src/app/dashboard/erp` (module code SVC).

Since 2026-10-26 the machine register (the list of delivered machines) is shown under **Project Management > All Projects**, not under Service. The machine record itself (table `erp_projects`) is still owned by this module's code. See the [Projects overview](../projects/overview.md) for the project side.

## 2. Scope
| In scope | Out of scope / deferred |
|---|---|
| Machine record: identity, client and site, technical specs, warranty and AMC fields, documents, letters, audit trail | Own plant equipment (Maintenance module) |
| Machine serial rule (PEW series) and bulk machine import | Remote monitoring or telematics (not built) |
| Lifecycle stage mirrored from the project; Service only on Dispatched or later machines | A separate Commissioning record: not built. Commissioning is a lifecycle stage, a machine date (`commissioning_date`) and the service type "Installation & Commissioning" |
| Service requests (SR): raise, assign, work, close, optional closure approval, reopen, recycle bin | AMC / CMC service contracts: built but switched off ("Upcoming", `SERVICE_CONTRACTS_ENABLED = False`) |
| Warranty check and chargeable or free decision per SR | Service billing from the SR to a Finance invoice: built but switched off (`SERVICE_BILLING_ENABLED = False`) |
| SLA clock per SR (response and resolution) with reminders | Warranty claim link to quality complaints (not built) |
| Visits (engineer log, costs, customer sign-off, service report) | Recommended-spares list from the Engineering BOM (not built) |
| Spares: Material Request with automatic store or purchase split, issue and return, Raise PR | |
| Service request bulk import and Excel export | |

## 3. Screens and navigation
Tabs follow the Role editor (see [Permissions](../../12-reference/permissions.md), section "Service Module (`erp`)"). Settings is the gear icon next to the bell, not a tab.

| Tab / screen | Purpose | Main actions |
|---|---|---|
| Dashboard (`/dashboard/erp`) | Counts and lists computed from service requests | Open an SR |
| Service Requests | SR registry; SR form; SR page with stepper and tabs (Overview, Diagnostics & RCA, Materials, Visits, Attachments, Audit Trail; verify: exact tab order in `service-requests/[id]/page.tsx`) | Create, edit, change status, Material Request, Raise PR, log visit, import, export |
| Contracts | AMC / CMC contracts. Shown as a greyed "coming soon" tab while the switch is off (`ErpNav.tsx`) | None while off |
| Reports | Service reports | View, export |
| Recycle Bin | Deleted machines and SRs, with days remaining out of 10 | Restore |
| Settings (gear) | Approval switches, warranty and billing values, notification rules | Edit |
| Machine register (Project Management > All Projects, `/dashboard/projects/all`) | One table of projects and past machines. Old links `/dashboard/erp/projects/...` redirect to `/dashboard/projects/service-projects` | + Create Project, Export, Import |
| Machine page (`/dashboard/projects/service-projects/[id]`) | Overview, technical specs, warranty block, documents, letters, maintenance history, production work orders, store issues, purchases, tasks, audit trail (names from the Role editor "features" list) | Edit, set stage (past machines), upload, create letter |

## 4. Roles and access
Permission ids follow `module:tab:action`; catalogue in [Permissions](../../12-reference/permissions.md).

| Role / grant | Can do | Data scope |
|---|---|---|
| Tab ticks on Service Module: Service Requests (view, create, edit, delete, export, import), Contracts, Reports, Recycle Bin, Settings | The tab and button ticks decide (owner decision 2026-11-14: "the tick decides") | Role > Data access (view and edit scope). Default edit scope: the SR's creator and its assigned engineer; admins everything (owner decision 2026-11-03, `service_requests.py::_can_edit`) |
| Feature ticks on Service Requests: Diagnostics & RCA, Materials, Raise PR from SR, Issue / return spares from Store, Visits, Warranty & service invoice, Attachments, Audit trail, Charges, costs & billing amounts | Section or action visibility | Same |
| Project Management > All Projects ticks (view, create, edit, delete, export, print, import) | Machine register, create, import, stage of a past machine | Role data scope for projects |
| Legacy per-user ERP permissions `project_create`, `sr_create` (`User.erp_permissions`) | Still checked when a machine or an SR is created | verify: whether the roles screen still sets these (see Open points) |
| Store > Material Issues > Create | Needed to issue a spare to site from an SR | Store plant scope |
| Admin | Mail test only | |

An admin never approves just by being admin: closing an SR that needs approval is refused for admins too (owner decision 2026-11-04).

## 5. Approvals
Workflows start switched off (owner decision); who approves is set in Organization > Approval Workflows.

| Document type | Approver rule | Setting that controls it |
|---|---|---|
| `erp.machine` New machine | Default stage: Machine approval (Partner). A pending machine takes no service requests | Service Settings > "New machines need approval" (default off) |
| `erp.sr_closure` Service request closure | Default stage: SR closure approval (Partner). The engineer sets the SR to Review; an approver closes it or sends it back with a reason | Service Settings > "Closing a service request needs approval" (default off) |
| `erp.service_contract` Service contract | Service contract approvers, then a Partner | Contracts are switched off |

Generated list: [Approval types](../../12-reference/approval-types.md).

## 6. Data
Full columns: [Database dictionary: erp](../../12-reference/database/erp.md).

| Table | Purpose | Numbering |
|---|---|---|
| `erp_projects` | The machine. `serial_number` is unique (compared ignoring case and spaces, deleted rows included) | PEW series typed by the user, for example PEW-90, repeat PEW-90-A |
| `erp_project_attachments`, `erp_project_attachment_shares` | Machine documents, private or shared per file | |
| `erp_project_letters` | Delivery cover letter, delivery confirmation, guarantee certificate, general letter | `<serial>/LTR/NNN`, never reused |
| `erp_service_requests` | The service request | `SR-YYYY-YY-NNNN` on the Indian financial year, for example `SR-2026-27-0001` |
| `erp_service_materials`, `erp_service_material_attachments` | Spare lines (carry `store_item_id`) and photos | |
| `erp_service_visits` | One row per engineer visit | |
| `erp_service_contracts`, `..._machines`, `..._billing` | Contracts (switched off) | |

Machine statuses (Operational Status): Active, Under Service, Standby, Inactive, Decommissioned, Cancel. SR statuses: open, acknowledged, assigned, scheduled, in_progress, pending_parts, on_hold, work_completed, review, closed, cancelled. Service types: Installation & Commissioning, Warranty, AMC, Repair / Breakdown, Inspection / Maintenance, Paid Service. Priority: Standard or Urgent.

## 7. Interfaces
- API: [erp API reference](../../12-reference/api/erp.md). Machine routes are under `/api/v1/erp/projects` and accept the `erp` or the `projects` app.
- Projects: lifecycle stage and the Add New Project form come from the projects module (`projects/lifecycle.py`, `routes/project.py::create_project_with_machine`).
- Store: spare issue and return post a Store material issue of type Service against the SR (`erp/spares.py`). Store dispatch issues go against the machine.
- Procurement (P2P): Material Request and Raise PR create a requisition from the SR. P2P owns it afterwards.
- Production: RRV handover writes machine dates and warranty (verify against the production document).
- Finance: SR invoice and contract billing are built but off; machine and project budget link is on the project side.
- CRM and Products: a machine can point to a CRM customer and a finished product (`customer_id`, `product_id`); text fields stay as the display copy.
- SharePoint: machine documents, SR attachments, visit report files.
- Notifications: [events](../../12-reference/notification-events.md), group "erp" (machine approved or rejected, SR raised, assigned, closed, closure pending, SLA warnings and breaches, spare issued, import result).
- Scheduled jobs: SLA reminder task (`tasks/erp_sla_reminders.py`) and contract scheduler (`tasks/erp_contract_scheduler.py`); see [jobs](../../12-reference/scheduled-jobs.md) (verify: the erp jobs are not in the generated list).

## 8. Settings (gear icon)
From `erp/settings.py`.

| Switch | Default | Effect |
|---|---|---|
| New machines need approval | Off | A new machine waits for approval before SRs can be raised |
| Closing a service request needs approval | Off | Engineer sets Review, approver closes |
| Default warranty (months) | 12 | Used when neither machine nor product has warranty months |
| SAC code for service charges | 998717 | Printed on service invoice lines (invoice is switched off) |
| GST % on service charges | 18 | Labour, visit and transport lines |
| Engineer labour rate (per hour on site) | 0 | If above 0, labour charge = site hours x rate |
| Engineer travel rate (per travel hour) | 0 | Added to labour charge |
| Notification rules | per event | Machine registered, machine updated, machine dispatched, SR raised, SR closed |

## 9. Known limits and deferred items
1. No separate Commissioning record or sign-off form; commissioning is a stage plus a date plus an SR type.
2. Contracts (AMC / CMC) and SR billing to a Finance invoice are built but switched off.
3. An SR can be raised only on a machine at stage Dispatched, Commissioning, Handover, Delivered or Closed. Code: `create_service_request` calls `lifecycle.require_serviceable` and refuses earlier stages. UI text: commit c69faee2 says an SR can be raised at any stage (sentence not found in the current frontend source). verify: owner intent (text or rule is wrong).
4. Materials from the Material Request are always Item Master items. Older free-text lines may remain; Store cannot issue them.
5. Warranty and AMC expiry reminders for machines are not built; only contract renewal reminders exist (contracts off).
6. Status moves freely between SR statuses, except the rules in the workflows document.

### Deprecated sibling files (replaced by this set)
| File | Replaced by |
|---|---|
| `permissions.md` | Section 4 here and [Permissions](../../12-reference/permissions.md) |
| `api.md` | [erp API reference](../../12-reference/api/erp.md) |
| `ui.md` | Section 3 here and `io.md` |
| `testing.md` | Test list in `requirements.md` section 6 and [Testing inventory](../../12-reference/testing-inventory.md) |
| `user-stories.md` | `requirements.md` |

## Open points
- verify: the erp scheduled jobs (SLA reminders, contract scheduler) are missing from `12-reference/scheduled-jobs.md`; confirm they are registered in `app/core/jobs.py`.
- verify: SLA check frequency. The task docstring says hourly, the notification event text says daily.
- verify: whether legacy `sr_create` and `project_create` checks are still wanted next to the tab ticks.
- verify: Production handover writes warranty dates on the machine (the 2026-10 text said so); not re-read in this pass.
- verify: recycle bin purge after 10 days (days remaining is shown; no purge job found).

## Related documents
- [Requirements](requirements.md) · [Workflows](workflows.md) · [Inputs and outputs](io.md)
- [Projects overview](../projects/overview.md)
- [API: erp](../../12-reference/api/erp.md) · [Database: erp](../../12-reference/database/erp.md) · [Permissions](../../12-reference/permissions.md)
