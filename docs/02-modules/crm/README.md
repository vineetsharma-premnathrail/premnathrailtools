---
doc_id: ERP-MOD-CRM-001
title: CRM - module overview
category: Module
status: Draft
version: 1.0
owner: Vineet Sharma (Project Lead)
audience: Product owner, business development team, R&D heads, approvers, administrators, developers
last_verified: 2026-12-07
review_cycle: Monthly
source_commit: 3cdd5ead plus uncommitted working-tree changes
sources: frontend/src/components/crm/CrmNav.tsx, frontend/src/app/dashboard/crm/, frontend/src/lib/tabAccess.ts, frontend/src/components/crm/InquiryDetailPanel.tsx, frontend/src/components/crm/TenderDetailPanel.tsx, frontend/src/components/crm/OrganizationDetailPanel.tsx, backend/app/modules/crm/access.py, backend/app/modules/crm/routes/, backend/app/modules/crm/services/, backend/app/modules/crm/settings.py, backend/app/modules/crm/reporting.py, backend/app/core/permission_registry.py, backend/app/core/data_scope.py, backend/app/core/permissions.py, backend/app/utils/notifications.py, backend/app/tasks/followup_reminders.py, backend/app/modules/rnd/routes/, backend/app/modules/projects/routes/project.py, backend/app/modules/accounts/service.py, backend/app/main.py
---

# CRM - module overview

CRM is the module in which business development records the customer, the customer's enquiry or tender, the technical requirement, the offer and the outcome. This page is the overview and the map of the thirteen other documents of the module. These documents describe the working tree, which includes uncommitted changes made by other sessions on top of commit `ff742397`. They must be re-verified after the code is committed.

Every statement on this page carries a citation read in the code while it was written. The sibling documents were written separately and were not used as a source. Where this page and a sibling disagree, the code citation decides. Disagreements found are listed in section 8.

Generated references (never edited by hand): [CRM API](../../03-reference/api/crm.md), [CRM tables](../../03-reference/database/crm.md), [permissions](../../03-reference/permissions.md), [approval types](../../03-reference/approval-types.md), [notification events](../../03-reference/notification-events.md), [scheduled jobs](../../03-reference/scheduled-jobs.md). The code name of the module is `crm`; the screen name is "CRM" (`backend/app/core/permission_registry.py:88`, `backend/app/core/permission_registry.py:89`).

## 0. Sub-documents

| Document | doc_id | Scope |
|---|---|---|
| [organizations-and-customer-master.md](organizations-and-customer-master.md) | ERP-MOD-CRM-002 | Customer organizations, contacts, tax data, duplicate rules, deletion, link to Finance |
| [bulk-import.md](bulk-import.md) | ERP-MOD-CRM-003 | CSV import dialog, template columns, row processing, duplicate handling |
| [crm-masters.md](crm-masters.md) | ERP-MOD-CRM-004 | Payment terms, document categories, legacy product catalogue, link to the Products module |
| [inquiries.md](inquiries.md) | ERP-MOD-CRM-005 | Inquiry screens, fields, statuses, stages, won and lost, numbering, rules |
| [tenders.md](tenders.md) | ERP-MOD-CRM-006 | Tender screens, fields, statuses, stages, deadlines, duplicate rule |
| [pipeline-stages-and-workflow.md](pipeline-stages-and-workflow.md) | ERP-MOD-CRM-007 | Stage and status lists, stage-move guard, stage log, cascades, deletion blocks |
| [requirement-and-rnd-handoff.md](requirement-and-rnd-handoff.md) | ERP-MOD-CRM-008 | Customer Requirement, sending to R&D, re-send, change requirement, R&D questions, take-back |
| [quotations.md](quotations.md) | ERP-MOD-CRM-009 | Quotation form, status flow, approval levels, revisions, generated documents |
| [technical-offers-and-mom.md](technical-offers-and-mom.md) | ERP-MOD-CRM-010 | Technical Offers from BD and R&D, quoting against an offer, Minutes of Meeting export |
| [activities-and-followups.md](activities-and-followups.md) | ERP-MOD-CRM-011 | Follow-ups, photos, MoM items, reminders |
| [document-library.md](document-library.md) | ERP-MOD-CRM-012 | Knowledge Hub folders and documents, record documents |
| [crm-dashboard-and-analytics.md](crm-dashboard-and-analytics.md) | ERP-MOD-CRM-013 | Dashboard, Reports tab, Excel exports of lists, opportunity endpoints |
| [crm-settings-and-access.md](crm-settings-and-access.md) | ERP-MOD-CRM-014 | Permission matrix, features, data scope, settings, notifications, jobs |

Neighbouring modules that the flow crosses: [../finance/README.md](../finance/README.md), [../p2p/README.md](../p2p/README.md), [../store/receipts.md](../store/receipts.md).

## 1. Place in the business flow

The company flow starts with a customer and ends with service and finance. CRM owns the first two steps: the customer master and the business-development pipeline of inquiries and tenders. It hands the technical requirement to R&D and receives the Technical Offer back. It does not create orders, projects or invoices.

