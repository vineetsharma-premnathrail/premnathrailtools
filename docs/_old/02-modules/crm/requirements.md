---
doc_id: ERP-SRS-CRM-001
title: CRM: requirements (SRS)
category: Requirements
status: Draft
version: 1.0
owner: Vineet Sharma (Project Lead)
audience: Product owner, analysts, developers, testers
last_verified: 2026-11-26
review_cycle: Monthly
---

# CRM: requirements

## 1. Introduction
**Purpose.** State what the CRM module must do, as verified in the code on 2026-11-25. **Scope boundary.** CRM covers customers, inquiries, tenders, quotations, follow-ups, MOM, Knowledge Hub, import and export, reports and settings. Products and pricing are in [Products: requirements](../products/requirements.md). Sales Orders are retired (see [Overview](overview.md), section 9) and appear here only as historic records.

**Terms.** *Inquiry*: a customer request received directly. *Tender*: a published tender the company may bid for. *BD*: business development. *TOR*: Technical Requirement, the message that sends a customer requirement to R&D. *MOM*: minutes of meeting. *BD Head*: first quotation approver.

Test files named in this document are under `backend/app/tests/`. Line-level routes are in [API reference: crm](../../12-reference/api/crm.md).

## 2. Functional requirements
| ID | Requirement | Priority | Source | Verified in |
|---|---|---|---|---|
| FR-CRM-001 | The system shall let a user with Create add a Customer Organization with scope Domestic or International, a type, address and contact details, and give it the code `ORG-<year>-<NNNN>`. | Must | Core flow step Customer | `routes/organizations.py`, `services/org_code.py` |
| FR-CRM-002 | The system shall refuse a second organization with the same name, the same GST number (also against recycle-bin rows), the same Official Email, or (International) the same Tax / VAT ID in the same country, and name the existing one. | Must | Data quality | `routes/organizations.py` `_check_gst_free`, `_check_tax_vat_free` |
| FR-CRM-003 | The system shall let users add, edit and remove contact persons with extra mobiles and emails, refusing a duplicate mobile or email within the organization. | Must | | `routes/organizations.py`, `schemas/organization.py` |
| FR-CRM-004 | The system shall store extra ship-to or consignee addresses on an organization and let a contact point to one. | Should | | `models/organization.py` (`crm_org_addresses`) |
| FR-CRM-005 | The system shall show a read-only report of organizations with the same name (case-insensitive) to users with Edit. | Could | | `GET /crm/organizations/duplicates` |
| FR-CRM-006 | The system shall let a user with Create log an inquiry for an organization and one of its contacts, with a lead source, product, specification, quantity, expected value and probability, and give it `INQ-<YYYYMMDD>-<n>`. | Must | Core flow step BD | `routes/inquiries.py` |
| FR-CRM-007 | The system shall set the BD owner of an inquiry to the person who logs it and refuse a later change of that owner. | Must | Owner decision | `routes/inquiries.py` `update_inquiry` |
| FR-CRM-008 | The system shall let a user log a tender with number, name, authority, portal, dates and value, and give it `TND-<YYYYMMDD>-<n>`. | Must | | `routes/tenders.py` |
| FR-CRM-009 | The system shall require Tender Number, Tender Name, Publish Date and Tender Closing Date & Time once a tender's status is anything other than Waiting for Future Tender or Tender Cancelled. | Must | Owner, 2026-10-29 | `routes/tenders.py` `_check_published_details` |
| FR-CRM-010 | The system shall keep an inquiry status from the list Lead, Requirement Received, R&D / Technical Review, Qualified Inquiry, Quotation Sent, Order Received, Closed - Ordered, Closed - Not Ordered, and set the stage from the status. | Must | | `models/inquiry.py`, `routes/inquiries.py` `STATUS_STAGE` |
| FR-CRM-011 | The system shall let an inquiry or tender stage or status move back, when the user holds the Move pipeline stage action, and shall require a written reason for a stage move back. | Must | Owner, 2026-10-31 | `services/stage_guard.py` `check_stage_move` |
| FR-CRM-012 | The system shall allow a closed inquiry to be reopened by changing its status; reopening clears the closed date. | Must | Owner, 2026-10-31 | `services/opportunity.py` `stamp_closed` |
| FR-CRM-013 | The system shall require a lost reason when an inquiry closes as not ordered, a competitor name for "Lost to a competitor", and remarks for "Other". | Must | | `services/opportunity.py` `ensure_lost_details` |
| FR-CRM-014 | The system shall write a timeline entry for every stage change, move back, take-back from R&D, information update, follow-up and quotation event, and show it in the Timeline sub-tab. | Must | Audit | `routes/inquiries.py`, `routes/tenders.py` (`crm_stage_logs`, audit log) |
| FR-CRM-015 | The system shall let users log follow-ups (call, email, meeting at client or own office) with date, next follow-up date, assignee, status Open, Closed or Hold, observations and action plan, optionally with photos. | Must | | `routes/activities.py` |
| FR-CRM-016 | The system shall remind the follow-up owner the day before, on the day and after the due date of an open follow-up. | Should | | `tasks/followup_reminders.py`, job `activity_followup_reminders` |
| FR-CRM-017 | The system shall export a Meeting MOM as a managed Word document built from selected follow-ups, with a PDF export as secondary, and a one-click MOM for a single follow-up. | Must | Word-first owner decision | `routes/activities.py`, `reports/mom_docx.py`, `reports/mom_pdf.py` |
| FR-CRM-018 | The system shall let a user create a quotation on an inquiry or tender with lines taken from the Product master (a one-time typed item is allowed), item-wise or lump-sum pricing, domestic or export type, GST type, discount, validity and payment terms. | Must | | `routes/workflow.py` `prepare_quotation_lines` |
| FR-CRM-019 | The system shall number quotations `QT-...-NN` and add `-rN` for every content revision, and never reuse the number of a deleted quotation. | Must | | `routes/workflow.py` `_next_quot_number` |
| FR-CRM-020 | The system shall route a submitted quotation through BD Head, Director and Partner by value and discount, as set in CRM > Settings, and approve it at once when approval is switched off or the value is within the auto-approve limit. | Must | Approval design principle | `services/quotation_status.py` |
| FR-CRM-021 | The system shall move a quotation through Draft, Awaiting approval, Approved, Sent to customer, Accepted, Lost and Expired, and refuse an action the status does not allow with the status and the fix. | Must | | `services/quotation_status.py` |
| FR-CRM-022 | The system shall return a revised approved or sent quotation to Draft so it needs approval again. | Must | | `quotation_status.on_revised` |
| FR-CRM-023 | The system shall expire an Approved or Sent quotation whose Valid Until has passed, remind three days before, and allow only one Accepted quotation per inquiry or tender. | Must | | `quotation_status.expire_due`, `remind_expiring`, `accept` |
| FR-CRM-024 | The system shall price a quotation line from the Product pricing (customer country price, else list price) and require a reason when the typed price differs. | Must | Owner, 2026-10-29 | `products/linking.py` `_price_quotation_line`, [Products](../products/requirements.md) |
| FR-CRM-025 | The system shall let a user send the Technical Requirement of an inquiry or tender to R&D with a response due date, remarks and chosen client documents, only when Product and Specification are filled, and email R&D. | Must | Core flow step R&D | `routes/inquiries.py` `_send_requirement_to_rnd` |
| FR-CRM-026 | The system shall allow a send to R&D again only when the Customer Requirement changed since the last send (or R&D closed or BD withdrew the earlier request), and ask for a reason from the second send onward. | Must | Owner, 2026-10-31 and 2026-11-17 | `services/requirement_movement.py` |
| FR-CRM-027 | The system shall lock the Customer Requirement text of an inquiry in Edit once R&D has it, and offer "Change requirement" as a new revision (R1, R2) or a correction in the same revision. | Must | Owner, 2026-11-17 | `services/requirement_change.py`, `routes/inquiries.py` |
| FR-CRM-028 | The system shall take the requirement back from R&D when BD moves the status or stage back, only while R&D has no tasks, uploads or offer on it. | Must | Owner, 2026-11-03 | `requirement_movement.take_back_on_move_back` |
| FR-CRM-029 | The system shall let BD reply to a question from R&D on the same request, with a new due date and a channel of Portal, Phone, Email or Meeting, without a re-send. | Must | | `requirement_movement.py`, `POST /crm/rnd-requests/{id}/queries/{id}/answer` |
| FR-CRM-030 | The system shall list the Technical Offers a quotation can quote (R&D's released offers and BD's own Word or PDF uploads) and refuse a quotation against an unreleased offer. | Must | | `routes/workflow.py` `_quotable_offer` |
| FR-CRM-031 | The system shall store documents on an inquiry or tender in SharePoint under Client and Internal folders with categories, support direct upload for large files, and let a user share a file with a signed link that expires. | Must | ADR 0004 | `routes/documents.py`, `auth/jwt_handler.py` |
| FR-CRM-032 | The system shall provide a Knowledge Hub of nested folders with files, versions, tags, expiry date, favourites, links to products, projects and customers, and a share notice to colleagues. | Should | Owner, 2026-11-12 | `routes/library.py`, `services/library.py` |
| FR-CRM-033 | The system shall hide Confidential folders and their files from users without the Confidential folders grant and shall not reveal that they exist. | Must | | `services/library.py` `sees_confidential` |
| FR-CRM-034 | The system shall import organizations, contacts, inquiries, extra product lines and follow-ups from one CSV, row by row, reporting each failed row with its reason. | Must | | `routes/bulk_import.py` |
| FR-CRM-035 | The system shall export organizations and inquiries and tenders to Excel for ticked records or for a search with an optional From-To created date. | Should | | `routes/exports.py` |
| FR-CRM-036 | The system shall provide a Leads dashboard and an explorer of leads and quotations with filters, and blank money for users without Prices & margins. | Should | Owner, 2026-10-27 | `reporting.py` |
| FR-CRM-037 | The system shall tell the right people about a new organization, inquiry or tender, a quotation sent for approval, approved, returned or rejected, an expiring or expired quotation, a tender closing in 7, 3 or 1 days, and R&D replies. | Should | Notification design | `core/events/crm.py`, `services/notify.py` |
| FR-CRM-038 | The system shall soft-delete an organization, inquiry or tender, refuse delete while the record is linked to a project, R&D request, R&D tasks or historic sales order, and cascade follow-ups and documents of a deleted inquiry or tender. | Must | Owner, 2026-10-27 | `services/stage_guard.py` `ensure_deletable`, `services/cascade.py` |
| FR-CRM-039 | The system shall keep a catalogue of payment terms, product categories and document categories that Settings users maintain. | Should | | `routes/payment_terms.py`, `product_categories.py`, `document_categories.py` |
| FR-CRM-040 | The system shall make a won inquiry or tender visible to Project Management as a CRM source for a new project. | Should | Owner, 2026-10-27 | `projects/routes/project.py` `_check_crm_source` |

