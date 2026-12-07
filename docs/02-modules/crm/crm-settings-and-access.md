---
doc_id: ERP-MOD-CRM-014
title: CRM - Settings, permissions, data scope, notifications and jobs
category: Module
status: Draft
version: 1.0
owner: Vineet Sharma (Project Lead)
audience: Administrators, role designers, developers, auditors
last_verified: 2026-12-07
review_cycle: Monthly
source_commit: 3cdd5ead plus uncommitted working-tree changes
sources: backend/app/modules/crm/access.py, backend/app/modules/crm/settings.py, backend/app/modules/crm/routes/settings.py, backend/app/core/permission_registry.py, backend/app/core/features/crm.py, backend/app/core/features/products.py, backend/app/core/reporting/features.py, backend/app/core/assignee_rules.py, backend/app/core/visibility.py, backend/app/core/data_scope.py, backend/app/core/permissions.py, backend/app/core/settings_framework.py, backend/app/core/notify_rules.py, backend/app/core/notification_events.py, backend/app/core/events/crm.py, backend/app/core/events/direct_crm_library.py, backend/app/core/events/direct_scheduled.py, backend/app/core/events/direct_rnd_crm_projects.py, backend/app/core/jobs.py, backend/app/core/audit_registry.py, backend/app/tasks/followup_reminders.py, backend/app/tasks/tender_deadline_reminders.py, backend/app/modules/crm/services/quotation_status.py, backend/app/modules/crm/routes/, backend/app/utils/notifications.py, backend/app/main.py, backend/app/modules/organization/routes/audit_log.py, frontend/src/components/crm/CrmNav.tsx, frontend/src/app/dashboard/crm/settings/page.tsx, frontend/src/components/crm/masters/CrmListsSection.tsx, frontend/src/lib/tour/registry.ts, frontend/src/lib/tour/modules/crm.ts, frontend/src/lib/tour/configs/
---

# CRM - Settings, permissions, data scope, notifications and jobs

This is the control document of the CRM module: the complete list of permission keys, the data-scope rules, every CRM setting, every notification (setting rule, role event and direct notification), every scheduled job, the approval type, the audit registrations and the guided tours. Business behaviour of the records is in the sibling documents: [README.md](README.md), [organizations-and-customer-master.md](organizations-and-customer-master.md), [bulk-import.md](bulk-import.md), [crm-masters.md](crm-masters.md), [inquiries.md](inquiries.md), [tenders.md](tenders.md), [pipeline-stages-and-workflow.md](pipeline-stages-and-workflow.md), [requirement-and-rnd-handoff.md](requirement-and-rnd-handoff.md), [quotations.md](quotations.md), [technical-offers-and-mom.md](technical-offers-and-mom.md), [activities-and-followups.md](activities-and-followups.md), [document-library.md](document-library.md), [crm-dashboard-and-analytics.md](crm-dashboard-and-analytics.md).

Generated references: [permissions](../../03-reference/permissions.md), [notification events](../../03-reference/notification-events.md), [scheduled jobs](../../03-reference/scheduled-jobs.md), [approval types](../../03-reference/approval-types.md), [configuration](../../03-reference/configuration.md), [CRM API](../../03-reference/api/crm.md).

## 1. Place in the business flow and structure

CRM is the Customer and BD part of the core flow. Its permission module key is `crm` (label "CRM"). Its tabs, in the order of the registry, are Dashboard, Customer Organizations, Inquiries & Tenders, Products, Knowledge Hub, Reports and Settings (`backend/app/core/permission_registry.py:88`, `backend/app/core/permission_registry.py:96`). Tenders have no tab of their own: they share Inquiries & Tenders (`backend/app/core/features/crm.py:7`). The CRM app ("crm") is assigned to a user when a role or an extra grant lets the user view at least one tab (`backend/app/modules/main/models/user.py:184`); admins get every app (`backend/app/modules/main/models/user.py:188`).

### Navigation

| Tab label | Route | Permission tab key | Source |
|---|---|---|---|
| Dashboard | `/dashboard/crm` | `dashboard` | `frontend/src/components/crm/CrmNav.tsx:17` |
| Customer Organizations | `/dashboard/crm/organizations` | `organizations` | `frontend/src/components/crm/CrmNav.tsx:18` |
| Inquiries & Tenders | `/dashboard/crm/inquiries` | `inquiries_tenders` | `frontend/src/components/crm/CrmNav.tsx:19` |
| Products | `/dashboard/products` (the page keeps its Products URL) | `products` | `frontend/src/components/crm/CrmNav.tsx:21` |
| Knowledge Hub | `/dashboard/crm/library` | `sales_library` | `frontend/src/components/crm/CrmNav.tsx:23` |
| Reports | `/dashboard/crm/reports` | `reports` | `frontend/src/components/crm/CrmNav.tsx:24` |
| Settings (gear next to the bell, not a tab) | `/dashboard/crm/settings` | `settings` | `frontend/src/components/crm/CrmNav.tsx:27`, `frontend/src/components/crm/CrmNav.tsx:81`, `frontend/src/components/crm/CrmNav.tsx:120` |

The navigation hides a tab the user may not view (`filterTabsByAccess`). The module-level landing and redirect rule is in [crm-dashboard-and-analytics.md](crm-dashboard-and-analytics.md) (`frontend/src/components/crm/CrmNav.tsx:37`, `frontend/src/components/crm/CrmNav.tsx:80`). Redirect pages `/dashboard/crm/tenders` and `/dashboard/crm/tenders/new` render nothing and have no tour (`frontend/src/lib/tour/modules/crm.ts:5`).

## 2. Permission matrix

A permission id is `module:tab:action`; a feature id is `module:tab.feature:action`. The registry is deny by default: a tab or action is open only when the user's effective set holds it; admins pass, except the decision actions `approve` and `reject`, which an admin holds only through a real grant (`backend/app/core/permission_registry.py:13`, `backend/app/core/permission_registry.py:749`, `backend/app/core/permission_registry.py:752`, `backend/app/core/permission_registry.py:759`). Any action on a tab implies viewing the tab, and any action on a feature implies viewing the feature and its tab (`backend/app/core/permission_registry.py:672`, `backend/app/core/permission_registry.py:709`).

### Action bundles

`ACTIONS` are view, create, edit, delete, submit, approve, reject, cancel, export, print, import. Bundles: CRUD = view, create, edit, delete; WORKFLOW = view, create, edit, delete, approve, reject, export, print; SETTINGS = view, edit (`backend/app/core/permission_registry.py:23`, `backend/app/core/permission_registry.py:31`, `backend/app/core/permission_registry.py:34`, `backend/app/core/permission_registry.py:35`, `backend/app/core/permission_registry.py:37`).

### Tab actions of CRM

| Tab key | Label | Actions | What the actions guard (as coded) | Source |
|---|---|---|---|---|
| `dashboard` | Dashboard | view | `GET /crm/dashboard`, opportunity win-loss and forecast | `backend/app/core/permission_registry.py:90`, `backend/app/modules/crm/routes/dashboard.py:22`, `backend/app/modules/crm/routes/opportunity.py:52` |
| `organizations` | Customer Organizations | view, create, edit, delete, export, import | list and detail, create, edit, delete (own record), Excel export, bulk import; also the base of organization follow-ups | `backend/app/core/permission_registry.py:91`, `backend/app/modules/crm/routes/organizations.py:272`, `backend/app/modules/crm/routes/exports.py:79`, `backend/app/modules/crm/routes/bulk_import.py:206` |
| `inquiries_tenders` | Inquiries & Tenders | view, create, edit, delete, approve, reject, export, print | list and record, create, edit, delete (own record), Excel export; `approve`, `reject` and `print` guard no screen of their own: they are what Quotations and Follow-ups inherit | `backend/app/core/permission_registry.py:92`, `backend/app/core/features/crm.py:28`, `backend/app/modules/crm/routes/inquiries.py:208`, `backend/app/modules/crm/routes/exports.py:127` |
| `products` | Products | view, create, edit, delete | Product master (Products pages); features below | `backend/app/core/permission_registry.py:93`, `backend/app/modules/products/routes/applications.py:16` |
| `sales_library` | Knowledge Hub | view, create, edit, delete | Knowledge Hub, see [document-library.md](document-library.md) | `backend/app/core/permission_registry.py:94`, `backend/app/modules/crm/routes/library.py:43` |
| `reports` | Reports | view, export | Reports dashboard and Excel export; `crm:reports:print` is a retired grant | `backend/app/core/permission_registry.py:95`, `backend/app/core/permission_registry.py:528` |
| `settings` | Settings | view, edit | Read the settings page; change notification rules and quotation limits; write the CRM lists (payment terms, document categories, products and product categories lists) | `backend/app/core/permission_registry.py:96`, `backend/app/modules/crm/routes/settings.py:9`, `backend/app/modules/crm/routes/payment_terms.py:31` |

`crm:settings:edit` is an "authority grant": the access-preserving migration of the old opt-in matrix left it out of the migrated standard roles so nobody became a settings editor silently (`backend/app/core/permission_registry.py:434`, `backend/app/core/permission_registry.py:435`). Editing settings needs admin or an explicit `crm:settings:edit` grant; the generic "opt-in" fallthrough does not apply (`backend/app/core/settings_framework.py:530`, `backend/app/core/settings_framework.py:536`).

