---
doc_id: ERP-MOD-CRM-012
title: CRM - Knowledge Hub (document library) and record documents
category: Module
status: Draft
version: 1.0
owner: Vineet Sharma (Project Lead)
audience: Business development and sales users, administrators, developers
last_verified: 2026-12-07
review_cycle: Monthly
source_commit: 3cdd5ead plus uncommitted working-tree changes
sources: backend/app/modules/crm/routes/library.py, backend/app/modules/crm/routes/documents.py, backend/app/modules/crm/services/library.py, backend/app/modules/crm/models/library.py, backend/app/modules/crm/models/document.py, backend/app/modules/crm/schemas/library.py, backend/app/modules/crm/schemas/document.py, backend/app/utils/sharepoint.py, backend/app/auth/jwt_handler.py, backend/app/core/file_headers.py, backend/app/core/features/crm.py, backend/app/core/events/direct_crm_library.py, backend/app/core/audit_registry.py, backend/alembic/versions/c9e4a7d1f3b8_crm_sales_library.py, frontend/src/app/dashboard/crm/library/page.tsx, frontend/src/components/crm/library/, frontend/src/components/crm/CrmDocumentFolder.tsx, frontend/src/lib/salesLibraryApi.ts, backend/app/modules/rnd/routes/requirement_work.py, frontend/src/components/crm/CrmDocumentFolder.tsx
---

# CRM - Knowledge Hub (document library) and record documents

CRM has two separate places for files:

1. The **Knowledge Hub** (route `/dashboard/crm/library`, permission tab `sales_library`, tables `crm_library_*`): the company-wide library of catalogues, videos, price lists, presentations and references in nested folders, with versions. In the code and in older names it is the "Sales Library". It is not tied to one customer record.
2. **Record documents** (tables `crm_documents`): the files attached to one customer organization, inquiry or tender, shown in the Documents tab of the record as "Client Documents" and "Internal Documents".

This document describes both. The document categories offered when a record document is uploaded are a CRM list, described in [crm-masters.md](crm-masters.md). The inquiry and tender screens that host the Documents tab are described in [inquiries.md](inquiries.md) and [tenders.md](tenders.md); the files sent to R&D with a requirement are described in [requirement-and-rnd-handoff.md](requirement-and-rnd-handoff.md). Permission keys of the whole module are in [crm-settings-and-access.md](crm-settings-and-access.md).

Generated references: [CRM API](../../03-reference/api/crm.md), [CRM tables](../../03-reference/database/crm.md), [permissions](../../03-reference/permissions.md), [notification events](../../03-reference/notification-events.md).

## 1. Place in the business flow

The Knowledge Hub supports the Customer and BD steps: sales people find the current catalogue, price list or demo video and share it. Files can be linked to a product, a project (a Project Management project) or a customer organization, so they also show on the product page ("Sales resources") (`backend/app/modules/crm/models/library.py:82`, `frontend/src/components/crm/library/ProductSalesResources.tsx:42`). Record documents support the BD step on each inquiry or tender. The bytes of every file live in SharePoint; the portal stores only metadata and the SharePoint path (`backend/app/modules/crm/models/library.py:44`, `backend/app/modules/crm/models/document.py:10`).

## 2. Screens

| Screen | Route | Purpose | Source |
|---|---|---|---|
| Knowledge Hub | `/dashboard/crm/library` (`?doc=<signed ref>` opens a document, `?product=<signed ref>` filters by a product) | Folder tree, counts, search, filter, document table, "+ New folder", "+ Upload" | `frontend/src/app/dashboard/crm/library/page.tsx:36`, `frontend/src/app/dashboard/crm/library/page.tsx:71`, `frontend/src/app/dashboard/crm/library/page.tsx:236` |
| Document panel | opens from the right over the Knowledge Hub | Preview, actions, details, links, versions (component `DocumentDrawer`) | `frontend/src/components/crm/library/DocumentDrawer.tsx:24` |
| Upload to Knowledge Hub / Upload new version | popup | New documents (up to 10 files) or one new version | `frontend/src/components/crm/library/UploadSheet.tsx:103` |
| Edit document details | popup | Title, folder, description, tags, expiry, links | `frontend/src/components/crm/library/EditDocumentSheet.tsx:70` |
| Share document | popup | Bell notification to colleagues | `frontend/src/components/crm/library/ShareSheet.tsx:48` |
| New folder, Edit folder, Move folder | popup | One folder form in three modes | `frontend/src/components/crm/library/FolderSheet.tsx:94` |
| Sales resources | section of the product page | The documents linked to that product, grouped by folder | `frontend/src/components/crm/library/ProductSalesResources.tsx:14`, `frontend/src/app/dashboard/products/[id]/page.tsx:115` |
| Documents tab of an inquiry or tender | tab "Documents" | "Client Documents" and "Internal Documents" panels with upload, and the one-click "Share with R&D" (section 9) | `frontend/src/components/crm/InquiryDetailPanel.tsx:1501`, `frontend/src/components/crm/TenderDetailPanel.tsx:518` |

The Knowledge Hub page is shown only to users with View on the tab; others are sent to the first CRM tab they may open (`frontend/src/app/dashboard/crm/library/page.tsx:41`, `frontend/src/app/dashboard/crm/library/page.tsx:42`). Page text: title "Knowledge Hub", subtitle "All product, project and sales material in one place" (`frontend/src/app/dashboard/crm/library/page.tsx:232`, `frontend/src/app/dashboard/crm/library/page.tsx:233`).

### Knowledge Hub page behaviour

- **Counts** (each is a toggle that filters the list): Folders (back to the root view), Documents (all documents of every visible folder), Videos (file kind video), Expired (expired documents). The summary API also returns `expiring_30d`, but the page shows no card for it (`frontend/src/app/dashboard/crm/library/page.tsx:245`, `frontend/src/app/dashboard/crm/library/page.tsx:246`, `frontend/src/app/dashboard/crm/library/page.tsx:247`, `frontend/src/app/dashboard/crm/library/page.tsx:248`, `frontend/src/app/dashboard/crm/library/page.tsx:249`, `backend/app/modules/crm/routes/library.py:156`).
- **Root view** (no folder, no search, no filter): the top folders and a "Recently added" strip of the 8 newest documents; "Nothing uploaded yet." with a hint when empty (`frontend/src/app/dashboard/crm/library/page.tsx:86`, `frontend/src/app/dashboard/crm/library/page.tsx:291`, `frontend/src/app/dashboard/crm/library/page.tsx:295`, `backend/app/modules/crm/routes/library.py:150`).
- **Folder view**: breadcrumb "Knowledge Hub › ...", sub-folders first, then documents sorted by title (case-insensitive, numeric aware). A folder row shows a lock icon when Confidential and a "Pricing" pill when it is a pricing folder (`frontend/src/app/dashboard/crm/library/page.tsx:217`, `frontend/src/app/dashboard/crm/library/page.tsx:344`, `frontend/src/app/dashboard/crm/library/page.tsx:345`, `frontend/src/lib/salesLibraryApi.ts:249`).
- **Search** is debounced by 250 ms and looks across every folder the user can see: placeholder "Search title, tags, file name or product — any word order (e.g. rrv demo)…" (`frontend/src/app/dashboard/crm/library/page.tsx:79`, `frontend/src/app/dashboard/crm/library/page.tsx:254`).
- **Filter menu** (one funnel button): File type, Favourites ("My favourites only"), Expiry ("Expired", "Expiring within 30 days"), and server-searched pickers for Product, Project and Customer (`frontend/src/app/dashboard/crm/library/page.tsx:256`, `frontend/src/app/dashboard/crm/library/page.tsx:258`, `frontend/src/app/dashboard/crm/library/page.tsx:259`, `frontend/src/app/dashboard/crm/library/page.tsx:260`, `frontend/src/app/dashboard/crm/library/page.tsx:265`).
- **Document table**: Title (with up to 4 tags), Folder (only in search or filter mode), Linked to (chips that open the product, project or customer), Version ("v<n>"), Expiry badge, Updated, Favourite star (`frontend/src/app/dashboard/crm/library/page.tsx:326`, `frontend/src/app/dashboard/crm/library/page.tsx:360`).
- **Expiry badge**: "Expired" (red) when the date has passed; "Expires today" or "Expires in <n>d" (amber) when 30 days or fewer remain; otherwise the date (`frontend/src/components/crm/library/libraryUi.tsx:62`, `frontend/src/components/crm/library/libraryUi.tsx:65`, `frontend/src/components/crm/library/libraryUi.tsx:66`).
- **Folder menu** per folder: "New sub-folder" (create permission), "Edit folder" and "Move" (edit permission), "Delete" (delete permission and own-record rule) (`frontend/src/app/dashboard/crm/library/page.tsx:184`, `frontend/src/app/dashboard/crm/library/page.tsx:186`, `frontend/src/app/dashboard/crm/library/page.tsx:188`, `frontend/src/app/dashboard/crm/library/page.tsx:189`, `frontend/src/app/dashboard/crm/library/page.tsx:191`).
- Delete folder asks "Delete folder?" and states that only an empty folder can be deleted (`frontend/src/app/dashboard/crm/library/page.tsx:421`, `frontend/src/app/dashboard/crm/library/page.tsx:422`).
- Empty folder: "This folder is empty" with "+ Upload to this folder" (`frontend/src/app/dashboard/crm/library/page.tsx:316`, `frontend/src/app/dashboard/crm/library/page.tsx:318`).

