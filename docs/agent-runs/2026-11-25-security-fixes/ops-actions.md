# Ops actions for the owner - security review 2026-11-26

These steps cannot be done from code. Each one closes a finding in `SECURITY_REPORT_2026-11-26.md`.
Nothing here contains a secret. Type real values only on the server or in your password manager, never in chat, git or docs.
Suggested order: 1 first (highest risk), then 7, 6, 2, 3, 4, 5.

---

## 1. SEC-HIST-2 - rotate the PostgreSQL password that is in git history

Where: commit `f9faebfb`, file `.claude/settings.json` on GitHub. It holds a `postgres` superuser URL for a database called `premnathrail_restored`. The owner said it was a dev database. Rotate anyway: a history rewrite does not un-leak a password.

1. Log in to the database server as an admin (SSH key, not a shared password).
2. Change the password of the `postgres` role (and any other role that used the same password):
   - `sudo -u postgres psql`
   - In psql run the backslash-password command for the role: psql prompts twice and never echoes or logs it. Do not use ALTER ROLE with a literal password: it lands in shell and server logs.
3. If the production `DATABASE_URL` used the same password, update `DATABASE_URL` in Dokploy (Environment tab) and redeploy once. Otherwise production is unchanged.
4. Confirm production uses a DIFFERENT password from the leaked one (compare in your password manager). If unsure, rotate production too (step 3).
5. Confirm port 5432 is not reachable from the internet:
   - From a machine outside the office and outside the VPS network: `Test-NetConnection <server> -Port 5432` (PowerShell). `TcpTestSucceeded : False` is a pass.
   - On the server: `sudo ss -ltnp | grep 5432`. Pass = listening on `127.0.0.1` or the private docker network only, not `0.0.0.0`.
   - `postgresql.conf`: `listen_addresses = "localhost"` (or the private interface only).
   - `pg_hba.conf`: no `host ... 0.0.0.0/0` lines; any remote line limited to specific private addresses and `scram-sha-256`.
   - Firewall: `sudo ufw status verbose` - 5432 must not be allowed from `Anywhere`. If Docker publishes 5432 (`-p 5432:5432`), ufw does NOT block it: remove the published port or bind it as `127.0.0.1:5432:5432`.
6. Delete the old dev database `premnathrail_restored` if nobody needs it.
7. Apply `pg_hba.conf` changes in a quiet window: `sudo systemctl reload postgresql`.

Done when: the old password fails to log in, the outside 5432 test fails, and production is healthy after the redeploy.

---

## 2. LOG-5 - audit table insert-only, separate migration role

Problem: the app database role can UPDATE/DELETE `audit_logs` and run DDL, so a bug or an attacker with app access can erase the trail.

Plan: two roles.
- `portal_migrate` owns the schema and runs `alembic upgrade head` (DDL).
- `portal_app` is used by the running portal: DML only, and on `audit_logs` only INSERT and SELECT.

Steps (database admin, psql, connected to the portal database; set passwords with the interactive psql password command, never inline):
1. `CREATE ROLE portal_migrate LOGIN;` then set its password interactively.
2. `CREATE ROLE portal_app LOGIN;` then set its password interactively.
3. Take a backup first. Then make the migration role the owner of the existing objects: `REASSIGN OWNED BY <current_app_role> TO portal_migrate;`
4. Give the runtime role what it needs:
   - `GRANT CONNECT ON DATABASE <db> TO portal_app;`
   - `GRANT USAGE ON SCHEMA public TO portal_app;`
   - `GRANT SELECT, INSERT, UPDATE, DELETE ON ALL TABLES IN SCHEMA public TO portal_app;`
   - `GRANT USAGE, SELECT ON ALL SEQUENCES IN SCHEMA public TO portal_app;`
   - Future tables: `ALTER DEFAULT PRIVILEGES FOR ROLE portal_migrate IN SCHEMA public GRANT SELECT, INSERT, UPDATE, DELETE ON TABLES TO portal_app;` and the same for sequences (`GRANT USAGE, SELECT`).
5. Make the audit table insert-only for the runtime role: `REVOKE UPDATE, DELETE, TRUNCATE ON audit_logs FROM portal_app;`
   - `verify:` grep `backend/app` for any code that updates or deletes `AuditLog` rows (a retention purge job would break). Move such a job to the migration role first.
