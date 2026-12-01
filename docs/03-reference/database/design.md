# Database dictionary: design

> **GENERATED FILE. Do not edit by hand.** Source: SQLAlchemy metadata (`app.db.base.Base`). Generated on 2026-11-28 from commit ff742397 plus uncommitted changes in the working tree. Regenerate with `python docs/_tools/refresh.py`. To change this file, change the code or the generator.


29 tables. Type names are the SQLAlchemy types; `PK` primary key, `FK` foreign key, `NN` not null, `U` unique.

## `design_bom_lines`

Model: `DesignBomLine`. One child of the assembly. Until Store creates the item code, a line

| Column | Type | Flags | Default | References |
|---|---|---|---|---|
| `id` | INTEGER | PK NN |  |  |
| `revision_id` | INTEGER | NN |  | design_bom_revisions.id |
| `position` | INTEGER | NN | 10 |  |
| `store_item_id` | INTEGER |  |  | store_items.id |
| `new_item_name` | VARCHAR(255) |  |  |  |
| `new_item_spec` | TEXT |  |  |  |
| `new_item_requested_at` | DATETIME |  |  |  |
| `quantity` | FLOAT | NN | 1 |  |
| `uom` | VARCHAR(20) |  |  |  |
| `document_id` | INTEGER |  |  | design_documents.id |
| `document_revision_label` | VARCHAR(10) |  |  |  |
| `make_buy` | VARCHAR(10) | NN | buy |  |
| `remarks` | TEXT |  |  |  |
| `created_at` | DATETIME | NN | db: now() |  |
| `updated_at` | DATETIME | NN | db: now() |  |

Indexes: `ix_design_bom_lines_document_id` (document_id); `ix_design_bom_lines_revision_id` (revision_id); `ix_design_bom_lines_store_item_id` (store_item_id)

## `design_bom_revisions`

Model: `DesignBomRevision`. 

| Column | Type | Flags | Default | References |
|---|---|---|---|---|
| `id` | INTEGER | PK NN |  |  |
| `bom_id` | INTEGER | NN |  | design_boms.id |
| `revision_index` | INTEGER | NN | 0 |  |
| `revision_label` | VARCHAR(10) | NN |  |  |
| `status` | VARCHAR(20) | NN | draft |  |
| `change_summary` | TEXT |  |  |  |
| `ecn_id` | INTEGER |  |  | design_change_notices.id |
| `created_by_id` | INTEGER |  |  | users.id |
| `reviewer_id` | INTEGER |  |  | users.id |
| `approver_id` | INTEGER |  |  | users.id |
| `submitted_at` | DATETIME |  |  |  |
| `reviewed_by_id` | INTEGER |  |  | users.id |
| `reviewed_at` | DATETIME |  |  |  |
| `review_comment` | TEXT |  |  |  |
| `approved_by_id` | INTEGER |  |  | users.id |
| `approved_at` | DATETIME |  |  |  |
| `approval_comment` | TEXT |  |  |  |
| `released_at` | DATETIME |  |  |  |
| `superseded_at` | DATETIME |  |  |  |
| `returned_count` | INTEGER | NN | 0 |  |
| `created_at` | DATETIME | NN | db: now() |  |
| `updated_at` | DATETIME | NN | db: now() |  |
| `is_deleted` | BOOLEAN | NN | False |  |
| `deleted_at` | DATETIME |  |  |  |

Indexes: `ix_design_bom_revisions_approver_id` (approver_id); `ix_design_bom_revisions_bom_id` (bom_id); `ix_design_bom_revisions_ecn_id` (ecn_id); `ix_design_bom_revisions_reviewer_id` (reviewer_id); `ix_design_bom_revisions_status` (status); `uq_design_bom_revision_index` (bom_id, revision_index) unique

## `design_boms`

Model: `DesignBom`. Engineering BOM of one product/assembly (an Item Master code).