### Document panel

Actions: "Download" (always), "Add favourite" / "Favourite", "Share", "Copy link", "Upload new version" and "Edit details" (need Edit), "Delete" (needs Delete and own-record rule) (`frontend/src/components/crm/library/DocumentDrawer.tsx:136`, `frontend/src/components/crm/library/DocumentDrawer.tsx:137`, `frontend/src/components/crm/library/DocumentDrawer.tsx:140`, `frontend/src/components/crm/library/DocumentDrawer.tsx:141`, `frontend/src/components/crm/library/DocumentDrawer.tsx:142`, `frontend/src/components/crm/library/DocumentDrawer.tsx:143`, `frontend/src/components/crm/library/DocumentDrawer.tsx:144`). "Share" and "Copy link" are not gated by any permission beyond View. "Copy link" copies the signed page link and reports "Link copied — anyone who can open the Knowledge Hub can use it." (`frontend/src/components/crm/library/DocumentDrawer.tsx:87`). The details show Type, File, Size, Version, Expiry, Added by, Updated, Description, Tags, Linked to and the Versions list; each version has "Preview" (when not the current one) and "Download", and the change note (`frontend/src/components/crm/library/DocumentDrawer.tsx:158`, `frontend/src/components/crm/library/DocumentDrawer.tsx:229`, `frontend/src/components/crm/library/DocumentDrawer.tsx:230`). Deleting asks "Delete document?" and says the document "and all <n> of its versions will be removed from the Knowledge Hub" (`frontend/src/components/crm/library/DocumentDrawer.tsx:206`, `frontend/src/components/crm/library/DocumentDrawer.tsx:207`). The panel closes on a click on its dark backdrop or on Escape; the popups it opens do not (`frontend/src/components/crm/library/DocumentDrawer.tsx:41`, `frontend/src/components/crm/library/DocumentDrawer.tsx:118`).

## 3. Data model

| Table | Purpose | Key columns | Source |
|---|---|---|---|
| `crm_library_folders` | Nested folders. Soft delete | `parent_id` (self FK, restrict, null = root), `name` (150), `description`, `product_id` (FK products, set null on delete), `is_confidential`, `is_pricing`, `sort_order` (default 0 in the model, 100 when created by the API), `created_by_id` (FK users) | `backend/app/modules/crm/models/library.py:12`, `backend/app/modules/crm/models/library.py:28`, `backend/app/modules/crm/routes/library.py:190` |
| `crm_library_documents` | One row per document. Soft delete | `folder_id` (restrict), `title` (200), `description`, `file_kind`, `tags` (JSON list), `expiry_date` (indexed), `current_version_no` (default 1), `created_by_id` | `backend/app/modules/crm/models/library.py:43` |
| `crm_library_document_versions` | One row per uploaded file version | `document_id` (cascade), `version_no`, `file_name` (255), `sharepoint_path` (1000), `sharepoint_url`, `file_size` (bigint), `mime_type`, `change_note`, `uploaded_by_id`; unique on (`document_id`, `version_no`) | `backend/app/modules/crm/models/library.py:62`, `backend/app/modules/crm/models/library.py:64` |
| `crm_library_document_links` | Links of a document to a product, project or organization (never copies) | `document_id`, `link_type` (`product`, `project`, `organization`), `link_id`; unique on the triple | `backend/app/modules/crm/models/library.py:82`, `backend/app/modules/crm/models/library.py:88` |
| `crm_library_favorites` | Per-user favourite | primary key (`user_id`, `document_id`) | `backend/app/modules/crm/models/library.py:99` |
| `crm_documents` | Record documents of an organization, inquiry or tender. Soft delete | `related_module`, `related_id`, `related_sub_module`, `related_sub_id`, `universal_id`, `folder_type` (20), `doc_category` (100), `file_name`, `file_path`, `sharepoint_path`, `file_size`, `mime_type`, `description`, `uploaded_by_name`, `org_id`, `created_by_id`, `shared_via_tor`, `shared_with_bd_at`, `shared_with_bd_by_id` | `backend/app/modules/crm/models/document.py:13`, `backend/app/modules/crm/models/document.py:38`, `backend/app/modules/crm/models/document.py:41`, `backend/app/modules/crm/models/document.py:42` |

Folder names are unique among live siblings, ignoring case; root folders share the parent value 0 for this rule (`backend/app/modules/crm/models/library.py:16`). The root folders created by the migration are "Products", "Project References", "Pricing & Quotations" (pricing and confidential), "Company Profile & Presentations", "Technical Resources", "Customer References" and "Templates", each added only if absent (`backend/alembic/versions/c9e4a7d1f3b8_crm_sales_library.py:15`, `backend/alembic/versions/c9e4a7d1f3b8_crm_sales_library.py:123`, `backend/alembic/versions/c9e4a7d1f3b8_crm_sales_library.py:130`). Seeded folders have no creator.

File kinds are derived from the file extension first, then the MIME type: `pdf`, `video`, `image`, `spreadsheet`, `document`, `presentation`, `other` (`backend/app/modules/crm/services/library.py:117`, `backend/app/modules/crm/services/library.py:127`, `backend/app/modules/crm/models/library.py:53`). Labels on screen: PDF, Video, Image, Spreadsheet, Document, Presentation, Other (`frontend/src/lib/salesLibraryApi.ts:211`).

## 4. Routes - Knowledge Hub

All routes are under `/crm/library`. "View" is `require_tab_access("crm", "sales_library")`; "create" and "edit" are `require_tab_action` on the same tab (`backend/app/modules/crm/routes/library.py:40`, `backend/app/modules/crm/routes/library.py:43`, `backend/app/modules/crm/routes/library.py:44`, `backend/app/modules/crm/routes/library.py:45`). Confidential folders are hidden from every route below unless the user is admin or holds `crm:sales_library.confidential:view` (section 5).

