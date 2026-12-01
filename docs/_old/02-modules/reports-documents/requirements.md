---
doc_id: ERP-SRS-RPT-001
title: Reports and documents: requirements (SRS)
category: Requirements
status: Draft
version: 1.0
owner: Vineet Sharma (Project Lead)
audience: Product owner, analysts, developers, testers
last_verified: 2026-11-26
review_cycle: Monthly
---

# Reports and documents: requirements

## 1. Introduction
This document lists what the managed Word document service, SharePoint storage and the shared reporting framework must do. Notifications as a delivery service are specified in [Platform requirements](../platform/requirements.md) (FR-PLT-025); this module adds none of its own. Terms: see the [glossary](../../00-overview/glossary.md). Behaviour is as in the code on 2026-11-26.

## 2. Functional requirements
| ID | Requirement | Priority | Source | Verified in |
|---|---|---|---|---|
| FR-RPT-001 | A record type shall become a managed document type by registering one adapter (record check, current revision, SharePoint folder, Word builder); the generic routes then serve it. | Must | | `main/services/managed_documents.py` `register`, `DocumentAdapter` |
| FR-RPT-002 | The user shall hold the adapter's module and, where the adapter names them, the view grant to open or download and the edit grant to create, edit or upload. | Must | Deny by default | `main/routes/documents.py` `_target` |
| FR-RPT-003 | The first Create in Word shall build the .docx on the company letterhead and store it in the record's SharePoint folder, then open it in Word Online. | Must | Owner: Word first | `managed_documents.generate`, `openRecordInWord` |
| FR-RPT-004 | Only one Word draft shall exist per record revision; creating a second shall be refused with the way out. | Must | | `generate` (409) |
| FR-RPT-005 | Edit in Word shall give the signed-in person edit rights on the file once and return the Word Online link, so every save is a SharePoint version under their own name. | Must | | `open_for_edit` |
| FR-RPT-006 | The portal shall record generated, regenerated, uploaded and edit-access actions with the real user. | Must | | `managed_document_events` |
| FR-RPT-007 | A draft made for an older record revision shall be shown as stale and be rebuilt from the current record only by an explicit action. | Must | | `state` (`is_stale`), panel menu "Rebuild from current revision & edit" |
| FR-RPT-008 | Edit and upload shall be refused for a stale draft until it is rebuilt. | Must | | `routes/documents.py` `_document(current_only=True)` |
| FR-RPT-009 | The panel shall show what was edited in Word since the system built the file (lines added or removed, images, changed amounts). | Should | | `managed_documents.changes`, `utils/docx_diff.py` |
| FR-RPT-010 | The panel shall show one merged history of versions with the real person for versions the portal wrote. | Should | | `managed_documents.state` |
| FR-RPT-011 | Download .docx shall return the latest Word version with all edits. | Must | | `download_document_docx` |
| FR-RPT-012 | A record's Download PDF shall render the latest Word version once a Word document exists for the current revision, else a fresh render. | Must | Owner: Word primary, PDF secondary | `pdf_of_record`, `docx_of_record`, `current_pdf` |
| FR-RPT-013 | The API shall accept a revised .docx copy and a rebuild (`regenerate`), although the panel does not offer them. | Could | Removed from UI 2026-10-19 | `upload_revision`, `generate(regenerate=True)` |
| FR-RPT-014 | Every SharePoint upload shall check size and that the file's real byte signature matches its extension; large files shall upload in chunks. | Must | | `utils/sharepoint.py` `_validate_uploaded_file` |
| FR-RPT-015 | A module shall register its reports once in code (datasets with dimensions, measures, filters, columns; report definitions of kind pivot or composite) and the portal shall serve them at `/reports/{module}`. | Must | Owner: no metadata customization | `core/reporting/registry.py`, `router.py` |
| FR-RPT-016 | The catalogue shall list only reports whose tab the user may View and shall hide money and per-person content the user lacks the switch for. | Must | | `router.py` `catalogue` |
| FR-RPT-017 | Every report loader shall start from the viewer's data scope. | Must | | `registry.py` contract, `engine.py` |
| FR-RPT-018 | A report shall run as Summary or Detail with a period preset, a date field, Compare with an earlier period, filters, search and drill-down to the records behind a number. | Must | | `ModuleReportsPage.tsx`, `router.run_report` |
| FR-RPT-019 | A module may publish dashboard pages built from the same datasets. | Should | | `router.py` dashboard routes, `ModuleDashboardPage.tsx` |
| FR-RPT-020 | Export to Excel shall produce a designed workbook (company, module, user, time, scope, filters, definitions), optionally with more reports of the module; reports the user may not see shall be skipped and named in a response header. | Must | | `router.export_report`, `xlsx.py` |
| FR-RPT-021 | An export shall be refused above 50,000 records with the way to narrow it. | Must | | `engine.EXPORT_CAP`, `router._export_part` |
| FR-RPT-022 | Every export shall write an audit row naming report, period, filters and record count. | Must | | `router.export_report` |
| FR-RPT-023 | The Service and CRM modules shall provide reports through the framework. | Should | | `erp/reporting.py` (7 dashboard pages), `crm/reporting.py` (Leads, Quotations, CRM dashboard) |

