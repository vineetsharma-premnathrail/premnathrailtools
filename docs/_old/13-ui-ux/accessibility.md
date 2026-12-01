---
doc_id: ERP-UX-006
title: Accessibility
category: UX
status: Draft
version: 1.0
owner: Vineet Sharma (Project Lead)
audience: Frontend developers, reviewers, QA
last_verified: 2026-11-25
review_cycle: Quarterly
---

# Accessibility

## 1. Purpose and target
This document records what accessibility support exists in the portal today, how keyboard and focus behave, what contrast values apply, and where the gaps are. The target is WCAG 2.2 level AA, applied pragmatically for an internal ERP used on office laptops (about 1366 px), Teams and phones. It is not a legal compliance statement. Measurements below come from searching the code on 2026-11-25; they are counts of source lines, not an automated accessibility scan.

## 2. What exists (verified in code)
| Area | What the code does | File |
|---|---|---|
| Page language | `lang` set on the document | `app/layout.tsx` (per skill baseline; `verify:` re-read) |
| Popup forms | `role="dialog"`, `aria-modal="true"`, labelled by the title; focus moves in, Tab stays inside, focus returns to the opener; Escape closes (top-most only, not while saving) | `components/shared/FormSheet.tsx`, `components/shared/useFocusTrap.ts` |
| Confirm, prompt and message dialogs | Same focus handling; `alertdialog` for danger and error variants; danger confirm focuses Cancel first | `components/erp/ConfirmDialog.tsx`, `PromptDialog.tsx`, `MessageDialog.tsx` |
| Labelled fields | `SheetField` binds label to control and sets `aria-required`, `aria-invalid`, `aria-describedby` | `FormSheet.tsx` |
| Required mark | Red star hidden from readers plus visually hidden "(required)" | `Req` in `FormSheet.tsx` |
| Errors | `SheetError` and field errors carry `role="alert"`; draft banner and unsaved-changes note carry `role="status"` | `FormSheet.tsx`, `DraftBanner.tsx`, Security page |
| Focus ring | Orange-brown outline `#c2410c`, 2 px, on buttons, links, role button or option, and inputs when reached by keyboard | `styles/globals.css` (lines near 302 to 317) |
| Combobox | `SearchableSelect` uses combobox, listbox and option roles; arrow keys, Enter, Escape | `components/erp/SearchableSelect.tsx` |
| Icon buttons | Close, bell, gear, tour, sidebar collapse, open menu all have `aria-label` | `FormSheet.tsx`, `NotificationBell.tsx`, `NavSettingsGear.tsx`, `TourButton.tsx`, `Sidebar.tsx`, `dashboard/layout.tsx` |
| Toggle state | Count chips use `aria-pressed`; sidebar groups use `aria-expanded` | `ui.tsx`, `Sidebar.tsx` |
| Tab row arrows | "Show earlier tabs" and "Show more tabs" buttons | `components/shared/navScroll.ts` |
| Table record counts | `RowCount` is read by screen readers though not shown | `ui.tsx` |
| Motion | `prefers-reduced-motion` blocks exist | `globals.css` |
| Touch targets | Controls are 34 px and 28 px high, above the WCAG 2.2 minimum of 24 px | `lib/theme.ts` |
| Sign-in | Microsoft single sign-on; the app adds no puzzle or memory test | `app/login/page.tsx` |
| Lock screen | Opaque cover with its own heading and messages | `components/shared/AppLock.tsx` |

## 3. Keyboard and focus behaviour
| Action | Behaviour |
|---|---|
| Tab / Shift+Tab | Follows page order. In a popup it cycles inside the popup |
| Enter | Activates a button or link; in a sheet with `onSubmit` it submits |
| Space | Activates buttons |
| Escape | Closes the top-most dialog or open menu; ignored while a save is running |
| Arrow keys, Enter, Escape | Work inside `Select` and `SearchableSelect` lists |
| On opening a popup | Focus goes to the first field, or to the title if there is no field; a danger confirm focuses Cancel |
| On closing a popup | Focus returns to the control that opened it, or to the last remembered opener |
| Nested popups | The inner one traps focus; closing it returns focus into the outer one |

