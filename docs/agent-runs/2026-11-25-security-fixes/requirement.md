# Security fixes from the 2026-11-25 review

Source: SECURITY_REPORT / SECURITY_SCORECARD (2026-11-25, kept outside git).
Owner order: fix every finding one by one. Phase 1 = the 6 High findings.

## Phase 1 (High)
| ID | Fix | Owner |
|---|---|---|
| AUTH-1 | Teams/mobile SSO: exact audience set, not suffix match | Manager (done) |
| FIN-1 | Payment run lines snapshot beneficiary bank details at submit; bank file uses the snapshot and refuses if the vendor's bank changed | database-agent + backend-agent |
| INP-1 | Rich-text value sanitised on load (frontend) and on save (CRM activity schema) | frontend-agent + backend-agent |
| AZB-1 | PO open-items / export / history apply Procurement scope | backend-agent |
| AZA-3 | Price book reads gated by the Pricing feature, amounts masked without Prices view, edits audited | backend-agent |
| SEC-1 / DEP-1 / DEP-2 | Upgrade next, axios, python-multipart, pypdf | frontend-agent / Manager |

## Decisions taken (owner did not answer; ERP-standard recommendation)
- AZA-3: price book visible only with the Pricing tick (not every CRM/Service user).
- Vendor bank change: Phase 1 = snapshot at submit + refuse bank file on mismatch (closes diversion). Partner approval of bank changes = Phase 3.
- Push: one push per phase, after the owner's yes.
- Migration chained on local head b7e2d4a9c1f3 (another session's uncommitted file); re-check chain before push.

## Phase 2 (data scope, started after owner's "karo")
| Agent | Findings |
|---|---|
| Org | AZA-1, AZA-2, AZC-4 |
| HR/Users | AZA-4, AZA-5, AZA-6, AZA-7 |
| P2P pricing | AZB-2, AZB-6, /resolve (Phase 1 review Low) |
| Stock/plant | AZB-3, AZB-4, AZB-5, AZB-7, AZB-8 |
| Edit scope + CRM import | AZC-6, FIN-4 |
Push: none yet. Owner's answer on Phase 1 push option (a/b/c) still pending.

## Phase 3 (owner: "please fix all security issues", 2026-11-26)
Source: SECURITY_REPORT_2026-11-26.md (repo root, untracked). Agents:
| Agent | Findings |
|---|---|
| A-db | FIN-11 vendor pending bank change columns (one migration on e3a9c5d7b1f2) |
| A Finance | FIN-11, FIN-13, BIZ-3/4/5/6/8/9/11, FIN-10, NUM-1, INP-2 accounts files, LOG-2 receivables |
| B P2P/Store/Quality/Prod | BIZ-1, BIZ-7, BIZ-10 (PO only), FIN-7, P2P-N2, AZB-2r/8q/9/10/11/12/13/15, LOG-2 production |
| C Eng/HR/CRM/Org | AZC-1/2/3/8, AZA-8/9/10/12 |
| D Auth/logging | AUTH-2/3/4/5/6/7/9/10/11, SEC-9, SEC-IP, LOG-1/3/6, LOG-2 auth |
| E Input/files/config | INP-2 (non-accounts), INP-3 (mom_pdf + trustedHosts), INP-5/6/7/8/9, CFG-1/2/3, FILE-1, LOG-2 rest, LOG-4 |
| F Infra | INF-2 Dockerfile, INF-3 desktop, ops runbook for LOG-5/SEC-B/SEC-8/SEC-HIST-2 |
| later | DEP-5 FastAPI/Starlette upgrade after the wave (full-suite run) |
Not touched (other sessions' files): BIZ-10 PR PATCH (p2p_requests.py), AZB-14 issue slip (iso_registers.py), P2P-N1 (pr_notify_people.py), INF-1 (.github/ci.yml), SEC-2 (.gitignore). SEC-K key separation skipped (would break live links/sessions).

## Phase 4 (owner: "enhance security", 2026-11-27) - no migrations (other session's head a5c7e9b1d3f6 is uncommitted)
| Agent | Work |
|---|---|
| A | python-jose -> PyJWT (removes python-jose/ecdsa advisories); per-purpose derived signing keys with legacy-verify grace (SEC-K) |
| B | Security alerts to admin + Partners (bell+Teams): role/permission/admin changes, vendor bank change requested/approved, dept/plant head + plant assignment changes, workflow switched off/edited; ECN raiser cannot mark implemented |
| C | CSP script-src nonce via Next proxy, behind CSP_ENFORCE_SCRIPTS flag (default off = report-only with nonce); owner tests in Teams then flips |
Skipped: share-link revocation + CRM id columns (need migrations), requirements hash lock (deploy risk), quality picker (shared lookup).

## Phase 5 (owner: "every gate locked, full security", 2026-11-27)
Inventory (FastAPI 0.165 routes incl. _IncludedRouter): 2144 routes = 1876 permission-gated, 252 login-only (deps), 16 public (all intentional: auth flow, approval email token, share token, health, retired /sales).
Script: scratchpad routes_inv.py (copied into the guard test later).
Agents: G1 PM/projects; G2 core+main+organization login-only; G3 accounts/store/production/crm + free p2p files; G4 review-only P2P files owned by another session; G5 mass-assignment sweep.
Then Manager adds a permanent route-gate test (every route = permission dep OR allowlisted public/self-service with reason).

## Phase 6 (owner: "fix all security issues first", 2026-11-27)
Owner decisions:
- Orphaned RFQ CC / Send to Accounts / PO desk work (migration a5c7e9b1d3f6 + p2p files, last edited 2026-11-26 by a finished session) ships together with these fixes.
- CRM stage: "whoever created it can change anything" - keep as is (Edit scope decides; Stage tick stays an optional extra). No stage enforcement change.
- Share-link revoke: not now.
Agents: P2P 9 KNOWN-GAPs (small anchored edits in the orphaned files); CRM id columns migration (on a5c7e9b1d3f6) + id-based scope wiring.
