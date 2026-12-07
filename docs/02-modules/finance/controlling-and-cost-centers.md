---
doc_id: ERP-MOD-FIN-014
title: Finance - Controlling, cost centres, internal orders and profit centres
category: Module
status: Draft
version: 1.0
owner: Vineet Sharma (Project Lead)
audience: Finance team, controllers, project managers, developers, administrators
last_verified: 2026-12-07
review_cycle: Monthly
source_commit: 95038938
sources: backend/app/modules/p2p/po_ref.py, frontend/src/components/finance/ProjectBudget.tsx, backend/app/modules/accounts/routes/co_controlling.py, backend/app/modules/accounts/routes/controlling.py, backend/app/modules/accounts/routes/internal_orders.py, backend/app/modules/accounts/routes/profit_centers.py, backend/app/modules/accounts/routes/profitability.py, backend/app/modules/accounts/services/co_activity.py, backend/app/modules/accounts/services/co_allocation.py, backend/app/modules/accounts/services/co_overhead.py, backend/app/modules/accounts/services/co_planning.py, backend/app/modules/accounts/services/controlling.py, backend/app/modules/accounts/services/profit_centers.py, backend/app/modules/accounts/services/profitability.py, backend/app/modules/accounts/services/project_budget.py, backend/app/modules/accounts/models/co_activity.py, backend/app/modules/accounts/models/co_allocation.py, backend/app/modules/accounts/models/co_overhead.py, backend/app/modules/accounts/models/co_planning.py, backend/app/modules/accounts/models/internal_order.py, backend/app/modules/accounts/models/settlement_adjustment.py, backend/app/modules/accounts/schemas/co.py, backend/app/modules/accounts/schemas/internal_order.py, backend/app/modules/organization/models/profit_center.py, backend/app/modules/organization/models/cost_center.py, backend/app/modules/accounts/service.py, backend/app/core/permission_registry.py, backend/app/core/features/accounts_b.py, backend/app/modules/projects/routes/project.py, backend/app/modules/rnd/routes/projects.py, backend/app/modules/rnd/internal_order_link.py, backend/app/modules/p2p/account_assignment.py, frontend/src/app/dashboard/finance/controlling/page.tsx, frontend/src/app/dashboard/finance/costing/page.tsx, frontend/src/app/dashboard/finance/masters/page.tsx, frontend/src/components/finance/ProfitabilityTabs.tsx, frontend/src/components/finance/ControllingReports.tsx, frontend/src/components/finance/FinanceNav.tsx, backend/app/modules/p2p/purpose.py
---

# Finance - Controlling, cost centres, internal orders and profit centres

This document covers the controlling part of Finance & Accounting: how a cost is tied to a cost centre, an internal order or a profit centre when it is posted; the cost-centre plan and its comparison with actual cost; activity rates; assessment and distribution cycles; the overhead costing sheet and its period-end run; internal orders as budgets; the link between an internal order and a project; profit centres and their profit-and-loss; and contribution-margin profitability. Product cost estimates and inventory valuation are in [costing-and-inventory-accounting.md](costing-and-inventory-accounting.md). The financial statements and the cost-centre and internal-order reports on the Reports screen are in [statements-and-mis.md](statements-and-mis.md). The ledger master is in [general-ledger-and-accounts.md](general-ledger-and-accounts.md), vouchers are in [journal-entries-and-vouchers.md](journal-entries-and-vouchers.md), and period locks are in [period-close-and-fiscal.md](period-close-and-fiscal.md).

Generated references: [Finance API](../../03-reference/api/accounts.md), [Finance tables](../../03-reference/database/accounts.md), [permissions](../../03-reference/permissions.md), [approval types](../../03-reference/approval-types.md), [notification events](../../03-reference/notification-events.md), [scheduled jobs](../../03-reference/scheduled-jobs.md).

## 1. Place in the business flow

This is the Finance step of the core flow. Costs that arise earlier (purchases, production, projects) reach controlling in two ways. A journal line carries a cost centre, an internal order and a profit centre (`backend/app/modules/accounts/service.py:153`, `backend/app/modules/accounts/service.py:159`). Production work orders carry cost postings, to which the overhead run adds a charge (`backend/app/modules/accounts/services/co_overhead.py:177`).

The cost centre master itself belongs to Organization (code, plant, department, parent, validity, status, profit centre, annual budget) (`backend/app/modules/organization/models/cost_center.py:13`, `backend/app/modules/organization/models/cost_center.py:17`, `backend/app/modules/organization/models/cost_center.py:19`, `backend/app/modules/organization/models/cost_center.py:20`, `backend/app/modules/organization/models/cost_center.py:22`, `backend/app/modules/organization/models/cost_center.py:27`, `backend/app/modules/organization/models/cost_center.py:32`). This document only describes how Finance uses it. The profit centre master is stored in the Organization models folder but is maintained on a Finance screen (`backend/app/modules/organization/models/profit_center.py:27`, `backend/app/modules/accounts/routes/profit_centers.py:27`).

The module is kept separate from period-end inventory and costing by design: the overhead run and the product costing write no ledger entries, because inventory is accounted periodically (`backend/app/modules/accounts/models/co_overhead.py:10`, `backend/app/modules/production/cost_estimating.py:4`). Only the allocation run posts a journal (section 10).

## 2. Screens and tabs

| Screen | Route | Tabs / sections | Source |
|---|---|---|---|
| Finance › Controlling | `/dashboard/finance/controlling` | Planning, Plan vs Actual, Activity Rates, Allocations, Overhead | `frontend/src/app/dashboard/finance/controlling/page.tsx:39`, `frontend/src/app/dashboard/finance/controlling/page.tsx:105` |
| Finance › Costing & Profitability | `/dashboard/finance/costing` | Cost Estimates and Order Variance (described in the costing document), Profit Centres, Profit Centre P&L, Profitability | `frontend/src/app/dashboard/finance/costing/page.tsx:13`, `frontend/src/app/dashboard/finance/costing/page.tsx:33` |
| Finance › Masters › Internal Orders | `/dashboard/finance/masters`, tab Internal Orders | List, create and edit popup, status buttons, delete | `frontend/src/app/dashboard/finance/masters/page.tsx:52`, `frontend/src/app/dashboard/finance/masters/page.tsx:169`, `frontend/src/app/dashboard/finance/masters/page.tsx:1544` |
| Finance › Reports | `/dashboard/finance/reports` | Tabs Cost Centres, Internal Orders and Budget Variance (documented in the statements document) | `frontend/src/app/dashboard/finance/reports/page.tsx:36`, `frontend/src/app/dashboard/finance/reports/page.tsx:777`, `frontend/src/app/dashboard/finance/reports/page.tsx:778` |
| Project and R&D project forms | Project Management and R&D | Finance budget picker and budget card (the link is in section 8) | `frontend/src/components/finance/ProjectBudget.tsx:19`, `frontend/src/components/projects/ProjectForm.tsx:68` |

The Finance navigation shows the Controlling tab when the user may view any of `co_planning`, `activity_rates`, `allocations` or `overhead`, and the Costing & Profitability tab for `product_costing`, `profit_centers` or `profitability`. Internal Orders sits in the Masters tab (`frontend/src/components/finance/FinanceNav.tsx:17`, `frontend/src/components/finance/FinanceNav.tsx:29`, `frontend/src/components/finance/FinanceNav.tsx:30`).

Each sub-tab of the two pages shows only when the user may view its permission tab. The Controlling sub-tabs map to `co_planning`, `co_planning.plan_vs_actual`, `activity_rates`, `allocations` and `overhead`. The Costing sub-tabs map to `product_costing`, `product_costing.order_variance`, `profit_centers`, `profit_centers.pl_report` and `profitability` (`frontend/src/app/dashboard/finance/controlling/page.tsx:41`, `frontend/src/app/dashboard/finance/costing/page.tsx:16`). A user who can view none sees a warning. The Controlling warning reads "You don't have view permission on any Controlling tab (Finance & Accounting › Controlling). Ask an admin to grant it in the Permission Matrix." (`frontend/src/app/dashboard/finance/controlling/page.tsx:102`).

### 2.1 Controlling tabs

| Tab | What it shows | Actions (permission) | Source |
|---|---|---|---|
| Planning | Financial year and plan version pickers; a grid of cost centre x ledger rows with one column per month and a Total column; period totals row | + New version (Create), Download Excel (Export), Upload Excel (Import, draft only), Make primary (Edit), Lock (Approve, disabled while the grid is unsaved), Unlock (Approve), Delete (Delete, draft only), per row Spread and Remove, + Add row, Save plan | `frontend/src/app/dashboard/finance/controlling/page.tsx:224`, `frontend/src/app/dashboard/finance/controlling/page.tsx:235`, `frontend/src/app/dashboard/finance/controlling/page.tsx:252`, `frontend/src/app/dashboard/finance/controlling/page.tsx:289` |
| Plan vs Actual | Filter menu (financial year, plan version, from month, to month, cost centre with sub-centres), four cards (Plan, Actual, Variance, Variance %) and a table | none (read-only) | `frontend/src/app/dashboard/finance/controlling/page.tsx:380`, `frontend/src/app/dashboard/finance/controlling/page.tsx:400`, `frontend/src/app/dashboard/finance/controlling/page.tsx:406` |
| Activity Rates | Table of activity, workstation or cost centre, financial year, validity, fixed, variable, total rate per hour and fixed share | + Add rate (Create), Edit (Edit), Delete (Delete) | `frontend/src/app/dashboard/finance/controlling/page.tsx:473`, `frontend/src/app/dashboard/finance/controlling/page.tsx:476`, `frontend/src/app/dashboard/finance/controlling/page.tsx:490` |
| Allocations | Period picker, cycles table, test-run preview, runs table | + New cycle (Create), Test run, Edit (Edit), Delete (Delete), Post allocation (Approve), Reverse (feature Reverse allocation runs) | `frontend/src/app/dashboard/finance/controlling/page.tsx:597`, `frontend/src/app/dashboard/finance/controlling/page.tsx:612`, `frontend/src/app/dashboard/finance/controlling/page.tsx:627`, `frontend/src/app/dashboard/finance/controlling/page.tsx:657` |
| Overhead | Costing sheet table, period picker with Test run and Apply, preview table, runs table | + Add row (Create), Edit (Edit), Test run, Apply overhead (Approve), Reverse (feature Reverse overhead runs) | `frontend/src/app/dashboard/finance/controlling/page.tsx:771`, `frontend/src/app/dashboard/finance/controlling/page.tsx:780`, `frontend/src/app/dashboard/finance/controlling/page.tsx:788`, `frontend/src/app/dashboard/finance/controlling/page.tsx:814` |

The Plan vs Actual card shows the variance in red when it is above zero and in green otherwise. A row is red for an expense ledger when the variance is positive and for an income ledger when it is negative (`frontend/src/app/dashboard/finance/controlling/page.tsx:403`, `frontend/src/app/dashboard/finance/controlling/page.tsx:412`).

### 2.2 Costing and profitability tabs covered here

| Tab | What it shows | Actions (permission) | Source |
|---|---|---|---|
| Profit Centres | Table with code (and a DEFAULT mark), name, business line, plant, parent, validity, cost centres, status; two assignment panels (cost centre to profit centre, plant default profit centre) | + New profit centre (Create), Fill blanks on past postings (feature Assign and re-derive), Edit (Edit), Delete (Delete), assignment pickers (feature Assign and re-derive) | `frontend/src/components/finance/ProfitabilityTabs.tsx:117`, `frontend/src/components/finance/ProfitabilityTabs.tsx:118`, `frontend/src/components/finance/ProfitabilityTabs.tsx:121`, `frontend/src/components/finance/ProfitabilityTabs.tsx:145`, `frontend/src/components/finance/ProfitabilityTabs.tsx:157` |
| Profit Centre P&L | From and To dates (default: financial year start to today), Columns picker (Profit centre, Plant, Business line), Show button; heads that expand to ledgers; Total income, Total expenses, Profit | none (read-only) | `frontend/src/components/finance/ProfitabilityTabs.tsx:255`, `frontend/src/components/finance/ProfitabilityTabs.tsx:277`, `frontend/src/components/finance/ProfitabilityTabs.tsx:290`, `frontend/src/components/finance/ProfitabilityTabs.tsx:306` |
| Profitability | Margin per Sales order, Machine, Product or Customer, optional From and To dates, four cards, table, and an Items drill-down | Items drill-down (feature Line-item drill-down) | `frontend/src/components/finance/ProfitabilityTabs.tsx:323`, `frontend/src/components/finance/ProfitabilityTabs.tsx:364`, `frontend/src/components/finance/ProfitabilityTabs.tsx:372`, `frontend/src/components/finance/ProfitabilityTabs.tsx:401` |

## 3. Account assignment: cost centre, internal order, profit centre on every posting

Every journal line is checked for its cost object before it can exist. `apply_account_assignment` runs when a journal is posted, when a draft journal is created, when a draft is posted, and when a purchase invoice is recorded (`backend/app/modules/accounts/service.py:230`, `backend/app/modules/accounts/service.py:272`, `backend/app/modules/accounts/service.py:308`, `backend/app/modules/accounts/service.py:795`). The profit centre of each line is derived while the lines are written (`backend/app/modules/accounts/service.py:155`).

### 3.1 Rules applied to a line

In this order, per line (`backend/app/modules/accounts/services/controlling.py:132`):

1. If the line has an internal order, the order must exist, must be Open or In progress, and the posting date must lie inside its start and end dates. A line with an order and no cost centre takes the order's cost centre (`backend/app/modules/accounts/services/controlling.py:136`, `backend/app/modules/accounts/services/controlling.py:140`, `backend/app/modules/accounts/services/controlling.py:141`).
2. A line with neither an order nor a cost centre takes the default cost centre of its ledger, if the ledger has one (`backend/app/modules/accounts/services/controlling.py:143`, `backend/app/modules/accounts/models/gl_account.py:46`).
3. A cost centre on the line must exist, must be active and must be valid on the posting date (`effective_from`, `effective_to`) (`backend/app/modules/accounts/services/controlling.py:145`, `backend/app/modules/accounts/services/controlling.py:102`).
4. On a ledger flagged "Cost object required", a line with neither a cost centre nor an order is refused, but only on the documents listed in 3.2 (`backend/app/modules/accounts/services/controlling.py:150`, `backend/app/modules/accounts/models/gl_account.py:44`).

Reversals skip all of this, so a posting can always be undone even if its cost centre was deactivated or its order closed. The check is skipped when the journal being posted reverses another one (`backend/app/modules/accounts/service.py:229`, `backend/app/modules/accounts/services/controlling.py:17`).

### 3.2 Which documents enforce "Cost object required"

| Document | Enforced | Source |
|---|---|---|
| Manual journals with posting type `adjustment`, `accrual`, `correction` or `depreciation` | yes | `backend/app/modules/accounts/models/journal_entry.py:21`, `backend/app/modules/accounts/services/controlling.py:80` |
| Purchase invoice (posting type `invoice`, voucher type `purchase`) | yes | `backend/app/modules/accounts/services/controlling.py:82` |
| Expense payment (posting type `payment`, voucher type `payment`) | yes | `backend/app/modules/accounts/services/controlling.py:84` |
| System postings (closing stock, depreciation runs, GST set-off, year end, CO allocation) | no | `backend/app/modules/accounts/services/controlling.py:76`, `backend/app/modules/accounts/models/journal_entry.py:18` |
| Draft journal creation and posting of a draft | always enforced (`enforce_required=True`) | `backend/app/modules/accounts/service.py:272`, `backend/app/modules/accounts/service.py:308` |
| Purchase invoice lines recorded | always enforced | `backend/app/modules/accounts/service.py:795` |

