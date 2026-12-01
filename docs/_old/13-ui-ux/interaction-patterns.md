---
doc_id: ERP-UX-002
title: Interaction patterns
category: UX
status: Draft
version: 1.0
owner: Vineet Sharma (Project Lead)
audience: Frontend developers, designers, reviewers
last_verified: 2026-11-25
review_cycle: Monthly
---

# Interaction patterns

## 1. Purpose
The standard answer to "how does this kind of thing work in the portal". Use these patterns; do not invent new ones. Component details are in [design-system.md](design-system.md).

## 2. Pattern chooser
| Need | Pattern | Component |
|---|---|---|
| Create or edit a small or medium record; every action dialog (approve, reject, issue, return, upload) | Popup form sheet | `FormSheet` |
| Document with line items (PR, PO, GRN, invoice, BOM, stock move) | Full page with the same look | `FormPage` |
| Reason for an action | Reason popup | `ReasonSheet` |
| Yes or no | Confirm dialog | `ConfirmDialog` |
| Text answer plus yes or no | Prompt dialog | `PromptDialog` |
| Task board or work list | Table with status chips and search; row click opens a split view | Project Management and R&D task boards are the references |
| Read-only record | One detail card | `DetailCard` |
| Filter row | Toolbar with one Filter button | `Toolbar`, `FilterMenu` |
| Two or three fixed choices flipped often | Segmented toggle, not a dropdown | `segmentBtnStyle` |
| Module settings | Gear icon next to the bell | `NavSettingsGear`, `ModuleSettingsPage` |

## 3. Forms as popup sheets
By owner decision (memory "Form design standard"), every create or edit form uses the popup standard first built for Project Management "Create Task". The sheet has an icon header with title and subtitle, sections with an icon and heading, a main column and a grey side column (checklist or attachments), and a footer with Cancel and the primary action. Facts from `FormSheet.tsx`:
- Rendered into `body` by a portal; the backdrop never scrolls, the body does.
- Pressing Enter in a field calls `onSubmit` when it is given (the body becomes a form with `noValidate`).
- Escape closes the sheet, except while it is saving (`busy`).
- Focus moves into the sheet, stays inside while Tab is used, and returns to the opener on close.
- Role `dialog`, `aria-modal`, labelled by its title.
Never place a form as an inline box in a page.

## 4. Shared Select
- Use `Select` for a drop-in dropdown and `SearchableSelect` when options come from a server or need search, add or edit rows. A native `<select>` is not allowed; the UI audit fails it.
- Options are sorted by code or id ascending and labelled `CODE - Name` where a code exists.
- The list flips up near the bottom of the screen and stays inside the window.
- An empty list says how to fill it.

## 5. Add buttons are icons in the field row
"Add another phone, email or contact" is a square icon button inside the field row (`MoreValuesButtons`: `ValueRow`, `AddMoreButton`, `RemoveValueButton`). It is never a text link under the field (owner decision, memory "No links under fields"). The button stays in place so the input width does not jump. It stays disabled, with a tooltip "Fill in ... first", until the row above has its required value. There is a cap on extra values.

## 6. Filters behind one funnel button
Page filters sit behind one Filter button (`FilterMenu`) with a badge that counts active filters. Never a row of dropdowns (owner decision 2026-11-06). The panel offers Clear. Search sits next to it. Column-header filters may share the same state.

## 7. Clickable counts
Every count chip or card filters its list on click; a second click clears it (owner decision 2026-10-31). `StatChip` with `onClick` is a button with `aria-pressed` and a title such as "Show <label>" or "Showing <label> - click to show all".

## 8. Back button
Every Back is a secondary pill labelled "← Back", top-right in the header row. It goes to a fixed list route; it does not use browser history (owner decision, memory "Back button style"). `FormPage` renders it from `onBack`.

## 9. Module navigation above the page header
The module tab row (`CrmNav`, `StoreNav`, and so on) renders above the page header block. The tab row is one line. When more tabs exist than fit, small "‹" and "›" buttons appear at its ends ("Show earlier tabs", "Show more tabs") and the row scrolls (`components/shared/navScroll.ts`, commit "Tab rows show ‹ › while more tabs are hidden"). Active tab: orange label and underline. The row ends with the settings gear, Take a Tour and the bell.

## 10. Settings gear
Settings is a gear icon next to the bell, never a tab (owner decision, memory "Settings = gear icon"). Users without settings access see no gear. The gear carries a label such as "CRM settings", "Purchase settings", "Store settings", "Quality settings", "Service settings". Settings pages follow `ModuleSettingsPage` and explain each switch in one plain sentence.

## 11. Drafts and double-save protection
- `useFormDraft` (`lib/formDraft.ts`) keeps unsaved form data in the browser. When the person returns, `DraftBanner` shows: "Your unsaved data from <time> was filled back in - check it and save." with a Discard button. Attached files cannot be kept; the banner then says to attach them again.
- Every save (POST, PUT, PATCH) carries an `Idempotency-Key`. If the reply was lost and the person presses Save again, the server replays the first reply instead of saving twice (`backend/app/middleware/idempotency.py`: kept 24 hours, per user; a failed save frees the key).
- Buttons show a busy state while saving and the sheet cannot be closed meanwhile.

## 12. Confirm and prompt dialogs
Use `ConfirmDialog` for deleting, signing out, approving and similar; name the object ("Sign out this session?"). `danger` focuses the Cancel button first. Use `PromptDialog` or `ReasonSheet` when a reason is needed (for example moving a CRM stage back). Browser dialogs are forbidden (owner decision, memory "No browser dialogs").

## 13. Popup close rules
- A popup closes only through its Cancel button, its X button or Escape. Clicking the dark area outside does not close it (owner decision 2026-11-12). Verified in `FormSheet`, `ConfirmDialog` and `ImportDialog` (no backdrop click handler).
- Menus, dropdown lists and the Filter panel may close on an outside click.
- Only the top-most dialog reacts to Escape (`useEscapeKey`).
- Opening a dialog from inside a sheet is allowed; closing it returns focus into the sheet.

## 14. Other fixed rules
- Record links use signed references (`recordPath`, `useRecordId`); an edited link shows "Invalid link" (`InvalidRecordLink`).
- Generated documents are managed Word documents; see the Word button names in [content-and-messaging-style.md](content-and-messaging-style.md).
- Show an action only to people who may do it (`useCan`); never show a button that will answer 403.
- Lists sort by code ascending by default.

## Open points
- `verify:` `ReasonSheet` and `PromptDialog` backdrop behaviour was read only for `ConfirmDialog`, `FormSheet` and `ImportDialog`.
- `verify:` The owner rule says tab rows wrap, not scroll (skill `erp-ui-ux-design`, audit rule `scrolling-tabs`). Current code scrolls with arrow buttons. The arrows were added after the rule; confirm which rule stands.
- `verify:` The "Back uses a fixed route" rule is stated in memory; code for every page was not checked.

## Related documents
- [design-system.md](design-system.md), [forms-and-validation-standard.md](forms-and-validation-standard.md), [navigation-and-information-architecture.md](navigation-and-information-architecture.md)
- [../11-decisions/0005-role-ui-visibility-rules.md](../11-decisions/0005-role-ui-visibility-rules.md)
