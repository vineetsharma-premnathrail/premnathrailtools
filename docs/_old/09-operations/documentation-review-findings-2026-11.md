---
doc_id: ERP-TRB-002
title: Documentation review findings and owner decisions (November 2026)
category: Troubleshooting
status: Draft
version: 1.0
owner: Vineet Sharma (Project Lead)
audience: Project Lead, product owner, module authors
last_verified: 2026-11-26
review_cycle: Weekly
---

# Documentation review findings and owner decisions (November 2026)

## 1. Purpose
Writing the documentation set meant reading each module against its old documents and the owner's recorded decisions. This page collects what that comparison found: where the code and the documents disagree, product gaps the writers noticed, and decisions only the owner can take. It is a working list; items move to the [known issues register](troubleshooting-and-known-issues.md) or to an ADR once decided.

Source: the module and cross-cutting authors' reports of 2026-11-25 and 2026-11-26. Every item below was seen in the code by the author; items marked `verify:` still need a second check.

## 2. Decisions needed from the owner
| # | Decision | Where it matters | Writer's proposal |
|---|---|---|---|
| D1 | Approval workflows start OFF (owner, 2026-11-07). With a workflow off, submit approves at once and the maker is recorded as approver. Keep for money and stock documents, or switch those on? | Finance, Procurement, Store, Design, Hydraulic, Electrical | Switch on at least journals, payments, PO, stock adjustment and Design release; keep optional ones off |
| D2 | Recovery targets (RPO, RTO) | [Disaster recovery](disaster-recovery.md) | RPO 24 h; RTO 8 h database loss, 4 h host loss, 24 h full loss |
| D3 | Commit `.github/workflows/ci.yml` and decide whether autodeploy is switched off so CI becomes a real gate | [CI/CD](../07-deployment/ci-cd.md) | Commit and gate |
| D4 | Retention and erasure policy, breach procedure and privacy notice (DPDP Act 2023) | [Data protection](../14-audit-compliance/data-protection.md), [Data lifecycle](../03-database/data-lifecycle-and-retention.md) | Define retention per data class; confirm with counsel |
| D5 | Field-level encryption for PAN, UAN, ESIC and bank numbers | Data protection | Decide after the retention policy |
| D6 | Names for backup key custodians, backup operator and recovery roles | [Key custody](../07-deployment/backup-key-custody-and-restore-test.md) | Project Lead and one deputy |
| D7 | Engineering, Electrical and Hydraulic re-scope plans: continue or freeze. The Engineering module does not exist in code | `02-modules/engineering`, `electrical`, `hydraulic` | Freeze until the owner confirms |
| D8 | Run UAT on production (there is no staging)? Who keeps the defect register and signed UAT records? | [UAT](../08-testing/uat.md) | Name a UAT owner |
| D9 | Hydraulic and electrical self-approval defaults and PR self-approval (waived 2026-09-30) | Approval types | Review each; turn off where four-eyes is wanted |
| D10 | Scrap and disposal issue without an approver (owner, 2026-11-14) | Store | Approval above a value limit |
| D11 | May plant HR print statutory registers of other plants? | HR | Restrict to own plant unless organisation scope |
| D12 | Sales-order links remain in work orders although the Sales module was retired | Maintenance, Production | Remove or keep as history |

## 3. Code versus documents (things that were documented wrongly before)
| Area | Old statement | Code today |
|---|---|---|
| Users and clients | Under 150 users; desktop and mobile as future | About 200 users; Windows app (`desktop/`) and Android app (`mobile/`) exist |
| Security | 24 h session, no refresh rotation, API keys, Teams replay protection | 15-minute tokens with 30-day rotating refresh, app lock, no replay check (owner, 2026-10-27) |
| Procurement approvers | Fixed in Settings | Approval-engine workflows; Settings only seed them (since 2026-10-08) |
| Buyer per line by item category | Live | Switched off (`BUYER_BY_CATEGORY_ENABLED = False`, 2026-11-18) |
| Store item code | `TYPE-CATEGORY-NNNN` | One global number series |
| Store transfers | Single step | Four steps with in-transit and a Word transfer note |
| Sales orders | Created from inquiries and tenders | Module retired 2026-10-30; routes return 410; orders start in Project Management |
| CRM inquiry stages | 15 | 6 (tenders: 12) |
| Design | 5 tabs, admin stand-in | 10 tabs; admin has no exemption; ECR first, then ECN |
| R&D | "Return to BD" | Removed 2026-10-30; stale `rnd_returned` event entries remain |
| Maintenance | Admin can confirm a repair for the requester; four priority levels; AMC, permits, readings are stubs | Refused for admins; Standard or Urgent; all built |
| Service | Machine register under Service; SLA, contracts, billing not built | Register is under Project Management > All Projects; SLA built; contracts and SR billing built but flags are off |
| Projects | Standalone | Linked to Finance budget, R&D tasks and the machine |
| HR | Directory only; no Finance link | Full module; approved claims post to Finance |
| Hydraulic | Ten tabs with service chain | Maintenance, Service Records and Spare Parts tabs removed (writes return 410) |
| Test count | 259 tests, no Playwright | 3,355 test functions (generated inventory); Playwright layout specs |
| Deployment | No CI workflow; Nginx | A workflow file exists but is uncommitted; Traefik on Dokploy |
| Entrypoint | Migrations only | Database check before migrations (refuses an empty database), admin set-up after |
| Root `README.md` | `migrations/`, Python 3.14+, Node 24+, Postgres 18+ | `backend/alembic`, image Python 3.12, Node 22 |

