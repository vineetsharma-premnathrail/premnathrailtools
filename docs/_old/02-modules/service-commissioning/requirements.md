---
doc_id: ERP-SRS-SVC-001
title: Service and Commissioning: requirements (SRS)
category: Requirements
status: Draft
version: 2.0
owner: Vineet Sharma (Project Lead)
audience: Product owner, analysts, developers, testers
last_verified: 2026-11-26
review_cycle: Monthly
---

# Service and Commissioning: requirements

Replaces the functional requirements of 2026-08-29 (same file name). The old user stories are folded into the table below.

## 1. Introduction
Scope is the machine record after delivery and the service work on it. Terms: **machine** = a delivered vehicle or asset (table `erp_projects`); **SR** = service request; **stage** = lifecycle stage owned by the project (see [Projects requirements](../projects/requirements.md)); see the [glossary](../../00-overview/glossary.md).

## 2. Functional requirements
| ID | Requirement | Priority | Source | Verified in |
|---|---|---|---|---|
| FR-SVC-001 | The system shall keep one record per physical machine, keyed by a unique serial number. | Must | Core flow | `erp/models/project.py` |
| FR-SVC-002 | The system shall register a machine together with its project from the Add New Project form, in one save. | Must | Owner 2026-10-27 | `projects/routes/project.py::create_project_with_machine` |
| FR-SVC-003 | The system shall refuse a duplicate serial (ignoring case and spaces, deleted machines included) with the machine it clashes with. | Must | Owner 2026-10-07 | `erp/routes/projects.py::_find_serial_clash` |
| FR-SVC-004 | The system shall accept only PEW serials on the Add New Project form and normalise them to upper case. | Must | Owner 2026-11-23 | `core/pew_numbers.py`, `project.py` |
| FR-SVC-005 | The system shall show all machines and projects in one All Projects table with Stage, SRs and Warranty columns. | Must | Owner 2026-11-23 | `components/projects/ProjectListView.tsx` |
| FR-SVC-006 | The system shall keep a machine's lifecycle stage equal to its project's stage; a machine with no project (past machine) has its stage set by hand. | Must | Owner 2026-10-26 | `projects/lifecycle.py`, `erp/routes/projects.py::set_machine_lifecycle_stage` |
| FR-SVC-007 | The system shall allow a service request only on a machine that is approved and at stage Dispatched or later. | Must | Owner 2026-10-26 | `service_requests.py::create_service_request` |
| FR-SVC-008 | The system shall optionally hold a new machine as pending until it is approved (setting, default off). | Should | Owner (approvals off by default) | `erp/settings.py`, `erp/access.py` |
| FR-SVC-009 | The system shall number SRs `SR-YYYY-YY-NNNN` per Indian financial year. | Must | | `service_requests.py::_generate_sr_number` |
| FR-SVC-010 | The system shall require a service type and priority (Standard or Urgent) on every new SR. | Must | Owner 2026-10-06, 2026-10-30 | `schemas/service_request.py` |
| FR-SVC-011 | The system shall run a warranty check on the reported date and set the SR free or chargeable by default; a different choice needs a reason that is audited. | Must | | `erp/warranty.py` |
| FR-SVC-012 | The system shall start a response and a resolution clock on each SR from its priority (Urgent 4 h / 48 h, Standard 24 h / 120 h) or from a covering contract. | Should | | `erp/sla.py` |
| FR-SVC-013 | The system shall warn at 80 percent of an SLA window and escalate when it is breached (bell and Teams). | Should | | `tasks/erp_sla_reminders.py` |
| FR-SVC-014 | The system shall let an engineer log visits (date, travel, hours on site, costs, work done, customer sign-off) and roll their hours and costs into the SR. | Must | | `erp/visits.py`, `routes/service_visits.py` |
| FR-SVC-015 | The system shall produce a service report for a visit as a managed Word document, with a PDF copy. | Should | Owner (Word first) | `routes/service_visits.py` (managed document `erp_service_visit_report`) |
| FR-SVC-016 | The system shall take a Material Request (Item Master item and quantity) on an SR, book what is in store as a spare for Store to issue and raise an approved requisition for the shortfall. | Must | Owner 2026-10-22 | `service_requests.py::material_request` |
| FR-SVC-017 | The system shall let a Store user issue a spare to site against an SR on a delivery challan and take back unused quantity. | Must | | `erp/spares.py` |
| FR-SVC-018 | The system shall refuse to close an SR without the actual attended and completed dates, and shall send it to Review instead when closure approval is on. | Must | Owner 2026-11-04 | `service_requests.py::update_service_request` |
| FR-SVC-019 | The system shall require a reason to cancel an SR or to reopen a closed or cancelled one, and keep it in the audit trail. | Must | | `service_requests.py` |
| FR-SVC-020 | The system shall freeze the technical record of a closed SR until it is reopened. | Should | | `service_requests.py` |
| FR-SVC-021 | The system shall keep deleted machines and SRs in a recycle bin with days remaining out of 10. | Should | | `service_requests.py::list_deleted_service_requests` |
| FR-SVC-022 | The system shall refuse to delete a machine that is linked to a live build, work order, sales schedule or has Store issue history. | Must | | `erp/routes/projects.py::delete_project` |
| FR-SVC-023 | The system shall create delivery letters and certificates per machine, numbered `<serial>/LTR/NNN`, as managed Word documents. | Should | Owner (Word first) | `erp/routes/projects.py`, `erp/reports/letter_templates.py` |
| FR-SVC-024 | The system shall import machines and SRs from Excel or CSV with the duplicate rules in the input and output document. | Must | Owner 2026-10-07 | `routes/project_import.py`, `routes/service_request_import.py` |
| FR-SVC-025 | The system shall export machines and SRs to Excel with the filters of the list page. | Should | | `erp/routes/*_import.py` |
| FR-SVC-026 | The system shall hide money fields (charges, costs, totals) from roles without the "Charges, costs & billing amounts" feature. | Must | RBAC | `erp/sensitive.py` |
| FR-SVC-027 | The system shall keep an audit trail of every field change, status change and upload on machines and SRs. | Must | | `_write_audit` in both route files |
| FR-SVC-028 | AMC / CMC contracts with entitlement, billing plan, approval and renewal shall exist in code and stay switched off until the owner turns them on. | Could | Owner 2026-10-14 (Upcoming) | `erp/contracts.py` |
| FR-SVC-029 | SR billing to a Finance sales invoice shall exist in code and stay switched off until the owner turns it on. | Could | Owner 2026-10-14 (Upcoming) | `erp/billing.py` |

