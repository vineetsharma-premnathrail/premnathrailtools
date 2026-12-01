---
doc_id: ERP-UX-003
title: Forms and validation standard
category: UX
status: Draft
version: 1.0
owner: Vineet Sharma (Project Lead)
audience: Frontend developers, backend developers, reviewers
last_verified: 2026-11-25
review_cycle: Monthly
---

# Forms and validation standard

## 1. Purpose
Rules for every field, form and save in the portal. The layout of the popup is in [interaction-patterns.md](interaction-patterns.md); the wording of messages is in [content-and-messaging-style.md](content-and-messaging-style.md).

## 2. Field rules
| # | Rule | How it is done |
|---|---|---|
| F1 | Same height and style in a row | Shared `inputStyle` or `sheetInput`; 34 px |
| F2 | Every field has a visible label; the placeholder is only a hint | `SheetField` binds label to control (`htmlFor` and `id`) |
| F3 | Required fields show `*` and are marked required for screen readers | `Req` component (red star, hidden from readers, plus "(required)" for readers); `SheetField required` sets `aria-required` |
| F4 | Optional fields may say "(optional)" | `Optional` component |
| F5 | A field that matters only for one choice is hidden or disabled with a reason | Page logic |
| F6 | Nothing clipped; no label wrapping onto two lines | Size each field to its content; growers get a `maxWidth` |
| F7 | Read-only values line up with inputs and show "—" when empty | `InfoRow`, `DetailRow` |
| F8 | "+ Add" stays disabled until the row above is filled | `AddMoreButton` with `primary` value |
| F9 | Dates are typed or picked, shown `DD-MM-YYYY`, stored `yyyy-mm-dd` | `DateField`; a partial or impossible date (for example 31-02-2026) is not accepted |
| F10 | Dropdown options sorted by code ascending, labelled `CODE - Name` | `Select`, `SearchableSelect` |
| F11 | Section icons mean something: location for addresses, id card for registration and tax numbers, contact for phone and email, rupee only for money, truck only for dispatch | `SheetIcon` names |
| F12 | Fields that repeat data already known elsewhere are not asked again | Show it read-only |

Before calling a form done, run the 8-point check in the skill `premnathrail-ui-behavior` ("Input / dropdown / section design rules") and look at the form at about 1366 px.

## 3. Validation
1. **Prevent first.** Gate dependent fields; disable "+ Add" until the row above is filled; show server rules before submit where possible.
2. **Check in the page, then trust the server.** The page checks required values and obvious formats. The server is the authority and returns the reason.
3. **Show real reasons.** A message states what is wrong, the limit or rule, and what to change. See ERP-UX-005.
4. **Field-level errors** appear under the field: `SheetField error="..."` renders the text in red with `role="alert"` and links it to the input (`aria-invalid`, `aria-describedby`).
5. **Form-level errors** appear at the top of the sheet in `SheetError`: one line, or a list when several (`role="alert"`).
6. `extractErrorMessages(err, fallback)` in `lib/validation.ts` turns a server reply into a list of messages. Pages pass a specific fallback sentence. Never pass a vague one.
7. Required `*` and error text are never the only signal; text always says what to do.

## 4. Saving
- The primary button shows a busy label while saving ("Saving…", "Sending…", "Please wait…") and is disabled.
- Enter in a field submits when the sheet has `onSubmit`.
- Every POST, PUT and PATCH carries an `Idempotency-Key`; a retry after a lost reply does not create a duplicate.
- Where several people can edit the same record, saves may use optimistic locking (`X-Lock-Version`). `verify:` which pages use it.
- After success the sheet closes, the row refreshes and the new status shows. Avoid blocking "success" dialogs; a short notice is enough.
- Unsaved data is kept by `useFormDraft` and restored with `DraftBanner`.

## 5. Uploads
- File inputs are staged in the page as a list of files and sent after the main record is saved. `verify:` the rule that an upload failure must not undo the saved record (stated in the skill `premnathrail-ui-behavior`; not re-checked in every page).
- There is no single `accept` value for the app. Look at the sibling upload in the same module. The import dialog accepts `.csv` and `.xlsx` only.
- Show file name and size (MB with one decimal, see `FileUploadField`).
- Drag and drop always has a "choose files" path.
- Generated documents are Word first; see ERP-UX-005.

## 6. Imports
`ImportDialog`: Download template, choose a file, Import. The result shows the summary lines in green and "Skipped: N" with a table "Where" and "Why it was skipped". Duplicate rules differ per import and are described in the module documents. Failure text: "Import failed — check the file against the template and try again." (the server reason is added when it gives one).

## 7. Acceptance checklist
- [ ] Labels bound, required marked, hints under the thing they explain.
- [ ] Errors say reason and fix; field errors under the field.
- [ ] Busy state, no double save, draft restored.
- [ ] Keyboard: Tab order follows the screen; Enter submits; Escape closes.
- [ ] 390 px width: fields stack, nothing clipped.

## Open points
- `verify:` Not every older form uses `SheetField`; the label binding is therefore partial (see [accessibility.md](accessibility.md)).
- `verify:` The default fallback inside `extractErrorMessages` is "Something went wrong. Please try again." This breaks the "real error message" rule when a page passes no fallback. Needs a code decision.
- `verify:` Which forms use optimistic locking.

## Related documents
- [interaction-patterns.md](interaction-patterns.md), [content-and-messaging-style.md](content-and-messaging-style.md), [accessibility.md](accessibility.md)
- `15-api` (error shape and idempotency; to be linked when that folder exists)
- [../12-reference/api/README.md](../12-reference/api/README.md)
