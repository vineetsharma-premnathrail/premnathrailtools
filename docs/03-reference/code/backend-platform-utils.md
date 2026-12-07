# Code reference (backend): platform-utils

> **GENERATED FILE. Do not edit by hand.** Source: Python source parsed with `ast` (no code is executed). Generated on 2026-12-07 from commit 3cdd5ead plus uncommitted changes in the working tree. Regenerate with `python docs/_tools/refresh.py`. To change this file, change the code or the generator.


Public classes and functions with the first line of their docstring. Private names (leading `_`) are counted, not listed.

### `app/utils/document_merge.py`

Join two documents into one, the first followed by the second on a new page.

- `merge_docx(first: bytes, second: bytes)`: 
- `merge_pdf(first: bytes, second: bytes)`: 

### `app/utils/docx_diff.py`

Compare two versions of a .docx: which lines of text were added/removed,

- `compare_docx(old: bytes, new: bytes)`: 
- _3 private name(s) not listed_

### `app/utils/docx_letterhead.py`

Shared building blocks for system-generated Word documents on the

- `fmt_run(run: Any, size: float=BODY, bold: bool=False, color: RGBColor \| None=None)`: 
- `tight(p: Any, before: float=0, after: float=0)`: 
- `write(cell_or_doc: Any, text: str, size: float=BODY, bold: bool=False, align: str='left', color: RGBColor \| …`: Add a paragraph to a cell/document. first=True reuses a cell's built-in
- `shade(cell: Any, fill_hex: str)`: 
- `cell_margins(table: Any, left: int=70, right: int=70, top: int=60, bottom: int=60)`: 
- `set_widths(table: Any, widths_in: list[float])`: 
- `top_border(cell: Any, color_hex: str, size_eighths: int=8)`: 
- `new_letterhead_document(margin_in: float=MARGIN_IN)`: A4 Document with the letterhead banners edge-to-edge in the header and

### `app/utils/email.py`

Service Request email notifications, sent via Microsoft Graph `sendMail`

- `async send_client_sr_email(db: Session, sr, project, actor_id: int, actor_name: str, event_type: str)`: Send the client-facing "created"/"closed" notification for a Service Request.
- `async send_team_sr_notification(db: Session, sr, project, actor_id: int, actor_name: str, event_type: str='cr…`: Send the internal team notification (to TEAM_EMAIL) for a Service Request.
- `async send_purchase_requisition_email(db: Session, pr, sr, project, materials, recipient_emails: list[str])`: Best-effort notification to the Purchase department when a P2P request is
- `async send_p2p_pr_approval_email(db: Session, pr, approver, role_label: str)`: Emails a PR's assigned approver (Department/Project/Plant Head) that a
- `async send_p2p_po_approval_email(db: Session, pr, po, approver, role_label: str)`: Emails a PO approver (Purchase Head / Director / Partner) that a purchase
- `async send_po_overdue_email(db: Session, po, buyer, days_overdue: int)`: Emails the buyer assigned to an overdue PO (or its creator, for an
- `async send_technical_offer_request_email(db: Session, entity_type: str, entity_id: int, offer_number: str, un…`: `open_link` = this requirement's page in R&D › Requirements (an "Open & Accept"
- _8 private name(s) not listed_

### `app/utils/gstin.py`

- `async lookup_gstin(gstin: str)`: Look up a GSTIN via gstinapi.in. Never raises — any failure (bad
- _2 private name(s) not listed_

### `app/utils/notifications.py`

In-app notification side effects for ERP events (sync SQLAlchemy Session).

- `broadcast_notification(db: Session, title: str, message: str, notification_type: str, entity_type: str \| Non…`: Notify every user with access to `app_name` (except the actor), on the
- `notify_user(db: Session, user_id: int, title: str, message: str, notification_type: str, entity_type: str \| …`: Direct notification to one person. Channels come from the type's
- _7 private name(s) not listed_

### `app/utils/pdf_signature.py`

Signature and stamp images: clean an uploaded image, compose the sign-off block, and stamp it on a PDF (owner, 2026-12-01 / 12-02).

- `clean_signature(raw: bytes, filename: str='', what: str='signature')`: (png bytes, width px, height px). 422 with the reason when the file isn't a usable image. `what` na…
- `compose_signoff(stamp_png: bytes \| None, signature_png: bytes \| None)`: The company stamp and the Director's signature as ONE picture (png, width px, height px): the stamp…
- `stamp_pdf(pdf: bytes, image_png: bytes, *, pages: str='last', x_mm: float=140, y_mm: float=30, width_mm: floa…`: The PDF with the image drawn on `pages` ("first" / "last" / "all"); its bottom-left corner at
- _1 private name(s) not listed_

### `app/utils/sharepoint.py`

- `async upload_bytes_to_sharepoint(site_id: str, folder_path: str, filename: str, content_type: str, data: byte…`: Same return shape as upload_file_to_sharepoint, for bytes generated in-process
- `sanitize_folder_name(value: str)`: 
- `async upload_file_to_sharepoint(site_id: str, folder_path: str, upload_file: UploadFile)`: 
- `async delete_file_from_sharepoint(site_id: str, file_path: str)`: 
- `async download_file_content(site_id: str, file_path: str)`: Fetch a file's raw bytes via the app-only Graph token, for rendering
- `async download_thumbnail(site_id: str, file_path: str, size: str='medium')`: Small preview image SharePoint renders itself for images, videos (a frame),
- `async get_preview_url(site_id: str, file_path: str)`: Mint a short-lived, embeddable Microsoft preview link for a file via the
- `build_sharepoint_folder_path(user_name: str, project_name: str, service_request_number: str, root_folder: str…`: 
- `validate_upload_metadata(filename: str, size: int, content_type: str \| None=None)`: Same allow/deny rules as _validate_uploaded_file, applied to what the
- `async create_upload_session(site_id: str, folder_path: str, filename: str)`: Opens a Graph upload session for folder_path/filename. conflictBehavior
- `async get_drive_item(site_id: str, item_id: str)`: 
- `async read_item_head(site_id: str, item_id: str, length: int=16)`: First `length` bytes of a stored file (HTTP Range), for the byte-
- `async delete_drive_item(site_id: str, item_id: str)`: 
- `async verify_direct_upload(site_id: str, item_id: str, folder_path: str, expected_size: int, content_type: st…`: Checks a browser-uploaded file really is what the upload session was
- `async get_download_url(site_id: str, file_path: str)`: A short-lived (about 1 h), pre-authenticated direct download link for a
- `async replace_item_content(site_id: str, item_id: str, data: bytes, content_type: str)`: Overwrite a file's bytes in place. SharePoint keeps the previous bytes
- `async grant_item_edit_access(site_id: str, item_id: str, email: str)`: Give one person (by their M365 sign-in email) edit rights on one file,
- `async list_item_versions(site_id: str, item_id: str)`: Newest first: [{version, modified_at, modified_by, size}]. modified_by
- `async download_item(site_id: str, item_id: str, as_pdf: bool=False)`: A file's current bytes; as_pdf=True has SharePoint render a Word file
- `async download_item_version(site_id: str, item_id: str, version_id: str)`: Bytes of one older version of a file (SharePoint keeps them on every
- _8 private name(s) not listed_

### `app/utils/value_diff.py`

Did a field really change? — used before writing an audit / timeline row.

- `same_value(old: Any, new: Any)`: 
- `changed(old: Any, new: Any)`: 
- _2 private name(s) not listed_

