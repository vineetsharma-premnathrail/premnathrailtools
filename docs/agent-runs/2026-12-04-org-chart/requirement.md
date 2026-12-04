# Requirement — Organization Chart (HR › Org Chart) rebuild

Date: 2026-12-04 · Size: L · Manager: main session

## In business words
Replace today's HR › Org Chart page with an interactive organisation-structure application driven by the HR
employee master: zoom / pan / expand / collapse hierarchy, employee cards (photo, name, designation, employee
count), a right-side profile panel, search, three views (Hierarchy, Department, Directory), a position master
with vacant positions, reporting changes proposed by drag-and-drop and applied only after approval, export to
PDF / PNG, a change log and historical snapshots.

Core-flow position: HR master data (people, reporting lines) that every approval in the core flow routes
through (Reports-to, department heads). Not a step of Customer → … → Finance itself.

## Owner decisions (asked up front, 2026-12-04)
| Question | Decision |
|---|---|
| Reporting change after drag-drop | **Approval first** — a reporting change request through the central approval engine; applied on approval; audited. |
| Who sees the chart | **Every employee** (no personal data on the chart); only HR sees edit tools. |
| Positions | **Full positions** — position master (title, department, plant, reports-to position, grade); each employee holds a position; empty position = Vacant card. |
| Snapshots | **Auto monthly (1st) + manual "Save snapshot"**; past snapshots viewable read-only. |

## Owner's design brief (summary)
- Premium enterprise UI: white / light grey background, glass-like cards, thin connector lines, 12–16 px radius,
  minimal shadows, smooth zoom / pan.
- Header: organisation name, FY, counts (employees, departments, levels).
- Features: interactive chart, employee cards, reporting lines, department view, search (employee / designation),
  open full employee profile, add position, reassign employee (change manager), export PDF / PNG, HR-controlled editing.
- Interactions: click card → right profile panel; double-click department → expand; drag-drop to propose reporting
  change; highlight direct + indirect reports; vacant positions; employee count per manager; historical snapshots.
- Tech the owner named: React Flow + ELK (or Dagre) on the frontend; FastAPI / SQLAlchemy / Alembic backend.
  Keep reporting relationships separate from department membership.
- Priority order: data model → hierarchy view → cards + drawer → department filter + search → HR edit + approval → export + snapshots.

## Constraints from memory
- Department "Reports to" = approval flow + task team; never couple to HR leave/claims (project_reporting_hierarchy).
- Partners = top approval; admin is not an approver; one approval workflow per doc type, approvers named in roles/settings.
- Settings = gear icon (NavSettingsGear); popups via portal, close only by Cancel/X; no native select; forms = FormSheet.
- Signed record links; real error messages; no SAP words; filters behind one FilterMenu; counts clickable.
- Feature-level permissions in Role & Permissions; matrix tick decides.
- Parallel sessions edit registries + alembic chain: re-read before edit; check heads first.

## Known blocker at launch
`alembic heads` fails: duplicate revision id `b3d9f1a7c5e2` (another session's HR travel migration). Not ours; owner informed.
