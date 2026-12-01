# Findings - Windows app v1.1

Reviews: security-agent + reviewer-agent (read-only), 2026-11-26.

| # | Sev | Finding | Status |
|---|---|---|---|
| S-H1 | High | Unsigned silent auto-update: portal admin account, SharePoint folder writers or DB can push code to every desktop | Partly fixed: download pinned by item_id + eTag (SharePoint overwrite refused, test added). Admin-account path remains until code-signing cert (EXPECTED_SIGNER_THUMBPRINT) or offline release signature. **Open - owner decision** |
| S-M1 | Med | Signature check fail-open (runtime probe of own exe; subject match) | Fixed: build-time thumbprint constant, fail-closed, thumbprint not subject |
| S-M2 | Med | Electron 38 out of support, app now runs 24/7 | Fixed: Electron 45.5.0, smoke-run OK |
| S-L1 | Low | TOCTOU between check and run | Fixed: SHA-256 at download, re-checked before spawn (both paths) |
| S-L2 | Low | powershell.exe by bare name | Fixed: full System32 path |
| S-L3 | Low | *.sharepoint.com accepts any tenant | Open (server already pins file; tenant host pin later) |
| S-L4 | Low | No Electron fuses | Open - do with code signing |
| S-x | - | Mistyped version reinstalls every quit | Fixed: update-attempt.json, not retried |
| R-H1 | High | Hidden start with no network stays on offline page forever | Fixed: auto retry with backoff + resume/unlock-screen |
| R-H2 | High | Installer spawned at shutdown / on cancellable quit | Fixed: install on 'quit' only, never when session ending; will-prevent-unload asks Stay / Quit anyway |
| R-M1 | Med | Failed Restart-to-update leaves isQuitting stuck | Fixed: installFailed resets + message |
| R-M2 | Med | spawn without error handler | Fixed: wait for 'spawn'/'error' before quitting |
| R-M3 | Med | write stream errors / backpressure | Fixed |
| R-M4 | Med | No stall timeout -> busy forever | Fixed: 30 s API, 60 s stall |
| R-M5 | Med | Hidden start overwrote maximized state | Fixed: everShown |
| R-M6 | Med | Badge flicker on navigation / lost overlay after hide | Fixed: send only after first poll; re-apply on show |
| R-L1 | Low | powerMonitor 'shutdown' not on Windows | Fixed: removed, query-session-end/session-end used |
| R-L2 | Low | Notification GC | Fixed: kept reference |
| R-L3 | Low | Quiet skip waits 3 h | Fixed: retry in 20 min |
| R-L5 | Low | first-check timer not cleared | Fixed |
| R-L6 | Low | package.json reformat noise | Accepted |

Owner to verify (not testable here): SharePoint folder permissions; MFA on the portal admin account; sign-out/shutdown with app in tray.
