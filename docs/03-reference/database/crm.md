# Database dictionary: crm

> **GENERATED FILE. Do not edit by hand.** Source: SQLAlchemy metadata (`app.db.base.Base`). Generated on 2026-12-08 from commit 9d964419 plus uncommitted changes in the working tree. Regenerate with `python docs/_tools/refresh.py`. To change this file, change the code or the generator.


24 tables. Type names are the SQLAlchemy types; `PK` primary key, `FK` foreign key, `NN` not null, `U` unique.

## `crm_activities`

Model: `Activity`. 

| Column | Type | Flags | Default | References |
|---|---|---|---|---|
| `id` | INTEGER | PK NN |  |  |
| `activity_type` | VARCHAR(50) |  |  |  |
| `subject` | VARCHAR(255) |  |  |  |
| `org_id` | INTEGER |  |  | crm_organizations.id |
| `org_contact_id` | INTEGER |  |  | crm_org_contacts.id |
| `related_module` | VARCHAR(30) |  |  |  |
| `related_id` | INTEGER |  |  |  |
| `universal_id` | VARCHAR(50) |  |  |  |
| `activity_date` | DATE |  |  |  |
| `next_followup` | DATE |  |  |  |
| `assigned_to` | VARCHAR(150) |  |  |  |
| `assigned_to_id` | INTEGER |  |  | users.id |
| `status` | VARCHAR(20) | NN | Open |  |
| `remarks` | TEXT |  |  |  |
| `action_plan` | TEXT |  |  |  |
| `created_by_id` | INTEGER |  |  |  |
| `mom_items` | JSON |  |  |  |
| `mom_revision` | INTEGER | NN | 0 |  |
| `contact_ids` | JSON |  |  |  |
| `created_at` | DATETIME | NN | db: now() |  |
| `updated_at` | DATETIME | NN | db: now() |  |
| `is_deleted` | BOOLEAN | NN | False |  |
| `deleted_at` | DATETIME |  |  |  |

Indexes: `ix_crm_activities_assigned_to_id` (assigned_to_id); `ix_crm_activities_created_by_id` (created_by_id); `ix_crm_activities_org_id` (org_id)

## `crm_activity_attachments`

