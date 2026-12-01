---
doc_id: ERP-UX-004
title: Navigation and information architecture
category: UX
status: Draft
version: 1.0
owner: Vineet Sharma (Project Lead)
audience: Developers, designers, administrators, documentation writers
last_verified: 2026-11-25
review_cycle: Monthly
---

# Navigation and information architecture

## 1. Purpose
Describes how the portal is organised (module, tab, record) and who sees what. Tab names and ids come from `frontend/src/components/*/…Nav.tsx`, the sidebar from `components/Sidebar.tsx`, and permissions from [../12-reference/permissions.md](../12-reference/permissions.md) (generated; not copied here).

## 2. Structure
Sidebar (module) > module tab row > list page > record page (sub-tabs and sections) > popup actions. The permission model mirrors it: module > tab > feature (sub-tab, section, sensitive field, action) > action. The Role editor shows exactly the modules that exist in the UI; there are no phantom modules (owner decision 2026-10-19).

Position in the core business flow: Customer > BD > R&D > Design/EHP > BOM > Store/Purchase > Production > QC > Dispatch > Commissioning > Machine > Service > Finance. A screen should make its upstream source and next step obvious through signed links.

## 3. Sidebar
| Entry (as shown) | Shown when | Place in flow |
|---|---|---|
| Dashboard | Always | Home |
| My Approvals | The user is an approver in some workflow (`is_approver` from the sign-in profile) | All |
| Service Module | App `erp` assigned | Service |
| R&D | App `rnd` | R&D |
| CRM | App `crm` | Customer, BD |
| Procurement | App `p2p` | Store/Purchase |
| Store & Inventory | App `store` | Store/Purchase |
| Quality | App `quality` (only incoming inspection is live) | QC |
| Project Management | App `projects` | Cross-module |
| Finance & Accounting | App `accounts` | Finance |
| Organization | Admin, or any `organization:<tab>:view` permission | Platform |
| UPCOMING (folded): Production, Maintenance, Electrical, Hydraulic & Pneumatic, HR & Admin, Design | App assigned (Maintenance also for Production users) | Production, Design/EHP, Service |

Also in the sidebar: Send Feedback, What's New (Updates), the profile row. On a phone the sidebar is a slide-in menu opened with "Open menu".

Admins see every module in the Role editor; day-to-day access comes from roles (see the admin manual). The owner's live-module list is dated 2026-11-05 and 2026-11-06 (memory "Live modules only"): do not link to or break flows with upcoming modules.

## 4. Tabs by module (as in code)
| Module | Tabs in the tab row | Gear |
|---|---|---|
| Organization | Info, Branches, Department, Users, Role & Permissions, Approval Workflows, Delegations, Security & Sessions, Audit Logs, Access Reviews, Access Risk (SoD), System Monitor, Cockpit, Mobile App (admin only) | None |
| Service Module | Dashboard, Service Requests, Contracts, Reports, Recycle Bin | Service settings |
| CRM | Dashboard, Customer Organizations, Inquiries & Tenders, Products, Knowledge Hub, Reports | CRM settings |
| R&D | Dashboard, Requirements, R&D Tasks, Prototype / Research, Documents, Engineering Tools | Settings |
| Procurement | Purchase Requisitions, My Lines, Vendors, R.F.Q, Purchase Orders, Item Rates, M.I.S Report | Purchase settings |
| Store & Inventory | Three groups: Inventory (Item Master, Stock, Batches, Bins, Serial Nos., Movements, Adjustments, Reorder, Physical Count), Inward (GRN & Quality check, Before PO, Returns), Outward (Issues, Job Work, Transfers, Reservations) | Store settings |
| Quality (live) | Dashboard, My Inspections, Incoming Inspection, Masters, Reports | Quality settings |
| Project Management | Dashboard, All Projects, Department Board, Department Work, My Tasks | `verify:` |
| Finance & Accounting | Masters, Journals, Purchase, Sales, Payments, Bank & Cash, GST, Outstanding, Inventory, Assets, Currencies & FX, Reports, Controlling, Costing & Profitability | Settings (`verify:` placement) |
| Design | Dashboard, Requests, My Work, Drawings, BOMs, Reviews & Approvals, Changes, Library, Reports | Settings |
| HR & Admin | Dashboard, My HR, Approvals, Employees, Org Chart, Lifecycle, Leave, Attendance, Holidays, Assets, Visitors, Travel & Claims, Safety, Reports, Masters | Settings |

Notes:
- A tab shows only when the person has View on it (`filterTabsByAccess`). Where the Dashboard is not permitted, the module opens at the first tab the role may see (CRM does this explicitly).
- Quality shows only the live tabs from `qualityLive.ts`; other Quality pages answer "not live yet".
- Electrical, Hydraulic & Pneumatic, Production and Maintenance tabs exist in code and in the permission catalogue; their tab lists were not re-read here (`verify:`).
- Project Management has a My Tasks page that the code describes as open to every signed-in user; the sidebar link needs the Project Management app. `verify:` how a user without that app reaches My Tasks.

## 5. Who sees what
| Rule | Source |
|---|---|
| The ticked grant in the role matrix alone decides authority (owner decision 2026-11-14) | permissions reference |
| Data scope per module: Own, Own + assigned, Department, Plant, Multiple plants, Entire organization; a separate second column limits what the person may change; never wider than what they see | Role editor, Data access tab |
| Anyone always sees records they must approve | Role editor text |
| Sensitive figures (prices, costs, statutory IDs) need their own feature grant; without it they are blanked | permissions reference ("sensitive" rows) |
| Approvers are named only in Approval Workflows; roles do not approve by themselves | Role editor, "Approves in" tab |
| Admin is not an approver by being admin (owner decision 2026-11-04) | memory |

## 6. Cross-module screens
My Approvals (own sidebar entry), My Tasks (Project Management), the notification bell, My HR (self-service). They are not repeated inside every module.

## 7. Record pages and links
Record URLs use signed references. A shortened or edited link shows "Invalid link". Pages redirect people without access to the first tab they may open, or to the dashboard.

## Open points
- `verify:` Tab lists for Production, Maintenance, Electrical and Hydraulic & Pneumatic.
- `verify:` Where the gear appears for Project Management and Finance.
- `verify:` The comment in `Sidebar.tsx` says My HR is visible to every signed-in user, but the code requires the `hr` app.
- Documented permission names differ from sidebar names in places ("Service Module" is `erp`; "Finance & Accounting" is `accounts`; "Procurement" is `p2p`).

## Related documents
- [../12-reference/permissions.md](../12-reference/permissions.md), [../12-reference/approval-types.md](../12-reference/approval-types.md)
- [../04-security/permission-matrix.md](../04-security/permission-matrix.md)
- [interaction-patterns.md](interaction-patterns.md)