| Method and path | Permission | Purpose | Source |
|---|---|---|---|
| `GET /crm/library/summary` | View | Counts `folders`, `documents`, `videos`, `expired`, `expiring_30d` and the 8 newest documents, all limited to visible folders | `backend/app/modules/crm/routes/library.py:144` |
| `GET /crm/library/folders` | View | All visible live folders with `document_count` (documents directly in the folder), sorted by sort order, name, id | `backend/app/modules/crm/routes/library.py:162`, `backend/app/modules/crm/routes/library.py:170` |
| `POST /crm/library/folders` | create | Create a folder | `backend/app/modules/crm/routes/library.py:174` |
| `PATCH /crm/library/folders/{id}` | edit | Rename, move, change description, product, pricing, confidential, sort order | `backend/app/modules/crm/routes/library.py:199` |
| `DELETE /crm/library/folders/{id}` | View, then delete rule inside | Soft delete of an empty folder | `backend/app/modules/crm/routes/library.py:257`, `backend/app/modules/crm/routes/library.py:261` |
| `GET /crm/library/documents` | View | List with filters (below) | `backend/app/modules/crm/routes/library.py:282` |
| `GET /crm/library/documents/{id}` | View | One document with versions | `backend/app/modules/crm/routes/library.py:327` |
| `POST /crm/library/documents/upload-session` | View, then create (new document) or edit (new version) | Open a direct upload | `backend/app/modules/crm/routes/library.py:335`, `backend/app/modules/crm/routes/library.py:343`, `backend/app/modules/crm/routes/library.py:347` |
| `POST /crm/library/documents/complete-upload` | View, then create or edit | Record the uploaded file | `backend/app/modules/crm/routes/library.py:368`, `backend/app/modules/crm/routes/library.py:380`, `backend/app/modules/crm/routes/library.py:384` |
| `PATCH /crm/library/documents/{id}` | edit | Change title, description, tags, expiry, folder, links | `backend/app/modules/crm/routes/library.py:468` |
| `DELETE /crm/library/documents/{id}` | View, then delete rule inside | Soft delete | `backend/app/modules/crm/routes/library.py:502`, `backend/app/modules/crm/routes/library.py:506` |
| `GET /crm/library/documents/{id}/download-url` | View | Short-lived direct SharePoint link (query `version_no`) | `backend/app/modules/crm/routes/library.py:524` |
| `GET /crm/library/documents/{id}/content` | View | File bytes through the portal for the preview | `backend/app/modules/crm/routes/library.py:534` |
| `POST /crm/library/documents/{id}/favorite`, `DELETE ...` | View | Add or remove the caller's favourite | `backend/app/modules/crm/routes/library.py:557`, `backend/app/modules/crm/routes/library.py:566` |
| `POST /crm/library/documents/{id}/share` | View | Bell notification to colleagues | `backend/app/modules/crm/routes/library.py:577` |
| `GET /crm/library/products/{product_id}/resources` | View | The visible documents linked to a product, grouped by folder | `backend/app/modules/crm/routes/library.py:615` |
| `GET /crm/library/pickers/products`, `/projects`, `/organizations` | View | Search lists for the link fields, `q` words, `limit` 1 to 50 (default 30) | `backend/app/modules/crm/routes/library.py:639`, `backend/app/modules/crm/routes/library.py:646`, `backend/app/modules/crm/routes/library.py:653` |

The library is company-wide: there is no per-record data scope. Deny by default comes from the tab permission (`backend/app/modules/crm/routes/library.py:6`).

### Document list filters

`folder_id`, `q` (search), `file_kind`, `product_id`, `project_id`, `organization_id`, `favorites`, `expiry` (`expired` or `expiring`), `include_subfolders`, `limit` (default 1000, 1 to 3000), `offset` (`backend/app/modules/crm/routes/library.py:282`, `backend/app/modules/crm/routes/library.py:293`). An `expiry` value other than empty, `expired` or `expiring` is refused with "expiry must be 'expired' (past the date) or 'expiring' (within 30 days)." (`backend/app/modules/crm/routes/library.py:298`, `backend/app/modules/crm/routes/library.py:299`). Results are ordered by lower-case title then id (`backend/app/modules/crm/routes/library.py:323`). The screen never sends `include_subfolders` (`frontend/src/app/dashboard/crm/library/page.tsx:102`).

**Search** works word by word, any order: every typed word must match the title, the description, a tag (including non-ASCII tags, matched in their escaped JSON form), the file name of the current version, or the name or code of a linked product (`backend/app/modules/crm/services/library.py:300`, `backend/app/modules/crm/services/library.py:318`, `backend/app/modules/crm/services/library.py:289`).

**Expiry window** is today to today plus 30 days (`backend/app/modules/crm/services/library.py:400`, `backend/app/modules/crm/services/library.py:402`). "Expired" is an expiry date before today (`backend/app/modules/crm/routes/library.py:320`).

## 5. Who can do what

### Permission keys

| Action | Permission key | Data scope | Source |
|---|---|---|---|
| Open the Knowledge Hub, list, search, download, preview, favourite, share, product resources, pickers | `crm:sales_library:view` | none (company-wide) | `backend/app/core/permission_registry.py:94`, `backend/app/modules/crm/routes/library.py:43` |
| Create a folder, upload a new document | `crm:sales_library:create` | none | `backend/app/modules/crm/routes/library.py:44`, `backend/app/modules/crm/routes/library.py:347` |
| Edit or move a folder, edit a document's details, upload a new version | `crm:sales_library:edit` | none | `backend/app/modules/crm/routes/library.py:45`, `backend/app/modules/crm/routes/library.py:343` |
| Delete a folder or a document | `crm:sales_library:delete`, and only what the user created, unless admin | none | `backend/app/modules/crm/routes/library.py:261`, `backend/app/modules/crm/routes/library.py:506`, `backend/app/core/permissions.py:139` |
| See Confidential folders and the files inside them | `crm:sales_library.confidential:view` (explicit tick only; admins pass) | none | `backend/app/core/features/crm.py:88`, `backend/app/core/features/crm.py:91`, `backend/app/modules/crm/services/library.py:40` |
| Change the Confidential flag of a folder, or create a Confidential folder | the same Confidential permission | none | `backend/app/modules/crm/routes/library.py:182`, `backend/app/modules/crm/routes/library.py:222` |

The tab "Knowledge Hub" has the actions view, create, edit and delete (`backend/app/core/permission_registry.py:94`). The Confidential feature has the single action `view` mapped to `None`: it is never inherited from the tab and never granted by a module wildcard (preset such as Full access); only ticking it on a role, or as a user's extra permission, grants it. The hint says "Knowledge Hub Edit must not reveal price lists" (`backend/app/core/features/crm.py:90`, `backend/app/core/features/crm.py:91`, `backend/app/core/permission_registry.py:344`).

The delete rule is the company-wide one: Delete on the tab and the user created the record; a record with no creator column can be deleted by anyone holding Delete; admins delete anything. The refusal text is "You can only delete a folder you created yourself — this one was created by someone else. Ask its creator or an admin to delete it." (or "a document") (`backend/app/core/permissions.py:139`, `backend/app/core/permissions.py:150`). The own-record check reads `created_by_id` of the folder or document (`backend/app/core/permissions.py:121`).

### Built-in folders

A folder with no creator (the seeded root folders) can be renamed, moved or deleted only by an admin: "'<name>' is a built-in Knowledge Hub folder — only an admin can <rename|move|delete> it. Ask an admin, or create your own folder instead." (`backend/app/modules/crm/routes/library.py:97`, `backend/app/modules/crm/routes/library.py:99`, `backend/app/modules/crm/routes/library.py:101`).

### Confidential folders

