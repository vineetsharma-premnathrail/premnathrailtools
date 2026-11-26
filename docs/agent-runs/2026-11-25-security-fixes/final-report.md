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