## 3. Business rules
| ID | Rule | Enforced by |
|---|---|---|
| BR-CRM-001 | Customer Organization is a shared master: any CRM user adds contacts, inquiries, tenders and documents; only the creator or an admin deletes. | `access.py` `register_scoped(... shared=True)` |
| BR-CRM-002 | Inquiry date and Tender date cannot be in the future. | `routes/inquiries.py`, `routes/tenders.py` |
| BR-CRM-003 | A new inquiry needs a contact of the chosen organization and a lead source. | `schemas/inquiry.py`, route checks |
| BR-CRM-004 | A contact must belong to the organization of the inquiry or tender; moving the record to another organization needs a contact of that organization. | `_check_org_and_contact` |
| BR-CRM-005 | A tender with the same number in the same zone and division is refused. | `routes/tenders.py` |
| BR-CRM-006 | Probability is between 0 and 100. | `_check_probability` |
| BR-CRM-007 | A stage moved back needs a reason; a status moved back follows the same take-back rules for R&D. | `check_stage_move` |
| BR-CRM-008 | A quotation is submitted only with at least one line, a value above zero, a Quote Date and a Valid Until not in the past. | `quotation_status.submit` |
| BR-CRM-009 | Approval rank: value or discount above the Partner limit gives Partner (3); above the Director limit gives Director (2); otherwise BD Head (1); up to the auto-approve value with no discount gives none (0). | `quotation_status.approval_rank` |
| BR-CRM-010 | The creator and the submitter of a quotation never approve it. | `_approvers`, `register_transaction(allow_self_approval=False)` |
| BR-CRM-011 | Submit is refused when a needed approval level has nobody who can approve; the message names the setting or grant to fix. | `quotation_status._HINT` |
| BR-CRM-012 | An approved or later quotation cannot be edited by anyone; a new offer is a revision from the same quotation. | `routes/workflow.py` `_update_quotation` |
| BR-CRM-013 | Accepted and Lost cannot be undone, admins included. | `quotation_status.reopen` |
| BR-CRM-014 | Marking a quotation Lost needs a reason. | `quotation_status.mark_lost` |
| BR-CRM-015 | Only an active or in-development product can be quoted. | `QUOTABLE_PRODUCT_STATUSES` |
| BR-CRM-016 | A quotation cannot be revised or deleted while a live historic sales order was raised from it. | `routes/workflow.py` `_ensure_not_ordered` |
| BR-CRM-017 | A requirement is sent to R&D only with a response due date today or later and an active R&D head in the R&D department. | `requirement_movement.validate_request` |
| BR-CRM-018 | If the email to R&D fails, nothing is sent or opened. | `routes/inquiries.py` (rollback, 502) |
| BR-CRM-019 | A Technical Offer used by a quotation cannot be deleted; R&D's own offers are managed by R&D. | `routes/workflow.py` |
| BR-CRM-020 | A Pricing folder document in the Knowledge Hub needs an expiry date. | `services/library.py` `PRICING_EXPIRY_MESSAGE` |
| BR-CRM-021 | Photos on a follow-up must be images. | `routes/activities.py` |
| BR-CRM-022 | In the import file, `org_name` is needed on every row, `org_type` the first time an organization appears, and `contact_name` the first time a new contact mobile appears. A row that repeats an existing organization, contact or `inquiry_ref` updates it instead of duplicating it. | `routes/bulk_import.py` |
| BR-CRM-023 | Role-wise visibility can limit statuses, priorities and organization scope; a role that limits them cannot use the file import. | `routes/bulk_import.py` |

