---
doc_id: ERP-MOD-CRM-011
title: CRM - Activities and follow-ups
category: Module
status: Draft
version: 1.0
owner: Vineet Sharma (Project Lead)
audience: Business development users, sales managers, administrators, developers
last_verified: 2026-12-07
review_cycle: Monthly
source_commit: 3cdd5ead plus uncommitted working-tree changes
sources: backend/app/modules/crm/routes/activities.py, backend/app/modules/crm/schemas/activity.py, backend/app/modules/crm/models/activity.py, backend/app/modules/crm/models/activity_attachment.py, backend/app/modules/crm/services/notify.py, backend/app/modules/crm/services/user_ref.py, backend/app/modules/crm/access.py, backend/app/modules/crm/reports/mom_docx.py, backend/app/tasks/followup_reminders.py, backend/app/tasks/tender_deadline_reminders.py, backend/app/core/jobs.py, backend/app/core/data_scope.py, backend/app/core/permissions.py, backend/app/core/features/crm.py, backend/app/core/events/crm.py, backend/app/core/events/direct_scheduled.py, backend/app/modules/main/routes/home.py, backend/app/main.py, frontend/src/app/dashboard/crm/followups/page.tsx, frontend/src/components/crm/ActivityForm.tsx, frontend/src/components/crm/ActivityViewDialog.tsx, frontend/src/components/crm/MomExportDialog.tsx, frontend/src/components/crm/changeRights.ts, frontend/src/components/crm/constants.ts, frontend/src/components/crm/InquiryDetailPanel.tsx, frontend/src/components/crm/TenderDetailPanel.tsx
---

# CRM - Activities and follow-ups

This document covers the CRM follow-up (the table `crm_activities`, called an "Activity" in code and a "Follow Up" on screen): what a follow-up is, how it is logged, edited, closed and deleted, its photos, its Minutes of Meeting (MoM) link, the daily reminders and the data scope that decides who sees it. Customer organizations, inquiries, tenders, stages and quotations are described in their own documents: [organizations-and-customer-master.md](organizations-and-customer-master.md), [inquiries.md](inquiries.md), [tenders.md](tenders.md), [pipeline-stages-and-workflow.md](pipeline-stages-and-workflow.md), [quotations.md](quotations.md). The Word and PDF MoM built from several follow-ups is described further in [technical-offers-and-mom.md](technical-offers-and-mom.md). Permission keys, the notification and job matrix of the whole module are in [crm-settings-and-access.md](crm-settings-and-access.md).

Generated references: [CRM API](../../03-reference/api/crm.md), [CRM tables](../../03-reference/database/crm.md), [permissions](../../03-reference/permissions.md), [notification events](../../03-reference/notification-events.md), [scheduled jobs](../../03-reference/scheduled-jobs.md).

## 1. Place in the business flow

A follow-up records what happened in a contact with the customer (a call, an e-mail, a meeting) and when the next contact is due. It belongs to the Customer and BD steps of the core flow. Follow-ups hang off an inquiry, a tender or a customer organization (`backend/app/modules/crm/models/activity.py:16`, `backend/app/modules/crm/models/activity.py:18`). The follow-up carries a free-form MoM (observation, action plan, attendees) that can be exported as a Word document (`backend/app/modules/crm/routes/activities.py:396`).

Two follow-up types are created by the system and not by a user: logging an inquiry that has a next follow-up date creates a follow-up of type `Follow-up`, and logging a tender that has a submission or closing date creates one of type `Submission` (`backend/app/modules/crm/routes/inquiries.py:252`, `backend/app/modules/crm/routes/inquiries.py:254`, `backend/app/modules/crm/routes/tenders.py:206`, `backend/app/modules/crm/routes/tenders.py:209`). Neither value is offered by the follow-up form (see section 9, "Code observations"). Bulk import of organizations and inquiries also creates inquiry follow-ups from the follow-up columns of the import file: type defaults to `Follow-up`, status to `Open`, any text is accepted for both, and a row is skipped when a follow-up with the same inquiry, activity date and remarks already exists (`backend/app/modules/crm/routes/bulk_import.py:642`, `backend/app/modules/crm/routes/bulk_import.py:646`, `backend/app/modules/crm/routes/bulk_import.py:650`, `backend/app/modules/crm/routes/bulk_import.py:658`).

## 2. Screens

| Screen | Route | Purpose | Actions | Source |
|---|---|---|---|---|
| Follow-ups (cross-record list) | `/dashboard/crm/followups` (`?bucket=open|overdue|today`) | One table of the follow-ups the user's data scope covers, in three buckets: "Open Follow-ups", "Overdue Follow-ups", "Today's Follow-ups". Columns Type, Related, Customer Organization, Due Date, Assigned To, Remarks, Status. Page title "Follow-ups" and a line "<n> record(s) found". Read-only: a row opens its inquiry or tender; the Related and Customer Organization cells are links to the record and the organization; a follow-up on an organization has no Related link. A "← Back" button returns to the CRM Dashboard | none besides open | `frontend/src/app/dashboard/crm/followups/page.tsx:19`, `frontend/src/app/dashboard/crm/followups/page.tsx:21`, `frontend/src/app/dashboard/crm/followups/page.tsx:109`, `frontend/src/app/dashboard/crm/followups/page.tsx:120`, `frontend/src/app/dashboard/crm/followups/page.tsx:82` |
| Follow Ups tab of an inquiry | `/dashboard/crm/inquiries/<signed ref>` tab "Follow Ups" | The follow-ups of one inquiry: "+ Add Follow Up", "Export Meeting MOM", and per row View, Edit, Change status, "Export MoM", Delete | see section 4 | `frontend/src/components/crm/InquiryDetailPanel.tsx:51`, `frontend/src/components/crm/InquiryDetailPanel.tsx:1578`, `frontend/src/components/crm/InquiryDetailPanel.tsx:1653` |
| Follow Ups tab of a tender | `/dashboard/crm/tenders/<signed ref>` tab "Follow Ups" | Same as the inquiry tab, on a tender | same | `frontend/src/components/crm/TenderDetailPanel.tsx:46`, `frontend/src/components/crm/TenderDetailPanel.tsx:594`, `frontend/src/components/crm/TenderDetailPanel.tsx:651` |
| Add / Edit Follow Up (popup) | opened from the two tabs | Form "Add Follow Up" or "Edit Follow Up" (component `ActivityForm`) | Cancel, submit | `frontend/src/components/crm/ActivityForm.tsx:222` |
| Follow-up view (popup) | opened by "View" | Read-only details, photos and the Minutes of Meeting panel (component `ActivityViewDialog`) | Close | `frontend/src/components/crm/ActivityViewDialog.tsx:24` |
| Export Meeting MOM (popup) | button "Export Meeting MOM" | Builds one MoM from several follow-ups of the record (component `MomExportDialog`) | Export PDF, Export Word (.docx), Close | `frontend/src/components/crm/MomExportDialog.tsx:107` |

The tab "Follow Ups" of an inquiry or tender shows only when the role holds View on the Follow-ups feature (`frontend/src/components/crm/InquiryDetailPanel.tsx:69`, `frontend/src/components/crm/TenderDetailPanel.tsx:130`). A role can additionally hide the tab on screen with the visibility switches `inq_detail_followups` and `tnd_detail_followups` (`backend/app/core/features/crm.py:177`, `backend/app/core/features/crm.py:189`).

