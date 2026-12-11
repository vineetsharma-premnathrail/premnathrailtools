# Final report — Edit / Delete / Cancel / Reset-default gaps (2026-12-10)

## Outcome
Every live module (CRM + Products, Procurement, Store, Service, Project Management, R&D, Quality incoming-inspection, Finance, HR, Organization/Users/My Approvals) received the missing edit, delete, cancel, discard and reset-to-default actions found in the audit. Every new action is gated by Role & Permissions (existing tab actions or new feature entries). ERP locks still apply to normal users; a portal admin may override a lock only through `backend/app/core/admin_override.py` (reason of at least 10 characters, audit row `admin_override_<action>`). Posted accounting and stock records are never edited in place: they are reversed (opposite entry / movement) and re-entered.

Status: **not committed, not pushed.**

## Builders (one per module)
| Module | New tests | Migration |
|---|---|---|
| CRM + Products | test_crm_record_actions.py | c3d7e1a9f5b2 (is_default on payment terms / document categories) |
| Procurement | test_p2p_record_actions.py | — |
| Store | test_store_record_actions.py | — |
| Service | test_erp_record_actions.py | — |
| Project Management | test_projects_record_actions.py | c1d3e5f7a9b2 (task cancel reason, edited_at) |
| R&D | test_rnd_record_actions.py | — |
| Quality | test_quality_record_actions.py | — |
| Finance | test_accounts_record_actions.py | c4f1a7d9e2b6 (asset undo snapshots) |
| HR | test_hr_record_actions.py | d2e6a8c4f1b7 (default shift) |
| Organization | test_org_record_actions.py | — |
| QA (extra risk paths) | test_record_actions_qa.py | — |

Migration chain (linear): b8e2d4f6a0c3 → c1d3e5f7a9b2 → c3d7e1a9f5b2 → c4f1a7d9e2b6 → d2e6a8c4f1b7. Applied to the local DB only.

## Manager edits to shared / protected files
- `backend/app/main.py`: mounted `hr/routes/punch_actions.py`.
- `backend/app/core/features/store.py` (protected file, own hunks only): `job_work_receipts.cancel`, new `settings.reset_defaults`.
- `backend/app/core/events/direct_supply_finance.py` (protected file, own hunk only): registered `p2p_rfq_cancelled`.
- `backend/app/tests/route_gate_allowlist.tsv`: 10 reviewed OK-INTERNAL lines (PM remarks/comments/chat/time/task cancel+reopen, delegation edit).
- `backend/app/tasks/pm_reminders.py`: cancelled tasks no longer get due-date reminders.
- `frontend/src/components/shared/ApprovalPanel.tsx`: Approve / Reject ask for confirmation.
- Four Store pages: type fixes.

## Review wave
- Security: 0 Critical/High. Fixed: M1 identity numbers masked in audit (HR + Organization), M2 HR document guards applied on the Users page, L1 PM files deleted only after commit, L2 Quality cleared result audited, L3 biometric machine delete gate + scope. Finance: service billing released on admin invoice cancel; reversal date checked against the posting calendar.
- Code review: H1 withdrawn punch blocked re-punch (fixed: stored as rejected + note), H2 job-work receipt number reuse (fixed: numbering also reads ledger), M1 cancelled RFQ gates, M2 reject comment no longer forced client-side, M3 notification registered, M4 quarantine reversal pairing exact, L1 IST calendar day for own-post edit windows, L3 admin check before status checks. Quotation admin edit refused when the inquiry/tender is closed; quality admin cancel limited to production gate lots without stock.
- QA: 11 extra tests on double reversal, negative stock, cancel-after-PO, balanced books — all pass.

## Skipped on purpose (reasons)
CRM / Service bulk import undo (no batch tracking), Knowledge Hub unshare (one-off notice), roster pattern edit and attendance CSV import (tabs removed 2026-12-09), expense claims (removed by owner), admin edit of a sent RFQ (removed 2026-12-02), PR edit after RFQ, PO terms after sending (protected file), deleting a rate used on a PO, approval decision undo, user delete (Azure sync), R&D task notes (TasksBoard.tsx protected), completed lifecycle event edit (protected), PM settings page (none exists), legacy WBS editor, payment voucher / journal / opening-balance admin edit (existing reversal paths cover them), item-type default.

## Open items for the owner
1. Default shift is only a marker until `hr/services/calendar.py` (another session's file) uses it as fallback.
2. HR record ↔ account unlink is not a full reversal (rows merged at link time stay on the HR record).
3. Admin "Edit" of a posted invoice/note = cancel with reversal, then enter again (no in-place re-post).
4. Cancelling an RFQ does not email the invited vendors.
5. Recycle Bin text says "auto-purged after 10 days" but no purge job exists.
6. R&D project page points to Feasibility / Handover sections that do not exist.
7. Pre-existing bug: deleting an HR worker record with a profile-change request returns 500.
8. Pre-existing: a normal delete of an in-development product blanks quotation-line links.
9. `store:items.change_unit` feature lacks a view action (another session's uncommitted work) — fails test_permission_registry until that session fixes it.
10. UI audit error in `components/store/EditIssueSheet.tsx` belongs to another session.

## Not verified
No screen was viewed live (1366 / 390 widths). Production not touched.
