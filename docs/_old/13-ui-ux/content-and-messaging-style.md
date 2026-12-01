---
doc_id: ERP-UX-005
title: Content and messaging style
category: UX
status: Draft
version: 1.0
owner: Vineet Sharma (Project Lead)
audience: Developers, designers, documentation writers
last_verified: 2026-11-25
review_cycle: Monthly
---

# Content and messaging style

## 1. Purpose
How the portal talks to people: labels, hints, errors, empty states, confirmations and generated documents. The app UI is English only (no Hindi text in `frontend/src`); chat with the owner may be Hinglish, but screen text, tours, errors and emails stay English. Ask the owner before adding Hindi to the UI.

## 2. Tone
- Plain business English, short sentences, active voice.
- Say what the screen is for in one sentence, then stop.
- Talk to the person: "Your unsaved data was filled back in".
- No developer words: say "error reference", not "stack trace"; "saved", not "committed".

## 3. Wording rules
| Item | Rule | Example from the app |
|---|---|---|
| Button | Verb plus object; "+ " prefix for add | "+ New Role", "+ New delegation", "Save policy" |
| Title | Title Case | "Security & Sessions" |
| Hint or message | Sentence case | "Off = Microsoft sign-in alone opens the portal." |
| Required field | `*` | See ERP-UX-003 |
| Confirmation | Names the object | "Sign out this session?" |
| Dates | `DD-MM-YYYY` on screen | |
| Money | Currency shown | "₹" with Indian digit grouping |
| People | Names as in Company Info; "Partners", never "MD" | |
| Records | Document numbers as issued; links are signed references | |

## 4. Forbidden vocabulary
By owner decision (memory "No SAP words in the app"; repository rule 16 in `CLAUDE.md`) the following never appear in text a user can see: the product name of any other ERP vendor, that product's transaction codes, and its jargon (for example "info record"). This covers page subtitles, hints, tours, errors, settings help, emails and manuals. Developer documents and code comments may name them when comparing standards.

| Say this | Not this |
|---|---|
| Item Rates (tab in Procurement) | the vendor jargon for vendor-item pricing |
| PO, purchase order | transaction codes |
| Approved vendors | "source list" |
| Price history | vendor jargon |
| Partners | MD |
| GRN & Quality check | vendor jargon for goods receipt |

`verify:` The full forbidden list is kept in the skill `technical-documentation` section 4. The internal route for Item Rates is still named `info-records`; only the visible label matters.

## 5. Error messages
Rule (memory "Real error messages", repository rule 15): every error says **what happened, why (the limit or rule), and what to do**, with numbers. Never "Something went wrong" or a bare "Validation error".

Real examples in the app:
| Where | Message |
|---|---|
| Sign-in | "Your Microsoft account's email domain is not authorized for this portal." |
| Sign-in | "Your account has been deactivated. Contact an administrator." |
| Sign-in | "Your employment was closed in HR & Administration, so portal sign-in is disabled. If you have rejoined, ask HR to complete a joining event for you in HR > Lifecycle." |
| App password | "The app password must be at least 6 characters." (the number comes from the setting) |
| App password | "The two passwords don't match — type the same password twice." |
| App password | "Too many wrong tries — locked until 14:30. Use "Forgot app password" to get a temporary password by email." |
| User sync | "The Microsoft (Entra ID) sync failed — check the app has directory-read permission in Entra and try again." |
| Import | "Import failed — check the file against the template and try again." |
| Users list | "Could not load users — check your connection and reload; if it persists your account may lack access to this module." |
| Templates for new messages | "<Thing> is too long - it can hold up to 300 characters, you entered 375. Please shorten it by 75." |

Mobile app: never show exception names, codes or raw JSON; all text goes through `ApiClient.describe`, which shows the server's own reason. Cancelling is not an error.

## 6. Empty states
Say what is empty and what to do. Never a blank area.
| Where | Text |
|---|---|
| My Approvals, Waiting for me | "You are all caught up" / "Approvals sent to you appear here." with a button "See My submissions" |
| My Approvals, other tabs | "Nothing here yet." |
| Notification bell | "No notifications yet." |
| Sessions | "No live sessions." |
| Approval Workflows search | "No workflow matches this search and filter. Clear the search or choose "Show: all"." |
| Phone home, no modules | "No applications assigned to you yet" and how to ask the administrator |
| Dropdown with no options | Say how to add one |

## 7. Loading and slow states
"Loading…" inside the table or card. For a long wait say so: "The server is taking long to answer. Wait a moment, or try again." For an unsure save say whether it may have saved and tell the person to refresh to check (wording lives in `extractErrorMessages`).

## 8. Generated documents
Letters, quotations, certificates and similar are managed Word documents. The Word button in `ManagedDocumentPanel` is "Create in Word" the first time, then a menu labelled "Word document · v<N>" with "Edit in Word", "Download .docx", "What was edited in Word" and "History". The letter editor's primary button is "Save & Edit in Word". "Download PDF" is secondary and comes from the record itself. Never promise a PDF-first flow.

## 9. Notifications and emails
Notification text names the record and the action needed. The channels are the portal bell, email and Microsoft Teams, chosen per role (Role & Permissions, Notifications tab). Approval emails carry approver details and Approve and Reject buttons that lead to a confirm page (by owner decision 2026-10-27, never approve by a plain link).

## 10. Writing checklist
- [ ] English, plain words, no jargon, no forbidden vocabulary.
- [ ] Buttons name the action; titles in Title Case.
- [ ] Errors: reason, limit, fix.
- [ ] Empty states say what to do next.
- [ ] Names and dates formatted as above.

## Open points
- `verify:` Not all existing messages follow the rule; a code scan for generic fallbacks was not run.
- `verify:` The wording of the "may not have saved" message (it lives in `lib/validation.ts`).

## Related documents
- [forms-and-validation-standard.md](forms-and-validation-standard.md), [design-system.md](design-system.md)
- [../10-user-and-admin/user-manual.md](../10-user-and-admin/user-manual.md)
- [../12-reference/notification-events.md](../12-reference/notification-events.md)