The follow-ups of an inquiry or a tender also appear as entries of kind "Follow Up" in the Timeline tab, dated by the follow-up's activity date, else its creation time; they are read only when the role holds View on Follow-ups (`frontend/src/components/crm/InquiryDetailPanel.tsx:1807`, `frontend/src/components/crm/InquiryDetailPanel.tsx:1853`, `frontend/src/components/crm/InquiryDetailPanel.tsx:1859`, `frontend/src/components/crm/TenderDetailPanel.tsx:794`).

A customer organization has no Follow-ups tab. Its tabs are Overview, Contacts, Inquiries, Tenders and Audit Trail (`frontend/src/components/crm/OrganizationDetailPanel.tsx:29`). The backend still accepts follow-ups logged against an organization (see section 4), but no screen in the front end creates or lists them per organization; they can only appear in the cross-record Follow-ups list (see section 9).

### Follow-up list behaviour

- The list loads `GET /crm/activities` with `limit: 10000`; bucket Open sends `status=Open`, Overdue sends `overdue=true`, Today sends `due_today=true` (`frontend/src/app/dashboard/crm/followups/page.tsx:55`, `frontend/src/app/dashboard/crm/followups/page.tsx:56`).
- Rows are sorted by next follow-up date ascending in the browser; a follow-up with no date shows "To Be Decided" (`frontend/src/app/dashboard/crm/followups/page.tsx:62`, `frontend/src/app/dashboard/crm/followups/page.tsx:130`).
- An empty bucket shows "No follow-ups found."; a failed load shows "Could not load follow-ups — check your connection and reload; if it persists your account may lack access to this module." (`frontend/src/app/dashboard/crm/followups/page.tsx:118`, `frontend/src/app/dashboard/crm/followups/page.tsx:58`).
- A note above the table states the user's data scope when it is narrower than the whole organization (`frontend/src/app/dashboard/crm/followups/page.tsx:104`, `frontend/src/components/shared/ScopeNote.tsx:27`).
- The Remarks column shows the rich text stripped of formatting (`frontend/src/app/dashboard/crm/followups/page.tsx:133`).
- The three counts on the CRM Dashboard ("Open follow-ups", "Overdue follow-ups", "Due today") are links to the three buckets (`frontend/src/app/dashboard/crm/page.tsx:90`, `frontend/src/app/dashboard/crm/page.tsx:91`, `frontend/src/app/dashboard/crm/page.tsx:92`). The home screen has a card "Overdue follow-ups" that opens the Overdue bucket (`backend/app/modules/main/routes/home.py:56`).

## 3. Data model

### Follow-up (`crm_activities`)

