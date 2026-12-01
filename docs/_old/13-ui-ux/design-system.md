---
doc_id: ERP-UX-001
title: Design system
category: UX
status: Draft
version: 1.0
owner: Vineet Sharma (Project Lead)
audience: Frontend developers, designers, reviewers
last_verified: 2026-11-25
review_cycle: Monthly
---

# Design system

## 1. Purpose and scope
One look and one size scale for the whole portal. This document lists the tokens, the shared building blocks and where they live. All paths are under `frontend/src/`. The R&D engineering calculators (braking, Qmax, tractive effort, load distribution, spline, vehicle performance, hydraulic, history) are frozen by owner decision and are outside this system.

## 2. Page layout
The dashboard shell is `app/dashboard/layout.tsx`. It draws a soft gradient background with colour blobs, a floating glass sidebar on the left and a scrolling `<main>` area on the right. The whole page does not scroll; long tables scroll inside themselves.

```mermaid
flowchart TB
  A[Module tab row - above everything] --> B[Header row: title and subtitle on the left, actions and Back on the right]
  B --> C[Toolbar: search, Filter button, count chips, import or export]
  C --> D[Content: table in a scroll box, detail card, or sections]
  D -.-> E[Popups drawn on top, outside the page]
```
*Figure 1. Order of blocks on a module page.*

| Order | Block | Rule |
|---|---|---|
| 1 | Module tab row | Renders above the page header, never below it (owner decision 2026-09-02). Ends with settings gear (if allowed), Take a Tour, notification bell |
| 2 | Header row | Title and one-line subtitle left; primary action, secondary actions and the "← Back" pill right |
| 3 | Toolbar | `Toolbar` from `components/shared/ui.tsx`; wraps on narrow screens |
| 4 | Content | `TableScroll` around every table, or `DetailCard`, or sections |
| 5 | Popups | Rendered into `body` with a portal |

Sidebar facts (from `components/Sidebar.tsx`): 216 px wide, 72 px when collapsed; the collapsed state is remembered in the browser (`sidebar-collapsed`). Modules still being rolled out sit under a folded "UPCOMING" heading. The profile row opens a menu with Lock now, Change app password, Get the Android app and Sign out.

## 3. Spacing and control scale
Source: `lib/theme.ts`, constant `CONTROL`.

| Token | Value | Use |
|---|---|---|
| `CONTROL.height` | 34 px | Every input, dropdown trigger, date field and button |
| `CONTROL.heightSm` | 28 px | Table row actions, chips, toolbars |
| `CONTROL.padY` / `padX` | 8 px / 12 px | Padding that produces the height with a 16 px line and 1 px border |
| `CONTROL.radius` | 10 px | Corner radius of controls |
| `CONTROL.fontSize` | 13 px (12 px small) | Control text |
| `Z.sheet` | 150 | Popup forms |
| `Z.tour` | 2000 | Guided tour |
| `Z.popover` | 3000 | Dropdown lists, date picker, menus (always above sheets and tour) |
| `Z.lock` | 100000 | App password lock cover |

Rules:
- Nobody sets their own height, padding or radius on a button or input. Module style files spread the shared styles and change only colours (owner decision 2026-10-24: 34 px, down from 38 px).
- Some code comments still say "38px". Trust `CONTROL`, not the comments.
- A field row never mixes a tall and a short control.

## 4. Colour and status badges
Tokens are in `lib/theme.ts`.

| Token | Main value | Used for |
|---|---|---|
| `BRAND.primary` | `#FF7A45` | Primary buttons, active tab underline, focus accents |
| `TEXT.heading` / `body` / `secondary` / `muted` | `#0F172A` / `#1E293B` / `#334155` / `#64748B` | Text levels |
| `SUCCESS`, `DANGER`, `WARNING`, `INFO`, `PURPLE` | `#16A34A`, `#DC2626`, `#F59E0B`, `#2563EB`, `#7C3AED` | Status and feedback; each has `light`, `border` and a darker `text` value |
| `GLASS.*` | white at 8 to 45 percent | Glass cards with blur |
| `SHEET.*` (in `FormSheet.tsx`) | slate palette, blue `#2563EB` | Inside popup forms |

Status badges use `Pill` (or `pillStyle(hex)`) from `components/shared/ui.tsx`: tinted background, text in the colour, one line. A hand-made rounded span is not allowed; the audit fails it (`custom-pill`). A badge always carries a word, never colour alone. Examples in code: My Approvals shows Waiting, Approved, Rejected, Returned, Cancelled; Approval Workflows shows Standard, Custom and Off.

## 5. Typography
- Font: the login page sets Inter with a system sans-serif fallback. `verify:` the global font setting for the dashboard (not found in `globals.css` or `app/layout.tsx` by search; it may come from a Next.js font import).
- Page title 22 px bold on most pages (24 to 26 px on Users and settings pages); section heading 14 to 15 px bold; body and control text 13 px; hints 12 px; tab labels 12.5 px uppercase with letter spacing.
- Titles use Title Case; hints and messages use sentences.

## 6. Tables and scroll areas
- Wrap every `<table>` in `TableScroll` (or use `tableWrapStyle`). The page itself never scrolls sideways.
- Use `thStyle`, `tdStyle`, `numThStyle`, `numTdStyle`: sticky header, no wrapping, numbers right-aligned.
- Lists with a code or number load sorted ascending (A to Z, 0 to max) in the backend query and in the page; a click on a column header may override (owner decision, memory "Tables sort by code/id asc").
- `RowCount` renders the number of records for screen readers only (owner does not want a visible "N found" badge).
- Loading and empty states are one full-width row inside the table body, not a replacement of the table.
- A row may open the record on click. A real "View" link or button stays in the row for keyboard users.

