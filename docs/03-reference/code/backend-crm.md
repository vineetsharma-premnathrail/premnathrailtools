# Code reference (backend): crm

> **GENERATED FILE. Do not edit by hand.** Source: Python source parsed with `ast` (no code is executed). Generated on 2026-12-08 from commit 9d964419 plus uncommitted changes in the working tree. Regenerate with `python docs/_tools/refresh.py`. To change this file, change the code or the generator.


Public classes and functions with the first line of their docstring. Private names (leading `_`) are counted, not listed.

### `app/modules/crm/access.py`

CRM tab gates (Permission Matrix: crm:<tab>:<action>).

- `tab_for(related_module: str \| None)`: CRM tab a child record belongs to, from its related_module.
- `ensure(user: User, tab: str, action: str)`: 
- `ensure_view_any(user: User, tabs: tuple[str, ...]=(ORGS, INQ))`: 
- `require_view_any(*tabs: str)`: Dependency: user can view at least one of `tabs` (default Organizations / Inquiries & Tenders).
- `parent_record(db: Session, related_module: str \| None, related_id: int \| None)`: The inquiry / tender / organization a child record hangs off (None if unknown).
- `ensure_parent_in_scope(db: Session, user: User, related_module: str \| None, related_id: int \| None)`: 403 when the inquiry / tender / organization a child belongs to is outside the user's CRM data scop…
- `ensure_can_attach(db: Session, user: User, related_module: str \| None, related_id: int \| None)`: Uploading a file onto an inquiry / tender is changing it: the CRM Edit
- `ensure_activity_in_scope(db: Session, user: User, activity: Activity)`: A follow-up is open to whoever its own scope covers (creator / assignee …)
- `activity_scope_filter(db: Session, user: User)`: SQL filter for follow-up lists / counts (None = no restriction): the
- `apply_activity_scope(query, db: Session, user: User)`: 
- `ensure_child_action(user: User, related_module: str \| None, feature: str, action: str, org_action: str)`: Inquiry / tender child -> `crm:inquiries_tenders.<feature>:<action>`;
- `can_child_view(user: User, related_module: str \| None, feature: str)`: 
- `can_change_quotation(db: Session, user: User, quot, inquiry)`: Who may revise / submit / send / record the outcome of a quotation: its
- `ensure_can_change_quotation(db: Session, user: User, quot, inquiry, verb: str)`: 403 with the reason when can_change_quotation is False.
- `ensure_own(user: User, record, what: str)`: The company-wide "delete only what you created" rule, without the tab
- `sees_prices(user: User)`: 
- `sees_quotation_prices(user: User)`: Quotation prices: the Prices switch, or whoever prices / releases
- `blank(obj, fields: tuple[str, ...])`: Set `fields` to None on a response object / dict (never on a DB row).
- `drop_money_updates(user: User, updates: dict, fields: tuple[str, ...])`: A user who can't see the money fields gets them blanked in responses —
- `mask_revision_changes(user: User, revisions: list[dict], fields: tuple[str, ...])`: Blank old / new values of money fields in a revision-history list.
- `can_open_record(db: Session, record)`: notify_event can_open: the member's CRM data scope covers this inquiry /
- `can_open_activity(db: Session, activity: Activity)`: notify_event can_open for a follow-up (its own scope or its parent's).
- _4 private name(s) not listed_

### `app/modules/crm/models/activity.py`

- class `Activity(Base, TimestampMixin, SoftDeleteMixin)`: 

### `app/modules/crm/models/activity_attachment.py`

- class `ActivityAttachment(Base, TimestampMixin)`: A photo/file uploaded against a CRM Activity, stored in SharePoint (only

### `app/modules/crm/models/document.py`

- class `CrmDocument(Base, TimestampMixin, SoftDeleteMixin)`: A file uploaded against an Inquiry/Tender, stored in SharePoint (only the

### `app/modules/crm/models/document_category.py`

- class `CrmDocumentCategory(Base, TimestampMixin, SoftDeleteMixin)`: Categories a user picks when uploading a Client / Internal document on

### `app/modules/crm/models/inquiry.py`

- class `Inquiry(Base, TimestampMixin, SoftDeleteMixin)`: 
- class `InquiryLineItem(Base)`: 
- class `Quotation(Base)`: 
- class `QuotationLineItem(Base)`: 

### `app/modules/crm/models/library.py`

- class `LibraryFolder(Base, TimestampMixin, SoftDeleteMixin)`: Knowledge Hub folder (nested). parent_id NULL = root folder.
- class `LibraryDocument(Base, TimestampMixin, SoftDeleteMixin)`: A library document. The bytes live in SharePoint, one row per version in LibraryDocumentVersion.
- class `LibraryDocumentVersion(Base, TimestampMixin)`: 
- class `LibraryDocumentLink(Base, TimestampMixin)`: One document, many links (never copies). link_type in product / project / organization;
- class `LibraryFavorite(Base)`: 

### `app/modules/crm/models/organization.py`

- class `Organization(Base, TimestampMixin, SoftDeleteMixin)`: 
- class `OrgContact(Base)`: 
- class `OrgAddress(Base, TimestampMixin)`: One extra address of a customer — a ship-to / consignee (Railway depot,

### `app/modules/crm/models/payment_term.py`

- class `PaymentTerm(Base, TimestampMixin, SoftDeleteMixin)`: Company-wide standard payment-terms catalog, selectable on a Quotation

### `app/modules/crm/models/product.py`

- class `Product(Base, TimestampMixin, SoftDeleteMixin)`: Company-wide product/model catalog used to prefill quotation line items.

### `app/modules/crm/models/product_category.py`

- class `ProductCategory(Base, TimestampMixin, SoftDeleteMixin)`: Growing catalog of product categories — seeded from the initial fixed

### `app/modules/crm/models/requirement_comment.py`

- class `CrmRequirementComment(Base, TimestampMixin)`: One message in the Discussion thread of a requirement sent to R&D

### `app/modules/crm/models/rnd_request.py`

- class `CrmRndRequest(Base, TimestampMixin)`: The CRM ↔ R&D channel for one "Send Technical Requirement to R&D".
- class `CrmRndRequestQuery(Base)`: One question R&D put to BD about a requirement (Inquiry / Tender).

### `app/modules/crm/models/stage_log.py`

- class `CrmStageLog(Base)`: 

### `app/modules/crm/models/tender.py`

- class `Tender(Base, TimestampMixin, SoftDeleteMixin)`: 

### `app/modules/crm/reporting.py`

CRM reports (CRM › Reports tab) for the shared reports framework

- `load_lead_rows(ctx: Any, window: Any=None)`: Dataset `lead`: every live inquiry in the viewer's scope (the engine applies
- `load_quotation_rows(ctx: Any, window: Any=None)`: Dataset `quotation`: quotations of scoped live inquiries only.
- `register_datasets()`: 
- `register_reports()`: Explorer reports: the "Show data" records popup and the Detailed data tab use them.
- `register_crm_dashboard()`: 
- _17 private name(s) not listed_

### `app/modules/crm/reports/mom_docx.py`

DOCX builder for the CRM "Minutes of Meeting" export.

- `strip_html(html: str \| None)`: Plain text from the rich-text editor's HTML — just enough to drop
- `list_items(html: str \| None)`: Text of each <li> in a rich-text numbered/bulleted list, in order.
- `mom_rows_from_activity(remarks: str \| None, action_plan: str \| None, responsibility: str \| None, target: s…`: One MOM row per numbered/bulleted point shared between Observation
- `build_mom_docx(ctx: Mapping[str, Any])`: Build the MOM .docx from a plain-dict context.
- _9 private name(s) not listed_

### `app/modules/crm/reports/mom_pdf.py`

PDF builder for the CRM "Minutes of Meeting" export.

- `build_mom_pdf(ctx: Mapping[str, Any])`: Build the MOM .pdf from the same plain-dict context used by build_mom_docx.
- _1 private name(s) not listed_

### `app/modules/crm/reports/quotation_docx.py`

DOCX builder for the CRM Quotation — the same layout as quotation_pdf.py,

- `build_quotation_docx(ctx: Mapping[str, Any])`: Same ctx keys as quotation_pdf.build_quotation_pdf.
- _4 private name(s) not listed_

### `app/modules/crm/reports/quotation_pdf.py`

PDF builder for the CRM "Quotation" export.

- `build_quotation_pdf(ctx: Mapping[str, Any])`: Build a quotation PDF from a plain dict context.
- `rich_terms_blocks(ctx: Mapping[str, Any])`: The rich-text Terms & Conditions as printable blocks (empty when the quotation has none).
- _21 private name(s) not listed_

### `app/modules/crm/reports/technical_offer_docx.py`

DOCX builder for the CRM "Technical Offer Request" — the document emailed

- `add_footer_banner(section: Any, image_bytes: bytes)`: The footer banner as an INLINE picture, full page width, sitting on the
- `build_technical_offer_docx(ctx: Mapping[str, Any])`: Build the numbered-section "Technical Offer" .docx from a plain dict context.
- _6 private name(s) not listed_

### `app/modules/crm/reports/technical_offer_pdf.py`

PDF builder for the CRM "Technical Offer Request" — replaces the earlier

- `build_technical_offer_pdf(ctx: Mapping[str, Any])`: Build the Technical Offer PDF from a plain dict context.
- _3 private name(s) not listed_

### `app/modules/crm/routes/activities.py`

- `async list_team_members(db: Session=Depends(get_db), _user: User=Depends(require_app_access('crm')))`: (Lookup — any CRM user.) Lightweight internal-user lookup (name + designation) for the MOM
- `async list_activities(search: str \| None=None, status: str \| None=None, org_id: int \| None=None, related_m…`: 
- `async create_activity(payload: ActivityCreate, db: Session=Depends(get_db), user: User=Depends(require_app_ac…`: 
- `async update_activity(activity_id: int, payload: ActivityUpdate, db: Session=Depends(get_db), user: User=Depe…`: 
- `async upload_activity_attachments(activity_id: int, files: list[UploadFile]=File(...), db: Session=Depends(ge…`: 
- `async get_activity_attachment_content(activity_id: int, attachment_id: int, db: Session=Depends(get_db), _use…`: Raw bytes for in-app preview, fetched via the app-only Graph token —
- `async delete_activity_attachment(activity_id: int, attachment_id: int, db: Session=Depends(get_db), user: Use…`: 
- `async delete_activity(activity_id: int, db: Session=Depends(get_db), user: User=Depends(require_app_access('c…`: 
- `async export_activity_mom(activity_id: int, db: Session=Depends(get_db), _user: User=Depends(require_app_acce…`: One-click MOM export for a single follow-up — no form. Once a Word MoM
- _4 private name(s) not listed_

### `app/modules/crm/routes/bulk_import.py`

One-CSV bulk import for CRM data — lets whoever holds CRM › Customer

- `async download_template(_user: User=Depends(require_tab_action('crm', 'organizations', 'import')))`: 
- `async bulk_import(file: UploadFile=File(...), db: Session=Depends(get_db), user: User=Depends(require_tab_act…`: 
- _4 private name(s) not listed_

### `app/modules/crm/routes/dashboard.py`

- `async get_crm_dashboard(db: Session=Depends(get_db), _user: User=Depends(require_tab_access('crm', 'dashboard…`: 

### `app/modules/crm/routes/document_categories.py`

- `async list_document_categories(db: Session=Depends(get_db), _user: User=Depends(require_app_access('crm')))`: 
- `async create_document_category(payload: CrmDocumentCategoryCreate, db: Session=Depends(get_db), user: User=De…`: 
- `async update_document_category(category_id: int, payload: CrmDocumentCategoryUpdate, db: Session=Depends(get_…`: 
- `async delete_document_category(category_id: int, db: Session=Depends(get_db), _user: User=Depends(require_tab…`: Removes the category from the upload picker. Documents already filed
- _4 private name(s) not listed_

### `app/modules/crm/routes/documents.py`

- `async list_documents(related_module: str, related_id: int, related_sub_module: str \| None=None, related_sub_…`: 
- `async upload_documents(related_module: str=Form(...), related_id: int=Form(...), folder_type: str=Form(...), …`: 
- `async start_direct_upload(payload: CrmDocumentUploadSessionPayload, db: Session=Depends(get_db), user: User=D…`: Large files (up to 100 GB) go straight from the browser to SharePoint
- `async complete_direct_upload(payload: CrmDocumentCompleteUploadPayload, db: Session=Depends(get_db), user: Us…`: Records a file the browser finished uploading to SharePoint, after
- `async get_document_download_url(document_id: int, db: Session=Depends(get_db), user: User=Depends(get_current…`: Short-lived direct SharePoint link, for files too large to stream
- `async get_shared_document_content(document_id: int, token: str, db: Session=Depends(get_db))`: Unauthenticated document fetch for recipients with no portal account at
- `async get_document_content(document_id: int, db: Session=Depends(get_db), user: User=Depends(get_current_user…`: Raw bytes for in-app viewing (img/pdf tags, or a same-origin download),
- `async share_document_with_rnd(document_id: int, db: Session=Depends(get_db), user: User=Depends(require_app_a…`: One click: give R&D this inquiry / tender file (it appears in R&D › Requirement › Documents
- `async delete_document(document_id: int, db: Session=Depends(get_db), user: User=Depends(require_app_access('c…`: 
- _3 private name(s) not listed_

### `app/modules/crm/routes/exports.py`

CRM Excel exports for the Organizations and Inquiries & Tenders lists.

- `export_organizations(search: str \| None=Query(None), ids: str \| None=Query(None, description='Comma-separat…`: 
- `export_inquiries_tenders(search: str \| None=Query(None), type: str=Query('all', description='all \| inquiry …`: One workbook, an Inquiries sheet and a Tenders sheet.
- _3 private name(s) not listed_

### `app/modules/crm/routes/inquiries.py`

- `async list_inquiries(search: str \| None=None, status: str \| None=None, org_id: int \| None=None, skip: int=…`: 
- `async create_inquiry(payload: InquiryCreate, background_tasks: BackgroundTasks, db: Session=Depends(get_db), …`: 
- `async get_inquiry(inquiry_id: int, db: Session=Depends(get_db), _user: User=Depends(require_tab_access('crm',…`: 
- `async update_inquiry(inquiry_id: int, payload: InquiryUpdate, db: Session=Depends(get_db), user: User=Depends…`: 
- `async delete_inquiry(inquiry_id: int, db: Session=Depends(get_db), user: User=Depends(require_tab_access('crm…`: 
- `async get_inquiry_audit(inquiry_id: int, db: Session=Depends(get_db), _user: User=Depends(require_feature_act…`: 
- `async create_technical_offer_request(inquiry_id: int, body: TechnicalOfferRequestBody=TechnicalOfferRequestBo…`: 
- `async change_requirement(inquiry_id: int, body: ChangeRequirementBody, db: Session=Depends(get_db), user: Use…`: Change requirement on an inquiry R&D already has (the Customer Requirement is locked in Edit).
- `async list_inquiry_requirement_movements(inquiry_id: int, db: Session=Depends(get_db), _user: User=Depends(re…`: 
- `async list_inquiry_spec_revisions(inquiry_id: int, requirement_only: bool=False, db: Session=Depends(get_db),…`: 
- `async list_inquiry_stages(inquiry_id: int, db: Session=Depends(get_db), _user: User=Depends(require_feature_a…`: 
- `async add_inquiry_stage(inquiry_id: int, payload: StageLogEntry, db: Session=Depends(get_db), user: User=Depe…`: 
- `async export_inquiry_mom(inquiry_id: int, payload: MomExportRequest, db: Session=Depends(get_db), _user: User…`: Export this inquiry's logged activities as a Minutes-of-Meeting .docx.
- `async export_inquiry_mom_pdf(inquiry_id: int, payload: MomExportRequest, db: Session=Depends(get_db), _user: …`: Export this inquiry's logged activities as a Minutes-of-Meeting .pdf,
- _11 private name(s) not listed_

### `app/modules/crm/routes/library.py`

CRM › Knowledge Hub: nested folders, documents with versions (files live in SharePoint), links to

- `async library_summary(db: Session=Depends(get_db), user: User=Depends(_VIEW))`: 
- `async list_folders(db: Session=Depends(get_db), user: User=Depends(_VIEW))`: 
- `async create_folder(payload: LibraryFolderCreate, db: Session=Depends(get_db), user: User=Depends(_CREATE))`: 
- `async update_folder(folder_id: int, payload: LibraryFolderUpdate, db: Session=Depends(get_db), user: User=Dep…`: 
- `async delete_folder(folder_id: int, db: Session=Depends(get_db), user: User=Depends(_VIEW))`: 
- `async list_documents(folder_id: int \| None=None, q: str \| None=None, file_kind: str \| None=None, product_i…`: 
- `async get_document(document_id: int, db: Session=Depends(get_db), user: User=Depends(_VIEW))`: 
- `async start_upload(payload: LibraryUploadSessionPayload, db: Session=Depends(get_db), user: User=Depends(_VIE…`: Large files go straight from the browser to SharePoint in chunks. This opens the session and signs …
- `async complete_upload(payload: LibraryCompleteUploadPayload, db: Session=Depends(get_db), user: User=Depends(…`: Records a file the browser finished uploading: a new document (version 1) or a new version of one.
- `async update_document(document_id: int, payload: LibraryDocumentPatch, db: Session=Depends(get_db), user: Use…`: 
- `async delete_document(document_id: int, db: Session=Depends(get_db), user: User=Depends(_VIEW))`: Soft delete: the row leaves every list, the SharePoint files stay (an admin can restore from the da…
- `async document_download_url(document_id: int, version_no: int \| None=None, db: Session=Depends(get_db), user…`: Short-lived direct SharePoint link (about an hour) — works for files of any size; authorised here f…
- `async document_content(document_id: int, version_no: int \| None=None, db: Session=Depends(get_db), user: Use…`: File bytes through the portal for the in-app preview (pdf / image). Larger files use download-url i…
- `async add_favorite(document_id: int, db: Session=Depends(get_db), user: User=Depends(_VIEW))`: 
- `async remove_favorite(document_id: int, db: Session=Depends(get_db), user: User=Depends(_VIEW))`: 
- `async share_document(document_id: int, payload: LibrarySharePayload, db: Session=Depends(get_db), user: User=…`: Tells colleagues about a file (bell). Only people who can open it are notified; the rest come back …
- `async product_resources(product_id: int, db: Session=Depends(get_db), user: User=Depends(_VIEW))`: 
- `async picker_products(q: str \| None=None, limit: int=Query(30, ge=1, le=50), db: Session=Depends(get_db), us…`: 
- `async picker_projects(q: str \| None=None, limit: int=Query(30, ge=1, le=50), db: Session=Depends(get_db), us…`: 
- `async picker_organizations(q: str \| None=None, limit: int=Query(30, ge=1, le=50), db: Session=Depends(get_db…`: 
- _13 private name(s) not listed_

### `app/modules/crm/routes/opportunity.py`

Opportunity reporting (SAP CRM pipeline / win-loss analysis), limited to the

- `async opportunity_meta(db: Session=Depends(get_db), _user: User=Depends(require_view_any()))`: 
- `async win_loss(date_from: date \| None=None, date_to: date \| None=None, db: Session=Depends(get_db), user: U…`: 
- `async forecast(db: Session=Depends(get_db), user: User=Depends(require_tab_access('crm', 'dashboard')))`: 
- _2 private name(s) not listed_

### `app/modules/crm/routes/organizations.py`

- `async list_organizations(search: str \| None=None, railway_zone: str \| None=None, org_scope: str \| None=Non…`: 
- `async list_duplicate_organizations(db: Session=Depends(get_db), user: User=Depends(require_tab_action('crm', …`: Read-only report of organizations that share the same name (case-insensitive)
- `async search_organization_name(q: str, db: Session=Depends(get_db), _user: User=Depends(require_app_access('c…`: 
- `async create_organization(payload: OrganizationCreate, background_tasks: BackgroundTasks, db: Session=Depends…`: 
- `async get_organization(org_id: int, db: Session=Depends(get_db), _user: User=Depends(require_view_any()))`: 
- `async get_organization_detail(org_id: int, db: Session=Depends(get_db), _user: User=Depends(require_tab_acces…`: 
- `async update_organization(org_id: int, payload: OrganizationUpdate, db: Session=Depends(get_db), user: User=D…`: 
- `async delete_organization(org_id: int, db: Session=Depends(get_db), user: User=Depends(require_tab_access('cr…`: Soft delete an organization and everything under it — Inquiries, Tenders and
- `async get_organization_audit(org_id: int, db: Session=Depends(get_db), _user: User=Depends(require_feature_ac…`: 
- `async list_all_org_contacts(db: Session=Depends(get_db), _user: User=Depends(require_view_any()))`: Bulk fetch for list views (e.g. Activities) that need to resolve many
- `async list_org_contacts(org_id: int, db: Session=Depends(get_db), _user: User=Depends(require_view_any()))`: 
- `async create_org_contact(org_id: int, payload: OrgContactCreate, db: Session=Depends(get_db), user: User=Depe…`: 
- `async update_org_contact(org_id: int, contact_id: int, payload: OrgContactUpdate, db: Session=Depends(get_db)…`: 
- `async delete_org_contact(org_id: int, contact_id: int, db: Session=Depends(get_db), user: User=Depends(requir…`: 
- _9 private name(s) not listed_

### `app/modules/crm/routes/payment_terms.py`

- `async list_payment_terms(db: Session=Depends(get_db), _user: User=Depends(require_app_access('crm')))`: 
- `async create_payment_term(payload: PaymentTermCreate, db: Session=Depends(get_db), user: User=Depends(require…`: 
- `async update_payment_term(term_id: int, payload: PaymentTermUpdate, db: Session=Depends(get_db), user: User=D…`: 
- `async delete_payment_term(term_id: int, db: Session=Depends(get_db), user: User=Depends(require_tab_action('c…`: 
- _1 private name(s) not listed_

### `app/modules/crm/routes/product_categories.py`

- `async list_product_categories(db: Session=Depends(get_db), _user: User=Depends(require_app_access('crm')))`: 
- `async create_product_category(payload: ProductCategoryCreate, db: Session=Depends(get_db), user: User=Depends…`: 
- `async update_product_category(category_id: int, payload: ProductCategoryUpdate, db: Session=Depends(get_db), …`: 
- `async delete_product_category(category_id: int, db: Session=Depends(get_db), user: User=Depends(require_tab_a…`: 
- _1 private name(s) not listed_

### `app/modules/crm/routes/products.py`

- `async list_products(search: str \| None=None, db: Session=Depends(get_db), _user: User=Depends(require_app_ac…`: 
- `async create_product(payload: ProductCreate, db: Session=Depends(get_db), user: User=Depends(require_tab_acti…`: 
- `async update_product(product_id: int, payload: ProductUpdate, db: Session=Depends(get_db), user: User=Depends…`: 
- `async delete_product(product_id: int, db: Session=Depends(get_db), user: User=Depends(require_tab_action('crm…`: 
- _1 private name(s) not listed_

### `app/modules/crm/routes/quotation_status.py`

Quotation status actions (SAP VA22 status / release): submit for approval,

- `async quotation_link(quot_id: int, db: Session=Depends(get_db), user: User=Depends(require_feature_action('cr…`: Link target (approval inbox / notifications): which inquiry or tender the quotation is on
- `async quotation_status(inquiry_id: int, quot_id: int, db: Session=Depends(get_db), user: User=VIEW)`: 
- `async submit_quotation(inquiry_id: int, quot_id: int, background_tasks: BackgroundTasks, db: Session=Depends(…`: 
- `async withdraw_quotation(inquiry_id: int, quot_id: int, db: Session=Depends(get_db), user: User=SUBMIT)`: 
- `async approve_quotation(inquiry_id: int, quot_id: int, payload: QuotationActionPayload, db: Session=Depends(g…`: 
- `async reject_quotation(inquiry_id: int, quot_id: int, payload: QuotationActionPayload, db: Session=Depends(ge…`: 
- `async return_quotation(inquiry_id: int, quot_id: int, payload: QuotationActionPayload, db: Session=Depends(ge…`: 
- `async send_quotation(inquiry_id: int, quot_id: int, payload: QuotationActionPayload, db: Session=Depends(get_…`: 
- `async accept_quotation(inquiry_id: int, quot_id: int, payload: QuotationActionPayload, db: Session=Depends(ge…`: 
- `async lost_quotation(inquiry_id: int, quot_id: int, payload: QuotationActionPayload, db: Session=Depends(get_…`: 
- `async reopen_quotation(inquiry_id: int, quot_id: int, payload: QuotationActionPayload, db: Session=Depends(ge…`: 
- `async tender_quotation_status(tender_id: int, quot_id: int, db: Session=Depends(get_db), user: User=VIEW)`: 
- `async submit_tender_quotation(tender_id: int, quot_id: int, background_tasks: BackgroundTasks, db: Session=De…`: 
- `async withdraw_tender_quotation(tender_id: int, quot_id: int, db: Session=Depends(get_db), user: User=SUBMIT)`: 
- `async approve_tender_quotation(tender_id: int, quot_id: int, payload: QuotationActionPayload, db: Session=Dep…`: 
- `async reject_tender_quotation(tender_id: int, quot_id: int, payload: QuotationActionPayload, db: Session=Depe…`: 
- `async return_tender_quotation(tender_id: int, quot_id: int, payload: QuotationActionPayload, db: Session=Depe…`: 
- `async send_tender_quotation(tender_id: int, quot_id: int, payload: QuotationActionPayload, db: Session=Depend…`: 
- `async accept_tender_quotation(tender_id: int, quot_id: int, payload: QuotationActionPayload, db: Session=Depe…`: 
- `async lost_tender_quotation(tender_id: int, quot_id: int, payload: QuotationActionPayload, db: Session=Depend…`: 
- `async reopen_tender_quotation(tender_id: int, quot_id: int, payload: QuotationActionPayload, db: Session=Depe…`: 
- _11 private name(s) not listed_

### `app/modules/crm/routes/rnd_requests.py`

CRM side of the CRM ↔ R&D channel (see crm/services/requirement_movement.py).

- `async list_rnd_assignees(db: Session=Depends(get_db), _user: User=Depends(require_app_access('crm')))`: (Lookup for the Technical Offer Request picker — any CRM user; sending the
- `async answer_rnd_query(request_id: int, query_id: int, answer: str \| None=Form(None), channel: str \| None=F…`: "Reply to R&D": BD answers R&D's question on the SAME request (no re-send, no new revision).

### `app/modules/crm/routes/settings.py`

GET/PUT /crm/settings and POST /crm/settings/reset/{key} — CRM notification


### `app/modules/crm/routes/tenders.py`

- `async list_tenders(search: str \| None=None, status: str \| None=None, org_id: int \| None=None, skip: int=0,…`: 
- `async create_tender(payload: TenderCreate, background_tasks: BackgroundTasks, db: Session=Depends(get_db), us…`: 
- `async get_tender(tender_id: int, db: Session=Depends(get_db), _user: User=Depends(require_tab_access('crm', '…`: 
- `async update_tender(tender_id: int, payload: TenderUpdate, db: Session=Depends(get_db), user: User=Depends(re…`: 
- `async delete_tender(tender_id: int, db: Session=Depends(get_db), user: User=Depends(require_tab_access('crm',…`: 
- `async get_tender_audit(tender_id: int, db: Session=Depends(get_db), _user: User=Depends(require_feature_actio…`: 
- `async create_technical_offer_request(tender_id: int, body: TechnicalOfferRequestBody=TechnicalOfferRequestBod…`: 
- `async list_tender_requirement_movements(tender_id: int, db: Session=Depends(get_db), _user: User=Depends(requ…`: 
- `async list_tender_spec_revisions(tender_id: int, db: Session=Depends(get_db), _user: User=Depends(require_tab…`: 
- `async list_tender_stages(tender_id: int, db: Session=Depends(get_db), _user: User=Depends(require_feature_act…`: 
- `async add_tender_stage(tender_id: int, payload: StageLogEntry, db: Session=Depends(get_db), user: User=Depend…`: 
- `async export_tender_mom(tender_id: int, payload: MomExportRequest, db: Session=Depends(get_db), _user: User=D…`: Export this tender's logged activities as a Minutes-of-Meeting .docx.
- `async export_tender_mom_pdf(tender_id: int, payload: MomExportRequest, db: Session=Depends(get_db), _user: Us…`: Export this tender's logged activities as a Minutes-of-Meeting .pdf,
- _8 private name(s) not listed_

### `app/modules/crm/routes/workflow.py`

- `quotation_out(quot: Quotation, user: User)`: A quotation as the API returns it — prices blanked for a user without
- `prepare_quotation_lines(db: Session, items: list[QuotationLineItemPayload])`: Every quotation line is chosen from the Product master: a Product is required
- `async list_quotation_products(db: Session=Depends(get_db), _user: User=Depends(require_feature_action('crm', …`: Product master choices for the quotation line editor: active and in-development
- `async quotation_product_price(inquiry_id: int, product_id: int, db: Session=Depends(get_db), _user: User=Depe…`: 
- `async tender_quotation_product_price(tender_id: int, product_id: int, db: Session=Depends(get_db), _user: Use…`: 
- `ensure_quotation_prices(user: User)`: A quotation PDF / Word document is the priced offer — it opens only for
- `async list_inquiry_technical_offers(inquiry_id: int, db: Session=Depends(get_db), _user: User=Depends(require…`: Offers a quotation can quote against: R&D's released ones and BD's own uploads (latest first).
- `async list_tender_technical_offers(tender_id: int, db: Session=Depends(get_db), _user: User=Depends(require_t…`: 
- `async get_inquiry_rnd_requirement(inquiry_id: int, db: Session=Depends(get_db), _user: User=Depends(require_t…`: 
- `async get_tender_rnd_requirement(tender_id: int, db: Session=Depends(get_db), _user: User=Depends(require_tab…`: 
- `async upload_inquiry_technical_offer(inquiry_id: int, file: UploadFile \| None=File(None), title: str \| None…`: Upload BD's own Technical Offer (Word .docx or PDF) on an inquiry.
- `async upload_tender_technical_offer(tender_id: int, file: UploadFile \| None=File(None), title: str \| None=F…`: Upload BD's own Technical Offer (Word .docx or PDF) on a tender.
- `async delete_bd_technical_offer(offer_id: int, db: Session=Depends(get_db), user: User=Depends(require_featur…`: Delete BD's own offer — refused while a quotation uses it (AC-32). R&D's offers are R&D's to manage.
- `async download_inquiry_technical_offer(inquiry_id: int, offer_id: int, db: Session=Depends(get_db), _user: Us…`: The offer's file (as uploaded). The offer must be on this inquiry and quotable — released or supers…
- `async download_tender_technical_offer(tender_id: int, offer_id: int, db: Session=Depends(get_db), _user: User…`: 
- `async list_quotations(inquiry_id: int, db: Session=Depends(get_db), _user: User=Depends(require_feature_actio…`: 
- `async list_tender_quotations(tender_id: int, db: Session=Depends(get_db), _user: User=Depends(require_feature…`: 
- `async list_past_quotations(q: str \| None=None, limit: int=30, db: Session=Depends(get_db), _user: User=Depen…`: Recent quotations across every live inquiry and tender in the user's CRM data scope —
- `async create_quotation(inquiry_id: int, payload: QuotationCreate, db: Session=Depends(get_db), user: User=Dep…`: 
- `async create_tender_quotation(tender_id: int, payload: QuotationCreate, db: Session=Depends(get_db), user: Us…`: 
- `async update_quotation(inquiry_id: int, quot_id: int, payload: QuotationUpdate, db: Session=Depends(get_db), …`: 
- `async update_tender_quotation(tender_id: int, quot_id: int, payload: QuotationUpdate, db: Session=Depends(get…`: 
- `async list_quotation_revisions(inquiry_id: int, quot_id: int, db: Session=Depends(get_db), _user: User=Depend…`: 
- `async list_tender_quotation_revisions(tender_id: int, quot_id: int, db: Session=Depends(get_db), _user: User=…`: 
- `quotation_document_context(db: Session, quot: Quotation)`: Data for the quotation PDF/Word builders — shared so both always print
- `async download_quotation_pdf(inquiry_id: int, quot_id: int, db: Session=Depends(get_db), _user: User=Depends(…`: 
- `async download_tender_quotation_pdf(tender_id: int, quot_id: int, db: Session=Depends(get_db), _user: User=De…`: 
- `async delete_quotation(inquiry_id: int, quot_id: int, db: Session=Depends(get_db), user: User=Depends(require…`: 
- `async delete_tender_quotation(tender_id: int, quot_id: int, db: Session=Depends(get_db), user: User=Depends(r…`: 
- `async download_quotation_technical_offer(inquiry_id: int, quot_id: int, db: Session=Depends(get_db), _user: U…`: 
- `async download_tender_quotation_technical_offer(tender_id: int, quot_id: int, db: Session=Depends(get_db), _u…`: 
- _30 private name(s) not listed_

### `app/modules/crm/schemas/activity.py`

- `clean_rich_text(value: str \| None)`: Editor HTML with scripts, event handlers, unknown tags and unsafe links removed; formatting kept.
- class `ActivityAttachmentResponse(BaseModel)`: 
- class `ActivityContactDetail(BaseModel)`: 
- class `MomItem(BaseModel)`: 
- class `ActivityCreate(BaseModel)`: 
- class `ActivityUpdate(BaseModel)`: 
- class `ActivityResponse(BaseModel)`: 
- class `MomExportRequest(BaseModel)`: 
- _1 private name(s) not listed_

### `app/modules/crm/schemas/dashboard.py`

- class `CrmDashboardResponse(BaseModel)`: 

### `app/modules/crm/schemas/document.py`

- class `CrmDocumentResponse(BaseModel)`: 
- class `TechnicalOfferRequestBody(BaseModel)`: 
- class `ChangeRequirementBody(BaseModel)`: Inquiry "Change requirement" (after the requirement went to R&D). `revision` sends the new
- class `CrmDocumentUploadSessionPayload(BaseModel)`: Opens a direct browser -> SharePoint upload for one large file.
- class `CrmDocumentUploadSessionResponse(BaseModel)`: 
- class `CrmDocumentCompleteUploadPayload(BaseModel)`: 

### `app/modules/crm/schemas/document_category.py`

- class `CrmDocumentCategoryCreate(BaseModel)`: 
- class `CrmDocumentCategoryUpdate(BaseModel)`: 
- class `CrmDocumentCategoryResponse(BaseModel)`: 

### `app/modules/crm/schemas/inquiry.py`

- class `InquiryLineItemPayload(BaseModel)`: 
- class `InquiryLineItemResponse(InquiryLineItemPayload)`: 
- class `InquiryCreate(BaseModel)`: 
- class `InquiryUpdate(BaseModel)`: 
- class `InquiryResponse(BaseModel)`: 
- class `StageLogEntry(BaseModel)`: 

### `app/modules/crm/schemas/library.py`

CRM › Knowledge Hub request / response shapes (contract: docs/agent-runs/2026-11-12-sales-library/spec.md §3).

- class `LibraryFolderCreate(BaseModel)`: 
- class `LibraryFolderUpdate(BaseModel)`: 
- class `LibraryFolderResponse(BaseModel)`: 
- class `LibraryLinkIn(BaseModel)`: 
- class `LibraryLinkOut(BaseModel)`: 
- class `LibraryVersionOut(BaseModel)`: 
- class `LibraryCurrentVersion(BaseModel)`: 
- class `LibraryDocumentResponse(BaseModel)`: 
- class `LibraryDocumentPatch(BaseModel)`: 
- class `LibraryUploadSessionPayload(BaseModel)`: Opens a direct browser -> SharePoint upload. `document_id` = a new version of that document
- class `LibraryUploadSessionResponse(BaseModel)`: 
- class `LibraryCompleteUploadPayload(BaseModel)`: 
- class `LibrarySharePayload(BaseModel)`: 
- class `LibrarySummaryResponse(BaseModel)`: 
- class `LibraryProductResourceGroup(BaseModel)`: 
- class `LibraryPickerItem(BaseModel)`: 

### `app/modules/crm/schemas/organization.py`

- class `OrgContactBase(BaseModel)`: 
- class `OrgContactCreate(OrgContactBase)`: 
- class `OrgContactUpdate(BaseModel)`: 
- class `OrgContactResponse(BaseModel)`: 
- `normalize_org_type(v: str \| None)`: 
- class `OrganizationCreate(BaseModel)`: 
- class `OrganizationUpdate(BaseModel)`: 
- class `OrganizationResponse(BaseModel)`: 
- class `OrganizationDetailResponse(OrganizationResponse)`: 
- class `OrgAddressCreate(BaseModel)`: 
- class `OrgAddressUpdate(BaseModel)`: 
- class `OrgAddressResponse(BaseModel)`: 
- _6 private name(s) not listed_

### `app/modules/crm/schemas/payment_term.py`

- class `PaymentTermCreate(BaseModel)`: 
- class `PaymentTermUpdate(BaseModel)`: 
- class `PaymentTermResponse(BaseModel)`: 

### `app/modules/crm/schemas/product.py`

- class `ProductCreate(BaseModel)`: 
- class `ProductUpdate(BaseModel)`: 
- class `ProductResponse(BaseModel)`: 

### `app/modules/crm/schemas/product_category.py`

- class `ProductCategoryCreate(BaseModel)`: 
- class `ProductCategoryUpdate(BaseModel)`: 
- class `ProductCategoryResponse(BaseModel)`: 

### `app/modules/crm/schemas/tender.py`

- class `TenderCreate(BaseModel)`: 
- class `TenderUpdate(BaseModel)`: 
- class `TenderResponse(BaseModel)`: 

### `app/modules/crm/schemas/workflow.py`

- class `QuotationLineItemPayload(BaseModel)`: 
- class `QuotationLineItemResponse(BaseModel)`: 
- class `QuotationCreate(BaseModel)`: 
- class `QuotationUpdate(BaseModel)`: A revision may change anything on the quotation — header, client, pricing,
- class `QuotationResponse(BaseModel)`: 
- class `QuotationActionPayload(BaseModel)`: submit / withdraw / send / accept / lost / reopen / approve / reject / return.
- class `StageLogResponse(BaseModel)`: 

### `app/modules/crm/services/cascade.py`

Soft-delete cascade rules for CRM records.

- `cascade_delete_children(db: Session, related_module: str, related_id: int, now: datetime \| None=None)`: Soft delete the follow-ups and documents logged under one inquiry/tender.
- `cascade_delete_organization(db: Session, org_id: int, now: datetime \| None=None)`: Soft delete everything hanging off an organization: its inquiries and
- _1 private name(s) not listed_

### `app/modules/crm/services/customer_master.py`

Customer master tax data (SAP BP / VD01 control data) and partner addresses.

- `check_state_code(code: str \| None, what: str='GST state code')`: 
- `derive_tax_ids(gstin: str \| None, pan: str \| None, state: str \| None, state_code: str \| None)`: (pan, gst_state_code) for an organisation, validated against the GSTIN.
- `apply_to_org(org)`: Fill / validate org.pan and org.gst_state_code from its GSTIN and state.
- `check_address_type(value: str \| None)`: 
- `apply_to_address(addr)`: 
- `address_text(addr)`: 
- `check_contact_address(db, org_id: int, address_id: int \| None)`: A contact person's address must be one of the same organisation's addresses.
- _1 private name(s) not listed_

### `app/modules/crm/services/library.py`

CRM › Knowledge Hub helpers: who may see which folder (Confidential), folder paths and loop checks,

- `sees_confidential(user: User)`: 
- `live_folders(db: Session)`: 
- `folder_chain(folders: dict[int, LibraryFolder], folder_id: int \| None)`: The folder and its ancestors, nearest first (a loop in bad data stops the walk).
- `folder_path(folders: dict[int, LibraryFolder], folder_id: int \| None)`: 
- `is_confidential_folder(folders: dict[int, LibraryFolder], folder_id: int \| None)`: Confidential itself or under a confidential ancestor.
- `is_pricing_folder(folders: dict[int, LibraryFolder], folder_id: int \| None)`: 
- `inherited_product_id(folders: dict[int, LibraryFolder], folder_id: int \| None)`: Product of the nearest folder (itself or an ancestor) that is linked to one.
- `hidden_folder_ids(folders: dict[int, LibraryFolder], user: User)`: Folders `user` may not see (empty for admin / the Confidential feature).
- `descendant_ids(folders: dict[int, LibraryFolder], folder_id: int)`: The folder and everything below it.
- `ensure_folder_visible(folders: dict[int, LibraryFolder], user: User, folder_id: int \| None)`: The live folder; 404 with one neutral message when it is missing or inside a Confidential folder th…
- `ensure_document_visible(folders: dict[int, LibraryFolder], user: User, doc: LibraryDocument)`: 
- `derive_file_kind(file_name: str \| None, mime_type: str \| None)`: pdf / video / image / spreadsheet / document / presentation / other, from the extension first, then…
- `server_mime(file_name: str \| None)`: MIME type from the file extension; anything unlisted (svg, html, xml, js …) is application/octet-st…
- `normalise_client_mime(mime_type: str \| None)`: The announced type without parameters ("text/html; charset=utf-8" -> "text/html"); script-capable t…
- `inline_allowed(mime: str)`: Shown in the browser only for PDFs, raster images and videos; everything else downloads.
- `sharepoint_name_matches(claimed: str, actual: str)`: The stored item is the file the session was opened for: same name, or Graph's rename suffix (" 1", …
- `clean_tags(tags: Iterable[str] \| None)`: 
- `validate_links(db: Session, links, user: User \| None=None, keep: set[tuple[str, int]] \| None=None)`: Unique (type, id) pairs, each checked to exist (links are references, never copies). A customer mus…
- `replace_links(db: Session, doc: LibraryDocument, pairs: list[tuple[str, int]])`: 
- `add_links(db: Session, doc: LibraryDocument, pairs: list[tuple[str, int]])`: 
- `apply_search(query, text: str \| None)`: Word by word, any order: every typed word must match the title, description, tags, a file name or a…
- `link_filter(link_type: str, link_id: int)`: 
- `serialize_documents(db: Session, user: User, docs: list[LibraryDocument], folders: dict[int, LibraryFolder], …`: 
- `visible_documents_query(db: Session, user: User, folders: dict[int, LibraryFolder])`: Live documents in folders the user may see.
- `expiring_window(today: date \| None=None)`: 
- `docs_without_expiry(db: Session, folder_ids: set[int])`: Live documents in these folders that carry no expiry date (pricing folders need one on each).
- `now_utc()`: 
- `scoped_organizations(db: Session, user: User)`: Live customers inside the user's CRM Organizations data scope (query).
- _4 private name(s) not listed_

### `app/modules/crm/services/notify.py`

CRM notification helpers on top of core/notification_events.notify_event.

- `broadcast_except(db: Session, skip: set[int], *, title: str, message: str, notification_type: str, entity_typ…`: utils.notifications.broadcast_notification (bell to every user of the

### `app/modules/crm/services/opportunity.py`

Inquiry as an opportunity (SAP CRM opportunity): owner as a user, structured

- `is_lost(stage: str \| None, status: str \| None)`: 
- `is_won(stage: str \| None, status: str \| None)`: 
- `resolve_owner(db: Session, user_id: int \| None, label: str)`: An owner must be an active user who can open CRM.
- `apply_owners(db: Session, inquiry, updates: dict, user: User \| None=None)`: Validate owner FKs in `updates` and keep the legacy name columns in step.
- `ensure_lost_details(after: dict)`: `after` = the inquiry's stage / status / lost fields as they will be.
- `check_lost_code(code: str \| None)`: 
- `stamp_closed(inquiry)`: 

### `app/modules/crm/services/org_code.py`

- `generate_org_code(db: Session)`: ORG-[YEAR]-[NUMBER], sequence scoped per year.

### `app/modules/crm/services/org_scope.py`

Customer Organization scope (Domestic / International) and its tax fields.

- `blank_to_none(v)`: '' / whitespace -> None so a blank box never counts as a value.
- `check_foreign_id(v: str \| None, label: str)`: 
- `wrong_scope_message(scope: str, **fields)`: Reason + fix when a field that belongs to the other scope carries a value, else None.
- `domestic_country_message(country: str \| None)`: Domestic organizations are always in India (blank counts as India).
- `international_country_message(country: str \| None)`: International organizations are never in India (owner, 2026-10-27).
- `clear_other_scope(org, scope: str)`: Switching scope on save: drop the tax fields of the scope that no longer applies.

### `app/modules/crm/services/quotation_parent.py`

The record a quotation hangs off: a CRM inquiry or a CRM tender (the tender's price bid).

- `label(kind: str)`: "Inquiry" / "Tender" — for screens, notification details and messages.
- `kind_of(quot: Quotation)`: Which parent a quotation belongs to.
- `parent_id_of(quot: Quotation)`: 
- `parent_filter(kind: str, record_id: int)`: Quotation query filter: the quotations of this inquiry / tender.
- `parent_of(db: Session, quot: Quotation)`: (kind, record) of a quotation's parent — record is None only if the row is gone.
- `reference(parent: Inquiry \| Tender \| None)`: The parent's number as printed in notification details (INQ-… / TND-…).
- `load_live(db: Session, kind: str, record_id: int, user: User, lock: bool=False)`: The inquiry / tender a quotation belongs to, only while it is not soft-deleted — quotations of a
- `find_quotation(db: Session, kind: str, record_id: int, quot_id: int, lock: bool=False)`: The quotation with this id on this inquiry / tender (a quotation of another record is a 404, never
- `ensure_live(kind: str, record: Inquiry \| Tender \| None)`: For a record loaded by quotation (not by the URL): 404 when it is missing or deleted.
- `ensure_can_change(db: Session, user: User, quot: Quotation \| None, parent: Inquiry \| Tender \| None, verb: …`: 403 with the reason unless the quotation's creator, or someone whose CRM Edit scope covers the
- `number_prefix(kind: str, parent: Inquiry \| Tender)`: Quote number prefix. Inquiry: QT-<part after "INQ-">-; tender: QT-TND-<part after "TND-">- — the
- `other_accepted(db: Session, quot: Quotation)`: Another accepted quotation on the same inquiry / tender (one accepted offer per record).
- `in_scope_parent_ids(db: Session, user: User, kind: str)`: Sub-select of the ids of live inquiries / tenders inside the user's CRM data scope.

### `app/modules/crm/services/quotation_status.py`

Quotation document status and release (SAP VA21-VA23 + release strategy).

- `default_stages()`: 
- `now_utc()`: 
- `quotation_amounts(quot: Quotation)`: gross (incl. GST, before the header discount), discount %, net value.
- `approval_rank(db: Session, quot: Quotation)`: 
- `quotation_head_ids(db: Session)`: The `quotation_head_id` setting (CRM › Settings), else the head(s) of the Sales / BD department.
- `submit(db: Session, quot: Quotation, inquiry: Inquiry \| Tender, user: User, background_tasks=None)`: 
- `withdraw(db: Session, quot: Quotation, inquiry: Inquiry \| Tender, user: User)`: 
- `cancel_pending_approval(db: Session, quot: Quotation, user: User, reason: str)`: Cancel the open approval request of a quotation that is going away (deleted) so it leaves the
- `default_valid_until(db: Session, quot: Quotation)`: 
- `send(db: Session, quot: Quotation, inquiry: Inquiry \| Tender, user: User, sent_on: date \| None=None)`: 
- `accept(db: Session, quot: Quotation, inquiry: Inquiry \| Tender, user: User, remarks: str \| None=None)`: 
- `mark_lost(db: Session, quot: Quotation, inquiry: Inquiry \| Tender, user: User, reason: str \| None)`: 
- `reopen(db: Session, quot: Quotation, inquiry: Inquiry \| Tender, user: User, reason: str \| None)`: A recorded outcome (accepted / lost) is final - no undo, admins included
- `on_revised(db: Session, quot: Quotation, user: User)`: A content revision is a new offer: back to draft (withdrawing a pending approval).
- `apply_customer_response(db: Session, quot: Quotation, inquiry: Inquiry \| Tender, user: User, value: str)`: The old free-text-style 'Customer response' select, mapped onto the status flow.
- `expire_due(db: Session, today: date \| None=None)`: approved / sent quotations past their Valid Until → expired (no commit).
- `remind_expiring(db: Session, today: date \| None=None)`: Daily CRM job: role event for approved / sent quotations whose validity
- `status_view(db: Session, quot: Quotation, user: User \| None=None)`: Status block for the quotation panel: label, amounts, the approval state
- _9 private name(s) not listed_

### `app/modules/crm/services/requirement_change.py`

Changing an inquiry's Customer Requirement after it went to R&D (owner, 2026-11-17).

- `current_texts(inquiry: Inquiry)`: [first product's spec, each additional product's spec in order], whitespace-normalised
- `live_send(db: Session, *, module: str, record_id: int)`: The latest send to R&D that was not taken back — what locks the requirement text.
- `ensure_requirement_not_locked(db: Session, inquiry: Inquiry, new_main: str \| None, new_items: list[str \| No…`: 409 when an Edit would change the Customer Requirement of an inquiry R&D already has.
- `new_texts(inquiry: Inquiry, product_spec: str, item_specs: list[str \| None] \| None)`: The requirement texts after "Change requirement" (normalised, same shape as current_texts).
- `apply_texts(db: Session, inquiry: Inquiry, user: User, product_spec: str, item_specs: list[str \| None] \| No…`: Writes the new texts on the inquiry and logs them in the Info tab's revision list.
- `correct_in_place(db: Session, *, inquiry: Inquiry, user: User, note: str \| None)`: Same-revision correction. Call AFTER apply_texts (the inquiry holds the corrected text);
- _1 private name(s) not listed_

### `app/modules/crm/services/requirement_movement.py`

Requirement Movement — the history of a CRM requirement being sent to R&D.

- `record_movement(db: Session, *, module: str, record_id: int, user: User, offer_number: str \| None, ctx: dict…`: Call after the TOR email went out successfully, before commit. `tor_doc` is None
- `customer_requirements(ctx: dict)`: Every Customer Requirement text on the record (first product + each '+' product),
- `rnd_work_started(db: Session, *, module: str, record_id: int)`: What R&D already did on this requirement: tasks (any but cancelled), files it
- `take_back_on_move_back(db: Session, *, module: str, record, user: User, reason: str \| None, label: str)`: BD moved the record's status / stage back while R&D still holds the requirement
- `ensure_requirement_changed(db: Session, *, module: str, record, ctx: dict)`: A requirement goes to R&D again only when its Customer Requirement changed
- `reason_text(change_reason: str \| None, change_note: str \| None)`: "Customer changed the requirement — <note>" for notices and the timeline.
- `has_earlier_send(db: Session, *, module: str, record_id: int)`: 
- `check_change_reason(db: Session, *, module: str, record_id: int, change_reason: str \| None, change_note: str…`: A re-send must say why the requirement goes to R&D again (owner, 2026-11-17). Required
- `diff_snapshots(prev: dict, snap: dict)`: Fields that differ between two sends' snapshots, in display order.
- `list_movements(db: Session, *, module: str, record)`: Oldest-first list of sends, each with the changes since the previous send.
- `today_ist()`: 
- `rnd_team(db: Session)`: Who a new request goes to: the R&D head(s) from Organization › Department, R&D head.
- `validate_request(db: Session, due_date: date \| None)`: Run BEFORE the PDF upload / email so a bad request never half-sends. Returns the R&D team.
- `create_rnd_request(db: Session, *, module: str, record, user: User, log: AuditLog, offer_number: str \| None,…`: Opens the R&D ask for this send (to the R&D head(s)); any still-open ask on the same record is supe…
- `is_late(req: CrmRndRequest, waiting_on_bd: bool=False, excused: bool=False)`: `waiting_on_bd`: R&D's clock is paused while BD owes an answer. `excused`: R&D answered after
- `serialize_requests(db: Session, reqs: list[CrmRndRequest])`: 
- `latest_requests(db: Session, module: str, record_ids: list[int])`: record id -> serialized latest R&D ask, for list views.
- `unanswered_query(db: Session, request_id: int)`: The question BD still owes an answer on (at most one at a time), oldest first.
- `ask_details(db: Session, *, req: CrmRndRequest, record, user: User, remarks: str \| None)`: R&D asks BD for more details (owner, 2026-10-30). Unlike a response it does NOT close
- `parse_answer_date(value: str \| None)`: BD's new R&D due date for the reply form (YYYY-MM-DD, today or later in IST).
- `answer_query(db: Session, *, req: CrmRndRequest, query: CrmRndRequestQuery, record, user: User, answer: str \…`: BD answers R&D's question on the SAME request (owner, 2026-11-17): the answer is stored on
- `mark_responded(db: Session, *, req: CrmRndRequest, user: User, remarks: str \| None, delay_reason: str \| Non…`: Validates and records R&D's answer. Caller uploads files + commits. Returns the question
- `mark_closed(db: Session, *, req: CrmRndRequest, user: User, reason: str \| None)`: R&D closes the request WITHOUT a response (owner, 2026-11-02): nothing to deliver, BD
- _3 private name(s) not listed_

### `app/modules/crm/services/rich_terms.py`

Quotation Terms & Conditions written in the rich-text editor (2026-11-18).

- `sanitize_terms_html(html: str \| None)`: Allowed formatting only; None when nothing readable is left.
- class `TermsBlock()`: 
  - `text(self)`
- `terms_blocks(html: str \| None)`: Printable blocks of the (re-sanitized) terms; empty blocks dropped.
- `terms_plain_text(html: str \| None)`: Plain text of the terms (search, change history, checks).
- _3 private name(s) not listed_

### `app/modules/crm/services/stage_guard.py`

Pipeline stage rules for inquiries and tenders (standard CRM opportunity flow).

- `ensure_no_live_order(db: Session, *, inquiry_id: int \| None=None, tender_id: int \| None=None, label: str, w…`: No-op since the Sales retirement (2026-10-30): a historic sales order no
- `ensure_not_with_sales(db: Session, *, inquiry_id: int \| None=None, tender_id: int \| None=None, label: str)`: No-op since the Sales retirement (2026-10-30): the record is no longer
- `pm_projects_from_source(db: Session, source: str, record_id: int)`: Project numbers (PEW-82) of PM projects whose optional CRM source is this
- `record_links(db: Session, *, inquiry_id: int \| None=None, tender_id: int \| None=None)`: What still points at an inquiry / tender in a historic sales order, a PM
- `ensure_deletable(db: Session, *, inquiry_id: int \| None=None, tender_id: int \| None=None, label: str)`: A record that a project, a historic sales order or R&D still refers to (a PM
- `check_stage_move(db: Session, *, stages: list[str], old: str \| None, new: str, user: User, reason: str \| No…`: Validates a stage change. Returns True when it is a (permitted) backward move.

### `app/modules/crm/services/technical_offer.py`

Technical Offer Request (TOR) document — shared by the Inquiry and Tender

- `offer_number(module: str, record)`: 
- `send_revision(db: Session, module: str, record_id: int)`: 1 for the first send, 2 for the first re-send, …
- `build_context(db: Session, module: str, record, user: User, now: datetime \| None=None)`: 
- _1 private name(s) not listed_

### `app/modules/crm/services/user_ref.py`

Resolve a free-text CRM person name to a user id (security review 2026-11-26, AZA-9).

- `resolve_user_id(db: Session, name: str \| None)`: Id of the one active user called `name` (or with that e-mail); None if unknown or ambiguous.

### `app/modules/crm/services/won.py`

CRM side of the CRM → Sales handoff (Sales plan §6.1).

- `mark_won(db: Session, so, actor)`: Close the SO's source inquiry / tender as ordered.

### `app/modules/crm/settings.py`

CRM → Settings on the shared settings framework: one notification rule per

- `get_setting(db, key: str)`: 

