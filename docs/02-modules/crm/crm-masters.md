---
doc_id: ERP-MOD-CRM-004
title: CRM - Masters and lists (payment terms, document categories, product catalogue)
category: Module
status: Draft
version: 1.0
owner: Vineet Sharma (Project Lead)
audience: CRM administrators, BD users, developers
last_verified: 2026-12-07
review_cycle: Monthly
source_commit: 3cdd5ead plus uncommitted working-tree changes
sources: backend/app/modules/crm/routes/payment_terms.py, backend/app/modules/crm/routes/products.py, backend/app/modules/crm/routes/product_categories.py, backend/app/modules/crm/routes/document_categories.py, backend/app/modules/crm/models/payment_term.py, backend/app/modules/crm/models/product.py, backend/app/modules/crm/models/product_category.py, backend/app/modules/crm/models/document_category.py, backend/app/modules/crm/schemas/payment_term.py, backend/app/modules/crm/schemas/product.py, backend/app/modules/crm/schemas/product_category.py, backend/app/modules/crm/schemas/document_category.py, backend/app/modules/crm/routes/settings.py, backend/app/modules/crm/routes/documents.py, backend/app/modules/crm/routes/workflow.py, backend/app/modules/crm/settings.py, backend/app/modules/products/linking.py, backend/app/modules/products/models/product.py, backend/app/modules/products/routes/products.py, backend/app/core/permission_registry.py, backend/alembic/versions/b7e3c1d9f4a2_crm_document_categories.py, frontend/src/app/dashboard/crm/settings/page.tsx, frontend/src/app/dashboard/crm/payment-terms/page.tsx, frontend/src/components/crm/masters/, frontend/src/components/crm/CrmDocumentFolder.tsx, frontend/src/components/crm/InquiryDetailPanel.tsx, frontend/src/lib/api.ts
---

# CRM - Masters and lists (payment terms, document categories, product catalogue)

This document covers the small lists that CRM forms pick from: payment terms, document categories, and the older CRM product catalogue and product categories. It also states how CRM reaches the product master that belongs to the Products tab. The notification rules and the quotation approval limits that sit on the same Settings page are in [crm-settings-and-access.md](crm-settings-and-access.md). Quotations, which use the payment terms and the product master, are in [quotations.md](quotations.md). The Documents tab of an inquiry or tender, which uses the document categories, is in [inquiries.md](inquiries.md) and [tenders.md](tenders.md). Customer organizations are in [organizations-and-customer-master.md](organizations-and-customer-master.md).

Generated references: [CRM API](../../03-reference/api/crm.md), [CRM tables](../../03-reference/database/crm.md), [Products API](../../03-reference/api/products.md), [Products tables](../../03-reference/database/products.md), [permissions](../../03-reference/permissions.md).

## 1. Place in the business flow

These lists support the BD step (inquiry, tender, quotation). A payment term feeds the terms text of a quotation; a document category labels a file uploaded to an inquiry or tender; the product catalogue is the legacy source that the Products master replaced (`backend/app/modules/crm/models/payment_term.py:9`, `backend/app/modules/crm/models/document_category.py:9`, `backend/app/modules/crm/models/product.py:9`).

## 2. Screens

| Screen | Route | Purpose | Source |
|---|---|---|---|
| CRM settings | `/dashboard/crm/settings` | The Settings page of the CRM module. The block "Lists used in CRM forms" comes first, followed by the quotation approval settings and the notification rules | `frontend/src/app/dashboard/crm/settings/page.tsx:8`, `frontend/src/app/dashboard/crm/settings/page.tsx:12` |
| Payment Terms (old route) | `/dashboard/crm/payment-terms` | Redirects to `/dashboard/crm/settings?section=payment-terms` | `frontend/src/app/dashboard/crm/payment-terms/page.tsx:9` |
| Products tab | `/dashboard/products` | The product master (Products module), shown as a CRM tab | `frontend/src/components/crm/CrmNav.tsx:19`, `frontend/src/components/crm/CrmNav.tsx:20` |

The Settings page needs the CRM app and View on the CRM Settings tab. Where the old Masters tab and Bulk Import tab went is written in the navigation comment: categories, payment terms and notification rules live under Settings (`frontend/src/components/crm/CrmNav.tsx:24`, `frontend/src/components/crm/CrmNav.tsx:25`). Settings opens from a gear next to the bell, not from a tab (`frontend/src/components/crm/CrmNav.tsx:120`). The page itself checks View on the Settings tab through `useCrmTabAccess('settings')` (`frontend/src/app/dashboard/crm/settings/page.tsx:9`). The page is built on the shared module settings page with the Lists block as its lead section (`frontend/src/app/dashboard/crm/settings/page.tsx:12`, `frontend/src/app/dashboard/crm/settings/page.tsx:14`).