### Features (third level)

A feature action names the tab action it inherits from. Until a role is customised for the tab (it holds at least one `crm:<tab>.<feature>:<action>` id) the feature follows the tab; after that only the role's explicit feature ids count (`backend/app/core/permission_registry.py:327`, `backend/app/core/permission_registry.py:331`, `backend/app/core/permission_registry.py:713`). An inherit value of `None` means explicit-only: never inherited, never granted by a module wildcard or by the preset bundles (`backend/app/core/permission_registry.py:347`, `backend/app/core/permission_registry.py:701`).

**Customer Organizations** (`backend/app/core/features/crm.py:14`)

| Feature key | Label | Kind | Actions (inherits from) |
|---|---|---|---|
| `contacts` | Contacts | sub-tab | view (view), create (edit), edit (edit), delete (edit) |
| `linked_records` | Inquiries and Tenders tabs | sub-tab | view (view) |
| `audit_trail` | Audit trail | sub-tab | view (view) |

**Inquiries & Tenders** (`backend/app/core/features/crm.py:30`)

| Feature key | Label | Kind | Actions (inherits from) |
|---|---|---|---|
| `quotations` | Quotations | sub-tab | view (view), create (edit), edit (edit), delete (delete), submit (edit), approve (approve), reject (reject), print (print) |
| `documents` | Documents | sub-tab | view (view), create (edit), delete (delete) |
| `technical_offer` | Technical Offers | sub-tab | view (view), create (edit), delete (edit) |
| `followups` | Follow-ups | sub-tab | view (view), create (edit), edit (edit), delete (delete), print (print) |
| `timeline` | Timeline | sub-tab | view (view) |
| `tender_dates` | Dates | sub-tab | view (view) |
| `send_tor` | Send Technical Requirement (TOR) to R&D | action | view (view), create (edit) |
| `stage` | Move pipeline stage | action | view (view), edit (edit) |
| `bd_owner` | BD owner | assign-to rule | view (view), edit (edit) |
| `sales_engineer` | Sales engineer | assign-to rule | view (view), edit (edit) |
| `customer_contact` | Customer Organization & contact person | section | view (view) |
| `prices` | Prices & margins | sensitive | view (view) |

Source of the rows: `backend/app/core/features/crm.py:32`, `backend/app/core/features/crm.py:38`, `backend/app/core/features/crm.py:41`, `backend/app/core/features/crm.py:46`, `backend/app/core/features/crm.py:49`, `backend/app/core/features/crm.py:52`, `backend/app/core/features/crm.py:55`, `backend/app/core/features/crm.py:58`, `backend/app/core/features/crm.py:61`, `backend/app/core/features/crm.py:65`, `backend/app/core/features/crm.py:68`, `backend/app/core/features/crm.py:71`. Notes taken from the registry hints:

- Quotation approve, reject and print follow the row ticks of Inquiries & Tenders until customised (`backend/app/core/features/crm.py:35`).
- Technical Offers: BD's own Word or PDF offer is quotable at once, marked "Uploaded by BD, not reviewed by R&D" (`backend/app/core/features/crm.py:41`).
- Prices & margins covers quotation prices, discounts and totals, an inquiry's Expected Value and a tender's Tender and Contract Value, on screen, in exports and in revision history. Whoever can create, edit or approve quotations still sees quotation prices; without the switch the quotation PDF and Word cannot be opened. The CRM Dashboard's pipeline values are not covered (`backend/app/core/features/crm.py:71`, `backend/app/modules/crm/access.py:245`).
- BD owner and Sales engineer only carry the "Assign to" rule; without a rule a user owns what they log (`backend/app/core/features/crm.py:61`).

**Products** (`backend/app/core/features/products.py:11`): `specifications` (Technical specifications, section, view), `prices` (Prices & sales values, sensitive, view; without it the pricing amounts read "Hidden"), `pricing` (Pricing, section, view, create, edit, delete each inheriting the same-named tab action) (`backend/app/core/features/products.py:13`, `backend/app/core/features/products.py:16`, `backend/app/core/features/products.py:19`). Legacy Sales product grants (`products`, `applications`, `product_mapping`, `pricing`) alias to CRM › Products (`backend/app/core/permission_registry.py:425`, `backend/app/core/permission_registry.py:427`, `backend/app/core/permission_registry.py:502`).

**Reports** (`backend/app/core/features/crm.py:84`): `management` (People & performance, sensitive, view only, explicit-only) from the shared reports feature (`backend/app/core/reporting/features.py:4`, `backend/app/core/reporting/features.py:10`).

**Knowledge Hub** (`backend/app/core/features/crm.py:88`): `confidential` (Confidential folders, section, view only, explicit-only) (`backend/app/core/features/crm.py:90`, `backend/app/core/features/crm.py:91`).

### Route gates by route file

The gates below are what the route files declare. Detail rules of each record are in the sibling documents.

| Route file and prefix | Gate | Source |
|---|---|---|
| `routes/organizations.py` `/crm/organizations` | list: any of the apps crm or accounts; create `organizations:create`; edit `organizations:edit`; read and delete `organizations` view, delete with the own-record rule; audit trail feature `audit_trail:view`; contacts: create needs contacts create or Inquiries & Tenders create, edit and delete need contacts edit and delete | `backend/app/modules/crm/routes/organizations.py:117`, `backend/app/modules/crm/routes/organizations.py:165`, `backend/app/modules/crm/routes/organizations.py:272`, `backend/app/modules/crm/routes/organizations.py:343`, `backend/app/modules/crm/routes/organizations.py:443`, `backend/app/modules/crm/routes/organizations.py:452`, `backend/app/modules/crm/routes/organizations.py:501`, `backend/app/modules/crm/routes/organizations.py:552`, `backend/app/modules/crm/routes/organizations.py:579`, `backend/app/modules/crm/routes/organizations.py:601` |
| `routes/inquiries.py` `/crm/inquiries` | list and read: tab view; create: tab create; edit: tab edit, and a stage change additionally the feature `stage:edit`; delete: tab view plus delete rule; timeline: `timeline:view`; send to R&D: `send_tor:create` (and tab edit); stage move: `stage:edit`; MoM exports: `followups:print` | `backend/app/modules/crm/routes/inquiries.py:170`, `backend/app/modules/crm/routes/inquiries.py:208`, `backend/app/modules/crm/routes/inquiries.py:305`, `backend/app/modules/crm/routes/inquiries.py:348`, `backend/app/modules/crm/routes/inquiries.py:431`, `backend/app/modules/crm/routes/inquiries.py:458`, `backend/app/modules/crm/routes/inquiries.py:557`, `backend/app/modules/crm/routes/inquiries.py:574`, `backend/app/modules/crm/routes/inquiries.py:698`, `backend/app/modules/crm/routes/inquiries.py:790` |
| `routes/tenders.py` `/crm/tenders` | same pattern as inquiries | `backend/app/modules/crm/routes/tenders.py:130`, `backend/app/modules/crm/routes/tenders.py:166`, `backend/app/modules/crm/routes/tenders.py:264`, `backend/app/modules/crm/routes/tenders.py:305`, `backend/app/modules/crm/routes/tenders.py:371`, `backend/app/modules/crm/routes/tenders.py:424`, `backend/app/modules/crm/routes/tenders.py:565`, `backend/app/modules/crm/routes/tenders.py:648` |
| `routes/workflow.py` | quotations: `quotations:view`, `create`, `edit`, `delete`, `print`; technical offers: `technical_offer:view`, `create`, `delete`; offers and R&D requirement reads: tab view | `backend/app/modules/crm/routes/workflow.py:425`, `backend/app/modules/crm/routes/workflow.py:548`, `backend/app/modules/crm/routes/workflow.py:703`, `backend/app/modules/crm/routes/workflow.py:837`, `backend/app/modules/crm/routes/workflow.py:868`, `backend/app/modules/crm/routes/workflow.py:350`, `backend/app/modules/crm/routes/workflow.py:370`, `backend/app/modules/crm/routes/workflow.py:398`, `backend/app/modules/crm/routes/workflow.py:257` |
| `routes/quotation_status.py` | `quotations:submit`, `edit`, `approve`, `reject`, `view` | `backend/app/modules/crm/routes/quotation_status.py:29`, `backend/app/modules/crm/routes/quotation_status.py:30`, `backend/app/modules/crm/routes/quotation_status.py:129`, `backend/app/modules/crm/routes/quotation_status.py:130`, `backend/app/modules/crm/routes/quotation_status.py:131` |
| `routes/rnd_requests.py` | assignee lookup: CRM app; answering an R&D query: `send_tor:create` | `backend/app/modules/crm/routes/rnd_requests.py:30`, `backend/app/modules/crm/routes/rnd_requests.py:50` |
| `routes/activities.py` | see [activities-and-followups.md](activities-and-followups.md) | `backend/app/modules/crm/routes/activities.py:29` |
| `routes/documents.py` | see [document-library.md](document-library.md) | `backend/app/modules/crm/routes/documents.py:27` |
| `routes/library.py` | `sales_library` view, create, edit; `confidential` feature | `backend/app/modules/crm/routes/library.py:40` |
| `routes/dashboard.py`, `routes/opportunity.py`, `routes/exports.py` | see [crm-dashboard-and-analytics.md](crm-dashboard-and-analytics.md) | `backend/app/modules/crm/routes/dashboard.py:16`, `backend/app/modules/crm/routes/opportunity.py:24`, `backend/app/modules/crm/routes/exports.py:29` |
| `routes/bulk_import.py` `/crm/bulk-import` | template download and import: `organizations:import` | `backend/app/modules/crm/routes/bulk_import.py:206`, `backend/app/modules/crm/routes/bulk_import.py:226` |
| `routes/payment_terms.py`, `routes/product_categories.py`, `routes/products.py`, `routes/document_categories.py` | read: CRM app; create, edit, delete: `crm:settings:edit` | `backend/app/modules/crm/routes/payment_terms.py:22`, `backend/app/modules/crm/routes/payment_terms.py:31`, `backend/app/modules/crm/routes/product_categories.py:31`, `backend/app/modules/crm/routes/products.py:40`, `backend/app/modules/crm/routes/document_categories.py:65`, `backend/app/modules/crm/routes/document_categories.py:75` |
| `routes/settings.py` `/crm/settings` | read: `settings` view; write and reset: admin or explicit `crm:settings:edit` | `backend/app/modules/crm/routes/settings.py:9`, `backend/app/core/settings_framework.py:590` |
| Products module (`/products/...`) | the tab `crm:products` and its features | `backend/app/modules/products/routes/applications.py:16`, `backend/app/modules/products/routes/price_conditions.py:36` |

