# Findings - review wave 2026-11-23

| # | Sev | Raised by | Finding | Decision / status |
|---|---|---|---|---|
| 1 | Critical (release) | reviewer | Migration c7a4e2d9b6f1 chains on another session's uncommitted b7e2d4a9c1f3 (p2p) | Release gate: ship together or after it; re-check `alembic heads` before push |
| 2 | High | security H1 | Merge moves Finance rows with CRM permission only | Fix: source with finance/sales rows also needs Finance (Accounts) edit permission |
| 3 | High | reviewer 2 | Cleanup O(n^2) slow (17 s at 1500 orgs) | Fix: norm_key once + buckets |
| 4 | Medium | security M1 | Merge 500 returns raw DB text | Fix: logged + business text + ref |
| 5 | Medium | security M2 | Merge creates unit/contact without those feature rights | Fix: feature checks |
| 6 | Medium | reviewer 3, security L1 | unit_master_key creates units without Units right; inactive bypass | Fix: Units create needed; new-unit hits only for them; inactive refused; audit |
| 7 | Medium | reviewer 4 | Units tab counts unscoped vs list | Fix: scoped display counts |
| 8 | Medium | QA F1, reviewer 5 | Cleanup list not data-scoped | Fix: rows scoped, matching on all |
| 9 | Medium | QA F2 | Cleanup rule misses/wrong on owner names | Fix listed rules; owner reviews dry-run before any production Apply (M6) |
| 10 | Low | security L2 | Sales/finance counts visible to CRM-only users | Fix: gated / rolled up |
| 11 | Low | security L3 | Unbounded q/name | Fix: max_length 100, 6 tokens |
| 12 | Low | security L4 | Formula injection in export new columns | Fix: apostrophe guard on new columns |
| 13 | Low | security L5 | Insert racing merge lands on merged source | Accepted: sweep re-merge repairs it |
| 14 | Low | QA F3 | organization_merged not register_direct | Accepted: bell-only to actor (R11); shared registry not touched |
| 15 | Low | QA F4 | merge-as-unit blank-fills text | Fix: overwrite like create/edit |
| 16 | Low | QA F5 | lookup label spelling differs | Fix |
| 17 | Low | reviewer 6 | invalid ?org/?unit link shows full list | Fix (frontend) |
| 18 | Low | reviewer 7 | Units chip not toggling | Fix (frontend) |
| 19 | Low | reviewer 9 | no unit-name similar warning | Fix (frontend, client-side) |
| 20 | Low | reviewer 10 | downgrade FK name fixed | Fix: inspector |
| 21 | Low | reviewer 8/11 | spec text stale (contact fold, master tables, merge log) | architecture.md R1-R8 wins; noted |
| 22 | Info | QA, reviewer | NOT SEEN LIVE (no Playwright in agent sessions) | Open - needs live check before push |