The mobile app has the same two lists in its CRM settings: sub-tabs "Payment Terms" and "Document Categories", which call `/crm/payment-terms` and `/crm/document-categories`, and a third "Settings" sub-tab. The mobile quotation form also reads the payment terms and offers each saved term in its "Reuse terms" picker ("Saved payment term · <label>"); it does not create terms, and a search of `crm_quotations.dart` finds no call to `/crm/payment-terms` other than the read (`mobile/lib/modules/crm/crm_reports_settings.dart:270`, `mobile/lib/modules/crm/crm_reports_settings.dart:280`, `mobile/lib/modules/crm/crm_reports_settings.dart:286`, `mobile/lib/modules/crm/crm_quotations.dart:686`, `mobile/lib/modules/crm/crm_quotations.dart:760`, `mobile/lib/modules/crm/crm_quotations.dart:764`).

### 2.1 The Lists block

| Element | Behaviour | Source |
|---|---|---|
| Heading and text | "Lists used in CRM forms"; "Payment terms and document categories offered in inquiries, tenders and quotations. Add, edit or remove entries any time — changes show up in the forms straight away." | `frontend/src/components/crm/masters/CrmListsSection.tsx:35`, `frontend/src/components/crm/masters/CrmListsSection.tsx:36` |
| Chips | "Payment Terms" (default) and "Document Categories" | `frontend/src/components/crm/masters/CrmListsSection.tsx:15`, `frontend/src/components/crm/masters/CrmListsSection.tsx:41` |
| Deep link | `?section=payment-terms` or `?section=document-categories` opens that list; anything else opens Payment Terms | `frontend/src/components/crm/masters/CrmListsSection.tsx:21` |

The block has no permission test of its own. The add, edit and delete buttons inside each list show with Edit on the CRM Settings tab (`frontend/src/components/crm/masters/PaymentTermsManager.tsx:28`, `frontend/src/components/crm/masters/DocumentCategoriesManager.tsx:21`). The component comment records that Products and Product Categories were removed from this block on 2026-10-28: an inquiry's product is free text, and quotation lines pick from the product master (`frontend/src/components/crm/masters/CrmListsSection.tsx:5`).

### 2.2 Payment Terms list

| Element | Text or behaviour | Source |
|---|---|---|
| Table | Columns "Label" and "Description"; rows come newest first; empty text "No payment terms yet."; loading "Loading…" | `frontend/src/components/crm/masters/PaymentTermsManager.tsx:148`, `frontend/src/components/crm/masters/PaymentTermsManager.tsx:157` |
| Add | Button "+ Add Payment Term", shown with Settings Edit | `frontend/src/components/crm/masters/PaymentTermsManager.tsx:96` |
| Form | Sheet "Add Payment Term" / "Edit Payment Term", subtitle "Offered in the quotation Payment Terms picker."; fields "Label" (required) and "Description / Terms Text"; buttons "Cancel" and "Save Payment Term" / "Save Changes" | `frontend/src/components/crm/masters/PaymentTermsManager.tsx:117`, `frontend/src/components/crm/masters/PaymentTermsManager.tsx:130`, `frontend/src/components/crm/masters/PaymentTermsManager.tsx:134` |
| Row buttons | "Edit" with Settings Edit; "Delete" with Settings Edit and only for the creator of the entry or an admin | `frontend/src/components/crm/masters/PaymentTermsManager.tsx:29`, `frontend/src/components/crm/masters/PaymentTermsManager.tsx:164`, `frontend/src/components/crm/masters/PaymentTermsManager.tsx:165` |
| Delete confirmation | "Delete payment term?" - "Delete payment term "<label>"? It disappears from the quotation pickers and cannot be undone." | `frontend/src/components/crm/masters/PaymentTermsManager.tsx:103`, `frontend/src/components/crm/masters/PaymentTermsManager.tsx:104` |
| Failure dialogs | "Cannot Save Payment Term" (form banner text "Failed to save payment term."), "Cannot Load Payment Terms", "Cannot Delete Payment Term" with the server's reason or "The payment term was not deleted. Reload the page and try again; if it persists, check your CRM access." | `frontend/src/components/crm/masters/PaymentTermsManager.tsx:33`, `frontend/src/components/crm/masters/PaymentTermsManager.tsx:68`, `frontend/src/components/crm/masters/PaymentTermsManager.tsx:43`, `frontend/src/components/crm/masters/PaymentTermsManager.tsx:80` |

### 2.3 Document Categories list

