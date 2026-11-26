# Phase 1 findings (review wave)

Reviewers: security-agent, reviewer-agent. No Critical/High in code.

| Finding | Severity | Status |
|---|---|---|
| Migration e3a9c5d7b1f2 chained on other session's uncommitted b7e2d4a9c1f3 | High (release) | OPEN - must ship together or re-chain at push |
| package-lock.json must ship with package.json | High (release) | Will stage both |
| Bank file refused on re-download after vendor edit | Medium | Fixed - file written from snapshot, no live compare |
| Approver doesn't see frozen bank account; bank change before submit not four-eyes | Medium | Phase 3 (bank-change approval + show masked account on run) |
| Price book: pricing/prices features inherit Products tab View until customised | Medium | Kept (project rule: tick decides, inherit until customised). Owner to customise roles |
| Bulk import skipped rich-text cleaner | Low | Fixed |
| Loopback/testserver audiences in prod | Low | Fixed (dropped when environment=production) |
| Array aud -> 500 | Low | Fixed (401) |
| Backfill blessed today's details for submitted/approved runs | Low | Fixed (executed only) |
| Edit form with masked amounts | Low | Fixed (hideAmounts no longer product-page only) |
| "ask admin to restore snapshot" wording | Low | Fixed |
| /resolve any customer for quotation users | Low | Open - Phase 2 (no web caller) |

## Phase 2 follow-ups noted by builders
- Production work-order _get_or_404 has no ensure_in_scope (writes not record-scoped) - review in Phase 4/5.
- Production lookups vendors / job-work-challans / design-documents unscoped - Low, later.
- Reorder on_order figures company-wide (P2P docs carry no plant) - existing behaviour.
- Plant assignment of OTHER users does not require roles:data_access edit (would break Branches/Users editors) - owner decision later.

## Phase 2 review wave (security-agent + reviewer-agent)
| Finding | Severity | Status |
|---|---|---|
| H-1 strip_prices shadowed `fields` (nested line prices leaked, other fields blanked) | High (introduced by Phase 2) | Fixed by Manager + regression test |
| M-1 department add/remove member self / head pulls people in | Medium | Fixed |
| M-2 HR employees/org_assignments/lifecycle let caller become reporting manager | Medium | Fixed (ensure_not_self_manager) |
| M-3 credit position for any open SO id | Medium | Fixed (order must be reachable by caller) |
| M-4 for-item / item-overview unscoped | Medium | Fixed (price_history scoped in query; RFQ quotes too) |
| M-5 store manager self / doc-type approver self | Medium | Fixed |
| L-1 narrow HR scope sees whole plant registers | Low | Fixed |
| L-2 workflow check missed partner/director/user_flag, conditions | Low | Fixed |
| L-4 production challan / design-doc lookups unscoped | Low | Fixed |
| L-5 HR register xlsx formula injection | Low | Fixed |
| L-3 some R&D task/requirement/tech-offer routes no ensure_can_change (creator/reviewer checks exist) | Low | Open |
| Edit scope default="organization" in design/electrical/hydraulic/rnd (unset role = old behaviour) | Decision | Accepted |
| Production/maintenance 403 when store/user has no plant | Rollout risk | Set plants on all stores before release |
| Design hardcoded creator-only edit rules (vs owner rule) | Follow-up | Open |

## SEC-HIST-2 (DB password in commit f9faebfb) - CLOSED 2026-11-26
Owner rotated the password. Manager test: old host port timed out from this machine (closed/firewalled); old login could not be attempted. Owner may confirm with `ufw status` on the server.

## Phase 3 review wave (security-agent + reviewer-agent)
| Finding | Sev | Status |
|---|---|---|
| N1 approver may approve a re-edited pending bank change | Medium | Sent to Finance agent (version check + row lock) |
| N2 Dockerfile curl\|bash still present | Medium | Fixed (lines removed; build untested - no docker) |
| H1 enforced object-src 'none' breaks PDF <embed>/<object> previews | High (functional) | Fixed by Manager: object-src 'self' blob: |
| H2 production/quality pickers unscoped vs scoped save | High (functional) | Sent to P2P/Store agent |
| M1 journal reversal impossible when Journal workflow OFF | Medium | Sent to Finance agent (direct reversal when OFF) |
| N3 XFF first-entry trust | Low/Med | Sent to Auth agent |
| N4 refresh reuse logs out all devices | Low | Sent to Auth agent |
| N5/N6/FILE-1/LOG-2 leftovers, INP-5 callers | Low | Sent to Input agent (reviewer found all 42 SharePoint callers store returned path) |
| N7/N8/L1 | Low | Sent to Finance agent |
| M2 Design team / R&D head must be set in prod (fail-closed) | Rollout | Owner action |
| M3 submitted/approved payment runs before deploy must be rebuilt | Rollout | Owner action |
| M4 migration chain depends on other session's b7e2d4a9c1f3 | Release | Push order |
| M5 / L6 one-person teams blocked by four-eyes | Accepted (intended) |
| BIZ-5 default limit 0 | Accepted: uploader != booker gives four-eyes |
