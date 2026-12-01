# Final report - Windows app v1.1 (2026-11-26)

Status: built and checked locally; NOT committed, NOT pushed (needs owner's yes).

## Changed
- desktop/main.js, preload.js (new), updater.js (new), installer.nsh (new), package.json (1.1.0, Electron 45.5.0), package-lock.json, README.md
- backend/app/modules/main/services/app_lock.py (GET unread-count open while locked)
- backend/app/modules/organization/services/desktop_app.py (download pinned by item_id + eTag)
- backend/app/tests/test_app_lock.py, test_desktop_app.py (+2 tests)
- frontend/src/components/erp/desktopNotifications.ts, NotificationBell.tsx (bridge, locked count popup, badge). NOTE: NotificationBell.tsx also holds another session's hunk (rfq / po_desk_handoff links) - stage only this run's hunks.

## Checks
- pytest test_app_lock + test_desktop_app: 14 passed
- ruff F821 py312: clean
- tsc: clean for these files (only errors in untracked ClosePoDialog.tsx from another session)
- npm run test:ui: 0 errors
- Electron 45 dev run against localhost 25 s: no main/preload errors
- Installer built: Premnathrail Portal Setup 1.1.0.exe (desktop/dist, git-ignored)

## Not seen live
Tray, close-to-tray, start with Windows, badge, popup click, update install, sign-out with app in tray: need the packaged app on a real PC (owner).

## Open
See findings.md: admin-account update risk until code-signing; tenant pin; Electron fuses.
