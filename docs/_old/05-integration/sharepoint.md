---
doc_id: ERP-INT-003
title: SharePoint document storage
category: Integration
status: Draft
version: 1.1
owner: Vineet Sharma (Project Lead)
audience: Developers, IT administrators, security reviewers
last_verified: 2026-11-25
review_cycle: Quarterly
---

# SharePoint document storage

## 1. Purpose
The portal stores uploaded and generated files in the company's SharePoint site and keeps only references in its own database. All access goes through Microsoft Graph with the application's own (app-only) identity, so a SharePoint permission held by a person does not decide who can open a file in the portal. The portal's permissions and data scope decide. Code: `backend/app/utils/sharepoint.py`, `backend/app/modules/main/services/managed_documents.py`, `frontend/src/lib/largeUpload.ts`.

Graph basics are in [microsoft-graph.md](microsoft-graph.md). This document is about files.

## 2. Access model
| Point | Fact |
|---|---|
| Identity | App-only Graph token (`get_app_graph_token`) |
| Site | One site, set by `SHAREPOINT_SITE_ID`; default drive |
| Site permission | `Sites.Selected` limits the application to that site (verify in Entra) |
| Recommended site setup | Private site; members limited to the application and SharePoint administrators |
| Authorization | The calling portal route checks permission and data scope before any file call |
| Raw SharePoint addresses | Not sent to the browser; files are relayed by the backend |

If `SHAREPOINT_SITE_ID` is empty, file features answer with a plain message that SharePoint storage is not set up and IT must set the variable.

## 3. Folder layout
Folders are created by the upload itself. The root is `SHAREPOINT_FOLDER` (default `ERP-media`) unless a module names its own root. Every path segment is cleaned by `sanitize_folder_name`.

| Area | Root folder | Source |
|---|---|---|
| ERP: projects, service requests, general | `ERP-media/<user>/<project>/<record>` | `build_sharepoint_folder_path` |
| Managed Word documents | `ERP-media/<module parts>` | `sharepoint_folder()` in `managed_documents.py` |
| CRM activity, CRM documents, R&D queries | `CRM-media/...` | `modules/crm/routes/activities.py`, `documents.py`, `rnd_requests.py` |
| Finance attachments | `Finance-media/...` | `modules/accounts/routes/attachments.py` |
| Design documents, library, submissions | `Design-media/...` | `modules/design/routes/revisions.py`, `library.py`, `submissions.py` |
| Android app files | `<SHAREPOINT_FOLDER>/Mobile App/Android/<version code>` | `organization/services/mobile_app.py` |
| Windows app installer | `<SHAREPOINT_FOLDER>/Desktop App/Windows` | `organization/services/desktop_app.py` (per `desktop/README.md`) |

verify: other modules (Store, Quality, Maintenance, HR, P2P, Production) and their folder roots; the earlier document listed `P2P-media`, which was not found in the code.

## 4. Upload paths
```mermaid
flowchart TD
  A[User picks a file] --> B{Size over 20 MB?}
  B -- No --> C[Browser sends to portal backend]
  C --> D[Backend checks size cap 2 GB and file signature]
  D --> E{4 MB or less?}
  E -- Yes --> F[One Graph upload request]
  E -- No --> G[Graph upload session, 10 MB chunks]
  B -- Yes --> H[Backend validates name and size, opens upload session]
  H --> I[Browser sends 10 MB chunks straight to SharePoint]
  I --> J[Browser calls the module's complete step]
  J --> K[Backend re-checks folder, size and file signature, records the file]
  F --> L[(Reference stored in the database)]
  G --> L
  K --> L
```
*Figure 1. Upload paths.*

