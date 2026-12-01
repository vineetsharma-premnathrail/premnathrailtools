---
doc_id: ERP-UX-000
title: UI/UX documentation set (index)
category: UX
status: Draft
version: 1.0
owner: Vineet Sharma (Project Lead)
audience: Developers, designers, reviewers, documentation writers
last_verified: 2026-11-25
review_cycle: Monthly
---

# UI/UX documentation set

## 1. Purpose
This folder describes how the Premnathrail Portal looks and behaves, so every new screen matches the existing ones. It records what the code does today. Where the owner's rule and the code differ, the difference is listed under **Open points** in the relevant document.

## 2. Documents
| doc_id | File | What it covers |
|---|---|---|
| ERP-UX-001 | [design-system.md](design-system.md) | Layout, control scale, colours, status badges, tables, popups, shared components |
| ERP-UX-002 | [interaction-patterns.md](interaction-patterns.md) | Popup forms, Select, add buttons, filters, counts, Back, settings gear, drafts, dialogs, popup close rules |
| ERP-UX-003 | [forms-and-validation-standard.md](forms-and-validation-standard.md) | Field rules, labels, required marks, validation, saving, uploads |
| ERP-UX-004 | [navigation-and-information-architecture.md](navigation-and-information-architecture.md) | Modules, tabs, who sees what |
| ERP-UX-005 | [content-and-messaging-style.md](content-and-messaging-style.md) | Tone, errors, empty states, forbidden vocabulary |
| ERP-UX-006 | [accessibility.md](accessibility.md) | What exists, keyboard and focus, contrast, gaps |
| ERP-UX-007 | [responsive-and-mobile.md](responsive-and-mobile.md) | Desktop, Teams tab, mobile web, Android app rules |

## 3. Where the rules come from
- Repository rules: `CLAUDE.md` (UI rules 10 to 17, data rules 18 to 21).
- Skills used by the team: `premnathrail-ui-behavior`, `erp-ui-ux-design`, `accessibility-wcag` (in `.claude/skills/`).
- Owner decisions are recorded in the memory index and cited in each document as "by owner decision on `<date>`".
- Code that enforces the rules: `frontend/src/lib/theme.ts`, `frontend/src/components/shared/`, `frontend/src/components/erp/`, `frontend/scripts/ui-audit.mjs`.

## 4. How to use this set
1. Before building a screen, read ERP-UX-002 (pattern chooser) and ERP-UX-001 (shared pieces).
2. While building a form, follow ERP-UX-003.
3. Before writing any label, hint or error, read ERP-UX-005.
4. Before you call a screen done, run the checklist in ERP-UX-001 section 9 and look at the real screen at about 1366 px and 390 px width.

## Open points
- `verify:` The UI audit script (`npm run test:ui`) was not run for this documentation task. Its current error count is not stated here.
- `verify:` Live screens were not opened. Every statement comes from reading code.

## Related documents
- [../12-reference/code/frontend.md](../12-reference/code/frontend.md) (generated frontend inventory)
- [../12-reference/permissions.md](../12-reference/permissions.md) (generated permission catalogue)
- [../10-user-and-admin/user-manual.md](../10-user-and-admin/user-manual.md)
- [../11-decisions/0005-role-ui-visibility-rules.md](../11-decisions/0005-role-ui-visibility-rules.md)