## 4. Product and code gaps noticed by the writers
| Area | Gap |
|---|---|
| Security | The security review themes are open; some fixes are in uncommitted work of another session. Re-run the review after they land |
| Procurement | `_check_can_issue` needs a `store_manager` row in `p2p_request_approvals` and no code writes it: new requisitions can be issued from stock by an admin only |
| Procurement | PR form lets a line be typed by hand with no `store_item_id` (owner, 2026-11-18); Store links it at GRN |
| Finance | Credit is enforced only at Store dispatch, not at sales-order confirmation as the settings text says; the payment-run bank file is a generic CSV; no Finance scheduled job exists, so `guarantee_expiring` and `promise_broken` triggers are unconfirmed |
| Projects | A new project stays in Planning; only the old WBS path sets Active. The Prototype versus Project choice (2026-10-30) is not in the form |
| Quality | Hidden Quality screens still have live server routes; the Role editor lists not-live tabs |
| CRM | `products/pricing.py` shows "(Sales › Products)" in an error; `mark_won` has no caller; `below_min` has no enforcing caller |
| Service | Commit `c69faee2` says an SR can be raised at any stage, but `require_serviceable` still refuses machines before Dispatched |
| Hydraulic | Dashboard still computes retired maintenance and spares figures; `documents.py` still accepts the retired `service_record` entity |
| Maintenance | `maintenance_pm_scheduler` is marked not safe to re-run although the code is idempotent |
| Scheduler | Six jobs have no Monitor label (`hr_lifecycle_apply`, `gauge_calibration_reminders`, `erp_sla_reminders`, `accounts_bank_guarantee_reminders`, `erp_contract_scheduler`, `accounts_collection_reminders`) |
| Platform | `REDIS_URL` has no effect (no `redis` package); rate limits are in memory and reset on restart; sign-in state is in memory (breaks with more than one worker); `TEAMS_APP_ID` and `PORTAL_URL` are hard-coded in `utils/notifications.py`; the Teams alert link opens the dashboard, not the record |
| Errors | `extractErrorMessages` default ("Something went wrong") and the sign-in fallback break the real-error rule; "Bad request." and SharePoint "not configured" give no reason or fix; the mobile app hides 5xx text; `/health` does not check the database; `SecurityErrorHandler` is not wired |
| Accessibility | About 255 clickable `span`/`div` elements; no skip link; contrast of white on orange about 2.6:1; ImportDialog, ErrorRecoveryDialog and AppLock lack a focus trap |
| Documents | Calculator reports and Design files are not managed Word documents; the Word menu says "Edit in Word" while the rule says "Save & Edit in Word" |
| Data | `audit_logs.retention_date` is never set; no retention or purge for notifications, sessions, approvals or audit; `audit_logs` has no index on (entity type, entity id); the recycle bin shows "10 days" but no job purges |
| Tooling | `ruff` is not in the virtualenv or any config although the release rule requires it |
| Housekeeping | `teams-app/HOW_TO_PACKAGE.md` shows manifest 1.0.0 (actual 1.7.0) with identifiers in plain text; `mobile/README.md` is the Flutter default; `docs/module-guides/02-sales.docx` describes a removed module |

## 5. Memory and skill notes that look stale
These live outside the documentation set and are for the owner to confirm; they were not edited.
- Memory "Procurement redesign" (approvers fixed in Settings) and "PR line buyers" (buyer by category live).
- Memory `reference_production_deploy` (feature work on a branch) is replaced by "Always push to main".
- Skills quote Next 16.2.11 (package.json has 16.4.6), about 236 tests (the repository now has more than 330 test files), and say there is no repository `CLAUDE.md` (one exists).
- `useRequireApp` type lists 15 keys without `sales` and `products`, while the frontend skill says it accepts them.

## 6. Documentation work still open
| Item | Note |
|---|---|
| `07-deployment/backup-restore.md` | Has uncommitted edits from another session and no document header; left untouched. Add the header after that work is committed |
| Statuses | Every new document is `Draft`. The owner or a reviewer moves a document to `Current` after checking its facts |
| `verify:` points | About 735 across the set; each document lists its own under "Open points" |
| Deprecated files | 16 old files were marked `Deprecated` with a pointer; delete them in a later cleanup once nobody links to them |
| Screenshots | The user manual uses `[Screenshot: ...]` placeholders |
| Backup status | Backup installed and first restore test passed on 2026-11-26 (owner note); the documents were updated. Still open: monthly restore test, key copy in the password manager, full recovery rehearsal, RTO and RPO (D2, D6) |

## Open points
- verify: owner decisions D1 to D12 recorded in an ADR or the module documents once taken.
- verify: items in section 4 either fixed, moved to the known issues register, or accepted.

## Related documents
- [Troubleshooting and known issues](troubleshooting-and-known-issues.md) · [Weekly documentation update](weekly-documentation-update.md) · [Documentation standard](../DOCUMENT_CONTROL.md) · [Documentation index](../INDEX.md)