| Direction | Module | What crosses the border | Source |
|---|---|---|---|
| Feeds CRM | Products | The Products tab is a CRM tab. Its pages keep the `/dashboard/products` address and have their own navigation component | `frontend/src/components/crm/CrmNav.tsx:20`, `frontend/src/components/crm/CrmNav.tsx:21`, `frontend/src/app/dashboard/products/page.tsx:12`, `frontend/src/app/dashboard/products/page.tsx:60` |
| CRM to R&D | R&D | The requirement of an inquiry or tender is sent to R&D, which accepts it, asks questions, responds and uploads a Technical Offer; the R&D head releases the offer to BD | `backend/app/modules/crm/routes/inquiries.py:479`, `backend/app/modules/crm/routes/inquiries.py:552`, `backend/app/modules/rnd/routes/requirements.py:352`, `backend/app/modules/rnd/routes/requirements.py:367`, `backend/app/modules/rnd/routes/technical_offers.py:261` |
| CRM to Projects | Project Management | A new project may name an inquiry or a tender as its CRM source; the source must exist and not be deleted | `backend/app/modules/projects/routes/project.py:278`, `backend/app/modules/projects/routes/project.py:309`, `backend/app/modules/projects/models/project.py:75`, `backend/app/modules/projects/models/project.py:77` |
| CRM to Projects | Project Management | The customer of a project is a CRM organization | `backend/app/modules/projects/models/project.py:68`, `backend/app/modules/projects/models/project.py:69` |
| CRM to Finance | Finance | A sales invoice is raised to a CRM organization; the invoice is refused when the organization has no valid GSTIN, and the message names CRM > Organizations as the place to fix it | `backend/app/modules/accounts/models/ar_transaction.py:29`, `backend/app/modules/accounts/service.py:981`, `backend/app/modules/accounts/service.py:990`, `backend/app/modules/accounts/service.py:991` |
| CRM to Finance | Finance | The organization table carries `credit_limit` and `credit_days` | `backend/app/modules/crm/models/organization.py:52`, `backend/app/modules/crm/models/organization.py:53` |
| CRM to Sales (historic) | Sales (retired) | The Sales module was retired on 2026-10-30; historic orders still point at an inquiry or a tender and still block its deletion | `backend/app/modules/sales/legacy.py:1`, `backend/app/modules/crm/services/stage_guard.py:53`, `backend/app/modules/crm/services/stage_guard.py:56` |

Downstream of the quotation, the code has no automatic hand-over: no function creates a project, a sales order or an invoice from an accepted quotation, and the only function written to close an inquiry as ordered has no caller (section 3, step 11, and section 8).

## 2. CRM navigation

The navigation is the tab row of `CrmNav`. The list of tabs is the constant `CRM_TABS` (`frontend/src/components/crm/CrmNav.tsx:16`, `frontend/src/components/crm/CrmNav.tsx:28`). A tab shows when the user's tab list for the module contains its `subtabKey`; when the user record carries no tab list, every tab shows (`frontend/src/lib/tabAccess.ts:15`, `frontend/src/lib/tabAccess.ts:16`, `frontend/src/lib/tabAccess.ts:20`). Settings is not a tab: it is a gear next to the bell, labelled "CRM settings" (`frontend/src/components/crm/CrmNav.tsx:79`, `frontend/src/components/crm/CrmNav.tsx:81`, `frontend/src/components/crm/CrmNav.tsx:120`). The tab keys equal the tab keys of the permission matrix: dashboard, organizations, inquiries_tenders, products, sales_library, reports, settings (`backend/app/core/permission_registry.py:90`, `backend/app/core/permission_registry.py:96`).

| Tab (label) | Route | Permission tab key | Source | Covered in |
|---|---|---|---|---|
| Dashboard | `/dashboard/crm` | `dashboard` | `frontend/src/components/crm/CrmNav.tsx:17` | [crm-dashboard-and-analytics.md](crm-dashboard-and-analytics.md) |
| Customer Organizations | `/dashboard/crm/organizations` | `organizations` | `frontend/src/components/crm/CrmNav.tsx:18` | [organizations-and-customer-master.md](organizations-and-customer-master.md), [bulk-import.md](bulk-import.md) |
| Inquiries & Tenders | `/dashboard/crm/inquiries` | `inquiries_tenders` | `frontend/src/components/crm/CrmNav.tsx:19` | [inquiries.md](inquiries.md), [tenders.md](tenders.md), [pipeline-stages-and-workflow.md](pipeline-stages-and-workflow.md) |
| Products | `/dashboard/products` | `products` | `frontend/src/components/crm/CrmNav.tsx:21` | [crm-masters.md](crm-masters.md) (link to the product master) |
| Knowledge Hub | `/dashboard/crm/library` | `sales_library` | `frontend/src/components/crm/CrmNav.tsx:23` | [document-library.md](document-library.md) |
| Reports | `/dashboard/crm/reports` | `reports` | `frontend/src/components/crm/CrmNav.tsx:24` | [crm-dashboard-and-analytics.md](crm-dashboard-and-analytics.md) |
| Settings (gear) | `/dashboard/crm/settings` | `settings` | `frontend/src/components/crm/CrmNav.tsx:27` | [crm-settings-and-access.md](crm-settings-and-access.md), [crm-masters.md](crm-masters.md) |

The landing rule: `/dashboard/crm` shows the dashboard only to a role that may view it; any other role goes to the first CRM tab it may open, and a role with no CRM tab sees an alert (`frontend/src/app/dashboard/crm/page.tsx:28`, `frontend/src/app/dashboard/crm/page.tsx:32`, `frontend/src/app/dashboard/crm/page.tsx:57`, `frontend/src/components/crm/CrmNav.tsx:37`). The Reports and Settings pages gate on their tab key; the other pages gate on the CRM app at page level and the server enforces the tab (`frontend/src/app/dashboard/crm/reports/page.tsx:7`, `frontend/src/app/dashboard/crm/settings/page.tsx:9`, `frontend/src/app/dashboard/crm/inquiries/page.tsx:100`).

### 2.1 Pages outside the tab row