6. Test: connect as `portal_app` and run `DELETE FROM audit_logs WHERE false;`. Expected: `permission denied for table audit_logs`.

How DATABASE_URL is split (needs an entrypoint change, NOT done here, owned by another session):
- `DATABASE_URL` = `portal_app` (what uvicorn uses).
- `MIGRATION_DATABASE_URL` = `portal_migrate`, used only by `alembic upgrade head` and any CLI that changes schema.
- `docker-entrypoint.sh` must run the alembic step with `DATABASE_URL` set from `MIGRATION_DATABASE_URL` when that variable exists, falling back to `DATABASE_URL` so nothing breaks before steps 1-5 are finished. `backend/alembic/env.py` needs the same override. Hand this paragraph to the Manager.
- Until that change ships, the runtime role is still the table owner, and an owner cannot be restricted by REVOKE. So do steps 1-4 now and step 5 only after the entrypoint change is deployed.
- Set both URLs in Dokploy env only.

Done when: the step 6 test passes and a normal deploy with a migration still succeeds.

---

## 3. SEC-B - move the backup GPG key off the VPS

Problem: backups and the key that decrypts them sit on the same server. Whoever takes the server reads every backup.

1. Find the backup job on the server (script or cron that calls `gpg`) and the key id: `gpg --list-keys`, `gpg --list-secret-keys`.
2. Backups are encrypted with the PUBLIC key. Only a restore needs the PRIVATE key, so the private key can leave the server:
   - Export it into a protected directory: `gpg --export-secret-keys --armor <KEYID> > key.asc` (set a passphrase when asked).
   - Move `key.asc` to two places off the VPS: your password manager or vault, and an encrypted offline USB in the office safe.
3. Remove the private key from the VPS keyring: `gpg --delete-secret-keys <KEYID>`. Keep the public key (the backup job needs it). Remove `key.asc` from the server: `shred -u key.asc`.
4. Confirm the backup job still runs, then prove a restore: download one small backup and run `gpg --decrypt` on your own machine with the stored key. A backup you cannot decrypt is not a backup.
5. If the key may already have been exposed, generate a new key pair on your own machine, import only the public half on the server, and re-encrypt or retire the old backups.
6. Also keep a copy of the backups off the VPS (object storage with versioning), otherwise losing the server loses the backups.

Done when: `gpg --list-secret-keys` on the VPS shows no portal backup key, and a restore test with the off-host key works.

---

## 4. SEC-8 - Android release keystore

Problem: the release APK is signed with the debug key, which is publicly known. Anyone could build an APK that Android accepts as an update.

Code is ready: `mobile/android/app/build.gradle.kts` signs release builds from `mobile/android/key.properties` when it exists, and falls back to the debug key with a warning when it does not. `mobile/android/.gitignore` already lists `key.properties`, `*.keystore` and `*.jks`.

1. On your own machine (not the VPS), create the keystore once, outside the repository:
   `keytool -genkey -v -keystore <safe-folder>/premnath-release.jks -keyalg RSA -keysize 2048 -validity 10000 -alias premnath`
   Use long random passwords from your password manager.
2. Back up the `.jks` and both passwords in your password manager AND offline. If you lose the keystore you can never publish an update that installs over the existing app.
3. Create `mobile/android/key.properties` with four entries: `storePassword`, `keyPassword`, `keyAlias` (premnath), `storeFile` (full path to the `.jks`, forward slashes; a relative path resolves from `mobile/android/app`).
4. Build: `flutter build apk --release` from `mobile/`. If `key.properties` is missing, the build prints "WARNING: android/key.properties not found - release build signed with the DEBUG key". Never distribute such an APK.
5. Verify the signer: `apksigner verify --print-certs build/app/outputs/flutter-apk/app-release.apk` must show your new certificate, not "Android Debug".
6. Microsoft sign-in redirect: the redirect URI contains the signature hash of the signing key, so a new key means a new hash.
   - Get it: `keytool -exportcert -alias premnath -keystore <jks> | openssl sha1 -binary | openssl base64`
   - In the Entra app registration, Authentication, Android platform, add the redirect URI for package `com.premnathrail.premnath_erp` with the new hash.
   - Put the url-encoded hash into `ANDROID_REDIRECT_URI` in your local env file under `mobile/env/` (gitignored).
   - Without this, Microsoft sign-in fails on the release APK.