| Column | Type | Flags | Default | References |
|---|---|---|---|---|
| `id` | INTEGER | PK NN |  |  |
| `lock_version` | INTEGER | NN | 1 |  |
| `lock_changed_by_id` | INTEGER |  |  |  |
| `bom_number` | VARCHAR(50) | NN U |  |  |
| `product_item_id` | INTEGER | NN |  | store_items.id |
| `title` | VARCHAR(255) | NN |  |  |
| `description` | TEXT |  |  |  |
| `document_id` | INTEGER |  |  | design_documents.id |
| `pm_project_id` | INTEGER |  |  | pm_projects.id |
| `erp_project_id` | INTEGER |  |  | erp_projects.id |
| `order_project_id` | INTEGER |  |  | pm_projects.id |
| `order_project_element_id` | INTEGER |  |  | pm_project_elements.id |
| `design_request_id` | INTEGER |  |  | design_requests.id |
| `owner_id` | INTEGER |  |  | users.id |
| `created_by_id` | INTEGER |  |  | users.id |
| `status` | VARCHAR(20) | NN | active |  |
| `obsoleted_at` | DATETIME |  |  |  |
| `obsolete_reason` | TEXT |  |  |  |
| `created_at` | DATETIME | NN | db: now() |  |
| `updated_at` | DATETIME | NN | db: now() |  |
| `is_deleted` | BOOLEAN | NN | False |  |
| `deleted_at` | DATETIME |  |  |  |

Indexes: `ix_design_boms_bom_number` (bom_number) unique; `ix_design_boms_erp_project_id` (erp_project_id); `ix_design_boms_order_project_element_id` (order_project_element_id); `ix_design_boms_order_project_id` (order_project_id); `ix_design_boms_owner_id` (owner_id); `ix_design_boms_pm_project_id` (pm_project_id); `ix_design_boms_product_item_id` (product_item_id); `ix_design_boms_status` (status)

## `design_change_notice_boms`

Model: `DesignChangeNoticeBom`. An affected BOM on an ECN — its next BOM revision is raised under it.

| Column | Type | Flags | Default | References |
|---|---|---|---|---|
| `id` | INTEGER | PK NN |  |  |
| `ecn_id` | INTEGER | NN |  | design_change_notices.id |
| `bom_id` | INTEGER | NN |  | design_boms.id |
| `change_description` | TEXT |  |  |  |
| `created_at` | DATETIME | NN | db: now() |  |
| `updated_at` | DATETIME | NN | db: now() |  |

Indexes: `ix_design_change_notice_boms_bom_id` (bom_id); `ix_design_change_notice_boms_ecn_id` (ecn_id)

## `design_change_notice_documents`

Model: `DesignChangeNoticeDocument`. One affected document on an ECN, with what has to change in it.

| Column | Type | Flags | Default | References |
|---|---|---|---|---|
| `id` | INTEGER | PK NN |  |  |
| `ecn_id` | INTEGER | NN |  | design_change_notices.id |
| `document_id` | INTEGER | NN |  | design_documents.id |
| `change_description` | TEXT |  |  |  |
| `created_at` | DATETIME | NN | db: now() |  |
| `updated_at` | DATETIME | NN | db: now() |  |

Indexes: `ix_design_change_notice_documents_document_id` (document_id); `ix_design_change_notice_documents_ecn_id` (ecn_id)

## `design_change_notices`

Model: `DesignChangeNotice`. Engineering Change Notice — the authorisation to change one or more

| Column | Type | Flags | Default | References |
|---|---|---|---|---|
| `id` | INTEGER | PK NN |  |  |
| `ecn_number` | VARCHAR(50) | NN U |  |  |
| `title` | VARCHAR(255) | NN |  |  |
| `reason` | VARCHAR(30) | NN | design_improvement |  |
| `priority` | VARCHAR(20) | NN | standard |  |
| `description` | TEXT |  |  |  |
| `impact_assessment` | TEXT |  |  |  |
| `target_date` | DATE |  |  |  |
| `pm_project_id` | INTEGER |  |  | pm_projects.id |
| `erp_project_id` | INTEGER |  |  | erp_projects.id |
| `ecr_id` | INTEGER |  |  | design_change_requests.id |
| `effectivity_type` | VARCHAR(20) | NN | immediate |  |
| `effectivity_date` | DATE |  |  |  |
| `effectivity_serial` | VARCHAR(100) |  |  |  |
| `effectivity_note` | TEXT |  |  |  |
| `stock_disposition` | VARCHAR(20) | NN | not_applicable |  |
| `wip_disposition` | VARCHAR(20) | NN | not_applicable |  |
| `disposition_note` | TEXT |  |  |  |
| `status` | VARCHAR(20) | NN | draft |  |
| `created_by_id` | INTEGER |  |  | users.id |
| `approver_id` | INTEGER |  |  | users.id |
| `submitted_at` | DATETIME |  |  |  |
| `decided_by_id` | INTEGER |  |  | users.id |
| `decided_at` | DATETIME |  |  |  |
| `decision_comment` | TEXT |  |  |  |
| `implemented_by_id` | INTEGER |  |  | users.id |
| `implemented_at` | DATETIME |  |  |  |
| `cancelled_at` | DATETIME |  |  |  |
| `cancel_reason` | TEXT |  |  |  |
| `closed_at` | DATETIME |  |  |  |
| `created_at` | DATETIME | NN | db: now() |  |
| `updated_at` | DATETIME | NN | db: now() |  |
| `is_deleted` | BOOLEAN | NN | False |  |
| `deleted_at` | DATETIME |  |  |  |