## 4. Colour and contrast
Values follow the WCAG formula and the skill `accessibility-wcag` (computed there; `verify:` they were not re-measured for this document).

| Pair | Ratio | Result |
|---|---|---|
| White on brand orange `#FF7A45` (primary button, active sidebar link, login button) | about 2.6 | Fails for normal text |
| Focus ring `#C2410C` on white | about 5.2 | Passes |
| `#64748B` muted text on white | about 4.8 | Passes, barely |
| `#94A3B8` on white | about 2.6 | Fails; only for placeholders |
| White on blue `#2563EB` (popup primary) | about 5.2 | Passes |
| Danger `#DC2626` on white | about 4.8 | Passes |
| Success `#16A34A` as text on white | about 3.3 | Fails; use the darker text token |
| Warning `#F59E0B` as text on white | about 2.2 | Fails; use the darker text token |

Rules: use `SUCCESS.text`, `WARNING.text`, `DANGER.text` for text, never the main hue; status badges always carry a word; body text sits on near-opaque surfaces, not directly on glass.

## 5. Known gaps
| # | Gap | Evidence | WCAG criterion | Priority |
|---|---|---|---|---|
| A1 | Many actions are clickable `span` or `div` elements, not buttons: not focusable, no Enter or Space. Examples: "Open document", "Decide", "End now" on My Approvals; "Sign out", "Everywhere", "Reset app password" on Security & Sessions | About 255 matching source lines in 130 files (some are popup panels stopping click propagation, which is harmless) | 2.1.1, 4.1.2 | High |
| A2 | Most labels are not bound to their input outside `SheetField` | `htmlFor` appears 13 times in 8 files | 1.3.1, 3.3.2 | High |
| A3 | No "skip to content" link; `<main>` has no id | `app/dashboard/layout.tsx` | 2.4.1 | Medium |
| A4 | Table headers have no `scope` | No `scope="col"` in `src` | 1.3.1 | Medium |
| A5 | Current tab is rarely marked with `aria-current` | 3 occurrences in 2 files | 4.1.2 | Medium |
| A6 | White text on brand orange is below 4.5:1 | Section 4 | 1.4.3 | Medium |
| A7 | `ImportDialog`, `ErrorRecoveryDialog` and `AppLock` do not use the focus-trap helper; `ImportDialog` has no dialog role | Source read | 2.4.3, 4.1.2 | Medium |
| A8 | Scrollable table boxes are not keyboard-focusable regions | `TableScroll` has no `tabIndex` or label | 2.1.1 | Low to medium |
| A9 | Many errors on older pages are plain red text without `role="alert"` | e.g. the banner on the My Approvals page | 4.1.3 | Medium |
| A10 | Tour overlay keyboard path and focus not checked | `verify:` `components/tour/TourOverlay.tsx` | 2.1.1 | Medium |
| A11 | Tooltips: trigger focus behaviour not checked | `verify:` `components/Tooltip.tsx` | 1.4.13 | Low |

## 6. Manual test list (five minutes per page)
1. Put the mouse aside. Tab through the page: every control reachable, visible focus, logical order.
2. Open each popup by keyboard; Tab inside; Escape closes; focus returns.
3. Submit an invalid form; check the error is announced and shown near the field.
4. Zoom to 200 percent and to 390 px width: no clipped labels, no sideways page scroll.
5. Windows high contrast: controls remain visible.
6. Run a screen reader smoke test (NVDA): headings, button names, table headers.
7. Check any new colour pair.

## Open points
- `verify:` No automated accessibility scan (for example axe) has been run; none is installed.
- `verify:` Section 2 "Page language" and section 4 ratios were not re-measured.
- A1 to A11 are product gaps for the owner to prioritise; this document does not change code.

## Related documents
- [design-system.md](design-system.md), [interaction-patterns.md](interaction-patterns.md), [forms-and-validation-standard.md](forms-and-validation-standard.md)
- Skill `accessibility-wcag` (`.claude/skills/accessibility-wcag/SKILL.md`)