| Route | What it is | Source | Covered in |
|---|---|---|---|
| `/dashboard/crm/organizations/new`, `/dashboard/crm/organizations/[id]`, `/dashboard/crm/organizations/[id]/edit` | Organization form, detail page and edit form. The list also opens a record in place with `?id=` | `frontend/src/app/dashboard/crm/organizations/new/page.tsx:20`, `frontend/src/app/dashboard/crm/organizations/[id]/page.tsx:23`, `frontend/src/app/dashboard/crm/organizations/page.tsx:452` | [organizations-and-customer-master.md](organizations-and-customer-master.md) |
| `/dashboard/crm/inquiries/new` | One form page with an Inquiry / Tender switch; `?type=` and `?org=` preselect | `frontend/src/app/dashboard/crm/inquiries/new/page.tsx:37`, `frontend/src/app/dashboard/crm/inquiries/new/page.tsx:61`, `frontend/src/app/dashboard/crm/inquiries/new/page.tsx:74`, `frontend/src/components/crm/OrganizationDetailPanel.tsx:530` | [inquiries.md](inquiries.md), [tenders.md](tenders.md) |
| `/dashboard/crm/inquiries/[id]` | Inquiry detail; the list also opens an inquiry or tender in place with `?id=` and `?type=` | `frontend/src/app/dashboard/crm/inquiries/[id]/page.tsx:23`, `frontend/src/app/dashboard/crm/inquiries/page.tsx:125`, `frontend/src/app/dashboard/crm/inquiries/page.tsx:534` | [inquiries.md](inquiries.md) |
| `/dashboard/crm/tenders/[id]` | Tender detail | `frontend/src/app/dashboard/crm/tenders/[id]/page.tsx:23` | [tenders.md](tenders.md) |
| `/dashboard/crm/tenders`, `/dashboard/crm/tenders/new` | Old addresses; redirect to the inquiries list with `?type=tender` and to the new-record form with `?type=tender` | `frontend/src/app/dashboard/crm/tenders/page.tsx:12`, `frontend/src/app/dashboard/crm/tenders/new/page.tsx:10` | [tenders.md](tenders.md) |
| `/dashboard/crm/quotations/[id]` | Link target for approval inbox and notifications; opens the quotations tab of the parent inquiry or tender | `frontend/src/app/dashboard/crm/quotations/[id]/page.tsx:3`, `frontend/src/app/dashboard/crm/quotations/[id]/page.tsx:25`, `frontend/src/app/dashboard/crm/quotations/[id]/page.tsx:27` | [quotations.md](quotations.md) |
| `/dashboard/crm/followups` | Cross-record follow-up list in three buckets (Open Follow-ups, Overdue Follow-ups, Today's Follow-ups), opened from the dashboard cards | `frontend/src/app/dashboard/crm/followups/page.tsx:21`, `frontend/src/app/dashboard/crm/followups/page.tsx:24`, `frontend/src/app/dashboard/crm/page.tsx:90`, `frontend/src/app/dashboard/crm/page.tsx:92` | [activities-and-followups.md](activities-and-followups.md) |
| `/dashboard/crm/technical-offer/[id]` | Viewer of the older Technical Offer Request document; deliberately not gated by the CRM app, so R&D recipients can open it | `frontend/src/app/dashboard/crm/technical-offer/[id]/page.tsx:11`, `frontend/src/app/dashboard/crm/technical-offer/[id]/page.tsx:14` | [technical-offers-and-mom.md](technical-offers-and-mom.md) |
| `/dashboard/crm/payment-terms` | Old address; redirects to `/dashboard/crm/settings?section=payment-terms` | `frontend/src/app/dashboard/crm/payment-terms/page.tsx:9` | [crm-masters.md](crm-masters.md) |
| `/dashboard/crm/bulk-import` | Old address; redirects to the Organizations list, where the Import button lives | `frontend/src/app/dashboard/crm/bulk-import/page.tsx:3`, `frontend/src/app/dashboard/crm/bulk-import/page.tsx:10` | [bulk-import.md](bulk-import.md) |

### 2.2 Tabs inside a record

| Record | Tabs | Source | Covered in |
|---|---|---|---|
| Customer organization | Overview, Contacts, Inquiries, Tenders, Audit Trail | `frontend/src/components/crm/OrganizationDetailPanel.tsx:29` | [organizations-and-customer-master.md](organizations-and-customer-master.md) |
| Inquiry | Info, Documents, Technical Offers, Quotations, Follow Ups, Timeline | `frontend/src/components/crm/InquiryDetailPanel.tsx:51` | [inquiries.md](inquiries.md), [quotations.md](quotations.md), [technical-offers-and-mom.md](technical-offers-and-mom.md), [activities-and-followups.md](activities-and-followups.md), [document-library.md](document-library.md) |
| Tender | Info, Documents, Technical Offers, Quotations, Dates, Follow Ups, Timeline | `frontend/src/components/crm/TenderDetailPanel.tsx:46` | [tenders.md](tenders.md) |

A record tab shows when the user holds View on the matching feature and the role-wise visibility does not hide the section (`frontend/src/components/crm/InquiryDetailPanel.tsx:53`, `frontend/src/components/crm/InquiryDetailPanel.tsx:65`). The Import button on the Inquiries & Tenders list is governed by `crm:organizations:import` (`frontend/src/app/dashboard/crm/inquiries/page.tsx:382`).

## 3. The end-to-end flow

| # | Step | What the code does | Owner of the step | Detail |
|---|---|---|---|---|
| 1 | Organization | A customer organization is created by a user with Create on Customer Organizations. The name must be unique among live organizations, the GSTIN, tax or VAT identifier and official email must be unused, and the code is `ORG-<year>-<number>` | `backend/app/modules/crm/routes/organizations.py:267`, `backend/app/modules/crm/routes/organizations.py:272`, `backend/app/modules/crm/routes/organizations.py:274`, `backend/app/modules/crm/routes/organizations.py:282`, `backend/app/modules/crm/routes/organizations.py:284` | [organizations-and-customer-master.md](organizations-and-customer-master.md) |
| 2 | Inquiry or tender | `POST /crm/inquiries` and `POST /crm/tenders` need Create on Inquiries & Tenders and a live organization. The BD owner is always the person who logs the record. An inquiry is numbered `INQ-<yyyymmdd>-<seq>` and a tender `TND-<yyyymmdd>-<seq>`; a log row "Inquiry created" is written and, when a next follow-up date is given, a follow-up is created | `backend/app/modules/crm/routes/inquiries.py:203`, `backend/app/modules/crm/routes/inquiries.py:206`, `backend/app/modules/crm/routes/inquiries.py:233`, `backend/app/modules/crm/routes/inquiries.py:240`, `backend/app/modules/crm/routes/inquiries.py:251` | [inquiries.md](inquiries.md), [tenders.md](tenders.md) |
| 3 | Requirement | The Customer Requirement of an inquiry is its Product and Specification. Sending is refused until both are filled | `backend/app/modules/crm/routes/inquiries.py:479`, `backend/app/modules/crm/routes/inquiries.py:483`, `backend/app/modules/crm/routes/inquiries.py:487` | [requirement-and-rnd-handoff.md](requirement-and-rnd-handoff.md) |
| 4 | Hand-off to R&D | `POST /crm/inquiries/{id}/technical-offer-request` (and the tender equivalent) needs Create on the feature "Send Technical Requirement (TOR) to R&D". The request needs a Response Due Date that is not in the past and an R&D head or an admin to receive it. The send is recorded, opens an R&D request and an R&D revision, and emails R&D; when the email fails everything is rolled back | `backend/app/modules/crm/routes/inquiries.py:552`, `backend/app/modules/crm/routes/inquiries.py:556`, `backend/app/modules/crm/routes/tenders.py:419`, `backend/app/modules/crm/routes/tenders.py:424`, `backend/app/modules/crm/services/requirement_movement.py:307` | [requirement-and-rnd-handoff.md](requirement-and-rnd-handoff.md) |
| 5 | Changing a sent requirement | A requirement that R&D already has is changed through `POST /crm/inquiries/{id}/change-requirement` in the mode revision (a new send with a reason) or correction (same revision); the route also needs Edit on the tab | `backend/app/modules/crm/routes/inquiries.py:568`, `backend/app/modules/crm/routes/inquiries.py:574`, `backend/app/modules/crm/routes/inquiries.py:600`, `backend/app/modules/crm/routes/inquiries.py:607` | [requirement-and-rnd-handoff.md](requirement-and-rnd-handoff.md) |
| 6 | R&D side | R&D accepts the latest revision; the R&D head releases an uploaded Technical Offer, and the uploader cannot release their own upload. CRM is told through the role event `tor_responded` and a direct notice to the record creator | `backend/app/modules/rnd/routes/requirements.py:352`, `backend/app/modules/rnd/routes/technical_offers.py:261`, `backend/app/modules/rnd/routes/technical_offers.py:273`, `backend/app/core/events/crm.py:13`, `backend/app/modules/rnd/routes/technical_offers.py:297` | [requirement-and-rnd-handoff.md](requirement-and-rnd-handoff.md), [technical-offers-and-mom.md](technical-offers-and-mom.md) |
| 6a | Files between BD and R&D | After the record was sent, BD shares any inquiry or tender file with R&D with one click ("Share with R&D" on the Documents tab, `POST /crm/documents/{id}/share-with-rnd`), and R&D shares requirement files back ("Share with BD" on the R&D requirement Documents tab); shared R&D files list under Internal Documents. Each share notifies the other side directly | `backend/app/modules/crm/routes/documents.py:357`, `backend/app/modules/rnd/routes/requirement_work.py:506`, `backend/app/modules/rnd/routes/requirement_work.py:520`, `frontend/src/components/crm/CrmDocumentFolder.tsx:191` | [inquiries.md](inquiries.md) section 8a |
| 7 | Quotation | `POST .../quotations` needs Create on the feature Quotations and the user's Edit scope over the record. A quotation starts as a draft with the customer response "— Awaiting —". The number is `QT-<part after INQ->-<nn>` for an inquiry and `QT-TND-<part after TND->-<nn>` for a tender; a revision appends `-r<n>`. Linking a released Technical Offer is optional; no code requires one | `backend/app/modules/crm/routes/workflow.py:547`, `backend/app/modules/crm/routes/workflow.py:502`, `backend/app/modules/crm/routes/workflow.py:505`, `backend/app/modules/crm/routes/workflow.py:507`, `backend/app/modules/crm/routes/workflow.py:509` | [quotations.md](quotations.md), [technical-offers-and-mom.md](technical-offers-and-mom.md) |
| 8 | Approval | Submit is refused for a quotation with no line item, a value of 0, no Quote Date or a past Valid Until. The approval level is decided from the quotation value and discount against the CRM settings: no approval, BD Head, Senior manager or Director (the labels of `RANK_LABEL`, `backend/app/modules/crm/services/quotation_status.py:53`). The decision runs in the approval engine, with the type `crm.quotation`; the maker never approves. With the workflow switched off, the quotation is approved on submit | `backend/app/modules/crm/services/quotation_status.py:286`, `backend/app/modules/crm/services/quotation_status.py:289`, `backend/app/modules/crm/services/quotation_status.py:127`, `backend/app/modules/crm/services/quotation_status.py:131`, `backend/app/modules/crm/services/quotation_status.py:260` | [quotations.md](quotations.md) |
| 9 | Send, accept, lose | Send needs the status Approved and refuses a Valid Until before the send date. Accept needs Sent and allows one accepted quotation per record. Lost needs Approved or Sent and a written reason. A recorded outcome cannot be undone; the reopen route always answers 422 | `backend/app/modules/crm/services/quotation_status.py:362`, `backend/app/modules/crm/services/quotation_status.py:379`, `backend/app/modules/crm/services/quotation_status.py:393`, `backend/app/modules/crm/services/quotation_status.py:398`, `backend/app/modules/crm/services/quotation_status.py:403` | [quotations.md](quotations.md) |
| 10 | Won or lost | The inquiry is closed by a person: status "Closed - Ordered" (stage "Order Received") for won, status "Closed - Not Ordered" (stage "Closed – Not Ordered") for lost. A lost inquiry needs a lost reason code; the reason "competitor" needs the competitor's name and "other" needs remarks. Accepting a quotation does not change the inquiry | `backend/app/modules/crm/models/inquiry.py:15`, `backend/app/modules/crm/models/inquiry.py:16`, `backend/app/modules/crm/routes/inquiries.py:74`, `backend/app/modules/crm/services/opportunity.py:82`, `backend/app/modules/crm/services/opportunity.py:93` | [inquiries.md](inquiries.md), [pipeline-stages-and-workflow.md](pipeline-stages-and-workflow.md) |
| 11 | Hand-over to projects and Finance | The code has two links and no automation. A project is created in Project Management and may name the inquiry or tender as its CRM source; from then on the CRM record cannot be deleted. Finance invoices the organization. The function `mark_won`, written to close the source record when a sales order was confirmed, has no caller in the application | `backend/app/modules/projects/routes/project.py:309`, `backend/app/modules/projects/routes/project.py:323`, `backend/app/modules/crm/services/stage_guard.py:27`, `backend/app/modules/crm/services/stage_guard.py:76`, `backend/app/modules/accounts/service.py:981` | [pipeline-stages-and-workflow.md](pipeline-stages-and-workflow.md), [inquiries.md](inquiries.md), [../finance/README.md](../finance/README.md) |

Alongside the flow, follow-ups, Minutes of Meeting, record documents and the Knowledge Hub are covered in [activities-and-followups.md](activities-and-followups.md), [technical-offers-and-mom.md](technical-offers-and-mom.md) and [document-library.md](document-library.md).

## 4. Module-wide rules

### 4.1 Tab permissions

CRM has seven permission tabs. Organizations take create, edit, delete, export and import; Inquiries & Tenders take the workflow actions view, create, edit, delete, approve, reject, export and print; Reports take view and export; Dashboard takes view only (`backend/app/core/permission_registry.py:35`, `backend/app/core/permission_registry.py:37`, `backend/app/core/permission_registry.py:90`, `backend/app/core/permission_registry.py:91`, `backend/app/core/permission_registry.py:92`, `backend/app/core/permission_registry.py:95`). Finer rights are features, for example `crm:inquiries_tenders.quotations:create`, `send_tor`, `stage`, `prices` and the Knowledge Hub `confidential` section (`backend/app/core/features/crm.py:32`, `backend/app/core/features/crm.py:55`, `backend/app/core/features/crm.py:58`, `backend/app/core/features/crm.py:71`, `backend/app/core/features/crm.py:90`). The full matrix is in [crm-settings-and-access.md](crm-settings-and-access.md) and the generated [permissions](../../03-reference/permissions.md).

### 4.2 Data scope

The data scope of a role decides which records a user sees. The levels are Own records, Own + assigned, Department, Plant / branch, Multiple plants and Entire organization (`backend/app/core/data_scope.py:36`, `backend/app/core/data_scope.py:37`). A role that stores no level gets the setting `DEFAULT_DATA_SCOPE`, and the code falls back to "assigned" when the value is not a level (`backend/app/core/data_scope.py:91`, `backend/app/core/data_scope.py:95`).

| CRM record | Owner column | "Assigned" rule | Source |
|---|---|---|---|
| Customer organization | `created_by_id` | Organizations on which the user has an inquiry as BD owner or sales engineer, or created it, or a tender as BD owner or creator. Registered as shared master data | `backend/app/modules/crm/access.py:77`, `backend/app/modules/crm/access.py:88`, `backend/app/modules/crm/access.py:90` |
| Inquiry | `created_by_id` | BD owner, sales engineer or follow-up assignee, matched by user id; the name only for rows whose id is empty | `backend/app/modules/crm/access.py:70`, `backend/app/modules/crm/access.py:92` |
| Tender | `created_by_id` | BD owner, matched the same way | `backend/app/modules/crm/access.py:99` |
| Follow-up | `created_by_id` | The assignee; a follow-up is also open to whoever may open its parent record | `backend/app/modules/crm/access.py:101`, `backend/app/modules/crm/access.py:138`, `backend/app/modules/crm/access.py:149` |

Children such as quotations, contacts, line items, documents, stage logs and R&D requests are not registered; their routes check the parent record (`backend/app/modules/crm/access.py:61`). Because the organization registration is shared, the view filter returns no restriction for it, so every user who can open CRM sees every organization, and the dashboard organization count, which uses the same filter, is not narrowed by scope either (`backend/app/core/data_scope.py:212`, `backend/app/core/data_scope.py:213`, `backend/app/modules/crm/routes/dashboard.py:25`). 

Changing a record is a second scope, the Edit scope of the role, stored under `crm:edit`. A role with no Edit scope gets "assigned", and it is never wider than the View scope; an admin has the whole organization (`backend/app/core/data_scope.py:113`, `backend/app/core/data_scope.py:120`, `backend/app/core/data_scope.py:121`, `backend/app/core/data_scope.py:274`). Without the Prices & margins feature, money fields in inquiry and tender responses are blanked (`backend/app/modules/crm/routes/inquiries.py:58`, `backend/app/modules/crm/access.py:241`).

### 4.3 Delete rules

The company-wide rule is in `ensure_can_delete`: the user needs Delete on the tab and may delete only a record they created; an admin may delete any (`backend/app/core/permissions.py:139`, `backend/app/core/permissions.py:140`, `backend/app/core/permissions.py:142`, `backend/app/core/permissions.py:146`). The message is "You can only delete a/an <record> you created yourself — this one was created by someone else. Ask its creator or an admin to delete it." (`backend/app/core/permissions.py:149`, `backend/app/core/permissions.py:150`).

| Record | Extra block | Source |
|---|---|---|
| Inquiry, tender | Refused with 409 while a historic sales order, a project, an R&D technical offer request, R&D requirement tasks or an R&D project still refers to it. The message begins "This inquiry can't be deleted: it is linked to" | `backend/app/modules/crm/routes/inquiries.py:431`, `backend/app/modules/crm/routes/inquiries.py:432`, `backend/app/modules/crm/routes/tenders.py:371`, `backend/app/modules/crm/routes/tenders.py:372`, `backend/app/modules/crm/services/stage_guard.py:76`, `backend/app/modules/crm/services/stage_guard.py:82`, `backend/app/modules/crm/services/stage_guard.py:83` |
| Organization | Refused with 409 while it has a live inquiry or tender, and while it is the customer on a live historic sales order | `backend/app/modules/crm/routes/organizations.py:452`, `backend/app/modules/crm/routes/organizations.py:459`, `backend/app/modules/crm/routes/organizations.py:465`, `backend/app/modules/crm/routes/organizations.py:470`, `backend/app/modules/crm/routes/organizations.py:472` |
| Follow-up | On an inquiry or tender: Delete on the Follow-ups feature and the creator rule; on an organization: the company rule | `backend/app/modules/crm/routes/activities.py:353`, `backend/app/modules/crm/routes/activities.py:364`, `backend/app/modules/crm/routes/activities.py:365`, `backend/app/modules/crm/routes/activities.py:367` |

### 4.4 Soft delete

CRM records are not removed from the database. The mixin adds `is_deleted` and `deleted_at`, and a delete route sets them (`backend/app/db/mixins.py:11`, `backend/app/db/mixins.py:12`, `backend/app/db/mixins.py:13`, `backend/app/modules/crm/models/inquiry.py:21`). Deleting an inquiry or tender also soft-deletes its own follow-ups and documents and leaves the organization alone; deleting an organization marks the organization and runs the organization cascade (`backend/app/modules/crm/services/cascade.py:26`, `backend/app/modules/crm/services/cascade.py:43`, `backend/app/modules/crm/routes/inquiries.py:437`, `backend/app/modules/crm/routes/inquiries.py:439`, `backend/app/modules/crm/routes/organizations.py:478`, `backend/app/modules/crm/routes/organizations.py:480`). No CRM route that restores a deleted record was found in the routes folder (see section 6).

### 4.5 Stage guard

Stages may move back (owner decision 2026-10-31), but a backward move needs a written reason. `check_stage_move` returns true for a permitted backward move and answers 422 "Moving this <inquiry or tender> back from '<old>' to '<new>' needs a reason — enter why the stage is being reversed." when the reason is blank (`backend/app/modules/crm/services/stage_guard.py:3`, `backend/app/modules/crm/services/stage_guard.py:87`, `backend/app/modules/crm/services/stage_guard.py:98`, `backend/app/modules/crm/services/stage_guard.py:100`). A stage change needs the feature "Move pipeline stage" with Edit (`backend/app/modules/crm/routes/inquiries.py:348`, `backend/app/modules/crm/routes/inquiries.py:699`, `backend/app/modules/crm/routes/tenders.py:565`). A backward move or a backward status change while R&D still holds the requirement takes it back from R&D, and is refused once R&D has started (`backend/app/modules/crm/services/requirement_movement.py:115`, `backend/app/modules/crm/services/requirement_movement.py:117`, `backend/app/modules/crm/routes/inquiries.py:370`, `backend/app/modules/crm/routes/inquiries.py:374`). The functions that once froze a record that had a sales order are no-ops since the Sales retirement (`backend/app/modules/crm/services/stage_guard.py:14`, `backend/app/modules/crm/services/stage_guard.py:21`). The inquiry stage follows the status through the map `STATUS_STAGE` (`backend/app/modules/crm/routes/inquiries.py:74`, `backend/app/modules/crm/routes/inquiries.py:362`). The lists are in [pipeline-stages-and-workflow.md](pipeline-stages-and-workflow.md).

### 4.6 History and audit

Three stores keep history of a record. The stage log `crm_stage_logs` receives a row for creation, a stage change, a move back and a take-back (`backend/app/modules/crm/routes/inquiries.py:154`, `backend/app/modules/crm/routes/inquiries.py:251`, `backend/app/modules/crm/routes/inquiries.py:400`, `backend/app/modules/crm/routes/inquiries.py:402`). The audit log receives a row for created, deleted and, per save, one spec revision that holds the old and new values (`backend/app/modules/crm/routes/inquiries.py:131`, `backend/app/modules/crm/routes/inquiries.py:258`, `backend/app/modules/crm/routes/inquiries.py:440`, `backend/app/modules/crm/routes/inquiries.py:135`, `backend/app/modules/crm/routes/inquiries.py:397`). Audit endpoints exist for organizations, inquiries and tenders (`backend/app/modules/crm/routes/organizations.py:497`, `backend/app/modules/crm/routes/inquiries.py:454`, `backend/app/modules/crm/routes/tenders.py:394`).

### 4.7 Notifications: create, update and delete are suppressed

Record create, update and delete notices are not delivered at all, neither in the bell nor in Teams. `_SUPPRESSED_SUFFIXES` holds `_created`, `_updated` and `_deleted`, and every delivery function returns at once for a type that ends with one of them (`backend/app/utils/notifications.py:85`, `backend/app/utils/notifications.py:88`, `backend/app/utils/notifications.py:91`, `backend/app/utils/notifications.py:92`, `backend/app/utils/notifications.py:182`, `backend/app/utils/notifications.py:207`). The CRM helper `broadcast_except` imports the same test (`backend/app/modules/crm/services/notify.py:7`, `backend/app/modules/crm/services/notify.py:17`). Effect on CRM:

| Notice in code | Type | Delivered | Source |
|---|---|---|---|
| "New Inquiry Raised" and "Inquiry Created" | `inquiry_created` | No | `backend/app/modules/crm/routes/inquiries.py:271`, `backend/app/modules/crm/routes/inquiries.py:275` |
| "Inquiry Deleted" | `inquiry_deleted` | No | `backend/app/modules/crm/routes/inquiries.py:443`, `backend/app/modules/crm/routes/inquiries.py:449` |
| "Inquiry Stage Updated" and "Tender Stage Updated" | `inquiry_stage_updated`, `tender_stage_updated` | No, because the type ends with `_updated` | `backend/app/modules/crm/routes/inquiries.py:404`, `backend/app/modules/crm/routes/inquiries.py:407`, `backend/app/modules/crm/routes/tenders.py:347`, `backend/app/modules/crm/routes/tenders.py:353` |
| Role event "New inquiry received" (`inquiry_received`), the settings rule `inquiry_create`, quotation events, R&D events | Role events and rules | Yes; they do not use these types | `backend/app/modules/crm/routes/inquiries.py:260`, `backend/app/modules/crm/routes/inquiries.py:277`, `backend/app/core/events/crm.py:13`, `backend/app/modules/crm/settings.py:14` |

Role subscriptions are configured in Organization > Roles > Notifications; the catalogue is in [crm-settings-and-access.md](crm-settings-and-access.md) and the generated [notification events](../../03-reference/notification-events.md).

### 4.8 Approval

CRM registers one approval type, `crm.quotation`, with entity `crm_quotation`, linked to the Quotations feature and the page `/dashboard/crm/quotations/{id}`. It does not allow self approval, and it requires the permission (`backend/app/modules/crm/services/quotation_status.py:49`, `backend/app/modules/crm/services/quotation_status.py:260`, `backend/app/modules/crm/services/quotation_status.py:267`). The limits are the seven CRM settings: `quotation_head_id`, `quotation_auto_approve_value` (default 0), `quotation_director_value` (5,000,000), `quotation_partner_value` (20,000,000), `quotation_director_discount_percent` (10), `quotation_partner_discount_percent` (20) and `quotation_default_validity_days` (30). The settings keep the names `director` and `partner`, but their screen labels are "Senior manager approval above" and "Director approval above" (and the same for the discount percentages), matching `RANK_LABEL` (`backend/app/modules/crm/settings.py:32`, `backend/app/modules/crm/settings.py:34`, `backend/app/modules/crm/settings.py:36`, `backend/app/modules/crm/settings.py:38`). The code defaults are those values; the live values are not stated here (`backend/app/modules/crm/settings.py:27`, `backend/app/modules/crm/settings.py:30`, `backend/app/modules/crm/settings.py:32`, `backend/app/modules/crm/settings.py:34`, `backend/app/modules/crm/settings.py:36`, `backend/app/modules/crm/settings.py:38`, `backend/app/modules/crm/settings.py:40`). The other CRM settings are three notification rules: `organization_create`, `inquiry_create` and `tender_create` (`backend/app/modules/crm/settings.py:14`, `backend/app/modules/crm/settings.py:17`). Stages, statuses and priorities are coded lists, not settings (`backend/app/modules/crm/routes/inquiries.py:63`, `backend/app/modules/crm/routes/tenders.py:54`, `backend/app/modules/crm/models/inquiry.py:15`, `backend/app/modules/crm/models/tender.py:15`).

### 4.9 Scheduled work

One scheduler job belongs to CRM: `activity_followup_reminders`, at 08:00 in the scheduler's time zone Asia/Kolkata (`backend/app/main.py:927`, `backend/app/main.py:955`, `backend/app/main.py:957`, `backend/app/main.py:958`). Inside that single run the code sends the direct follow-up reminders (one day before, on the day, and every day overdue for an open follow-up), the role event `followup_overdue` for follow-ups that became overdue yesterday, the tender deadline reminders at 7, 3 and 1 day(s) before the last date, and the reminder for a quotation whose validity ends in 3 days (`backend/app/tasks/followup_reminders.py:1`, `backend/app/tasks/followup_reminders.py:116`, `backend/app/tasks/followup_reminders.py:126`, `backend/app/tasks/followup_reminders.py:142`, `backend/app/tasks/followup_reminders.py:146`, `backend/app/modules/crm/services/quotation_status.py:463`). The tender deadline job is therefore not a separate scheduler job. ## 5. Generated references

## 5. Generated references

The reference files below are generated and never edited by hand. The CRM routers are mounted under `/api/v1` (`backend/app/main.py:791`, `backend/app/main.py:808`).

| Reference | File | Exists |
|---|---|---|
| CRM API routes | [../../03-reference/api/crm.md](../../03-reference/api/crm.md) | Yes |
| CRM tables | [../../03-reference/database/crm.md](../../03-reference/database/crm.md) | Yes |
| Products API (CRM Products tab) | [../../03-reference/api/products.md](../../03-reference/api/products.md) | Yes |
| R&D API (requirements, technical offers) | [../../03-reference/api/rnd.md](../../03-reference/api/rnd.md) | Yes |
| Permissions | [../../03-reference/permissions.md](../../03-reference/permissions.md) | Yes |
| Approval types | [../../03-reference/approval-types.md](../../03-reference/approval-types.md) | Yes |
| Notification events | [../../03-reference/notification-events.md](../../03-reference/notification-events.md) | Yes |
| Scheduled jobs | [../../03-reference/scheduled-jobs.md](../../03-reference/scheduled-jobs.md) | Yes |

## 6. Consolidated open questions for the owner

Collected from each sub-document's own Open questions section on 2026-11-28. Most items ask for the live state of roles, settings or data, which the code cannot show.

**Live state of roles, settings and jobs**

- **Roles and scope** (organizations-and-customer-master.md, bulk-import.md, inquiries.md, tenders.md, pipeline-stages-and-workflow.md, crm-dashboard-and-analytics.md, crm-settings-and-access.md). Which roles hold the Organizations tab, Contacts, `crm:organizations:import`, `crm:inquiries_tenders.stage:edit`, the CRM Edit scope, Prices & margins, `crm:reports.management:view` and `crm:settings:edit`; and what is the production value of the default data scope?
- **R&D side** (requirement-and-rnd-handoff.md, technical-offers-and-mom.md). Who is the live R&D head, is `RND_EMAIL` set (a send fails without a head or admin recipient and without it), who holds the Technical Offer team Create tick, and are any `crm_tor_inquiry` or `crm_tor_tender` Word drafts still open?
- **Quotations** (quotations.md). What are the live values of the seven quotation settings, is the `crm.quotation` workflow active and with which stage approvers, and is the Aptos font pair in the deployed templates folder? Is `quotation_head_id` set, or is the Sales / BD department head used (crm-settings-and-access.md)?
- **Jobs and rules** (activities-and-followups.md, tenders.md, crm-settings-and-access.md). Does the 08:00 job run in production, which roles subscribe to the role events such as `crm.followup_overdue`, and which of the three setting rules are switched on?
- **Library and server** (document-library.md, crm-dashboard-and-analytics.md, crm-masters.md). Are the seven seeded root folders present, is the SharePoint site configured (otherwise every upload and download answers 503), which time zone does the production server run in, and what is in the live payment-term and document-category lists?

**Behaviour the owner should decide**

- **Closing as ordered.** Who closes an inquiry or tender as ordered now that Sales is retired and `mark_won` has no caller (inquiries.md, pipeline-stages-and-workflow.md)?
- **Tender stages.** Should the stage bar show all twelve server stages or the server list be cut to seven; should a tender closed as not ordered capture a reason; should tender wins feed a report; should "LOA / Order Received" stop the deadline reminders (tenders.md, pipeline-stages-and-workflow.md)?
- **Inquiry stages and fields.** Should `Negotiation` stay a stage; should Sales Engineer, Expected Value, Probability and Expected Order Date return to the form; should `Order Received` count as closed in the list chips; should a status move back ask for a reason; should the stage notice be limited to users who can open the record (inquiries.md, pipeline-stages-and-workflow.md)?
- **Requirement hand-off.** Is the Discussion thread coming back; should `returned` be removed or restored; should a tender get the same guards as an inquiry; should the send wording stop speaking of a "document"; should the take-back clear `technical_offer_sent_at` (requirement-and-rnd-handoff.md)?
- **Quotations.** Should expiry run by a scheduled job; should "Net value" be hidden from recipients without quotation prices; should Terms & Conditions be required by the API; should the always-refusing reopen route be removed (quotations.md)?
- **Technical Offers and MoM.** Is the viewer page `/dashboard/crm/technical-offer/[id]` still linked anywhere; should an empty `activity_ids` list export no follow-ups; should the MoM format number and revision come from settings (technical-offers-and-mom.md)?
- **Organizations and masters.** The GSTIN message promises a restore from the recycle bin and no restore route was found; where does Finance set `credit_limit`, `credit_days` and the receivables ledger; is the missing tab permission on `GET /crm/organizations` intended; should the empty folder `companies` and the legacy `/crm/products` and `/crm/product-categories` routes go; are the address screens and the "Product Mapping" screen planned; should payment term edit follow the "creator or admin" rule (organizations-and-customer-master.md, crm-masters.md)?
- **Import, follow-ups, library.** Should rows with organization or contact data only create an inquiry; should Import also require Inquiries & Tenders Create; should a blank priority leave a stored inquiry unchanged; which screen restores a deleted follow-up or document; should organization follow-ups get a screen again (bulk-import.md, activities-and-followups.md, document-library.md)?
- **Dashboard and settings.** Should the opportunity win-loss and forecast views get a screen; is the settings tour statement that everyone with CRM can read Settings intended; should the role events `rnd_accepted` and `rnd_returned` be removed or wired (crm-dashboard-and-analytics.md, crm-settings-and-access.md)?

## 7. Reading paths by role

| Role | Read in this order |
|---|---|
| BD executive | Section 2 and 3 of this page, then [organizations-and-customer-master.md](organizations-and-customer-master.md), [inquiries.md](inquiries.md) or [tenders.md](tenders.md), [requirement-and-rnd-handoff.md](requirement-and-rnd-handoff.md), [quotations.md](quotations.md), [activities-and-followups.md](activities-and-followups.md), [bulk-import.md](bulk-import.md) and [document-library.md](document-library.md) |
| BD head | Section 3 and 4.2 of this page, [crm-dashboard-and-analytics.md](crm-dashboard-and-analytics.md), [pipeline-stages-and-workflow.md](pipeline-stages-and-workflow.md), [quotations.md](quotations.md) (approval levels), [inquiries.md](inquiries.md), [crm-settings-and-access.md](crm-settings-and-access.md) |
| R&D head | Section 3 steps 3 to 6, [requirement-and-rnd-handoff.md](requirement-and-rnd-handoff.md), [technical-offers-and-mom.md](technical-offers-and-mom.md), then the R&D documents of the repository |
| Approver (BD Head, Senior manager, Director) | Section 4.8 of this page, [quotations.md](quotations.md) (approval, decisions, events), [crm-settings-and-access.md](crm-settings-and-access.md) (approval type and settings) |
| Administrator | [crm-settings-and-access.md](crm-settings-and-access.md), [crm-masters.md](crm-masters.md), section 4.2 and 4.7 of this page, [document-library.md](document-library.md) (confidential folders) and section 6 |
| Developer | Section 4 of this page, [pipeline-stages-and-workflow.md](pipeline-stages-and-workflow.md), [crm-settings-and-access.md](crm-settings-and-access.md), then the document of the area to change and the generated [CRM API](../../03-reference/api/crm.md) and [CRM tables](../../03-reference/database/crm.md) |

## 8. Code observations

Facts about the code found while writing this page; none is a decision.

1. **No automatic close on acceptance.** `accept()` sets the quotation status and nothing on the inquiry or tender; only a person changes the inquiry status (`backend/app/modules/crm/services/quotation_status.py:379`, `backend/app/modules/crm/services/quotation_status.py:390`, `backend/app/modules/crm/routes/inquiries.py:300`).
2. **`mark_won` is dead code.** The module docstring says Sales calls it on order confirmation; a search of the application code finds no caller, and the docstring of `opportunity.py` still says "set by Sales on SO confirmation" (`backend/app/modules/crm/services/won.py:3`, `backend/app/modules/crm/services/won.py:33`, `backend/app/modules/crm/services/opportunity.py:11`, `backend/app/modules/crm/services/opportunity.py:12`).
3. **Stage notices are never delivered.** The types `inquiry_stage_updated` and `tender_stage_updated` end with `_updated`, so the delivery functions drop them (section 4.7). The pipeline sibling document describes the notice as reaching all CRM users; the code does not deliver it (`backend/app/utils/notifications.py:88`, `backend/app/utils/notifications.py:182`, `backend/app/modules/crm/routes/inquiries.py:407`).
4. **Expiry has no daily caller.** `expire_due` is called only when a user lists the quotations of a record, although the listing comment speaks of "the daily job" and the setting help says an unanswered quotation "expires automatically" (`backend/app/modules/crm/routes/workflow.py:419`, `backend/app/modules/crm/services/quotation_status.py:447`, `backend/app/modules/crm/settings.py:41`). The daily job only reminds, three days before the end (`backend/app/modules/crm/services/quotation_status.py:463`, `backend/app/modules/crm/services/quotation_status.py:466`).
5. **Organization scope.** A role's View scope does not narrow organizations, because the registration is shared; only the Edit scope applies (section 4.2), although the list route comment speaks of the data scope (`backend/app/modules/crm/routes/organizations.py:109`, `backend/app/core/data_scope.py:212`).