| Element | Text or behaviour | Source |
|---|---|---|
| Heading | "Document Categories"; "The Category choices when uploading a Client or Internal document on an inquiry or tender." | `frontend/src/components/crm/masters/DocumentCategoriesManager.tsx:84`, `frontend/src/components/crm/masters/DocumentCategoriesManager.tsx:85` |
| Table | Columns "Category" and "Documents" (the number of documents filed under the label); rows A-Z; empty text "No document categories yet. Uploads will be filed as "Other" until you add one." | `frontend/src/components/crm/masters/DocumentCategoriesManager.tsx:146`, `frontend/src/components/crm/masters/DocumentCategoriesManager.tsx:155`, `frontend/src/components/crm/masters/DocumentCategoriesManager.tsx:160` |
| Add and form | Button "+ Add Document Category"; sheet "Add Document Category" / "Edit Document Category"; field "Category Name" (required, at most 100 characters); buttons "Save Category" / "Save Changes" | `frontend/src/components/crm/masters/DocumentCategoriesManager.tsx:93`, `frontend/src/components/crm/masters/DocumentCategoriesManager.tsx:114`, `frontend/src/components/crm/masters/DocumentCategoriesManager.tsx:127`, `frontend/src/components/crm/masters/DocumentCategoriesManager.tsx:118` |
| Rename hint | Shown while editing a category that has documents: "Renaming also re-labels the N document(s) already filed under "<label>"." | `frontend/src/components/crm/masters/DocumentCategoriesManager.tsx:130`, `frontend/src/components/crm/masters/DocumentCategoriesManager.tsx:132` |
| Row buttons | "Edit" and "Delete", both with Settings Edit (no creator rule) | `frontend/src/components/crm/masters/DocumentCategoriesManager.tsx:162`, `frontend/src/components/crm/masters/DocumentCategoriesManager.tsx:163` |
| Delete confirmation | "Delete document category?" - "Delete "<label>"? It disappears from the upload Category picker." plus, when documents exist, " The N document(s) already filed under it keep this label." | `frontend/src/components/crm/masters/DocumentCategoriesManager.tsx:100`, `frontend/src/components/crm/masters/DocumentCategoriesManager.tsx:101` |
| Failure texts | "The document category was not saved. Check the name is not empty or already used, then try again."; "The document category was not deleted. Reload the page and try again; if it persists, check you have CRM Settings › Edit access."; titles "Cannot Save Document Category", "Cannot Load Document Categories", "Cannot Delete Document Category" | `frontend/src/components/crm/masters/DocumentCategoriesManager.tsx:62`, `frontend/src/components/crm/masters/DocumentCategoriesManager.tsx:74`, `frontend/src/components/crm/masters/DocumentCategoriesManager.tsx:25`, `frontend/src/components/crm/masters/DocumentCategoriesManager.tsx:37` |

## 3. Data model

| Table | Fields | Rules | Source |
|---|---|---|---|
| `crm_payment_terms` | `id`, `label` (text 150, required), `description` (text), `created_by_id`, timestamps, soft delete (`is_deleted`, `deleted_at`) | company-wide catalogue; the quotation takes the text as free text, there is no link between a quotation and a term | `backend/app/modules/crm/models/payment_term.py:8` |
| `crm_document_categories` | `id`, `label` (text 100, required), `created_by_id`, timestamps, soft delete | documents store the label as text | `backend/app/modules/crm/models/document_category.py:8` |
| `crm_products` | `id`, `name` (255, required), `model_number` (150), `category` (100), `unit` (50), `default_price`, `description`, `created_by_id`, `product_id` (a link to the product master, set null when that product is deleted), timestamps, soft delete | the legacy CRM catalogue | `backend/app/modules/crm/models/product.py:8`, `backend/app/modules/crm/models/product.py:22` |
| `crm_product_categories` | `id`, `name` (100, required, unique), `created_by_id`, timestamps, soft delete | list of category names | `backend/app/modules/crm/models/product_category.py:8` |

The database holds the four tables; the full column and index list is in the generated [CRM tables](../../03-reference/database/crm.md). The `crm_products` table is still referenced by the sales order line column `crm_product_id`, which the model comment calls legacy read-only history (`backend/app/modules/sales/models/order.py:233`).

## 4. Routes and rules

All four routers are included under `/api/v1` (`backend/app/main.py:798`, `backend/app/main.py:799`, `backend/app/main.py:800`, `backend/app/main.py:801`). The pattern is the same for all of them: any user with the CRM app may read the list, because every CRM form needs it; changing the list needs Edit on the CRM Settings tab, `crm:settings:edit`.