Indexes: `ix_design_change_notices_approver_id` (approver_id); `ix_design_change_notices_ecn_number` (ecn_number) unique; `ix_design_change_notices_ecr_id` (ecr_id); `ix_design_change_notices_status` (status)

## `design_change_request_items`

Model: `DesignChangeRequestItem`. An affected drawing or BOM (exactly one of document_id / bom_id).

| Column | Type | Flags | Default | References |
|---|---|---|---|---|
| `id` | INTEGER | PK NN |  |  |
| `ecr_id` | INTEGER | NN |  | design_change_requests.id |
| `document_id` | INTEGER |  |  | design_documents.id |
| `bom_id` | INTEGER |  |  | design_boms.id |
| `note` | TEXT |  |  |  |
| `created_at` | DATETIME | NN | db: now() |  |
| `updated_at` | DATETIME | NN | db: now() |  |

Indexes: `ix_design_change_request_items_bom_id` (bom_id); `ix_design_change_request_items_document_id` (document_id); `ix_design_change_request_items_ecr_id` (ecr_id)

## `design_change_requests`

Model: `DesignChangeRequest`. Engineering Change Request — anyone asks for a change to released

| Column | Type | Flags | Default | References |
|---|---|---|---|---|
| `id` | INTEGER | PK NN |  |  |
| `ecr_number` | VARCHAR(50) | NN U |  |  |
| `title` | VARCHAR(255) | NN |  |  |
| `source` | VARCHAR(20) | NN | design |  |
| `quality_ncr_id` | INTEGER |  |  | quality_ncrs.id |
| `quality_capa_id` | INTEGER |  |  | quality_capas.id |
| `source_reference` | VARCHAR(255) |  |  |  |
| `urgency` | VARCHAR(20) | NN | normal |  |
| `reason` | TEXT | NN |  |  |
| `proposed_change` | TEXT | NN |  |  |
| `pm_project_id` | INTEGER |  |  | pm_projects.id |
| `erp_project_id` | INTEGER |  |  | erp_projects.id |
| `impact_summary` | TEXT |  |  |  |
| `impact_stock` | TEXT |  |  |  |
| `impact_open_orders` | TEXT |  |  |  |
| `impact_cost` | FLOAT |  |  |  |
| `impact_delivery_days` | INTEGER |  |  |  |
| `impact_checked_by_id` | INTEGER |  |  | users.id |
| `impact_checked_at` | DATETIME |  |  |  |
| `status` | VARCHAR(20) | NN | open |  |
| `board_member_ids` | JSON |  | fn |  |
| `decided_by_id` | INTEGER |  |  | users.id |
| `decided_at` | DATETIME |  |  |  |
| `decision_comment` | TEXT |  |  |  |
| `raised_by_id` | INTEGER |  |  | users.id |
| `created_at` | DATETIME | NN | db: now() |  |
| `updated_at` | DATETIME | NN | db: now() |  |
| `is_deleted` | BOOLEAN | NN | False |  |
| `deleted_at` | DATETIME |  |  |  |

Indexes: `ix_design_change_requests_ecr_number` (ecr_number) unique; `ix_design_change_requests_raised_by_id` (raised_by_id); `ix_design_change_requests_status` (status)

## `design_checklist_items`

Model: `DesignChecklistItem`. 

| Column | Type | Flags | Default | References |
|---|---|---|---|---|
| `id` | INTEGER | PK NN |  |  |
| `checklist_id` | INTEGER | NN |  | design_checklists.id |
| `sort_order` | INTEGER | NN | 0 |  |
| `text` | VARCHAR(500) | NN |  |  |
| `created_at` | DATETIME | NN | db: now() |  |
| `updated_at` | DATETIME | NN | db: now() |  |

Indexes: `ix_design_checklist_items_checklist_id` (checklist_id)

## `design_checklists`

Model: `DesignChecklist`. Review checklist for one document type (or `bom`), optionally one