- A folder is Confidential when it or any ancestor has the flag. People without the permission do not see such folders in the tree, the search, the counts, the product resources, the summary or the pickers of folders (`backend/app/modules/crm/services/library.py:66`, `backend/app/modules/crm/services/library.py:83`, `backend/app/modules/crm/services/library.py:391`, `backend/app/modules/crm/routes/library.py:147`).
- One neutral message covers "missing" and "hidden": "This file or folder was not found, or it is in a Confidential folder you can't open. Ask an admin for CRM › Knowledge Hub › Confidential folders if you need it." (HTTP 404) (`backend/app/modules/crm/services/library.py:35`).
- A folder created inside a Confidential folder becomes Confidential; a folder moved into one becomes Confidential (`backend/app/modules/crm/routes/library.py:181`, `backend/app/modules/crm/routes/library.py:189`, `backend/app/modules/crm/routes/library.py:250`).
- Marking a folder Confidential without the permission: "Only people with the 'Confidential folders' permission can mark a folder Confidential (they are the only ones who could open it again). Ask an admin to switch on 'Confidential folders' for your role under Organization › Role & Permissions › CRM › Knowledge Hub." Changing the flag of an existing folder: "Only people with the 'Confidential folders' permission can change whether a folder is Confidential. ..." (`backend/app/modules/crm/routes/library.py:183`, `backend/app/modules/crm/routes/library.py:223`, `backend/app/modules/crm/services/library.py:31`).
- A name clash with a hidden folder returns the neutral "That name can't be used here — pick another name." so a hidden folder's name is not revealed (`backend/app/modules/crm/routes/library.py:92`, `backend/app/modules/crm/services/library.py:37`).
- On screen, moving or un-marking a Confidential folder or file asks for confirmation first: "Make these files visible to more people?" for a folder ("This makes <n> file(s) visible to everyone with Knowledge Hub access. Continue?") and "Make this file visible to more people?" for a document ("This makes 1 file visible to everyone with Knowledge Hub access. Continue?") (`frontend/src/components/crm/library/FolderSheet.tsx:156`, `frontend/src/components/crm/library/FolderSheet.tsx:157`, `frontend/src/components/crm/library/EditDocumentSheet.tsx:128`, `frontend/src/components/crm/library/EditDocumentSheet.tsx:129`).
- Changes to a folder's or file's name, folder, Confidential flag and other fields are written to the audit trail automatically (entity types `crm_library_folder` and `crm_library_document`) (`backend/app/core/audit_registry.py:587`, `backend/app/core/audit_registry.py:588`, `backend/app/core/audit.py:6`).

## 6. Folders: rules and limits

| Rule | Behaviour | Message | Source |
|---|---|---|---|
| Name required | blank after collapsing spaces | "Folder name is required — type a name such as 'Catalogues'." (422) | `backend/app/modules/crm/routes/library.py:107`, `backend/app/modules/crm/routes/library.py:108` |
| Name length | at most 150 characters | "Folder name is <n> characters; the limit is 150 — shorten it." (422) | `backend/app/modules/crm/routes/library.py:109`, `backend/app/modules/crm/routes/library.py:110` |
| Unique sibling name | case-insensitive among live siblings | "A folder named '<name>' already exists in that place. Pick another name or open the existing folder." (409); a concurrent clash at commit gives the neutral 409 | `backend/app/modules/crm/routes/library.py:82`, `backend/app/modules/crm/routes/library.py:93`, `backend/app/modules/crm/routes/library.py:74` |
| No loop | a folder cannot move into itself or one of its sub-folders | "Moving '<name>' into '<target>' would create a loop — a folder can't sit inside itself or one of its own sub-folders. Pick a different parent folder." (422) | `backend/app/modules/crm/routes/library.py:215`, `backend/app/modules/crm/routes/library.py:216` |
| Linked product must exist | `product_id` checked | "Product #<id> was not found — it may have been deleted. Pick the product again or leave it empty." (422) | `backend/app/modules/crm/routes/library.py:114`, `backend/app/modules/crm/routes/library.py:116` |
| Delete only if empty | no sub-folder and no document | "'<name>' can't be deleted because it still contains <n> sub-folder(s) and <n> document(s). Move or delete them first, then delete the folder." (409) | `backend/app/modules/crm/routes/library.py:263`, `backend/app/modules/crm/routes/library.py:272` |
| Pricing folder | making a folder pricing (itself or through a new parent) requires every file inside, including sub-folders, to carry an expiry date | "<n> document(s) in '<name>' have no expiry date, and pricing folders need one on every file. Open each document, set the date its price stops being valid, then make the folder a pricing folder." (422) | `backend/app/modules/crm/routes/library.py:227`, `backend/app/modules/crm/routes/library.py:234` |

The folder form also has "Linked product": files uploaded into the folder (or a sub-folder) are linked to that product automatically, from the nearest folder up the tree that has a product (`backend/app/modules/crm/services/library.py:75`, `backend/app/modules/crm/routes/library.py:429`, `backend/app/modules/crm/routes/library.py:431`, `frontend/src/components/crm/library/FolderSheet.tsx:128`). The form shows the switches "Confidential" and "Pricing folder" (with the text "Every document in it must carry an expiry date, so outdated prices are flagged as Expired.") and a draft banner while creating (`frontend/src/components/crm/library/FolderSheet.tsx:135`, `frontend/src/components/crm/library/FolderSheet.tsx:146`, `frontend/src/components/crm/library/FolderSheet.tsx:107`). The form text for moving: "Choose where '<name>' goes. Its documents and sub-folders move with it." (`frontend/src/components/crm/library/FolderSheet.tsx:101`).

The delete of a folder is a soft delete (`is_deleted`), checked against children first (`backend/app/modules/crm/routes/library.py:275`, `backend/app/modules/crm/routes/library.py:276`).

## 7. Upload, versions, download and preview

### Upload flow (new document or new version)

Files go from the browser straight to SharePoint in chunks; the portal only authorises, opens the session and records the result.

