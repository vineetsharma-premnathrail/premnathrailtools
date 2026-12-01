---
doc_id: ERP-WF-RPT-001
title: Reports and documents: business processes and workflows
category: Workflow
status: Draft
version: 1.0
owner: Vineet Sharma (Project Lead)
audience: Business users, analysts, developers, auditors
last_verified: 2026-11-26
review_cycle: Monthly
---

# Reports and documents: business processes and workflows

## 1. Process map
```mermaid
flowchart LR
  R[Record: quotation, MOM, letter, certificate] --> C[Create in Word]
  C --> SP[(SharePoint: letterhead draft)]
  SP --> E[Edit in Word Online]
  E --> V[Versions under each person's name]
  V --> D[Download .docx or PDF from latest]
  R --> REV{Record revised?}
  REV -- yes --> ST[Stale: rebuild]
  ST --> SP
  M[Module reports] --> RUN[Run, filter, drill]
  RUN --> X[Export to Excel]
```
Figure 1: Life of a Word document of record, and of a report. Text equivalent in sections 2.1 to 2.7.

## 2. Processes

### 2.1 Create and edit a Word document (letters, quotations, minutes of meeting)
**Trigger:** the user wants the document of a record. **Actors:** user with the record's edit grant. **Result:** a letterhead draft in SharePoint that people edit in Word Online.

| Step | Actor | Action | System response | Next |
|---|---|---|---|---|
| 1 | User | Opens the record (quotation, activity minutes, project letter, service visit, purchase order, handover certificate, inspection report and others) | The Word button shows state: **Create in Word** if none; else the menu "Word document · v<n>" | 2 |
| 2 | User | Clicks **Create in Word** (or **Save & Edit in Word** in the letter dialog and Quality documents) | The page saves its unsaved data first when it has to; a new browser tab opens at once so popup blockers allow it | 3 |
| 3 | System | Checks module access, grants and the record (data scope) | Builds the .docx on the company letterhead; uploads it to the record's SharePoint folder; stores a `managed_documents` row and a `generated` event with the SharePoint version | 4 |
| 4 | System | Grants the person edit rights on the file (first time only) | `edit_access` event; returns the Word Online link; the new tab goes there | 5 |
| 5 | User | Edits in Word Online | SharePoint saves automatically; each save is a version under the person's own Microsoft account | 6 |
| 6 | User | Returns to the portal tab | The panel reloads on focus and shows the new version and "Edited in Word" changes | end |

**States:** none > draft (current revision) > stale (record revised after the draft). Who moves it: any holder of the edit grant. A stale draft blocks Edit until rebuilt.

**Approvals:** none in this module; a quotation or quality record may have its own approval type (see [Approval types](../../12-reference/approval-types.md)).

**Exceptions and controls (real messages):**
| Situation | Message | Recovery |
|---|---|---|
| SharePoint not configured | 503 "SharePoint is not configured on this server (SHAREPOINT_SITE_ID is empty), so editable documents can't be stored. Ask an admin to set it." | Admin sets the server value |
| Unknown document type | 404 "'<type>' is not a document type that supports Word editing." | Report the screen |
| No module access | 403 "You need access to the '<module>' module to open this document. Ask an admin to assign it." | Ask admin |
| No grant | 403 "Your roles don't allow you to open / create or edit this Word document (needs <permission>). Ask an admin to add it to one of your roles" | Ask admin |
| Draft already exists | 409 "A Word draft for '<title>' already exists. Open it to edit, ..." | Use Edit in Word |
| No Word file yet | 404 "No Word document has been created for <title> yet. Click 'Create Word' first." | Create in Word |
| Account without email | 400 "Your portal account has no email, so SharePoint can't give you edit access. Ask an admin to add your Microsoft 365 email." | Ask admin |
| No Word Online link | 502 "SharePoint did not return a Word Online link for this document. Regenerate it." | Rebuild |
| Status check failed | Inline red text with **Retry** | Retry |
Error popup title is "Word Document".

### 2.2 Record revised after the draft (stale)
| Step | Actor | Action | System response | Next |
|---|---|---|---|---|
| 1 | Anyone | Changes the record so its revision number rises | The panel shows "This Word draft was made from an older version of the <record>, so it may not match." | 2 |
| 2 | Editor | Chooses **Rebuild from current revision & edit** | A new draft is built from current data and a new `managed_documents` row becomes active; the older row stays as history | 3 |
| 3 | Editor | Edits in Word | As 2.1 steps 4 to 6 | end |
Read-only users see the warning without the rebuild entry.