| Method and path | Permission | Purpose | Source |
|---|---|---|---|
| GET `/crm/payment-terms` | app access `crm` | List, newest first | `backend/app/modules/crm/routes/payment_terms.py:18`, `backend/app/modules/crm/routes/payment_terms.py:24` |
| POST `/crm/payment-terms` | `crm:settings:edit` | Create | `backend/app/modules/crm/routes/payment_terms.py:27`, `backend/app/modules/crm/routes/payment_terms.py:31` |
| PATCH `/crm/payment-terms/{term_id}` | `crm:settings:edit` | Edit label and description | `backend/app/modules/crm/routes/payment_terms.py:40`, `backend/app/modules/crm/routes/payment_terms.py:45` |
| DELETE `/crm/payment-terms/{term_id}` | `crm:settings:edit`, creator or admin | Soft delete | `backend/app/modules/crm/routes/payment_terms.py:58`, `backend/app/modules/crm/routes/payment_terms.py:62`, `backend/app/modules/crm/routes/payment_terms.py:67` |
| GET `/crm/document-categories` | app access `crm` | List A-Z with `document_count` | `backend/app/modules/crm/routes/document_categories.py:61`, `backend/app/modules/crm/routes/document_categories.py:68` |
| POST `/crm/document-categories` | `crm:settings:edit` | Create | `backend/app/modules/crm/routes/document_categories.py:71`, `backend/app/modules/crm/routes/document_categories.py:75` |
| PATCH `/crm/document-categories/{category_id}` | `crm:settings:edit` | Rename | `backend/app/modules/crm/routes/document_categories.py:84`, `backend/app/modules/crm/routes/document_categories.py:89` |
| DELETE `/crm/document-categories/{category_id}` | `crm:settings:edit` | Soft delete | `backend/app/modules/crm/routes/document_categories.py:108`, `backend/app/modules/crm/routes/document_categories.py:112` |
| GET `/crm/products` | app access `crm` | Legacy catalogue, newest first, optional `search` on name, model number and category | `backend/app/modules/crm/routes/products.py:20`, `backend/app/modules/crm/routes/products.py:28`, `backend/app/modules/crm/routes/products.py:33` |
| POST `/crm/products` | `crm:settings:edit` | Create | `backend/app/modules/crm/routes/products.py:36`, `backend/app/modules/crm/routes/products.py:40` |
| PATCH `/crm/products/{product_id}` | `crm:settings:edit` | Edit | `backend/app/modules/crm/routes/products.py:61`, `backend/app/modules/crm/routes/products.py:66` |
| DELETE `/crm/products/{product_id}` | `crm:settings:edit`, creator or admin | Soft delete | `backend/app/modules/crm/routes/products.py:79`, `backend/app/modules/crm/routes/products.py:83`, `backend/app/modules/crm/routes/products.py:88` |
| GET `/crm/product-categories` | app access `crm` | List A-Z | `backend/app/modules/crm/routes/product_categories.py:18`, `backend/app/modules/crm/routes/product_categories.py:24` |
| POST `/crm/product-categories` | `crm:settings:edit` | Create | `backend/app/modules/crm/routes/product_categories.py:27`, `backend/app/modules/crm/routes/product_categories.py:31` |
| PATCH `/crm/product-categories/{category_id}` | `crm:settings:edit` | Rename | `backend/app/modules/crm/routes/product_categories.py:46`, `backend/app/modules/crm/routes/product_categories.py:51` |
| DELETE `/crm/product-categories/{category_id}` | `crm:settings:edit`, creator or admin | Soft delete | `backend/app/modules/crm/routes/product_categories.py:74`, `backend/app/modules/crm/routes/product_categories.py:78`, `backend/app/modules/crm/routes/product_categories.py:85` |

The company-wide delete rule here is "creator or admin": `_can_modify` is true for an admin or when `created_by_id` equals the user. The same helper is repeated in three route files (`backend/app/modules/crm/routes/payment_terms.py:14`, `backend/app/modules/crm/routes/products.py:16`, `backend/app/modules/crm/routes/product_categories.py:14`). The comment on edit states the owner's decision of 2026-11-14: the Settings Edit tick decides who edits a list, with no creator rule (`backend/app/modules/crm/routes/payment_terms.py:50`).

### 4.1 Payment terms

- Create and edit have no checks beyond the schema: `label` is a required text, `description` is optional. Neither route rejects a blank label or a repeated label (`backend/app/modules/crm/schemas/payment_term.py:5`, `backend/app/modules/crm/schemas/payment_term.py:10`). The form marks the label required in the browser (`frontend/src/components/crm/masters/PaymentTermsManager.tsx:131`).
- Errors: 404 "Payment term not found" for edit and delete of a missing or deleted entry; 403 "Only the creator or an admin can delete this payment term." (`backend/app/modules/crm/routes/payment_terms.py:49`, `backend/app/modules/crm/routes/payment_terms.py:65`, `backend/app/modules/crm/routes/payment_terms.py:68`).
- Delete is a soft delete; the entry disappears from the list and from the quotation picker, quotations already written keep their text because they hold a copy (`backend/app/modules/crm/routes/payment_terms.py:69`, `backend/app/modules/crm/models/payment_term.py:9`).

How a payment term is used. The quotation editor loads the list and offers each entry with a label or a description under the group "Saved payment terms", next to "Earlier quotations". Picking one puts its text into the terms editor; an editor that already holds text asks before the text is replaced. The description (or the label when there is no description) is split into clauses and shown as a list (`frontend/src/components/crm/InquiryDetailPanel.tsx:668`, `frontend/src/components/crm/InquiryDetailPanel.tsx:713`, `frontend/src/components/crm/InquiryDetailPanel.tsx:719`, `frontend/src/components/crm/InquiryDetailPanel.tsx:721`, `frontend/src/components/crm/InquiryDetailPanel.tsx:723`). The quotation keeps the text in its own Terms & Conditions field `terms_html`, which is what the quotation prints when set; the older text columns `payment_terms`, `quote_conditions` and `notes` stay for older quotations and the mobile app (`backend/app/modules/crm/models/inquiry.py:162`, `backend/app/modules/crm/models/inquiry.py:181`, `backend/app/modules/crm/models/inquiry.py:184`). The quotation itself is described in [quotations.md](quotations.md).

### 4.2 Document categories