| Column | Type | Flags | Default | References |
|---|---|---|---|---|
| `id` | INTEGER | PK NN |  |  |
| `name` | VARCHAR(255) | NN |  |  |
| `document_type` | VARCHAR(30) | NN |  |  |
| `discipline` | VARCHAR(30) |  |  |  |
| `is_active` | BOOLEAN | NN | True |  |
| `created_by_id` | INTEGER |  |  | users.id |
| `created_at` | DATETIME | NN | db: now() |  |
| `updated_at` | DATETIME | NN | db: now() |  |
| `is_deleted` | BOOLEAN | NN | False |  |
| `deleted_at` | DATETIME |  |  |  |

Indexes: `ix_design_checklists_document_type` (document_type)

## `design_customer_submissions`

Model: `DesignCustomerSubmission`. A transmittal of drawing revisions to a customer for approval.

| Column | Type | Flags | Default | References |
|---|---|---|---|---|
| `id` | INTEGER | PK NN |  |  |
| `submission_number` | VARCHAR(50) | NN U |  |  |
| `customer_id` | INTEGER |  |  | crm_organizations.id |
| `customer_name` | VARCHAR(255) | NN |  |  |
| `contact_name` | VARCHAR(255) |  |  |  |
| `contact_email` | VARCHAR(255) |  |  |  |
| `pm_project_id` | INTEGER |  |  | pm_projects.id |
| `erp_project_id` | INTEGER |  |  | erp_projects.id |
| `cover_note` | TEXT |  |  |  |
| `status` | VARCHAR(20) | NN | draft |  |
| `sent_date` | DATE |  |  |  |
| `response_due_date` | DATE |  |  |  |
| `response_date` | DATE |  |  |  |
| `response_remarks` | TEXT |  |  |  |
| `letter_file_name` | VARCHAR(255) |  |  |  |
| `letter_path` | VARCHAR(1000) |  |  |  |
| `letter_size` | BIGINT |  |  |  |
| `created_by_id` | INTEGER |  |  | users.id |
| `sent_by_id` | INTEGER |  |  | users.id |
| `recorded_by_id` | INTEGER |  |  | users.id |
| `cancel_reason` | TEXT |  |  |  |
| `created_at` | DATETIME | NN | db: now() |  |
| `updated_at` | DATETIME | NN | db: now() |  |
| `is_deleted` | BOOLEAN | NN | False |  |
| `deleted_at` | DATETIME |  |  |  |

Indexes: `ix_design_customer_submissions_customer_id` (customer_id); `ix_design_customer_submissions_pm_project_id` (pm_project_id); `ix_design_customer_submissions_status` (status); `ix_design_customer_submissions_submission_number` (submission_number) unique

## `design_document_revisions`

Model: `DesignDocumentRevision`. R0, R1, R2… of a document. `created_by_id` is the author; the

| Column | Type | Flags | Default | References |
|---|---|---|---|---|
| `id` | INTEGER | PK NN |  |  |
| `document_id` | INTEGER | NN |  | design_documents.id |
| `revision_index` | INTEGER | NN | 0 |  |
| `revision_label` | VARCHAR(10) | NN |  |  |
| `status` | VARCHAR(20) | NN | draft |  |
| `change_summary` | TEXT |  |  |  |
| `ecn_id` | INTEGER |  |  | design_change_notices.id |
| `created_by_id` | INTEGER |  |  | users.id |
| `reviewer_id` | INTEGER |  |  | users.id |
| `approver_id` | INTEGER |  |  | users.id |
| `submitted_at` | DATETIME |  |  |  |
| `reviewed_by_id` | INTEGER |  |  | users.id |
| `reviewed_at` | DATETIME |  |  |  |
| `review_comment` | TEXT |  |  |  |
| `approved_by_id` | INTEGER |  |  | users.id |
| `approved_at` | DATETIME |  |  |  |
| `approval_comment` | TEXT |  |  |  |
| `released_at` | DATETIME |  |  |  |
| `superseded_at` | DATETIME |  |  |  |
| `returned_count` | INTEGER | NN | 0 |  |
| `released_by_id` | INTEGER |  |  | users.id |
| `created_at` | DATETIME | NN | db: now() |  |
| `updated_at` | DATETIME | NN | db: now() |  |
| `is_deleted` | BOOLEAN | NN | False |  |
| `deleted_at` | DATETIME |  |  |  |

Indexes: `ix_design_document_revisions_approver_id` (approver_id); `ix_design_document_revisions_document_id` (document_id); `ix_design_document_revisions_ecn_id` (ecn_id); `ix_design_document_revisions_reviewer_id` (reviewer_id); `ix_design_document_revisions_status` (status); `uq_design_revision_document_index` (document_id, revision_index) unique

## `design_documents`

