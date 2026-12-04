# Findings — HR Org Chart (2026-12-04)

## Security review (security-agent) — no Critical / High
| ID | Sev | Finding | Status |
|---|---|---|---|
| M-1 | Medium | Workflow stage conditions matching nobody → engine auto-approved and applied the change | Fixed: `_ensure_approvable` refuses before submit; non-pending after submit rolls back; tests |
| M-2 | Medium | Position grade / notes / holder reason / past holders visible to every viewer | Fixed: dropped unless `hr:org_chart:edit`; test |
| M-3 | Medium | Request detail skipped the reporting_changes view tick | Fixed: parties or (feature view + scope), else 404; test |
| L-1 | Low | Proposer/subject exclusion depended on workflow flag | Fixed: hard 403 in `_validate_decision` |
| L-2 | Low | New manager could approve | Fixed: excluded + refused |
| L-3 | Low | Resubmit with new target carried old approvals | Fixed: full re-approval |
| L-4 | Low | Listener DB read could poison caller transaction | Fixed: attribute history + savepoint |
| L-5 | Low | Snapshot job put raw exception text in bell/audit | Fixed: plain message, full error to server log |
| L-6 | Low | Position delete skipped ensure_can_delete | Fixed; test |
| L-7 | Low | Free-text fields unbounded | Fixed: max_length 2000; test |
| L-8 | Low | Export photo fetch with credentials to any URL | Fixed: same-origin / data: only |

## Code review (reviewer-agent)
| ID | Sev | Finding | Status |
|---|---|---|---|
| C1 | Critical | List endpoints `{items,total}` treated as arrays → pages crashed | Fixed (client unwraps) |
| C2 | Critical | Field-name mismatches (changes, positions, departments, snapshots, preview) | Fixed (types regenerated from backend schemas) |
| H1 | High | endHolder/approve/cancel posted without body → 422 | Fixed |
| H2 | High | "Create from people" created HR records for accounts without one | Fixed: skipped with reason; subject/holder refusal |
| H3 | High | No resubmit UI for returned requests | Fixed: "Change and resubmit" |
| M1 | Medium | Manager without HR record flattened the team as "manager left" | Fixed: walk up to nearest on-chart manager; `manager_not_in_hr` flag + badge |
| M2 | Medium | `reporting_change_enabled` unused in UI | Fixed: drag off + banner |
| M3 | Medium | Requests capped at 100, ascending | Fixed: desc + paging |
| M4 | Medium | Approve-only users got 403 on list | Fixed: tab gated on feature view; approvers via My Approvals |
| M5 | Medium | UTC dates shown as local | Fixed: as_of_date + Asia/Kolkata |
| L1–L11 | Low | misc (docstring, change type, labels, guards, duplicate gear) | Fixed except L1 (kept `close_assignments_on_exit` for Lifecycle follow-up), L9 (accepted), L10 (tours for sub-pages not written) |

## Manager fixes
- Edges invisible when zoomed out → darker stroke, non-scaling, arrowheads.
- include_workers/include_contract contract mismatch → client maps contract toggle to include_contract.
- Owner rule (2026-12-04): only HR records + Partners on the chart.

## Open / not done
- NOT SEEN LIVE by any agent (no Playwright in reviewer session). Owner check required.
- Android app keeps the old list chart (follow-up).
- Lifecycle exit does not end position holdings (graph already treats exited holders as vacated).
- Go-live: switch on "Reporting change" workflow + give Partners the `hr:org_chart:approve` tick.
- permission_registry.py contains another session's hunk (Travel label) → stage org_chart hunk only.