## 4. Non-functional requirements
| ID | Category | Requirement |
|---|---|---|
| NFR-CRM-001 | Security | Every route has a permission and data-scope check; deny by default. Child records (quotations, contacts, documents) check their parent's scope. |
| NFR-CRM-002 | Security | Money fields are blanked in API responses without the Prices & margins grant. |
| NFR-CRM-003 | Security | Document share links are signed, scoped to one file and expire (168 hours by default); the shared-content route accepts no other access. |
| NFR-CRM-004 | Security | Rich text in follow-ups is cleaned on input (only a short tag list, safe links, font size). |
| NFR-CRM-005 | Audit | Create, update, delete, stage moves, quotation status changes and R&D sends are written to the audit log with user and time. |
| NFR-CRM-006 | Usability | Errors give the real reason and the fix; forms are popups; popups close only with Cancel or X; no browser dialogs. |
| NFR-CRM-007 | Usability | Page links use signed record references; lists sort by code ascending by default. |
| NFR-CRM-008 | Performance | Large files upload straight from the browser to SharePoint; the portal streams a file for preview only up to 25 MB. |
| NFR-CRM-009 | Reliability | Create forms use an idempotency key and form drafts, so a double click or a lost page does not create two records. |
| NFR-CRM-010 | Reliability | Every import row runs in its own savepoint; one bad row does not stop the others. |
| NFR-CRM-011 | Compliance | Generated documents (quotation, MOM) are managed Word documents with Word as the primary action. |