| Rule | Value | Source |
|---|---|---|
| Direct-to-SharePoint threshold | 20 MB | `DIRECT_UPLOAD_THRESHOLD` in `lib/largeUpload.ts` |
| Largest file through the backend | 2 GB | `MAX_FILE_SIZE` |
| Largest file by direct upload | 100 GB (SharePoint's own cap is 250 GB) | `DIRECT_UPLOAD_MAX_BYTES` |
| Single request limit | 4 MB | `SIMPLE_UPLOAD_LIMIT` |
| Chunk size | 10 MB (a multiple of 320 KiB) | `CHUNK_SIZE`, `DIRECT_UPLOAD_CHUNK_BYTES` |
| File types | **Every format is accepted** (owner decision 2026-11-12: CAD, web pages, scripts and programs too) | `_validate_uploaded_file` |
| Signature check | If the file's extension has a known signature (PDF, images, Office, RTF, DWG, STEP, ZIP), the first bytes must match, otherwise the upload is refused: "<file> does not match its claimed file type" | `_verify_magic_bytes` |
| Safety on the way out | Downloads take their type from the extension: PDF, photos, video and plain text show in the browser; web pages and scripts are served as plain text; unknown formats are download-only; API replies carry `nosniff` and a sandboxing policy | `middleware/file_safety.py`, `middleware/owasp.py` |

The earlier version of this document said SVG, HTML, XML and scripts are rejected. That is no longer true.

## 5. Download, preview and delete
- Download: the route loads the record, checks permission and scope, fetches the bytes from Graph (`download_file_content`, time-out 120 s) and streams them from the portal's own address.
- Preview: `get_preview_url` asks Graph for a short-lived preview address; the route must authorize the user first. Thumbnails come from `download_thumbnail`.
- Delete: `delete_file_from_sharepoint` or `delete_drive_item`; the route must authorize first. For Android versions, a failed SharePoint delete keeps the record so nothing is orphaned.
- Large installers (Windows app): the portal returns a short-lived direct link (about one hour) after checking the signed-in user.

## 6. Managed Word documents
System-generated business documents are Word documents first, PDF second (owner decision 2026-10-19).

1. A module registers a `DocumentAdapter` (permission check, revision number, SharePoint folder, `.docx` builder).
2. Generate builds the `.docx` in memory (python-docx) and uploads it to SharePoint.
3. **Save & Edit in Word** gives the user write access to that one file (`/invite` with role write, sign-in required, no invitation mail) and opens Word Online.
4. Saving in Word creates a SharePoint version. The portal lists versions, downloads any version, compares a version with the baseline (`utils/docx_diff.py`) and can replace content (`replace_item_content`).
5. The document of record is the Word document whose source revision equals the record's current revision (`active_for_revision`); verify: what happens to the earlier document when the record changes.
6. PDF is made by converting the stored Word file on download (`download_item(..., as_pdf=True)`).

State and history are in `managed_documents` and `managed_document_events` tables; see [database reference](../12-reference/README.md).

## 7. External sharing by signed link
SharePoint-native anonymous sharing was tried and abandoned because the tenant policy can disable it (the test failed with `sharingDisabled`). The portal issues its own token instead ([ADR 0004](../11-decisions/0004-signed-document-share-links.md)).

| Item | Fact |
|---|---|
| Creator | `create_document_share_token(doc_type, doc_id, expires_hours=168)` in `auth/jwt_handler.py` |
| Content | purpose, document type, document id, expiry; signed with `SECRET_KEY` |
| Validity | 168 hours (7 days) by default |
| Endpoint | `GET /api/v1/crm/documents/{document_id}/shared-content?token=...`; the only public path pattern of this kind |
| Verification | signature, expiry, purpose, type and id must all match (`verify_document_share_token`) |
| Use today | Reference documents linked in the e-mail sent to R&D for a requirement (`modules/crm/routes/inquiries.py`, `tenders.py`) |
| Residual risk | The token is a bearer credential; anyone with the link can read that one document until it expires. There is no early revoke |

A sibling mechanism, the signed approval link in approval e-mails, is described in [email.md](email.md).

## 8. Failure handling
| Failure | What the user or admin sees |
|---|---|
| Graph or network unreachable | HTTP 503 from the token step with the reason and the advice to check the server's internet connection |
| SharePoint refuses a file | A plain message such as "SharePoint did not accept the file. Try again in a few minutes; if it keeps failing, ask IT to check the ERP SharePoint connection" |
| Site not configured | Message that `SHAREPOINT_SITE_ID` must be set by IT |
| File too large | HTTP 413 with the file name and the limit |
| Signature mismatch | HTTP 400 "does not match its claimed file type" |
| Request too large for the proxy | Files over 20 MB do not use it; other multipart requests above 200 MB are refused by the Next.js proxy |

## 9. Configuration names
`SHAREPOINT_SITE_ID`, `SHAREPOINT_FOLDER`, `SECRET_KEY` (signs share tokens), `APP_BASE_URL` (used in share links). Secrets and identifiers are in the server environment only.

## Open points
- verify: folder roots of all modules that store files (section 3).
- verify: site privacy and membership in SharePoint (cannot be seen from code).
- verify: whether the 20 MB direct-upload threshold is applied by every upload screen or only the shared uploader.
- verify: whether CORS from the browser to SharePoint upload addresses works for all tenants (stated in code comments).

## Related documents
- [Microsoft Graph](microsoft-graph.md), [Email](email.md), [Integration catalogue](integration-catalogue.md), [Desktop app](desktop-app.md), [Mobile app](mobile-app.md)
- [ADR 0004 Signed document share links](../11-decisions/0004-signed-document-share-links.md)
- [Architecture](../01-architecture/architecture.md), [Security](../04-security/security.md)