## 7. Popups and dialogs
| Kind | Component | Notes |
|---|---|---|
| Create or edit form | `FormSheet` (`components/shared/FormSheet.tsx`) | Two-column popup, up to 960 px wide; header with icon, title, subtitle, close; body scrolls, footer buttons stay visible |
| Document with line rows | `FormPage` (same file) | Same look, laid out in the page; has the "← Back" pill |
| Reason for an action | `ReasonSheet` (`components/shared/ReasonSheet.tsx`) | Reject, send back, cancel and similar |
| Yes or no | `ConfirmDialog` (`components/erp/ConfirmDialog.tsx`) | `danger` makes it an alert dialog with focus on Cancel |
| Text plus yes or no | `PromptDialog` (`components/erp/PromptDialog.tsx`) | |
| Message | `MessageDialog` (`components/erp/MessageDialog.tsx`) | `error` or `success` variant |
| Error with recovery | `ErrorRecoveryDialog` (`components/erp/ErrorRecoveryDialog.tsx`) | |
| Import | `ImportDialog` (`components/shared/ImportDialog.tsx`) | Download template, pick file, Import |

Every popup goes through `createPortal` to `document.body`, because glass cards use `backdrop-filter` and clip fixed overlays. Browser dialogs (`window.confirm`, `alert`, `prompt`) are never used. Close rules are in ERP-UX-002.

## 8. Shared components
| Component | File | Purpose |
|---|---|---|
| `Select` | `components/shared/Select.tsx` | Drop-in for a native select (same option children); no native `<select>` anywhere |
| `SearchableSelect` | `components/erp/SearchableSelect.tsx` | Searchable single-value list; arrow keys, Enter, Escape; combobox roles |
| `DateField` | `components/erp/DateField.tsx` | Typed or calendar date; value is `yyyy-mm-dd`, shown as `DD-MM-YYYY` |
| `FilterMenu` | `components/shared/FilterMenu.tsx` | The one Filter button with a badge of active filters |
| `AnchoredPopover` | `components/shared/AnchoredPopover.tsx` | Every menu, suggestion list and picker, anchored and portaled |
| `MoreValuesButtons` | `components/shared/MoreValuesButtons.tsx` | "Add another phone or email" as an icon button in the field row |
| `NavSettingsGear` | `components/shared/NavSettingsGear.tsx` | Settings gear next to the bell |
| `ModuleSettingsPage` | `components/shared/ModuleSettingsPage.tsx` | Standard module settings page |
| `ApprovalPanel`, `ApprovalStages` | `components/shared/` | Approval state and Approve or Reject controls on a record |
| `ApprovalBanner` | `components/erp/ApprovalBanner.tsx` | Approval status strip |
| `ManagedDocumentPanel` | `components/shared/ManagedDocumentPanel.tsx` | Word document of record: Create in Word, Edit in Word, Download .docx, history |
| `FileUploadField`, `AttachmentPreview`, `FileViewDownload` | `components/shared/` | Upload and view files |
| `DraftBanner` | `components/shared/DraftBanner.tsx` | "Unsaved data restored" strip |
| `AppLock` | `components/shared/AppLock.tsx` | App password lock cover |
| `NotificationBell` | `components/erp/NotificationBell.tsx` | Bell with unread count and list |
| `InvalidRecordLink` | `components/erp/InvalidRecordLink.tsx` | "Invalid link" page for an edited record link |
| `TourButton` | `components/tour/TourButton.tsx` | "Take a Tour" button |
| `UpdatesButton`, `FeedbackButton` | `components/` | What's New and Send Feedback |
| Button styles | `components/shared/ui.tsx` | `primaryBtnStyle`, `secondaryBtnStyle`, `dangerBtnStyle`, `small*`, `iconBtnStyle`, `chipBtnStyle`, `segmentBtnStyle` |
| Record views | `components/shared/ui.tsx` | `DetailCard`, `DetailSummary`, `DetailGroup`, `DetailRow` |
| Count chip | `components/shared/ui.tsx` | `StatChip` (filter toggle with `aria-pressed`) |

Read-only record pages use one `DetailCard`: record name, one plain sentence, key facts on one line, then grouped label and value rows. Each fact appears once. A grid of separate label tiles is not used.

## 9. Checklist before a screen is done
1. Pattern taken from ERP-UX-002; page order as in section 2.
2. Only shared styles and components; no custom button, pill or native select.
3. Fields justified; read-only duplicates removed; required marked.
4. Loading, empty, error (real reason and fix), no-permission and success states handled.
5. Seen at about 1366 px and 390 px width.
6. `npm run test:ui` reports 0 errors.
7. Tour config updated if the screen has one; CRM tours before every push.

## Open points
- `verify:` The `ErrorRecoveryDialog` focus handling and roles were not read in detail (it does not import the focus-trap hook).
- `verify:` Page title sizes differ slightly (22 px on most pages, 24 or 26 px on Users and settings pages). No single rule is enforced in code.
- `verify:` Typography is described from page code; there is no central typography token file.

## Related documents
- [interaction-patterns.md](interaction-patterns.md), [forms-and-validation-standard.md](forms-and-validation-standard.md), [accessibility.md](accessibility.md)
- [../12-reference/code/frontend.md](../12-reference/code/frontend.md)