## 5. Acceptance criteria
| Requirement | Given | When | Then |
|---|---|---|---|
| FR-CRM-002 | An organization with GST number X exists (even in the recycle bin) | A user saves another organization with X | The save is refused and the message names the holder; for a recycle-bin holder it says to restore it |
| FR-CRM-011 | An inquiry is at Quotation Sent | A user moves the stage back without a reason | 422 "Moving this inquiry back from 'Quotation Sent' to '...' needs a reason - enter why the stage is being reversed." |
| FR-CRM-012 | An inquiry is Closed - Ordered or Closed - Not Ordered | A user sets the status to an open value | The inquiry is open again and its closed date is empty |
| FR-CRM-020 | Approval is on, limits 5,000,000 and 20,000,000, value 6,000,000 | The creator submits | Stages BD Head then Director; Partner is skipped; the creator is not an approver |
| FR-CRM-021 | A quotation is Sent | The user records "Customer accepted" while another quotation of the record is Accepted | 409 naming the other quotation; mark it Lost first |
| FR-CRM-023 | A quotation is Sent and Valid Until is yesterday | The daily job runs (or the list loads) | Status Expired and an event raised |
| FR-CRM-025 | Product is empty | A user clicks Send Technical Requirement to R&D | 422 naming the empty field and telling the user to Edit first |
| FR-CRM-026 | The Customer Requirement text is unchanged since the last send | A user sends again | 409 "R&D already has this Customer Requirement ..." |
| FR-CRM-028 | R&D has one open task on the requirement | BD moves the status back | 409 naming the R&D task count; nothing moves |
| FR-CRM-034 | A CSV with one bad row | The file is imported | Valid rows are saved; the bad row is reported with row number and reason |
| FR-CRM-038 | An inquiry is the source of a project | A user deletes it | 409 "This inquiry can't be deleted: it is linked to project ..." |