Model: `DesignDocument`. One controlled engineering document (drawing, spec, calculation…).

| Column | Type | Flags | Default | References |
|---|---|---|---|---|
| `id` | INTEGER | PK NN |  |  |
| `doc_number` | VARCHAR(50) | NN U |  |  |
| `title` | VARCHAR(255) | NN |  |  |
| `description` | TEXT |  |  |  |
| `document_type` | VARCHAR(30) | NN |  |  |
| `discipline` | VARCHAR(30) | NN | mechanical |  |
| `pm_project_id` | INTEGER |  |  | pm_projects.id |
| `erp_project_id` | INTEGER |  |  | erp_projects.id |
| `store_item_id` | INTEGER |  |  | store_items.id |
| `department_id` | INTEGER |  |  | departments.id |
| `customer_id` | INTEGER |  |  | crm_organizations.id |
| `customer_approval_required` | BOOLEAN | NN | False |  |
| `standard_id` | INTEGER |  |  | design_standards.id |
| `design_request_id` | INTEGER |  |  | design_requests.id |
| `legacy_number` | VARCHAR(100) |  |  |  |
| `owner_id` | INTEGER |  |  | users.id |
| `created_by_id` | INTEGER |  |  | users.id |
| `status` | VARCHAR(20) | NN | active |  |
| `obsoleted_at` | DATETIME |  |  |  |
| `obsoleted_by_id` | INTEGER |  |  | users.id |
| `obsolete_reason` | TEXT |  |  |  |
| `created_at` | DATETIME | NN | db: now() |  |
| `updated_at` | DATETIME | NN | db: now() |  |
| `is_deleted` | BOOLEAN | NN | False |  |
| `deleted_at` | DATETIME |  |  |  |

Indexes: `ix_design_documents_customer_id` (customer_id); `ix_design_documents_design_request_id` (design_request_id); `ix_design_documents_discipline` (discipline); `ix_design_documents_doc_number` (doc_number) unique; `ix_design_documents_document_type` (document_type); `ix_design_documents_erp_project_id` (erp_project_id); `ix_design_documents_legacy_number` (legacy_number); `ix_design_documents_owner_id` (owner_id); `ix_design_documents_pm_project_id` (pm_project_id); `ix_design_documents_status` (status); `ix_design_documents_store_item_id` (store_item_id)

## `design_ecn_acknowledgements`

Model: `DesignEcnAcknowledgement`. One department's confirmation that it has acted on a released ECN

| Column | Type | Flags | Default | References |
|---|---|---|---|---|
| `id` | INTEGER | PK NN |  |  |
| `ecn_id` | INTEGER | NN |  | design_change_notices.id |
| `department` | VARCHAR(20) | NN |  |  |
| `acknowledged_by_id` | INTEGER |  |  | users.id |
| `acknowledged_at` | DATETIME |  |  |  |
| `remarks` | TEXT |  |  |  |
| `created_at` | DATETIME | NN | db: now() |  |
| `updated_at` | DATETIME | NN | db: now() |  |

Indexes: `ix_design_ecn_acknowledgements_ecn_id` (ecn_id)

## `design_ecr_votes`

Model: `DesignEcrVote`. 

| Column | Type | Flags | Default | References |
|---|---|---|---|---|
| `id` | INTEGER | PK NN |  |  |
| `ecr_id` | INTEGER | NN |  | design_change_requests.id |
| `user_id` | INTEGER | NN |  | users.id |
| `vote` | VARCHAR(10) | NN |  |  |
| `comment` | TEXT |  |  |  |
| `created_at` | DATETIME | NN | db: now() |  |
| `updated_at` | DATETIME | NN | db: now() |  |

Indexes: `ix_design_ecr_votes_ecr_id` (ecr_id)

## `design_events`

Model: `DesignEvent`. Human-readable workflow timeline + comment thread for a document

| Column | Type | Flags | Default | References |
|---|---|---|---|---|
| `id` | INTEGER | PK NN |  |  |
| `document_id` | INTEGER |  |  | design_documents.id |
| `revision_id` | INTEGER |  |  | design_document_revisions.id |
| `ecn_id` | INTEGER |  |  | design_change_notices.id |
| `bom_id` | INTEGER |  |  | design_boms.id |
| `bom_revision_id` | INTEGER |  |  | design_bom_revisions.id |
| `ecr_id` | INTEGER |  |  | design_change_requests.id |
| `submission_id` | INTEGER |  |  | design_customer_submissions.id |
| `request_id` | INTEGER |  |  | design_requests.id |
| `action` | VARCHAR(40) | NN |  |  |
| `comment` | TEXT |  |  |  |
| `actor_id` | INTEGER |  |  | users.id |
| `created_at` | DATETIME | NN | db: now() |  |

