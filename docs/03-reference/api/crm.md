# API reference: crm

> **GENERATED FILE. Do not edit by hand.** Source: FastAPI route table (`app.main.app.routes`). Generated on 2026-12-07 from commit 3cdd5ead plus uncommitted changes in the working tree. Regenerate with `python docs/_tools/refresh.py`. To change this file, change the code or the generator.


153 operations. **Access** shows the permission guards found on the route (module, tab, action taken from the guard); `login` means any signed-in user; `none declared` means the guard sits inside the handler.

| Method | Path | Handler | Summary | Access | Request body | Response |
|---|---|---|---|---|---|---|
| GET | `/api/v1/crm/activities` | `list_activities` |  | require_app_access(app_name=crm); login |  | list |
| POST | `/api/v1/crm/activities` | `create_activity` |  | require_app_access(app_name=crm); login | ActivityCreate | ActivityResponse |
| GET | `/api/v1/crm/activities/team-members` | `list_team_members` | (Lookup — any CRM user.) Lightweight internal-user lookup (name + designation) for the MOM | require_app_access(app_name=crm); login |  |  |
| DELETE | `/api/v1/crm/activities/{activity_id}` | `delete_activity` |  | require_app_access(app_name=crm); login |  |  |
| PATCH | `/api/v1/crm/activities/{activity_id}` | `update_activity` |  | require_app_access(app_name=crm); login | ActivityUpdate | ActivityResponse |
| POST | `/api/v1/crm/activities/{activity_id}/attachments` | `upload_activity_attachments` |  | require_app_access(app_name=crm); login | list | ActivityResponse |
| DELETE | `/api/v1/crm/activities/{activity_id}/attachments/{attachment_id}` | `delete_activity_attachment` |  | require_app_access(app_name=crm); login |  | ActivityResponse |
| GET | `/api/v1/crm/activities/{activity_id}/attachments/{attachment_id}/content` | `get_activity_attachment_content` | Raw bytes for in-app preview, fetched via the app-only Graph token — | require_app_access(app_name=crm); login |  |  |
| POST | `/api/v1/crm/activities/{activity_id}/mom-docx` | `export_activity_mom` | One-click MOM export for a single follow-up — no form. Once a Word MoM | require_app_access(app_name=crm); login |  |  |
| POST | `/api/v1/crm/bulk-import` | `bulk_import` |  | require_tab_action(module=crm, subtab=organizations, action=import); login | UploadFile |  |
| GET | `/api/v1/crm/bulk-import/template` | `download_template` |  | require_tab_action(module=crm, subtab=organizations, action=import); login |  |  |
| GET | `/api/v1/crm/dashboard` | `get_crm_dashboard` |  | require_tab_access(module=crm, subtab=dashboard); login |  | CrmDashboardResponse |
| GET | `/api/v1/crm/document-categories` | `list_document_categories` |  | require_app_access(app_name=crm); login |  | list |
| POST | `/api/v1/crm/document-categories` | `create_document_category` |  | require_tab_action(module=crm, subtab=settings, action=edit); login | CrmDocumentCategoryCreate | CrmDocumentCategoryResponse |
| DELETE | `/api/v1/crm/document-categories/{category_id}` | `delete_document_category` | Removes the category from the upload picker. Documents already filed | require_tab_action(module=crm, subtab=settings, action=edit); login |  |  |
| PATCH | `/api/v1/crm/document-categories/{category_id}` | `update_document_category` |  | require_tab_action(module=crm, subtab=settings, action=edit); login | CrmDocumentCategoryUpdate | CrmDocumentCategoryResponse |
| GET | `/api/v1/crm/documents` | `list_documents` |  | require_app_access(app_name=crm); login |  | list |
| POST | `/api/v1/crm/documents` | `upload_documents` |  | require_app_access(app_name=crm); login | Union, int, list, str | list |
| POST | `/api/v1/crm/documents/complete-upload` | `complete_direct_upload` | Records a file the browser finished uploading to SharePoint, after | require_app_access(app_name=crm); login | CrmDocumentCompleteUploadPayload | CrmDocumentResponse |
| POST | `/api/v1/crm/documents/upload-session` | `start_direct_upload` | Large files (up to 100 GB) go straight from the browser to SharePoint | require_app_access(app_name=crm); login | CrmDocumentUploadSessionPayload | CrmDocumentUploadSessionResponse |
| DELETE | `/api/v1/crm/documents/{document_id}` | `delete_document` |  | require_app_access(app_name=crm); login |  |  |
| GET | `/api/v1/crm/documents/{document_id}/content` | `get_document_content` | Raw bytes for in-app viewing (img/pdf tags, or a same-origin download), | login |  |  |
| GET | `/api/v1/crm/documents/{document_id}/download-url` | `get_document_download_url` | Short-lived direct SharePoint link, for files too large to stream | login |  |  |
| POST | `/api/v1/crm/documents/{document_id}/share-with-rnd` | `share_document_with_rnd` | One click: give R&D this inquiry / tender file (it appears in R&D › Requirement › Documen… | require_app_access(app_name=crm); login |  | CrmDocumentResponse |
| GET | `/api/v1/crm/documents/{document_id}/shared-content` | `get_shared_document_content` | Unauthenticated document fetch for recipients with no portal account at | none declared (check the handler body) |  |  |
| GET | `/api/v1/crm/exports/inquiries-tenders` | `export_inquiries_tenders` | One workbook, an Inquiries sheet and a Tenders sheet. | require_app_access(app_name=crm); login; require_tab_action(module=crm, subtab=inquiries_tenders, action=export) |  |  |
| GET | `/api/v1/crm/exports/organizations` | `export_organizations` |  | require_app_access(app_name=crm); login; require_tab_action(module=crm, subtab=organizations, action=export) |  |  |
| GET | `/api/v1/crm/inquiries` | `list_inquiries` |  | require_tab_access(module=crm, subtab=inquiries_tenders); login |  | list |
| POST | `/api/v1/crm/inquiries` | `create_inquiry` |  | require_tab_action(module=crm, subtab=inquiries_tenders, action=create); login | InquiryCreate | InquiryResponse |
| DELETE | `/api/v1/crm/inquiries/{inquiry_id}` | `delete_inquiry` |  | require_tab_access(module=crm, subtab=inquiries_tenders); login |  |  |
| GET | `/api/v1/crm/inquiries/{inquiry_id}` | `get_inquiry` |  | require_tab_access(module=crm, subtab=inquiries_tenders); login |  | InquiryResponse |
| PATCH | `/api/v1/crm/inquiries/{inquiry_id}` | `update_inquiry` |  | require_tab_action(module=crm, subtab=inquiries_tenders, action=edit); login | InquiryUpdate | InquiryResponse |
| GET | `/api/v1/crm/inquiries/{inquiry_id}/audit` | `get_inquiry_audit` |  | require_feature_action(module=crm, tab=inquiries_tenders, feature=timeline, action=view); login |  |  |
| POST | `/api/v1/crm/inquiries/{inquiry_id}/change-requirement` | `change_requirement` | Change requirement on an inquiry R&D already has (the Customer Requirement is locked in E… | require_feature_action(module=crm, tab=inquiries_tenders, feature=send_tor, action=create); login; require_tab_action(module=crm, subtab=inquiries_te… | ChangeRequirementBody | InquiryResponse |
| POST | `/api/v1/crm/inquiries/{inquiry_id}/mom-docx` | `export_inquiry_mom` | Export this inquiry's logged activities as a Minutes-of-Meeting .docx. | require_feature_action(module=crm, tab=inquiries_tenders, feature=followups, action=print); login | MomExportRequest |  |
| POST | `/api/v1/crm/inquiries/{inquiry_id}/mom-pdf` | `export_inquiry_mom_pdf` | Export this inquiry's logged activities as a Minutes-of-Meeting .pdf, | require_feature_action(module=crm, tab=inquiries_tenders, feature=followups, action=print); login | MomExportRequest |  |
| GET | `/api/v1/crm/inquiries/{inquiry_id}/quotation-products/{product_id}/price` | `quotation_product_price` |  | require_feature_action(module=crm, tab=inquiries_tenders, feature=quotations, action=view); login |  |  |
| GET | `/api/v1/crm/inquiries/{inquiry_id}/quotations` | `list_quotations` |  | require_feature_action(module=crm, tab=inquiries_tenders, feature=quotations, action=view); login |  | list |
| POST | `/api/v1/crm/inquiries/{inquiry_id}/quotations` | `create_quotation` |  | require_feature_action(module=crm, tab=inquiries_tenders, feature=quotations, action=create); login | QuotationCreate | QuotationResponse |
| DELETE | `/api/v1/crm/inquiries/{inquiry_id}/quotations/{quot_id}` | `delete_quotation` |  | require_feature_action(module=crm, tab=inquiries_tenders, feature=quotations, action=delete); login |  |  |
| PATCH | `/api/v1/crm/inquiries/{inquiry_id}/quotations/{quot_id}` | `update_quotation` |  | require_feature_action(module=crm, tab=inquiries_tenders, feature=quotations, action=edit); login | QuotationUpdate | QuotationResponse |
| POST | `/api/v1/crm/inquiries/{inquiry_id}/quotations/{quot_id}/accept` | `accept_quotation` |  | require_feature_action(module=crm, tab=inquiries_tenders, feature=quotations, action=edit); login | QuotationActionPayload |  |
| POST | `/api/v1/crm/inquiries/{inquiry_id}/quotations/{quot_id}/approve` | `approve_quotation` |  | require_feature_action(module=crm, tab=inquiries_tenders, feature=quotations, action=approve); login | QuotationActionPayload |  |
| POST | `/api/v1/crm/inquiries/{inquiry_id}/quotations/{quot_id}/lost` | `lost_quotation` |  | require_feature_action(module=crm, tab=inquiries_tenders, feature=quotations, action=edit); login | QuotationActionPayload |  |
| GET | `/api/v1/crm/inquiries/{inquiry_id}/quotations/{quot_id}/pdf` | `download_quotation_pdf` |  | require_feature_action(module=crm, tab=inquiries_tenders, feature=quotations, action=print); login |  |  |
| POST | `/api/v1/crm/inquiries/{inquiry_id}/quotations/{quot_id}/reject` | `reject_quotation` |  | require_feature_action(module=crm, tab=inquiries_tenders, feature=quotations, action=reject); login | QuotationActionPayload |  |
| POST | `/api/v1/crm/inquiries/{inquiry_id}/quotations/{quot_id}/reopen` | `reopen_quotation` |  | require_feature_action(module=crm, tab=inquiries_tenders, feature=quotations, action=edit); login | QuotationActionPayload |  |
| POST | `/api/v1/crm/inquiries/{inquiry_id}/quotations/{quot_id}/return` | `return_quotation` |  | require_feature_action(module=crm, tab=inquiries_tenders, feature=quotations, action=approve); login | QuotationActionPayload |  |
| GET | `/api/v1/crm/inquiries/{inquiry_id}/quotations/{quot_id}/revisions` | `list_quotation_revisions` |  | require_feature_action(module=crm, tab=inquiries_tenders, feature=quotations, action=view); login |  |  |
| POST | `/api/v1/crm/inquiries/{inquiry_id}/quotations/{quot_id}/send` | `send_quotation` |  | require_feature_action(module=crm, tab=inquiries_tenders, feature=quotations, action=edit); login | QuotationActionPayload |  |
| GET | `/api/v1/crm/inquiries/{inquiry_id}/quotations/{quot_id}/status` | `quotation_status` |  | require_feature_action(module=crm, tab=inquiries_tenders, feature=quotations, action=view); login |  |  |
| POST | `/api/v1/crm/inquiries/{inquiry_id}/quotations/{quot_id}/submit` | `submit_quotation` |  | require_feature_action(module=crm, tab=inquiries_tenders, feature=quotations, action=submit); login |  |  |
| GET | `/api/v1/crm/inquiries/{inquiry_id}/quotations/{quot_id}/technical-offer-file` | `download_quotation_technical_offer` |  | require_feature_action(module=crm, tab=inquiries_tenders, feature=quotations, action=print); login |  |  |
| POST | `/api/v1/crm/inquiries/{inquiry_id}/quotations/{quot_id}/withdraw` | `withdraw_quotation` |  | require_feature_action(module=crm, tab=inquiries_tenders, feature=quotations, action=submit); login |  |  |
| GET | `/api/v1/crm/inquiries/{inquiry_id}/requirement-movements` | `list_inquiry_requirement_movements` |  | require_tab_access(module=crm, subtab=inquiries_tenders); login |  |  |
| GET | `/api/v1/crm/inquiries/{inquiry_id}/rnd-requirement` | `get_inquiry_rnd_requirement` |  | require_tab_access(module=crm, subtab=inquiries_tenders); login |  |  |
| GET | `/api/v1/crm/inquiries/{inquiry_id}/spec-revisions` | `list_inquiry_spec_revisions` |  | require_tab_access(module=crm, subtab=inquiries_tenders); login |  |  |
| GET | `/api/v1/crm/inquiries/{inquiry_id}/stages` | `list_inquiry_stages` |  | require_feature_action(module=crm, tab=inquiries_tenders, feature=timeline, action=view); login |  | list |
| POST | `/api/v1/crm/inquiries/{inquiry_id}/stages` | `add_inquiry_stage` |  | require_feature_action(module=crm, tab=inquiries_tenders, feature=stage, action=edit); login | StageLogEntry | StageLogResponse |
| POST | `/api/v1/crm/inquiries/{inquiry_id}/technical-offer-request` | `create_technical_offer_request` |  | require_feature_action(module=crm, tab=inquiries_tenders, feature=send_tor, action=create); login | TechnicalOfferRequestBody | InquiryResponse |
| GET | `/api/v1/crm/inquiries/{inquiry_id}/technical-offers` | `list_inquiry_technical_offers` | Offers a quotation can quote against: R&D's released ones and BD's own uploads (latest fi… | require_tab_access(module=crm, subtab=inquiries_tenders); login |  |  |
| POST | `/api/v1/crm/inquiries/{inquiry_id}/technical-offers` | `upload_inquiry_technical_offer` | Upload BD's own Technical Offer (Word .docx or PDF) on an inquiry. | require_feature_action(module=crm, tab=inquiries_tenders, feature=technical_offer, action=create); login | Union |  |
| GET | `/api/v1/crm/inquiries/{inquiry_id}/technical-offers/{offer_id}/file` | `download_inquiry_technical_offer` | The offer's file (as uploaded). The offer must be on this inquiry and quotable — released… | require_feature_action(module=crm, tab=inquiries_tenders, feature=technical_offer, action=view); login |  |  |
| GET | `/api/v1/crm/library/documents` | `list_documents` |  | require_tab_access(module=crm, subtab=sales_library); login |  | list |
| POST | `/api/v1/crm/library/documents/complete-upload` | `complete_upload` | Records a file the browser finished uploading: a new document (version 1) or a new versio… | require_tab_access(module=crm, subtab=sales_library); login | LibraryCompleteUploadPayload | LibraryDocumentResponse |
| POST | `/api/v1/crm/library/documents/upload-session` | `start_upload` | Large files go straight from the browser to SharePoint in chunks. This opens the session … | require_tab_access(module=crm, subtab=sales_library); login | LibraryUploadSessionPayload | LibraryUploadSessionResponse |
| DELETE | `/api/v1/crm/library/documents/{document_id}` | `delete_document` | Soft delete: the row leaves every list, the SharePoint files stay (an admin can restore f… | require_tab_access(module=crm, subtab=sales_library); login |  |  |
| GET | `/api/v1/crm/library/documents/{document_id}` | `get_document` |  | require_tab_access(module=crm, subtab=sales_library); login |  | LibraryDocumentResponse |
| PATCH | `/api/v1/crm/library/documents/{document_id}` | `update_document` |  | require_tab_action(module=crm, subtab=sales_library, action=edit); login | LibraryDocumentPatch | LibraryDocumentResponse |
| GET | `/api/v1/crm/library/documents/{document_id}/content` | `document_content` | File bytes through the portal for the in-app preview (pdf / image). Larger files use down… | require_tab_access(module=crm, subtab=sales_library); login |  |  |
| GET | `/api/v1/crm/library/documents/{document_id}/download-url` | `document_download_url` | Short-lived direct SharePoint link (about an hour) — works for files of any size; authori… | require_tab_access(module=crm, subtab=sales_library); login |  |  |
| DELETE | `/api/v1/crm/library/documents/{document_id}/favorite` | `remove_favorite` |  | require_tab_access(module=crm, subtab=sales_library); login |  |  |
| POST | `/api/v1/crm/library/documents/{document_id}/favorite` | `add_favorite` |  | require_tab_access(module=crm, subtab=sales_library); login |  |  |
| POST | `/api/v1/crm/library/documents/{document_id}/share` | `share_document` | Tells colleagues about a file (bell). Only people who can open it are notified; the rest … | require_tab_access(module=crm, subtab=sales_library); login | LibrarySharePayload |  |
| GET | `/api/v1/crm/library/folders` | `list_folders` |  | require_tab_access(module=crm, subtab=sales_library); login |  | list |
| POST | `/api/v1/crm/library/folders` | `create_folder` |  | require_tab_action(module=crm, subtab=sales_library, action=create); login | LibraryFolderCreate | LibraryFolderResponse |
| DELETE | `/api/v1/crm/library/folders/{folder_id}` | `delete_folder` |  | require_tab_access(module=crm, subtab=sales_library); login |  |  |
| PATCH | `/api/v1/crm/library/folders/{folder_id}` | `update_folder` |  | require_tab_action(module=crm, subtab=sales_library, action=edit); login | LibraryFolderUpdate | LibraryFolderResponse |
| GET | `/api/v1/crm/library/pickers/organizations` | `picker_organizations` |  | require_tab_access(module=crm, subtab=sales_library); login |  | list |
| GET | `/api/v1/crm/library/pickers/products` | `picker_products` |  | require_tab_access(module=crm, subtab=sales_library); login |  | list |
| GET | `/api/v1/crm/library/pickers/projects` | `picker_projects` |  | require_tab_access(module=crm, subtab=sales_library); login |  | list |
| GET | `/api/v1/crm/library/products/{product_id}/resources` | `product_resources` |  | require_tab_access(module=crm, subtab=sales_library); login |  | list |
| GET | `/api/v1/crm/library/summary` | `library_summary` |  | require_tab_access(module=crm, subtab=sales_library); login |  | LibrarySummaryResponse |
| GET | `/api/v1/crm/opportunity/forecast` | `forecast` |  | require_tab_access(module=crm, subtab=dashboard); login |  |  |
| GET | `/api/v1/crm/opportunity/meta` | `opportunity_meta` |  | require_view_any; login |  |  |
| GET | `/api/v1/crm/opportunity/win-loss` | `win_loss` |  | require_tab_access(module=crm, subtab=dashboard); login |  |  |
| GET | `/api/v1/crm/organizations` | `list_organizations` |  | require_any_app_access(app_names=crm\|accounts); login |  | list |
| POST | `/api/v1/crm/organizations` | `create_organization` |  | require_tab_action(module=crm, subtab=organizations, action=create); login | OrganizationCreate | OrganizationResponse |
| GET | `/api/v1/crm/organizations/contacts/all` | `list_all_org_contacts` | Bulk fetch for list views (e.g. Activities) that need to resolve many | require_view_any; login |  | list |
| GET | `/api/v1/crm/organizations/duplicates` | `list_duplicate_organizations` | Read-only report of organizations that share the same name (case-insensitive) | require_tab_action(module=crm, subtab=organizations, action=edit); login |  |  |
| GET | `/api/v1/crm/organizations/search-name` | `search_organization_name` |  | require_app_access(app_name=crm); login |  |  |
| DELETE | `/api/v1/crm/organizations/{org_id}` | `delete_organization` | Soft delete an organization and everything under it — Inquiries, Tenders and | require_tab_access(module=crm, subtab=organizations); login |  |  |
| GET | `/api/v1/crm/organizations/{org_id}` | `get_organization` |  | require_view_any; login |  | OrganizationResponse |
| PATCH | `/api/v1/crm/organizations/{org_id}` | `update_organization` |  | require_tab_action(module=crm, subtab=organizations, action=edit); login | OrganizationUpdate | OrganizationResponse |
| GET | `/api/v1/crm/organizations/{org_id}/audit` | `get_organization_audit` |  | require_feature_action(module=crm, tab=organizations, feature=audit_trail, action=view); login |  |  |
| GET | `/api/v1/crm/organizations/{org_id}/contacts` | `list_org_contacts` |  | require_view_any; login |  | list |
| POST | `/api/v1/crm/organizations/{org_id}/contacts` | `create_org_contact` |  | require_app_access(app_name=crm); login | OrgContactCreate | OrgContactResponse |
| DELETE | `/api/v1/crm/organizations/{org_id}/contacts/{contact_id}` | `delete_org_contact` |  | require_feature_action(module=crm, tab=organizations, feature=contacts, action=delete); login |  |  |
| PATCH | `/api/v1/crm/organizations/{org_id}/contacts/{contact_id}` | `update_org_contact` |  | require_feature_action(module=crm, tab=organizations, feature=contacts, action=edit); login | OrgContactUpdate | OrgContactResponse |
| GET | `/api/v1/crm/organizations/{org_id}/detail` | `get_organization_detail` |  | require_tab_access(module=crm, subtab=organizations); login |  | OrganizationDetailResponse |
| GET | `/api/v1/crm/past-quotations` | `list_past_quotations` | Recent quotations across every live inquiry and tender in the user's CRM data scope — | require_feature_action(module=crm, tab=inquiries_tenders, feature=quotations, action=view); login |  | list |
| GET | `/api/v1/crm/payment-terms` | `list_payment_terms` |  | require_app_access(app_name=crm); login |  | list |
| POST | `/api/v1/crm/payment-terms` | `create_payment_term` |  | require_tab_action(module=crm, subtab=settings, action=edit); login | PaymentTermCreate | PaymentTermResponse |
| DELETE | `/api/v1/crm/payment-terms/{term_id}` | `delete_payment_term` |  | require_tab_action(module=crm, subtab=settings, action=edit); login |  |  |
| PATCH | `/api/v1/crm/payment-terms/{term_id}` | `update_payment_term` |  | require_tab_action(module=crm, subtab=settings, action=edit); login | PaymentTermUpdate | PaymentTermResponse |
| GET | `/api/v1/crm/product-categories` | `list_product_categories` |  | require_app_access(app_name=crm); login |  | list |
| POST | `/api/v1/crm/product-categories` | `create_product_category` |  | require_tab_action(module=crm, subtab=settings, action=edit); login | ProductCategoryCreate | ProductCategoryResponse |
| DELETE | `/api/v1/crm/product-categories/{category_id}` | `delete_product_category` |  | require_tab_action(module=crm, subtab=settings, action=edit); login |  |  |
| PATCH | `/api/v1/crm/product-categories/{category_id}` | `update_product_category` |  | require_tab_action(module=crm, subtab=settings, action=edit); login | ProductCategoryUpdate | ProductCategoryResponse |
| GET | `/api/v1/crm/products` | `list_products` |  | require_app_access(app_name=crm); login |  | list |
| POST | `/api/v1/crm/products` | `create_product` |  | require_tab_action(module=crm, subtab=settings, action=edit); login | ProductCreate | ProductResponse |
| DELETE | `/api/v1/crm/products/{product_id}` | `delete_product` |  | require_tab_action(module=crm, subtab=settings, action=edit); login |  |  |
| PATCH | `/api/v1/crm/products/{product_id}` | `update_product` |  | require_tab_action(module=crm, subtab=settings, action=edit); login | ProductUpdate | ProductResponse |
| GET | `/api/v1/crm/quotation-products` | `list_quotation_products` | Product master choices for the quotation line editor: active and in-development | require_feature_action(module=crm, tab=inquiries_tenders, feature=quotations, action=view); login |  |  |
| GET | `/api/v1/crm/quotations/{quot_id}` | `quotation_link` | Link target (approval inbox / notifications): which inquiry or tender the quotation is on | require_feature_action(module=crm, tab=inquiries_tenders, feature=quotations, action=view); login |  |  |
| GET | `/api/v1/crm/rnd-requests/assignees` | `list_rnd_assignees` | (Lookup for the Technical Offer Request picker — any CRM user; sending the | require_app_access(app_name=crm); login |  |  |
| POST | `/api/v1/crm/rnd-requests/{request_id}/queries/{query_id}/answer` | `answer_rnd_query` | "Reply to R&D": BD answers R&D's question on the SAME request (no re-send, no new revisio… | require_feature_action(module=crm, tab=inquiries_tenders, feature=send_tor, action=create); login | Union |  |
| DELETE | `/api/v1/crm/technical-offers/{offer_id}` | `delete_bd_technical_offer` | Delete BD's own offer — refused while a quotation uses it (AC-32). R&D's offers are R&D's… | require_feature_action(module=crm, tab=inquiries_tenders, feature=technical_offer, action=delete); login |  |  |
| GET | `/api/v1/crm/tenders` | `list_tenders` |  | require_tab_access(module=crm, subtab=inquiries_tenders); login |  | list |
| POST | `/api/v1/crm/tenders` | `create_tender` |  | require_tab_action(module=crm, subtab=inquiries_tenders, action=create); login | TenderCreate | TenderResponse |
| DELETE | `/api/v1/crm/tenders/{tender_id}` | `delete_tender` |  | require_tab_access(module=crm, subtab=inquiries_tenders); login |  |  |
| GET | `/api/v1/crm/tenders/{tender_id}` | `get_tender` |  | require_tab_access(module=crm, subtab=inquiries_tenders); login |  | TenderResponse |
| PATCH | `/api/v1/crm/tenders/{tender_id}` | `update_tender` |  | require_tab_action(module=crm, subtab=inquiries_tenders, action=edit); login | TenderUpdate | TenderResponse |
| GET | `/api/v1/crm/tenders/{tender_id}/audit` | `get_tender_audit` |  | require_feature_action(module=crm, tab=inquiries_tenders, feature=timeline, action=view); login |  |  |
| POST | `/api/v1/crm/tenders/{tender_id}/mom-docx` | `export_tender_mom` | Export this tender's logged activities as a Minutes-of-Meeting .docx. | require_feature_action(module=crm, tab=inquiries_tenders, feature=followups, action=print); login | MomExportRequest |  |
| POST | `/api/v1/crm/tenders/{tender_id}/mom-pdf` | `export_tender_mom_pdf` | Export this tender's logged activities as a Minutes-of-Meeting .pdf, | require_feature_action(module=crm, tab=inquiries_tenders, feature=followups, action=print); login | MomExportRequest |  |
| GET | `/api/v1/crm/tenders/{tender_id}/quotation-products/{product_id}/price` | `tender_quotation_product_price` |  | require_feature_action(module=crm, tab=inquiries_tenders, feature=quotations, action=view); login |  |  |
| GET | `/api/v1/crm/tenders/{tender_id}/quotations` | `list_tender_quotations` |  | require_feature_action(module=crm, tab=inquiries_tenders, feature=quotations, action=view); login |  | list |
| POST | `/api/v1/crm/tenders/{tender_id}/quotations` | `create_tender_quotation` |  | require_feature_action(module=crm, tab=inquiries_tenders, feature=quotations, action=create); login | QuotationCreate | QuotationResponse |
| DELETE | `/api/v1/crm/tenders/{tender_id}/quotations/{quot_id}` | `delete_tender_quotation` |  | require_feature_action(module=crm, tab=inquiries_tenders, feature=quotations, action=delete); login |  |  |
| PATCH | `/api/v1/crm/tenders/{tender_id}/quotations/{quot_id}` | `update_tender_quotation` |  | require_feature_action(module=crm, tab=inquiries_tenders, feature=quotations, action=edit); login | QuotationUpdate | QuotationResponse |
| POST | `/api/v1/crm/tenders/{tender_id}/quotations/{quot_id}/accept` | `accept_tender_quotation` |  | require_feature_action(module=crm, tab=inquiries_tenders, feature=quotations, action=edit); login | QuotationActionPayload |  |
| POST | `/api/v1/crm/tenders/{tender_id}/quotations/{quot_id}/approve` | `approve_tender_quotation` |  | require_feature_action(module=crm, tab=inquiries_tenders, feature=quotations, action=approve); login | QuotationActionPayload |  |
| POST | `/api/v1/crm/tenders/{tender_id}/quotations/{quot_id}/lost` | `lost_tender_quotation` |  | require_feature_action(module=crm, tab=inquiries_tenders, feature=quotations, action=edit); login | QuotationActionPayload |  |
| GET | `/api/v1/crm/tenders/{tender_id}/quotations/{quot_id}/pdf` | `download_tender_quotation_pdf` |  | require_feature_action(module=crm, tab=inquiries_tenders, feature=quotations, action=print); login |  |  |
| POST | `/api/v1/crm/tenders/{tender_id}/quotations/{quot_id}/reject` | `reject_tender_quotation` |  | require_feature_action(module=crm, tab=inquiries_tenders, feature=quotations, action=reject); login | QuotationActionPayload |  |
| POST | `/api/v1/crm/tenders/{tender_id}/quotations/{quot_id}/reopen` | `reopen_tender_quotation` |  | require_feature_action(module=crm, tab=inquiries_tenders, feature=quotations, action=edit); login | QuotationActionPayload |  |
| POST | `/api/v1/crm/tenders/{tender_id}/quotations/{quot_id}/return` | `return_tender_quotation` |  | require_feature_action(module=crm, tab=inquiries_tenders, feature=quotations, action=approve); login | QuotationActionPayload |  |
| GET | `/api/v1/crm/tenders/{tender_id}/quotations/{quot_id}/revisions` | `list_tender_quotation_revisions` |  | require_feature_action(module=crm, tab=inquiries_tenders, feature=quotations, action=view); login |  |  |
| POST | `/api/v1/crm/tenders/{tender_id}/quotations/{quot_id}/send` | `send_tender_quotation` |  | require_feature_action(module=crm, tab=inquiries_tenders, feature=quotations, action=edit); login | QuotationActionPayload |  |
| GET | `/api/v1/crm/tenders/{tender_id}/quotations/{quot_id}/status` | `tender_quotation_status` |  | require_feature_action(module=crm, tab=inquiries_tenders, feature=quotations, action=view); login |  |  |
| POST | `/api/v1/crm/tenders/{tender_id}/quotations/{quot_id}/submit` | `submit_tender_quotation` |  | require_feature_action(module=crm, tab=inquiries_tenders, feature=quotations, action=submit); login |  |  |
| GET | `/api/v1/crm/tenders/{tender_id}/quotations/{quot_id}/technical-offer-file` | `download_tender_quotation_technical_offer` |  | require_feature_action(module=crm, tab=inquiries_tenders, feature=quotations, action=print); login |  |  |
| POST | `/api/v1/crm/tenders/{tender_id}/quotations/{quot_id}/withdraw` | `withdraw_tender_quotation` |  | require_feature_action(module=crm, tab=inquiries_tenders, feature=quotations, action=submit); login |  |  |
| GET | `/api/v1/crm/tenders/{tender_id}/requirement-movements` | `list_tender_requirement_movements` |  | require_tab_access(module=crm, subtab=inquiries_tenders); login |  |  |
| GET | `/api/v1/crm/tenders/{tender_id}/rnd-requirement` | `get_tender_rnd_requirement` |  | require_tab_access(module=crm, subtab=inquiries_tenders); login |  |  |
| GET | `/api/v1/crm/tenders/{tender_id}/spec-revisions` | `list_tender_spec_revisions` |  | require_tab_access(module=crm, subtab=inquiries_tenders); login |  |  |
| GET | `/api/v1/crm/tenders/{tender_id}/stages` | `list_tender_stages` |  | require_feature_action(module=crm, tab=inquiries_tenders, feature=timeline, action=view); login |  | list |
| POST | `/api/v1/crm/tenders/{tender_id}/stages` | `add_tender_stage` |  | require_feature_action(module=crm, tab=inquiries_tenders, feature=stage, action=edit); login | StageLogEntry | StageLogResponse |
| POST | `/api/v1/crm/tenders/{tender_id}/technical-offer-request` | `create_technical_offer_request` |  | require_feature_action(module=crm, tab=inquiries_tenders, feature=send_tor, action=create); login | TechnicalOfferRequestBody | TenderResponse |
| GET | `/api/v1/crm/tenders/{tender_id}/technical-offers` | `list_tender_technical_offers` |  | require_tab_access(module=crm, subtab=inquiries_tenders); login |  |  |
| POST | `/api/v1/crm/tenders/{tender_id}/technical-offers` | `upload_tender_technical_offer` | Upload BD's own Technical Offer (Word .docx or PDF) on a tender. | require_feature_action(module=crm, tab=inquiries_tenders, feature=technical_offer, action=create); login | Union |  |
| GET | `/api/v1/crm/tenders/{tender_id}/technical-offers/{offer_id}/file` | `download_tender_technical_offer` |  | require_feature_action(module=crm, tab=inquiries_tenders, feature=technical_offer, action=view); login |  |  |