## 3. Business rules
| ID | Rule | Enforced by |
|---|---|---|
| BR-SVC-001 | A serial that starts with PEW- is stored upper case and trimmed. Other serials are kept as typed. | `normalise_serial` |
| BR-SVC-002 | Add New Project needs a PEW serial like PEW-90, or PEW-90-A / PEW-90-1 for a repeat. A number held by a project, a build or a machine (PEW-40 is held by PEW-40-01) is refused with 409 naming the holder. | `create_project_with_machine`, `pew_number_taken` |
| BR-SVC-003 | A machine may not carry the engine or chassis number of another machine (import conflict). | `project_import.py` |
| BR-SVC-004 | Warranty start = machine warranty start, else commissioning date, else handover date. Warranty end = machine end, else start + product warranty months, else start + setting "Default warranty (months)". | `erp/warranty.py` |
| BR-SVC-005 | Cover order: in warranty, extended warranty, AMC, out of warranty, unknown. | `warranty_status_on` |
| BR-SVC-006 | Installation & Commissioning is free; Paid Service is chargeable; other types are free while covered. A Warranty type SR can never be chargeable. | `default_chargeable` |
| BR-SVC-007 | Once an SR has visits, transport, stay and miscellaneous costs, hours and first-attended date come from the visits and cannot be typed on the SR. | `erp/visits.py` |
| BR-SVC-008 | Visits are logged by the visiting engineer only (others need Service Requests > Edit), only after an engineer is assigned, not in the future, hours more than 0 and at most 24 per visit. | `service_visits.py` |
| BR-SVC-009 | Spares reach an SR only as Item Master items. Lines carry `store_item_id`; items are never matched by name. | `material_request`, `add_material` |
| BR-SVC-010 | Issuing a spare needs Store > Material Issues > Create, an open SR, a challan number (50 characters at most), issue quantity above 0 and a date not in the future. | `erp/spares.py` |
| BR-SVC-011 | A line cannot be issued from a second store; add a separate line. | `book_issue_on_sr` |
| BR-SVC-012 | A Material Request needing a purchase also needs the Raise PR tick; the PR is created approved with requirement type Service. | `material_request` |
| BR-SVC-013 | An admin cannot close an SR around the closure approvers. | `update_service_request` |
| BR-SVC-014 | A machine in the recycle bin must be restored before its SRs; restore brings back the SRs deleted with it. | `restore_service_request` |
| BR-SVC-015 | A posted Store issue against a machine is permanent; such a machine cannot be deleted. Set its status to Decommissioned or Inactive. | `delete_project` |
| BR-SVC-016 | An import is refused above 5,000 rows. | `erp/importing.py` |

## 4. Non-functional requirements
| ID | Category | Requirement |
|---|---|---|
| NFR-SVC-001 | Security | Every route needs the `erp` (or `projects`) app and a tab or feature tick; deny by default. Data scope applies to lists and to single records. |
| NFR-SVC-002 | Security | Machine files are served through the backend, never as a raw SharePoint link; private files list who may see them. |
| NFR-SVC-003 | Security | Money fields are removed from API responses for roles without the Charges feature. |
| NFR-SVC-004 | Audit | Machine, SR, visit and contract changes are audited with who and when. |
| NFR-SVC-005 | Usability | Errors give the real reason and the fix, for example the clashing machine for a duplicate serial. |
| NFR-SVC-006 | Usability | Page links use signed record references. Old unsigned links show an invalid-link page. |
| NFR-SVC-007 | Performance | Import is capped at 5,000 rows per file; list screens page through the API. |
| NFR-SVC-008 | Reliability | Imported SRs send no client or team emails. Client and team emails on create and close go out once. |