7. User impact: the first APK signed with the new key CANNOT be installed over the current one (Android refuses a different signature). Every phone must uninstall the old app and install the new one once (Intune: retire the old assignment, deploy the new one). Users sign in again. Data lives on the server. Announce it, do it once, then keep the same keystore forever.

---

## 5. INF-1 - CI gate before deploy

The file `.github/workflows/ci.yml` belongs to another session and is untracked. Do not overwrite it: ask the Manager to review and commit it, and make sure it contains these jobs.
1. `backend-tests`: Python 3.12, install `backend/requirements.txt`, run `pytest`, plus `ruff check --select F821 --target-version py312 app alembic`.
2. `alembic-heads`: `alembic heads` must print exactly one head.
3. `pip-audit`: audit the installed environment so transitive packages are covered (install requirements, then run `pip-audit`), fail on known vulnerabilities (agree an allowlist for accepted ones).
4. `frontend`: `npm ci`, `npx tsc --noEmit`, `npm run test:ui` (must stay at 0 errors), `npm audit --omit=dev --audit-level=high`.
5. `gitleaks`: secret scan over full history on push and pull requests.
6. Optional: `docker build` of the root Dockerfile (no push) to catch build breaks before Dokploy does.

Rules for the file:
- Pin every third-party action to a full commit SHA (owner/action at a 40-character sha, with the version in a trailing comment), never a tag. Set `permissions: contents: read` at the top.
- Trigger on push to `main` and on pull_request.

Then make it a real gate:
1. Push the workflow and wait for it to go green on main.
2. In GitHub, Settings, Branches: protect `main` with "Require status checks to pass" and select the jobs above.
3. Only then switch Dokploy autodeploy off for the application, and deploy with the Dokploy Deploy button or a deploy webhook called from CI after the checks pass. Today Dokploy deploys the moment you push, so CI can never stop a bad build. This step is what fixes that. The rule "push to main = deploy" changes: tell the team.

---

## 6. Entra (Azure AD) hardening

In the Entra admin center (tenant admin, not the portal admin):
1. Enterprise applications, the portal app, Properties: set "Assignment required?" to Yes. Then Users and groups: assign the employee group(s). This stops any other account in the tenant (guests included) from signing in to the portal.
2. Users, User settings: "Users can register applications" = No.
3. Enterprise applications, Consent and permissions: user consent = "Do not allow user consent" (or only verified publishers for low-risk permissions), with the admin consent workflow ON so employees can request.
4. Conditional Access: require MFA for (a) tenant admins, (b) users who are portal Partners (top approvers), (c) finance approvers and accounts users. Put them in one group and make one policy "Require MFA for ERP privileged users" for that group. Start in report-only for a week, then enforce. Block legacy authentication for everyone.
5. Keep at least two emergency (break-glass) admin accounts excluded from the policy, with long passwords stored offline.
6. Reminder (project rule): the Azure Global Admin is not the portal admin. The portal admin stays the one set in `PORTAL_ADMIN_EMAIL`.

---

## 7. Production environment checklist (Dokploy, Environment tab)

Set or confirm each value. Do not paste values in tickets or chat.
- `ENVIRONMENT=production` (without it the app treats itself as development).
- `SECRET_KEY` - strong, 32+ characters, unique, different from every dev key.
- `SECURE_COOKIES=true` (default is false; cookies must be Secure behind HTTPS).
- `TRUSTED_PROXIES` - the address(es) of the reverse proxy in front of the portal (Traefik in Dokploy), so client IPs in audit and sign-in logs are real and X-Forwarded-For from outsiders is ignored. Empty means no proxy is trusted.
- `DOMAIN_EMAIL` - the company e-mail domain (empty allows ALL domains to sign in).
- `AZURE_CLIENT_ID`, `AZURE_TENANT_ID` - already required for sign-in.
- `AZURE_SSO_CLIENT_IDS` (NEW) - comma-separated client id(s) allowed to present tokens, including the Android app client id. `verify:` this setting is added by another session in `backend/app/core/config.py`; it was not in the config when this runbook was written, so set it when that change is deployed.
- `PORTAL_ADMIN_EMAIL` - the single portal admin.
- `DATABASE_URL` (and `MIGRATION_DATABASE_URL` once the section 2 entrypoint change exists).
- `FRONTEND_URL`, `ALLOWED_ORIGINS` - the https portal origin only.
- In the app (not env): every store has its Plant set (list the stores with no plant and fix each), and approval workflows are ON for every document type that needs one (check that none is disabled temporarily).