## 6. Traceability
| Requirement | Workflow step | Screen / API | Test (file) |
|---|---|---|---|
| FR-CRM-001 to 005 | [Workflows](workflows.md) process 1 | Customer Organizations, `/crm/organizations` | `test_crm.py`, `test_crm_org_scope.py` |
| FR-CRM-006 to 014 | process 2 | Inquiries & Tenders, `/crm/inquiries`, `/crm/tenders` | `test_crm.py`, `test_crm_features.py`, `test_crm_data_scope.py` |
| FR-CRM-015 to 017 | process 4 | Follow Ups sub-tab, `/crm/activities` | `test_crm_activities.py`, `test_crm_activity_attachments.py` |
| FR-CRM-018 to 024 | process 3 | Quotations sub-tab, `/crm/inquiries/{id}/quotations` | `test_crm_quotations.py`, `test_crm_tender_quotations.py`, `test_crm_quotation_rich_terms.py`, `test_crm_quotation_documents.py`, `test_quotation_with_technical_offer.py` |
| FR-CRM-025 to 030 | process 5 | Send Technical Requirement to R&D, Change requirement | `test_crm_tor_no_document.py`, `test_crm_take_back_from_rnd.py` |
| FR-CRM-031 | process 6 | Documents sub-tab, `/crm/documents` | `test_crm_documents.py`, `test_crm_direct_upload.py` |
| FR-CRM-032, 033 | process 7 | Knowledge Hub, `/crm/library` | `test_crm_sales_library.py` |
| FR-CRM-034 | process 8 | Import | `test_crm_org_scope.py` (`test_import_defaults_to_domestic_and_reads_scope_column`, `test_import_rejects_wrong_scope_fields`), `test_crm_erp_edit_scope.py` (`test_non_admin_with_import_grant_can_import`), `test_visibility_crm.py` (`test_bulk_import_refused_for_a_restricted_role_with_the_real_reason`), `test_security_phase2_edit_scope.py`, `test_rnd_bd_query_and_change.py` (bulk-import cases) |
| FR-CRM-035 | process 8 | Export | `test_crm_settings_exports.py` (`test_exports`) |
| FR-CRM-036 | n/a | Reports | `test_crm_reports.py` |
| FR-CRM-037 | all | Bell, Teams | `test_tender_deadline_reminders.py` covers only the 7/3/1-day tender reminder; quotation and R&D events: no test found in the CRM files (R&D events only indirectly in `test_notification_events.py`, `test_rnd_intake.py`; verify) |
| FR-CRM-038 | process 2.2 | Delete | R&D-linked inquiry delete block: `test_cov_crm_quotations_rnd.py` (around line 408); other link blocks (project, historic order): no test found |
| FR-CRM-040 | process 9 | Create Project in Projects | `test_pm_project_create_rules.py` (`test_crm_source_is_saved_and_returned`, `test_crm_source_must_exist_and_be_complete`); `test_sales_order_projects.py` covers historic order projects, not this |

## Open points
- verify: requirement count for tests of FR-CRM-004 (extra addresses), FR-CRM-005 (duplicates), FR-CRM-039 (lists): no dedicated test file found.
- verify: whether the Excel export honours the Prices & margins grant (the export reads `sees_prices`; column list not checked line by line).
- verify: the tour configs listed in the Overview against the current UI after the next CRM UI change (pre-push rule).
- verify: `bulk_import.py` after the inquiry update branch (product lines and follow-up rows, response counts) was read only to the start of the inquiry block.

## Related documents
- [Overview](overview.md) · [Workflows](workflows.md) · [Inputs and outputs](io.md)
- [API reference: crm](../../12-reference/api/crm.md) · [Permissions](../../12-reference/permissions.md) · [Approval types](../../12-reference/approval-types.md) · [Notification events](../../12-reference/notification-events.md)