## 5. Acceptance criteria
| Requirement | Given | When | Then |
|---|---|---|---|
| FR-SVC-003 | A machine PEW-90 exists | A user adds or imports a machine with serial "pew-90 " | The save is refused (form) or the row comes back as existing (import), naming the machine |
| FR-SVC-007 | A machine at stage Manufacturing | A user raises an SR | Refused: "Machine ... is at stage Manufacturing - it can be serviced once it is Dispatched. Project Management moves the stage." |
| FR-SVC-011 | A machine out of warranty | A user raises a Warranty SR | The SR is free; a Repair SR on the same machine is chargeable by default |
| FR-SVC-016 | 5 pieces of an item are needed, 3 in free store stock | The engineer submits a Material Request for 5 | 3 are booked as a spare line, a PR is created for 2 |
| FR-SVC-018 | Closure approval is on | An engineer sets status Closed | Refused, with the instruction to set Review |
| FR-SVC-002 | A management user with All Projects > Create | Submits Add New Project with a free PEW serial | Project and machine exist; if the machine fails nothing is saved |

## 6. Traceability
| Requirement | Workflow step | Screen / API | Test (file) |
|---|---|---|---|
| FR-SVC-001..004 | Workflow 1 | Add New Project; `POST /projects/with-machine` | `test_pm_project_with_machine.py`, `test_erp_projects.py`, `test_pew_number_series.py` |
| FR-SVC-005, 006 | Workflow 1 | All Projects; `PATCH /erp/projects/{id}/lifecycle-stage` | `test_pm_lifecycle_stage.py`, `test_cov_projects_lifecycle.py` |
| FR-SVC-007..013 | Workflow 2 | SR form; `POST /erp/service-requests` | `test_erp_service_requests.py`, `test_cov_erp_service_requests.py`, `test_erp_service_sap_gaps.py` |
| FR-SVC-014, 015 | Workflow 3 | Visits tab; `/erp/service-requests/{id}/visits` | `test_erp_service_reports.py` |
| FR-SVC-016, 017 | Workflow 4 | Materials tab; `material-request`, `issue`, `return` | `test_erp_service_hardening.py`: `test_material_validation`, `test_pr_linked_material_blocked_only_while_pr_live`, `test_raise_pr_blocked_on_closed_or_locked_sr`, `test_receive_blocked_on_closed_sr`. verify: no test there covers the store/PR split or issue and return |
| FR-SVC-018..020 | Workflow 2 | SR page status steps | verify: the hardening file has no close, cancel or reopen test; look in `test_erp_service_requests.py` |
| FR-SVC-021, 022 | Workflow 2 | Recycle bin, machine delete | `test_erp_service_hardening.py`: `test_sr_restore_blocked_while_machine_in_recycle_bin`, `test_delete_sr_twice_is_404_and_locked_sr_cannot_be_deleted`, `test_machine_linked_to_rrv_build_cannot_be_deleted`, `test_machine_with_store_issue_history_points_to_decommission` |
| FR-SVC-023 | Workflow 6 | Machine page letters | `test_cov_erp_machines_letters.py` |
| FR-SVC-024, 025 | Workflow 7 | Import / Export dialogs | `test_erp_bulk_import.py`, `test_erp_export_filters.py` |
| FR-SVC-026 | all | `erp/sensitive.py` | verify: `test_rbac_erp.py` tests (`test_view_only_user_reads_but_cannot_create_edit_or_delete`, `test_no_grants_means_no_service_tabs`, `test_delete_only_own_records`, `test_restore_needs_recycle_bin_edit`, `test_machines_live_under_all_projects`) cover tab access, not hiding money fields; find a charges test |
| NFR-SVC-001 | all | all routes | `test_erp_pm_central_authz.py`, `test_idor_erp_maintenance.py` |

Full test list: [Testing inventory](../../12-reference/testing-inventory.md).

## Open points
- verify: test mapping for FR-SVC-018..020, the store/PR split and issue/return (FR-SVC-016, 017), and FR-SVC-026; the two files opened do not cover them.
- verify: whether direct close (approval off) also needs Corrective Action. The approve path checks it; the direct path checks only the two dates in the code read.
- SR stage rule, 2026-11-26: code = `create_service_request` calls `require_serviceable` and refuses before Dispatched. UI text = commit c69faee2 says an SR can be raised at any stage; that sentence was not found in the current frontend source, so the screen text and the code may differ. verify: owner intent.
- verify: the old overview said "Raise PR from the SR Materials tab creates a PR already approved"; this is still true, confirmed in `material_request` and `_raise_sr_pr` (not fully read).

## Related documents
- [Overview](overview.md) · [Workflows](workflows.md) · [Inputs and outputs](io.md)
- [Projects requirements](../projects/requirements.md) · [Permissions](../../12-reference/permissions.md) · [API: erp](../../12-reference/api/erp.md)
