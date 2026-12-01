---
doc_id: ERP-UX-007
title: Responsive design and mobile
category: UX
status: Draft
version: 1.0
owner: Vineet Sharma (Project Lead)
audience: Frontend and mobile developers, designers, QA
last_verified: 2026-11-25
review_cycle: Monthly
---

# Responsive design and mobile

## 1. Purpose
How the portal adapts to four ways of using it: desktop browser, Microsoft Teams tab, phone browser, and the private Android app. Design widths used for checks: about 1366 px (laptop) and 390 px (phone).

## 2. Surfaces
| Surface | What it is | Notes |
|---|---|---|
| Desktop browser | The Next.js web app in `frontend/` | Full sidebar, glass cards, popups |
| Teams tab | The same web app inside Teams | Same session as the browser; sign-in tries Teams single sign-on silently, then a sign-in popup (`app/login/page.tsx`) |
| Phone browser | Same web app at phone width | Sidebar becomes a slide-in menu |
| Android app | Flutter app in `mobile/` | "Premnath ERP for Android"; private install file, no public store (owner decision 2026-10-30); same backend |

## 3. Breakpoints in the web app (`styles/globals.css`)
| Width | What changes |
|---|---|
| Up to 1024 px | Panes marked `ui-cols` stack in one column |
| Up to 900 px | The shell loses its outer padding and stacks. A top bar with "Open menu" and the logo appears. The sidebar becomes a fixed slide-in drawer with a dark backdrop; it closes when the page changes |
| Up to 640 px | Toolbar controls stack at full width; tab labels are hidden and only icons show |
| 641 to 1399 px | Tab icons are hidden and only labels show, so the row stays short |
| Always | The page never scrolls sideways; tables scroll inside their own box; the tab row scrolls with ‹ › buttons |

Other facts:
- Sidebar: 216 px, or 72 px collapsed; the choice is remembered in the browser.
- Toolbars wrap (`Toolbar`); field grids use auto-fit columns; children that hold inputs or tables have `minWidth: 0` so they can shrink.
- Never put `transform` on a hovered card: it breaks popups drawn with fixed position inside it.
- Popups are capped to the window height and scroll in their body. Hand-positioned popups use `placePopover` so they stay on screen.

## 4. Teams tab
- Open the portal tab in Teams; sign-in is automatic when Teams allows it. If Teams needs the person (first-time consent, extra verification) a Microsoft sign-in window opens.
- If automatic sign-in does not complete, the login page says so and shows the "Sign in with Microsoft" button.
- Camera and file permissions come from the Teams app package. If the camera does not work after an update, reinstall the current Teams app package (per the existing FAQ; `verify:` with IT).
- Teams activity-feed notifications are one of the three notification channels (portal bell, email, Teams), set per role.

## 5. Android app design rules (from `mobile/lib`)
| Rule | Detail | File |
|---|---|---|
| Whole ERP, native | Every live module has native screens, not a web view | `mobile/lib/modules/` |
| Same look as the portal at phone width | Orange primary `#FF7A45`, same text and status colours as `theme.ts`; Material 3; filled buttons 48 px high with 12 px corners; cards with 16 px corners | `mobile/lib/theme.dart` |
| Home | Greeting, long date, "Your applications" cards; "Coming soon (N)" folds the upcoming modules; if nothing is assigned: "No applications assigned to you yet" | `screens/home_shell.dart` |
| Top bar | Menu button, logo, alerts bell with unread count | `ui/app_frame.dart` |
| Module screen | The module's tab row sits above the page, as on the web | `ModuleScaffold` |
| Inner pages | Back arrow, title, actions (`SubPage`), not the web "← Back" pill | `app_frame.dart` |
| Forms | Full-height sheet with title, Cancel and a save button; scrolling fields; the server's error at the top; no double save | `ui/form.dart` (`showFormSheet`) |
| Shared fields | `AppTextField`, `AppSelect` (searchable list), `DateField` with the date picker, `CheckField` | `ui/form.dart` |
| Lists | Cards per record, pull to refresh, search, paging, count chips that filter | `ui/widgets.dart` (`ApiListView`, `RecordCard`, `CountChip`) |
| Status | Coloured badge picked from the word (approved or done green, pending or draft amber, rejected or cancelled red, in progress blue) | `StatusBadge` |
| Dialogs | `confirmDialog` and `promptDialog` mirror ConfirmDialog and PromptDialog; no system alert boxes | `widgets.dart` |
| Errors | Real reason with a Retry button; never exception names, codes or raw JSON; all text goes through `ApiClient.describe`; Cancel is not an error (owner decision 2026-11-12) | `ErrorView`, `api/api_client.dart` |
| Language | English only | |
| Sign-in | Button "Login with Microsoft" (the portal says "Sign in with Microsoft"; owner chose "Login" for mobile) | `screens/login_screen.dart` |
| App lock | Profile popup offers Lock now and Change app password when the portal lock is on, plus a fingerprint unlock switch on the phone | `app_frame.dart`, `pubspec.yaml` (`local_auth`) |
| Updates | Profile shows the app version with a dot when a newer version waits; the app updates itself after the first install | `app_frame.dart`, `app/page.tsx` |
| Profile | Name, role, email, designation, department, Logout | `_ProfileCard` |

Installing on a phone (from the portal page "Premnath ERP for Android"): download the app file, allow install from your browser or Files app once, install, open and tap "Login with Microsoft".

## 6. Differences between web and phone worth knowing
| Topic | Web | Android app |
|---|---|---|
| Back | "← Back" pill, top-right | Back arrow in the page bar |
| Sign-out wording | "Sign out" | "Logout" |
| Upcoming modules | "UPCOMING (N)" in the sidebar | "Coming soon (N)" on the home screen |
| Create button | "+ New …" in the header row | Floating "+ New …" button (`CreateFab`) |
| Forms | Popup sheet (up to 960 px) | Full-height sheet |

## Open points
- `verify:` Which modules are fully native today. `mobile/lib/modules/` has folders for CRM, ERP, Design, Electrical, Hydraulic, Maintenance, Organization, P2P, Production, Projects, Quality, Store, HR and Finance; completeness per screen was not checked.
- `verify:` `mobile/README.md` is still the Flutter template text; it does not document the app.
- `verify:` Layout at 390 px was not seen live; the audit (`npm run test:ui:layout`) was not run.
- The portal login says "Sign in", the phone says "Login"; both follow owner decisions. Confirm whether the difference stays.

## Related documents
- [design-system.md](design-system.md), [accessibility.md](accessibility.md)
- [../05-integration/teams.md](../05-integration/teams.md)
- [../10-user-and-admin/user-manual.md](../10-user-and-admin/user-manual.md)
