---
doc_id: ERP-CHG-001
title: Change log (weekly)
category: Change log
status: Draft
version: 2.0
owner: Vineet Sharma (Project Lead)
audience: Project lead, administrators, auditors, documentation owners
last_verified: 2026-11-26
review_cycle: Weekly
---

# Change log (weekly)

## 1. Purpose and how to read it
This is the history of what changed in Premnathrail Portal, one section per Friday, newest first. Each section covers the seven days ending on that Friday and has the sub-sections **Added**, **Changed**, **Fixed**, **Security** and **Database migrations**; each line starts with the module in bold. Empty sub-sections are left out. Business-level wording only: no secrets, no addresses.

Sources: the weekly Git draft ([2026-11-25](../releases/weekly/2026-11-25.md)), the version notes [v0.1 to v0.7](../releases/v0.7.md), the in-app What's New feed (`frontend/src/lib/changelog.ts`), the previous version of this file, and owner decisions recorded in the project memory (marked "by owner decision" with the date). A decision date is not a release date.

Rules: history is Git, so entries are not rewritten; a mistake is corrected with a visible note. Each Friday the drafted entry from `docs/releases/weekly/` is reviewed, shortened and added at the top (see [Weekly documentation update](weekly-documentation-update.md)). Versions of the web app are not numbered; the version notes v0.1 to v0.7 cover August 2026 only. The Teams package has its own version (1.7.0 on 2026-11-25).

**Backfill status.** Weeks up to 2026-09-04 are filled from the version notes and the old file. Weeks from 2026-09-11 to 2026-11-13 hold only the items that could be verified from files in the repository; every such week carries a **To be filled from Git** note, to be completed from `git log` by the person who has Git access (period start is the previous Saturday).

---

## Week ending 2026-11-27 (in progress; draft from Git, commits of 2026-11-23)
### Changed
- **Projects:** lifecycle stage "Closed / Delivered" is split into Delivered, Closed and Cancelled. Cancelled needs a reason and is for management only. The machine statuses "Manufacturing Under Progress" and "Work in Progress" are removed; the stage now says where the machine is.
- **Projects:** the All Projects table shows the 12 old Service machine columns again (Serial No., Machine Type, Application Type, Year of Mfg., Dispatch / Commissioning Date, Status, SRs, Warranty) plus Stage, in a scroll box. Add New Project takes a typed PEW serial only (no automatic number).
- **Service:** the machine page no longer says service requests open only from Dispatched. Note: the server rule that refuses requests on machines earlier than Dispatched was still in the code on 2026-11-25 (known issue KI-017).
- **Store:** New Stock Adjustment item rows get Type and Category filters and a read-only Technical Details box in the same row; header labels no longer stack.
### Database migrations
- `d4e8b2f6a1c9_lifecycle_delivered_closed_cancelled` (lifecycle stage split).
### Decisions recorded this week
- **CRM:** railway zone units, region merge and cleanup were built and then reverted on the owner's order (2026-11-23); not to be rebuilt unasked.
- **Security:** an independent security review was done on 2026-11-25 (score 50 of 100); summary in [Security review 2026-11](../04-security/security-review-2026-11.md).
**To be filled from Git:** commits of 2026-11-24 to 2026-11-27 (this draft stops at 2026-11-25).

