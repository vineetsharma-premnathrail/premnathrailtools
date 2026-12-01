# Windows app v1.1: tray, start-up, badge, background notifications, auto-update

**Requested:** 2026-11-26 by the owner ("Raasta A banao").
**Core flow:** cross-cutting (notifications for every module: approvals, assignments, reminders).
**Size:** M (desktop/ shell + 2 frontend files + 1 backend service + test).

## Requirement
The Windows app should behave like a real installed app:
1. Close hides to the tray; notifications keep coming while the window is closed.
2. Starts with Windows (hidden in tray).
3. Unread count on the taskbar icon.
4. Clicking a popup opens the record.
5. Updates itself; no manual installer for each version.
6. Ready for a code-signing certificate.

## Owner decisions (2026-11-26)
- Locked portal (app password): popups show only the count ("N new notifications - unlock to see them"); titles stay locked. Only GET /notifications/unread-count is open while locked.
- Start with Windows: ON by default, user can untick in the tray menu.

## Manager decisions
- No separate update server: updater uses the existing Windows app page (admin upload) with the user's own session.
- Background notifications reuse the portal page kept alive in the hidden window (no new push service, no token in the shell).
- Signature check enforced only once the running app is itself signed (no cert today).