| Rule | Behaviour | Source |
|---|---|---|
| Label cleaning | Runs of spaces are collapsed to one and the ends trimmed | `backend/app/modules/crm/routes/document_categories.py:46` |
| Empty | 422 "Enter a category name." | `backend/app/modules/crm/routes/document_categories.py:47`, `backend/app/modules/crm/routes/document_categories.py:48` |
| Too long | 422 "Category name is too long — keep it to 100 characters." (limit 100) | `backend/app/modules/crm/routes/document_categories.py:49`, `backend/app/modules/crm/routes/document_categories.py:50` |
| Reserved names | The labels the system writes itself cannot be used, compared in lower case: "Technical Offer Request" (the sent technical requirement PDF), "rnd_response" (R&D replies) and "discussion". 422 "\"<label>\" is used by the system for generated documents. Pick a different name." | `backend/app/modules/crm/routes/document_categories.py:20`, `backend/app/modules/crm/routes/document_categories.py:22`, `backend/app/modules/crm/routes/document_categories.py:51`, `backend/app/modules/crm/services/technical_offer.py:32`, `backend/app/modules/crm/services/requirement_movement.py:28` |
| Duplicate | Case-insensitive among live categories. 409 "A document category named \"<label>\" already exists." | `backend/app/modules/crm/routes/document_categories.py:53`, `backend/app/modules/crm/routes/document_categories.py:57` |
| Not found | 404 "Document category not found — it may have been deleted. Reload the list." (edit) and "Document category not found — it may already have been deleted. Reload the list." (delete) | `backend/app/modules/crm/routes/document_categories.py:93`, `backend/app/modules/crm/routes/document_categories.py:118` |
| Rename | The label of the category changes, and every document filed under the old label in the folders `client` and `internal` is re-labelled to the new one in the same save | `backend/app/modules/crm/routes/document_categories.py:19`, `backend/app/modules/crm/routes/document_categories.py:94`, `backend/app/modules/crm/routes/document_categories.py:99` |
| Delete | Soft delete. Documents already filed keep their label; the category leaves the upload picker | `backend/app/modules/crm/routes/document_categories.py:114`, `backend/app/modules/crm/routes/document_categories.py:119` |
| Count | `document_count` is the number of live documents in the folders `client` and `internal` per label | `backend/app/modules/crm/routes/document_categories.py:29`, `backend/app/modules/crm/routes/document_categories.py:36` |

Default content. The migration that created the table inserted the categories of its `DEFAULTS` list: RFQ, Tender Notice, BOQ, Technical Specifications, Drawings, Cost Sheet, Quotation, Purchase Documents, Approval Documents, Other (`backend/alembic/versions/b7e3c1d9f4a2_crm_document_categories.py:17`). The live list may differ (Open questions).

How a category is used. The Documents tab of an inquiry or tender, when the user may add files, loads the list and offers it as the "Category" choice of the upload. The choices are sorted A-Z with "Other" last, and the default pick is "Other" when it exists, otherwise the first one; if the list is empty or cannot be loaded, "Other" is used and the page says: "Could not load the document categories, so uploads will be filed as "Other". Reload the page to try again." (`frontend/src/components/crm/CrmDocumentFolder.tsx:68`, `frontend/src/components/crm/CrmDocumentFolder.tsx:82`, `frontend/src/components/crm/CrmDocumentFolder.tsx:86`, `frontend/src/components/crm/CrmDocumentFolder.tsx:88`, `frontend/src/components/crm/CrmDocumentFolder.tsx:222`). The upload sends the label as text. The server stores whatever label arrives and does not check it against this list (`backend/app/modules/crm/routes/documents.py:119`, `backend/app/modules/crm/routes/documents.py:158`).

### 4.3 Legacy product catalogue and product categories

These routes are live but no screen of the portal calls them. The API client still defines the methods `listProducts`, `createProduct`, `updateProduct`, `deleteProduct`, `listProductCategories`, `createProductCategory`, `updateProductCategory` and `deleteProductCategory`, and no component uses them (`frontend/src/lib/api.ts:793`, `frontend/src/lib/api.ts:798`, `frontend/src/lib/api.ts:802`, `frontend/src/lib/api.ts:805`).

Product catalogue rules:

- Create: a live product with the same name and the same model number (or both without a model number), compared case-insensitively, gives 409 "A product with this name and model number already exists". A database integrity error is turned into the same message (`backend/app/modules/crm/routes/products.py:42`, `backend/app/modules/crm/routes/products.py:48`, `backend/app/modules/crm/routes/products.py:52`).
- Edit applies the fields sent, with no duplicate check (`backend/app/modules/crm/routes/products.py:72`).
- Errors: 404 "Product not found"; 403 "Only the creator or an admin can delete this product." (`backend/app/modules/crm/routes/products.py:70`, `backend/app/modules/crm/routes/products.py:89`).
- Fields of the payload: name (required), model number, category, unit, default price, description (`backend/app/modules/crm/schemas/product.py:5`).

Product category rules:

- Create: a live category with the same name (trimmed, case-insensitive) is not an error; the route returns that category with status 201 and creates nothing (`backend/app/modules/crm/routes/product_categories.py:33`, `backend/app/modules/crm/routes/product_categories.py:37`).
- Rename to a name another live category already has: status 400 "A product category with this name already exists." (`backend/app/modules/crm/routes/product_categories.py:62`, `backend/app/modules/crm/routes/product_categories.py:67`).
- Errors: 404 "Product category not found"; 403 "Only the creator or an admin can delete this product category." (`backend/app/modules/crm/routes/product_categories.py:57`, `backend/app/modules/crm/routes/product_categories.py:86`).

## 5. Link to the Products module (product master)

The product master is a different table, `products`, held by the Products module and shown as the CRM tab "Products" at `/dashboard/products` (`backend/app/modules/products/models/product.py:41`, `backend/app/modules/products/models/product.py:47`, `frontend/src/components/crm/CrmNav.tsx:20`). Its routes sit under `/products` and need View on `crm:products`; creating and editing need the same tab's Create and Edit; pricing conditions are the feature `crm:products.pricing` (`backend/app/modules/products/routes/products.py:26`, `backend/app/modules/products/routes/products.py:28`, `backend/app/modules/products/routes/products.py:29`, `backend/app/modules/products/routes/price_conditions.py:36`). The permission registry gives the CRM module the tab `products` with the actions view, create, edit, delete (`backend/app/core/permission_registry.py:93`). The legacy tab names `products`, `applications` and `product_mapping` are mapped to `crm:products` for roles saved before the move (`backend/app/core/permission_registry.py:429`, `backend/app/core/permission_registry.py:504`). The screens, fields and rules of the master are documented with the Products module; this section states only how CRM reads it.

Product master values that CRM relies on:

| Item | Values | Source |
|---|---|---|
| Product types | `vehicle` (Rail-road vehicle), `rail_bound_vehicle` (Rail bound vehicle), `application` (Application) | `backend/app/modules/products/models/product.py:20`, `backend/app/modules/products/models/product.py:21` |
| Product status | `development` (In development), `active` (Active), `phased_out` (Phased out), `discontinued` (Discontinued) | `backend/app/modules/products/models/product.py:28`, `backend/app/modules/products/models/product.py:29` |
| Quotable statuses | `active` and `development` only | `backend/app/modules/crm/routes/workflow.py:68` |
| Code | A running number per type (01, 02, ...) given by the system; the unique key is type plus code | `backend/app/modules/products/models/product.py:48`, `backend/app/modules/products/models/product.py:52` |

### 5.1 Where CRM reads the product master

| CRM place | What it does | Source |
|---|---|---|
| Quotation line product list | `GET /crm/quotation-products` returns the products with status `active` or `development`, ordered by code. Applications are returned as a separate list. The route sits under the quotation View feature because CRM users may not have the Products tab | `backend/app/modules/crm/routes/workflow.py:132`, `backend/app/modules/crm/routes/workflow.py:133`, `backend/app/modules/crm/routes/workflow.py:137`, `backend/app/modules/crm/routes/workflow.py:142` |
| Quotation line price | `GET /crm/inquiries/{inquiry_id}/quotation-products/{product_id}/price` and the tender twin return the price from the master's price conditions for the customer organization of the record. A user who cannot see quotation prices gets `{"price": null}`. A product that does not exist gives 404 "Product not found — pick the product again from the list." | `backend/app/modules/crm/routes/workflow.py:147`, `backend/app/modules/crm/routes/workflow.py:153`, `backend/app/modules/crm/routes/workflow.py:156`, `backend/app/modules/crm/routes/workflow.py:161`, `backend/app/modules/crm/routes/workflow.py:166` |
| Quotation line validation | A line may name a product of the master, or be a one-time item typed for this quotation only. Messages: "Line N: pick the product from the list, or type the item name in the Product field (a name not in the list is used for this quotation only)."; "Line N: product #<id> does not exist — pick the product again from the list."; "Line N: <name> is <status> and can't be quoted. Pick an active or in-development product, or ask Products to reactivate it."; for an application: "Line N: that is not an application / attachment in the Product master. Pick one from the Application / attachment list, or clear it if the customer did not ask for one." and "Line N: <name> is <status> and can't be quoted. Pick an active or in-development application, or ask Products to reactivate it." Blank description and model number are filled from the product | `backend/app/modules/crm/routes/workflow.py:91`, `backend/app/modules/crm/routes/workflow.py:102`, `backend/app/modules/crm/routes/workflow.py:107`, `backend/app/modules/crm/routes/workflow.py:110`, `backend/app/modules/crm/routes/workflow.py:118`, `backend/app/modules/crm/routes/workflow.py:122`, `backend/app/modules/crm/routes/workflow.py:125` |
| Price on the line | The list price is recorded from the master; a typed price or discount that differs from it needs a reason: "... — enter a reason for the manual price on the line, or use the price-list price." (status 422) | `backend/app/modules/products/linking.py:142`, `backend/app/modules/products/linking.py:158`, `backend/app/modules/products/linking.py:164` |