### 3.3 Messages that block a posting

The text names the line, the object and the fix (`backend/app/modules/accounts/services/controlling.py:87`, `backend/app/modules/accounts/services/controlling.py:102`, `backend/app/modules/accounts/services/controlling.py:116`).

| Condition | Message | Source |
|---|---|---|
| Internal order id not found | "{where}: internal order #{id} doesn't exist — pick it again from the list." | `backend/app/modules/accounts/services/controlling.py:139` |
| Internal order not Open or In progress | "{where}: internal order {code — name} is {status label} — no new postings are allowed on it. Post to another order, or {how}." The fix is "set it back to In progress under Finance › Masters › Internal Orders" for a Completed order, and "a closed order is reopened only with a Director's approval (Finance › Masters › Internal Orders › Reopen)" for a Closed one | `backend/app/modules/accounts/services/controlling.py:88` |
| Posting date outside the order's dates | "{where}: internal order {order} runs {from} to {to}, but the posting date is {date}. Change the date, or extend the order's dates under Finance › Masters › Internal Orders." | `backend/app/modules/accounts/services/controlling.py:95` |
| Cost centre not found | "{where}: cost centre #{id} doesn't exist — pick it again from the list." | `backend/app/modules/accounts/services/controlling.py:148` |
| Cost centre not active | "{where}: cost centre {code — name} is {status} — postings to it are blocked. Pick an active cost centre, or re-activate it under Organization › Plants › (plant) › Cost centres." | `backend/app/modules/accounts/services/controlling.py:103` |
| Posting date outside the centre's validity | "{where}: cost centre {cc} is valid {from} to {to}, but the posting date is {date}. Pick a cost centre valid on that date, or extend its validity under Organization › Plants › (plant) › Cost centres." | `backend/app/modules/accounts/services/controlling.py:108` |
| Overhead ledger without a cost object | "{where}: ledger '{code — name}' is an overhead ledger and needs a cost centre or an internal order — pick the cost centre that bears this cost (or the order it is spent on). Finance can set a default cost centre on the ledger, or untick 'Cost object required', under Finance › Masters › Ledgers." | `backend/app/modules/accounts/services/controlling.py:152` |

`{where}` is "Line N" for journals (label "Line") and the label given by the caller otherwise (`backend/app/modules/accounts/services/controlling.py:117`, `backend/app/modules/accounts/services/controlling.py:133`).

### 3.4 Purchase invoice defaults

Before the checks, a purchase invoice line is given a cost object from its purchase order (`default_purchase_assignment`). The order is chosen in this sequence: the line's own internal order; the PO's internal order; then for a line with neither order nor cost centre, the PO's cost centre, else the requisition's own cost centre, else the cost centre of the requisition's department. The department centre is used only when exactly one active cost centre matches the department name (`backend/app/modules/accounts/services/controlling.py:159`, `backend/app/modules/accounts/services/controlling.py:172`, `backend/app/modules/accounts/services/controlling.py:175`, `backend/app/modules/accounts/services/controlling.py:186`, `backend/app/modules/accounts/services/controlling.py:188`, `backend/app/modules/accounts/services/controlling.py:190`, `backend/app/modules/accounts/services/controlling.py:192`). The call is made before the assignment check (`backend/app/modules/accounts/service.py:794`).

Since 2026-12-05 Procurement no longer asks for a cost centre on a requisition or a purchase order: the charge kinds of the department purpose are the internal order only, and a saved purpose rule that still lists the kind `cost_center` has it removed when the rules are derived (`backend/app/modules/p2p/purpose.py:102`, `backend/app/modules/p2p/purpose.py:103`, `backend/app/modules/p2p/purpose.py:232`). The check that stopped a department PO without a cost centre before approval was removed. The fallback chain above stays in the code for documents that already carry a cost centre (older requisitions and POs; the PO column `cost_center_id` still exists, `backend/app/modules/p2p/models/purchase_order.py:75`, and a PO still copies a cost centre from its requisition when the requisition has one, `backend/app/modules/p2p/purpose.py:394`). When a PO row is first saved from a department-purpose requisition that has no internal order, the code may also fill the PO's cost centre by itself with the requester's department's single active cost centre (`backend/app/modules/p2p/purpose.py:399`, `backend/app/modules/p2p/purpose.py:408`, `backend/app/modules/p2p/purpose.py:414`). Nobody is asked for it and no approval step requires it; it only feeds the invoice-line default. The comment above the PO column still says a PO "can't go for approval without one", which is out of date (`backend/app/modules/p2p/models/purchase_order.py:74`). For a new document the sequence therefore normally ends at the department rule: the single active cost centre whose name equals the requisition's department.

### 3.5 Profit centre derivation

The profit centre of a journal line is derived after the assignment check, in `derive_for_lines` (`backend/app/modules/accounts/services/profit_centers.py:143`). The rules apply in this order. An explicit profit centre on the line is validated and is a hard error when wrong. Every derived profit centre that is inactive or outside its validity is skipped and the next rule applies, so derivation never blocks a posting (`backend/app/modules/accounts/services/profit_centers.py:11`, `backend/app/modules/accounts/services/profit_centers.py:157`).

| Step | Rule | Source |
|---|---|---|
| 1 | The profit centre picked on the line. It must exist, be active and be valid on the posting date | `backend/app/modules/accounts/services/profit_centers.py:157`, `backend/app/modules/accounts/services/profit_centers.py:159` |
| 2 | None set up at all: the line gets no profit centre (NULL) | `backend/app/modules/accounts/services/profit_centers.py:162` |
| 3 | The line's cost centre's profit centre; failing that, the default profit centre of the cost centre's plant (`for_branch_segment` without a business line) | `backend/app/modules/accounts/services/profit_centers.py:166`, `backend/app/modules/accounts/services/profit_centers.py:169`, `backend/app/modules/accounts/services/profit_centers.py:111` |
| 4 | The line's internal order's cost centre's profit centre | `backend/app/modules/accounts/services/profit_centers.py:171` |
| 5 | The document behind the journal. A sales invoice raised from a sales order: the profit centre of the order's plant and business line. A sales invoice raised from a service request: the company-wide Service profit centre | `backend/app/modules/accounts/services/profit_centers.py:175`, `backend/app/modules/accounts/services/profit_centers.py:124` |
| 6 | The company default profit centre (`is_default`) | `backend/app/modules/accounts/services/profit_centers.py:177`, `backend/app/modules/accounts/services/profit_centers.py:118` |

Business line from sales order type: `road_rail_vehicle` and `rail_bound_vehicle` give "machines", `accessories` gives "spares", `other` gives none, and the legacy values `rrv_supply` (machines), `spares` and `service` are still mapped (`backend/app/modules/accounts/services/profit_centers.py:34`). The best profit centre for a plant and business line is the exact plant and line (lowest code first), else the business line company-wide, else the plant's default profit centre (`backend/app/modules/accounts/services/profit_centers.py:100`).

## 4. Internal orders

An internal order is a budgeted, time-bound spend tracker such as a capital project, a maintenance job, an IT job, a training or a development effort. Actual spend is never stored on it; it is read from the posted journal lines that carry the order (`backend/app/modules/accounts/models/internal_order.py:14`).

### 4.1 Fields and fixed values

| Field | Rule | Source |
|---|---|---|
| `code` | Unique, up to 30 characters | `backend/app/modules/accounts/models/internal_order.py:22` |
| `name` | Up to 200 characters | `backend/app/modules/accounts/models/internal_order.py:23` |
| `description` | Optional text | `backend/app/modules/accounts/models/internal_order.py:24` |
| `order_type` | One of `capital`, `maintenance`, `it`, `training`, `development`. The form shows Capital, Maintenance, IT, Training, Development (R&D) | `backend/app/modules/accounts/models/internal_order.py:9`, `frontend/src/app/dashboard/finance/masters/page.tsx:1668` |
| `start_date`, `end_date`, `budgeted_amount` | Optional. The budget is a money amount | `backend/app/modules/accounts/models/internal_order.py:26`, `backend/app/modules/accounts/models/internal_order.py:28` |
| `cost_center_id`, `gl_account_id` | Optional links. The form sends the cost centre and does not send a ledger | `backend/app/modules/accounts/models/internal_order.py:29`, `frontend/src/app/dashboard/finance/masters/page.tsx:1590` |
| `status` | `open`, `in_progress`, `completed`, `closed` | `backend/app/modules/accounts/models/internal_order.py:10` |

### 4.2 Status

| From | To | Trigger | Source |
|---|---|---|---|
| (new) | `open` or `in_progress` | Create. Any other starting status is refused | `backend/app/modules/accounts/routes/internal_orders.py:65` |
| `open` | `in_progress` | Status button Start | `backend/app/modules/accounts/services/controlling.py:47`, `frontend/src/app/dashboard/finance/masters/page.tsx:1535` |
| `in_progress` | `completed` | Status button Complete | `backend/app/modules/accounts/services/controlling.py:48`, `frontend/src/app/dashboard/finance/masters/page.tsx:1536` |
| `completed` | `in_progress` | Status button Undo complete | `backend/app/modules/accounts/services/controlling.py:49`, `frontend/src/app/dashboard/finance/masters/page.tsx:1735` |
| `completed` | `closed` | Status button Close. Refused while open purchase orders exist | `backend/app/modules/accounts/services/controlling.py:49`, `backend/app/modules/accounts/routes/internal_orders.py:209` |
| `closed` | `in_progress` | Reopen. Needs a reason and a Director's approval | `backend/app/modules/accounts/services/controlling.py:50`, `backend/app/modules/accounts/routes/internal_orders.py:197` |

Only `open` and `in_progress` take new postings (`backend/app/modules/accounts/services/controlling.py:43`). The labels are Open, In progress, Completed and Closed (`backend/app/modules/accounts/services/controlling.py:52`).

### 4.3 Routes

All routes are under `/api/v1/accounts/internal-orders` (`backend/app/modules/accounts/routes/internal_orders.py:20`).

| Method and path | Permission | Behaviour | Source |
|---|---|---|---|
| `GET ""` | Finance app access only (`accounts`) | List, ordered by code ascending, optional `status` and `cost_center_id` filters. It is a shared lookup that pickers on many Finance tabs read, so any Finance user may list it | `backend/app/modules/accounts/routes/internal_orders.py:37`, `backend/app/modules/accounts/routes/internal_orders.py:39` |
| `POST ""` | Internal Orders: Create | Creates the order | `backend/app/modules/accounts/routes/internal_orders.py:55` |
| `PATCH /{id}` | Internal Orders: Edit | Updates the order, never the status | `backend/app/modules/accounts/routes/internal_orders.py:75` |
| `DELETE /{id}` | Internal Orders: View plus the delete rule (Delete and creator-only) | Deletes an unused order | `backend/app/modules/accounts/routes/internal_orders.py:103` |
| `POST /{id}/status` | Internal Orders: Edit | Moves the status | `backend/app/modules/accounts/routes/internal_orders.py:176` |

### 4.4 Validation messages

| Condition | HTTP and message | Source |
|---|---|---|
| Create with an unknown type | 400 "Invalid order_type '{type}'" | `backend/app/modules/accounts/routes/internal_orders.py:62` |
| Create or update with a code that exists | 409 "Internal order code '{code}' already exists" | `backend/app/modules/accounts/routes/internal_orders.py:64`, `backend/app/modules/accounts/routes/internal_orders.py:89` |
| Create with a status other than open or in progress | 400 "A new internal order starts as Open or In progress — it is completed and closed later with the status buttons." | `backend/app/modules/accounts/routes/internal_orders.py:66` |
| End date before start date | 400 "The order's end date is before its start date — fix one of them." | `backend/app/modules/accounts/routes/internal_orders.py:25` |
| Update sends a different status | 400 "The status isn't edited here — use the status buttons (Start / Complete / Close / Reopen) on the order, so the open → in progress → completed → closed sequence is kept." | `backend/app/modules/accounts/routes/internal_orders.py:91` |
| Not found on update | 404 "Internal order not found" | `backend/app/modules/accounts/routes/internal_orders.py:84` |
| Not found on a status move | 404 "Internal order not found — it may have been deleted. Reload the list." | `backend/app/modules/accounts/routes/internal_orders.py:188` |
| Status move not in the table | 400 "Internal order '{code}' is {status} — it can move to {allowed labels} only, not {target}." (the allowed list reads "nothing" when empty) | `backend/app/modules/accounts/routes/internal_orders.py:192` |
| Delete of an order with posted journal lines | 409 "Internal order '{code}' has {n} posted journal line(s) and can't be deleted — close it instead (status Closed) so no new postings are allowed." | `backend/app/modules/accounts/routes/internal_orders.py:121` |
| Delete of an order used on purchase orders, purchase invoice lines, sales invoice lines or payment lines | 409 "Internal order '{code}' is used on {n} purchase order(s), ... and can't be deleted — close it instead so no new postings are allowed." | `backend/app/modules/accounts/routes/internal_orders.py:133`, `backend/app/modules/accounts/routes/internal_orders.py:141` |
| Close with open purchase orders | 409 "Internal order '{code}' still has open purchase orders ({PO numbers}) not yet invoiced — close or invoice them, or move them to another order, before closing it." Each PO number in the list is the Tally number with the portal number in brackets once Accounts have uploaded the Tally PO, for example "1234 (PO-2026-0015)", otherwise the portal number | `backend/app/modules/accounts/routes/internal_orders.py:211`, `backend/app/modules/accounts/routes/internal_orders.py:214` |
| Reopen without a reason | 400 "Give the reason for reopening a closed order — it goes to the Director who approves it and on the audit trail." | `backend/app/modules/accounts/routes/internal_orders.py:199` |

The route does not check that the cost centre or ledger ids exist, and does not reject a negative budget. The form limits the budget to 0 or more in the browser only (`backend/app/modules/accounts/routes/internal_orders.py:55`, `frontend/src/app/dashboard/finance/masters/page.tsx:1698`).

### 4.5 Reopening a closed order

A status move from `closed` to `in_progress` submits an approval request of type `accounts.internal_order_reopen` ("Reopen closed internal order") with one stage, Director. The request carries the reason, the order code as reference and the budget as amount (`backend/app/modules/accounts/routes/internal_orders.py:151`, `backend/app/modules/accounts/routes/internal_orders.py:152`, `backend/app/modules/accounts/routes/internal_orders.py:166`, `backend/app/modules/accounts/routes/internal_orders.py:200`). The type does not require the permission tick, allows self approval and does not require distinct approvers (`backend/app/modules/accounts/routes/internal_orders.py:172`). If the requester can act on the order in the engine, the call approves it at once, so a Director's own click reopens immediately. Anyone else's click returns HTTP 202 with the pending message and the order stays closed (`backend/app/modules/accounts/routes/internal_orders.py:202`, `backend/app/modules/accounts/routes/internal_orders.py:206`, `backend/app/modules/accounts/access.py:306`). When the request is approved, the order becomes `in_progress` and the audit entry `reopened` is written with the approver and reason. A rejection changes nothing (`backend/app/modules/accounts/routes/internal_orders.py:155`, `backend/app/modules/accounts/routes/internal_orders.py:156`, `backend/app/modules/accounts/routes/internal_orders.py:161`).