### 2.3 Look at changes and history
| Step | Actor | Action | System response | Next |
|---|---|---|---|---|
| 1 | Viewer | Opens the menu > **What was edited in Word** | Compares the version the system built with the latest: added and removed lines, images, changed amounts | 2 |
| 2 | Viewer | Opens **History (n versions)** | Lists version, action (Generated by system, Rebuilt from system data, Revised copy uploaded, Edited in Word), person, time | end |
When amounts changed in Word, a warning box shows "Amounts were changed in the Word file". A comparison failure shows 422 "Could not compare the Word versions (...). The file may not be a valid .docx - download it and check it opens in Word." Version list failure text shows inline.

API only (not offered in the panel since 2026-10-19): **upload a revised copy** (`.docx`, at most 25 MB; 400 "That file is not a Word .docx document. Save it as .docx in Word and upload again."; 400 "... is N MB - the limit is 25 MB. Compress large images in Word ...") and **regenerate** (overwrites the draft from system data; the previous content stays as an older SharePoint version).

### 2.4 Download and PDF
| Step | Actor | Action | System response | Next |
|---|---|---|---|---|
| 1 | User | Menu > **Download .docx** | Latest Word file with all edits | end |
| 2 | User | The record's own **Download PDF** | If a Word document exists for the current revision, SharePoint renders the latest version to PDF; else a fresh render from the record | end |
PDF is secondary: it is never stored as the record.

### 2.5 Attach and store a file in SharePoint
| Step | Actor | Action | System response | Next |
|---|---|---|---|---|
| 1 | User | Uploads a file on a record (user, company, plant, quality, store, and other documents) | Size checked (2 GB), real byte signature must match extension (400 or 413 with the file name) | 2 |
| 2 | System | Up to 4 MB: simple upload; larger: chunked in 10 MB parts | File stored under `<root>/<area>/<name>` in the company site | 3 |
| 3 | System | Saves path, link, size on the record | Viewing goes through the portal's permission check; no SharePoint link is shared directly | end |
Share links to library documents are signed (see [ADR 0004](../../11-decisions/0004-signed-document-share-links.md)). SharePoint not configured gives 503 "SharePoint site is not configured".

### 2.6 Run a report (Service and CRM)
**Trigger:** user opens Service > Reports or CRM > Reports. **Actors:** holder of the Reports tab View. **Result:** numbers, charts and records within the user's data scope.

| Step | Actor | Action | System response | Next |
|---|---|---|---|---|
| 1 | User | Opens Reports | Catalogue of the reports and dashboards the user may use; money and per-person content hidden when not granted | 2 |
| 2 | User | Picks a report chip (Service: Overview, Engineers, Pending & Ageing, Timing, Customers & Machines, Billing, Visits; CRM: Leads, Quotations and the CRM dashboard) | Summary opens with the report's defaults | 3 |
| 3 | User | Sets period (preset or dates), "Date to use", **Compare** with an earlier period, filters, search; switches Summary or Detail | Re-runs; active filters strip shows what applies; a report may lock some filters | 4 |
| 4 | User | Clicks a number | Drill sheet lists the records behind it; Open full report keeps the filters | 5 |
| 5 | User | **Reset this report** | Back to defaults | end |
Exceptions: 404 "There are no reports for module '<module>'. Open Reports from the module's own menu."; 404 "<Module> has no report called '<key>' - it may have been renamed. Reload the Reports page and pick it again."; 422 "Unknown filter '<key>' for <dataset>. Allowed: ... reload the page if it was just updated."; 403 naming the missing tab permission.

### 2.7 Export a report to Excel
| Step | Actor | Action | System response | Next |
|---|---|---|---|---|
| 1 | User with Export | Clicks **Export to Excel** | A sheet asks which sheets (summary, detail) and which more reports of the module to include | 2 |
| 2 | System | Builds the workbook from the same scoped data; head sheet has company, module, user, generated time (IST), scope, filters, definitions | If a chosen extra report is not allowed to the user it is left out and named in the `X-Reports-Skipped` header | 3 |
| 3 | System | Writes an audit row "Exported <Module> > <Report> (period; filters; N records)" | File name carries module, report and dates | end |
Exception: 422 "This export would have N records (limit 50,000). Narrow the period or add a filter, then export again."

## 3. Notifications raised
This module raises none of its own; creating, editing and exporting write audit or event rows only. Delivery channels and role settings are in [Platform workflows](../platform/workflows.md) section 3.
| Event | Who | Channel |
|---|---|---|
| Word document generated, edited, rebuilt | nobody | none (event rows only) |
| Report exported | nobody | none (audit row only) |

## Open points
- verify: that no module notifies on document generation (search found no `register_direct` for managed documents).
- verify: the exact button label of **Create in Word** versus **Save & Edit in Word** per screen (panel versus dialogs).
- verify: the extra-reports choice in the export sheet (`ExportReportSheet.tsx`) was read only by its props.

## Related documents
- [Overview](overview.md) · [Requirements](requirements.md) · [Inputs and outputs](io.md)
- [Platform workflows](../platform/workflows.md) · [SharePoint](../../05-integration/sharepoint.md)