Helper checks: `ensure_view_any` (View on Organizations or Inquiries & Tenders) with the refusal "You don't have 'View' permission on CRM › Customer Organizations or CRM › Inquiries & Tenders. Ask an admin to add it to one of your roles (Organization › Role & Permissions — the Permission Matrix)."; `ensure_child_action` (inquiry or tender child goes to the feature, organization child to the tab action); `can_child_view` (`backend/app/modules/crm/access.py:37`, `backend/app/modules/crm/access.py:179`, `backend/app/modules/crm/access.py:188`, `backend/app/core/permissions.py:17`). The generic refusal texts are "You don't have '<action>' permission on <module> › <tab>. <hint>" for tabs and "... <module> › <tab> › <feature>. <hint>" for features (`backend/app/core/permissions.py:88`, `backend/app/core/permissions.py:115`).

### Assign-to rules

Two role-level "Assign to" rules exist, each with the label and hint below: "Set BD owner to" (who this role may make the BD owner of an inquiry; making themselves the owner is always allowed) and "Set sales engineer to" (who this role may pick as an inquiry's Sales Engineer). The rule modes are: Only themselves, their team (people reporting to them), their own department, and selected departments, roles or people (`backend/app/core/features/crm.py:79`, `backend/app/core/features/crm.py:81`, `backend/app/core/assignee_rules.py:36`).

### Role-wise UI visibility

Roles can also hide form sections, offered dropdown values and list columns for three CRM tabs. This is a display layer; the feature grants still decide who may read the data, and values not allowed are refused by the server (`backend/app/core/features/crm.py:96`, `backend/app/core/features/crm.py:97`).

| Tab | Screens | Sections (key: label) | Options | Columns | Source |
|---|---|---|---|---|---|
| `organizations` | form, detail, list | `details`, `address`, `contact_registration`, `contact_persons`, `detail_header`, `detail_details`, `detail_address`, `detail_contact_registration`, `detail_contacts`, `detail_inquiries`, `detail_tenders`, `detail_audit` | `org_scope` (Domestic / International) | `org_scope`, `org_type`, `railway_zone`, `city`, `created_at`, `created_by_name` | `backend/app/core/features/crm.py:109`, `backend/app/core/features/crm.py:113`, `backend/app/core/features/crm.py:139`, `backend/app/core/features/crm.py:143` |
| `inquiries_tenders` | inquiry form, tender form, inquiry page, tender page, list | `inq_company`, `inq_basic`, `inq_product`, `inq_project_details`, `tnd_info`, `tnd_dates`, `tnd_basic`, `tnd_customer`, `inq_detail_header`, `inq_detail_rnd`, `inq_detail_customer`, `inq_detail_lead`, `inq_detail_product`, `inq_detail_quotations`, `inq_detail_technical_offers`, `inq_detail_documents`, `inq_detail_followups`, `inq_detail_timeline`, `tnd_detail_header`, `tnd_detail_rnd`, `tnd_detail_info`, `tnd_detail_customer`, `tnd_detail_dates`, `tnd_detail_quotations`, `tnd_detail_technical_offers`, `tnd_detail_documents`, `tnd_detail_followups`, `tnd_detail_timeline` | `inquiry_priority`, `inquiry_status`, `tender_priority`, `tender_status` | `org_name`, `product`, `created_at`, `created_by_name` | `backend/app/core/features/crm.py:150`, `backend/app/core/features/crm.py:155`, `backend/app/core/features/crm.py:192`, `backend/app/core/features/crm.py:205` |
| `products` | product form, product page, products list | `product`, `description`, `technical_specifications`, `pricing`, `sales_defaults`, `detail_summary`, `detail_master_data`, `detail_description`, `detail_specifications` | `product_type`, `status` | `type`, `model` | `backend/app/core/features/products.py:33`, `backend/app/core/features/products.py:37`, `backend/app/core/features/products.py:54`, `backend/app/core/features/products.py:62` |

Section texts mark the fields that stay required when a section is hidden; for example the tender status option notes that statuses other than "Waiting for Future Tender" and "Tender Cancelled" require the tender number, name, publish and closing dates (`backend/app/core/features/crm.py:201`).

## 3. Data scope

### Levels and rules

The scope answers "which records" and is held per role for each module in `Role.data_scopes`; the user's scope is the widest among their active roles that open the module (also any default role), unless the user has a personal override (`backend/app/core/data_scope.py:13`, `backend/app/core/data_scope.py:127`, `backend/app/core/data_scope.py:150`, `backend/app/core/data_scope.py:154`).

| Level | Meaning | Source |
|---|---|---|
| `own` | records the user created | `backend/app/core/data_scope.py:5`, `backend/app/core/data_scope.py:220` |
| `assigned` ("Own + assigned") | plus records assigned to the user and any record the user is an approver on | `backend/app/core/data_scope.py:6`, `backend/app/core/data_scope.py:225` |
| `department` | plus records owned by people of the user's department | `backend/app/core/data_scope.py:7`, `backend/app/core/data_scope.py:228` |
| `plant` ("Plant / branch") | plus records of the user's plant | `backend/app/core/data_scope.py:8`, `backend/app/core/data_scope.py:240` |
| `multi_plant` ("Multiple plants") | plus every plant the user is assigned to | `backend/app/core/data_scope.py:9`, `backend/app/core/data_scope.py:157` |
| `organization` ("Entire organization") | everything | `backend/app/core/data_scope.py:10`, `backend/app/core/data_scope.py:215` |

A role that sets no scope for a module gets `DEFAULT_DATA_SCOPE`, whose code default is `assigned` (`backend/app/core/data_scope.py:91`, `backend/app/core/config.py:63`). Admins are organization-wide (`backend/app/core/data_scope.py:132`). The Edit scope is a second level kept under the key `crm:edit`: which records the user may change. It is never wider than the view scope; a role with no Edit scope gets "assigned" (creator and assignee) (`backend/app/core/data_scope.py:108`, `backend/app/core/data_scope.py:113`, `backend/app/core/data_scope.py:122`, `backend/app/core/data_scope.py:124`). The refusal is "You can see this <label> but can't <action> it — your Edit scope for this module is '<level>'. Ask an admin to widen the Edit scope of your role in Organization › Role & Permissions (Data access › Edit)." (`backend/app/core/data_scope.py:294`). The view refusal is "This <label> is outside your data access — your scope for this module is '<level>'. Ask an admin to widen it in Organization › Role & Permissions (Data access column of your role) if you need it." (`backend/app/core/data_scope.py:319`).

### CRM records registered with the data scope

None of these records has a plant or department column, so department and plant scope work through the creator's user row (`backend/app/modules/crm/access.py:57`).

| Model (label) | "Own" | "Assigned" | Shared | Source |
|---|---|---|---|---|
| Organization ("CRM customer organization") | `created_by_id` | organizations where the user is BD owner, sales engineer or creator of an inquiry, or BD owner or creator of a tender | yes: visible to everyone who can open the module; only its creator or an admin deletes it | `backend/app/modules/crm/access.py:77`, `backend/app/modules/crm/access.py:90` |
| Inquiry ("inquiry") | `created_by_id` | BD owner, sales engineer, follow-up assignee (id first, name only while the id is empty) | no | `backend/app/modules/crm/access.py:92` |
| Tender ("tender") | `created_by_id` | BD owner (id first) | no | `backend/app/modules/crm/access.py:99` |
| Activity ("CRM follow-up") | `created_by_id` | `assigned_to_id` (name only while the id is empty) | no | `backend/app/modules/crm/access.py:101` |

Name fallback: an assignment matches by user id; the display name is used only for legacy rows whose id column is empty, so renaming yourself to a colleague's name gains nothing (security review 2026-11-26) (`backend/app/modules/crm/access.py:70`, `backend/app/modules/crm/access.py:74`). Names are turned into ids on every write through `resolve_user_id`: an exact, case-insensitive, trimmed match against active users by name or e-mail; none or several matches leave the id empty (`backend/app/modules/crm/services/user_ref.py:15`).

Children (quotations, contacts, line items, documents, stage logs, discussion comments, R&D requests) are not registered; their routes check the parent record (`backend/app/modules/crm/access.py:60`, `backend/app/modules/crm/access.py:115`). Library folders and documents are company-wide with no data scope (`backend/app/modules/crm/routes/library.py:6`).

### CRM-specific scope helpers

| Helper | Behaviour | Source |
|---|---|---|
| `ensure_parent_in_scope` | 403 when the inquiry, tender or organization a child belongs to is outside the scope | `backend/app/modules/crm/access.py:115` |
| `ensure_activity_in_scope`, `activity_scope_filter` | A follow-up is open to whoever its own scope covers, or whoever can see its parent | `backend/app/modules/crm/access.py:138`, `backend/app/modules/crm/access.py:149` |
| `ensure_can_attach` | Uploading a file to an inquiry or tender needs the Edit scope; organizations only need the view scope | `backend/app/modules/crm/access.py:126` |
| `can_change_quotation`, `ensure_can_change_quotation` | The quotation's creator, or anyone whose Edit scope covers the inquiry; refusal "You can't <verb> <quotation or 'a quotation on this inquiry'> — ... is outside your CRM Edit scope ('<level>'). Ask its creator, the inquiry's BD owner, or an admin to widen the Edit scope of your role in Organization › Role & Permissions (Data access › Edit)." | `backend/app/modules/crm/access.py:194`, `backend/app/modules/crm/access.py:205`, `backend/app/modules/crm/access.py:215` |
| `ensure_own` | "delete only what you created" without the tab check; admin passes; refusal "You can only delete a <what> you created yourself — this one was created by someone else. Ask its creator or an admin to delete it." | `backend/app/modules/crm/access.py:221`, `backend/app/modules/crm/access.py:229` |
| `can_open_record`, `can_open_activity` | Used by role notifications: a member is notified only when the scope lets them open the record (any error means no) | `backend/app/modules/crm/access.py:286`, `backend/app/modules/crm/access.py:297` |

### Money masking

Prices & margins (`crm:inquiries_tenders.prices:view`) controls the money fields. Fields: inquiry `expected_value`; tender `tender_value`, `contract_value`; quotation `price`, `lump_sum_gst_percent`, `discount`; quotation line `unit_price`, `subtotal`, `total`, `list_price`; status fields `gross_value`, `discount_percent`, `net_value` (`backend/app/modules/crm/access.py:233`, `backend/app/modules/crm/access.py:234`, `backend/app/modules/crm/access.py:235`, `backend/app/modules/crm/access.py:236`, `backend/app/modules/crm/access.py:237`, `backend/app/modules/crm/access.py:238`). Responses blank the fields for a user without the switch (`blank`), a save ignores the blanked fields so an edit cannot wipe them (`drop_money_updates`), and revision history masks old and new values (`mask_revision_changes`). Quotation prices are visible to the Prices holders and to anyone who may create, edit or approve quotations (`sees_quotation_prices`) (`backend/app/modules/crm/access.py:241`, `backend/app/modules/crm/access.py:245`, `backend/app/modules/crm/access.py:254`, `backend/app/modules/crm/access.py:265`, `backend/app/modules/crm/access.py:273`).

## 4. Settings

### Where and how

The CRM Settings page (`/dashboard/crm/settings`) is the shared settings page with the title "CRM settings", back target `/dashboard/crm`, tour prefix `crm-settings`, plus a leading section "Lists used in CRM forms" (`frontend/src/app/dashboard/crm/settings/page.tsx:12`, `frontend/src/app/dashboard/crm/settings/page.tsx:14`). It is guarded by View on the Settings tab (`frontend/src/app/dashboard/crm/settings/page.tsx:9`). The lists section holds two managers: "Payment Terms" and "Document Categories"; it states "Payment terms and document categories offered in inquiries, tenders and quotations. Add, edit or remove entries any time — changes show up in the forms straight away." (`frontend/src/components/crm/masters/CrmListsSection.tsx:15`, `frontend/src/components/crm/masters/CrmListsSection.tsx:36`). The lists are described in [crm-masters.md](crm-masters.md).

The settings values are stored by the shared framework:

| Route | Permission | Purpose | Source |
|---|---|---|---|
| `GET /crm/settings` | CRM Settings View | Values, specs, groups, `is_default`, `can_edit`, and the note "Only admins or users granted Settings → Edit in the CRM permission matrix can change these settings — ask an admin." | `backend/app/core/settings_framework.py:598`, `backend/app/core/settings_framework.py:539`, `backend/app/core/settings_framework.py:551` |
| `PUT /crm/settings` body `{"values": {key: value}}` | admin or explicit `crm:settings:edit` | Partial update. All values and the cross-field rule are validated first; nothing is saved on any error (HTTP 422); a concurrent save gives HTTP 409 "Someone else changed this setting at the same moment — nothing was saved; reload the page and save again." | `backend/app/core/settings_framework.py:602`, `backend/app/core/settings_framework.py:451`, `backend/app/core/settings_framework.py:565` |
| `POST /crm/settings/reset/{key}` | same | Deletes the stored value so the code default applies again | `backend/app/core/settings_framework.py:617`, `backend/app/core/settings_framework.py:504` |

Rules of the framework: a value equal to the code default deletes the company-wide row so later changes of the default stay live; every change and every reset writes an audit-log row of type `module_setting` with the summary "<label>: <old> → <new>" or "<label> reset to default (<value>)"; a locked setting cannot be changed from the screen; CRM settings are company-wide (no per-plant values) (`backend/app/core/settings_framework.py:20`, `backend/app/core/settings_framework.py:484`, `backend/app/core/settings_framework.py:498`, `backend/app/core/settings_framework.py:522`, `backend/app/core/settings_framework.py:464`). A key that is not a CRM setting is refused with "'<key>' is not a CRM setting — reload the page and try again." (`backend/app/core/settings_framework.py:463`).

### Every CRM setting

All keys are registered for the module `crm` with label "CRM" (`backend/app/modules/crm/settings.py:44`, `backend/app/modules/crm/settings.py:45`). The quotation keys moved from the retired Sales module on 2026-10-30; the migration copies `sales.sales_head_id` to `crm.quotation_head_id` and `sales.quotation_*` to `crm.quotation_*` (`backend/app/modules/crm/settings.py:8`, `backend/app/modules/crm/settings.py:9`).

**Group "Quotation approval limits"** (`backend/app/modules/crm/settings.py:21`)

| Key | Label | Type | Default in code | Range | Help text and use | Source |
|---|---|---|---|---|---|---|
| `quotation_head_id` | BD Head (quotation approver) | user | none | | "Approves every quotation (the first stage). If blank, the head of the Sales / BD department is used. This person also needs 'Approve' on CRM › Inquiries & Tenders › Quotations." Used by `quotation_head_ids` | `backend/app/modules/crm/settings.py:27`, `backend/app/modules/crm/services/quotation_status.py:158` |
| `quotation_auto_approve_value` | No approval up to (₹, incl. GST) | decimal | 0.0 | 0 or more | "A quotation worth at most this, with no discount, goes straight to Approved. 0 = every quotation needs the BD Head." | `backend/app/modules/crm/settings.py:30`, `backend/app/modules/crm/services/quotation_status.py:136` |
| `quotation_director_value` | Senior manager approval above (₹, incl. GST) | decimal | 5000000.0 | 0 or more | "A quotation worth more than this also needs a Senior manager after the BD Head." | `backend/app/modules/crm/settings.py:32`, `backend/app/modules/crm/services/quotation_status.py:137` |
| `quotation_partner_value` | Director approval above (₹, incl. GST) | decimal | 20000000.0 | 0 or more | "A quotation worth more than this goes up to a Director (the top approver)." | `backend/app/modules/crm/settings.py:34`, `backend/app/modules/crm/services/quotation_status.py:138` |
| `quotation_director_discount_percent` | Senior manager approval for a discount above (%) | decimal | 10.0 | 0 to 100 | "A header discount above this % (a flat discount is converted to %) needs a Senior manager." | `backend/app/modules/crm/settings.py:36`, `backend/app/modules/crm/services/quotation_status.py:139` |
| `quotation_partner_discount_percent` | Director approval for a discount above (%) | decimal | 20.0 | 0 to 100 | "A header discount above this % needs a Director." | `backend/app/modules/crm/settings.py:38`, `backend/app/modules/crm/services/quotation_status.py:140` |
| `quotation_default_validity_days` | Default validity (days) | int | 30 | 1 to 365 | "A quotation sent without a Valid Until date is valid this many days from the quote date. After it, an unanswered quotation expires automatically." | `backend/app/modules/crm/settings.py:40`, `backend/app/modules/crm/services/quotation_status.py:358` |

The comment in the registration states that who approves is fixed (BD Head, then Senior manager, then Director as top; the comment itself still reads "Director -> Partner (top)"), and the values decide how far up it goes (`backend/app/modules/crm/settings.py:26`). The settings framework validates each number by its type and range; there is no check between the keys, so for example a Senior manager limit above the Director limit is accepted (`backend/app/modules/crm/settings.py:44`, `backend/app/modules/crm/settings.py:47`). The approval ranking that reads these values is in section 7.

**Groups "Notification — <event>"**: one group per event in `NOTIFY_EVENTS`, group key `notify_<event>`, label "Notification — <label>" (`backend/app/core/notify_rules.py:29`, `backend/app/core/notify_rules.py:31`). Each event has four keys:

| Key pattern | Label | Type | Default | Meaning | Source |
|---|---|---|---|---|---|
| `notify_<event>_enabled` | Send this notification | bool | false (Off) | "Sent when <trigger>. The person who did it is not notified. Off = nobody is notified." | `backend/app/core/notify_rules.py:40` |
| `notify_<event>_users` | Notify these people | users | empty | People to notify | `backend/app/core/notify_rules.py:42` |
| `notify_<event>_channels` | Channels | multi-select: Portal bell (`bell`), Email (`email`), Microsoft Teams (`teams`) | `["bell"]` | "Bell = portal notification. Email goes to each person's work email. Teams needs the person to have signed in with Microsoft." | `backend/app/core/notify_rules.py:25`, `backend/app/core/notify_rules.py:43` |
| `notify_<event>_emails` | Also email these addresses | list of addresses | empty | "Extra addresses outside the list above, e.g. a team mailbox. Sent whenever this notification is on, even if Email is not ticked." | `backend/app/core/notify_rules.py:46` |

| Event key | Label | Trigger text | Fired from | Source |
|---|---|---|---|---|
| `organization_create` | Customer Organization created | a new customer organization is added in CRM | `POST /crm/organizations` | `backend/app/modules/crm/settings.py:15`, `backend/app/modules/crm/routes/organizations.py:314` |
| `inquiry_create` | Inquiry created | a new inquiry is created | `POST /crm/inquiries` | `backend/app/modules/crm/settings.py:16`, `backend/app/modules/crm/routes/inquiries.py:277` |
| `tender_create` | Tender created | a new tender is created | `POST /crm/tenders` | `backend/app/modules/crm/settings.py:17`, `backend/app/modules/crm/routes/tenders.py:233` |

Cross-field validation of a rule (`validate_notification_rules`), each refusal HTTP 422: an invalid extra address is "<label> → Also email these addresses: "<addr>" is not a valid email address — fix or remove it (separate addresses with commas)."; switched on with nobody to tell is "<label> is switched on but nobody would receive it — add people or email addresses, or switch it off."; people selected with no channel is "<label>: people are selected but no channel is ticked — tick Portal bell, Email or Teams." (`backend/app/core/notify_rules.py:53`, `backend/app/core/notify_rules.py:57`, `backend/app/core/notify_rules.py:61`, `backend/app/core/notify_rules.py:64`). Recipients must be active users with access to the CRM module: "<label>: <name> has no access to the crm module — pick someone who does, or give them the module in Users first." (`backend/app/core/settings_framework.py:183`, `backend/app/core/settings_framework.py:193`).

How the rule fires (`fire_rule`): nothing is sent unless `notify_<event>_enabled` is true; the actor and any `skip_user_ids` are left out (the create routes pass the people a role event already reached); bell and Teams go to each picked active user whose profile has notifications on; e-mail is sent to the users when the channel is ticked, and to the extra addresses always, after the response as a background task; the subject carries the tag "[CRM]" (`backend/app/core/notify_rules.py:110`, `backend/app/core/notify_rules.py:112`, `backend/app/core/notify_rules.py:119`, `backend/app/core/notify_rules.py:126`, `backend/app/core/notify_rules.py:133`, `backend/app/core/notify_rules.py:154`). Bell rows of a rule have the type `crm_rule_<event>`; because the type does not end in `_created`, a rule bypasses the global suppression of create notices (`backend/app/core/notify_rules.py:6`, `backend/app/core/notify_rules.py:120`).

The code default of every notification rule is Off; whether any is switched on in production is not in the code (see Open questions).

### Stage, status and priority: coded, not settings

There is no stage, status or priority setting in CRM; they are constants in code, and Role visibility can only restrict which values a role is offered.

| Constant | Values | Source |
|---|---|---|
| Inquiry statuses (`INQ_STATUSES`) | Lead, Requirement Received, R&D / Technical Review, Qualified Inquiry, Quotation Sent, Order Received, Closed - Ordered, Closed - Not Ordered | `backend/app/modules/crm/models/inquiry.py:15` |
| Inquiry stages (`INQ_STAGES`, in the route file) | Requirement Received, Requirement Qualified, Quotation Sent, Negotiation, Order Received, Closed – Not Ordered | `backend/app/modules/crm/routes/inquiries.py:63` |
| Tender statuses (`TND_STATUSES`) | Waiting for Future Tender, Tender Published, Tender Participation, Tender Submitted, LOA / Order Received, Closed – Ordered, Closed – Not Ordered, Tender Cancelled | `backend/app/modules/crm/models/tender.py:15` |
| Tender stages (`TND_STAGES`, in the route file) | Tender Published, Documents Downloaded, Participate Decision, Design Started, Costing Completed, Technical Offer Prepared, Commercial Offer Prepared, Management Approval, Bid Submitted, Technical Qualified, Financial Opened, Awarded / Lost | `backend/app/modules/crm/routes/tenders.py:54` |
| Priority | Standard, Urgent (`PRIORITY_LABELS`); older values map to these two | `backend/app/core/priority.py:11`, `backend/app/core/priority.py:43` |
| Organization scope (`ORG_SCOPES`) | domestic, international | `backend/app/modules/crm/services/org_scope.py:19` |
| Quotation statuses | draft, submitted, approved, sent, accepted, lost, expired | `backend/app/modules/crm/services/quotation_status.py:42` |
| Follow-up status | Open, Closed, Hold (front end) | `frontend/src/components/crm/constants.ts:33` |

The front end carries its own copies of the stage and status lists; the tender stage list there is shorter than the backend list (compare the two constants) (`frontend/src/components/crm/constants.ts:161`, `frontend/src/components/crm/constants.ts:170`, `frontend/src/components/crm/constants.ts:180`). Stage movement rules are in [pipeline-stages-and-workflow.md](pipeline-stages-and-workflow.md).

## 5. Notifications

Three mechanisms exist and all of them show in the CRM context: setting rules (section 4, three events), role events, and direct notifications. A person's profile switch "notifications enabled" silences the bell and Teams of role events and direct notifications (not security ones) (`backend/app/core/notification_events.py:268`, `backend/app/utils/notifications.py:153`).

### Role events

A role event reaches the members of every active role subscribed to it, and anyone with a personal subscription (a personal entry replaces the role channels for that user; an empty list switches the event off for them). A member is told only when they hold the event's `access` permission (admins pass) and, where the caller passes it, can open the very record under the data scope. The person who caused the event is never told. Bell and Teams rows are written in the caller's transaction; e-mails go out after the response in the background and are not sent from a job (`backend/app/core/notification_events.py:4`, `backend/app/core/notification_events.py:214`, `backend/app/core/notification_events.py:240`, `backend/app/core/notification_events.py:251`, `backend/app/core/notification_events.py:259`, `backend/app/core/notification_events.py:280`). Subscriptions are stored on the role as `{"crm.<event>": ["bell","email","teams"]}` (`backend/app/core/notification_events.py:6`). Nothing is delivered for an event no role subscribes to. The module docstring states that the events are fired from the inquiry and tender routes, the quotation status service and its approval callback, the R&D response in `requirement_movement.py`, and the daily CRM job (`backend/app/core/events/crm.py:3`).

| Event key | Label | Trigger | Access a member must hold | Registered default channels | Kind | Fired from | Source |
|---|---|---|---|---|---|---|---|
| `quotation_submitted` | Quotation sent for approval | a quotation is submitted for approval | `crm:inquiries_tenders.quotations:approve` | bell, teams | approval | `quotation_status.submit` | `backend/app/core/events/crm.py:12`, `backend/app/modules/crm/services/quotation_status.py:335` |
| `inquiry_received` | New inquiry received | a new customer inquiry is logged in CRM | `crm:inquiries_tenders:view` | bell | info | `POST /crm/inquiries` | `backend/app/core/events/crm.py:19`, `backend/app/modules/crm/routes/inquiries.py:260` |
| `tender_received` | New tender added | a new tender is added in CRM | `crm:inquiries_tenders:view` | bell | info | `POST /crm/tenders` | `backend/app/core/events/crm.py:24`, `backend/app/modules/crm/routes/tenders.py:216` |
| `quotation_approved` | Quotation approved | a quotation is released (approved) and can be sent to the customer | `crm:inquiries_tenders.quotations:view` | bell | info | approval decision, or submit with no approval needed | `backend/app/core/events/crm.py:31`, `backend/app/modules/crm/services/quotation_status.py:226`, `backend/app/modules/crm/services/quotation_status.py:320` |
| `quotation_returned` | Quotation returned for changes | an approver returns a quotation to its creator for changes | `crm:inquiries_tenders.quotations:view` | bell | info | approval decision `returned` | `backend/app/core/events/crm.py:36`, `backend/app/modules/crm/services/quotation_status.py:237` |
| `quotation_rejected` | Quotation rejected | an approver rejects a quotation | `crm:inquiries_tenders.quotations:view` | bell | info | approval decision `rejected` | `backend/app/core/events/crm.py:41`, `backend/app/modules/crm/services/quotation_status.py:237` |
| `quotation_expired` | Quotation expired | a sent / approved quotation's validity ended without a customer decision | `crm:inquiries_tenders.quotations:view` | bell | info | `expire_due`, run when a quotation list is opened | `backend/app/core/events/crm.py:46`, `backend/app/modules/crm/services/quotation_status.py:455`, `backend/app/modules/crm/routes/workflow.py:419` |
| `tor_responded` | R&D answered a Technical Requirement | R&D submits its response to a Technical Requirement (TOR) sent from an inquiry or tender | `crm:inquiries_tenders.send_tor:view` | bell | info | R&D response in `requirement_movement.py` | `backend/app/core/events/crm.py:53`, `backend/app/modules/crm/services/requirement_movement.py:699` |
| `tor_closed` | R&D closed a Technical Requirement without a response | R&D closes a TOR without a response; BD continues and can re-send it later | `crm:inquiries_tenders.send_tor:view` | bell | info | `requirement_movement.py` | `backend/app/core/events/crm.py:58`, `backend/app/modules/crm/services/requirement_movement.py:769` |
| `rnd_accepted` | R&D accepted a requirement | R&D accepts a requirement (or a new revision of it) that BD sent | `crm:inquiries_tenders.send_tor:view` | bell | info | not fired from any code path (see section 9) | `backend/app/core/events/crm.py:63` |
| `rnd_returned` | R&D returned a requirement | R&D returns a requirement to BD with the reason to fix before it is sent again | `crm:inquiries_tenders.send_tor:view` | bell | info | not fired from any code path (see section 9) | `backend/app/core/events/crm.py:68` |
| `quotation_expiring` | Quotation validity ending soon | a sent / approved quotation's validity ends in 3 days | `crm:inquiries_tenders.quotations:view` | bell, teams | reminder | daily CRM job | `backend/app/core/events/crm.py:75`, `backend/app/modules/crm/services/quotation_status.py:474` |
| `followup_overdue` | Follow-up overdue | an open inquiry / tender follow-up passed its follow-up date yesterday | `crm:inquiries_tenders.followups:view` | bell | reminder | daily CRM job | `backend/app/core/events/crm.py:80`, `backend/app/tasks/followup_reminders.py:131` |
| `tender_submission_due` | Tender submission date approaching | a live tender's last date (closing date-time, else submission date) is 7, 3 or 1 day(s) away | `crm:inquiries_tenders:view` | bell, teams | reminder | daily CRM job | `backend/app/core/events/crm.py:85`, `backend/app/tasks/tender_deadline_reminders.py:95` |

The quotation role events carry the details Quotation, Inquiry or Tender, Customer, Net value, and a record scope check on the inquiry or tender (`backend/app/modules/crm/services/quotation_status.py:195`, `backend/app/modules/crm/services/quotation_status.py:207`). A withdrawal by the submitter fires no role event (`backend/app/modules/crm/services/quotation_status.py:238`).

### Direct notifications

A direct notification names its recipients in code; a role's Notifications tab and a person's override only pick the channels (`backend/app/core/notification_events.py:74`, `backend/app/core/notification_events.py:76`).

| Notification type | Label | Recipient (as registered) | Registered default channels | Kind | Sent from | Source |
|---|---|---|---|---|---|---|
| `activity_followup_due_today` | Follow-up due today | the follow-up owner (the person it is assigned to, else its creator) | bell, teams | reminder | daily CRM job | `backend/app/core/events/direct_scheduled.py:18`, `backend/app/tasks/followup_reminders.py:26` |
| `activity_followup_due_tomorrow` | Follow-up due tomorrow | same | bell, teams | reminder | daily CRM job | `backend/app/core/events/direct_scheduled.py:24`, `backend/app/tasks/followup_reminders.py:25` |
| `activity_followup_overdue` | Follow-up overdue | same | bell, teams | reminder | daily CRM job | `backend/app/core/events/direct_scheduled.py:30`, `backend/app/tasks/followup_reminders.py:27` |
| `crm_tender_deadline` | Tender closing soon | the tender's creator and its BD owner | bell, teams | reminder | daily CRM job (7, 3, 1 day), also e-mailed | `backend/app/core/events/direct_scheduled.py:36`, `backend/app/tasks/tender_deadline_reminders.py:22` |
| `crm_library_share` | Knowledge Hub file shared with you | the colleague the file is shared with | bell | info | `POST /crm/library/documents/{id}/share` | `backend/app/core/events/direct_crm_library.py:8`, `backend/app/modules/crm/routes/library.py:601` |
| `rnd_requirement_accepted` | R&D accepted the requirement | the BD person who sent the requirement and the BD owner of the inquiry or tender | bell (the default of `register_direct`) | info | R&D requirement acceptance | `backend/app/core/events/direct_rnd_crm_projects.py:176`, `backend/app/modules/rnd/services/requirements.py:319` |
| `rnd_requirement_returned` | R&D returned the requirement | same | bell, teams, email | assignment | R&D requirement return | `backend/app/core/events/direct_rnd_crm_projects.py:181`, `backend/app/core/events/direct_rnd_crm_projects.py:186` |
| `rnd_request_details_asked` | R&D needs more details | the BD person who sent the requirement | bell (the default of `register_direct`) | info | R&D query | `backend/app/core/events/direct_rnd_crm_projects.py:188`, `backend/app/modules/crm/services/requirement_movement.py:542` |
| `rnd_request_responded` | R&D responded to your request | the BD person who sent the requirement | bell (the default of `register_direct`) | info | R&D response | `backend/app/core/events/direct_rnd_crm_projects.py:193`, `backend/app/modules/crm/services/requirement_movement.py:691` |
| `rnd_request_closed` | R&D closed your request | the BD person who sent the requirement | bell (the default of `register_direct`) | info | R&D closes a request | `backend/app/core/events/direct_rnd_crm_projects.py:198`, `backend/app/modules/crm/services/requirement_movement.py:761` |
| `crm_file_shared_with_rnd` | BD shared a file with R&D | the R&D head(s), except the person who shared | bell (the default of `register_direct`) | info | Share with R&D on a CRM Documents row | `backend/app/core/events/direct_rnd_crm_projects.py:165`, `backend/app/modules/crm/routes/documents.py:392` |
| `rnd_file_shared_with_bd` | R&D shared a file with BD | the BD owner of the inquiry or tender and the person who created it, except the person who shared | bell (the default of `register_direct`) | info | Share with BD on an R&D requirement document | `backend/app/core/events/direct_rnd_crm_projects.py:172`, `backend/app/modules/rnd/routes/requirement_work.py:527` |
| `rnd_task_assigned_manager` | Someone who reports to you got a task | the assignee's Reports-to manager (Organization > Department) | bell (the default of `register_direct`) | info | an R&D task or sub-task is given (requirement or project task) | `backend/app/core/events/direct_rnd_crm_projects.py:83`, `backend/app/modules/rnd/routes/requirement_work.py:927`, `backend/app/modules/rnd/routes/project_tasks.py:699` |

The R&D direct notifications are listed here because they land with BD; their business rules are in [requirement-and-rnd-handoff.md](requirement-and-rnd-handoff.md). Entries registered without `default_channels` take the default of `register_direct`: bell only, kind info (`backend/app/core/notification_events.py:74`, `backend/app/core/events/direct_rnd_crm_projects.py:9`).

### Notifications that are coded but never delivered

The create routes also call `broadcast_except` and `notify_user` with the types `inquiry_created` and `tender_created`. The notification layer suppresses every type ending `_created`, `_updated` or `_deleted` ("Record create/update/delete events are not notified at all", 2026-09-30), so these calls send nothing; the working channels are the role events `inquiry_received` and `tender_received` and the setting rules (`backend/app/utils/notifications.py:85`, `backend/app/utils/notifications.py:88`, `backend/app/utils/notifications.py:182`, `backend/app/utils/notifications.py:207`, `backend/app/modules/crm/routes/inquiries.py:269`, `backend/app/modules/crm/routes/inquiries.py:273`, `backend/app/modules/crm/routes/tenders.py:225`, `backend/app/modules/crm/routes/tenders.py:229`).

## 6. Scheduled jobs

| Job id | Label in the monitor | Schedule | Re-runnable | What it does | Source |
|---|---|---|---|---|---|
| `activity_followup_reminders` | CRM follow-up reminders | every day at 08:00, scheduler time zone `Asia/Kolkata` | flagged idempotent in `JOB_INFO`; only the direct follow-up and direct tender reminders are de-duplicated, the role events are not | (1) direct reminders to the follow-up owner, (2) the role event `followup_overdue`, (3) tender deadline reminders at 7, 3 and 1 day(s), (4) the role event `quotation_expiring` for quotations expiring in 3 days; the follow-up part commits at the end of the function; each tender reminder commits on its own (`tender_deadline_reminders.py:98`) and a failed tender rolls back (`:106`) on the same session | `backend/app/main.py:925`, `backend/app/main.py:953`, `backend/app/core/jobs.py:28`, `backend/app/tasks/followup_reminders.py:54`, `backend/app/tasks/followup_reminders.py:112`, `backend/app/tasks/followup_reminders.py:113` |

The three reminders after the first run inside the same job function (`_send_role_reminders`), so there is no separate job id for tender or quotation reminders (`backend/app/tasks/followup_reminders.py:116`, `backend/app/tasks/followup_reminders.py:142`, `backend/app/tasks/followup_reminders.py:146`). The job is wrapped by the job monitor: every run is stored with start, end, status, rows and error; a second worker or replica skips a run that is already in progress; the monitor can re-run jobs listed as idempotent, which needs Edit on Organization › System Monitor (`backend/app/core/jobs.py:1`, `backend/app/core/jobs.py:13`, `backend/app/core/permission_registry.py:76`). Failures inside the entry point are logged and the session rolled back (`backend/app/tasks/followup_reminders.py:157`).

**Tender deadline details.** Candidates are live tenders whose closing date-time (else submission date) falls from today through seven days ahead; a tender is reminded when the days left are 7, 3 or 1 and its status does not start with "Closed", "Tender Cancelled" or "Tender Submitted". The creator and the BD owner (a typed name matched to an active user by name) get a direct notification and, after the commit, an e-mail with the rows Tender, Tender no., Last date, Status; each user receives each milestone once (de-duplication by user, tender and title); roles subscribed to `tender_submission_due` are told as well, skipping those direct people. The title is "Tender <universal id> closes in <n> day(s)" and the message "Tender <name> (<organization or 'customer'>) closes on <date> (status: <status>). Finish the bid documents and submit it before then." (`backend/app/tasks/tender_deadline_reminders.py:23`, `backend/app/tasks/tender_deadline_reminders.py:25`, `backend/app/tasks/tender_deadline_reminders.py:38`, `backend/app/tasks/tender_deadline_reminders.py:52`, `backend/app/tasks/tender_deadline_reminders.py:66`, `backend/app/tasks/tender_deadline_reminders.py:77`, `backend/app/tasks/tender_deadline_reminders.py:82`, `backend/app/tasks/tender_deadline_reminders.py:83`, `backend/app/tasks/tender_deadline_reminders.py:95`, `backend/app/tasks/tender_deadline_reminders.py:100`).

**Quotation expiry.** Expiry itself (status `expired`) is not performed by the scheduled job: `expire_due` runs when someone opens the quotations list of an inquiry or tender, although its comment there says "since the daily job last ran" (`backend/app/modules/crm/services/quotation_status.py:447`, `backend/app/modules/crm/routes/workflow.py:419`). Only the 3-day warning runs in the job (`backend/app/modules/crm/services/quotation_status.py:466`). See [quotations.md](quotations.md).

## 7. Approval type

CRM registers one approval type with the central approval engine (`backend/app/modules/crm/services/quotation_status.py:260`).

| Property | Value | Source |
|---|---|---|
| Key | `crm.quotation` (label "CRM quotation") | `backend/app/modules/crm/services/quotation_status.py:49`, `backend/app/modules/crm/services/quotation_status.py:261` |
| Entity type | `crm_quotation` | `backend/app/modules/crm/services/quotation_status.py:50` |
| Module, tab, feature | `crm`, `inquiries_tenders`, `quotations` | `backend/app/modules/crm/services/quotation_status.py:261` |
| Opens at | `/dashboard/crm/quotations/{id}` | `backend/app/modules/crm/services/quotation_status.py:262` |
| Description | "Price / discount release of a quotation before it is sent to the customer — BD Head, then Senior manager / Director by value or discount (limits in CRM › Settings › Quotation approval limits)." | `backend/app/modules/crm/services/quotation_status.py:263` |
| Default stages | "BD Head" (record field `sales_head_ids`, condition `approval_rank` ≥ 1), "Senior manager" (`director_ids`, `approval_rank` ≥ 2), "Director" (`partner_ids`, `approval_rank` ≥ 3) | `backend/app/modules/crm/services/quotation_status.py:66`, `backend/app/modules/crm/services/quotation_status.py:68`, `backend/app/modules/crm/services/quotation_status.py:70`, `backend/app/modules/crm/services/quotation_status.py:72` |
| Engine flags | `require_permission=True`, `distinct_approvers=False`, `allow_self_approval=False` | `backend/app/modules/crm/services/quotation_status.py:267` |
| Context fields | `approval_rank` (1 BD Head, 2 Senior manager, 3 Director), `discount_percent`, `sales_head_ids`, `director_ids`, `partner_ids` (the key `sales_head_ids` is kept because stored workflows refer to it) | `backend/app/modules/crm/services/quotation_status.py:55`, `backend/app/modules/crm/services/quotation_status.py:59` |
| Approver set | BD Head: the `quotation_head_id` user, else the head(s) of a department named Sales, BD, Business Development, "Sales/BD" or "Sales & BD"; Senior manager: users flagged `is_director`; Director: users flagged `is_partner` (the keys `director_ids` and `partner_ids` keep their old names). Each must be active, hold `quotations:approve`, and not be the creator or submitter | `backend/app/modules/crm/services/quotation_status.py:158`, `backend/app/modules/crm/services/quotation_status.py:173`, `backend/app/modules/crm/services/quotation_status.py:180` |
| Decision guard | a decision is refused when the quotation, or its inquiry or tender, was deleted | `backend/app/modules/crm/services/quotation_status.py:244`, `backend/app/modules/crm/services/quotation_status.py:249` |

**Rank.** `approval_rank` is worked out on submission: if the workflow "CRM quotation" in Organization › Approval Workflows is switched off the rank is 0 ("approval is switched off in Organization › Approval Workflows › CRM quotation") and the quotation is approved on submit; otherwise rank 0 when the net value is at most the auto-approve limit (and above 0) with no discount, else 1; the value above the Director limit gives 3, above the Senior manager limit 2; a discount above the Director percent gives 3, above the Senior manager percent 2 (the highest wins) (`backend/app/modules/crm/services/quotation_status.py:124`, `backend/app/modules/crm/services/quotation_status.py:131`, `backend/app/modules/crm/services/quotation_status.py:142`, `backend/app/modules/crm/services/quotation_status.py:143`, `backend/app/modules/crm/services/quotation_status.py:146`, `backend/app/modules/crm/services/quotation_status.py:149`, `backend/app/modules/crm/services/quotation_status.py:152`). A value limit of 0 disables that limit (`backend/app/modules/crm/services/quotation_status.py:143`). Submission is refused when a needed approver level has nobody: "Can't submit quotation <number> for <BD Head|Senior manager|Director> approval: <hint>" with hints naming CRM › Settings › BD Head, Organization › Role & Permissions and Organization › Info › Directors (`backend/app/modules/crm/services/quotation_status.py:183`, `backend/app/modules/crm/services/quotation_status.py:307`, `backend/app/modules/crm/services/quotation_status.py:309`). The money amounts, statuses and screens are described in [quotations.md](quotations.md). A decision outcome returns the quotation to `draft` on rejection, return or withdrawal (`backend/app/modules/crm/services/quotation_status.py:235`).

Approval e-mails and the inbox are engine features described in the Organization documents; the approval type list is generated in [approval types](../../03-reference/approval-types.md).

## 8. Audit and other registrations

| Registration | What | Source |
|---|---|---|
| Audit-log module map | The entity types `organization`, `quotation_revision`, `tender`, `tender_spec`, `inquiry`, `inquiry_spec` and `activity` are classified as module `crm` for older rows without `module_key` | `backend/app/modules/organization/routes/audit_log.py:19`, `backend/app/modules/organization/routes/audit_log.py:22`, `backend/app/modules/organization/routes/audit_log.py:23` |
| Automatic audit (ORM-level) | Registered with module `crm`: Product (`product`), Specification (`product_specification`), Application (`product_application`), Library folder (`crm_library_folder`), Library file (`crm_library_document`) | `backend/app/core/audit_registry.py:578`, `backend/app/core/audit_registry.py:579`, `backend/app/core/audit_registry.py:583`, `backend/app/core/audit_registry.py:587`, `backend/app/core/audit_registry.py:588` |
| Quotation status audit | Each status change writes an audit row of entity `quotation` with the field `status`, old and new values | `backend/app/modules/crm/services/quotation_status.py:85`, `backend/app/modules/crm/services/quotation_status.py:100` |
| Settings audit | entity `module_setting`, module `crm` | `backend/app/core/settings_framework.py:20` |
| Report export audit | entity `report_export`, module `crm`, sub-tab `reports` | `backend/app/core/reporting/router.py:262` |
| Scoped models | Organization, Inquiry, Tender, Activity | `backend/app/modules/crm/access.py:90` |
| Reporting provider | `app.modules.crm.reporting` is loaded as a reports provider | `backend/app/core/reporting/providers.py:8` |
| Segregation-of-duty rules | none for CRM: `sod_rules.py` has no CRM entry | `backend/app/core/sod_rules.py:59` |

Organizations, inquiries and tenders write their own audit rows by per-route helpers (the older style), not through the automatic registry (`backend/app/core/audit.py:6`). Follow-ups write none (see [activities-and-followups.md](activities-and-followups.md)).

## 9. Guided tours

The guided tour configurations are TypeScript files under `frontend/src/lib/tour/configs/`, selected by route in `frontend/src/lib/tour/registry.ts` and, for the CRM-only pages, `frontend/src/lib/tour/modules/crm.ts`. A page with no matching entry shows no tour content (`frontend/src/lib/tour/registry.ts:58`).

| Route (pattern) | Tour config | Covers | Source |
|---|---|---|---|
| `/dashboard/crm` | `crmDashboard` | navigation tabs (Dashboard, Customer Organizations, Inquiries & Tenders, Products, Reports, Settings, Notifications), the count cards and the lists | `frontend/src/lib/tour/registry.ts:65`, `frontend/src/lib/tour/configs/crmDashboard.ts:8` |
| `/dashboard/crm/organizations` without `?id` | `crmOrganizationsList` | the organizations list | `frontend/src/lib/tour/registry.ts:75` |
| `/dashboard/crm/organizations?id=...` and `/dashboard/crm/organizations/<ref>` | `crmOrganizationDetail` | the organization detail page | `frontend/src/lib/tour/registry.ts:76`, `frontend/src/lib/tour/modules/crm.ts:11` |
| `/dashboard/crm/organizations/new` and `/.../<ref>/edit` | `crmOrganizationForm` | create and edit organization form | `frontend/src/lib/tour/registry.ts:80` |
| `/dashboard/crm/inquiries` without `?id` | `crmInquiriesList` | the Inquiries & Tenders list | `frontend/src/lib/tour/registry.ts:91` |
| `/dashboard/crm/inquiries?id=&type=inquiry` and `/dashboard/crm/inquiries/<ref>` | `crmInquiryDetailPage`, or `crmInquiryEditForm` while the inline edit form is on screen (it probes for the Save button `inq-save`) | inquiry detail; the detail tour embeds the quotation form, follow-up form, MoM export and R&D dialog tours | `frontend/src/lib/tour/registry.ts:30`, `frontend/src/lib/tour/registry.ts:94`, `frontend/src/lib/tour/registry.ts:98`, `frontend/src/lib/tour/configs/crmInquiryDetailPage.ts:2` |
| `/dashboard/crm/inquiries?id=&type=tender` and `/dashboard/crm/tenders/<ref>` | `crmTenderDetail`, or `crmTenderEditForm` (probes `tnd-save`) | tender detail | `frontend/src/lib/tour/registry.ts:35`, `frontend/src/lib/tour/registry.ts:92`, `frontend/src/lib/tour/registry.ts:106` |
| `/dashboard/crm/inquiries/new` | `crmNewRecordForm` | new inquiry or tender (combines `crmInquiryForm` and `crmTenderForm`) | `frontend/src/lib/tour/registry.ts:102`, `frontend/src/lib/tour/configs/crmNewRecordForm.ts:2` |
| `/dashboard/crm/followups` | `crmFollowUps` | the three buckets, the table, Back | `frontend/src/lib/tour/registry.ts:110` |
| `/dashboard/crm/settings` | `crmSettings` | Settings gear, "Lists used in CRM forms", "Payment Terms", the notification rules group (target `crm-settings-group-notify_organization_create`), Save | `frontend/src/lib/tour/registry.ts:114`, `frontend/src/lib/tour/configs/crmSettings.ts:8` |
| `/dashboard/crm/technical-offer/<ref>` | `crmTechnicalOfferViewer` | the Technical Offer Request viewer (link e-mailed to R&D) | `frontend/src/lib/tour/modules/crm.ts:15` |
| `/dashboard/products` | `crmProducts` | CRM › Products | `frontend/src/lib/tour/modules/crm.ts:21` |
| `/dashboard/crm/reports` | `crmReports` | period and comparison, filters, key numbers, charts, "What is showing", Export to Excel | `frontend/src/lib/tour/modules/crm.ts:25`, `frontend/src/lib/tour/configs/crmReports.ts:8` |
| `/dashboard/crm/library` | `crmSalesLibrary` | "+ Upload", "+ New folder", counts, search, filter, folders, "Recently added", documents | `frontend/src/lib/tour/modules/crm.ts:29`, `frontend/src/lib/tour/configs/crmSalesLibrary.ts:8` |

Pop-up tours without their own route (used inside the detail tours): `crmActivityForm` ("Log a Follow Up"), `crmFollowUpList` (row buttons View, Edit, Change Status, Export MoM, Delete), `crmMomExport` ("Export Meeting MOM"), `crmQuotationForm` ("Create Quotation"), `crmTorDialog` ("Send Technical Requirement to R&D"), `crmInquiryForm`, `crmTenderForm` (`frontend/src/lib/tour/configs/crmInquiryDetailPage.ts:2`, `frontend/src/lib/tour/configs/crmTenderDetail.ts:2`, `frontend/src/lib/tour/configs/crmNewRecordForm.ts:2`).

Gaps seen in the tours:

- The dashboard tour has no step for the Knowledge Hub tab (target `crm-nav-folder`) (`frontend/src/lib/tour/configs/crmDashboard.ts:8`, `frontend/src/components/crm/CrmNav.tsx:94`).
- The settings tour describes only the notification rules and the two lists; the group "Quotation approval limits" has no step, and its text says "Everyone with CRM can read it" while the page needs View on the Settings tab (`frontend/src/lib/tour/configs/crmSettings.ts:10`, `frontend/src/app/dashboard/crm/settings/page.tsx:9`).
- The tour of an organization has no follow-up step because the tab does not exist (`frontend/src/components/crm/OrganizationDetailPanel.tsx:29`).

## 10. Not built, switched off and code observations

Not built:

- No stage, status or priority administration screen in CRM; they are constants (section 4).
- No SoD rule for CRM; the quotation approval engine only forbids self-approval and requires the `approve` permission (`backend/app/modules/crm/services/quotation_status.py:267`).
- No separate scheduled job for quotation expiry; no e-mail for follow-up reminders by default (section 6).
- No per-plant CRM settings (`backend/app/core/settings_framework.py:464`).

Code observations:

1. The role events `rnd_accepted` and `rnd_returned` are declared but no code path calls them (a search of `backend/app` outside tests finds only their declaration); R&D acceptance and return reach BD through the direct notifications `rnd_requirement_accepted` and `rnd_requirement_returned` (`backend/app/core/events/crm.py:63`, `backend/app/core/events/crm.py:68`, `backend/app/modules/rnd/services/requirements.py:319`).
2. `broadcast_except` and the `notify_user` calls with `inquiry_created` and `tender_created` send nothing because of the suffix suppression (section 5).
3. Quotation expiry runs on opening the quotation list, not in the scheduled job, although the code comment says the daily job runs it (section 6).
4. No cross-check between the quotation limits: a Senior manager limit above the Director limit, or a Senior manager discount above the Director discount, is accepted and the Director rule then wins (`backend/app/modules/crm/settings.py:47`, `backend/app/modules/crm/services/quotation_status.py:143`).
5. A user with `crm:dashboard:view` can call the opportunity endpoints that return value sums without Prices & margins (see [crm-dashboard-and-analytics.md](crm-dashboard-and-analytics.md)) (`backend/app/modules/crm/routes/opportunity.py:52`).
6. The Prices & margins hint says "The CRM Dashboard's pipeline values are not covered" (`backend/app/core/features/crm.py:75`).
7. The product list endpoints of the CRM lists (`/crm/products`, `/crm/product-categories`) still exist and need `crm:settings:edit` to change, although the Settings page now shows only Payment Terms and Document Categories (`backend/app/modules/crm/routes/products.py:40`, `backend/app/modules/crm/routes/product_categories.py:31`, `frontend/src/components/crm/masters/CrmListsSection.tsx:15`, `frontend/src/components/crm/masters/CrmListsSection.tsx:5`).
9. Read from the code, not executed: `GET /crm/activities?org_id=<id>` skips the follow-up data scope and, for callers holding Follow-ups View, returns that organization's inquiry and tender follow-ups outside their own scope; no screen uses it (see [activities-and-followups.md](activities-and-followups.md), observation 10) (`backend/app/modules/crm/routes/activities.py:145`, `backend/app/modules/crm/routes/activities.py:147`).
8. The reminders of tender last dates e-mail the creator and the BD owner by default (no setting), unlike the follow-up reminders (`backend/app/tasks/tender_deadline_reminders.py:5`, `backend/app/tasks/tender_deadline_reminders.py:99`).

## Open questions

- Which of the three setting rules (`organization_create`, `inquiry_create`, `tender_create`) are switched on in production, which roles subscribe to the role events, and who holds `crm:settings:edit`? The code holds the defaults only.
- The BD Head setting `quotation_head_id` has no default; is it set in production or is the Sales / BD department head used?
- The settings tour says CRM Settings can be read by everyone with CRM. Is that intended, given that the page needs View on the Settings tab?
- Should the role events `rnd_accepted` and `rnd_returned` be removed from the catalogue or wired to the R&D acceptance code?
