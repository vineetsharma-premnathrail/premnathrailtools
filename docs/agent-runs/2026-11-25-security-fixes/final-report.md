# Security fixes 2026-11-25..26 - final report

Status: built and verified locally. NOT committed, NOT pushed.

## Checks (2026-11-26, final)
- Backend full suite: 3754 passed, 49 xfailed, 0 failed (20m53s)
- ruff F821 --target-version py312: clean; alembic heads: f4b8d2a6c0e1 (single)
- Frontend: tsc 0 errors; npm run test:ui 0 errors; npm audit --omit=dev 0
- pip-audit: fastapi 0.165.0 / starlette 1.10.0 / anyio 4.16.0 / cryptography 50.0.2 clean; python-jose 3.4.0 + ecdsa still flagged (Low, move to PyJWT later)

## Phases
- Phase 1: 6 High (AUTH-1, FIN-1, INP-1, AZB-1, AZA-3, SEC-1/DEP-1/2)
- Phase 2: 12 authz Medium + review fixes (incl. strip_prices H-1 regression)
- Phase 3: 24 Medium + ~40 Low from SECURITY_REPORT_2026-11-26.md, DEP-5 FastAPI/Starlette, review fixes (N1-N9, H1, H2, M1, L1)
- SEC-HIST-2 closed (owner rotated password; old port unreachable)

## Migrations (chain)
d4e8b2f6a1c9 (committed) -> b7e2d4a9c1f3 (OTHER SESSION, untracked) -> e3a9c5d7b1f2 (FIN-1) -> f4b8d2a6c0e1 (FIN-11)
=> must ship after/with b7e2d4a9c1f3.

## Still open (not fixed here)
- Other sessions' files: BIZ-10 PR PATCH (p2p_requests.py), AZB-14 issue-slip PDF escaping (iso_registers.py), P2P-N1 notify audit (pr_notify_people.py), INF-1 CI (.github), SEC-2 .gitignore
- CFG-1 script-src still Report-Only (needs nonce + live Teams test)
- AUTH-9 token in sessionStorage (owner "never re-login" rule) - XSS-readable
- LOG-1 share links not revocable (no jti); SEC-K one key for 5 token kinds
- AZA-9 Tender/followup/activity still name-matched (needs id columns + migration)
- Quality project picker unscoped (shared "exists" lookup)
- ECN "implemented" by raiser (change_notices.py)
- Owner/ops: SEC-8 release keystore, LOG-5 DB roles, SEC-B backup key, Entra hardening (ops-actions.md)

## Rollout needs (owner)
- Plant set on every store; Design team + R&D head set; at least one role with explicit accounts:vendors.bank_details:edit grant (approver)
- Submitted/approved payment runs before deploy must be rebuilt
- Quality roles may need Projects scope; Production planners need Projects scope for machines
- TRUSTED_PROXIES lists every proxy hop; FRONTEND_URL host = Teams App ID URI host
- Dockerfile untested (no docker locally) -> push separately
- Restart local dev servers (FastAPI 0.165 / Next 16.4.6)

## Phase 4 (2026-11-27) - built, NOT pushed
- python-jose -> PyJWT 2.13 (python-jose + ecdsa advisories gone); per-purpose derived signing keys; legacy raw-key tokens accepted until LEGACY_KEY_ACCEPT_UNTIL (set to push date + 8 days at push time)
- Security alerts (kind "security", always bell+Teams to admin + Partners, cannot be silenced, 10-min coalescing): role/permission/scope/plant/flag changes, notification settings for security alerts, vendor bank (create/request/approve/reject), dept/plant heads + assignments, workflow weakening (stage/rule/conditions/four-eyes/escalation/off/reset), Design team/head, Company Partners
- ECN: raiser can't implement; admin no longer implements by being admin; UI actions follow the rule
- CSP nonce via frontend/src/proxy.ts; CSP_ENFORCE_SCRIPTS=true enforces script-src nonce+strict-dynamic (default report-only); pages now render per request
- Headers: HSTS/nosniff/Permissions-Policy on pages and on the API middleware's own early responses (prod already had them on normal responses)
- Checks: backend 3949 passed 0 failed (with other sessions' uncommitted work present); ruff F821 py312 clean; tsc 0; test:ui 0 errors
- Open: P2P approver-settings alerts (other session's files), Server: uvicorn header (entrypoint owned by other session), share-link revoke + CRM id columns (need migration), CSP strict mode needs owner's live Teams test

## Phase 5 (2026-11-27) - every gate locked - built, NOT pushed
- Route inventory: 2144 routes; every non-permission route (265) now has a reviewed class + reason in backend/app/tests/route_gate_allowlist.tsv
- Permanent guard: backend/app/tests/test_route_gates.py fails on any new route without a permission gate or a reviewed allowlist line (verified: a fake login-only route is caught); KNOWN-GAP count may only go down
- Gaps fixed: PM people lists (2) + project document delete; plant/department delete gated before lookup; settings write gate as dependency; receivables meta; ECN affected-orders scope; vendor-duplicates (PAN/GSTIN) to Vendors tab only; PR export PO value masked; CRM org credit limit/credit days/ledger only by Finance (mass assignment); electrical "Assign tester" rule
- Mass-assignment sweep: 190 update sites, 316 sensitive fields reviewed (docs/.../mass_assignment.tsv)
- KNOWN-GAP (9, P2P files owned by another session): invites quoted_price + split-proposal unmasked (Medium), issue-from-stock plant check (Medium), assign-buyer/send-to-procurement/close edit scope, quote file list feature check, vendors for-item/catalog fail-open price mask (Low) - see gates_p2p_review.tsv
- Owner decisions open: CRM inquiry stage via status + create at later stage; settings reads for accounts/erp stay app-level; /pm-ongoing participant-based (no matrix tick)

## Phase 6 (2026-11-27) - built, NOT pushed
- 9 P2P KNOWN-GAPs fixed (invites/split-proposal masking, issue-from-stock plant check, assign-buyer/send-to-procurement/close edit scope, quote files feature, vendor for-item/catalog fail-closed prices) + xlsx header formula guard; KNOWN_GAP_LIMIT = 0
- CRM scope by user id: migration b6d8f0a2c4e7 (on a5c7e9b1d3f6) adds tender bd_owner_id, inquiry followup_assigned_to_id, activity assigned_to_id with unique-name backfill; scope + writes use ids
- Guard test robust to test-only route mounts
- Checks: backend 4065 passed 0 failed; ruff F821 py312 clean; alembic single head b6d8f0a2c4e7; tsc 0; test:ui 0 errors 0 warnings
- Ships with orphaned RFQ CC / Send to Accounts / PO desk work (owner decision)