Indexes: `ix_design_events_bom_id` (bom_id); `ix_design_events_document_id` (document_id); `ix_design_events_ecn_id` (ecn_id); `ix_design_events_ecr_id` (ecr_id); `ix_design_events_request_id` (request_id); `ix_design_events_submission_id` (submission_id)

## `design_item_approved_makes`

Model: `DesignItemApprovedMake`. Technically approved make/model for an Item Master code — Design's

| Column | Type | Flags | Default | References |
|---|---|---|---|---|
| `id` | INTEGER | PK NN |  |  |
| `store_item_id` | INTEGER | NN |  | store_items.id |
| `make` | VARCHAR(150) | NN |  |  |
| `part_number` | VARCHAR(150) |  |  |  |
| `status` | VARCHAR(20) | NN | approved |  |
| `remarks` | TEXT |  |  |  |
| `approved_by_id` | INTEGER |  |  | users.id |
| `created_at` | DATETIME | NN | db: now() |  |
| `updated_at` | DATETIME | NN | db: now() |  |

Indexes: `ix_design_item_approved_makes_store_item_id` (store_item_id)

## `design_requests`

Model: `DesignRequest`. Incoming design work. The technical requirement is revisable: each

| Column | Type | Flags | Default | References |
|---|---|---|---|---|
| `id` | INTEGER | PK NN |  |  |
| `request_number` | VARCHAR(50) | NN U |  |  |
| `title` | VARCHAR(255) | NN |  |  |
| `source` | VARCHAR(20) | NN | internal |  |
| `crm_source` | VARCHAR(20) |  |  |  |
| `crm_record_id` | INTEGER |  |  |  |
| `crm_reference` | VARCHAR(255) |  |  |  |
| `customer_id` | INTEGER |  |  | crm_organizations.id |
| `pm_project_id` | INTEGER |  |  | pm_projects.id |
| `pm_milestone_id` | INTEGER |  |  | pm_project_milestones.id |
| `erp_project_id` | INTEGER |  |  | erp_projects.id |
| `order_project_id` | INTEGER |  |  | pm_projects.id |
| `order_project_element_id` | INTEGER |  |  | pm_project_elements.id |
| `requirement` | TEXT | NN |  |  |
| `requirement_revision` | INTEGER | NN | 0 |  |
| `requirement_revised_at` | DATETIME |  |  |  |
| `reviewed_revision` | INTEGER | NN | -1 |  |
| `reviewed_at` | DATETIME |  |  |  |
| `priority` | VARCHAR(20) | NN | standard |  |
| `due_date` | DATE |  |  |  |
| `status` | VARCHAR(20) | NN | open |  |
| `waiting_on` | VARCHAR(20) | NN | design |  |
| `waiting_note` | TEXT |  |  |  |
| `lead_designer_id` | INTEGER |  |  | users.id |
| `requested_by_id` | INTEGER |  |  | users.id |
| `closed_at` | DATETIME |  |  |  |
| `close_reason` | TEXT |  |  |  |
| `created_at` | DATETIME | NN | db: now() |  |
| `updated_at` | DATETIME | NN | db: now() |  |
| `is_deleted` | BOOLEAN | NN | False |  |
| `deleted_at` | DATETIME |  |  |  |

Indexes: `ix_design_requests_lead_designer_id` (lead_designer_id); `ix_design_requests_order_project_element_id` (order_project_element_id); `ix_design_requests_order_project_id` (order_project_id); `ix_design_requests_pm_milestone_id` (pm_milestone_id); `ix_design_requests_pm_project_id` (pm_project_id); `ix_design_requests_request_number` (request_number) unique; `ix_design_requests_status` (status)

## `design_requirement_revisions`

Model: `DesignRequirementRevision`. History of a request's requirement text — revision 0 is the original.

| Column | Type | Flags | Default | References |
|---|---|---|---|---|
| `id` | INTEGER | PK NN |  |  |
| `request_id` | INTEGER | NN |  | design_requests.id |
| `revision` | INTEGER | NN |  |  |
| `requirement` | TEXT | NN |  |  |
| `change_note` | TEXT |  |  |  |
| `revised_by_id` | INTEGER |  |  | users.id |
| `created_at` | DATETIME | NN | db: now() |  |
| `updated_at` | DATETIME | NN | db: now() |  |