All other status moves write the audit entry `status_changed` "{user} moved internal order {code} from {old} to {new}" with the reason when given (`backend/app/modules/accounts/routes/internal_orders.py:215`). The model is also registered for generic create, edit and delete audit (`backend/app/core/audit_registry.py:565`).

### 4.6 Commitments and available budget

A purchase order that carries an internal order commits money until it is invoiced. Only purchase orders with status `issued`, `acknowledged`, `partially_fulfilled` or `fulfilled` commit; drafts and cancelled orders commit nothing (`backend/app/modules/accounts/services/controlling.py:54`, `backend/app/modules/accounts/services/controlling.py:28`).

- PO value = sum over the PO lines of (quantity, less the quantity closed short when the PO has a closing date) x unit price, never below zero per line (`backend/app/modules/accounts/services/controlling.py:404`).
- Invoiced value = sum of `invoice_amount` of the posted vendor invoices of that PO (`backend/app/modules/accounts/services/controlling.py:396`).
- Open value = PO value less invoiced value, not below zero. A PO with no open value is left out (`backend/app/modules/accounts/services/controlling.py:406`, `backend/app/modules/accounts/services/controlling.py:407`).
- The docstring states that the PO value is pre-GST (`backend/app/modules/accounts/services/controlling.py:379`).
- Each open PO row carries `po_number` (portal number) and `tally_po_number` (the Tally number, null before Accounts upload the Tally PO) (`backend/app/modules/accounts/services/controlling.py:411`). The "Purchase order" column of the internal order report and the "PO" column of the project budget's "Open purchase orders" table show the Tally number first with the portal number small beneath it, and the number opens the purchase order (`frontend/src/components/finance/ControllingReports.tsx:45`, `frontend/src/components/finance/ControllingReports.tsx:321`, `frontend/src/components/finance/ProjectBudget.tsx:119`).

Per order, `actual` is the debit minus credit of every posted or reversed journal line carrying the order, up to the "to" date and excluding the year-end posting type, on any ledger (`backend/app/modules/accounts/services/controlling.py:365`). The summary then gives `available = budget - actual - commitment` and `consumed % = (actual + commitment) / budget x 100`, both empty when there is no budget (or the budget is 0 for the percentage) (`backend/app/modules/accounts/services/controlling.py:417`).

## 5. Planning (cost-centre plan by version)

A plan version belongs to one financial year and holds amounts per cost centre, P&L ledger and month. Plan posts nothing; it is only compared with actual postings (`backend/app/modules/accounts/models/co_planning.py:1`).

### 5.1 Fixed values and status

| Item | Values | Source |
|---|---|---|
| Version type | `original`, `revised` | `backend/app/modules/accounts/models/co_planning.py:12` |
| Status | `draft`, `locked` | `backend/app/modules/accounts/models/co_planning.py:13` |
| Uniqueness | One version code per financial year; one plan line per version, cost centre, ledger and month | `backend/app/modules/accounts/models/co_planning.py:18`, `backend/app/modules/accounts/models/co_planning.py:40` |
| Primary | At most one primary version per financial year (the default for Plan vs Actual) | `backend/app/modules/accounts/services/co_planning.py:96` |

| From | To | Trigger | Source |
|---|---|---|---|
| (new) | `draft` | + New version. A new version is created as a draft | `backend/app/modules/accounts/services/co_planning.py:135` |
| `draft` | `locked` | Lock, which needs at least one plan line | `backend/app/modules/accounts/services/co_planning.py:196`, `backend/app/modules/accounts/services/co_planning.py:199` |
| `locked` | `draft` | Unlock with a reason | `backend/app/modules/accounts/services/co_planning.py:202`, `backend/app/modules/accounts/routes/co_controlling.py:81` |

### 5.2 Routes

All routes are under `/api/v1/accounts/co`. "Tab" means the tab permission under Finance & Accounting › Controlling.

| Method and path | Permission | Behaviour | Source |
|---|---|---|---|
| `GET /plan-versions` | Planning: View | Versions, newest year first then by code; optional `financial_year` | `backend/app/modules/accounts/routes/co_controlling.py:35`, `backend/app/modules/accounts/services/co_planning.py:89` |
| `POST /plan-versions` | Planning: Create | Creates a version (201). Audit "Plan version {code} ({fy}) created" | `backend/app/modules/accounts/routes/co_controlling.py:41` |
| `PATCH /plan-versions/{id}` | Planning: Edit | Name, type, primary flag, notes | `backend/app/modules/accounts/routes/co_controlling.py:51` |
| `DELETE /plan-versions/{id}` | Planning: Delete | Deletes a draft | `backend/app/modules/accounts/routes/co_controlling.py:61` |
| `POST /plan-versions/{id}/lock` | Planning: Approve | Locks | `backend/app/modules/accounts/routes/co_controlling.py:71` |
| `POST /plan-versions/{id}/unlock` | Planning: Approve | Unlocks; the body needs a reason of 1 to 1000 characters; audit "Plan version {code} unlocked: {reason}" | `backend/app/modules/accounts/routes/co_controlling.py:81`, `backend/app/modules/accounts/schemas/co.py:39` |
| `GET /plan-versions/{id}/grid` | Planning: View | The grid | `backend/app/modules/accounts/routes/co_controlling.py:91` |
| `PUT /plan-versions/{id}/grid` | Planning: Edit | Replaces the whole plan of a draft. Audit "Plan saved: {n} rows, total {total}" | `backend/app/modules/accounts/routes/co_controlling.py:98` |
| `GET /plan-versions/{id}/export` | Planning: Export | .xlsx download | `backend/app/modules/accounts/routes/co_controlling.py:108` |
| `POST /plan-versions/{id}/import` | Planning: Import | Replaces the plan of a draft from an .xlsx | `backend/app/modules/accounts/routes/co_controlling.py:116` |
| `GET /plan-vs-actual` | Feature Planning › Plan vs actual: View | Plan against actual | `backend/app/modules/accounts/routes/co_controlling.py:130` |

### 5.3 Creating a version

`POST /plan-versions` takes code (1 to 20 characters), name (1 to 150), financial year (4 to 10 characters), type (default `original`), `is_primary`, notes, an optional source to copy from, and `uplift_pct` between -100 and 1000 (`backend/app/modules/accounts/schemas/co.py:10`). The service checks, in this order (`backend/app/modules/accounts/services/co_planning.py:122`):

| Condition | Message | Source |
|---|---|---|
| Code or name blank | "Give the version a code (e.g. 0 or R1) and a name." | `backend/app/modules/accounts/services/co_planning.py:127` |
| Type not original or revised | "Version type must be 'original' or 'revised'." | `backend/app/modules/accounts/services/co_planning.py:129` |
| Financial year text not valid | "'{fy}' isn't a financial year — use the form 2026-27." or "... use the form {derived code}." | `backend/app/modules/accounts/services/co_planning.py:44`, `backend/app/modules/accounts/services/co_planning.py:52` |
| Code already used in that year | "Plan version {code} already exists for {fy} — pick another code." | `backend/app/modules/accounts/services/co_planning.py:132` |
| Both copy sources given | "Copy either from another plan version or from a year's actuals, not both." | `backend/app/modules/accounts/services/co_planning.py:134` |

The start of a plan can be empty, a copy of another version, or a year's actuals, each multiplied by `1 + uplift/100`. A copy maps the source months one-for-one onto the new year's months, by position, and rounds each amount to 2 decimals. Copying actuals reads posted P&L lines with a cost centre of the chosen year and skips cells under 0.005 (`backend/app/modules/accounts/services/co_planning.py:139`, `backend/app/modules/accounts/services/co_planning.py:143`, `backend/app/modules/accounts/services/co_planning.py:152`). The new version becomes primary when asked, or automatically when the financial year has no other primary (`backend/app/modules/accounts/services/co_planning.py:156`). The financial year comes from the Company Info financial years, else an April to March year (`backend/app/modules/accounts/services/co_planning.py:39`).

### 5.4 Editing, deleting, locking

- Name and type can be changed only on a draft. Notes and the primary flag can change on a locked version too (`backend/app/modules/accounts/services/co_planning.py:166`, `backend/app/modules/accounts/services/co_planning.py:176`, `backend/app/modules/accounts/services/co_planning.py:178`). A blank name answers "The version name can't be blank." (`backend/app/modules/accounts/services/co_planning.py:170`).
- A locked version cannot be changed, replaced, imported into or deleted: "Plan version {code} ({fy}) is locked — unlock it first (needs a reason), or copy it into a new revised version." (`backend/app/modules/accounts/services/co_planning.py:72`).
- Deleting a version first clears the "copied from" link of versions made from it (`backend/app/modules/accounts/services/co_planning.py:187`).
- Lock: "Plan version {code} is already locked." and "Plan version {code} has no plan lines yet — enter or upload the plan before locking it." Unlock: "Plan version {code} isn't locked." (`backend/app/modules/accounts/services/co_planning.py:198`, `backend/app/modules/accounts/services/co_planning.py:200`, `backend/app/modules/accounts/services/co_planning.py:204`).
- A missing version answers "Plan version not found — it may have been deleted. Reload the list." (`backend/app/modules/accounts/services/co_planning.py:68`).

### 5.5 The grid

One row per cost centre and ledger pair, one column per month of the financial year, in rupees. Costs are positive and income is negative, the same sign as the debit-minus-credit actuals (`backend/app/modules/accounts/services/co_planning.py:8`). Saving replaces every line of the draft. Amounts under 0.005 are dropped and amounts are rounded to 2 decimals (`backend/app/modules/accounts/services/co_planning.py:267`, `backend/app/modules/accounts/services/co_planning.py:271`).

| Condition | Message | Source |
|---|---|---|
| Row without cost centre or ledger | "Row {n}: pick both the cost centre and the ledger." | `backend/app/modules/accounts/services/co_planning.py:259` |
| Same pair twice | "Row {n}: this cost centre and ledger appear twice — keep one row per pair." | `backend/app/modules/accounts/services/co_planning.py:261` |
| Month outside the year | "Row {n}: {month} isn't a month of {fy}." | `backend/app/modules/accounts/services/co_planning.py:265` |
| Cost centre id not found | "Cost centre #{id} doesn't exist — pick it again from the list." | `backend/app/modules/accounts/services/co_planning.py:238` |
| Ledger id not found | "Ledger #{id} doesn't exist — pick it again from the list." | `backend/app/modules/accounts/services/co_planning.py:241` |
| Ledger not an expense or revenue posting ledger | "Ledger '{code — name}' isn't a P&L posting ledger — cost-centre plans are made on expense and income ledgers only." | `backend/app/modules/accounts/services/co_planning.py:243` |

The browser grid also offers Spread, which divides a row's total evenly over the months with the last month taking the rounding, and Remove. Locking is disabled in the browser while the grid has unsaved changes ("Save the grid first") (`frontend/src/app/dashboard/finance/controlling/page.tsx:177`, `frontend/src/app/dashboard/finance/controlling/page.tsx:244`). A new row in the browser lists active cost centres and active posting expense or revenue ledgers (`frontend/src/app/dashboard/finance/controlling/page.tsx:70`, `frontend/src/app/dashboard/finance/controlling/page.tsx:71`).

### 5.6 Excel layout

Export gives an .xlsx named `CO-plan-{fy}-{code}.xlsx` with a sheet "Plan" (headers Cost centre code, Cost centre name, Ledger code, Ledger name, one column per month labelled like "Apr-2026", and Total; frozen from E2) and a sheet "Read me" with four lines. An empty version gives a template (`backend/app/modules/accounts/services/co_planning.py:281`, `backend/app/modules/accounts/services/co_planning.py:295`, `backend/app/modules/accounts/services/co_planning.py:302`, `backend/app/modules/accounts/services/co_planning.py:313`). Cell text is made safe against formula injection (`backend/app/modules/accounts/services/co_planning.py:299`).

Import accepts only a file ending in .xlsx (else 400 "Upload an .xlsx file — download this version's template, fill it in and upload it back."), at most 5 MB (`backend/app/modules/accounts/routes/co_controlling.py:29`, `backend/app/modules/accounts/routes/co_controlling.py:119`, `backend/app/modules/accounts/routes/co_controlling.py:121`). It reads the sheet "Plan" or the first sheet and replaces the whole plan. Nothing is saved unless every row is clean; up to 25 problems are listed with their row numbers (`backend/app/modules/accounts/services/co_planning.py:316`, `backend/app/modules/accounts/services/co_planning.py:330`, `backend/app/modules/accounts/services/co_planning.py:367`).

| Condition | Message | Source |
|---|---|---|
| Not a readable workbook | "That file isn't a readable .xlsx workbook — download the template from this version and fill it in." | `backend/app/modules/accounts/services/co_planning.py:329` |
| Header row differs | "The header row doesn't match this version's layout. Expected: {headers}. Download the template from this version ({fy}) and paste the figures into it." | `backend/app/modules/accounts/services/co_planning.py:335` |
| Unknown cost centre code | "Row {n}: cost centre code '{code}' isn't in Organization › Cost centres." | `backend/app/modules/accounts/services/co_planning.py:349` |
| Unknown ledger code | "Row {n}: ledger code '{code}' isn't in Finance › Ledgers." | `backend/app/modules/accounts/services/co_planning.py:351` |
| Not a P&L posting ledger | "Row {n}: ledger '{code — name}' isn't a P&L posting ledger." | `backend/app/modules/accounts/services/co_planning.py:353` |
| Non-numeric amount | "Row {n}: '{value}' under {month} isn't a number." | `backend/app/modules/accounts/services/co_planning.py:362` |
| Duplicate pair | "Row {n}: {cc} / {gl} appears twice — keep one row per cost centre and ledger." | `backend/app/modules/accounts/services/co_planning.py:365` |
| Any errors | "Nothing was imported — fix these rows and upload again: {first 25 errors}" with " (and N more)" | `backend/app/modules/accounts/services/co_planning.py:369` |

Codes are matched case-insensitively; commas in numbers are removed; blank cells are zero. The audit entry reads "Plan imported from {file}: {n} rows" (`backend/app/modules/accounts/services/co_planning.py:337`, `backend/app/modules/accounts/services/co_planning.py:360`, `backend/app/modules/accounts/routes/co_controlling.py:125`).

### 5.7 Plan vs actual

Plan is the chosen version's lines for the chosen months. Actual is the posted or reversed journal lines (`JE_LEDGER_STATUSES`) with a cost centre, on revenue or expense ledgers, dated inside the months, excluding the year-end posting type, so CO allocation journals are included (`backend/app/modules/accounts/services/co_planning.py:102`, `backend/app/modules/accounts/models/journal_entry.py:12`, `backend/app/modules/accounts/services/co_planning.py:26`). Variance is actual minus plan; the percentage is empty when the plan is zero (`backend/app/modules/accounts/services/co_planning.py:427`).

| Parameter | Default | Source |
|---|---|---|
| `version_id` | none: the primary version of `financial_year`, else of the financial year of today's date | `backend/app/modules/accounts/services/co_planning.py:381` |
| `from_period`, `to_period` | first and last month of the version's year | `backend/app/modules/accounts/services/co_planning.py:389` |
| `cost_center_id` | none: every cost centre | `backend/app/modules/accounts/services/co_planning.py:399` |
| `include_children` | true: the cost centre and every descendant | `backend/app/modules/accounts/routes/co_controlling.py:133`, `backend/app/modules/accounts/services/controlling.py:200` |