1. `POST /documents/upload-session` with `folder_id` (new document) or `document_id` (new version), `file_name`, `file_size`, `mime_type`. A new document needs create and a visible folder ("Pick the folder the file goes into before uploading." when `folder_id` is missing); a new version needs edit and uses the document's own folder (`backend/app/modules/crm/routes/library.py:342`, `backend/app/modules/crm/routes/library.py:349`, `backend/app/modules/crm/schemas/library.py:111`).
2. SharePoint must be configured, else HTTP 503 "SharePoint is not configured on this server, so Knowledge Hub files can't be stored or opened. Ask IT to set the SharePoint site for the portal." (`backend/app/modules/crm/routes/library.py:52`, `backend/app/modules/crm/routes/library.py:54`, `backend/app/modules/crm/routes/library.py:352`).
3. The announced MIME type is cleaned and refused if script-capable: text/html, application/xhtml+xml, text/xml, application/xml, text/javascript, application/javascript, application/x-javascript, image/svg+xml, anything ending `+xml`, or containing `svg`, `javascript` or `ecmascript`: "Files announced as '<type>' can't be uploaded — web pages, scripts and SVG images can run code in the portal. Save the content as a PDF, Word or image file and upload that instead." (HTTP 400) (`backend/app/modules/crm/services/library.py:169`, `backend/app/modules/crm/services/library.py:180`, `backend/app/modules/crm/services/library.py:185`).
4. The file name and size are validated: an empty name is "The file has no name." (400), a size of zero is "<name> is empty." (400), over 100 GB is "<name> is <n> GB. The maximum is 100 GB per file." (413). Any file format is accepted. The name is sanitised: the characters `\ / : * ? " < > |` become `-`, and a name made only of dots is replaced (`backend/app/utils/sharepoint.py:433`, `backend/app/utils/sharepoint.py:438`, `backend/app/utils/sharepoint.py:444`, `backend/app/utils/sharepoint.py:446`, `backend/app/utils/sharepoint.py:448`, `backend/app/utils/sharepoint.py:165`).
5. SharePoint path: a new version of a document is `Sales Library/<document id>/v<n>-<file>`; a new document uses `Sales Library/new-<12 hex>/v1-<file>`, because it has no id yet. The path is stored on the version row, so renaming or moving a folder never moves a file. A same-named file is never overwritten: SharePoint renames the new one with " 1", " 2" (`backend/app/modules/crm/routes/library.py:338`, `backend/app/modules/crm/routes/library.py:345`, `backend/app/modules/crm/routes/library.py:351`, `backend/app/modules/crm/routes/library.py:355`, `backend/app/utils/sharepoint.py:463`).
6. The browser sends the file in chunks of 10 MiB to the session URL (`backend/app/utils/sharepoint.py:435`, `frontend/src/lib/salesLibraryApi.ts:192`).
7. `POST /documents/complete-upload` with the upload token and the SharePoint item id plus optional `title`, `description`, `tags`, `expiry_date`, `change_note`, `links`. The token is signed, expires after 24 hours and is checked: it must be a Knowledge Hub token ("This upload link has expired or is not a Knowledge Hub upload. Start the upload again." 400) and belong to the same user ("This upload was started by a different user. Start the upload again from your own screen." 403) (`backend/app/auth/jwt_handler.py:169`, `backend/app/modules/crm/routes/library.py:371`, `backend/app/modules/crm/routes/library.py:373`, `backend/app/modules/crm/routes/library.py:374`, `backend/app/modules/crm/routes/library.py:375`).
8. Cheap checks run first so a refusal does not waste the uploaded file: links valid, tags clean, pricing expiry, title (`backend/app/modules/crm/routes/library.py:389`).
9. The stored file is verified in SharePoint: it must sit in the promised folder, have the announced size, pass the name rule and match its extension's byte signature (checked for pdf, png, jpg, jpeg, gif, bmp, docx, xlsx, pptx, odt, doc, xls, ppt, rtf, dwg, step, stp, zip; other extensions are not signature-checked). On a mismatch the file is deleted from SharePoint and the user sees "The uploaded file was rejected and removed: <reason>. Please upload it again." (400) (`backend/app/utils/sharepoint.py:501`, `backend/app/utils/sharepoint.py:512`, `backend/app/utils/sharepoint.py:514`, `backend/app/utils/sharepoint.py:522`, `backend/app/utils/sharepoint.py:526`, `backend/app/utils/sharepoint.py:101`).
10. The stored name must be the one the session was opened for (or SharePoint's rename suffix): otherwise the file is deleted and "The file in SharePoint ('<actual>') is not the one this upload was opened for ('<expected>'), so it was not recorded. Start the upload again." (400). A SharePoint path already recorded gives "This upload was already recorded in the Knowledge Hub. Reload the list to see it." (409) (`backend/app/modules/crm/routes/library.py:407`, `backend/app/modules/crm/routes/library.py:412`, `backend/app/modules/crm/routes/library.py:415`, `backend/app/modules/crm/routes/library.py:416`, `backend/app/modules/crm/services/library.py:196`).
11. The MIME type that is stored comes from the file extension, never from the browser (`.svg`, `.html`, `.xml`, `.js` and unlisted extensions become `application/octet-stream`). `file_kind` comes from the name and type (`backend/app/modules/crm/routes/library.py:419`, `backend/app/modules/crm/routes/library.py:420`, `backend/app/modules/crm/services/library.py:151`, `backend/app/modules/crm/services/library.py:173`).

New document: title defaults to the file name (cut to 200), description, tags and expiry are stored, version 1 is created, and links are added together with the folder's inherited product link (`backend/app/modules/crm/routes/library.py:422`, `backend/app/modules/crm/routes/library.py:424`, `backend/app/modules/crm/routes/library.py:433`). New version: `version_no` is the highest existing plus 1, `current_version_no` and `file_kind` follow the new file, and title, description, tags, expiry and extra links are applied only if sent (`backend/app/modules/crm/routes/library.py:435`, `backend/app/modules/crm/routes/library.py:438`, `backend/app/modules/crm/routes/library.py:440`). A concurrent version upload ends with "Someone uploaded another version of this file at the same moment — open it again and retry." (409) (`backend/app/modules/crm/routes/library.py:461`, `backend/app/modules/crm/routes/library.py:462`). Older versions stay downloadable; the upload popup says so (`frontend/src/components/crm/library/UploadSheet.tsx:105`).

### Upload form (front end)

- Up to 10 files at a time for new documents, exactly one file for a new version; hint "Any type · up to 10 files at a time · videos and large files are fine" (`frontend/src/components/crm/library/UploadSheet.tsx:118`).
- With more than one file each uses its own file name as the title (`frontend/src/components/crm/library/UploadSheet.tsx:134`).
- Files upload one by one with "Uploading <i> of <n>: <name>" progress and "Keep this page open until it finishes."; if one fails, the files already sent remain recorded and the failed one stays in the list with the reason (`frontend/src/components/crm/library/UploadSheet.tsx:71`, `frontend/src/components/crm/library/UploadSheet.tsx:84`, `frontend/src/components/crm/library/UploadSheet.tsx:107`).
- Blocking messages: "Pick a file to upload — drag it onto the box or click to browse.", "Choose the folder this file belongs in.", the pricing messages (section 8), and "<file> is empty (0 bytes). Pick the real file and try again." (`frontend/src/components/crm/library/UploadSheet.tsx:60`, `frontend/src/components/crm/library/UploadSheet.tsx:61`, `frontend/src/lib/salesLibraryApi.ts:187`).
- The new-document form keeps a draft (`crm-library-upload`) with a draft banner (`frontend/src/components/crm/library/UploadSheet.tsx:47`).

### Download

`GET .../download-url` authorises the user, then returns a pre-authenticated SharePoint link valid for about one hour, so large files stream directly from SharePoint; the response has the link, the file name and the version number. A missing version gives "'<title>' has no version <n>. Open the document and pick one from its version list." (404) (`backend/app/modules/crm/routes/library.py:524`, `backend/app/modules/crm/routes/library.py:531`, `backend/app/modules/crm/routes/library.py:519`, `backend/app/utils/sharepoint.py:531`). The portal never gives out the stored `sharepoint_url`; the response models carry no SharePoint address (`backend/app/modules/crm/schemas/library.py:57`, `backend/app/modules/crm/schemas/library.py:76`).

### Preview

- The panel previews a PDF and raster images (jpg, jpeg, jfif, png, gif, webp, bmp) from the file's bytes, and video (mp4, webm, ogg, m4v, mov) from the short-lived SharePoint link. Anything else shows "Preview not available for this file type — download it to open." (`frontend/src/components/crm/library/DocumentPreview.tsx:14`, `frontend/src/components/crm/library/DocumentPreview.tsx:15`, `frontend/src/components/crm/library/DocumentPreview.tsx:48`, `frontend/src/components/crm/library/DocumentPreview.tsx:78`).
- The bytes route answers only for files up to 25 MB; a larger file gets "<name> is <n> MB — too large to preview through the portal. Use Download (it streams straight from SharePoint)." (HTTP 413) (`backend/app/modules/crm/services/library.py:29`, `backend/app/modules/crm/routes/library.py:539`, `backend/app/modules/crm/routes/library.py:540`).
- The response is sent with the type decided by the extension, `X-Content-Type-Options: nosniff` and `Content-Security-Policy: sandbox`; it is `inline` only for PDF, raster images and video, otherwise `attachment` (`backend/app/modules/crm/routes/library.py:545`, `backend/app/modules/crm/routes/library.py:549`, `backend/app/modules/crm/routes/library.py:550`, `backend/app/modules/crm/services/library.py:191`).
- The front end re-types the blob as PDF or the image type from the extension, so a file can never open as HTML or SVG in the portal origin; a PDF shows in an `<object>` with a Download fallback for browsers without a PDF viewer (`frontend/src/components/crm/library/DocumentPreview.tsx:53`, `frontend/src/components/crm/library/DocumentPreview.tsx:84`).
- Failures show "The preview could not be loaded. Use Download to open the file instead, or reload the page and try again." and "This video format cannot be played in the browser. Use Download to open it in a video player." (`frontend/src/components/crm/library/DocumentPreview.tsx:60`, `frontend/src/components/crm/library/DocumentPreview.tsx:104`).

## 8. Documents: metadata, pricing, links, sharing

### Edit details

`PATCH /documents/{id}` accepts `title`, `description`, `tags`, `expiry_date`, `folder_id`, `links`. Moving to another folder needs that folder to be visible. Rules and messages:

| Rule | Message | Source |
|---|---|---|
| Title cannot be empty | "Title can't be empty — type the name people will search for." (422) | `backend/app/modules/crm/routes/library.py:476`, `backend/app/modules/crm/routes/library.py:477` |
| Title at most 200 characters | "Title is <n> characters; the limit is 200 — shorten it." (422) | `backend/app/modules/crm/routes/library.py:478`, `backend/app/modules/crm/routes/library.py:479` |
| At most 30 tags, each cut to 50 characters, blanks and case-insensitive duplicates dropped | "A document can have at most 30 tags — remove <n> and save again." (422) | `backend/app/modules/crm/services/library.py:25`, `backend/app/modules/crm/services/library.py:205`, `backend/app/modules/crm/services/library.py:214` |
| A document in a pricing folder (the folder or an ancestor) needs an expiry date | "Pricing documents need an expiry date so outdated prices are flagged — pick the date the price list stops being valid." (422) | `backend/app/modules/crm/routes/library.py:491`, `backend/app/modules/crm/services/library.py:414` |
| At most 50 links; each must exist | "A document can be linked to at most 50 records — remove some links and save again." | `backend/app/modules/crm/services/library.py:26`, `backend/app/modules/crm/services/library.py:248`, `backend/app/modules/crm/services/library.py:249` |
| A link target must exist and, for a customer, be in the user's CRM Organizations data scope unless the document already carries that link | "<Product|Project|Customer> #<id> was not found, or it is outside your access — it may have been deleted. Remove it from the links or pick it again from the list." (422) | `backend/app/modules/crm/services/library.py:222`, `backend/app/modules/crm/services/library.py:241`, `backend/app/modules/crm/services/library.py:244` |

Links are replaced as a set on edit and added on upload (`backend/app/modules/crm/services/library.py:253`, `backend/app/modules/crm/services/library.py:259`). The link chips show the product name, the project code or the customer name (`backend/app/modules/crm/services/library.py:266`, `backend/app/modules/crm/services/library.py:273`).

On upload to a pricing folder: a new document needs an expiry date; a new version needs a date unless the document already has one that is not in the past (`backend/app/modules/crm/routes/library.py:392`, `backend/app/modules/crm/routes/library.py:394`, `backend/app/modules/crm/routes/library.py:396`). The upload form shows the same rule before sending, with "This document is in a Pricing folder and its expiry date is missing or already past. Enter the date the new price list stops being valid (today or later) before uploading." (`frontend/src/components/crm/library/UploadSheet.tsx:23`, `frontend/src/components/crm/library/UploadSheet.tsx:24`, `frontend/src/components/crm/library/UploadSheet.tsx:63`).

Title is required on edit but optional on upload: "Title can't be empty — type a title or leave it out to use the file name." (422) (`backend/app/modules/crm/routes/library.py:400`).

### Delete

`DELETE /documents/{id}` is a soft delete: the row leaves every list, the SharePoint files stay ("an admin can restore from the database"), and all versions go with it; no screen restores a document (`backend/app/modules/crm/routes/library.py:503`, `backend/app/modules/crm/routes/library.py:507`, `backend/app/modules/crm/routes/library.py:508`).

### Favourites

A favourite belongs to one user; adding twice is harmless; removing a missing one is harmless (`backend/app/modules/crm/routes/library.py:560`, `backend/app/modules/crm/routes/library.py:570`). The filter "My favourites only" lists them (`backend/app/modules/crm/routes/library.py:315`).

### Share (bell notification)

Sharing does not give access and sends no file. It sends a bell notification to colleagues who already can open the file (`backend/app/modules/crm/routes/library.py:579`).

| Rule | Message | Source |
|---|---|---|
| At least one colleague | "Pick at least one colleague to share the file with." (422) | `backend/app/modules/crm/routes/library.py:583`, `backend/app/modules/crm/routes/library.py:584` |
| At most 50 people at a time (duplicates removed) | "You picked <n> people; share with at most 50 at a time." (422) | `backend/app/modules/crm/routes/library.py:582`, `backend/app/modules/crm/routes/library.py:585`, `backend/app/modules/crm/routes/library.py:586` |
| A recipient is skipped if inactive, the sender, without View on the tab, or lacking the Confidential permission for a Confidential file | counted in `skipped` | `backend/app/modules/crm/routes/library.py:594`, `backend/app/modules/crm/routes/library.py:596` |
| Nobody could be notified | "Nobody was notified — the people you picked can't receive this file (they need an active account with CRM › Knowledge Hub access, and the 'Confidential folders' permission for a Confidential file). Pick other colleagues or ask an admin to grant the access." (422) | `backend/app/modules/crm/routes/library.py:604`, `backend/app/modules/crm/routes/library.py:605` |

The optional note is cut to 500 characters. Each recipient gets the notification titled "Knowledge Hub file shared with you" with the message "<sender> shared '<title>' with you." plus " Note: <note>" when a note was typed; the type is `crm_library_share` and it links to the document (`backend/app/modules/crm/routes/library.py:589`, `backend/app/modules/crm/routes/library.py:598`, `backend/app/modules/crm/routes/library.py:601`, `backend/app/modules/crm/routes/library.py:602`). The type is a direct notification, recipient "The colleague the file is shared with", default channel bell; roles and persons may change the channel (`backend/app/core/events/direct_crm_library.py:8`, `backend/app/core/events/direct_crm_library.py:12`). The share popup shows the colleagues from the user directory (without the sender), with their department, and a 500-character message box (`frontend/src/components/crm/library/ShareSheet.tsx:25`, `frontend/src/components/crm/library/ShareSheet.tsx:60`). After sharing, the screen says "Shared with <n> colleague(s) — they were notified." and, if any were skipped, "Not notified: <n> person/people can't receive this file — they need CRM › Knowledge Hub access (and Confidential folders for a confidential file). Ask an admin to grant it." (`frontend/src/components/crm/library/DocumentDrawer.tsx:200`, `frontend/src/components/crm/library/ShareSheet.tsx:38`).

### Product resources

The product page section "Sales resources" calls `GET /crm/library/products/{id}/resources`: the visible documents linked to the product, grouped by folder path, with a count of documents and per file kind, "Open in Knowledge Hub" and links to each document (`backend/app/modules/crm/routes/library.py:615`, `backend/app/modules/crm/routes/library.py:620`, `frontend/src/components/crm/library/ProductSalesResources.tsx:57`, `frontend/src/components/crm/library/ProductSalesResources.tsx:47`). It needs View on the Knowledge Hub; a 403 hides the section silently (`frontend/src/components/crm/library/ProductSalesResources.tsx:17`, `frontend/src/components/crm/library/ProductSalesResources.tsx:29`). An unknown product gives "Product #<id> was not found — it may have been deleted. Reload the page." (404) (`backend/app/modules/crm/routes/library.py:618`).

### Pickers

The pickers return at most `limit` rows (1 to 50, default 30), matching every typed word against code or name. Projects exclude cancelled ones; customers come from the user's CRM Organizations scope (which is unrestricted for the shared customer master). Library users need not hold Products, Projects or Organizations access (`backend/app/modules/crm/routes/library.py:630`, `backend/app/modules/crm/routes/library.py:649`, `backend/app/modules/crm/routes/library.py:656`, `backend/app/modules/crm/services/library.py:422`).

## 9. Record documents (organization, inquiry, tender)

Routes under `/crm/documents` need the CRM app and then the check that belongs to the record's tab (`backend/app/modules/crm/routes/documents.py:27`). For an inquiry or tender the check is the feature "Documents" of Inquiries & Tenders; for an organization it is the Customer Organizations tab. Both also check the data scope of the parent (`backend/app/modules/crm/access.py:179`, `backend/app/modules/crm/access.py:115`).

| Method and path | Permission | Purpose | Source |
|---|---|---|---|
| `GET /crm/documents?related_module&related_id[&related_sub_module&related_sub_id]` | `crm:inquiries_tenders.documents:view` or `crm:organizations:view`; parent in scope | List live documents of a record, newest first | `backend/app/modules/crm/routes/documents.py:91`, `backend/app/modules/crm/routes/documents.py:100`, `backend/app/modules/crm/routes/documents.py:111` |
| `POST /crm/documents` (multipart) | `documents:create` or `crm:organizations:edit`; parent in scope; Edit scope for inquiry and tender | Upload files through the portal | `backend/app/modules/crm/routes/documents.py:114`, `backend/app/modules/crm/routes/documents.py:131`, `backend/app/modules/crm/routes/documents.py:133` |
| `POST /crm/documents/upload-session` | same as upload | Open a direct upload for one large file | `backend/app/modules/crm/routes/documents.py:194` |
| `POST /crm/documents/complete-upload` | same as upload | Record a direct upload | `backend/app/modules/crm/routes/documents.py:222` |
| `GET /crm/documents/{id}/download-url` | any signed-in user passing `_ensure_can_open` | Short-lived SharePoint link | `backend/app/modules/crm/routes/documents.py:269` |
| `GET /crm/documents/{id}/content` | same | File bytes through the portal | `backend/app/modules/crm/routes/documents.py:320` |
| `GET /crm/documents/{id}/shared-content?token=` | no login; a signed share token for that document | Fetch for a recipient without an account (an external vendor on a Technical Offer Request e-mail) | `backend/app/modules/crm/routes/documents.py:287` |
| `POST /crm/documents/{id}/share-with-rnd` | `documents:create` (inherits tab edit) on an inquiry or tender; parent in scope | One click: give R&D this file (sets `shared_via_tor`). Only for an inquiry or tender file that is not an R&D file, and only once the record was sent to R&D (section 9, "Sharing with R&D") | `backend/app/modules/crm/routes/documents.py:357`, `backend/app/modules/crm/routes/documents.py:377`, `backend/app/modules/crm/routes/documents.py:380` |
| `DELETE /crm/documents/{id}` | `documents:delete` and creator-only for inquiry or tender; Delete on Customer Organizations with the own-record rule for an organization | Soft delete; the SharePoint file is removed unless another row uses it | `backend/app/modules/crm/routes/documents.py:400`, `backend/app/modules/crm/routes/documents.py:410`, `backend/app/modules/crm/routes/documents.py:418` |

### Opening a record document

`_ensure_can_open`: admin passes; otherwise a document marked `shared_via_tor` (the reference files the sender picked when sending the requirement, the files attached to BD's replies and R&D's responses, and any file given to R&D with "Share with R&D") opens for a user holding the `crm` or `rnd` app, and then still needs the record in data scope (CRM user) or R&D requirement access (R&D user); all other documents need the Documents feature (inquiry, tender) or View on Customer Organizations, and the parent in scope (`backend/app/modules/crm/routes/documents.py:30`, `backend/app/modules/crm/routes/documents.py:34`, `backend/app/modules/crm/routes/documents.py:36`, `backend/app/modules/crm/routes/documents.py:45`, `backend/app/modules/crm/routes/documents.py:64`). Refusal text for the TOR exception: "This document was shared with R&D through a Technical Offer Request — opening it needs the CRM or R&D app. Ask an admin to grant one of them, or ask the sender to share it with you." (`backend/app/modules/crm/routes/documents.py:41`). Unknown or deleted: "Document not found" (404).

The shared-content route returns "This link is invalid or has expired." (403) for a bad token and sets `Referrer-Policy: no-referrer` and `X-Robots-Tag: noindex, nofollow` (`backend/app/modules/crm/routes/documents.py:300`, `backend/app/modules/crm/routes/documents.py:314`, `backend/app/modules/crm/routes/documents.py:315`).

### Delete cascade

Deleting an inquiry, a tender or a customer organization soft-deletes the `crm_documents` rows of that record (and, for an organization, those of its inquiries and tenders and the rows stamped with its `org_id` that no live inquiry or tender elsewhere owns); the SharePoint files are not removed by the cascade (`backend/app/modules/crm/services/cascade.py:25`, `backend/app/modules/crm/services/cascade.py:44`, `backend/app/modules/crm/services/cascade.py:78`, `backend/app/modules/crm/routes/inquiries.py:439`, `backend/app/modules/crm/routes/tenders.py:379`, `backend/app/modules/crm/routes/organizations.py:480`).

### Upload rules

- The target must be a real organization, inquiry or tender: "Files can only be attached to an organization, inquiry or tender — '<module>' isn't one of them. Reload the page and upload again." (422); the record must exist: "The <module> #<id> these files are for wasn't found — it may have been deleted. Reload the page." (404) (`backend/app/modules/crm/routes/documents.py:80`, `backend/app/modules/crm/routes/documents.py:83`).
- Sub-modules `rnd_task`, `rnd_requirement`, `discussion`, `rnd_request`, `rnd_query`, `rnd_dept_share` and `technical_offer` are reserved: "R&D task, requirement and discussion files are attached from those screens (R&D › Requirements or the Discussion tab), not from CRM Documents." (422) (`backend/app/modules/crm/routes/documents.py:72`, `backend/app/modules/crm/routes/documents.py:86`).
- Uploading to an inquiry or tender is changing it: the CRM Edit scope must cover the record (default creator, BD owner, sales engineer); organizations are the shared customer master, so any CRM user with the grant may attach (`backend/app/modules/crm/access.py:126`, `backend/app/modules/crm/access.py:131`).
- SharePoint folder: `<uploader name>/<organization name or "General">/crm/<module>/<universal id or record id>` under the root folder `CRM-media` (`backend/app/modules/crm/routes/documents.py:143`, `backend/app/modules/crm/routes/documents.py:181`).
- The portal upload path (field `files`) accepts any format up to 2 GB per file with the byte-signature check; the direct session path accepts up to 100 GB with the same signature check on completion; a script-capable type is not refused on this path by announced MIME type (the Knowledge Hub refuses it) (`backend/app/utils/sharepoint.py:57`, `backend/app/utils/sharepoint.py:433`, `backend/app/utils/sharepoint.py:193`).
- Each file becomes one `crm_documents` row with `folder_type` ("client" or "internal", sent by the screen), `doc_category`, the SharePoint name, path, size, the browser-announced MIME type (portal path) and the uploader's name (`backend/app/modules/crm/routes/documents.py:151`, `backend/app/modules/crm/routes/documents.py:166`).

### Documents tab on the record

Two panels, "Client Documents" and "Internal Documents", 460 pixels high, each listing newest first with a type badge, category, uploader, date and size, and a search box "Search documents by name, category, uploader or date…" shared by both. A button "Upload to <panel>" opens a popup with Category and a file drop zone (drag or browse). Category choices come from CRM › Settings › Lists › Document Categories; if the list is empty or cannot load the category is "Other" and "Could not load the document categories, so uploads will be filed as "Other". Reload the page to try again." is shown (`frontend/src/components/crm/CrmDocumentFolder.tsx:26`, `frontend/src/components/crm/CrmDocumentFolder.tsx:42`, `frontend/src/components/crm/CrmDocumentFolder.tsx:68`, `frontend/src/components/crm/CrmDocumentFolder.tsx:88`, `frontend/src/components/crm/CrmDocumentFolder.tsx:205`). Documents the system generates from the record (for example a quotation PDF) are listed with the uploaded files, opened live and never deleted from here; a document of category `rnd_response` is labelled "R&D Response" (`frontend/src/components/crm/CrmDocumentFolder.tsx:14`, `frontend/src/components/crm/CrmDocumentFolder.tsx:132`). Messages: "Pick at least one file to upload — drag it onto the box or click to browse.", "Upload to <title> failed. Check the file is under the size limit and that you can edit this <module>, then try again.", "Could not open <file>. It may have been moved on SharePoint; reload the page and try again.", "No documents yet." (`frontend/src/components/crm/CrmDocumentFolder.tsx:93`, `frontend/src/components/crm/CrmDocumentFolder.tsx:105`, `frontend/src/components/crm/CrmDocumentFolder.tsx:140`, `frontend/src/components/crm/CrmDocumentFolder.tsx:162`).

### Sharing with R&D

Once an inquiry or tender has been sent to R&D (`technical_offer_sent_at` is set), every BD file in the two panels can be given to R&D with one click, before or after R&D responds and without a new send (`frontend/src/components/crm/InquiryDetailPanel.tsx:1501`, `frontend/src/components/crm/TenderDetailPanel.tsx:518`). A row shows the button "Share with R&D" (title "Give this file to R&D — it shows in the requirement's Documents tab") to a user who may change the record, or the green pill "With R&D" (title "R&D can open this file") when `shared_via_tor` is already set. While the call runs the button reads "Sharing…"; a failure shows "Could not share <file> with R&D. Reload the page and try again." or the server's reason (`frontend/src/components/crm/CrmDocumentFolder.tsx:190`, `frontend/src/components/crm/CrmDocumentFolder.tsx:192`, `frontend/src/components/crm/CrmDocumentFolder.tsx:195`, `frontend/src/components/crm/CrmDocumentFolder.tsx:117`). The rules, messages and notification of the route are in [requirement-and-rnd-handoff.md](requirement-and-rnd-handoff.md) section 10.1. There is no way in CRM to take a share back.

In the other direction R&D can list one of its own files under the record: the Internal panel then also shows a file whose `shared_with_bd_at` is set, together with R&D's responses (category `rnd_response`), with the category "Shared by R&D". A file is recognised as coming from R&D when `shared_with_bd_at` is set, its folder type is `rnd`, or its sub-module is `rnd_task`, `rnd_requirement`, `technical_offer` or `rnd_request`; such a row never gets the "Share with R&D" button (`frontend/src/components/crm/InquiryDetailPanel.tsx:1492`, `frontend/src/components/crm/TenderDetailPanel.tsx:509`, `frontend/src/components/crm/CrmDocumentFolder.tsx:22`, `frontend/src/components/crm/CrmDocumentFolder.tsx:126`, `frontend/src/components/crm/CrmDocumentFolder.tsx:130`).An R&D file that was not shared stays out of both panels, although the list route returns every row of the record (`backend/app/modules/crm/routes/documents.py:92`).

The feature "Documents" has the actions view, create (inherits tab edit) and delete (inherits tab delete): "open the Client and Internal documents, upload files, delete your own uploads" (`backend/app/core/features/crm.py:38`, `backend/app/core/features/crm.py:39`, `backend/app/core/features/crm.py:40`).

## 10. Links to other modules

| Reads from / writes to | What | Source |
|---|---|---|
| Products (`products`) | A folder can be linked to a finished product; documents link to products; the product page shows them | `backend/app/modules/crm/models/library.py:33`, `backend/app/modules/crm/services/library.py:223` |
| Projects (`pm_projects`) | Documents can be linked to a project; cancelled projects are not offered | `backend/app/modules/crm/services/library.py:225`, `backend/app/modules/crm/routes/library.py:649` |
| Customer organizations | Documents can be linked to a customer; record documents belong to an organization, inquiry or tender | `backend/app/modules/crm/services/library.py:227`, `backend/app/modules/crm/models/document.py:31` |
| SharePoint (Microsoft Graph, app-only token) | All file bytes | `backend/app/modules/crm/routes/library.py:530`, `backend/app/modules/crm/routes/documents.py:349` |
| Notifications | Share bell notification | `backend/app/modules/crm/routes/library.py:601` |
| R&D | Files given to R&D (picked in the send, attached to a reply, or shared with one click) are opened through `shared_via_tor`; R&D can list its own files under Internal Documents with `shared_with_bd_at` | `backend/app/modules/crm/routes/documents.py:36`, `backend/app/modules/crm/routes/documents.py:357`, `backend/app/modules/rnd/routes/requirement_work.py:506` |

## 11. Not built, switched off and code observations

Not built:

- No folder-level permission other than the Confidential flag; no per-document access list; sharing is a notification only.
- No restore of a deleted document or folder from a screen; documents and folders are soft deleted and the SharePoint files stay (`backend/app/modules/crm/routes/library.py:275`, `backend/app/modules/crm/routes/library.py:507`).
- No "Expiring" count card on the page even though the API returns it (`backend/app/modules/crm/routes/library.py:156`).
- The portal exposes no SharePoint address of a Knowledge Hub file; it stores `sharepoint_url` on the version row but returns only a one-hour download link on demand (`backend/app/modules/crm/models/library.py:74`, `backend/app/modules/crm/routes/library.py:531`).

Code observations:

1. `ALLOWED_EXTENSIONS`, `ALLOWED_CONTENT_PREFIXES` and `ALLOWED_CONTENT_TYPES` are defined in `utils/sharepoint.py` but not used there (a different `ALLOWED_CONTENT_TYPES` in `middleware/owasp.py:192`, used at `:637`, is a separate list); the file check says every format is accepted and only the byte signature of the listed extensions is verified (`backend/app/utils/sharepoint.py:60`, `backend/app/utils/sharepoint.py:70`, `backend/app/utils/sharepoint.py:71`, `backend/app/utils/sharepoint.py:193`).
2. The record-documents routes (`documents.py`) do not apply the script-type refusal that the Knowledge Hub applies to announced MIME types; downloads are made safe by extension-based type and `nosniff` instead (`backend/app/modules/crm/routes/documents.py:208`, `backend/app/core/file_headers.py:30`, `backend/app/core/file_headers.py:46`).
3. `GET /crm/documents/{id}/content` and `/download-url` use only `get_current_user` and `_ensure_can_open`; the CRM app is enforced inside `_ensure_can_open` through the tab and feature checks, not by `require_app_access` (`backend/app/modules/crm/routes/documents.py:273`, `backend/app/modules/crm/routes/documents.py:323`).
4. The panel closes on a click on its backdrop; the standing rule for popups in this portal is to close only through Cancel or the close icon (`frontend/src/components/crm/library/DocumentDrawer.tsx:118`).
5. "Share" and "Copy link" show for every user who can open the document, whatever Edit or Create they hold (`frontend/src/components/crm/library/DocumentDrawer.tsx:140`, `frontend/src/components/crm/library/DocumentDrawer.tsx:141`).
6. `include_subfolders` exists on the list route and in the client type but no screen sets it (`backend/app/modules/crm/routes/library.py:290`, `frontend/src/lib/salesLibraryApi.ts:94`).
7. The folder `sort_order` can be sent by the API but the folder form has no field for it; new folders get 100 (`backend/app/modules/crm/routes/library.py:190`, `frontend/src/lib/salesLibraryApi.ts:97`).
8. The upload token is accepted for 24 hours although a SharePoint upload session has its own expiry (`backend/app/auth/jwt_handler.py:169`, `backend/app/modules/crm/schemas/library.py:126`).

## Open questions

- Are the seeded root folders present in the live database, and which roles hold the Confidential permission? The code and the migration define the defaults only (`backend/alembic/versions/c9e4a7d1f3b8_crm_sales_library.py:15`).
- Who restores a document that was deleted by mistake? The route docstring says an admin restores it from the database; no procedure was found in the code.
- Is the SharePoint site configured on the production server? Every upload and download answers 503 otherwise (`backend/app/modules/crm/routes/library.py:54`).