| Column | Type | Meaning | Source |
|---|---|---|---|
| `id` | integer, key | Identity | `backend/app/modules/crm/models/activity.py:13` |
| `activity_type` | text 50, optional | Free text. The form offers four values (section 5) | `backend/app/modules/crm/models/activity.py:14` |
| `subject` | text 255, optional | Brief subject | `backend/app/modules/crm/models/activity.py:15` |
| `org_id` | integer, optional, indexed | Customer organization (a snapshot taken when the follow-up is logged) | `backend/app/modules/crm/models/activity.py:16` |
| `org_contact_id` | integer, optional | First (primary) contact person | `backend/app/modules/crm/models/activity.py:17` |
| `contact_ids` | JSON list of integers, optional | All contact persons present, including the primary one | `backend/app/modules/crm/models/activity.py:39` |
| `related_module` | text 30, optional | `inquiry`, `tender` or `organization` in practice; the column and the schema accept any text | `backend/app/modules/crm/models/activity.py:18`, `backend/app/modules/crm/schemas/activity.py:128` |
| `related_id` | integer, optional | Id of the inquiry, tender or organization | `backend/app/modules/crm/models/activity.py:19` |
| `universal_id` | text 50, optional | The number of the parent inquiry or tender, copied from the form | `backend/app/modules/crm/models/activity.py:20`, `frontend/src/components/crm/ActivityForm.tsx:186` |
| `activity_date` | date, optional | Date of the contact (the form pre-fills today's local date) | `backend/app/modules/crm/models/activity.py:21`, `frontend/src/components/crm/ActivityForm.tsx:41` |
| `next_followup` | date, optional | Date the next contact is due; the reminders, the buckets and the dashboard counts read this | `backend/app/modules/crm/models/activity.py:22` |
| `assigned_to` | text 150, optional | Display name of the responsible person (free text) | `backend/app/modules/crm/models/activity.py:23` |
| `assigned_to_id` | integer, FK `users.id`, optional, indexed | The user the name resolved to; data scope and reminders use the id first | `backend/app/modules/crm/models/activity.py:24` |
| `status` | text 20, required, default `Open` | See section 5 | `backend/app/modules/crm/models/activity.py:25` |
| `remarks` | text, optional | Observation, rich text (cleaned HTML) | `backend/app/modules/crm/models/activity.py:26` |
| `action_plan` | text, optional | Action plan, rich text (cleaned HTML) | `backend/app/modules/crm/models/activity.py:27` |
| `created_by_id` | integer, optional, indexed | Creator (no foreign key) | `backend/app/modules/crm/models/activity.py:28` |
| `mom_items` | JSON list, optional | Rows `{observation, action_plan, responsibility, target_date}` for a multi-row MoM | `backend/app/modules/crm/models/activity.py:32`, `backend/app/modules/crm/schemas/activity.py:113` |
| `mom_revision` | integer, required, default 0 | Raised when MoM-relevant content changes (section 7) | `backend/app/modules/crm/models/activity.py:35` |
| timestamps, `is_deleted`, `deleted_at` | mixins | Soft delete | `backend/app/modules/crm/models/activity.py:10` |

### Photo (`crm_activity_attachments`)

A photo row keeps only the pointer to the file in SharePoint: `activity_id` (indexed), `filename` (255), `content_type`, `size`, `sharepoint_path` (1000), `sharepoint_url` (1000) and `created_by_id` (`backend/app/modules/crm/models/activity_attachment.py:14`, `backend/app/modules/crm/models/activity_attachment.py:21`).

### Rich text cleaning

`remarks` and `action_plan` come from the rich-text editor and are shown as HTML. The server cleans the HTML on the way in. Allowed tags: b, strong, i, em, u, ul, ol, li, p, div, span, a, h1 to h6 (and `br`). A span keeps only a `font-size` in px (one or two digits); a link keeps only an `href` with scheme http, https, mailto or tel and gets `target="_blank"` and `rel="noopener noreferrer"`. Script, style, head, title, iframe, object, embed, noscript, template, svg, math, textarea, select and option, together with their content, are dropped (`backend/app/modules/crm/schemas/activity.py:14`, `backend/app/modules/crm/schemas/activity.py:16`, `backend/app/modules/crm/schemas/activity.py:17`, `backend/app/modules/crm/schemas/activity.py:18`, `backend/app/modules/crm/schemas/activity.py:80`, `backend/app/modules/crm/schemas/activity.py:90`).

## 4. Routes

All routes sit under `/crm/activities` and need the CRM app (`require_app_access("crm")`) (`backend/app/modules/crm/routes/activities.py:29`). The tab a follow-up belongs to follows its parent: a follow-up on an inquiry or tender is governed by the Inquiries & Tenders feature "Follow-ups"; a follow-up on an organization, or with no parent, by the Customer Organizations tab (`backend/app/modules/crm/access.py:28`, `backend/app/modules/crm/access.py:179`). "Edit scope" below is the per-role "Data access › Edit" level, see section 6.

| Method and path | Permission | Purpose | Source |
|---|---|---|---|
| `GET /crm/activities/team-members` | CRM app only | Active internal users `{id, name, designation}` ordered by name; no screen calls it: the client method `listTeamMembers` (`frontend/src/lib/api.ts:650`) has no caller, the MoM dialog reads `usersApi.directory()` (`frontend/src/components/crm/MomExportDialog.tsx:69`); only tests use the route | `backend/app/modules/crm/routes/activities.py:43`, `backend/app/modules/crm/routes/activities.py:51` |
| `GET /crm/activities` | With `related_module`: View on the parent's tab (`crm:inquiries_tenders.followups:view` or `crm:organizations:view`). Without it: View on Customer Organizations or on Inquiries & Tenders | List. Query: `search`, `status`, `org_id`, `related_module`, `related_id`, `overdue`, `due_today`, `skip` (0), `limit` (200). Newest id first | `backend/app/modules/crm/routes/activities.py:118`, `backend/app/modules/crm/routes/activities.py:133`, `backend/app/modules/crm/routes/activities.py:181` |
| `POST /crm/activities` | `crm:inquiries_tenders.followups:create` for inquiry or tender, `crm:organizations:edit` otherwise; parent in data scope | Create. Sets `assigned_to_id` by resolving the typed name, `created_by_id` to the caller | `backend/app/modules/crm/routes/activities.py:185`, `backend/app/modules/crm/routes/activities.py:192`, `backend/app/modules/crm/routes/activities.py:199` |
| `PATCH /crm/activities/{id}` | `crm:inquiries_tenders.followups:edit` or `crm:organizations:edit`; follow-up in data scope; follow-up inside the Edit scope | Partial update | `backend/app/modules/crm/routes/activities.py:206`, `backend/app/modules/crm/routes/activities.py:216`, `backend/app/modules/crm/routes/activities.py:217`, `backend/app/modules/crm/routes/activities.py:218` |
| `POST /crm/activities/{id}/attachments` | as edit, plus Edit scope | Upload one or more photos (multipart field `files`) | `backend/app/modules/crm/routes/activities.py:236` |
| `GET /crm/activities/{id}/attachments/{attachment_id}/content` | View on the parent's tab, follow-up in data scope | Photo bytes for the in-app preview, fetched with the app-only Graph token, never the raw SharePoint link | `backend/app/modules/crm/routes/activities.py:289`, `backend/app/modules/crm/routes/activities.py:306` |
| `DELETE /crm/activities/{id}/attachments/{attachment_id}` | as edit, plus Edit scope | Remove one photo; returns the updated follow-up | `backend/app/modules/crm/routes/activities.py:320`, `backend/app/modules/crm/routes/activities.py:332` |
| `DELETE /crm/activities/{id}` | Inquiry or tender: `crm:inquiries_tenders.followups:delete` and creator-only; organization: `crm:organizations:delete` with the company-wide own-record rule | Soft delete | `backend/app/modules/crm/routes/activities.py:353`, `backend/app/modules/crm/routes/activities.py:363` |
| `POST /crm/activities/{id}/mom-docx` | `crm:inquiries_tenders.followups:print` for inquiry or tender, `crm:organizations:view` otherwise; follow-up in data scope | One-click Word MoM of a single follow-up (section 7) | `backend/app/modules/crm/routes/activities.py:396`, `backend/app/modules/crm/routes/activities.py:410` |

Managed-document routes for the MoM (open, edit in Word, regenerate) are the generic ones of the managed-documents service, registered for entity type `crm_activity_mom` with the app `crm` (`backend/app/modules/crm/routes/activities.py:442`, `backend/app/modules/crm/routes/activities.py:31`).

The meeting-level MoM export is not on this router. It is `POST /crm/inquiries/{id}/mom-docx`, `POST /crm/inquiries/{id}/mom-pdf`, `POST /crm/tenders/{id}/mom-docx` and `POST /crm/tenders/{id}/mom-pdf`, each needing `crm:inquiries_tenders.followups:print` (`backend/app/modules/crm/routes/inquiries.py:785`, `backend/app/modules/crm/routes/inquiries.py:809`, `backend/app/modules/crm/routes/tenders.py:643`, `backend/app/modules/crm/routes/tenders.py:665`).

### Listing rules

1. A request with `related_module` needs View on that parent's tab; one without it needs View on Customer Organizations or on Inquiries & Tenders, else the error is "You don't have 'View' permission on CRM › Customer Organizations or CRM › Inquiries & Tenders. Ask an admin to add it to one of your roles (Organization › Role & Permissions — the Permission Matrix)." (`backend/app/modules/crm/routes/activities.py:133`, `backend/app/modules/crm/routes/activities.py:136`, `backend/app/modules/crm/access.py:37`, `backend/app/modules/crm/access.py:41`).
2. A cross-record list (no `related_module`) leaves out inquiry and tender follow-ups when the role lacks `crm:inquiries_tenders.followups:view` (`backend/app/modules/crm/routes/activities.py:138`, `backend/app/modules/crm/routes/activities.py:140`).
3. With `related_module` and `related_id`, the parent record must be inside the user's data scope and then every follow-up of that record is listed. With only `org_id`, the organization must be in scope (always true for a CRM user, because organizations are shared) and no follow-up scope filter is applied (see observation 10). With neither, the list is limited by the follow-up scope filter of section 6 (`backend/app/modules/crm/routes/activities.py:145`, `backend/app/modules/crm/routes/activities.py:150`).
4. `overdue` returns follow-ups with status `Open` and `next_followup` before today; `due_today` returns `Open` ones whose date is today. The dashboard counts use the same definition (`backend/app/modules/crm/routes/activities.py:153`, `backend/app/modules/crm/routes/activities.py:158`, `backend/app/modules/crm/routes/dashboard.py:36`, `backend/app/modules/crm/routes/dashboard.py:37`).
5. `org_id` matches the follow-up's own `org_id` and also any follow-up logged against an inquiry or tender that currently belongs to that organization, because `org_id` is a snapshot that can drift when the parent's organization is edited (`backend/app/modules/crm/routes/activities.py:159`, `backend/app/modules/crm/routes/activities.py:173`).
6. `search` matches `universal_id` or `remarks` (case-insensitive, `%` and `_` escaped) (`backend/app/modules/crm/routes/activities.py:178`, `backend/app/modules/crm/routes/activities.py:180`).
7. Each row is enriched with contact names and details (name, designation, mobile, email), the label (universal id) of the linked inquiry or tender, the organization name, the creator's name and the photo list (`backend/app/modules/crm/routes/activities.py:55`, `backend/app/modules/crm/routes/activities.py:111`, `backend/app/modules/crm/routes/activities.py:113`).

### Create rules

- The parent is checked: an inquiry or tender parent must be in the user's data scope; otherwise `related_id`, falling back to `org_id`, is checked as an organization (`backend/app/modules/crm/routes/activities.py:193`, `backend/app/modules/crm/routes/activities.py:196`).
- The typed `assigned_to` is resolved to a user id by exact, case-insensitive match on name or e-mail among active users; zero or several matches leave the id empty and the name works alone as a fallback (`backend/app/modules/crm/services/user_ref.py:15`, `backend/app/modules/crm/services/user_ref.py:24`).
- `mom_items` are stored as JSON (`backend/app/modules/crm/routes/activities.py:198`).

### Update rules

- Every field sent is written. A change to `subject`, `org_id`, `assigned_to`, `contact_ids`, `remarks`, `action_plan` or `next_followup` raises `mom_revision` by one (once per request); `status`, `activity_type`, `activity_date`, `org_contact_id` and `mom_items` do not (`backend/app/modules/crm/routes/activities.py:34`, `backend/app/modules/crm/routes/activities.py:221`, `backend/app/modules/crm/routes/activities.py:230`).
- When `assigned_to` changes, or the id is still empty, the id is resolved again (`backend/app/modules/crm/routes/activities.py:227`, `backend/app/modules/crm/routes/activities.py:228`).
- The update schema has no `org_id`, `related_module` or `related_id`: the parent cannot be changed (`backend/app/modules/crm/schemas/activity.py:140`, `backend/app/modules/crm/schemas/activity.py:151`).

## 5. Activity types, statuses and follow-up dates

### Activity types

The form offers four types, "Call", "Email", "Meet at Client/Site Office" and "Meet at Own Office" (`frontend/src/components/crm/constants.ts:31`). The default is the first, "Call". When an existing follow-up carries a type not in the list (for example `Follow-up` or `Submission` created by the system), the edit form silently shows "Call" and saves it if the user presses save (`frontend/src/components/crm/ActivityForm.tsx:34`, `frontend/src/components/crm/ActivityForm.tsx:37`, `frontend/src/components/crm/ActivityForm.tsx:39`). The schema sets no length limit; the column is text 50 (`backend/app/modules/crm/schemas/activity.py:123`, `backend/app/modules/crm/models/activity.py:14`).

### Status values

The form and the row menu offer `Open`, `Closed` and `Hold` (`frontend/src/components/crm/constants.ts:33`). The server default for a new follow-up is `Open` and it the schema sets no length limit, the column is text 20 (`backend/app/modules/crm/schemas/activity.py:134`, `backend/app/modules/crm/models/activity.py:25`).

| Value | Meaning in code | Effect | Source |
|---|---|---|---|
| `Open` | Pending work | Counted as open follow-up; overdue and due-today counts; the only value the reminder job considers | `backend/app/modules/crm/routes/dashboard.py:35`, `backend/app/tasks/followup_reminders.py:61` |
| `Closed` | Done | Leaves every open count and every reminder | `backend/app/modules/crm/routes/dashboard.py:36` |
| `Hold` | Parked | Same as `Closed` for counts and reminders: "Closed/Hold ones are not pending work" | `backend/app/modules/crm/routes/activities.py:156` |

There is no state machine. Any status may be set from any other status, by the edit form or by "Change status" on the row, which sends `PATCH {status}` and reloads (`frontend/src/components/crm/InquiryDetailPanel.tsx:1566`, `frontend/src/components/crm/InquiryDetailPanel.tsx:1655`).

| From | To | Trigger | Source |
|---|---|---|---|
| any | `Open`, `Closed` or `Hold` | Edit form status field, or "Change status" on a row | `frontend/src/components/crm/ActivityForm.tsx:253`, `frontend/src/components/crm/InquiryDetailPanel.tsx:1655` |
| (new) | `Open` | Default on create | `backend/app/modules/crm/schemas/activity.py:134` |

### Next follow-up date

`next_followup` is optional and has no validation: it may be in the past, and "To Be Decided" is how the screens show an empty date (`frontend/src/app/dashboard/crm/followups/page.tsx:130`, `frontend/src/components/crm/ActivityViewDialog.tsx:32`). The form uses a date field with no minimum (`frontend/src/components/crm/ActivityForm.tsx:249`). The date drives the buckets (section 2), the dashboard counts and the reminders (section 8). A follow-up with an empty date is never reminded about, because the reminder query compares the date with tomorrow (`backend/app/tasks/followup_reminders.py:62`).

## 6. Who can do what and data scope

### Permissions

The follow-up feature is declared with the actions below. The "Inherits from" column is the tab action a role gets the feature action from until that role is customised for the tab (see [crm-settings-and-access.md](crm-settings-and-access.md)).

| Action | Permission key | Inherits from | Used by | Source |
|---|---|---|---|---|
| View follow-ups of an inquiry or tender | `crm:inquiries_tenders.followups:view` | `crm:inquiries_tenders:view` | list, view dialog, photo preview, timeline, Follow Ups tab | `backend/app/core/features/crm.py:46`, `backend/app/core/features/crm.py:47` |
| Log a follow-up | `crm:inquiries_tenders.followups:create` | `edit` of the tab | `POST /crm/activities` | `backend/app/core/features/crm.py:47` |
| Edit a follow-up, change its status, add or remove photos | `crm:inquiries_tenders.followups:edit` | `edit` of the tab | `PATCH`, attachments | `backend/app/core/features/crm.py:47` |
| Delete a follow-up | `crm:inquiries_tenders.followups:delete` | `delete` of the tab | `DELETE` | `backend/app/core/features/crm.py:47` |
| Export MoM | `crm:inquiries_tenders.followups:print` | `print` of the tab | all four MoM exports | `backend/app/core/features/crm.py:47` |
| Organization follow-up: view, create, edit, photos | `crm:organizations:view` for view and MoM, `crm:organizations:edit` for create, edit and photos | not applicable | same routes with `related_module` empty or `organization` | `backend/app/modules/crm/access.py:179`, `backend/app/modules/crm/routes/activities.py:192` |
| Organization follow-up: delete | `crm:organizations:delete` | not applicable | `DELETE` | `backend/app/modules/crm/routes/activities.py:367` |

The tab "Inquiries & Tenders" has the actions view, create, edit, delete, approve, reject, export and print; "Customer Organizations" has view, create, edit, delete, export and import (`backend/app/core/permission_registry.py:91`, `backend/app/core/permission_registry.py:92`, `backend/app/core/permission_registry.py:37`).

### Data scope

A follow-up is registered with the data-scope service as "CRM follow-up". "Own" is `created_by_id`; "assigned" is `assigned_to_id`, with the name as a fallback only while the id is empty (a row that has an id is never matched by name) (`backend/app/modules/crm/access.py:63`, `backend/app/modules/crm/access.py:70`, `backend/app/modules/crm/access.py:101`).

A user sees a follow-up in two ways, either of which is enough (`backend/app/modules/crm/access.py:138`, `backend/app/modules/crm/access.py:149`):

1. the follow-up is inside the user's own scope for the CRM module (own, own plus assigned, department, plant, multiple plants or entire organization, see `backend/app/core/data_scope.py:36`); or
2. its parent inquiry or tender is inside the user's scope, or, for an organization follow-up, the organization is in scope.

Because customer organizations are registered as shared master data (`shared=True`), their scope filter is "no restriction", so every follow-up that has `org_id` and a parent of `organization` (or no parent module) is visible to every CRM user who passes the tab check (`backend/app/modules/crm/access.py:90`, `backend/app/modules/crm/access.py:160`, `backend/app/core/data_scope.py:212`). A role that sets no CRM data scope gets `DEFAULT_DATA_SCOPE`, whose code default is `assigned` (own plus assigned) (`backend/app/core/data_scope.py:154`, `backend/app/core/config.py:63`).

Editing is a separate scope. `PATCH`, photo upload and photo removal call the "Edit scope" check: the follow-up must be inside the role's Role › Data access › Edit level for CRM, whose default is creator and assignee ("own plus assigned"). The refusal text is "You can see this CRM follow-up but can't edit it — your Edit scope for this module is '<level>'. Ask an admin to widen the Edit scope of your role in Organization › Role & Permissions (Data access › Edit)." with the verb "add photos to", "remove photos from" or "change the Word MoM of" for the other actions (`backend/app/modules/crm/routes/activities.py:37`, `backend/app/modules/crm/routes/activities.py:248`, `backend/app/modules/crm/routes/activities.py:333`, `backend/app/modules/crm/routes/activities.py:431`, `backend/app/core/data_scope.py:113`, `backend/app/core/data_scope.py:288`, `backend/app/core/data_scope.py:294`).

### Delete rule

- Inquiry or tender follow-up: the feature delete permission, then "created by yourself" unless admin (`backend/app/modules/crm/routes/activities.py:364`, `backend/app/modules/crm/routes/activities.py:365`, `backend/app/modules/crm/access.py:221`). The refusal text is "You can only delete a follow-up you created yourself — this one was created by someone else. Ask its creator or an admin to delete it." (`backend/app/modules/crm/access.py:229`).
- Organization follow-up: Delete on the Customer Organizations tab and the same company-wide own-record rule, with the wording "You can only delete a follow-up you created yourself — this one was created by someone else. Ask its creator or an admin to delete it." (`backend/app/core/permissions.py:139`, `backend/app/core/permissions.py:150`).
- In the tab the Delete button shows only when the role holds the delete permission and the user is admin, or the follow-up has no creator, or the user is the creator (`frontend/src/components/crm/InquiryDetailPanel.tsx:1659`).
- A confirmation "Delete this follow-up?" / "Delete this follow-up entry? This action cannot be undone." precedes the call (`frontend/src/components/crm/InquiryDetailPanel.tsx:1671`, `frontend/src/components/crm/InquiryDetailPanel.tsx:1672`).
- Deleting an inquiry, a tender or a customer organization soft-deletes its follow-ups and its record documents (`crm_documents`) too; for an organization this includes its inquiries and tenders and the rows attached straight to it, except rows whose live parent inquiry or tender belongs elsewhere (`backend/app/modules/crm/services/cascade.py:25`, `backend/app/modules/crm/services/cascade.py:44`, `backend/app/modules/crm/services/cascade.py:76`, `backend/app/modules/crm/routes/inquiries.py:439`, `backend/app/modules/crm/routes/tenders.py:379`, `backend/app/modules/crm/routes/organizations.py:480`).
- Delete is a soft delete: `is_deleted` is set and `deleted_at` stamped, the photos and their SharePoint files are not touched (`backend/app/modules/crm/routes/activities.py:368`, `backend/app/modules/crm/routes/activities.py:369`).

### Screen rules (an approximate mirror of the server)

The Edit and "Change status" buttons show when the role holds `crm:inquiries_tenders.followups:edit` and `activityChangeable` is true, which is "own record by creator, or assigned by display name when the Edit scope is 'assigned'". The server matches `assigned_to_id` first and the name only while the id is empty (`backend/app/modules/crm/access.py:70`, `backend/app/modules/crm/access.py:74`), so the button can differ from what the server allows (`frontend/src/components/crm/InquiryDetailPanel.tsx:1565`, `frontend/src/components/crm/changeRights.ts:56`). "+ Add Follow Up" needs the create permission; "Export Meeting MOM" and "Export MoM" need the print permission (`frontend/src/components/crm/InquiryDetailPanel.tsx:1578`, `frontend/src/components/crm/InquiryDetailPanel.tsx:1579`, `frontend/src/components/crm/InquiryDetailPanel.tsx:1656`).

## 7. Photos, Minutes of Meeting and contacts

### Add / Edit Follow Up form

The form is one popup ("Add Follow Up": "Log a meeting, call or visit with the customer and set when to follow up next."; "Edit Follow Up": "Change this follow-up — remarks, action plan, next date or status.") (`frontend/src/components/crm/ActivityForm.tsx:222`, `frontend/src/components/crm/ActivityForm.tsx:223`).

| Section | Field | Rule | Source |
|---|---|---|---|
| Follow Up Details | Subject | Free text, placeholder "Brief subject of this activity" | `frontend/src/components/crm/ActivityForm.tsx:238` |
| Follow Up Details | Activity Type | Four values, default "Call" | `frontend/src/components/crm/ActivityForm.tsx:243` |
| Follow Up Details | Next Follow-up Date | Date field | `frontend/src/components/crm/ActivityForm.tsx:249` |
| Follow Up Details | Status | Open, Closed, Hold; default Open | `frontend/src/components/crm/ActivityForm.tsx:253` |
| Observation / Remarks | Rich text | Placeholder "What was discussed or observed" | `frontend/src/components/crm/ActivityForm.tsx:261` |
| Action Plan | Rich text | Placeholder "What needs to be done next" | `frontend/src/components/crm/ActivityForm.tsx:266` |
| Contact Person(s) | Multi-select of the organization's contacts, optional | Search in the field, "+ Add New Contact" creates a contact on the organization on the spot (Name and Mobile required) | `frontend/src/components/crm/ActivityForm.tsx:271`, `frontend/src/components/crm/ActivityForm.tsx:347` |
| Photos | "Take Photo" (camera) and "Add Photo" (file picker, images, several) | Optional; staged photos upload after the follow-up is saved | `frontend/src/components/crm/ActivityForm.tsx:357`, `frontend/src/components/crm/ActivityForm.tsx:360` |

The assignee defaults to the signed-in user: the payload sends `assigned_to` as the form value, else the user's name (`frontend/src/components/crm/ActivityForm.tsx:182`). The form has no assignee field of its own. A follow-up that already has an assignee keeps it; one with none (for example the system `Submission` follow-up of a tender, created without an assignee, `backend/app/modules/crm/routes/tenders.py:208`) is assigned to whoever edits it, which also raises `mom_revision` and moves its reminders to that person (`frontend/src/components/crm/ActivityForm.tsx:43`, `frontend/src/components/crm/ActivityForm.tsx:182`, `backend/app/modules/crm/routes/activities.py:227`). Empty values are removed from the payload before sending, so the edit form cannot clear Next Follow-up Date, Subject or the contact list once set; whether the rich-text editor sends an empty string for cleared Remarks or Action Plan was not verified (`frontend/src/components/crm/ActivityForm.tsx:190`, `frontend/src/components/crm/ActivityForm.tsx:192`). A follow-up without an activity date gets today's date when edited (`frontend/src/components/crm/ActivityForm.tsx:41`).

Contact persons: the first selected contact becomes `org_contact_id` and the whole list is sent as `contact_ids` (`frontend/src/components/crm/ActivityForm.tsx:177`, `frontend/src/components/crm/ActivityForm.tsx:187`, `frontend/src/components/crm/ActivityForm.tsx:188`). The contact list loads for the organization of the record (`frontend/src/components/crm/ActivityForm.tsx:123`).

Messages that block the form: "No customer organization is associated with this record." (add contact without an organization), "Please enter a name for the contact.", "Please enter a mobile number for the contact.", "Please enter a name for the new contact, or select an existing one.", "Failed to save contact.", "Failed to save activity." (`frontend/src/components/crm/ActivityForm.tsx:89`, `frontend/src/components/crm/ActivityForm.tsx:93`, `frontend/src/components/crm/ActivityForm.tsx:97`, `frontend/src/components/crm/ActivityForm.tsx:154`, `frontend/src/components/crm/ActivityForm.tsx:117`, `frontend/src/components/crm/ActivityForm.tsx:196`). If a typed new contact has the same name (case-insensitive) as a saved contact, the saved contact is reused instead of creating a duplicate (`frontend/src/components/crm/ActivityForm.tsx:103`, `frontend/src/components/crm/ActivityForm.tsx:104`).

### Photos (attachments)

- Only images are accepted. The server checks each file's content type starts with `image/`; otherwise the whole upload is refused with "'<file name>' is not an image — only photos can be attached to an activity." (HTTP 400) (`backend/app/modules/crm/routes/activities.py:252`, `backend/app/modules/crm/routes/activities.py:254`).
- SharePoint must be configured, else HTTP 503 "SharePoint site is not configured" (`backend/app/modules/crm/routes/activities.py:249`, `backend/app/modules/crm/routes/activities.py:250`).
- The SharePoint folder is built from the uploader's name, the organization name (or "General") and `crm/activity/<activity id>` under the root folder `CRM-media` (`backend/app/modules/crm/routes/activities.py:256`, `backend/app/modules/crm/routes/activities.py:261`).
- Files are uploaded one by one through the portal (`upload_file_to_sharepoint`), not by the direct chunked upload used for the Knowledge Hub. A file that fails is collected; if none succeeded the request fails with HTTP 502 and the first error, otherwise the successful ones are kept and the failed ones are not reported to the caller (`backend/app/modules/crm/routes/activities.py:263`, `backend/app/modules/crm/routes/activities.py:281`, `backend/app/modules/crm/routes/activities.py:282`). The size cap and signature check of the portal upload path are those of `upload_file_to_sharepoint` (2 GB per file, `MAX_FILE_SIZE`, and a byte-signature check for the listed extensions) (`backend/app/utils/sharepoint.py:57`, `backend/app/utils/sharepoint.py:207`, `backend/app/utils/sharepoint.py:217`).
- A photo is shown as a 56-pixel thumbnail and opened through the portal (`GET .../content`), served with a type chosen from the file name, not from the stored type (`frontend/src/components/crm/ActivityForm.tsx:456`, `backend/app/modules/crm/routes/activities.py:313`).
- If the parent follow-up was deleted, opening a photo answers: "Follow-up #<id> was deleted, so its photos can't be opened — restore it from the recycle bin first." (`backend/app/modules/crm/routes/activities.py:305`).
- Removing a photo asks "Delete Photo" / "Delete this photo? This cannot be undone." The row is removed even if deleting the SharePoint file fails (`frontend/src/components/crm/ActivityForm.tsx:382`, `frontend/src/components/crm/ActivityForm.tsx:383`, `backend/app/modules/crm/routes/activities.py:341`, `backend/app/modules/crm/routes/activities.py:345`).
- Because photos are sent after the follow-up is created or updated (a second request), a failed upload leaves the follow-up saved without photos (`frontend/src/components/crm/InquiryDetailPanel.tsx:1598`, `frontend/src/components/crm/InquiryDetailPanel.tsx:1601`).

### Minutes of Meeting (MoM)

There are two ways to produce a MoM.

**Per follow-up Word MoM.** The follow-up view dialog has the section "Minutes of Meeting" with the shared managed-document panel (entity type `crm_activity_mom`, revision `mom_revision`). The panel allows changing the Word document only when the role holds the follow-up Edit permission and the follow-up is inside the Edit scope (`frontend/src/components/crm/ActivityViewDialog.tsx:19`, `frontend/src/components/crm/ActivityViewDialog.tsx:21`, `frontend/src/components/crm/ActivityViewDialog.tsx:46`). The document is built from what is saved on the follow-up (`backend/app/modules/crm/routes/activities.py:374`):

| MoM field | Source on the follow-up | Source |
|---|---|---|
| Customer | organization name | `backend/app/modules/crm/routes/activities.py:384` |
| Subject | `subject` | `backend/app/modules/crm/routes/activities.py:385` |
| Meeting date | creation date of the follow-up, `dd.mm.yyyy` | `backend/app/modules/crm/routes/activities.py:386` |
| PEW member | `assigned_to` name, no designation | `backend/app/modules/crm/routes/activities.py:387` |
| Client members | the picked contacts with designation | `backend/app/modules/crm/routes/activities.py:388` |
| Rows | observation and action plan, responsibility = assignee, target = next follow-up date `dd.mm.yyyy` | `backend/app/modules/crm/routes/activities.py:389`, `backend/app/modules/crm/routes/activities.py:382` |

The row builder splits the observation and the action plan into numbered or bulleted points and pairs them by position; when neither is a list it makes one row with the HTML stripped (`backend/app/modules/crm/reports/mom_docx.py:53`, `backend/app/modules/crm/reports/mom_docx.py:60`, `backend/app/modules/crm/reports/mom_docx.py:70`). The Word file is landscape, with a fixed-width column table (`backend/app/modules/crm/reports/mom_docx.py:233`, `backend/app/modules/crm/reports/mom_docx.py:237`, `backend/app/modules/crm/reports/mom_docx.py:252`).

`POST /crm/activities/{id}/mom-docx` returns the Word file named `MOM_<organization>_<creation date yyyymmdd>.docx`; once a managed Word MoM exists for the follow-up's current `mom_revision`, that stored document (with edits made in Word) is returned instead of a fresh render (`backend/app/modules/crm/routes/activities.py:391`, `backend/app/modules/crm/routes/activities.py:393`, `backend/app/modules/crm/routes/activities.py:412`). A change to a MoM field (section 4, update rules) raises `mom_revision`, so the stored Word document is then out of date and a new one is rendered (`backend/app/modules/crm/models/activity.py:33`, `backend/app/modules/crm/routes/activities.py:229`). The managed document is stored in the SharePoint folder `CRM-MoM/<follow-up universal id or activity-id>` under the configured root, titled "MoM — <subject> (<dd-mm-yyyy>)" (`backend/app/modules/crm/routes/activities.py:435`, `backend/app/modules/crm/routes/activities.py:436`, `backend/app/modules/main/services/managed_documents.py:78`).

If the follow-up cannot be found the managed-document load answers "Follow-up not found — it may have been deleted. Refresh the page." (`backend/app/modules/crm/routes/activities.py:424`).

**Meeting MoM from several follow-ups.** The button "Export Meeting MOM" opens a popup where the user enters a Subject (required: "Enter the meeting subject — it is the title of the MOM document."), the Meeting Date (default today), PEW attendees (chips of all users), Client attendees (chips of the organization's contacts) and the follow-ups to include (all ticked by default) (`frontend/src/components/crm/MomExportDialog.tsx:77`, `frontend/src/components/crm/MomExportDialog.tsx:58`, `frontend/src/components/crm/MomExportDialog.tsx:63`). Messages: "No users found.", "No contacts saved for this customer organization yet.", "No follow-ups logged yet." (`frontend/src/components/crm/MomExportDialog.tsx:138`, `frontend/src/components/crm/MomExportDialog.tsx:147`, `frontend/src/components/crm/MomExportDialog.tsx:154`). The server rejects a client contact that does not belong to the record's organization with "A picked client contact doesn't belong to this inquiry's customer organization (or was deleted) — reopen the MoM dialog and pick the contacts again." (`backend/app/modules/crm/routes/inquiries.py:752`, `backend/app/modules/crm/routes/inquiries.py:753`). Responsibility defaults to the inquiry's BD owner when a row has none. A follow-up carrying `mom_items` expands into one MoM row per item; one without them uses the observation and action plan as above (`backend/app/modules/crm/routes/inquiries.py:755`, `backend/app/modules/crm/routes/inquiries.py:762`, `backend/app/modules/crm/routes/inquiries.py:770`). The output is a Word file or a PDF built directly with reportlab, named `MOM_<organization>_<meeting date yyyymmdd>` (`backend/app/modules/crm/routes/inquiries.py:801`, `backend/app/modules/crm/routes/inquiries.py:816`). The meeting MoM is not stored; it is rendered on each request.

The `MomItem` rows (observation, action plan, responsibility, target date as free text) can be stored through the API and are listed in the inquiry tab when present, but the Add / Edit Follow Up form has no field for them (`backend/app/modules/crm/schemas/activity.py:113`, `backend/app/modules/crm/schemas/activity.py:137`, `frontend/src/components/crm/InquiryDetailPanel.tsx:1627`, `frontend/src/components/crm/ActivityForm.tsx:179`).

## 8. Reminders and notifications

### Daily reminder job

One scheduled job, `activity_followup_reminders`, runs every day at 08:00 India time (the scheduler is created with the time zone `Asia/Kolkata`) (`backend/app/main.py:925`, `backend/app/main.py:953`, `backend/app/main.py:954`, `backend/app/main.py:955`, `backend/app/main.py:956`). It is registered for the job monitor with the label "CRM follow-up reminders", marked idempotent (re-runnable) in `JOB_INFO`, although only the direct follow-up reminders (`_already_sent_today`, `followup_reminders.py:44`) and the direct tender reminders (`tender_deadline_reminders.py:52`) are de-duplicated; the role events `followup_overdue`, `quotation_expiring` and the role part of `tender_submission_due` are not, so a re-run can notify role members again (`backend/app/core/jobs.py:28`). Re-running needs Edit on Organization › System Monitor (`backend/app/core/permission_registry.py:76`). The entry point opens its own database session, rolls back and logs on any exception (`backend/app/tasks/followup_reminders.py:149`, `backend/app/tasks/followup_reminders.py:157`).

The same run also performs the tender deadline reminders and the quotation validity reminder (section 8, "Other reminders in the same run"; the matrix is in [crm-settings-and-access.md](crm-settings-and-access.md)).

**Direct reminder to the follow-up owner.** The job selects follow-ups that are not deleted, have status `Open` and a `next_followup` on or before tomorrow (`backend/app/tasks/followup_reminders.py:59`, `backend/app/tasks/followup_reminders.py:62`). For each it picks the kind by date:

| Condition | Notification type | Title | Message | Source |
|---|---|---|---|---|
| `next_followup` before today | `activity_followup_overdue` | "Follow-up overdue" | "<type or Activity> with <organization> was due for follow-up on <yyyy-mm-dd> — <n> day(s) overdue." | `backend/app/tasks/followup_reminders.py:70`, `backend/app/tasks/followup_reminders.py:92`, `backend/app/tasks/followup_reminders.py:93` |
| `next_followup` is today | `activity_followup_due_today` | "Follow-up due today" | "<type or Activity> with <organization> is due for follow-up today (<yyyy-mm-dd>)." | `backend/app/tasks/followup_reminders.py:72`, `backend/app/tasks/followup_reminders.py:104`, `backend/app/tasks/followup_reminders.py:105` |
| `next_followup` is tomorrow | `activity_followup_due_tomorrow` | "Follow-up due tomorrow" | "<type or Activity> with <organization> is due for follow-up tomorrow (<yyyy-mm-dd>)." | `backend/app/tasks/followup_reminders.py:74`, `backend/app/tasks/followup_reminders.py:104`, `backend/app/tasks/followup_reminders.py:105` |

- "with <organization>" is added only when the follow-up has an organization (`backend/app/tasks/followup_reminders.py:85`).
- Recipient (the follow-up owner): the active user with `assigned_to_id`; if that user is inactive or missing, the creator; with no id, the active user whose name equals `assigned_to` (case-insensitive); otherwise the creator. A follow-up with no resolvable person is skipped (`backend/app/tasks/followup_reminders.py:30`, `backend/app/tasks/followup_reminders.py:41`, `backend/app/tasks/followup_reminders.py:66`, `backend/app/tasks/followup_reminders.py:67`).
- De-duplication: a reminder of the same type for the same user and follow-up already sent today is not sent again (`backend/app/tasks/followup_reminders.py:44`, `backend/app/tasks/followup_reminders.py:76`).
- An overdue follow-up is therefore reminded every day until it is closed, put on hold or re-dated; a due-today or due-tomorrow follow-up once.
- Channels: the three types are registered as direct notifications with recipient "The follow-up owner (the person it is assigned to, else its creator)" and default channels bell and Teams; a role's Notifications tab and a person's override can change the channels (`backend/app/core/events/direct_scheduled.py:18`, `backend/app/core/events/direct_scheduled.py:22`, `backend/app/core/events/direct_scheduled.py:28`, `backend/app/core/events/direct_scheduled.py:34`). The job also passes `teams=True`, which only matters for a type that is not registered (`backend/app/tasks/followup_reminders.py:97`, `backend/app/utils/notifications.py:147`). No e-mail is sent by default.
- Recipients with notifications switched off in their profile receive nothing (`backend/app/utils/notifications.py:153`).

**Role reminder for overdue follow-ups on inquiries and tenders.** In the same run, a role event `crm.followup_overdue` ("Follow-up overdue") is sent for open follow-ups of an inquiry or tender whose date was yesterday. The direct owner is skipped (they already get the daily direct message). Members who receive it hold a role (or personal subscription) for the event, are an admin or hold `crm:inquiries_tenders.followups:view`, and can open the follow-up under the data scope (`backend/app/tasks/followup_reminders.py:125`, `backend/app/tasks/followup_reminders.py:126`, `backend/app/tasks/followup_reminders.py:128`, `backend/app/tasks/followup_reminders.py:131`, `backend/app/tasks/followup_reminders.py:137`, `backend/app/core/events/crm.py:80`, `backend/app/modules/crm/access.py:297`). Title "Follow-up overdue — <universal id or type or 'follow-up'>"; message "<type or Follow-up> on <universal id or module> (assigned to <name or 'nobody'>) was due on <dd-mm-yyyy> and is still open." (`backend/app/tasks/followup_reminders.py:133`, `backend/app/tasks/followup_reminders.py:134`). The job passes no channel: channels come from each role's subscription or a person's personal override; the registered default is bell (`backend/app/tasks/followup_reminders.py:131`, `backend/app/core/notification_events.py:227`, `backend/app/core/notification_events.py:247`, `backend/app/core/events/crm.py:83`). No e-mail goes out because the job passes no `background_tasks` (`backend/app/core/notification_events.py:280`). Admins are included without holding `followups:view` (`backend/app/core/notification_events.py:259`). It fires once, on the day after the date.

### Other reminders in the same run

| Reminder | Recipients | Trigger | Source |
|---|---|---|---|
| Tender last date | Creator and BD owner (direct, bell, Teams and e-mail), plus roles subscribed to `crm.tender_submission_due` | A live tender whose last date (closing date-time, else submission date) is 7, 3 or 1 day(s) away | `backend/app/tasks/tender_deadline_reminders.py:23`, `backend/app/tasks/tender_deadline_reminders.py:28`, `backend/app/tasks/followup_reminders.py:142` |
| Quotation validity | Roles subscribed to `crm.quotation_expiring` | Approved or sent quotation whose validity ends in 3 days | `backend/app/modules/crm/services/quotation_status.py:463`, `backend/app/modules/crm/services/quotation_status.py:466`, `backend/app/tasks/followup_reminders.py:146` |

Details of these two are in [tenders.md](tenders.md) and [quotations.md](quotations.md); the registered events are listed in [crm-settings-and-access.md](crm-settings-and-access.md).

### Notifications that follow-ups do not send

- Logging, editing, changing the status of or deleting a follow-up sends no notification to anyone. The routes call no notification function (`backend/app/modules/crm/routes/activities.py:185`, `backend/app/modules/crm/routes/activities.py:233`).
- `services/notify.py` holds `broadcast_except`, a bell broadcast to every CRM user except the actor and except people a role event already told. It is used by the inquiry and tender create routes, with notification types `inquiry_created` and `tender_created`. The notification layer suppresses any type ending in `_created`, `_updated` or `_deleted`, so that broadcast sends nothing today (`backend/app/modules/crm/services/notify.py:12`, `backend/app/modules/crm/services/notify.py:17`, `backend/app/utils/notifications.py:88`, `backend/app/utils/notifications.py:92`, `backend/app/modules/crm/routes/inquiries.py:269`, `backend/app/modules/crm/routes/tenders.py:225`).

## 9. Not built, switched off and code observations

Not built:

- No Follow-ups tab on a customer organization, although the API supports organization follow-ups (`frontend/src/components/crm/OrganizationDetailPanel.tsx:29`).
- No form field to fill `mom_items`, no form field to choose another assignee, no calendar view, no recurrence, no e-mail reminder by default (`frontend/src/components/crm/ActivityForm.tsx:179`).
- No audit entry for follow-up create, edit or delete: `activities.py` calls no audit helper, and a search of `backend/app/core` for the Activity model found no audit registration (read from code, not executed). The Timeline tab lists them as events by their own dates (`frontend/src/components/crm/InquiryDetailPanel.tsx:1853`).

Code observations:

1. The inquiry and tender create routes write follow-ups of type `Follow-up` and `Submission`, but the form only offers four other types; an edit then shows "Call" (`backend/app/modules/crm/routes/inquiries.py:254`, `backend/app/modules/crm/routes/tenders.py:209`, `frontend/src/components/crm/constants.ts:31`, `frontend/src/components/crm/ActivityForm.tsx:37`).
2. The module docstring of the reminder job says "a Done/Cancelled one doesn't need a nudge", but the status values in use are `Closed` and `Hold` (`backend/app/tasks/followup_reminders.py:7`, `frontend/src/components/crm/constants.ts:33`).
3. The create schema takes any text for `status`, `activity_type` and `related_module`; nothing validates them against the values the screens use. A status other than `Open` is never counted and never reminded (`backend/app/modules/crm/schemas/activity.py:123`, `backend/app/modules/crm/schemas/activity.py:128`, `backend/app/modules/crm/schemas/activity.py:134`).
4. A follow-up with no `related_module`, `related_id` and `org_id` passes the parent scope check because the parent record is empty, and is then visible only to its creator and assignee under the scope filter (`backend/app/modules/crm/access.py:107`, `backend/app/modules/crm/access.py:115`, `backend/app/modules/crm/access.py:149`).
5. `GET /crm/activities` has no upper bound on `limit`; the follow-ups page asks for 10,000 (`backend/app/modules/crm/routes/activities.py:128`, `frontend/src/app/dashboard/crm/followups/page.tsx:56`).
6. In the inquiry and tender tabs the row's delete button follows the creator-only rule on the client, and the server enforces the same rule for inquiry and tender follow-ups (`frontend/src/components/crm/InquiryDetailPanel.tsx:1659`, `backend/app/modules/crm/routes/activities.py:365`).
7. The meeting MoM uses the date the user types as "Meeting Date"; the per-follow-up Word MoM uses the follow-up's creation date, not `activity_date` (`frontend/src/components/crm/MomExportDialog.tsx:58`, `backend/app/modules/crm/routes/activities.py:386`).
8. A photo batch can partly succeed without telling the caller which files failed (`backend/app/modules/crm/routes/activities.py:278`, `backend/app/modules/crm/routes/activities.py:281`).
10. Read from the code, not executed: `GET /crm/activities?org_id=<id>` applies no follow-up scope filter (`apply_activity_scope` runs only when neither `related_id` nor `org_id` is given) and the organization check passes for every CRM user because organizations are shared; the result then also contains the inquiry and tender follow-ups of that organization, outside the caller's own data scope, for any caller holding the Follow-ups View permission (the feature check at line 138 removes them only when that permission is missing). No screen sends `org_id` (`backend/app/modules/crm/routes/activities.py:138`, `backend/app/modules/crm/routes/activities.py:145`, `backend/app/modules/crm/routes/activities.py:147`, `backend/app/modules/crm/routes/activities.py:150`, `backend/app/modules/crm/routes/activities.py:166`, `backend/app/core/data_scope.py:212`).
9. Organization follow-ups (parent `organization` or none, with an `org_id`) are visible to every CRM user passing the tab check, whatever their data scope, because organizations are shared master data (`backend/app/modules/crm/access.py:160`, `backend/app/modules/crm/access.py:165`).

## Open questions

- Delete of a follow-up says its photos can be opened after "restore it from the recycle bin first" (`backend/app/modules/crm/routes/activities.py:305`). The recycle-bin permission in the registry belongs to the Service module, and a search of `backend/app` for "recycle" found only Service routes, the permission registry and message texts in CRM routes; no code that restores a CRM follow-up was found. Which screen, if any, restores a deleted follow-up?
- Is the 08:00 job and the tender and quotation reminders running in production, and which roles subscribe to `crm.followup_overdue`? The code only declares the defaults.
- Should organization follow-ups get a screen again, given that organizations have no Follow-ups tab and the cross-record list shows them without a link?