Indexes: `ix_design_requirement_revisions_request_id` (request_id)

## `design_review_results`

Model: `DesignReviewResult`. One checklist answer from one check of a revision (document or BOM).

| Column | Type | Flags | Default | References |
|---|---|---|---|---|
| `id` | INTEGER | PK NN |  |  |
| `revision_id` | INTEGER |  |  | design_document_revisions.id |
| `bom_revision_id` | INTEGER |  |  | design_bom_revisions.id |
| `cycle` | INTEGER | NN | 0 |  |
| `checklist_item_id` | INTEGER |  |  | design_checklist_items.id |
| `item_text` | VARCHAR(500) | NN |  |  |
| `result` | VARCHAR(10) | NN |  |  |
| `remark` | TEXT |  |  |  |
| `reviewer_id` | INTEGER |  |  | users.id |
| `created_at` | DATETIME | NN | db: now() |  |
| `updated_at` | DATETIME | NN | db: now() |  |

Indexes: `ix_design_review_results_bom_revision_id` (bom_revision_id); `ix_design_review_results_revision_id` (revision_id)

## `design_revision_files`

Model: `DesignRevisionFile`. A file on one revision, stored in SharePoint under

| Column | Type | Flags | Default | References |
|---|---|---|---|---|
| `id` | INTEGER | PK NN |  |  |
| `revision_id` | INTEGER | NN |  | design_document_revisions.id |
| `file_role` | VARCHAR(20) | NN | primary |  |
| `file_name` | VARCHAR(255) | NN |  |  |
| `sharepoint_path` | VARCHAR(1000) |  |  |  |
| `sharepoint_url` | VARCHAR(2000) |  |  |  |
| `file_size` | BIGINT |  |  |  |
| `mime_type` | VARCHAR(150) |  |  |  |
| `uploaded_by_id` | INTEGER |  |  | users.id |
| `created_at` | DATETIME | NN | db: now() |  |
| `updated_at` | DATETIME | NN | db: now() |  |
| `is_deleted` | BOOLEAN | NN | False |  |
| `deleted_at` | DATETIME |  |  |  |

Indexes: `ix_design_revision_files_revision_id` (revision_id)

## `design_settings`

Model: `DesignSetting`. Single-row Design configuration (row id 1). Plain values the Design

| Column | Type | Flags | Default | References |
|---|---|---|---|---|
| `id` | INTEGER | PK NN |  |  |
| `customer_response_days` | INTEGER | NN | 14 |  |
| `review_overdue_days` | INTEGER | NN | 7 |  |
| `default_approver_id` | INTEGER |  |  | users.id |
| `change_board_member_ids` | JSON |  | fn |  |
| `ecn_acknowledger_ids` | JSON |  | fn |  |
| `updated_by_id` | INTEGER |  |  | users.id |
| `created_at` | DATETIME | NN | db: now() |  |
| `updated_at` | DATETIME | NN | db: now() |  |

## `design_standard_parts`

Model: `DesignStandardPart`. A reusable part designers should pick before drawing a new one —

| Column | Type | Flags | Default | References |
|---|---|---|---|---|
| `id` | INTEGER | PK NN |  |  |
| `store_item_id` | INTEGER | NN |  | store_items.id |
| `document_id` | INTEGER |  |  | design_documents.id |
| `standard_id` | INTEGER |  |  | design_standards.id |
| `discipline` | VARCHAR(30) | NN | mechanical |  |
| `notes` | TEXT |  |  |  |
| `created_by_id` | INTEGER |  |  | users.id |
| `created_at` | DATETIME | NN | db: now() |  |
| `updated_at` | DATETIME | NN | db: now() |  |
| `is_deleted` | BOOLEAN | NN | False |  |
| `deleted_at` | DATETIME |  |  |  |

## `design_standards`