## Week ending 2026-11-20
### Added
- **Notifications:** Windows popups for new bell notifications (the Windows app shows them as "Premnathrail Portal"); clicking a popup opens the record.
- **R&D:** requirement Documents get View and Download; Open, Given by me and Completed tabs on R&D Tasks and Projects (the Git draft text is cut off; verify the exact list).
- **R&D tasks:** attach files already in the portal to a sub-task or a task update (main task files, requirement and project documents), copied on the server with no re-upload; share files on sub-tasks and own tasks; task files open in the in-portal viewer with Download under their real name.
### Changed
- **R&D:** Experiments & Tests and Prototypes are removed (prototype BOM and "Release to Production"); Prototype / Research projects stay; R&D documents belong to a project only; a project can be deleted as soon as its attachments are removed; the old "BOM costs" switch is now R&D > Prototype / Research > Budget & costs in Organization > Role & Permissions (What's New entry of 2026-11-17). Shared main-task files are linked, not copied (one row per file); Timeline redesigned.
- **Organization:** plants for "Multiple plants" are ticked in the user's Data Access tab; the Assignments tab and the "Approves in" section of User Details are removed.
- **Popups:** the backdrop never scrolls, so there is no second scroll bar and the title and close button stay in view; only the popup body scrolls.
- **Tables (app-wide):** rows open their record and cells that name another record are links (Store, Procurement, Products, Quality, Finance, Service, Project Management, CRM, R&D, Organization).
- **Navigation:** tab rows show ‹ › while more tabs are hidden and centre the open tab.
- **Procurement:** RFQ quotes and awards are read-only once the requisition is closed.
### Fixed
- **Organization:** Security & Sessions saves again; System Monitor table header corrected.
- **R&D:** cancelled tasks can be deleted; sub-task Edit keeps the assignee.
### Security
- No separate security change recorded. The Git draft flagged the Organization commit only because of a keyword match (it changes who is shown where and fixes the Security & Sessions save).
### Decisions recorded this week
- **Procurement:** buyer per requisition line only by Item Master category, item-type and default buyer removed (by owner decision 2026-11-14; later the category routing was switched off, see Procurement overview).
- **Store:** vendor GSTIN unique rule live as a model guard, same PAN allowed (2026-11-14); full item import pending (2026-11-14).
- **Platform:** permission audit, the matrix tick alone decides authority (2026-11-14).
**To be filled from Git:** commits of 2026-11-14 to 2026-11-19 (the draft starts at 2026-11-20).

## Week ending 2026-11-13
**To be filled from Git:** all commits of 2026-11-07 to 2026-11-13.
### Decisions recorded this week (by owner decision)
- **Popups:** a popup closes only through Cancel or X, not by clicking outside (2026-11-12).
- **Mobile:** only friendly errors, no exception names, codes or raw JSON (2026-11-12).
- **Uploads:** every file format is accepted; safety is applied on download (2026-11-12, stated in the upload code).
- **Platform:** one portal admin, set by the server setting `PORTAL_ADMIN_EMAIL` (2026-11-12, stated in the configuration code).
- **Approvals:** approval workflows start switched off (2026-11-07, from the security review).

## Week ending 2026-11-06
**To be filled from Git:** all commits of 2026-10-31 to 2026-11-06.
### Added
- **Organization:** admins choose, role by role, which form sections, dropdown values and list columns people see (Role & Permissions, "Visibility" chip on a tab). First use: Procurement > Purchase Requisitions (What's New entry of 2026-11-02).
### Decisions recorded this week (by owner decision)
- **Notifications:** channels per role (Role > Notifications); approvals, reminders and assignments go to bell and Teams, results to the bell (2026-11-03).
- **Permissions:** "change only own" is set per module in Role & Permissions as Edit and Delete scope (2026-11-03).
- **R&D:** a third task type "Project" on PM projects (2026-11-03).
- **Store:** GRN quality-check flag; unflagged items post straight to Free stock (2026-11-03); a Before-PO receipt posts stock at once (2026-11-06).
- **Approvals:** an admin never approves by being admin; Reassign approver only (2026-11-04).
- **Modules:** live-module list fixed (2026-11-05); Quality live for incoming inspection only (2026-11-06).
- **Lists:** filters sit behind one funnel button app-wide (2026-11-06); count chips filter their list on click (2026-10-31).
- **CRM:** inquiry and tender stage may move back (stage back needs a reason) and a closed inquiry can be reopened (2026-10-31).
- **Procurement:** PR line is the unit of work; RFQ per requisition and buyer; PO per vendor (2026-10-31).

## Week ending 2026-10-30
**To be filled from Git:** all commits of 2026-10-24 to 2026-10-30.
### Changed (by owner decision, ship dates not verified)
- **Sales:** the Sales module was removed on 2026-10-30; its routes answer "Sales Orders were removed on 2026-10-30. Projects are created in Project Management > All Projects > + Create Project." Historic data stays for Finance.
- **R&D:** rework: accept or return with revisions, technical offer upload; no milestones or discussion; priority is Standard or Urgent app-wide (2026-10-30).
- **Procurement:** a PO is not created in the portal; Upload PO (Tally number, PDF, prices) on the requisition builds the PO (2026-10-30).
- **Store:** item code is one global number series, never reused (2026-10-30).
- **Mobile:** Android app only (2026-10-30); the repository holds an automated daily database backup in `infra/backup/` from 2026-10-30.
### Added (by owner decision)
- **Platform:** no double save (Idempotency-Key) and form drafts on create forms (2026-10-28); signed approval e-mail links (2026-10-27).
- **R&D:** Plan and Milestones for R&D projects (2026-10-24, later removed on 2026-10-30).
### Security
- A development-database credential was found committed on 2026-10-24 and removed from tracking; the owner confirmed it was a development database. Summary: [Incident runbook](incident-runbook.md) section 8.

## Week ending 2026-10-23
**To be filled from Git:** all commits of 2026-10-17 to 2026-10-23.
### Decisions recorded this week (by owner decision)
- **Service:** the Material Request holds item and quantity only; the server splits store stock from purchase (2026-10-22).
- **Procurement:** the requisition form asks Purpose first (2026-10-23).
- **Approvals:** roles only name approvers; one workflow per document type (2026-10-19).
- **Permissions:** Role editor modules match UI modules, no phantom modules (2026-10-19).
- **Operations:** production was deployed on an empty database on 2026-10-19 and a fresh-install fix followed; the later start-up database check prevents a repeat ([Incident runbook](incident-runbook.md) section 7).

## Week ending 2026-10-16
**To be filled from Git:** all commits of 2026-10-10 to 2026-10-16.
### Decisions recorded this week (by owner decision)
- **Permissions:** feature-level permissions: module, tab, feature, actions (2026-10-16).
- **Store:** standards: stock entry removed, fixed issue types, return to vendor, counts, reorder (2026-10-12).
- **Procurement:** lines carry the Item Master item id, stock at PO rate, no matching by name (2026-10-11).
- **Platform:** a role with no data scope set sees own and assigned records (2026-10-10).

## Week ending 2026-10-09
**To be filled from Git:** commits of 2026-10-03 to 2026-10-09 beyond the items below (taken from the previous version of this file, entries of 2026-10-07).
### Added
- **Sales (later removed):** order book and delivery schedule from a won inquiry, an awarded tender or a customer PO; approval by value; order acknowledgement as a managed Word document; dashboard, delivery board and reports.
- **Maintenance:** preventive-maintenance plans with checklists and spares kits, automatic work orders and overdue reminders; bill of spares per asset and a Spares page with Raise PR; reports with MTTR and MTBF and Excel export; Excel import of the machine list; AMC and warranty tracking with expiry reminders; QR asset tags with scan-to-report.
- **Settings (Sales, Maintenance, HR, Store):** a Settings page where admins, or users granted `<module>:settings:edit`, change limits, defaults and reminder windows; every change is audited and can be reset. HR gets the sandwich leave rule (default off).
- **Guided tours:** tours added or refreshed for CRM, Design, Electrical, ERP, Finance, HR, Hydraulic, Maintenance, Organization, P2P, Production, Project Management, Quality, R&D, Sales and Store.
- **Store:** weighted-average valuation foundation, shipped switched off.
### Fixed
- **Production:** finished goods received through a Quality final-inspection lot count as work-order output; a workstation under Maintenance is blocked correctly; editing a work order keeps its build, machine and priority; a draft work order cannot be raised on a closed build; rework records are guarded on delete, cancel and list; build detail endpoints need the RRV Builds tab permission.
### Database migrations
- `c5e8a2d4f7b1_add_sales_module_phase1`, `b3d8f1a6c2e9_module_settings`, `d4a7c9e1f3b6_store_valuation_foundation`, `e7c4a1b9d2f5_maintenance_phase2_pm_spares`.
### Decisions recorded this week (by owner decision)
- Sales limits as settings, E/H/P release by department head or assignee, sandwich leave as a setting, R&D calculators never touched (2026-10-07).
- Production database found freshly reset on 2026-10-05; summary in [Incident runbook](incident-runbook.md) section 7.

## Week ending 2026-10-02
**To be filled from Git:** all commits of 2026-09-26 to 2026-10-02.
- **Platform:** the first full review of the system was done on 2026-09-29 (66 consolidated issues); see [roadmap](../erp-review/05-summary-and-roadmap.md). By owner decision on 2026-09-29: payroll stays in ADP, the portal owns HR including leave and attendance.

## Weeks ending 2026-09-25, 2026-09-18 and 2026-09-11
**To be filled from Git:** all commits of 2026-09-05 to 2026-09-25. No verifiable record of these three weeks exists in the files read.

## Week ending 2026-09-04
### Added
- **Store:** Item Master expanded with a full create and edit form: Item Type, Description, Stock and Purchase UOM, Item Specification, Manufacturer / Part Number, Make or Buy, Default Warehouse, Minimum and Maximum Stock, GST / Tax, Quality Inspection Required, Batch / Serial Tracking, Item Status; an Item Master Edit page; a filter on Item Group; an inline "New Stock Item" form on the Stock Items page.
- **P2P / Purchase:** a PAN field on supplier and vendor forms and detail views; a Supplier detail page.
- **Security (release v0.7, 2026-08-29):** signed, time-limited, single-document links for external Technical Offer recipients.
### Changed
- **UI:** every "Back" button uses the same pill style, top right of the header; button corner radius standardised; P2P navigation simplified; "Locations" renamed "Storage Locations" in Store.
- **Attachments (ERP, CRM, P2P, Purchase, Design):** files are viewed and downloaded through the portal; raw SharePoint addresses are no longer sent to the browser.
### Fixed
- **UI:** invisible input borders; colour bleed, scrollbar overflow and hover clipping on the sidebar, dashboard cards and CRM tabs.
- **Notifications:** Teams push no longer blocks request handling; a CRM broadcast notification error fixed.
### Security
- Release v0.7: attachment responses no longer carry raw SharePoint addresses; the portal is the access boundary for attachment content.
### Database migrations
- `5ff1b53842a1_add_items_table`, `9baa7b342e68_expand_item_master_fields`, `ae4ebdb39302_add_vendor_pan` (by name; verify the week).
### Documentation
- The 50-document checklist was completed at the end of August.

## Week ending 2026-08-28
### Added
- **CRM (v0.4, 2026-08-24):** subject field on activities, Word Minutes of Meeting export, Activity View dialog, rich-text editor.
- **CRM (v0.5, 2026-08-25):** quotation PDF with GST breakup and signature block; Created Date and Created By on the Organizations list.
- **P2P (v0.5):** multi-head approval of requisitions by Department Head, Project Head and Plant Head; approval comments.
- **CRM (v0.6, 2026-08-27):** Technical Offer Request in Word and PDF sent from the user's own mailbox; Products and Payment Terms catalogues; discount conditions on quotations; project details on inquiries.
- **P2P (v0.6):** approval-role support for purchase orders (Purchase Head, Director).
- **Platform:** `is_department_head` flag (v0.4), project and plant head flags (v0.5).
### Changed
- **UI:** dashboard and sidebar refresh; iOS-style checkbox component; hover-state polish.
### Database migrations
- v0.4: `c7e4a2f91b6d_add_is_department_head_to_users`, `a1c3d9f7e2b4_add_subject_to_crm_activities`. v0.5: `e1a9c4d7f3b2_add_multi_head_approval_to_p2p_requests`, `d3f6b8a2c1e9_add_project_plant_head_to_users`, `f4b7d2e8a9c1_add_approval_comments_to_p2p_requests`. v0.6: `d4e8f1a3b6c9_add_crm_products_and_payment_terms`, `c3d7e9a2f5b8_add_discount_conditions_to_crm_quotations`, `b2f5d8a1c6e3_add_project_details_to_crm_inquiries`, `a1b2c3d4e5f6_add_quot_number_base_to_quotations`, `b2c3d4e5f6a7_add_technical_offer_request_fields`, `c4d5e6f7a8b9_add_technical_offer_fields_to_quotations` (assignment to releases by name; verify).

## Week ending 2026-08-21
### Added
- **P2P (v0.2, 2026-08-17):** the PR Requests tables and routes renamed to P2P Requests; priority, category, required-by date and reason on requisitions; requirement and approver field; attachment-to-item linking; department and designation sharing for approval routing.
- **ERP / Service (v0.2):** private project attachments; model, budget and reason on service-request materials.
- **New modules (v0.3, 2026-08-21):** HR (employee directory and organisation chart), Design (engineering documents with versions through SharePoint), Electrical (work orders numbered `EWO-{year}-{seq}`), Store (items, locations, transactions, on-hand), Vendor (through Purchase). A module registry drives the module checklist in Users & Roles. Purchase Order and RFQ tables added.
### Database migrations
- v0.2: `a4b1e6c8d2f3_rename_pr_requests_to_p2p_requests`, `e1f6a3c9b2d4_add_pr_priority_required_by_reason`, `e7c1a9d4f256_add_pr_category_requirement_approver`, `d4e8b2c7a913_add_pr_request_attachment_item_id`, `a5d2f8c1e4b7_add_department_designation_shares`, `f2a7c5e9d1b3_add_private_project_attachments`, `f9a3c6e1b8d4_add_material_model_budget_reason` (by name; verify).

## Week ending 2026-08-14
**To be filled from Git:** all commits of 2026-08-08 to 2026-08-14; no release note covers this week.

## Week ending 2026-08-07 (release v0.1 foundation, 2026-08-01 to 2026-08-06)
### Added
- **ERP:** Service module with projects, service requests, materials tracking, private project attachments and warranty tabs.
- **CRM:** organizations, contacts, inquiries, tenders and activities; Word and PDF Minutes of Meeting export; organization create and edit from CRM pages; organization and contact context on activities; searchable inquiry or tender choice; inline contact creation; activity follow-up reminders (daily, 08:00 IST); activity photos by camera or drag and drop.
- **R&D tools:** railway engineering calculators with history (braking, hydraulic, load distribution, Qmax, spline, tractive effort, vehicle performance).
- **Purchase:** requisitions, RFQs, orders, goods receipt, invoices and vendors for materials from service requests; requisition remarks and photos; manual requisition status override.
- **P2P:** an independent requisition workflow without a service request.
- **Platform:** server-side ERP sub-permissions; Azure AD user sync; Microsoft account switching at sign-in; Teams notifications and updated Teams package (1.4.2); Feedback screen with administrator bell and review popup.
### Changed
- **ERP:** machine assets sort by serial number in natural order; materials become issued automatically after full receipt.
### Fixed
- Date picker clipping in scrollable panels; service-request e-mail logo; mobile layout overflow; real camera capture on mobile.
### Security
- Hardening of authentication, CORS, CRM routes and file uploads; LaTeX escaping and error handling in R&D reports.
### Infrastructure
- Single Docker image for backend and frontend, TeX Live added, Next.js standalone output, baseline migration fixed for fresh databases.

## Before 2026-08-01
Initial application and documentation established, Alembic migrations introduced, user model extended for the remote database. **To be filled from Git** if more detail is needed.

## Open points
- To be filled from Git: all weeks marked above. The documentation writers had no Git access in this session.
- verify: that the 2026-11-23 draft items match released behaviour, especially the Service text change (KI-017).
- verify: the R&D tab list in the 2026-11-20 week (the Git draft is cut off).
- verify: migration-to-release mapping marked "by name".
- verify: What's New in the app has no entries after 2026-11-17; changes of the last weeks are not announced to users yet.

## Related documents
- [Weekly documentation update](weekly-documentation-update.md) · [Weekly Git draft 2026-11-25](../releases/weekly/2026-11-25.md) · [Release notes v0.7](../releases/v0.7.md) · [Troubleshooting and known issues](troubleshooting-and-known-issues.md) · [Maintenance procedures](maintenance-procedures.md)