The quotation as a whole, its approval and its numbering are in [quotations.md](quotations.md).

### 5.2 Automatic link of free text to the master

The product of an inquiry (and of each additional inquiry line) is free text; the text is kept exactly as typed. In addition, a `product_id` is filled by the server when the text matches a product exactly. The link is made when the row is saved, for new rows and for rows whose product text changed, and it never blocks a save (`backend/app/modules/crm/models/inquiry.py:60`, `backend/app/modules/crm/models/inquiry.py:65`, `backend/app/modules/products/linking.py:79`, `backend/app/modules/products/linking.py:101`, `backend/app/modules/products/linking.py:120`, `backend/app/modules/products/linking.py:135`).

| Rule | Behaviour | Source |
|---|---|---|
| Exact match only | Case and outer spaces are ignored; nothing is matched by similarity | `backend/app/modules/products/linking.py:11`, `backend/app/modules/products/linking.py:26` |
| Order | First the text equals an old product code or a model number; then the text equals a product name, and when a model is given as well, the model number must equal it | `backend/app/modules/products/linking.py:55`, `backend/app/modules/products/linking.py:60`, `backend/app/modules/products/linking.py:65` |
| More than one hit | No link is made | `backend/app/modules/products/linking.py:63`, `backend/app/modules/products/linking.py:70` |
| New running codes | The current code (01, 02, ...) is not matched from free text; only the old hand-typed code (`old_code`) is | `backend/app/modules/products/linking.py:38`, `backend/app/modules/products/linking.py:42` |
| Rows covered | Inquiry, inquiry line item, quotation line item, the legacy catalogue row, sales order line | `backend/app/modules/products/linking.py:126` |
| Legacy catalogue row | A `crm_products` row takes the `product_id` of the master product that matches its name and model number | `backend/app/modules/products/linking.py:107`, `backend/app/modules/products/linking.py:108` |

## 6. Who can do what

| Action | Permission | Data scope | Source |
|---|---|---|---|
| Read payment terms, document categories, legacy products and product categories | app access `crm` | none | `backend/app/modules/crm/routes/payment_terms.py:22`, `backend/app/modules/crm/routes/document_categories.py:65`, `backend/app/modules/crm/routes/products.py:25`, `backend/app/modules/crm/routes/product_categories.py:22` |
| Open the Settings page | `crm:settings:view` | none | `backend/app/modules/crm/routes/settings.py:7`, `backend/app/modules/crm/routes/settings.py:9` |
| Add, edit a list entry | `crm:settings:edit` | none | `backend/app/modules/crm/routes/payment_terms.py:31`, `backend/app/modules/crm/routes/document_categories.py:75` |
| Delete a payment term, legacy product, product category | `crm:settings:edit` and creator or admin | creator | `backend/app/modules/crm/routes/payment_terms.py:67`, `backend/app/modules/crm/routes/products.py:88`, `backend/app/modules/crm/routes/product_categories.py:85` |
| Delete a document category | `crm:settings:edit` | none | `backend/app/modules/crm/routes/document_categories.py:112` |
| Use the product master from a quotation | `crm:inquiries_tenders.quotations:view` | the record's own scope | `backend/app/modules/crm/routes/workflow.py:133` |
| Work in the Products tab | `crm:products` view, create, edit, delete; pricing feature | n/a | `backend/app/modules/products/routes/products.py:26`, `backend/app/core/permission_registry.py:93` |

The Settings tab has the actions view and edit; saving the settings values additionally needs Edit (`backend/app/core/permission_registry.py:34`, `backend/app/core/permission_registry.py:96`, `backend/app/modules/crm/routes/settings.py:7`). None of the lists has an approval, a status or a number.

## 7. Notifications and audit

None of the four lists writes an audit entry or sends a notification. The routes only save or soft delete the row (`backend/app/modules/crm/routes/payment_terms.py:33`, `backend/app/modules/crm/routes/document_categories.py:77`, `backend/app/modules/crm/routes/products.py:50`, `backend/app/modules/crm/routes/product_categories.py:39`). The only trace is `created_by_id` and the timestamps of the row.

## 8. Rules and limits (summary)

| Rule | Value | Source |
|---|---|---|
| Payment term label | text up to 150 characters in the table; no server check of blank or duplicate | `backend/app/modules/crm/models/payment_term.py:14` |
| Document category label | 1 to 100 characters, unique among live categories, not a reserved label | `backend/app/modules/crm/routes/document_categories.py:46`, `backend/app/modules/crm/routes/document_categories.py:49` |
| Legacy product | unique live name plus model number on create | `backend/app/modules/crm/routes/products.py:42` |
| Product category name | up to 100 characters; unique (database) | `backend/app/modules/crm/models/product_category.py:15` |
| Delete of a list entry | soft delete; no restore screen | `backend/app/modules/crm/routes/payment_terms.py:69` |

## 9. Not built or switched off