Model: `DesignStandard`. A standard the drawings are made to (RDSO spec, IS, EN, customer

| Column | Type | Flags | Default | References |
|---|---|---|---|---|
| `id` | INTEGER | PK NN |  |  |
| `body` | VARCHAR(20) | NN |  |  |
| `code` | VARCHAR(100) | NN |  |  |
| `title` | VARCHAR(255) | NN |  |  |
| `version` | VARCHAR(50) |  |  |  |
| `is_current` | BOOLEAN | NN | True |  |
| `remarks` | TEXT |  |  |  |
| `sharepoint_path` | VARCHAR(1000) |  |  |  |
| `file_name` | VARCHAR(255) |  |  |  |
| `file_size` | BIGINT |  |  |  |
| `created_by_id` | INTEGER |  |  | users.id |
| `created_at` | DATETIME | NN | db: now() |  |
| `updated_at` | DATETIME | NN | db: now() |  |
| `is_deleted` | BOOLEAN | NN | False |  |
| `deleted_at` | DATETIME |  |  |  |

Indexes: `ix_design_standards_code` (code)

## `design_submission_comments`

Model: `DesignSubmissionComment`. A customer comment turned into an action for a designer.

| Column | Type | Flags | Default | References |
|---|---|---|---|---|
| `id` | INTEGER | PK NN |  |  |
| `submission_id` | INTEGER | NN |  | design_customer_submissions.id |
| `document_id` | INTEGER |  |  | design_documents.id |
| `comment` | TEXT | NN |  |  |
| `assigned_to_id` | INTEGER |  |  | users.id |
| `status` | VARCHAR(10) | NN | open |  |
| `resolution` | TEXT |  |  |  |
| `closed_by_id` | INTEGER |  |  | users.id |
| `closed_at` | DATETIME |  |  |  |
| `created_by_id` | INTEGER |  |  | users.id |
| `created_at` | DATETIME | NN | db: now() |  |
| `updated_at` | DATETIME | NN | db: now() |  |

Indexes: `ix_design_submission_comments_assigned_to_id` (assigned_to_id); `ix_design_submission_comments_document_id` (document_id); `ix_design_submission_comments_submission_id` (submission_id)

## `design_submission_lines`

Model: `DesignSubmissionLine`. One drawing revision on a submission and the customer's verdict on it.

| Column | Type | Flags | Default | References |
|---|---|---|---|---|
| `id` | INTEGER | PK NN |  |  |
| `submission_id` | INTEGER | NN |  | design_customer_submissions.id |
| `document_id` | INTEGER | NN |  | design_documents.id |
| `revision_id` | INTEGER | NN |  | design_document_revisions.id |
| `response` | VARCHAR(30) | NN | pending |  |
| `response_comment` | TEXT |  |  |  |
| `created_at` | DATETIME | NN | db: now() |  |
| `updated_at` | DATETIME | NN | db: now() |  |

Indexes: `ix_design_submission_lines_document_id` (document_id); `ix_design_submission_lines_revision_id` (revision_id); `ix_design_submission_lines_submission_id` (submission_id)

## `design_task_deliverables`

Model: `DesignTaskDeliverable`. Links a Project Management task (pm_project_tasks) to the drawing or

| Column | Type | Flags | Default | References |
|---|---|---|---|---|
| `id` | INTEGER | PK NN |  |  |
| `pm_task_id` | INTEGER | NN |  | pm_project_tasks.id |
| `document_id` | INTEGER |  |  | design_documents.id |
| `bom_id` | INTEGER |  |  | design_boms.id |
| `created_by_id` | INTEGER |  |  | users.id |
| `created_at` | DATETIME | NN | db: now() |  |
| `updated_at` | DATETIME | NN | db: now() |  |

Indexes: `ix_design_task_deliverables_bom_id` (bom_id); `ix_design_task_deliverables_document_id` (document_id); `ix_design_task_deliverables_pm_task_id` (pm_task_id)

## `design_team_members`

Model: `DesignTeamMember`. Who is on the Design team and in what role. Empty team = not set up

| Column | Type | Flags | Default | References |
|---|---|---|---|---|
| `id` | INTEGER | PK NN |  |  |
| `user_id` | INTEGER | NN |  | users.id |
| `role` | VARCHAR(20) | NN | designer |  |
| `created_at` | DATETIME | NN | db: now() |  |
| `updated_at` | DATETIME | NN | db: now() |  |

## `design_templates`

Model: `DesignTemplate`. Title block, drawing sheet, BOM sheet, transmittal, ECN notice

| Column | Type | Flags | Default | References |
|---|---|---|---|---|
| `id` | INTEGER | PK NN |  |  |
| `kind` | VARCHAR(30) | NN |  |  |
| `name` | VARCHAR(255) | NN |  |  |
| `description` | TEXT |  |  |  |
| `file_name` | VARCHAR(255) | NN |  |  |
| `sharepoint_path` | VARCHAR(1000) | NN |  |  |
| `file_size` | BIGINT |  |  |  |
| `created_by_id` | INTEGER |  |  | users.id |
| `created_at` | DATETIME | NN | db: now() |  |
| `updated_at` | DATETIME | NN | db: now() |  |
| `is_deleted` | BOOLEAN | NN | False |  |
| `deleted_at` | DATETIME |  |  |  |

