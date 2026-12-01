# Final report - Home screen Phase 1 (2026-11-26)

Status: built and reviewed locally; NOT committed, NOT pushed. Visual gate not passed yet (no screen seen).

## Files
- backend/app/modules/main/routes/home.py (new) - GET /api/v1/home/summary: service_new, crm_followups_overdue, quality_lots_waiting, store_reorder_due; same gate + scope as each card's list; absent when no access; a failing card is skipped (key in `unavailable`).
- backend/app/main.py - 2 lines (import + include_router). Other hunks in this file belong to another session.
- backend/app/tests/test_home_summary.py (new) - 7 tests.
- frontend/src/app/dashboard/page.tsx - header + bell, KPI strip, Needs your action, Notifications, compact app cards.
- frontend/src/components/ModuleCard.tsx - `compact` + `fullDescription` props (home is the only user).
- frontend/src/lib/homeApi.ts (new) - kept out of lib/api.ts (shared registry, modified by another session).
- frontend/src/app/dashboard/erp/service-requests/page.tsx - `?status=` opens on that status chip.

## Decisions
- Approvals + My Tasks lists come from existing /approvals/inbox and /pm-ongoing/my (already scoped); the summary endpoint returns only module counts.
- "My open tasks" = My Tasks tabs "Given to me" + "My tasks in others' milestones"; milestones I gave are excluded.
- No profile in header (sidebar has it); no "View all" notifications page (none exists; the bell keeps the full list).
- Procurement and R&D cards deferred: their list pages cannot open filtered from a URL yet.

## Checks
- pytest test_home_summary.py: 7 passed. ruff F821/F401 py312: clean.
- tsc: no errors in changed files. eslint: 0 errors in page.tsx (1 old warning). test:ui: 0 errors.
- security-agent: no Critical/High/Medium; 2 Low fixed. reviewer-agent: 1 Medium (task count) + Lows fixed; live check not run (no Playwright in its session).

## Open / known
- Notifications panel loads once; the bell polls on its own (panel refreshes on page reload).
- My open tasks count covers two My Tasks tabs; the My Tasks page shows one tab at a time.
- Approvals from any module show (same as the Approvals page inbox).
- Owner to check the screen at laptop and phone width before push.
