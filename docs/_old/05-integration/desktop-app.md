---
doc_id: ERP-INT-007
title: Windows desktop app
category: Integration
status: Draft
version: 1.0
owner: Vineet Sharma (Project Lead)
audience: Developers, IT administrators, portal admins
last_verified: 2026-11-26
review_cycle: Quarterly
---

# Windows desktop app

## 1. Purpose
The Windows app is a thin Electron shell around the live portal. It adds a desktop icon, its own window, a remembered Microsoft sign-in and sensible link handling. It contains no business logic and no copy of the portal: it loads the production site, so every deployment reaches desktop users without a reinstall. A new installer is needed only when the shell itself (`desktop/main.js` and its packaging) changes. Code: `desktop/` (`main.js`, `offline.html`, `package.json`, `README.md`); backend: `backend/app/modules/organization/routes/desktop_app.py` and `services/desktop_app.py`; web page: `frontend/src/app/dashboard/windows-app/page.tsx`.

## 2. Context
```mermaid
flowchart LR
  W[Electron shell, Windows PC] -->|HTTPS, loads the portal| PX[Portal public address]
  W -->|sign-in stays in app| EN[Microsoft sign-in pages]
  W -->|Word Online, SharePoint, other sites| BR[Default browser]
  AD[Portal admin] -->|upload Setup exe| BE[Portal backend]
  BE -->|session, then browser sends file| SP[SharePoint]
  US[Any signed-in user] -->|download link, about 1 hour| SP
```
*Figure 1. Desktop app context.*

| Item | Fact (from `desktop/package.json` and `main.js`) |
|---|---|
| Technology | Electron ^38.0.0, packaged with electron-builder ^26.0.0 |
| App version | 1.0.2 (in `package.json`) |
| Installer | NSIS, Windows x64, per-user, choose install folder, desktop and Start menu shortcuts; product name "Premnathrail Portal" |
| Target | `APP_URL`, taken from the `PORTAL_URL` environment variable when set, otherwise the production address built into `main.js` |
| Window | Minimum 900 x 600; size, position and maximised state saved in the user's profile (`window-state.json`); only one copy runs, a second launch focuses the first |
| Security settings | `contextIsolation` on, `sandbox` on, no Node access in the page |
| Signing | The installer is not code-signed; Windows SmartScreen shows "Windows protected your PC" on first run and the user chooses More info then Run anyway. A code-signing certificate would remove this |

## 3. Link handling
| Link | Opens |
|---|---|
| Portal pages and Microsoft sign-in hosts | Inside the app window (sign-in is remembered between launches) |
| Pop-ups the portal opens (documents, PDF and blob previews, same-site pages) | New app windows (1100 x 800) |
| Word Online, SharePoint ("Save & Edit in Word") and every other site | The default browser (the user is already signed in to Microsoft 365 there); an empty in-app window created for it is closed |
| Allowed external schemes | `http`, `https`, `mailto`, `tel`, `ms-word`, `ms-excel`, `ms-powerpoint` only |
| Server unreachable | A local page shows the real error text and a Retry button |

Menu bar is hidden; press Alt to show it: File (Home Alt+Home, Open in Browser, Quit), Edit, View (Back Alt+Left, Forward Alt+Right, Reload, zoom, full screen, developer tools), Help (About shows version and server address). Inside the app the portal shows a refresh icon next to the bell because there is no browser toolbar.

## 4. Distribution and update
1. Build: `cd desktop`, `npm install`, `npm run icon` (once; makes the icon from the Teams icon), `npm run build` produces `Premnathrail Portal Setup <version>.exe` in `dist/`. If the build fails with a file-in-use error because an editor watches `dist/`, build to a folder outside the repository (see `desktop/README.md`).
2. Upload (portal admin only, deny by default): on the portal page `/dashboard/windows-app` the admin chooses the Setup `.exe` and a version. The browser asks `POST /api/v1/desktop-app/upload-session`, sends the file straight to SharePoint in 10 MB chunks, then calls `POST /api/v1/desktop-app/complete`; the backend re-checks that the stored file is in the Windows app folder, ends in `.exe`, is not empty and starts like a Windows program, then saves the version details.
3. Rules: file name ends in `.exe`; not empty; at most 500 MB; version up to 30 characters of letters, digits, `. - _ +`. The stored name is `PremnathrailPortal-Setup-<version>.exe` under `<SHAREPOINT_FOLDER>/Desktop App/Windows`. Uploading a new file replaces the old one.
4. Download: any signed-in user opens the same page (also reachable from the profile menu, Windows app, in the website and in Teams; hidden inside the Windows app itself). `GET /api/v1/desktop-app/download-link` returns a short-lived direct link (about one hour). `GET /api/v1/desktop-app` returns the current version details.
5. Install steps for users (including the SmartScreen steps) are shown on that page.

The shell has no auto-updater. Portal updates arrive by themselves because the shell loads the live site; a new shell version must be installed by hand. verify: whether users are told when a new installer exists.

## 5. Limits
| Limit | Detail |
|---|---|
| Windows only | No macOS or Linux build |
| Needs the network | There is no offline mode beyond the error page |
| Not signed | SmartScreen warning on first run |
| No auto-update of the shell | Manual reinstall |
| Same permissions as the web portal | Nothing is cached or decided locally; all rules are server-side |
| Local data | The shell stores window position and the browser-style sign-in profile of the app; verify: nothing else |

## 6. Configuration and secrets
No secret is stored in the app or the repository. Variable used only in testing: `PORTAL_URL` (points the shell at another server). Server variables: `SHAREPOINT_SITE_ID`, `SHAREPOINT_FOLDER`. If `SHAREPOINT_SITE_ID` is empty the page says so and asks for IT to set it.

## Open points
- verify: who holds the installer build environment and who uploads new installers.
- verify: whether a code-signing certificate will be bought.
- verify: whether the desktop shell sign-in works with the app lock and the 30-day sliding session in daily use (the lock applies as in the browser).
- `desktop/README.md` and `main.js` contain the production address; this document does not repeat it.

## Related documents
- [Mobile app](mobile-app.md), [SharePoint](sharepoint.md), [Teams](teams.md), [Integration catalogue](integration-catalogue.md)
- [Deployment view](../01-architecture/deployment-view.md)
