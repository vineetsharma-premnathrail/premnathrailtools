# Premnath ERP for Windows (native)

The Windows app is the same Flutter code base as the Android app (`mobile/`), built with the
Windows target (`mobile/windows/`). It replaces the Electron shell in `desktop/`, which only
showed the website inside an embedded browser.

## What is different from the Android build

| Area | Windows | Files |
|---|---|---|
| Microsoft sign-in | Browser sign-in (authorization code + PKCE, loopback redirect `http://localhost:<port>`). The refresh token is kept in Windows Credential Manager; later starts sign in silently. MSAL is used on Android only. | `lib/auth/windows_auth.dart`, `lib/auth/auth_service.dart` |
| Window and tray | One running copy; window close (X) hides to the tray; tray menu: Open, Restart to update, Check for updates, Start with Windows, Quit. | `lib/desktop/windows_shell.dart` |
| Start with Windows | `HKCU\Software\Microsoft\Windows\CurrentVersion\Run` value `Premnath ERP` (`--hidden`). Switched on once on the first run of a release build; the user's choice is kept afterwards. | `windows_shell.dart` |
| Notifications | Polls `/notifications/unread-count` every 30 s; new alerts show as Windows notifications while the window is hidden or not focused. While the app lock is on, only the count is shown. Unread count appears in the window title and tray tooltip. | `windows_shell.dart` |
| Updates | Reads `/desktop-app` (Windows app page in the portal). A newer version is downloaded from the SharePoint link, verified (https on `*.sharepoint.com`, size, `MZ` header, SHA-256 re-checked before running) and installed with `/S --force-run`; otherwise it installs on Quit. | `lib/update/windows_updater.dart` |
| Attendance check-in | Location comes from the Windows Location service (usually a Wi-Fi estimate). A fix outside every punch location goes to the reporting manager, as on the phone. Windows Settings › Privacy & security › Location › "Let desktop apps access your location" must be on. | `lib/modules/hr/attendance.dart` (`_readPositionWindows`) |
| Camera | `image_picker` has no camera screen on Windows; "Take photo" opens a picture-file chooser. | `lib/ui/files.dart` |
| Downloads | Opened files are saved in the user's Downloads folder (`name (2).ext` when the name exists). | `lib/ui/files.dart` |
| Layout | Windows over 1100 logical px wide get the always-open sidebar and readable content widths. | `lib/ui/desktop_layout.dart` |

## Azure setup (once)

Portal app registration › Authentication › **Mobile and desktop applications** › redirect URI
`http://localhost` (no port). It must not be under the "Web" platform, otherwise Microsoft asks
for a client secret when the code is redeemed.

The access token's audience is `api://erp.premnathrailtools.cloud/<client id>`. Production
accepts it already. A local backend must list it in `AZURE_API_AUDIENCES` in `backend/.env`.

## Settings file

`--dart-define-from-file=env/<file>.json` with `API_BASE_URL`, `PORTAL_URL`, `AZURE_CLIENT_ID`,
`API_SCOPE`, `AZURE_TENANT_ID` (see `env/dev.example.json`). For a local backend use
`API_BASE_URL=http://localhost:8000/api/v1` (the Android emulator address `10.0.2.2` does not
work on Windows). The `env/*.json` files are not committed.

## Build machine

- Flutter (stable) with Windows desktop enabled.
- Visual Studio Build Tools 2022 with "Desktop development with C++" **and the C++ ATL
  component** (`Microsoft.VisualStudio.Component.VC.ATL`; `flutter_secure_storage` needs
  `atlstr.h`).
- NSIS (`makensis.exe`): installed NSIS, or the copy in the electron-builder cache.

## Release

1. Set the version in `windows/installer/VERSION` (for example `2.0.1`). The Windows version is
   independent of the Android version in `pubspec.yaml`.
2. Run `powershell -File mobile\windows\installer\build_installer.ps1` (default settings file
   `env\prod.json`). Output: `mobile\build\windows\installer\PremnathERP-Setup-<version>.exe`
   and its SHA-256.
3. Upload the Setup file on the portal's Windows app page with exactly that version.

Installed apps update themselves within about three hours. PCs that still run the Electron app
(`desktop/`, version 1.1) receive the same installer through the Electron updater; the installer
then removes the Electron app ("Premnathrail Portal") silently.

## Installer behaviour (`windows/installer/premnath_erp.nsi`)

- Per user, no administrator rights: `%LOCALAPPDATA%\Programs\Premnath ERP`.
- Start menu and desktop shortcuts; entry in Settings › Apps for uninstall.
- `/S` silent; `--force-run` opens the app after a silent install.
- Closes a running copy before copying files; the uninstaller also removes the start-up entry.
- Not code-signed yet: Windows SmartScreen shows "Unknown publisher" until a signing
  certificate is used.
