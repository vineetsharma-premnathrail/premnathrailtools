# PR Notify list + line-file drag & drop (2026-11-23)

Requirement (owner): on PR creation, pick people of other departments to be told the PR was raised; line item attachments accept drag & drop and several files.

## Built
- New table `p2p_request_notify_users` (migration `b7e2d4a9c1f3`, down `a3d9f1c7e5b8`). The other session's CRM migration `c7a4e2d9b6f1` was re-chained on top of it, so both must ship together, or this one ships first.
- `p2p/pr_notify_people.py`: saves the list (max 25, requester dropped, inactive/unknown refused with reason) and sends one bell notice on submit (`p2p_request_notify`, direct type). Drafts notify nobody.
- Access: people on the list can read the PR (GET routes only: `read_only=True` on `_get_pr_or_404`/`ensure_pr_in_scope`). Every action route keeps the strict scope. They still need View on Procurement › Purchase Requisitions (the tick decides).
- Frontend: Notify picker in Request Details (shared SearchableSelect + chips), PR detail shows "Notified", the Files cell is a drop target (several files at once, max 10, de-duplicated, folders and empty files refused with a reason), and a page-level guard stops a stray drop from opening the file. Tour updated.

## Checks
- pytest: 98 passed (4 new). ruff F821 py312 clean, tsc clean.
- test:ui: one error in another session's CRM railways page, none in these files.
- Reviewer: 1 Medium (notified pass on write routes) fixed. Lows 2, 3, 5 and 6 fixed. Low 4 is open for the owner (notice text reaches people without Procurement View).
- Not done: a live Playwright check.