After changing env: redeploy once, confirm the sign-in page loads, sign in and test one approval.

---

## Docker note (INF-2, for information)

The Dockerfile now takes Node from a pinned `node:22-slim` stage instead of piping the NodeSource script into bash, and all base images are pinned by digest (read from the public Docker Hub registry). Pinned images no longer get automatic security fixes: set a monthly reminder (or Renovate or Dependabot for Docker) to refresh the digests. Python requirements are still unhashed (`pip-compile --generate-hashes` plus `pip install --require-hashes` is the remaining part of INF-2, a backend-owned change).

## Desktop shell note (INF-3)

Packaged desktop builds ignore the `PORTAL_URL` environment variable and only allow navigation to the portal, Microsoft sign-in and the bundled `offline.html`. Rebuild and redistribute the desktop installer to get this.

---

## CSP strict scripts (nonce based) - switch, OFF by default

What it is: the strongest defence against XSS stealing the session. When ON, the browser runs only scripts that carry a fresh per-request secret (nonce); an injected `<script>` or inline handler does not run. The policy is built in `frontend/src/proxy.ts` (single source of truth; `next.config.ts` no longer sets a CSP).

Two modes, chosen by the server environment variable `CSP_ENFORCE_SCRIPTS` (read per request; restart or redeploy the container after changing it, no rebuild):
- Not set or anything but `true` (default): enforced header is only `frame-ancestors <Teams>; object-src 'self' blob:; base-uri 'self'; form-action 'self' https://login.microsoftonline.com;`. The strict script policy is sent as `Content-Security-Policy-Report-Only` (nothing blocked, violations only appear in the browser console).
- `true`: the strict policy is ENFORCED (`script-src 'self' 'nonce-...' 'strict-dynamic'` plus the same directives and `frame-ancestors`); no report-only header.

Always sent on page responses (both modes): `Strict-Transport-Security`, `X-Content-Type-Options: nosniff`, `Permissions-Policy: camera=(self), microphone=(), geolocation=(), payment=(), usb=()` (camera stays allowed because live photo capture uses it), `Referrer-Policy`. No X-Frame-Options (Teams framing is controlled by frame-ancestors).

How to test before turning it on in production:
1. Default mode first: open the portal in the browser with DevTools Console open and click through login, dashboard, a PDF/attachment preview, photo capture, a form with a rich-text editor. Violations of the report-only policy show as "[Report Only] Refused to ..." lines. None expected for scripts; fix or report any before step 2.
2. On staging or a local run set `CSP_ENFORCE_SCRIPTS=true` and restart that server. Repeat step 1: there must be no red "Refused to execute inline script" / "Refused to load the script" errors and every page must still work (login, navigation, forms).
3. Open the portal inside Microsoft Teams desktop (the tab, and a Teams SSO sign-in) and Teams web; check the same (Teams desktop: Ctrl+Shift+Alt+I opens DevTools). Sign-in must complete without a second login prompt.
4. Open the Android app and the desktop shell; they load the same site, confirm login and one page work.
5. Only then set `CSP_ENFORCE_SCRIPTS=true` in Dokploy (Environment tab), redeploy, repeat the Teams check once on production. To roll back: remove the variable (or set `false`) and redeploy.

Check the header from a terminal: `curl -sI https://<portal>/login | grep -i content-security` (the nonce changes on every request).

Known limits: pages render per request (needed for nonces); the Teams JS SDK is bundled in our own scripts (no CDN script); style-src stays permissive because the app uses inline styles everywhere (styles are not the session-theft vector).

Implementation note (CSP strict scripts): in default mode the always-enforced directives come from `frontend/next.config.ts` (`ENFORCED_CSP`) and the proxy sends only the report-only strict policy; in strict mode the proxy sends the full policy (it includes the same directives). Reason: Next copies the proxy's response headers onto the request and reads the nonce from `Content-Security-Policy` first, so a nonce-less enforced header from the proxy would stop Next putting the nonce on its own scripts. If you change the Teams frame-ancestors list, change it in BOTH files.
