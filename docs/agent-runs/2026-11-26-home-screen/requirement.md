# Home screen redesign - Phase 1

Date: 2026-11-26. Size: M (frontend home + one backend summary endpoint, no migration).

## Requirement (owner, in chat)
Home screen today is only an app launcher; the bell lives inside module navs, so a user
must open a module to see notifications. Phase 1 agreed with the owner:

1. Header: greeting + date on one line, bell + profile on the right (no gear - home has no settings).
2. KPI strip: 3-5 cards decided by the user's role/permissions, every card clickable (opens the filtered list).
3. Two columns: left "Needs your action" (approvals waiting for me + my tasks, overdue first);
   right "Notifications" (latest unread, View all).
4. Your applications: compact cards (icon + name + one line).
5. Coming soon: collapsed as today.

Backend: one scoped `home/summary` endpoint; sections the user cannot see are absent (never "0").

## Rejected from the mockup
Train banner, generic "Projects vs Requests" chart, Settings in sidebar, links to non-live modules, fake numbers.

## Phase 2 (not in this run)
Alerts card, recent activity.

## Core-flow position
Cross-module entry point; reads only, writes nothing.
