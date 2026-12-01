# Premnathrail Portal — Windows app

An Electron shell around the live portal (`https://erp.premnathrailtools.cloud`).
It loads the production site, so every deploy reaches desktop users with no reinstall.
You only need a new installer if this folder (`main.js` etc.) changes.

## Run / build

```
cd desktop
npm install
npm run icon      # once: makes assets/icon.png (256px) from teams-app/color.png
npm start         # try it
npm run build     # installer → dist/Premnathrail Portal Setup 1.0.0.exe
```

If the build fails with `EBUSY`/`EPERM` on `default_app.asar`, VS Code is watching `dist/` — build
outside the repo: `npx electron-builder --win -c.directories.output=C:\temp\portal-dist`.

Point at another server for testing: `$env:PORTAL_URL="http://localhost:3000"; npm start`

## Give it to users

Download page: `/dashboard/windows-app` (latest version, Download button, the install steps from
IT's installation guide incl. the SmartScreen "Keep / Keep anyway" steps). The profile menu
(bottom-left) › Windows app opens it (website and Teams; hidden inside the Windows app itself).
The portal admin uploads the Setup `.exe` once from that page (Upload shows only while no file is
there). For a rare new installer,
POST it to `/api/v1/desktop-app` as the admin (version + file); it replaces the old file. The file is kept in SharePoint
(`<SHAREPOINT_FOLDER>/Desktop App/Windows/`); see `backend/app/modules/organization/services/desktop_app.py`.

Inside the Windows app the portal shows a refresh icon next to the bell (the app has no browser toolbar).

## Tray, start-up, badge, updates (v1.1, 2026-11-26)

- **Close = tray.** The window's X (or Ctrl+W) hides it to the tray; the portal page keeps running,
  so the bell keeps polling every 30 s and new notifications pop up as Windows notifications.
  Tray icon: click opens; right-click menu has Check for updates, Start with Windows, Quit.
  Quit (tray, File › Quit, Ctrl+Q) really closes it. A one-time balloon explains this the first time.
- **Start with Windows** is on by default (set once on the first run; the person's untick is kept).
  It starts hidden in the tray (`--hidden`). Uninstall removes the start-up entry (`installer.nsh`).
- **Badge.** The bell's unread count shows on the taskbar icon and in the tray tooltip
  (`preload.js` → `window.premnathrailDesktop`, used by `frontend/src/components/erp/desktopNotifications.ts`).
- **Portal locked (app password).** Only the unread *count* is readable while locked
  (`backend/app/modules/main/services/app_lock.py` `_OPEN_WHILE_LOCKED`), so the popup says
  "N new notifications — unlock to see them"; titles appear after unlock.
- **Auto-update** (`updater.js`). 2 min after start, then every 3 h (20 min after a skipped check:
  locked, signed out or offline), the app reads the version on the Windows app page with the person's
  own sign-in. If it is newer, it downloads the installer in the background and checks it: link only
  on `*.sharepoint.com`, size and "MZ" match, SHA-256 re-checked right before it runs. The server hands
  out only the exact file the admin published (pinned by its SharePoint eTag; a file changed in
  SharePoint afterwards is refused). Then "Update ready": click it (or tray › Restart to update) to
  install silently and reopen; otherwise it installs silently on the next Quit (never during Windows
  sign-out/shutdown). A version label that didn't change the app's version after installing is not
  retried.
  **To release a new version:** bump `version` in `package.json`, build, upload the Setup `.exe` on the
  Windows app page with **exactly** that version. Apps on 1.0.x have no updater: install 1.1 once by hand.
- **Code signing.** Set `EXPECTED_SIGNER_THUMBPRINT` in `updater.js` to the certificate's thumbprint in
  the first signed release; from then on an installer without a valid signature from that exact
  certificate is refused (any check error refuses too). Until then: whoever can sign in as the portal
  admin can push a program to every desktop. Protect that account (MFA / Conditional Access).
- **Offline at start-up.** If the network isn't up when Windows starts the app, it retries by itself
  (15 s, doubling up to 5 min, and at once after sleep / screen unlock).
- Electron 45 (supported line). Keep it on one of the three newest majors; it now runs all day.

## What the shell does

- Portal pages and Microsoft sign-in stay inside the app; the sign-in is remembered between launches.
- Popups the portal opens (documents, PDF/blob previews) open as app windows.
- Word Online / SharePoint ("Edit in Word") and every other site open in the default browser.
- Window size/position remembered; only one copy runs at a time.
- Menu bar hidden (press Alt to show it): Home (Alt+Home), Back/Forward (Alt+←/→), Zoom, Open in Browser.
- If the server is unreachable, shows the real error and a Retry button.

The installer is unsigned, so Windows SmartScreen shows "Windows protected your PC" on first
run → **More info → Run anyway**. A code-signing certificate removes that warning.