## 3. Business rules
| ID | Rule | Enforced by |
|---|---|---|
| BR-RPT-001 | The latest Word version is the document of record; PDF is rendered from it and is never a frozen copy. | `current_pdf`, `pdf_of_record` |
| BR-RPT-002 | The newest `managed_documents` row of a record is the active one; older rows stay as history. | `get_active` |
| BR-RPT-003 | Edit rights are given per person, never to a group, so every save is attributed. | `open_for_edit` |
| BR-RPT-004 | A person with no email on their portal account cannot be given edit access. | `open_for_edit` (400) |
| BR-RPT-005 | Uploaded copies must be .docx (ZIP signature) and at most 25 MB. | `routes/documents.py`, `upload_revision` |
| BR-RPT-006 | Opening or editing is decided by the record's own loader (module access, data scope, record rules) on top of the grants; the document routes never widen access. | `adapter.load` |
| BR-RPT-007 | Report money columns need the module's money switch; per-person tables and grouping by another person need `<module>:reports.management:view`, which is explicit only. | `core/reporting/features.py`, `engine.access_flags` |
| BR-RPT-008 | Ratios and percent values travel as fractions and are formatted by the screen. | `registry.py` contract |
| BR-RPT-009 | Stored files live under `SHAREPOINT_FOLDER` (default `ERP-media`), folder names sanitised. | `sharepoint_folder`, `sanitize_folder_name` |
| BR-RPT-010 | A rebuild of a draft from system data never loses edits: the previous content stays as an older SharePoint version. | `generate(regenerate=True)` |

## 4. Non-functional requirements
| ID | Category | Requirement |
|---|---|---|
| NFR-RPT-001 | Security | SharePoint is reached only by the server with an app token; downloads of Word files go through the portal's permission check. |
| NFR-RPT-002 | Security | Word Online edit links work only for people given edit access on that file. |
| NFR-RPT-003 | Audit | Document actions are events; report exports are audit rows with `module_key` and tab. |
| NFR-RPT-004 | Performance | Comparison results of two immutable versions are cached (256 entries). |
| NFR-RPT-005 | Performance | Reports over large data use a summary first; detail pages and exports are capped (export 50,000). |
| NFR-RPT-006 | Usability | Every refusal states the reason and fix; background status checks of the panel show inline with a Retry button, not a popup. |
| NFR-RPT-007 | Usability | The Word tab is opened inside the click so popup blockers allow it. |
| NFR-RPT-008 | Reliability | A SharePoint failure leaves the record untouched; the panel shows the real message. |
| NFR-RPT-009 | Compliance | Documents sent out keep full version history in SharePoint (document control). |

## 5. Acceptance criteria
| Requirement | Given | When | Then |
|---|---|---|---|
| FR-RPT-003 | A quotation with no Word file | The user clicks Create in Word | A letterhead draft is stored in SharePoint and Word Online opens |
| FR-RPT-004 | A draft exists for this revision | Create is asked again | 409 "A Word draft for '<title>' already exists. Open it to edit, or choose Regenerate ..." |
| FR-RPT-007 | The record was revised after the draft | The user opens the menu | Warning "This Word draft was made from an older version" and entry Rebuild from current revision & edit |
| FR-RPT-008 | A stale draft | Edit or upload is called directly | 409 "This Word draft was made for an older revision ... Click 'Create Word for current revision' first." |
| FR-RPT-002 | The role lacks the edit grant | The user tries to create | 403 "Your roles don't allow you to create or edit this Word document (needs ...)" |
| FR-RPT-012 | Someone changed amounts in Word | Download PDF is pressed | The PDF shows the Word edits |
| FR-RPT-021 | A detail export of 60,000 records | Export is pressed | 422 "This export would have 60,000 records (limit 50,000). Narrow the period or add a filter" |
| FR-RPT-016 | A user without View on the Reports tab | Opens the catalogue | Standard 403 naming the tab |

## 6. Traceability
| Requirement | Workflow step | Screen / API | Test (under `backend/app/tests/`) |
|---|---|---|---|
| FR-RPT-001 to 012 | 2.1 to 2.4 | Word panel, `/managed-documents/*` | `test_managed_documents_generic.py`, `test_crm_quotation_documents.py`, `test_crm_documents.py`, `test_cov_crm_documents_access.py` |
| FR-RPT-013 | 2.3 | API only | `test_managed_documents_generic.py` (verify: covers upload and regenerate) |
| FR-RPT-014 | 2.5 | Uploads in modules | verify: no dedicated test file found |
| FR-RPT-015 to 019 | 2.6 | Reports tabs, `/reports/{module}` | `test_reporting_framework.py`, `test_reporting_dashboards.py` |
| FR-RPT-020 to 022 | 2.7 | Export to Excel | `test_reporting_framework.py` (verify: export cases) |
| FR-RPT-023 | 2.6 | Service, CRM Reports | `test_erp_service_reports.py`, `test_crm_reports.py` |

## Open points
- verify: test coverage of FR-RPT-013, 014 and 020 to 022.
- verify: per-module report pages outside the framework (Production, Quality, Maintenance, Design, Finance, Procurement MIS, HR) are specified in their own module documents.
- Identifiers are never reused; FR-RPT-013 stays Could until the owner decides whether to remove the unused API options.

## Related documents
- [Overview](overview.md) · [Workflows](workflows.md) · [Inputs and outputs](io.md) · [Platform requirements](../platform/requirements.md)
- [Permissions](../../12-reference/permissions.md) · [Testing inventory](../../12-reference/testing-inventory.md)