Model: `ActivityAttachment`. A photo/file uploaded against a CRM Activity, stored in SharePoint (only

| Column | Type | Flags | Default | References |
|---|---|---|---|---|
| `id` | INTEGER | PK NN |  |  |
| `activity_id` | INTEGER | NN |  | crm_activities.id |
| `filename` | VARCHAR(255) | NN |  |  |
| `content_type` | VARCHAR(255) |  |  |  |
| `size` | INTEGER |  |  |  |
| `sharepoint_path` | VARCHAR(1000) |  |  |  |
| `sharepoint_url` | VARCHAR(1000) |  |  |  |
| `created_by_id` | INTEGER |  |  |  |
| `created_at` | DATETIME | NN | db: now() |  |
| `updated_at` | DATETIME | NN | db: now() |  |

Indexes: `ix_crm_activity_attachments_activity_id` (activity_id)

## `crm_document_categories`

Model: `CrmDocumentCategory`. Categories a user picks when uploading a Client / Internal document on

| Column | Type | Flags | Default | References |
|---|---|---|---|---|
| `id` | INTEGER | PK NN |  |  |
| `label` | VARCHAR(100) | NN |  |  |
| `created_by_id` | INTEGER |  |  |  |
| `created_at` | DATETIME | NN | db: now() |  |
| `updated_at` | DATETIME | NN | db: now() |  |
| `is_deleted` | BOOLEAN | NN | False |  |
| `deleted_at` | DATETIME |  |  |  |

## `crm_documents`

Model: `CrmDocument`. A file uploaded against an Inquiry/Tender, stored in SharePoint (only the

| Column | Type | Flags | Default | References |
|---|---|---|---|---|
| `id` | INTEGER | PK NN |  |  |
| `related_module` | VARCHAR(30) | NN |  |  |
| `related_id` | INTEGER | NN |  |  |
| `related_sub_module` | VARCHAR(30) |  |  |  |
| `related_sub_id` | INTEGER |  |  |  |
| `universal_id` | VARCHAR(50) |  |  |  |
| `folder_type` | VARCHAR(20) | NN |  |  |
| `doc_category` | VARCHAR(100) |  |  |  |
| `file_name` | VARCHAR(255) | NN |  |  |
| `file_path` | VARCHAR(1000) | NN |  |  |
| `sharepoint_path` | VARCHAR(1000) |  |  |  |
| `sharepoint_url` | VARCHAR(1000) |  |  |  |
| `file_size` | INTEGER |  |  |  |
| `mime_type` | VARCHAR(255) |  |  |  |
| `description` | TEXT |  |  |  |
| `uploaded_by_name` | VARCHAR(150) |  |  |  |
| `org_id` | INTEGER |  |  | crm_organizations.id |
| `created_by_id` | INTEGER |  |  |  |
| `shared_via_tor` | BOOLEAN | NN | False |  |
| `shared_with_bd_at` | DATETIME |  |  |  |
| `shared_with_bd_by_id` | INTEGER |  |  |  |
| `created_at` | DATETIME | NN | db: now() |  |
| `updated_at` | DATETIME | NN | db: now() |  |
| `is_deleted` | BOOLEAN | NN | False |  |
| `deleted_at` | DATETIME |  |  |  |

Indexes: `ix_crm_documents_related_id` (related_id)

## `crm_inquiries`

Model: `Inquiry`. 

| Column | Type | Flags | Default | References |
|---|---|---|---|---|
| `id` | INTEGER | PK NN |  |  |
| `universal_id` | VARCHAR(50) | NN U |  |  |
| `org_id` | INTEGER | NN |  | crm_organizations.id |
| `org_contact_id` | INTEGER |  |  | crm_org_contacts.id |
| `bulk_import_ref` | VARCHAR(100) |  |  |  |
| `inquiry_date` | DATE |  |  |  |
| `railway_zone` | VARCHAR(100) |  |  |  |
| `division` | VARCHAR(150) |  |  |  |
| `lead_source` | VARCHAR(100) |  |  |  |
| `bd_owner` | VARCHAR(150) |  |  |  |
| `sales_engineer` | VARCHAR(150) |  |  |  |
| `bd_owner_id` | INTEGER |  |  | users.id |
| `sales_engineer_id` | INTEGER |  |  | users.id |
| `status` | VARCHAR(50) | NN | Lead |  |
| `current_stage` | VARCHAR(50) | NN | Requirement Received |  |
| `current_status_note` | TEXT |  |  |  |
| `product` | VARCHAR(255) |  |  |  |
| `product_category` | VARCHAR(100) |  |  |  |
| `product_spec` | TEXT |  |  |  |
| `product_id` | INTEGER |  |  | products.id |
| `quantity` | FLOAT |  |  |  |
| `required_delivery_date` | DATE |  |  |  |
| `delivery_location` | VARCHAR(255) |  |  |  |
| `requirement_desc` | TEXT |  |  |  |
| `project_details` | TEXT |  |  |  |
| `inspection_req` | VARCHAR(255) |  |  |  |
| `warranty_req` | VARCHAR(255) |  |  |  |
| `budget` | FLOAT |  |  |  |
| `expected_value` | FLOAT |  |  |  |
| `probability` | INTEGER |  |  |  |
| `expected_order_date` | DATE |  |  |  |
| `priority` | VARCHAR(20) | NN | standard |  |
| `lost_reason_code` | VARCHAR(30) |  |  |  |
| `lost_to_competitor` | VARCHAR(255) |  |  |  |
| `lost_remarks` | TEXT |  |  |  |
| `closed_at` | DATETIME |  |  |  |
| `next_followup_date` | DATE |  |  |  |
| `followup_priority` | VARCHAR(20) |  |  |  |
| `followup_assigned_to` | VARCHAR(150) |  |  |  |
| `followup_assigned_to_id` | INTEGER |  |  | users.id |
| `followup_remarks` | TEXT |  |  |  |
| `technical_offer_number` | VARCHAR(100) |  |  |  |
| `technical_offer_sent_at` | DATETIME |  |  |  |
| `created_by_id` | INTEGER |  |  |  |
| `created_at` | DATETIME | NN | db: now() |  |
| `updated_at` | DATETIME | NN | db: now() |  |
| `is_deleted` | BOOLEAN | NN | False |  |
| `deleted_at` | DATETIME |  |  |  |

Indexes: `ix_crm_inquiries_bd_owner_id` (bd_owner_id); `ix_crm_inquiries_bulk_import_ref` (bulk_import_ref); `ix_crm_inquiries_created_by_id` (created_by_id); `ix_crm_inquiries_followup_assigned_to_id` (followup_assigned_to_id); `ix_crm_inquiries_lost_reason_code` (lost_reason_code); `ix_crm_inquiries_org_id` (org_id); `ix_crm_inquiries_product_id` (product_id); `ix_crm_inquiries_sales_engineer_id` (sales_engineer_id); `ix_crm_inquiries_universal_id` (universal_id) unique

## `crm_inquiry_line_items`

Model: `InquiryLineItem`. 

| Column | Type | Flags | Default | References |
|---|---|---|---|---|
| `id` | INTEGER | PK NN |  |  |
| `inquiry_id` | INTEGER | NN |  | crm_inquiries.id |
| `sort_order` | INTEGER | NN | 0 |  |
| `product` | VARCHAR(255) |  |  |  |
| `product_category` | VARCHAR(100) |  |  |  |
| `product_spec` | TEXT |  |  |  |
| `product_id` | INTEGER |  |  | products.id |
| `quantity` | FLOAT |  |  |  |

Indexes: `ix_crm_inquiry_line_items_inquiry_id` (inquiry_id); `ix_crm_inquiry_line_items_product_id` (product_id)

## `crm_library_document_links`

Model: `LibraryDocumentLink`. One document, many links (never copies). link_type in product / project / organization;

| Column | Type | Flags | Default | References |
|---|---|---|---|---|
| `id` | INTEGER | PK NN |  |  |
| `document_id` | INTEGER | NN |  | crm_library_documents.id |
| `link_type` | VARCHAR(20) | NN |  |  |
| `link_id` | INTEGER | NN |  |  |
| `created_at` | DATETIME | NN | db: now() |  |
| `updated_at` | DATETIME | NN | db: now() |  |

Indexes: `ix_crm_library_document_links_document_id` (document_id); `ix_crm_library_links_type_id` (link_type, link_id)

## `crm_library_document_versions`

Model: `LibraryDocumentVersion`. 

| Column | Type | Flags | Default | References |
|---|---|---|---|---|
| `id` | INTEGER | PK NN |  |  |
| `document_id` | INTEGER | NN |  | crm_library_documents.id |
| `version_no` | INTEGER | NN |  |  |
| `file_name` | VARCHAR(255) | NN |  |  |
| `sharepoint_path` | VARCHAR(1000) | NN |  |  |
| `sharepoint_url` | VARCHAR(1000) |  |  |  |
| `file_size` | BIGINT |  |  |  |
| `mime_type` | VARCHAR(255) |  |  |  |
| `change_note` | TEXT |  |  |  |
| `uploaded_by_id` | INTEGER |  |  | users.id |
| `created_at` | DATETIME | NN | db: now() |  |
| `updated_at` | DATETIME | NN | db: now() |  |

Indexes: `ix_crm_library_document_versions_document_id` (document_id)

## `crm_library_documents`

Model: `LibraryDocument`. A library document. The bytes live in SharePoint, one row per version in LibraryDocumentVersion.

| Column | Type | Flags | Default | References |
|---|---|---|---|---|
| `id` | INTEGER | PK NN |  |  |
| `folder_id` | INTEGER | NN |  | crm_library_folders.id |
| `title` | VARCHAR(200) | NN |  |  |
| `description` | TEXT |  |  |  |
| `file_kind` | VARCHAR(20) | NN |  |  |
| `tags` | JSON | NN | fn |  |
| `expiry_date` | DATE |  |  |  |
| `current_version_no` | INTEGER | NN | 1 |  |
| `created_by_id` | INTEGER |  |  | users.id |
| `created_at` | DATETIME | NN | db: now() |  |
| `updated_at` | DATETIME | NN | db: now() |  |
| `is_deleted` | BOOLEAN | NN | False |  |
| `deleted_at` | DATETIME |  |  |  |

Indexes: `ix_crm_library_documents_created_by_id` (created_by_id); `ix_crm_library_documents_expiry_date` (expiry_date); `ix_crm_library_documents_folder_id` (folder_id)

## `crm_library_favorites`

Model: `LibraryFavorite`. 

| Column | Type | Flags | Default | References |
|---|---|---|---|---|
| `user_id` | INTEGER | PK NN |  | users.id |
| `document_id` | INTEGER | PK NN |  | crm_library_documents.id |
| `created_at` | DATETIME | NN | db: now() |  |

## `crm_library_folders`

Model: `LibraryFolder`. Knowledge Hub folder (nested). parent_id NULL = root folder.

| Column | Type | Flags | Default | References |
|---|---|---|---|---|
| `id` | INTEGER | PK NN |  |  |
| `parent_id` | INTEGER |  |  | crm_library_folders.id |
| `name` | VARCHAR(150) | NN |  |  |
| `description` | TEXT |  |  |  |
| `product_id` | INTEGER |  |  | products.id |
| `is_confidential` | BOOLEAN | NN | False |  |
| `is_pricing` | BOOLEAN | NN | False |  |
| `sort_order` | INTEGER | NN | 0 |  |
| `created_by_id` | INTEGER |  |  | users.id |
| `created_at` | DATETIME | NN | db: now() |  |
| `updated_at` | DATETIME | NN | db: now() |  |
| `is_deleted` | BOOLEAN | NN | False |  |
| `deleted_at` | DATETIME |  |  |  |

Indexes: `ix_crm_library_folders_parent_id` (parent_id); `ix_crm_library_folders_product_id` (product_id); `uq_crm_library_folders_parent_name_live` () unique

## `crm_org_addresses`

Model: `OrgAddress`. One extra address of a customer — a ship-to / consignee (Railway depot,

| Column | Type | Flags | Default | References |
|---|---|---|---|---|
| `id` | INTEGER | PK NN |  |  |
| `org_id` | INTEGER | NN |  | crm_organizations.id |
| `address_type` | VARCHAR(20) | NN | ship_to |  |
| `name` | VARCHAR(255) | NN |  |  |
| `address` | TEXT | NN |  |  |
| `city` | VARCHAR(100) |  |  |  |
| `state` | VARCHAR(100) |  |  |  |
| `state_code` | VARCHAR(2) |  |  |  |
| `pin_code` | VARCHAR(20) |  |  |  |
| `gstin` | VARCHAR(30) |  |  |  |
| `phone` | VARCHAR(50) |  |  |  |
| `is_default` | BOOLEAN | NN | False |  |
| `is_active` | BOOLEAN | NN | True |  |
| `created_by_id` | INTEGER |  |  |  |
| `created_at` | DATETIME | NN | db: now() |  |
| `updated_at` | DATETIME | NN | db: now() |  |

Indexes: `ix_crm_org_addresses_org_id` (org_id)

## `crm_org_contacts`

Model: `OrgContact`. 

| Column | Type | Flags | Default | References |
|---|---|---|---|---|
| `id` | INTEGER | PK NN |  |  |
| `org_id` | INTEGER | NN |  | crm_organizations.id |
| `name` | VARCHAR(255) | NN |  |  |
| `designation` | VARCHAR(150) |  |  |  |
| `mobile` | VARCHAR(50) |  |  |  |
| `email` | VARCHAR(255) |  |  |  |
| `additional_mobiles` | JSONB |  | fn |  |
| `additional_emails` | JSONB |  | fn |  |
| `department` | VARCHAR(100) |  |  |  |
| `address_id` | INTEGER |  |  | crm_org_addresses.id |
| `created_by_id` | INTEGER |  |  |  |
| `created_at` | DATETIME | NN |  |  |

Indexes: `ix_crm_org_contacts_address_id` (address_id); `ix_crm_org_contacts_org_id` (org_id)

## `crm_organizations`

Model: `Organization`. 

| Column | Type | Flags | Default | References |
|---|---|---|---|---|
| `id` | INTEGER | PK NN |  |  |
| `org_code` | VARCHAR(30) | U |  |  |
| `name` | VARCHAR(255) | NN |  |  |
| `org_type` | VARCHAR(50) |  |  |  |
| `parent_org` | VARCHAR(255) |  |  |  |
| `railway_zone` | VARCHAR(100) |  |  |  |
| `division_workshop` | VARCHAR(150) |  |  |  |
| `address` | TEXT |  |  |  |
| `country` | VARCHAR(50) |  | India |  |
| `state` | VARCHAR(100) |  |  |  |
| `city` | VARCHAR(100) |  |  |  |
| `pin_code` | VARCHAR(20) |  |  |  |
| `gst_number` | VARCHAR(30) | U |  |  |
| `pan` | VARCHAR(10) |  |  |  |
| `gst_state_code` | VARCHAR(2) |  |  |  |
| `org_scope` | VARCHAR(15) | NN | domestic |  |
| `tax_vat_id` | VARCHAR(50) |  |  |  |
| `company_registration_no` | VARCHAR(50) |  |  |  |
| `official_phone` | VARCHAR(50) |  |  |  |
| `official_email` | VARCHAR(255) |  |  |  |
| `additional_phones` | JSONB |  | fn |  |
| `additional_emails` | JSONB |  | fn |  |
| `website` | VARCHAR(255) |  |  |  |
| `created_by_id` | INTEGER |  |  |  |
| `credit_limit` | FLOAT |  |  |  |
| `credit_days` | INTEGER |  |  |  |
| `discount_percentage` | FLOAT |  |  |  |
| `gl_reconciliation_account_id` | INTEGER |  |  | gl_accounts.id |
| `created_at` | DATETIME | NN | db: now() |  |
| `updated_at` | DATETIME | NN | db: now() |  |
| `is_deleted` | BOOLEAN | NN | False |  |
| `deleted_at` | DATETIME |  |  |  |

Indexes: `ix_crm_organizations_created_by_id` (created_by_id); `ix_crm_organizations_name` (name); `ix_crm_organizations_org_code` (org_code) unique; `ix_crm_organizations_pan` (pan)

## `crm_payment_terms`

Model: `PaymentTerm`. Company-wide standard payment-terms catalog, selectable on a Quotation

| Column | Type | Flags | Default | References |
|---|---|---|---|---|
| `id` | INTEGER | PK NN |  |  |
| `label` | VARCHAR(150) | NN |  |  |
| `description` | TEXT |  |  |  |
| `created_by_id` | INTEGER |  |  |  |
| `created_at` | DATETIME | NN | db: now() |  |
| `updated_at` | DATETIME | NN | db: now() |  |
| `is_deleted` | BOOLEAN | NN | False |  |
| `deleted_at` | DATETIME |  |  |  |

## `crm_product_categories`

Model: `ProductCategory`. Growing catalog of product categories — seeded from the initial fixed

| Column | Type | Flags | Default | References |
|---|---|---|---|---|
| `id` | INTEGER | PK NN |  |  |
| `name` | VARCHAR(100) | NN U |  |  |
| `created_by_id` | INTEGER |  |  |  |
| `created_at` | DATETIME | NN | db: now() |  |
| `updated_at` | DATETIME | NN | db: now() |  |
| `is_deleted` | BOOLEAN | NN | False |  |
| `deleted_at` | DATETIME |  |  |  |

## `crm_products`

Model: `Product`. Company-wide product/model catalog used to prefill quotation line items.

| Column | Type | Flags | Default | References |
|---|---|---|---|---|
| `id` | INTEGER | PK NN |  |  |
| `name` | VARCHAR(255) | NN |  |  |
| `model_number` | VARCHAR(150) |  |  |  |
| `category` | VARCHAR(100) |  |  |  |
| `unit` | VARCHAR(50) |  |  |  |
| `default_price` | FLOAT |  |  |  |
| `description` | TEXT |  |  |  |
| `created_by_id` | INTEGER |  |  |  |
| `product_id` | INTEGER |  |  | products.id |
| `created_at` | DATETIME | NN | db: now() |  |
| `updated_at` | DATETIME | NN | db: now() |  |
| `is_deleted` | BOOLEAN | NN | False |  |
| `deleted_at` | DATETIME |  |  |  |

Indexes: `ix_crm_products_product_id` (product_id)

## `crm_quotation_line_items`

Model: `QuotationLineItem`. 

| Column | Type | Flags | Default | References |
|---|---|---|---|---|
| `id` | INTEGER | PK NN |  |  |
| `quotation_id` | INTEGER | NN |  | crm_quotations.id |
| `sort_order` | INTEGER | NN | 0 |  |
| `description` | TEXT |  |  |  |
| `model_number` | VARCHAR(150) |  |  |  |
| `details` | TEXT |  |  |  |
| `quantity` | FLOAT |  |  |  |
| `unit_price` | FLOAT |  |  |  |
| `gst_percent` | FLOAT |  |  |  |
| `subtotal` | FLOAT |  |  |  |
| `total` | FLOAT |  |  |  |
| `product_id` | INTEGER |  |  | products.id |
| `application_id` | INTEGER |  |  | products.id |
| `list_price` | FLOAT |  |  |  |
| `price_override_reason` | TEXT |  |  |  |

Indexes: `ix_crm_quotation_line_items_application_id` (application_id); `ix_crm_quotation_line_items_product_id` (product_id); `ix_crm_quotation_line_items_quotation_id` (quotation_id)

## `crm_quotations`

Model: `Quotation`. 

| Column | Type | Flags | Default | References |
|---|---|---|---|---|
| `id` | INTEGER | PK NN |  |  |
| `inquiry_id` | INTEGER |  |  | crm_inquiries.id |
| `tender_id` | INTEGER |  |  | crm_tenders.id |
| `quot_number` | VARCHAR(100) |  |  |  |
| `quot_number_base` | VARCHAR(100) |  |  |  |
| `version` | VARCHAR(20) | NN | V1 |  |
| `revision_number` | INTEGER | NN | 0 |  |
| `quotation_type` | VARCHAR(20) | NN | Domestic |  |
| `gst_type` | VARCHAR(20) | NN | CGST_SGST |  |
| `quote_date` | DATE |  |  |  |
| `technical_offer_number` | VARCHAR(100) |  |  |  |
| `technical_offer_date` | DATE |  |  |  |
| `technical_offer_id` | INTEGER |  |  |  |
| `client_name` | VARCHAR(255) |  |  |  |
| `client_contact_name` | VARCHAR(150) |  |  |  |
| `client_contact_email` | VARCHAR(150) |  |  |  |
| `client_contact_phone` | VARCHAR(50) |  |  |  |
| `valid_until` | DATE |  |  |  |
| `pricing_mode` | VARCHAR(20) | NN | itemwise |  |
| `price` | FLOAT |  |  |  |
| `lump_sum_gst_percent` | FLOAT |  |  |  |
| `delivery_time` | VARCHAR(150) |  |  |  |
| `payment_terms` | TEXT |  |  |  |
| `submitted_date` | DATE |  |  |  |
| `customer_response` | VARCHAR(30) | NN | — Awaiting — |  |
| `status` | VARCHAR(20) | NN | draft |  |
| `submitted_at` | DATETIME |  |  |  |
| `submitted_by_id` | INTEGER |  |  |  |
| `approved_at` | DATETIME |  |  |  |
| `approved_by_id` | INTEGER |  |  |  |
| `sent_at` | DATETIME |  |  |  |
| `sent_by_id` | INTEGER |  |  |  |
| `decided_at` | DATETIME |  |  |  |
| `decided_by_id` | INTEGER |  |  |  |
| `status_comment` | TEXT |  |  |  |
| `discount` | FLOAT |  |  |  |
| `discount_type` | VARCHAR(20) |  |  |  |
| `quote_conditions` | TEXT |  |  |  |
| `notes` | TEXT |  |  |  |
| `terms_html` | TEXT |  |  |  |
| `created_by_id` | INTEGER |  |  |  |
| `created_at` | DATETIME | NN |  |  |

Indexes: `ix_crm_quotations_inquiry_id` (inquiry_id); `ix_crm_quotations_status` (status); `ix_crm_quotations_tender_id` (tender_id)

## `crm_requirement_comments`

Model: `CrmRequirementComment`. One message in the Discussion thread of a requirement sent to R&D

| Column | Type | Flags | Default | References |
|---|---|---|---|---|
| `id` | INTEGER | PK NN |  |  |
| `source` | VARCHAR(20) | NN |  |  |
| `record_id` | INTEGER | NN |  |  |
| `body` | TEXT | NN |  |  |
| `author_id` | INTEGER |  |  | users.id |
| `author_side` | VARCHAR(10) | NN | crm |  |
| `mentioned_user_ids` | JSON | NN | fn |  |
| `is_deleted` | BOOLEAN | NN | False |  |
| `deleted_at` | DATETIME |  |  |  |
| `created_at` | DATETIME | NN | db: now() |  |
| `updated_at` | DATETIME | NN | db: now() |  |

Indexes: `ix_crm_requirement_comments_record` (source, record_id)

## `crm_rnd_request_queries`

Model: `CrmRndRequestQuery`. One question R&D put to BD about a requirement (Inquiry / Tender).

| Column | Type | Flags | Default | References |
|---|---|---|---|---|
| `id` | INTEGER | PK NN |  |  |
| `request_id` | INTEGER | NN |  | crm_rnd_requests.id |
| `question` | TEXT | NN |  |  |
| `asked_by_id` | INTEGER |  |  | users.id |
| `asked_at` | DATETIME | NN |  |  |
| `answer` | TEXT |  |  |  |
| `answer_channel` | VARCHAR(20) |  |  |  |
| `answered_by_id` | INTEGER |  |  | users.id |
| `answered_at` | DATETIME |  |  |  |
| `answered_side` | VARCHAR(10) |  |  |  |
| `due_date_before` | DATE |  |  |  |
| `due_date_after` | DATE |  |  |  |

Indexes: `ix_crm_rnd_request_queries_request_id` (request_id)

## `crm_rnd_requests`

Model: `CrmRndRequest`. The CRM ↔ R&D channel for one "Send Technical Requirement to R&D".

| Column | Type | Flags | Default | References |
|---|---|---|---|---|
| `id` | INTEGER | PK NN |  |  |
| `source` | VARCHAR(20) | NN |  |  |
| `record_id` | INTEGER | NN |  |  |
| `movement_log_id` | INTEGER |  |  | audit_logs.id |
| `offer_number` | VARCHAR(50) |  |  |  |
| `assigned_to_id` | INTEGER |  |  | users.id |
| `due_date` | DATE | NN |  |  |
| `crm_remarks` | TEXT |  |  |  |
| `requested_by_id` | INTEGER |  |  | users.id |
| `status` | VARCHAR(20) | NN | open |  |
| `response_remarks` | TEXT |  |  |  |
| `delay_reason` | TEXT |  |  |  |
| `responded_by_id` | INTEGER |  |  | users.id |
| `responded_at` | DATETIME |  |  |  |
| `created_at` | DATETIME | NN | db: now() |  |
| `updated_at` | DATETIME | NN | db: now() |  |

Indexes: `ix_crm_rnd_requests_assigned_to_id` (assigned_to_id); `ix_crm_rnd_requests_movement_log_id` (movement_log_id); `ix_crm_rnd_requests_record_id` (record_id)

## `crm_stage_logs`

Model: `CrmStageLog`. 

| Column | Type | Flags | Default | References |
|---|---|---|---|---|
| `id` | INTEGER | PK NN |  |  |
| `related_module` | VARCHAR(30) | NN |  |  |
| `related_id` | INTEGER | NN |  |  |
| `universal_id` | VARCHAR(50) |  |  |  |
| `stage` | VARCHAR(100) | NN |  |  |
| `entered_by_id` | INTEGER |  |  |  |
| `entered_by_name` | VARCHAR(150) |  |  |  |
| `notes` | TEXT |  |  |  |
| `created_at` | DATETIME | NN |  |  |

Indexes: `ix_crm_stage_logs_related_id` (related_id)

## `crm_tenders`

Model: `Tender`. 

| Column | Type | Flags | Default | References |
|---|---|---|---|---|
| `id` | INTEGER | PK NN |  |  |
| `universal_id` | VARCHAR(50) | NN U |  |  |
| `org_id` | INTEGER | NN |  | crm_organizations.id |
| `org_contact_id` | INTEGER |  |  | crm_org_contacts.id |
| `tender_number` | VARCHAR(100) |  |  |  |
| `tender_name` | VARCHAR(255) |  |  |  |
| `tender_authority` | VARCHAR(255) |  |  |  |
| `tender_portal` | VARCHAR(100) |  |  |  |
| `tender_type` | VARCHAR(50) |  |  |  |
| `tender_category` | VARCHAR(100) |  |  |  |
| `tender_value` | FLOAT |  |  |  |
| `currency` | VARCHAR(10) | NN | INR |  |
| `status` | VARCHAR(50) | NN | Waiting for Future Tender |  |
| `current_stage` | VARCHAR(50) | NN | Tender Published |  |
| `current_status_note` | TEXT |  |  |  |
| `tender_details` | TEXT |  |  |  |
| `tender_date` | DATE |  |  |  |
| `lead_source` | VARCHAR(100) |  |  |  |
| `priority` | VARCHAR(20) | NN | standard |  |
| `bd_owner` | VARCHAR(150) |  |  |  |
| `bd_owner_id` | INTEGER |  |  | users.id |
| `railway_zone` | VARCHAR(100) |  |  |  |
| `division` | VARCHAR(150) |  |  |  |
| `workshop` | VARCHAR(150) |  |  |  |
| `publish_date` | DATE |  |  |  |
| `doc_download_date` | DATE |  |  |  |
| `pre_bid_meeting_date` | DATE |  |  |  |
| `query_submission_date` | DATE |  |  |  |
| `submission_date` | DATE |  |  |  |
| `opening_date` | DATE |  |  |  |
| `financial_opening_date` | DATE |  |  |  |
| `expected_award_date` | DATE |  |  |  |
| `closing_at` | DATETIME |  |  |  |
| `participate` | BOOLEAN |  |  |  |
| `decision_by` | VARCHAR(150) |  |  |  |
| `decision_date` | DATE |  |  |  |
| `reason_no_participate` | TEXT |  |  |  |
| `awarded_to` | VARCHAR(255) |  |  |  |
| `loi_number` | VARCHAR(100) |  |  |  |
| `contract_value` | FLOAT |  |  |  |
| `loss_reason` | TEXT |  |  |  |
| `technical_offer_number` | VARCHAR(100) |  |  |  |
| `technical_offer_sent_at` | DATETIME |  |  |  |
| `created_by_id` | INTEGER |  |  |  |
| `created_at` | DATETIME | NN | db: now() |  |
| `updated_at` | DATETIME | NN | db: now() |  |
| `is_deleted` | BOOLEAN | NN | False |  |
| `deleted_at` | DATETIME |  |  |  |

Indexes: `ix_crm_tenders_bd_owner_id` (bd_owner_id); `ix_crm_tenders_created_by_id` (created_by_id); `ix_crm_tenders_org_id` (org_id); `ix_crm_tenders_tender_number` (tender_number); `ix_crm_tenders_universal_id` (universal_id) unique