| Condition | Message | Source |
|---|---|---|
| No version given and no primary | "There is no primary plan version for {fy} — create one under Finance › Controlling › Planning." | `backend/app/modules/accounts/services/co_planning.py:387` |
| Month outside the version's year | "Pick months inside {fy} ({first} to {last})." | `backend/app/modules/accounts/services/co_planning.py:392` |
| From after to | "The 'from' month is after the 'to' month — swap them." | `backend/app/modules/accounts/services/co_planning.py:394` |
| Cost centre id not found | "Cost centre not found — it may have been deleted. Reload the list." | `backend/app/modules/accounts/services/co_planning.py:402` |

The response carries the version, the period and date range, rows (cost centre, ledger, account type, plan, actual, variance, variance %), and totals. Rows are ordered by cost centre code, expense before revenue, then ledger code (`backend/app/modules/accounts/services/co_planning.py:429`). The browser asks with the version and the filters, and shows the empty text "No plan or actuals for this selection." (`frontend/src/app/dashboard/finance/controlling/page.tsx:365`, `frontend/src/app/dashboard/finance/controlling/page.tsx:410`).

## 6. Activity rates

An activity rate is the price of an hour of a workstation (or of a cost centre) for one activity type, per financial year and validity window, split into a fixed and a variable part. The activity types are fixed in code and are not a master (`backend/app/modules/accounts/models/co_activity.py:1`).

| Code | Label | Unit | Source |
|---|---|---|---|
| `MCH` | Machine hour | H | `backend/app/modules/accounts/models/co_activity.py:18` |
| `LAB` | Labour hour | H | `backend/app/modules/accounts/models/co_activity.py:19` |
| `SET` | Setup hour | H | `backend/app/modules/accounts/models/co_activity.py:20` |

The total rate is `fixed_rate + variable_rate`, rounded to 4 decimals (`backend/app/modules/accounts/models/co_activity.py:40`). Both parts are zero or more (`backend/app/modules/accounts/schemas/co.py:49`).

### 6.1 Routes

| Method and path | Permission | Behaviour | Source |
|---|---|---|---|
| `GET /accounts/co/activity-types` | Activity Rates: View | The three types with label and unit | `backend/app/modules/accounts/routes/co_controlling.py:142` |
| `GET /accounts/co/activity-rates` | Activity Rates: View | Rates newest financial year first, then by type and start date. Filters: financial year, workstation, cost centre | `backend/app/modules/accounts/routes/co_controlling.py:147`, `backend/app/modules/accounts/services/co_activity.py:144` |
| `POST /accounts/co/activity-rates` | Activity Rates: Create | Creates (201). Audit "{type} rate {rate}/h from {date}" | `backend/app/modules/accounts/routes/co_controlling.py:154` |
| `PUT /accounts/co/activity-rates/{id}` | Activity Rates: Edit | Updates. Audit "{type} rate {old} -> {new}/h" | `backend/app/modules/accounts/routes/co_controlling.py:167` |
| `DELETE /accounts/co/activity-rates/{id}` | Activity Rates: Delete | Deletes with no further check | `backend/app/modules/accounts/routes/co_controlling.py:183` |

A missing rate answers 404 "Activity rate not found — reload the list." (`backend/app/modules/accounts/routes/co_controlling.py:172`).

### 6.2 Validation

Checked by `validate_rate` (`backend/app/modules/accounts/services/co_activity.py:42`).

| Condition | Message | Source |
|---|---|---|
| Unknown activity type | "'{type}' isn't an activity type — use one of MCH (Machine hour), LAB (Labour hour), SET (Setup hour)." | `backend/app/modules/accounts/services/co_activity.py:38` |
| Both or neither of workstation and cost centre | "Pick either a workstation or a cost centre for the rate — exactly one of the two. A workstation's own rate wins over its cost centre's." | `backend/app/modules/accounts/services/co_activity.py:50` |
| Workstation not found | "Workstation #{id} doesn't exist — pick it again from the list." | `backend/app/modules/accounts/services/co_activity.py:53` |
| Cost centre not found | "Cost centre #{id} doesn't exist — pick it again from the list." | `backend/app/modules/accounts/services/co_activity.py:55` |
| No valid-from date | "Give the date the rate is valid from." | `backend/app/modules/accounts/services/co_activity.py:58` |
| Valid to before valid from | "'Valid to' ({to}) is before 'valid from' ({from}) — swap them." | `backend/app/modules/accounts/services/co_activity.py:60` |
| Valid to after the end of the financial year of valid from | "A rate belongs to one financial year: {fy} ends {date}, but 'valid to' is {date}. End it on {date} and add next year's rate separately." | `backend/app/modules/accounts/services/co_activity.py:63` |
| A part below zero | "A rate can't be negative." | `backend/app/modules/accounts/services/co_activity.py:69` |
| Total not above zero | "Enter the fixed and/or variable part of the rate — the total must be more than zero." | `backend/app/modules/accounts/services/co_activity.py:72` |
| Overlap with another rate of the same type for the same workstation (or cost centre) | "This overlaps the existing {type} rate valid {from} to {to} (₹{rate}/h). End that rate the day before {valid from}, or change these dates." | `backend/app/modules/accounts/services/co_activity.py:82` |

The financial year of the rate is taken from `valid_from` (`backend/app/modules/accounts/services/co_activity.py:61`). Dates in these messages print as `dd-Mon-yyyy`, or "open-ended" when empty (`backend/app/modules/accounts/services/co_activity.py:26`). Rates are rounded to 4 decimals (`backend/app/modules/accounts/services/co_activity.py:70`).

### 6.3 Where a rate is used

Lookup of a workstation's hour rate on a date, first that applies (`backend/app/modules/accounts/services/co_activity.py:1`, `backend/app/modules/accounts/services/co_activity.py:92`, `backend/app/modules/accounts/services/co_activity.py:104`):

1. The workstation's own rate for the activity type, valid on the date.
2. The rate of the workstation's cost centre for that type.
3. The workstation's flat hourly rate.

A time log without an activity type is a plain hour: the MCH and LAB rates found separately are added together; if neither has a CO rate, the flat rate is used. `SET` is never part of the plain hour (`backend/app/modules/accounts/services/co_activity.py:23`, `backend/app/modules/accounts/services/co_activity.py:115`).

| Where | Use | Source |
|---|---|---|
| Shop floor time log booking | The log stores the rate valid on the log date, so later revisions do not move the order's cost | `backend/app/modules/production/routes/shop_floor.py:203`, `backend/app/modules/production/routes/shop_floor.py:206` |
| Work-order labour cost | Hours multiplied by the rate stored on each log; a log with no stored rate uses the workstation's current flat rate | `backend/app/modules/production/costing.py:124`, `backend/app/modules/production/costing.py:129` |
| Production BOM list | CO activity prices else the flat hourly rate | `backend/app/modules/production/routes/boms.py:101` |
| Product cost estimate | Routing hours multiplied by the activity price valid on the costing date, else the flat rate | `backend/app/modules/production/cost_estimating.py:84` |

## 7. Allocation cycles (assessment and distribution)

A cycle moves the actual cost of sender cost centres, for one month, onto receiver cost centres. The total profit and loss never changes, only which cost centre carries the cost. Methods and bases are coded; the cycles are Finance data (`backend/app/modules/accounts/models/co_allocation.py:3`).

### 7.1 Fixed values

| Item | Values | Source |
|---|---|---|
| Method | `distribution` ("Distribution (same ledger)"), `assessment` ("Assessment (assessment ledger)") | `backend/app/modules/accounts/models/co_allocation.py:20` |
| Basis | `fixed_percent` ("Fixed percentages"), `headcount` ("Headcount (active users of the receiver's department)"), `activity_hours` ("Activity hours (time logs on the receiver's workstations)") | `backend/app/modules/accounts/models/co_allocation.py:21` |
| Cycle status | `active`, `inactive` | `backend/app/modules/accounts/schemas/co.py:75` |
| Run status | `posted`, `reversed` | `backend/app/modules/accounts/models/co_allocation.py:26` |

A cycle has a unique code up to 30 characters, a name, a method, an assessment ledger (assessment only), optional validity dates, notes, and one or more segments. A segment has a sequence, a name (up to 150), a sender cost centre, an optional list of sender ledgers (empty means every expense ledger), a basis, an activity type (for `activity_hours` only; empty means all), and a list of receivers with optional percent (`backend/app/modules/accounts/models/co_allocation.py:32`, `backend/app/modules/accounts/models/co_allocation.py:47`).

### 7.2 Routes

| Method and path | Permission | Behaviour | Source |
|---|---|---|---|
| `GET /accounts/co/allocation-meta` | Allocations: View | Methods, bases, activity types | `backend/app/modules/accounts/routes/co_controlling.py:197` |
| `GET /accounts/co/allocation-cycles` | Allocations: View | All cycles ordered by code | `backend/app/modules/accounts/routes/co_controlling.py:204` |
| `POST /accounts/co/allocation-cycles` | Allocations: Create | Saves a cycle (201). Audit "Cycle {code} created" | `backend/app/modules/accounts/routes/co_controlling.py:209` |
| `PUT /accounts/co/allocation-cycles/{id}` | Allocations: Edit | Replaces the cycle and all its segments. Audit "Cycle {code} updated" | `backend/app/modules/accounts/routes/co_controlling.py:219`, `backend/app/modules/accounts/services/co_allocation.py:149` |
| `DELETE /accounts/co/allocation-cycles/{id}` | Allocations: Delete | Deletes a cycle that was never run | `backend/app/modules/accounts/routes/co_controlling.py:229` |
| `POST /accounts/co/allocation-cycles/{id}/run` | Allocations: View for a test run; Allocations: Approve for a posting run | Test run or posting run for a period | `backend/app/modules/accounts/routes/co_controlling.py:239` |
| `GET /accounts/co/allocation-runs` | Allocations: View | Runs, newest period first; filters `cycle_id`, `period` | `backend/app/modules/accounts/routes/co_controlling.py:257` |
| `POST /accounts/co/allocation-runs/{id}/reverse` | Feature Allocations › Reverse allocation runs: Cancel | Reverses a posted run; the body needs a reason of 1 to 1000 characters | `backend/app/modules/accounts/routes/co_controlling.py:263`, `backend/app/core/features/accounts_b.py:161` |

The run body is `{ "period": "YYYY-MM", "test_run": true }`; `test_run` defaults to true (`backend/app/modules/accounts/schemas/co.py:80`).

### 7.3 Cycle validation

Applied on create and update (`backend/app/modules/accounts/services/co_allocation.py:49`).

| Condition | Message | Source |
|---|---|---|
| Code or name blank | "Give the cycle a code (e.g. ASSESS-ADMIN) and a name." (the code is stored in upper case) | `backend/app/modules/accounts/services/co_allocation.py:54` |
| Code used by another cycle | "A cycle with code {code} already exists — pick another code." | `backend/app/modules/accounts/services/co_allocation.py:59` |
| Method unknown | "Method must be 'distribution' (same ledgers move) or 'assessment' (one assessment ledger)." | `backend/app/modules/accounts/services/co_allocation.py:61` |
| Status not active or inactive | "Status must be active or inactive." | `backend/app/modules/accounts/services/co_allocation.py:63` |
| Valid to before valid from | "'Valid to' is before 'valid from' — swap them." | `backend/app/modules/accounts/services/co_allocation.py:65` |
| Assessment without a ledger | "An assessment cycle needs its assessment ledger (a secondary-cost expense ledger such as 'Overhead assessed') — pick it." | `backend/app/modules/accounts/services/co_allocation.py:70` |
| Assessment ledger not an active expense posting ledger | "Assessment ledger '{code — name}' must be an active expense posting ledger." | `backend/app/modules/accounts/services/co_allocation.py:73` |
| No segment | "Add at least one segment: a sender cost centre and its receivers." | `backend/app/modules/accounts/services/co_allocation.py:79` |
| Sender missing or unknown | "Segment {n}: pick the sender cost centre." | `backend/app/modules/accounts/services/co_allocation.py:92` |
| Basis unknown | "Segment {n}: basis must be one of fixed_percent, headcount, activity_hours." | `backend/app/modules/accounts/services/co_allocation.py:95` |
| Activity type unknown | "Segment {n}: '{type}' isn't an activity type — use MCH, LAB, SET or leave it blank for all." | `backend/app/modules/accounts/services/co_allocation.py:102` |
| Sender ledger unknown | "Segment {n}: ledger #{id} doesn't exist — pick it again." | `backend/app/modules/accounts/services/co_allocation.py:106` |
| Sender ledger not an expense ledger | "Segment {n}: ledger '{code — name}' isn't an expense ledger — only costs are allocated." | `backend/app/modules/accounts/services/co_allocation.py:108` |
| No receiver | "Segment {n}: add at least one receiver cost centre." | `backend/app/modules/accounts/services/co_allocation.py:111` |
| Receiver blank or unknown | "Segment {n}: a receiver row has no valid cost centre — pick it again." | `backend/app/modules/accounts/services/co_allocation.py:116` |
| Receiver equals sender | "Segment {n}: {cc} is the sender — it can't also receive." | `backend/app/modules/accounts/services/co_allocation.py:118` |
| Receiver listed twice | "Segment {n}: receiver {cc} is listed twice." | `backend/app/modules/accounts/services/co_allocation.py:120` |
| Fixed percent of 0 or less | "Segment {n}: give receiver {cc} a percentage above 0." | `backend/app/modules/accounts/services/co_allocation.py:125` |
| Percentages above 100 | "Segment {n}: the receivers' percentages add up to {total}% — they can't exceed 100%." (a small tolerance of 0.0001 applies) | `backend/app/modules/accounts/services/co_allocation.py:129` |
| Headcount receiver without a department | "Segment {n}: receiver {cc} has no department, so its headcount can't be counted. Set its department under Organization › Cost centres, or use another basis." | `backend/app/modules/accounts/services/co_allocation.py:133` |

An activity type given on a segment whose basis is not `activity_hours` is silently set to none. A distribution cycle clears its assessment ledger (`backend/app/modules/accounts/services/co_allocation.py:99`, `backend/app/modules/accounts/services/co_allocation.py:75`). The segment name defaults to "Segment {n}" and is cut at 150 characters (`backend/app/modules/accounts/services/co_allocation.py:89`, `backend/app/modules/accounts/services/co_allocation.py:136`).

Delete: a cycle that has any run (posted or reversed) answers "Cycle {code} has been run, so it stays for the audit trail — set it Inactive instead." (`backend/app/modules/accounts/services/co_allocation.py:171`). A missing cycle answers "Cycle not found — it may have been deleted. Reload the list." (`backend/app/modules/accounts/services/co_allocation.py:168`).

### 7.4 The test run (what a cycle would post)

`compute` builds the lines for one period without writing (`backend/app/modules/accounts/services/co_allocation.py:264`).