- The Products and Product Categories lists were removed from the Settings page on 2026-10-28; their routes remain (section 4.3) (`frontend/src/components/crm/masters/CrmListsSection.tsx:5`).
- No screen restores a deleted list entry. The delete confirmation for a payment term says "cannot be undone", and the row is only flagged deleted (`frontend/src/components/crm/masters/PaymentTermsManager.tsx:104`, `backend/app/modules/crm/routes/payment_terms.py:69`).
- A screen called "Product Mapping" is named in model comments as the place where unmatched free text is linked by hand. No route in `backend/app/modules/products/routes/` and no page under `frontend/src/app/dashboard/products/` offers it (`backend/app/modules/crm/models/product.py:21`, `backend/app/modules/crm/models/inquiry.py:64`, `backend/app/modules/products/linking.py:15`).

## Code observations

1. The legacy catalogue and product category routes have no caller. The Settings page no longer shows them; the API client methods are unused. They stay writable by anyone with `crm:settings:edit` (`frontend/src/lib/api.ts:793`, `backend/app/modules/crm/routes/products.py:40`).
2. The model comment of `ProductCategory` says that a value typed on an inquiry is added to the table automatically. No code in the module does this. The inquiry product category is stored as text on the inquiry (`backend/app/modules/crm/models/product_category.py:9`, `backend/app/modules/crm/models/inquiry.py:116`).
3. The model `ProductCategory` is not imported in `app/modules/crm/models/__init__.py` (the other three list models are); it is loaded only because its route file imports it (`backend/app/modules/crm/models/__init__.py:8`, `backend/app/modules/crm/routes/product_categories.py:8`).
4. The delete rule differs between the lists. Payment terms, legacy products and product categories need "creator or admin"; document categories do not. The screen mirrors this: Delete on a payment term shows only for the creator or an admin, Delete on a document category shows for every editor (`backend/app/modules/crm/routes/payment_terms.py:67`, `backend/app/modules/crm/routes/document_categories.py:108`, `frontend/src/components/crm/masters/PaymentTermsManager.tsx:165`, `frontend/src/components/crm/masters/DocumentCategoriesManager.tsx:163`).
5. The duplicate handling differs between the lists: payment terms have none; legacy products refuse a duplicate on create with 409 but not on edit; product categories answer a duplicate create with the existing row (201) and a duplicate rename with 400; document categories answer 409 on both (`backend/app/modules/crm/routes/products.py:42`, `backend/app/modules/crm/routes/products.py:72`, `backend/app/modules/crm/routes/product_categories.py:37`, `backend/app/modules/crm/routes/product_categories.py:67`, `backend/app/modules/crm/routes/document_categories.py:57`).
6. The duplicate check for a legacy product passes the typed name and model number to a case-insensitive match without escaping, so the characters `%` and `_` act as wildcards; the list search of the same file escapes them (`backend/app/modules/crm/routes/products.py:44`, `backend/app/modules/crm/routes/products.py:45`, `backend/app/modules/crm/routes/products.py:29`).
7. The document upload does not check that the category exists. A deleted or misspelled category can be stored by a direct call; the screen only offers listed values (`backend/app/modules/crm/routes/documents.py:158`).
8. A rename of a document category re-labels documents only in the folders `client` and `internal`. Documents in other folders that carry the same text are left as they are (`backend/app/modules/crm/routes/document_categories.py:19`, `backend/app/modules/crm/routes/document_categories.py:99`).
9. Deleting the category "Other" changes the upload default to the first listed category; "Other" then only remains as a fallback when the list is empty or cannot load (`frontend/src/components/crm/CrmDocumentFolder.tsx:86`).
10. The list order differs: payment terms and legacy products newest first; document categories and product categories A-Z (`backend/app/modules/crm/routes/payment_terms.py:24`, `backend/app/modules/crm/routes/products.py:33`, `backend/app/modules/crm/routes/document_categories.py:68`, `backend/app/modules/crm/routes/product_categories.py:24`).
11. The quotation line price check runs inside the database save hook (`before_flush`) and raises an HTTP 422 error from there when a typed price differs from the master without a reason. The linking step above is wrapped so it never blocks a save, but the price step is not (`backend/app/modules/products/linking.py:131`, `backend/app/modules/products/linking.py:138`, `backend/app/modules/products/linking.py:164`).

## Open questions

1. Live content of the lists: the payment terms and the current document categories in the running system are not in the code. The only default in code is the document categories of the `DEFAULTS` list seeded by the migration (`backend/alembic/versions/b7e3c1d9f4a2_crm_document_categories.py:17`).
2. Whether the legacy routes `/crm/products` and `/crm/product-categories` and the table `crm_products` can be removed. I looked for callers in `frontend/src/` and `backend/app/`: only the unused API client methods, the auto-link listener, and the sales order line column `crm_product_id` refer to them.
3. Whether the "Product Mapping" screen named in the model comments is still planned, or the comments should be corrected (section 9).
4. Whether payment term edit should follow the same "creator or admin" rule as delete (observation 4); the code comment records the owner's decision of 2026-11-14 for edit only (`backend/app/modules/crm/routes/payment_terms.py:50`).