1. The period gives a start and end date. The cycle must be active ("Cycle {code} is inactive — set it Active before running it.") and its validity must overlap the month ("Cycle {code} isn't valid in {period} — check its validity dates.") (`backend/app/modules/accounts/services/co_allocation.py:267`, `backend/app/modules/accounts/services/co_allocation.py:269`).
2. Sender amount of a segment, per ledger: debit minus credit of posted or reversed journal lines on the sender cost centre, on expense ledgers (limited to the segment's ledgers when named), dated inside the month, excluding the year-end posting type and excluding the journals of this same cycle's earlier runs. A re-run after a reversal therefore sends the same amount. Allocations of other cycles do count, so cycles can be run in sequence (`backend/app/modules/accounts/services/co_allocation.py:209`, `backend/app/modules/accounts/services/co_allocation.py:201`).
3. Only ledgers with a positive amount above 0.005 are sent (`backend/app/modules/accounts/services/co_allocation.py:277`).
4. Receivers' weights by basis (`backend/app/modules/accounts/services/co_allocation.py:226`):

| Basis | Weight of each receiver | Source |
|---|---|---|
| `fixed_percent` | The receiver's percent | `backend/app/modules/accounts/services/co_allocation.py:228` |
| `headcount` | Count of active users of the department of the receiver cost centre | `backend/app/modules/accounts/services/co_allocation.py:230` |
| `activity_hours` | Sum of production time-log hours dated in the month on workstations whose cost centre is the receiver (one activity type when the segment names one) | `backend/app/modules/accounts/services/co_allocation.py:237` |

5. A segment whose sender has nothing to allocate adds the message "{segment}: sender {label} has no cost to allocate in {period}." and is skipped (`backend/app/modules/accounts/services/co_allocation.py:287`).
6. A segment whose weights are all zero stops the run: "{segment}: the basis is zero for every receiver in {period} — there are no {active users in the receivers' departments | time-log hours on the receivers' workstations (set each workstation's cost centre) | percentages}. Fix the basis data or change the segment's basis." (`backend/app/modules/accounts/services/co_allocation.py:291`).
7. Lines: for each source (distribution: each sender ledger with its amount; assessment: the assessment ledger with the sender's total), one credit line on the sender cost centre for the amount moved, and one debit line per receiver with a share of 0.005 or more. The remark is "{cycle code} {period} · {segment name}" (`backend/app/modules/accounts/services/co_allocation.py:298`, `backend/app/modules/accounts/services/co_allocation.py:300`, `backend/app/modules/accounts/services/co_allocation.py:304`).
8. Rounding: each share is `amount x weight / 100` for fixed percent or `amount x weight / total weight` otherwise, rounded to 2 decimals. When everything is allocated (the percentages sum to 100 within 0.000001, or any other basis), the last receiver takes the difference so the sender is emptied exactly. When fixed percentages sum to less than 100, the remainder stays on the sender and only the allocated part is credited (`backend/app/modules/accounts/services/co_allocation.py:249`, `backend/app/modules/accounts/services/co_allocation.py:301`).

The result carries the cycle, method, period, posting date (the last day of the month), the segments with sender amount, allocated amount, per-ledger rows and per-receiver rows (basis value, share % to 4 decimals, amount), the lines, the messages and the total allocated (`backend/app/modules/accounts/services/co_allocation.py:323`).

### 7.5 The posting run

`run_cycle` (`backend/app/modules/accounts/services/co_allocation.py:342`):

1. If a posted run of the same cycle and period exists and this is not a test run, it stops: "Cycle {code} is already posted for {period} (run #{id}). Reverse that run first if the period's costs changed, then run it again." (`backend/app/modules/accounts/services/co_allocation.py:346`).
2. It computes as above. A test run returns the preview with `already_posted_run_id` and `test_run` (`backend/app/modules/accounts/services/co_allocation.py:348`).
3. With no lines to post: "Nothing to post: no sender of cycle {code} has cost in {period}. {messages}" (`backend/app/modules/accounts/services/co_allocation.py:354`).
4. It writes a run with status `posted` and the total, then posts one journal through the normal posting function (section 10).
5. The route requires the Approve tick for a posting run before anything is computed; a test run requires only View, and the route rolls the database back after a test run (`backend/app/modules/accounts/routes/co_controlling.py:242`, `backend/app/modules/accounts/routes/co_controlling.py:247`). The audit entry is "Cycle {code} {period} posted {entry number} ({total})" (`backend/app/modules/accounts/routes/co_controlling.py:250`). The response omits the lines (`backend/app/modules/accounts/routes/co_controlling.py:253`).

The browser offers Post allocation after a test run only when the user holds Approve, the cycle is not already posted for the period and the test total is above zero (`frontend/src/app/dashboard/finance/controlling/page.tsx:627`).

### 7.6 Reversal

`reverse_run` (`backend/app/modules/accounts/services/co_allocation.py:374`):

| Condition | Message | Source |
|---|---|---|
| Run not found | "Allocation run not found — reload the list." | `backend/app/modules/accounts/services/co_allocation.py:377` |
| Run not posted | "Run #{id} is already reversed." | `backend/app/modules/accounts/services/co_allocation.py:379` |
| Reason blank | "Give a reason for reversing the allocation — it goes on the audit trail." | `backend/app/modules/accounts/services/co_allocation.py:381` |

It reverses the run's journal with the reversal dated the same day as the original (the last day of the allocated month), sets the run `reversed` and stores the reversal journal, the user, the time and the reason (`backend/app/modules/accounts/services/co_allocation.py:385`, `backend/app/modules/accounts/services/co_allocation.py:387`). The audit entry is "Allocation run reversed: {reason}" (`backend/app/modules/accounts/routes/co_controlling.py:268`). The reversal then goes through the ordinary journal reversal, so its rules apply (posted status, not itself a reversal, not allocated against open bills) (`backend/app/modules/accounts/service.py:336`). After a reversal the cycle can be run again for the period.

## 8. Project budget link (Finance budget on a project)

Finance creates a budget as an internal order. A Project Management project or an R&D project links to one, and everything charged to that budget is the project's spend. The logic is in `project_budget.py`, which is not a route: the callers hold the permission and scope checks (`backend/app/modules/accounts/services/project_budget.py:1`, `backend/app/modules/accounts/services/project_budget.py:11`).

| Figure | Meaning | Source |
|---|---|---|
| committed | Issued purchase orders not yet invoiced (section 4.6) | `backend/app/modules/accounts/services/project_budget.py:5` |
| actual | Posted vouchers carrying the budget (purchase invoices, expenses, journals) | `backend/app/modules/accounts/services/project_budget.py:7` |
| available | budget - actual - committed | `backend/app/modules/accounts/services/project_budget.py:9` |

### 8.1 Functions

| Function | Behaviour | Source |
|---|---|---|
| `budget_options` | Orders that are Open or In progress and held by no other project, plus the project's own current budget; sorted by code; each row has id, code, name, type, status, end date, budget and available amount | `backend/app/modules/accounts/services/project_budget.py:41`, `backend/app/modules/accounts/services/project_budget.py:21` |
| `check_linkable` | Returns the order or raises the messages below | `backend/app/modules/accounts/services/project_budget.py:62` |
| `check_unlinkable` | Refuses when actual or committed spend exists | `backend/app/modules/accounts/services/project_budget.py:85` |
| `budget_spend` | Budget, committed, actual, available, open POs, per-ledger actuals and the 25 most recent posted lines; `linked` is false when the project has no budget | `backend/app/modules/accounts/services/project_budget.py:95`, `backend/app/modules/accounts/services/project_budget.py:23` |
| `can_see_ledger` | Ledger accounts and voucher lines are shown only to users who may view Internal Orders or Financial Reports | `backend/app/modules/accounts/services/project_budget.py:78` |

| Condition | Message | Source |
|---|---|---|
| Order id not found | "Finance budget #{id} doesn't exist — it may have been deleted. Pick the budget again from the list." | `backend/app/modules/accounts/services/project_budget.py:66` |
| Order not Open or In progress | "Budget {code} is {label} in Finance — only Open or In progress budgets can be linked. Ask Finance to reopen it, or pick another budget." | `backend/app/modules/accounts/services/project_budget.py:71` |
| Order held by another project | "Budget {code} is already linked to {project {code} | R&D project {number}}. One budget belongs to one project so spend is not counted twice — ask Finance to create a separate budget for this project." | `backend/app/modules/accounts/services/project_budget.py:74`, `backend/app/modules/accounts/services/project_budget.py:34`, `backend/app/modules/accounts/services/project_budget.py:37` |
| Unlink or switch with spend booked | "Budget {code} already has spend booked (posted vouchers or open purchase orders), so the project can't move to another budget. Ask Finance to change the amount on that budget instead." | `backend/app/modules/accounts/services/project_budget.py:91` |

When the order is the project's own current budget, `check_linkable` returns it without checks (`backend/app/modules/accounts/services/project_budget.py:67`). The holders are taken from the projects table of Project Management and the not-deleted R&D projects (`backend/app/modules/accounts/services/project_budget.py:32`, `backend/app/modules/accounts/services/project_budget.py:35`).

### 8.2 Call sites in Project Management

| Route | What it does with the budget | Source |
|---|---|---|
| `GET /projects/budget-options` | Needs All Projects view. With a project: the project must be manageable by the user and the user must be management; without a project: management is needed. Returns `budget_options` | `backend/app/modules/projects/routes/project.py:233`, `backend/app/modules/projects/routes/project.py:243`, `backend/app/modules/projects/routes/project.py:244`, `backend/app/modules/projects/routes/project.py:247`, `backend/app/modules/projects/routes/project.py:248` |
| Project update | A change of `internal_order_id` needs management, checks `check_linkable` (HTTP 422 with the message), and `check_unlinkable` on the old order (HTTP 409). It writes the audit line "Finance budget changed from {old} to {new} ({name}) by {user}.", "Finance budget {code} ({name}) linked by ..." or "Finance budget {code} unlinked by ..." | `backend/app/modules/projects/routes/project.py:251`, `backend/app/modules/projects/routes/project.py:467`, `backend/app/modules/projects/routes/project.py:469`, `backend/app/modules/projects/routes/project.py:470`, `backend/app/modules/projects/routes/project.py:475`, `backend/app/modules/projects/routes/project.py:478`, `backend/app/modules/projects/routes/project.py:481` |
| `GET /projects/{id}/budget` | Needs the Overview tab. Returns `budget_spend`, with ledger detail only when `can_see_ledger` | `backend/app/modules/projects/routes/project.py:674`, `backend/app/modules/projects/routes/project.py:678` |

### 8.3 Call sites in R&D

| Route | What it does with the budget | Source |
|---|---|---|
| `GET /rnd/projects/budget-options` | Needs R&D access. With a project: R&D Projects Edit; without: R&D Projects Create (else 403 with a message naming the permission). The project's current budget stays listed unless it is the order the system opened | `backend/app/modules/rnd/routes/projects.py:259`, `backend/app/modules/rnd/routes/projects.py:268`, `backend/app/modules/rnd/routes/projects.py:269`, `backend/app/modules/rnd/routes/projects.py:271`, `backend/app/modules/rnd/routes/projects.py:274` |
| Budget change on an R&D project | `check_unlinkable` on the current order (409), `check_linkable` on the new one (422); linking a Finance budget clears the typed amount; a typed amount is refused while a Finance budget is linked: "The budget comes from Finance budget {code} — ask Finance to change the amount there, or unlink the budget first." | `backend/app/modules/rnd/routes/projects.py:391`, `backend/app/modules/rnd/routes/projects.py:399`, `backend/app/modules/rnd/routes/projects.py:402`, `backend/app/modules/rnd/routes/projects.py:405`, `backend/app/modules/rnd/routes/projects.py:408` |
| `GET /rnd/projects/{id}/budget` | Hides the figures for a user who may not see costs; otherwise `budget_spend`. With no linked order and a typed amount it shows the typed amount as budget, with actual and commitment 0 | `backend/app/modules/rnd/routes/projects.py:411`, `backend/app/modules/rnd/routes/projects.py:415`, `backend/app/modules/rnd/routes/projects.py:417`, `backend/app/modules/rnd/routes/projects.py:418` |

R&D also opens an internal order automatically. The first time something is charged to an R&D prototype or research project, one order of type `development` and code `IO-{project number}` is created, with the project's dates and budget amount, status `open`, and the project remembers it. Requesters never pick it (`backend/app/modules/rnd/internal_order_link.py:1`, `backend/app/modules/rnd/internal_order_link.py:49`, `backend/app/modules/rnd/internal_order_link.py:54`). A Finance budget linked by the project is told apart by the description: an auto order has a description that starts with a fixed marker (`backend/app/modules/rnd/internal_order_link.py:74`). The requisition's internal order flows onto the purchase order when the PO is drafted without one, so the commitment shows in Controlling (`backend/app/modules/p2p/account_assignment.py:1`).

## 9. Costing sheet and the overhead run

The costing sheet has a fixed structure of two rows: a percentage on material and a percentage on labour or machine cost. The percentages are Finance data per plant with a validity window; a row with no plant applies to every plant that has none of its own (`backend/app/modules/accounts/models/co_overhead.py:3`).

### 9.1 Routes

| Method and path | Permission | Behaviour | Source |
|---|---|---|---|
| `GET /accounts/co/costing-sheet` | Overhead: View | Rows ordered by plant then newest start date; the plant shows "All plants" when empty | `backend/app/modules/accounts/routes/co_controlling.py:275`, `backend/app/modules/accounts/services/co_overhead.py:85` |
| `POST /accounts/co/costing-sheet` | Overhead: Create | Creates a row (201). Audit "Overhead {m}% material / {l}% labour from {date}" | `backend/app/modules/accounts/routes/co_controlling.py:280` |
| `PUT /accounts/co/costing-sheet/{id}` | Overhead: Edit | Updates a row | `backend/app/modules/accounts/routes/co_controlling.py:293` |
| `DELETE /accounts/co/costing-sheet/{id}` | Overhead: Delete | Deletes a row no run used | `backend/app/modules/accounts/routes/co_controlling.py:308` |
| `POST /accounts/co/overhead-runs` | Overhead: View for a test run; Overhead: Approve for an apply run | Test run or apply for a period | `backend/app/modules/accounts/routes/co_controlling.py:325` |
| `GET /accounts/co/overhead-runs` | Overhead: View | Runs, newest period first | `backend/app/modules/accounts/routes/co_controlling.py:342` |
| `GET /accounts/co/overhead-runs/{id}` | Overhead: View | One run with its work-order lines | `backend/app/modules/accounts/routes/co_controlling.py:347` |
| `POST /accounts/co/overhead-runs/{id}/reverse` | Feature Overhead › Reverse overhead runs: Cancel | Reverses a posted run; reason 1 to 1000 characters | `backend/app/modules/accounts/routes/co_controlling.py:354`, `backend/app/core/features/accounts_b.py:168` |

The browser shows no Delete action for costing-sheet rows; its rows offer only Edit (`frontend/src/app/dashboard/finance/controlling/page.tsx:780`).

### 9.2 Row validation

Applied by `validate_sheet_rate` (`backend/app/modules/accounts/services/co_overhead.py:36`).

| Condition | Message | Source |
|---|---|---|
| Plant not found | "Plant #{id} doesn't exist — pick it again from the list." | `backend/app/modules/accounts/services/co_overhead.py:41` |
| No start date | "Give the date the overhead rates apply from." | `backend/app/modules/accounts/services/co_overhead.py:44` |
| End before start | "'Valid to' ({to}) is before 'valid from' ({from}) — swap them." | `backend/app/modules/accounts/services/co_overhead.py:46` |
| A percentage below 0 or above 500 | "{Material overhead | Labour overhead} % must be between 0 and 500." | `backend/app/modules/accounts/services/co_overhead.py:50` |
| Overlap with another row of the same plant (or another company-wide row) | "This overlaps the existing costing-sheet row valid {from} to {to} for the same plant. End that row the day before {valid from}, or change these dates." | `backend/app/modules/accounts/services/co_overhead.py:59` |
| Delete of a row that a run line used | 409 "Overhead runs have used this row, so it stays for the audit trail — end it with a 'valid to' date and add a new row instead." | `backend/app/modules/accounts/routes/co_controlling.py:317` |
| Row not found | 404 "Costing-sheet row not found — reload the list." | `backend/app/modules/accounts/routes/co_controlling.py:298` |

Percentages are rounded to 3 decimals (`backend/app/modules/accounts/services/co_overhead.py:51`). The request schema also limits both to 0 to 500 (`backend/app/modules/accounts/schemas/co.py:89`).

### 9.3 Which row applies

For a plant and a date: the plant's own row valid on the date, else the company-wide row valid on the date, else no overhead (`backend/app/modules/accounts/services/co_overhead.py:64`). `overhead_for` then computes `material x material % / 100` and `labour x labour % / 100`, each rounded to 2 decimals (`backend/app/modules/accounts/services/co_overhead.py:74`). Product cost estimates use the same function (`backend/app/modules/production/cost_estimating.py:56`).

### 9.4 The period-end run

For a month, every work order that is not deleted and not cancelled and has material or labour booked in the month gets an overhead charge (`backend/app/modules/accounts/services/co_overhead.py:128`).

- Material base = issues minus returns of the work order dated in the month, never below zero (`backend/app/modules/accounts/services/co_overhead.py:107`, `backend/app/modules/accounts/services/co_overhead.py:141`).
- Labour base = for each time log dated in the month, hours multiplied by the log's stored rate (`backend/app/modules/accounts/services/co_overhead.py:116`).
- The sheet row is looked up for the work order's plant on the month's last day (`backend/app/modules/accounts/services/co_overhead.py:142`).
- Work orders with an overhead of zero or less are left out (`backend/app/modules/accounts/services/co_overhead.py:145`).
- Work orders with cost but no sheet row are counted, and the message "{n} work order(s) with cost in {period} have no costing-sheet row for their plant on {date} — they get no overhead. Add a row under Overhead › Costing sheet." is shown (`backend/app/modules/accounts/services/co_overhead.py:151`).
- Rows are ordered by work order number (`backend/app/modules/accounts/services/co_overhead.py:149`).

Applying (not a test run) (`backend/app/modules/accounts/services/co_overhead.py:158`):

| Condition | Message | Source |
|---|---|---|
| A posted run of the period exists | "Overhead is already applied for {period} (run #{id}). Reverse that run first if the month's costs or the costing sheet changed, then run it again." | `backend/app/modules/accounts/services/co_overhead.py:163` |
| No work order qualifies | "No overhead to apply for {period}: no work order has material or labour in that month with a costing-sheet row. {messages}" | `backend/app/modules/accounts/services/co_overhead.py:171` |

The run creates a run (status `posted`, total) and, per work order, one run line and one work-order cost posting with posting type `overhead`, dated the last day of the month, quantity 0, cost source `costing_sheet`, amount equal to the overhead, and the remark "Overhead {period}: {m}% on material {base} + {l}% on labour {base}" (`backend/app/modules/accounts/services/co_overhead.py:173`, `backend/app/modules/accounts/services/co_overhead.py:177`). No ledger entry is created. The route writes the audit entry "Overhead {period} applied to {n} work orders ({total})" (`backend/app/modules/accounts/routes/co_controlling.py:336`).

Reversal (`backend/app/modules/accounts/services/co_overhead.py:196`):

| Condition | Message | Source |
|---|---|---|
| Run not found | "Overhead run not found — reload the list." | `backend/app/modules/accounts/services/co_overhead.py:202` |
| Run not posted | "Overhead run #{id} is already reversed." | `backend/app/modules/accounts/services/co_overhead.py:204` |
| Reason blank | "Give a reason for reversing the overhead run — it goes on the audit trail." | `backend/app/modules/accounts/services/co_overhead.py:206` |
| The period is closed in Period Close | "Period {period} is closed, and its closing stock (WIP) already includes this overhead. Reopen the period first (Finance › Journals › Period Close) if it really must change." | `backend/app/modules/accounts/services/co_overhead.py:209` |

A reversal writes one posting per line with type `overhead_reversal`, dated the last day of the run's month, with the amount of the line and the remark "Reversal of overhead {period}: {reason}" cut at 500 characters. The run becomes `reversed` with user, time and reason (`backend/app/modules/accounts/services/co_overhead.py:212`, `backend/app/modules/accounts/services/co_overhead.py:221`). Overhead applied to an order is the sum of `overhead` less `overhead_reversal` postings (`backend/app/modules/accounts/services/co_overhead.py:250`).

### 9.5 Where overhead shows up

Overhead becomes part of the work order's actual cost, its open WIP and the closing-stock WIP lines; it is also in the plan and actual of the order variance and in profitability cost (`backend/app/modules/production/costing.py:166`, `backend/app/modules/production/costing.py:249`, `backend/app/modules/accounts/services/profitability.py:97`, `backend/app/modules/accounts/services/profitability.py:209`). See [costing-and-inventory-accounting.md](costing-and-inventory-accounting.md).

## 10. Money rules: what controlling posts to the ledger

Only the allocation run posts a journal. Nothing else in this document writes a ledger entry (`backend/app/modules/accounts/models/co_overhead.py:10`, `backend/app/modules/accounts/models/co_planning.py:3`).

| Item | Rule | Source |
|---|---|---|
| Posting type and voucher type | Posting type `co_allocation`, voucher type `journal` | `backend/app/modules/accounts/services/co_allocation.py:36`, `backend/app/modules/accounts/services/co_allocation.py:363`, `backend/app/modules/accounts/models/journal_entry.py:18` |
| Reference | Reference document type `co_allocation_run`, reference id = the run id | `backend/app/modules/accounts/services/co_allocation.py:35`, `backend/app/modules/accounts/services/co_allocation.py:365` |
| Posting date | The last day of the allocated month | `backend/app/modules/accounts/services/co_allocation.py:324` |
| Description | "CO {distribution | assessment} {code} — {name} ({period})" | `backend/app/modules/accounts/services/co_allocation.py:364` |
| Distribution lines | For each sender ledger: credit on the sender cost centre, debit on each receiver cost centre, same ledger | `backend/app/modules/accounts/services/co_allocation.py:298`, `backend/app/modules/accounts/services/co_allocation.py:305` |
| Assessment lines | One assessment ledger: credit on the sender cost centre for the sender's total, debit on each receiver. The sender's original ledgers are not touched | `backend/app/modules/accounts/services/co_allocation.py:298` |
| Effect on the P&L | None: within each ledger the debits equal the credits | `backend/app/modules/accounts/models/co_allocation.py:9` |
| Rounding | 2 decimals; the last receiver takes the rounding when everything is allocated | `backend/app/modules/accounts/services/co_allocation.py:249` |
| Balance check | The journal must balance to 2 decimals: "Journal entry is out of balance — total debit {d} does not equal total credit {c} (difference {x})." | `backend/app/modules/accounts/service.py:134`, `backend/app/modules/accounts/service.py:135` |
| Financial year and period lock | The posting date must be postable and the period open: "Period {period} is closed — cannot post. Ask someone with Finance › Period Close › Approve to reopen it (Finance › Journals › Period Close) if this posting is genuinely needed." and "Period {period} is locked for GL account '{code — name}' — cannot post." | `backend/app/modules/accounts/service.py:171`, `backend/app/modules/accounts/service.py:142`, `backend/app/modules/accounts/service.py:150` |
| Cost-centre checks | Active and valid on the posting date for every cost centre on every line; no "Cost object required" enforcement on this posting type | `backend/app/modules/accounts/service.py:229`, `backend/app/modules/accounts/services/controlling.py:76` |
| Profit centre | Derived per line from its cost centre (section 3.5), so an allocation between cost centres of different profit centres moves cost between profit centres | `backend/app/modules/accounts/service.py:155` |
| Tax | None. No GST is involved | `backend/app/modules/accounts/services/co_allocation.py:305` |
| Reversal | The original journal reversed by a counter journal dated the same day; the cost-centre checks are skipped for a reversal; the period lock still applies | `backend/app/modules/accounts/services/co_allocation.py:385`, `backend/app/modules/accounts/service.py:229`, `backend/app/modules/accounts/service.py:171` |

A run is not blocked for a month that has not yet ended; the code does not compare the period with today's date (`backend/app/modules/accounts/services/co_allocation.py:264`).

## 11. Profit centres

A profit centre is a slice of the business that earns and spends on its own: a plant, or a business line inside a plant (`backend/app/modules/organization/models/profit_center.py:3`).

| Item | Rule | Source |
|---|---|---|
| Code | Unique, up to 30 characters; the route stores it in upper case | `backend/app/modules/organization/models/profit_center.py:31`, `backend/app/modules/accounts/routes/profit_centers.py:133` |
| Name | Required; up to 150 characters | `backend/app/modules/organization/models/profit_center.py:32`, `backend/app/modules/accounts/routes/profit_centers.py:135` |
| Business line | `machines` ("New machines"), `service` ("Service"), `spares` ("Spares"), `corporate` ("Corporate / common"); default `corporate` | `backend/app/modules/organization/models/profit_center.py:20`, `backend/app/modules/organization/models/profit_center.py:21`, `backend/app/modules/accounts/routes/profit_centers.py:34` |
| Description | Optional text, returned by the list | `backend/app/modules/organization/models/profit_center.py:44`, `backend/app/modules/accounts/routes/profit_centers.py:89` |
| Plant | A branch; empty means company-wide | `backend/app/modules/organization/models/profit_center.py:34` |
| Parent, person responsible | Optional | `backend/app/modules/organization/models/profit_center.py:36`, `backend/app/modules/organization/models/profit_center.py:37` |
| Validity | Optional from and to dates | `backend/app/modules/organization/models/profit_center.py:38` |
| Status | `active` or `inactive` | `backend/app/modules/organization/models/profit_center.py:24` |
| Default | At most one company default; setting a new default clears the old one | `backend/app/modules/accounts/services/profit_centers.py:220` |

The create form sends no responsible person and the form's Business line defaults to "machines" (`frontend/src/components/finance/ProfitabilityTabs.tsx:40`, `frontend/src/components/finance/ProfitabilityTabs.tsx:77`).

### 11.1 Routes

All under `/api/v1/accounts/profit-centers` (`backend/app/modules/accounts/routes/profit_centers.py:27`).

| Method and path | Permission | Behaviour | Source |
|---|---|---|---|
| `GET ""` | Profit Centres: View, or Financial Reports: View | List by code, with business line label, plant, parent, cost centre codes and plants that default to it | `backend/app/modules/accounts/routes/profit_centers.py:110`, `backend/app/modules/accounts/routes/profit_centers.py:71` |
| `GET /meta` | Same | Business lines, plants, cost centres | `backend/app/modules/accounts/routes/profit_centers.py:116` |
| `POST ""` | Profit Centres: Create | Creates | `backend/app/modules/accounts/routes/profit_centers.py:129` |
| `PATCH /{id}` | Profit Centres: Edit | Updates | `backend/app/modules/accounts/routes/profit_centers.py:148` |
| `DELETE /{id}` | Profit Centres: Delete | Deletes an unused profit centre | `backend/app/modules/accounts/routes/profit_centers.py:169` |
| `POST /assign` | Feature Profit Centres › Assign and re-derive: Edit | Sets a cost centre's profit centre, or a plant's default; null clears | `backend/app/modules/accounts/routes/profit_centers.py:183` |
| `POST /rederive` | Same feature | Fills the profit centre on posted lines that have none | `backend/app/modules/accounts/routes/profit_centers.py:206` |
| `GET /report/pl` | Financial Reports: View, or feature Profit Centres › Profit centre P&L: View | Profit and loss by profit centre, plant or business line | `backend/app/modules/accounts/routes/profit_centers.py:217`, `backend/app/modules/accounts/routes/profit_centers.py:95` |
| `GET /report/line-items` | Same as the P&L | Posted lines of one profit centre, or the unassigned lines | `backend/app/modules/accounts/routes/profit_centers.py:226` |

### 11.2 Validation messages

| Condition | Message | Source |
|---|---|---|
| Name blank on create | 400 "Give the profit centre a name (e.g. 'Plant 1 — New machines')." | `backend/app/modules/accounts/routes/profit_centers.py:136` |
| No code | "Give the profit centre a code (e.g. PC-P1-MAC)." | `backend/app/modules/accounts/services/profit_centers.py:190` |
| Code already used (case-insensitive) | "Profit centre code '{code}' is already used — codes must be unique." | `backend/app/modules/accounts/services/profit_centers.py:195` |
| Business line unknown | "Business line '{x}' isn't known — pick one of: New machines, Service, Spares, Corporate / common." | `backend/app/modules/accounts/services/profit_centers.py:198` |
| Status unknown | "Status '{x}' isn't valid — use active or inactive." | `backend/app/modules/accounts/services/profit_centers.py:202` |
| Valid to before valid from | "'Valid to' is before 'Valid from' — fix the validity period." | `backend/app/modules/accounts/services/profit_centers.py:206` |
| Parent not found | "Parent profit centre #{id} doesn't exist." | `backend/app/modules/accounts/services/profit_centers.py:212` |
| Parent would make a loop | "That parent would make the profit centre its own parent (a loop in the hierarchy). Pick another parent." | `backend/app/modules/accounts/services/profit_centers.py:215` |
| Code changed after journal lines use it | "{code} already has postings — its code can't change. Change the name instead." (only when the profit centre has any use and a journal line points at it) | `backend/app/modules/accounts/routes/profit_centers.py:157`, `backend/app/modules/accounts/routes/profit_centers.py:160` |
| Delete of a profit centre in use | 409 "{code} is in use (journal lines, cost centres, plants or child profit centres point at it), so it can't be deleted. Set it to inactive or give it a 'valid to' date instead." | `backend/app/modules/accounts/routes/profit_centers.py:174`, `backend/app/modules/accounts/services/profit_centers.py:227` |
| Not found | 404 "Profit centre not found — reload the list." | `backend/app/modules/accounts/routes/profit_centers.py:106` |
| Assign with both or neither of cost centre and plant | 400 "Pick either a cost centre or a plant to assign." | `backend/app/modules/accounts/routes/profit_centers.py:187` |
| Assign: cost centre or plant not found | 404 "Cost centre not found." / "Plant not found." | `backend/app/modules/accounts/routes/profit_centers.py:193`, `backend/app/modules/accounts/routes/profit_centers.py:199` |
| Explicit profit centre on a journal line not found | "{where}: profit centre #{id} doesn't exist — pick it again from the list." | `backend/app/modules/accounts/services/profit_centers.py:60` |
| Explicit profit centre inactive | "{where}: profit centre {code} — {name} is inactive. Pick an active profit centre, or reactivate it under Finance › Controlling › Profit Centres." | `backend/app/modules/accounts/services/profit_centers.py:62` |
| Explicit profit centre outside validity | "{where}: profit centre {code} is valid {from} to {to}, not on {date}. Pick another profit centre or extend its validity under Finance › Controlling › Profit Centres." | `backend/app/modules/accounts/services/profit_centers.py:67` |

Audit entries: create "{code} — {name}", update "{code}: {changed field names}", delete "{code} — {name}", assignment "{code}: profit centre → {id or none}" on the cost centre (or "default profit centre" on the plant), and re-derive "Filled profit centre on {n} posted line(s)" (`backend/app/modules/accounts/routes/profit_centers.py:143`, `backend/app/modules/accounts/routes/profit_centers.py:164`, `backend/app/modules/accounts/routes/profit_centers.py:177`, `backend/app/modules/accounts/routes/profit_centers.py:195`, `backend/app/modules/accounts/routes/profit_centers.py:201`, `backend/app/modules/accounts/routes/profit_centers.py:211`).

### 11.3 Fill blanks on past postings

`rederive` selects posted or reversed journal lines with no profit centre, optionally limited by date, derives their profit centre with today's master data, and sets it only when a profit centre is found. A profit centre already on a line is never changed, and balances do not move. It returns `lines_updated` and `lines_still_unassigned` (`backend/app/modules/accounts/services/profit_centers.py:235`). The browser asks for confirmation with the text "Posted journal lines that have no profit centre get one derived with today's master data. Lines that already have one are never changed, and balances don't move." and then reports the two counts (`frontend/src/components/finance/ProfitabilityTabs.tsx:183`, `frontend/src/components/finance/ProfitabilityTabs.tsx:189`).

### 11.4 Profit centre P&L

`GET /report/pl` takes `from_date`, `to_date` (default: start of the financial year of the "to" date, and today) and `group_by` (`profit_center`, `plant` or `segment`; default `profit_center`) (`backend/app/modules/accounts/routes/profit_centers.py:219`, `backend/app/modules/accounts/services/profit_centers.py:264`). Any other value answers 400 "Group by must be profit_center, plant or segment." (`backend/app/modules/accounts/services/profit_centers.py:280`).

- Source: posted or reversed journal lines excluding the year-end posting type, summed per profit centre and ledger (`backend/app/modules/accounts/services/profit_centers.py:307`).
- Each ledger rolls up to its Schedule III P&L head. Only P&L heads count. Income heads are credit minus debit, expense heads debit minus credit; zero amounts are dropped (`backend/app/modules/accounts/services/profit_centers.py:318`, `backend/app/modules/accounts/services/profit_centers.py:323`, `backend/app/modules/accounts/services/profit_centers.py:326`).
- Columns are the grouping values plus "Unassigned" (lines with no profit centre). Plant grouping gives the plant, or "Company-wide" for a profit centre without a plant (`backend/app/modules/accounts/services/profit_centers.py:285`, `backend/app/modules/accounts/services/profit_centers.py:301`).
- Rows follow the income heads, the expense heads, then tax expense. Totals per column: total income, total expenses and profit (income less expenses) (`backend/app/modules/accounts/services/profit_centers.py:339`, `backend/app/modules/accounts/services/profit_centers.py:347`).
- The response flags `unassigned_lines`. The screen then warns: "Some posted lines have no profit centre (column "Unassigned"). Set a company default profit centre and use "Fill blanks on past postings" under Profit Centres." (`backend/app/modules/accounts/services/profit_centers.py:356`, `frontend/src/components/finance/ProfitabilityTabs.tsx:283`).
- The docstring states that column totals reconcile to the company P&L for the same dates, because the report reads the same lines (`backend/app/modules/accounts/services/profit_centers.py:18`).

The line-items route returns up to 2000 lines of a profit centre (or of the unassigned lines when no id is given) with debit, credit and totals, and a `truncated` flag (`backend/app/modules/accounts/services/profit_centers.py:360`, `backend/app/modules/accounts/services/profit_centers.py:385`). No screen in `frontend/src` calls this route.

## 12. Profitability (contribution margin)

Read-only. Gated by Profitability: View. The report is under `/api/v1/accounts/reports/profitability` (`backend/app/modules/accounts/routes/profitability.py:16`, `backend/app/modules/accounts/routes/profitability.py:22`).

| Route | Permission | Parameters | Source |
|---|---|---|---|
| `GET /accounts/reports/profitability` | Profitability: View | `group_by` (default `sales_order`; `sales_order`, `machine`, `product`, `customer`), `from_date`, `to_date` | `backend/app/modules/accounts/routes/profitability.py:19`, `backend/app/modules/accounts/services/profitability.py:34` |
| `GET /accounts/reports/profitability/line-items` | Feature Profitability › Line-item drill-down: View | `group_by`, `key`, dates | `backend/app/modules/accounts/routes/profitability.py:28` |

Errors: "Group by must be one of: sales_order, machine, product, customer." and, with both dates, "The 'from' date is after the 'to' date." (`backend/app/modules/accounts/services/profitability.py:290`, `backend/app/modules/accounts/services/profitability.py:292`).

### 12.1 What counts as revenue and cost

With no dates, everything is life to date. With dates, revenue falls by invoice date and cost by posting, log or issue date inside the range (`backend/app/modules/accounts/services/profitability.py:24`).

| Kind | Source | Rule | Source |
|---|---|---|---|
| Revenue `sales_invoice` | Posted sales invoices linked to a sales order | The taxable amount of each link, multiplied by one minus the credited share | `backend/app/modules/accounts/services/profitability.py:169`, `backend/app/modules/accounts/services/profitability.py:179` |
| Revenue `service_invoice` | Posted sales invoices raised from a service request | The sum of the taxable amounts of the invoice lines, else the invoice amount; the machine is the request's machine; no sales order | `backend/app/modules/accounts/services/profitability.py:184`, `backend/app/modules/accounts/services/profitability.py:186` |
| Revenue `sales_invoice_unlinked` | Any other posted sales invoice | The same amount; the customer only ("Not linked") | `backend/app/modules/accounts/services/profitability.py:196` |
| `production_cost` | Work orders of an RRV build or tagged to a machine, not deleted and not cancelled | Material issued less returned, plus labour, plus overhead; for a sub-assembly order of a build, the cost already received into stock is taken off, because it reaches the main order again as an issue | `backend/app/modules/accounts/services/profitability.py:201`, `backend/app/modules/accounts/services/profitability.py:209`, `backend/app/modules/accounts/services/profitability.py:212` |
| `direct_cost` | Material issued from Store to a machine, not through a work order or a service request, not of issue type `job_work` | The absolute value of the issue's stock ledger rows | `backend/app/modules/accounts/services/profitability.py:226`, `backend/app/modules/accounts/services/profitability.py:233`, `backend/app/modules/accounts/services/profitability.py:235` |
| `service_cost` | Service requests with a material cost above zero | The actual material cost of the request, dated by its creation date | `backend/app/modules/accounts/services/profitability.py:246`, `backend/app/modules/accounts/services/profitability.py:251` |

The credited share of a sales invoice is the sum of the taxable amounts of its posted credit notes divided by the invoice amount, never below zero; with an invoice amount of zero the factor is 1 (`backend/app/modules/accounts/services/profitability.py:60`). A sales order and a machine are linked through the delivery schedule rows tagged with the machine, else through the RRV build (`backend/app/modules/accounts/services/profitability.py:144`). A service request billed on an invoice is counted in its cost even when its creation date lies outside the dates (`backend/app/modules/accounts/services/profitability.py:248`).

### 12.2 The report

Each row has revenue, production cost, direct cost, service cost, total cost, contribution margin (revenue less cost) and margin percentage (empty when revenue is nearly zero). Rows are ordered by revenue descending with the "Not linked" row last (`backend/app/modules/accounts/services/profitability.py:304`, `backend/app/modules/accounts/services/profitability.py:316`). Totals and a total margin percentage close the report (`backend/app/modules/accounts/services/profitability.py:319`).

For the sales-order grouping each row also carries a quoted figure (`_quoted`): quoted revenue is the order's taxable total; planned cost is the sum over order lines (freight lines skipped) of quantity multiplied by the product's standard price valid on the order's confirmation date (or creation date); lines without a standard price are listed in `lines_without_standard_price`; quoted margin and quoted margin % follow; the deviation is the actual margin % less the quoted margin % in percentage points (`backend/app/modules/accounts/services/profitability.py:326`, `backend/app/modules/accounts/services/profitability.py:331`, `backend/app/modules/accounts/services/profitability.py:333`, `backend/app/modules/accounts/services/profitability.py:345`). The screen marks a planned cost with an asterisk when lines lack a price and explains: "* some order lines have no standard price yet — release a cost estimate for that product (Cost Estimates tab)." (`frontend/src/components/finance/ProfitabilityTabs.tsx:397`, `frontend/src/components/finance/ProfitabilityTabs.tsx:406`).

The line-items route returns the revenue and cost items of one row (the `key`; an empty, "null" or "none" key means the "Not linked" row), revenue first, then by date and reference (`backend/app/modules/accounts/services/profitability.py:351`, `backend/app/modules/accounts/services/profitability.py:359`, `backend/app/modules/accounts/services/profitability.py:363`). The Items drill-down kinds are labelled Revenue, Production cost, Direct material and Service spares (`frontend/src/components/finance/ProfitabilityTabs.tsx:326`).

## 13. Controlling reports on Finance › Reports

The routes below sit under `/api/v1/accounts/reports` in `controlling.py`. They read posted or reversed lines only (`backend/app/modules/accounts/routes/controlling.py:14`, `backend/app/modules/accounts/services/controlling.py:19`). The screens are documented in [statements-and-mis.md](statements-and-mis.md).

| Route | Permission | Behaviour | Source |
|---|---|---|---|
| `GET /accounts/reports/cost-center-actuals` | Financial Reports: View | Cost centre by ledger actuals (debit minus credit) for revenue and expense ledgers. Parameters: dates, `cost_center_id`, `include_children` (default true) | `backend/app/modules/accounts/routes/controlling.py:17`, `backend/app/modules/accounts/services/controlling.py:305` |
| `GET /accounts/reports/cost-center-line-items` | Financial Reports: View | Line items of one cost centre (optionally with sub-centres and one ledger), oldest first with a running total. `include_children` defaults to false here | `backend/app/modules/accounts/routes/controlling.py:28`, `backend/app/modules/accounts/services/controlling.py:238` |
| `GET /accounts/reports/internal-orders` | Financial Reports: View, or Internal Orders: View | Budget, actual, commitment, available and consumed % per order; filters `to_date` and `status` | `backend/app/modules/accounts/routes/controlling.py:40`, `backend/app/modules/accounts/services/controlling.py:431` |
| `GET /accounts/reports/internal-orders/{id}` | Same | Parameters `from_date` (limits the line items) and `to_date`. One order: summary, allowed status moves, actual by ledger, open POs, line items | `backend/app/modules/accounts/routes/controlling.py:50`, `backend/app/modules/accounts/services/controlling.py:446` |

Details:

- Dates default to the start of the financial year of the "to" date and today. A "from" date after the "to" date answers "The 'from' date is after the 'to' date — swap them." (`backend/app/modules/accounts/services/controlling.py:218`).
- A cost centre report with a chosen centre gives one column per centre in the tree plus a group total; without one, every centre with postings plus an "Unassigned" column for P&L lines with no cost centre. Revenue ledgers are included with expense ledgers, expense rows first (`backend/app/modules/accounts/services/controlling.py:305`, `backend/app/modules/accounts/services/controlling.py:354`).
- The cost centre tree is the centre and all its descendants by `parent_cost_center_id` (`backend/app/modules/accounts/services/controlling.py:200`).
- The line-item function accepts `cost_center` or `internal_order`. For an order with no "from" date the whole life is shown. Errors: "Cost centre not found — it may have been deleted. Reload the list.", "Internal order not found — it may have been deleted. Reload the list." and "object_type must be 'cost_center' or 'internal_order'." (`backend/app/modules/accounts/services/controlling.py:244`, `backend/app/modules/accounts/services/controlling.py:252`, `backend/app/modules/accounts/services/controlling.py:261`).
- Line rows carry entry number, voucher type, posting type, date, status, ledger, cost centre, order, party name (vendor or customer), description (line remark else entry description), debit, credit and the running total (`backend/app/modules/accounts/services/controlling.py:285`).
- The journal list can be filtered by a cost centre (with children) or an internal order through `journal_line_filter` (`backend/app/modules/accounts/services/controlling.py:472`).

## 14. Who can do what

Permission ids are `accounts:<tab>:<action>` for tab actions and `accounts:<tab>.<feature>:<action>` for features. The tabs and their actions are registered here (`backend/app/core/permission_registry.py:257`, `backend/app/core/permission_registry.py:284`, `backend/app/core/permission_registry.py:287`, `backend/app/core/permission_registry.py:288`, `backend/app/core/permission_registry.py:289`, `backend/app/core/permission_registry.py:291`, `backend/app/core/permission_registry.py:292`, `backend/app/core/permission_registry.py:293`, `backend/app/core/permission_registry.py:294`). The full list is in the [permission reference](../../03-reference/permissions.md).

| Tab key | Label and group | Actions | Source |
|---|---|---|---|
| `internal_orders` | Internal Orders, group Masters | view, create, edit, delete | `backend/app/core/permission_registry.py:257` |
| `co_planning` | Planning, group Controlling | view, create, edit, delete, approve, export, import | `backend/app/core/permission_registry.py:291` |
| `activity_rates` | Activity Rates, group Controlling | view, create, edit, delete | `backend/app/core/permission_registry.py:292` |
| `allocations` | Allocations, group Controlling | view, create, edit, delete, approve | `backend/app/core/permission_registry.py:293` |
| `overhead` | Overhead, group Controlling | view, create, edit, delete, approve | `backend/app/core/permission_registry.py:294` |
| `profit_centers` | Profit Centres, group Costing & Profitability | view, create, edit, delete | `backend/app/core/permission_registry.py:288` |
| `profitability` | Profitability, group Costing & Profitability | view, export, print | `backend/app/core/permission_registry.py:289` |
| `financial_reports` | Financial Reports, group Reports | view, export, print | `backend/app/core/permission_registry.py:284` |

Features (the third level) (`backend/app/core/features/accounts_b.py:128`):

| Feature | Actions and inherited tab action | Purpose | Source |
|---|---|---|---|
| `co_planning.plan_vs_actual` | view (inherits view) | The Plan vs Actual sub-tab | `backend/app/core/features/accounts_b.py:155`, `backend/app/core/features/accounts_b.py:157` |
| `allocations.reversal` | view (view), cancel (approve) | Reverse a posted assessment or distribution run | `backend/app/core/features/accounts_b.py:161`, `backend/app/core/features/accounts_b.py:163` |
| `overhead.reversal` | view (view), cancel (approve) | Reverse a posted overhead run | `backend/app/core/features/accounts_b.py:168`, `backend/app/core/features/accounts_b.py:170` |
| `profit_centers.pl_report` | view (view) | The Profit Centre P&L sub-tab and its line-item drill-down; Financial Reports viewers keep seeing it | `backend/app/core/features/accounts_b.py:138`, `backend/app/core/features/accounts_b.py:140` |
| `profit_centers.assignment` | view (view), edit (edit) | Assign cost centres or plants to profit centres and re-derive | `backend/app/core/features/accounts_b.py:142` |
| `profitability.line_items` | view (view) | The line-item drill-down | `backend/app/core/features/accounts_b.py:147`, `backend/app/core/features/accounts_b.py:149` |

Until a role is customised for a tab, a feature action follows the tab action named as its inherit value (`backend/app/core/features/accounts_b.py:6`).

Action summary:

| Action | Permission | Source |
|---|---|---|
| Create, edit, delete, lock, unlock, import, export a plan | Planning: Create, Edit, Delete, Approve, Approve, Import, Export | `backend/app/modules/accounts/routes/co_controlling.py:43`, `backend/app/modules/accounts/routes/co_controlling.py:53`, `backend/app/modules/accounts/routes/co_controlling.py:63`, `backend/app/modules/accounts/routes/co_controlling.py:73`, `backend/app/modules/accounts/routes/co_controlling.py:83`, `backend/app/modules/accounts/routes/co_controlling.py:118`, `backend/app/modules/accounts/routes/co_controlling.py:110` |
| Test-run an allocation or overhead run | Allocations or Overhead: View | `backend/app/modules/accounts/routes/co_controlling.py:241`, `backend/app/modules/accounts/routes/co_controlling.py:327` |
| Post an allocation or overhead run | Allocations or Overhead: Approve | `backend/app/modules/accounts/routes/co_controlling.py:244`, `backend/app/modules/accounts/routes/co_controlling.py:330` |
| Reverse an allocation or overhead run | Features `allocations.reversal` or `overhead.reversal`: Cancel | `backend/app/modules/accounts/routes/co_controlling.py:265`, `backend/app/modules/accounts/routes/co_controlling.py:356` |
| Internal order: change status | Internal Orders: Edit; a closed order's reopen also needs a Director | `backend/app/modules/accounts/routes/internal_orders.py:181`, `backend/app/modules/accounts/routes/internal_orders.py:171` |
| Internal order: delete | Delete on the tab, and only an order the user created (admins any); an internal order has no creator column, so the creator rule does not restrict it | `backend/app/core/permissions.py:139`, `backend/app/core/permissions.py:127`, `backend/app/modules/accounts/models/internal_order.py:13` |

Data scope: the route files for controlling apply no data scope. A search for `apply_scope` and `data_scope` in `co_controlling.py`, `controlling.py`, `internal_orders.py`, `profit_centers.py` and `profitability.py` found none. Anyone holding the tab permission sees every record. The exception is the journal list, which is outside this document.

## 15. Approvals

| Document | Approval type | Approver | Source |
|---|---|---|---|
| Reopening a closed internal order | `accounts.internal_order_reopen`, "Reopen closed internal order" | One stage named "Director" (role `partner`) | `backend/app/modules/accounts/routes/internal_orders.py:152`, `backend/app/modules/accounts/routes/internal_orders.py:166`, `backend/app/modules/accounts/routes/internal_orders.py:171` |

Locking a plan, posting or reversing an allocation run, and applying or reversing an overhead run are not routed through the approval engine. The Approve tick (or the reversal feature) is the control (`backend/app/modules/accounts/routes/co_controlling.py:6`). There is no approval for a profit centre, a cycle, a costing sheet row, an activity rate or an internal order other than the reopen.

## 16. Notifications and scheduled jobs

No role event or direct notification is registered for plan locking, allocation runs, overhead runs, profit centres or internal orders in the Finance event files read (`backend/app/core/events/accounts_b.py:15`, `backend/app/core/events/direct_supply_finance.py:207`). No scheduled job for controlling is registered in the files read; the generated list is in the [scheduled jobs reference](../../03-reference/scheduled-jobs.md). The approval request for an internal order reopen follows the approval engine's own notices.

## 17. Numbering

| Item | Rule | Source |
|---|---|---|
| Internal order code | Typed by the user, unique, up to 30 characters. R&D opens `IO-{project number}`, with a numeric suffix `-2`, `-3` when taken | `backend/app/modules/accounts/models/internal_order.py:22`, `backend/app/modules/rnd/internal_order_link.py:39` |
| Plan version code | Typed, up to 20 characters, unique per financial year | `backend/app/modules/accounts/models/co_planning.py:21`, `backend/app/modules/accounts/models/co_planning.py:18` |
| Cycle code | Typed, stored in upper case, up to 30 characters, unique | `backend/app/modules/accounts/services/co_allocation.py:51`, `backend/app/modules/accounts/models/co_allocation.py:33` |
| Profit centre code | Typed, stored in upper case, up to 30 characters, unique | `backend/app/modules/accounts/routes/profit_centers.py:133`, `backend/app/modules/organization/models/profit_center.py:31` |
| Allocation journal number | The ordinary journal voucher number series | `backend/app/modules/accounts/service.py:180` |

Allocation runs and overhead runs have only a numeric id; the id appears in messages as "run #{id}".

## 18. Settlement adjustments (record carrying an optional cost centre)

A settlement adjustment is a deduction or write-off that settles part of one invoice without cash. Its routes belong to the payments flow and are described in [payments-and-payment-runs.md](payments-and-payment-runs.md). The model is listed here because it carries an optional cost centre (`backend/app/modules/accounts/models/settlement_adjustment.py:45`).

| Item | Values | Source |
|---|---|---|
| Reasons | `ld_deduction` "Liquidated damages (LD)", `penalty` "Penalty", `bank_charges` "Bank charges", `short_payment` "Short payment written off", `rounding` "Rounding / small difference", `cash_discount` "Cash (early-payment) discount", `other` "Other (pick the ledger)" | `backend/app/modules/accounts/models/settlement_adjustment.py:14` |
| Status | `pending`, `posted`, `cancelled` | `backend/app/modules/accounts/models/settlement_adjustment.py:23` |
| Journal shape with a voucher | Receipt: debit bank (net) and the deduction ledger, credit receivables (gross). Vendor payment: debit payables (gross), credit bank (net) and the deduction ledger | `backend/app/modules/accounts/models/settlement_adjustment.py:29` |
| Standalone write-off | Has its own journal (`journal_entry_id`) | `backend/app/modules/accounts/models/settlement_adjustment.py:32` |
| Cost-centre carry | The deduction line can carry `cost_center_id` into the journal | `backend/app/modules/accounts/services/vouchers.py:158`, `backend/app/modules/accounts/services/vouchers.py:373` |

The model note says a reduction that changes the taxable value must be a credit or debit note so that GST is reversed too (`backend/app/modules/accounts/models/settlement_adjustment.py:9`).

## 19. Links to other modules

| Reads from or writes to | What | Source |
|---|---|---|
| Organization | Cost centre master (status, validity, parent, department, plant, profit centre, annual budget) and plant master (default profit centre) | `backend/app/modules/organization/models/cost_center.py:13`, `backend/app/modules/accounts/routes/profit_centers.py:200` |
| Finance ledgers | Ledger flags `cost_object_required` and `default_cost_center_id`; ledger type and posting flag for plans and cycles | `backend/app/modules/accounts/models/gl_account.py:44`, `backend/app/modules/accounts/models/gl_account.py:46` |
| Journals | Allocation journal; every line carries cost centre, internal order and profit centre; see [journal-entries-and-vouchers.md](journal-entries-and-vouchers.md) | `backend/app/modules/accounts/service.py:155` |
| Procurement (p2p) | Requisition account assignment to an internal order (a cost centre is no longer asked on a new requisition or PO, kept only on older documents); PO internal order for commitments; see [../p2p/requisitions.md](../p2p/requisitions.md) | `backend/app/modules/p2p/account_assignment.py:6`, `backend/app/modules/p2p/models/purchase_order.py:70` |
| Vendor invoices | Posted invoices reduce the commitment of a PO; invoice lines carry the order; see [vendor-invoices-and-three-way-match.md](vendor-invoices-and-three-way-match.md) | `backend/app/modules/accounts/services/controlling.py:396`, `backend/app/modules/accounts/routes/internal_orders.py:135` |
| Production | Workstations (rates, cost centre), time logs (hours, stored rate), work-order cost postings (overhead), BOM and cost estimates | `backend/app/modules/accounts/services/co_activity.py:44`, `backend/app/modules/accounts/services/co_overhead.py:99` |
| HR and Organization (users) | Headcount basis counts active users of the receiver cost centre's department | `backend/app/modules/accounts/services/co_allocation.py:230` |
| Project Management and R&D | Finance budget link and budget card (section 8) | `backend/app/modules/accounts/services/project_budget.py:26` |
| Sales and Service | Profitability revenue and the profit-centre derivation of sales invoices | `backend/app/modules/accounts/services/profitability.py:114`, `backend/app/modules/accounts/services/profit_centers.py:124` |
| Store | Material issued to a machine counts as direct cost; see [../store/issues-and-returns.md](../store/issues-and-returns.md) | `backend/app/modules/accounts/services/profitability.py:226` |
| Fixed assets | Capital internal orders waiting to become assets; see [fixed-assets-and-guarantees.md](fixed-assets-and-guarantees.md) | `backend/app/modules/accounts/services/asset_accounting.py:93` |
| Payments | Settlement adjustment carries a cost centre | `backend/app/modules/accounts/models/settlement_adjustment.py:45` |

## 20. Rules and limits (summary)

- Every error from the controlling services is a `ValueError`, returned as HTTP 400 with the message as the detail; a `PermissionError` is returned as 403 (`backend/app/modules/accounts/routes/_common.py:25`).
- Plan Excel upload: .xlsx only, 5 MB (`backend/app/modules/accounts/routes/co_controlling.py:29`).
- Plan vs actual, cost centre reports and profit-centre P&L read posted or reversed lines only; the year-end posting type is excluded (`backend/app/modules/accounts/models/journal_entry.py:12`).
- A plan can be made only on expense and revenue posting ledgers; a cycle sends only expense ledgers (`backend/app/modules/accounts/services/co_planning.py:243`, `backend/app/modules/accounts/services/co_allocation.py:107`).
- One posted allocation run per cycle and month, and one posted overhead run per month (`backend/app/modules/accounts/services/co_allocation.py:346`, `backend/app/modules/accounts/services/co_overhead.py:161`).
- A rate belongs to one financial year; rates and costing-sheet rows for the same scope may not overlap in time (`backend/app/modules/accounts/services/co_activity.py:63`, `backend/app/modules/accounts/services/co_overhead.py:58`).
- A cost centre and an internal order are checked on every posting except a reversal (section 3).

## 21. Code observations

These are what the code does today, including gaps and inconsistencies. None is changed by this document.

1. **The overhead run can be applied for a closed period.** The reversal refuses when the period is closed (`backend/app/modules/accounts/services/co_overhead.py:207`), but applying a run has no period-close check (`backend/app/modules/accounts/services/co_overhead.py:158`). The reversal message says the closing stock already includes the overhead.
2. **Overhead reversal postings are dated the last day of the original month**, not the day of the reversal (`backend/app/modules/accounts/services/co_overhead.py:211`, `backend/app/modules/accounts/services/co_overhead.py:214`).
3. **Deleting an activity rate has no usage check**, while a cycle and a costing-sheet row are protected once used (`backend/app/modules/accounts/routes/co_controlling.py:183`, `backend/app/modules/accounts/services/co_allocation.py:170`, `backend/app/modules/accounts/routes/co_controlling.py:316`). The browser's confirmation says that logs already booked keep their rate, which matches the rate stored on each log (`frontend/src/app/dashboard/finance/controlling/page.tsx:529`, `backend/app/modules/production/routes/shop_floor.py:206`).
4. **Some routes have no screen.** `DELETE /accounts/co/costing-sheet/{id}` (the Overhead tab shows only Edit) and `GET /accounts/profit-centers/report/line-items` are not called from `frontend/src` (`frontend/src/app/dashboard/finance/controlling/page.tsx:780`, `frontend/src/lib/controllingCostingApi.ts:122`).
5. **The requisition charge picker treats `settled` as closed**, which is not an internal order status, and does not exclude `completed` orders. A completed order is refused later, at posting (`backend/app/modules/p2p/account_assignment.py:35`, `backend/app/modules/p2p/account_assignment.py:189`, `backend/app/modules/accounts/services/controlling.py:88`).
6. **Internal order create and update do not verify the cost centre or ledger ids and do not reject a negative budget** (`backend/app/modules/accounts/routes/internal_orders.py:55`, `backend/app/modules/accounts/routes/internal_orders.py:75`). The form lists every cost centre it receives without a status filter, while a posting to an inactive centre is blocked later (`frontend/src/app/dashboard/finance/masters/page.tsx:1702`, `backend/app/modules/accounts/services/controlling.py:103`).
7. **`InternalOrder.gl_account_id` is stored and shown but never sent by the form.** A search of the accounts module for reads of the order's ledger id found only the response label (`backend/app/modules/accounts/routes/internal_orders.py:29`, `frontend/src/app/dashboard/finance/masters/page.tsx:1590`).
8. **An allocation run for a month that has not ended is allowed.** The service does not compare the period with today's date, and the sender amount is whatever is posted so far (`backend/app/modules/accounts/services/co_allocation.py:264`).
9. **Permission group wording differs.** The profit-centre route docstring and the posting messages say "Finance › Controlling › Profit Centres", the Costing screen warning says "(Finance & Accounting › Controlling)", and the registry puts Profit Centres, Profitability and Cost Estimates in the group "Costing & Profitability" (`backend/app/modules/accounts/routes/profit_centers.py:5`, `backend/app/modules/accounts/services/profit_centers.py:63`, `frontend/src/app/dashboard/finance/costing/page.tsx:30`, `backend/app/core/permission_registry.py:287`).
10. **The cost-centre annual budget is separate from plan versions.** Budget Variance on the Reports screen compares actuals with `CostCenter.annual_budget`, not with a plan version (`backend/app/modules/accounts/reports.py:384`, `backend/app/modules/organization/models/cost_center.py:27`). See [statements-and-mis.md](statements-and-mis.md).
11. **Internal order actuals include every ledger** that carries the order (not only P&L ledgers), up to the "to" date (`backend/app/modules/accounts/services/controlling.py:365`).
12. **The plan Excel upload requires the exact header of the version's months.** A version of a financial year with a different month set (for example a changed year length) needs its own template (`backend/app/modules/accounts/services/co_planning.py:333`).
13. **A manual reversal of an allocation journal from Journals is refused with a generic text.** The journal carries the reference type `co_allocation_run`, which has no entry in the document-fix list, so the message says "correct it through the co allocation run that posted it" and the user must use Reverse on the Allocations tab (`backend/app/modules/accounts/services/co_allocation.py:35`, `backend/app/modules/accounts/routes/journal_entries.py:30`, `backend/app/modules/accounts/routes/journal_entries.py:55`, `backend/app/modules/accounts/routes/journal_entries.py:59`).

## 22. Not built or switched off

Only what the code shows is absent.

- No code in the files read posts an overhead charge to the ledger; overhead stays inside work-order cost (`backend/app/modules/accounts/models/co_overhead.py:10`).
- Planning posts nothing and has no approval flow beyond the lock tick (`backend/app/modules/accounts/models/co_planning.py:3`).
- Activity types and allocation methods and bases are coded and cannot be added from a screen (`backend/app/modules/accounts/models/co_activity.py:4`, `backend/app/modules/accounts/models/co_allocation.py:5`).
- No scheduled job runs allocations or overhead; each run is started by a person (section 16).
- No export of the profit-centre P&L or profitability tables exists in the routes read; the registry gives Profitability an export action, but no export route is in `profitability.py` (`backend/app/core/permission_registry.py:33`, `backend/app/modules/accounts/routes/profitability.py:19`).
- No approval flow exists for cost-centre or profit-centre master changes in Finance.

## Open questions

1. Which of the controlling set-ups exist in production (plan versions, rates, cycles, costing-sheet rows, profit centres, a company default profit centre)? The code shows defaults only; the data was not checked.
2. Which roles hold the Approve tick on Allocations, Overhead and Planning, and who is the Director stage of the internal order reopen? Role assignments are data.
3. Should the overhead run be blocked for a closed period like its reversal is (observation 1)? The code treats the two differently. What was checked: the apply and reverse functions.
4. Should the requisition charge picker exclude `completed` internal orders and drop the status `settled` (observation 5)?
5. Should the profit-centre line-item route and the costing-sheet delete route get screens, or be removed (observation 4)? What was checked: `frontend/src` for callers.
6. Should an allocation run be blocked while the period is still open to current postings (observation 8)? What was checked: the compute and run functions.
