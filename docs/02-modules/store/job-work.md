---
doc_id: ERP-MOD-STO-008
title: Store - Job work (subcontracting)
category: Module
status: Draft
version: 1.0
owner: Vineet Sharma (Project Lead)
audience: Store team, Finance team, Production planners, developers, administrators
last_verified: 2026-12-07
review_cycle: Monthly
source_commit: 95038938
sources: backend/app/modules/p2p/po_ref.py, backend/app/modules/store/routes/job_work.py, backend/app/modules/store/services/job_work.py, backend/app/modules/store/models/job_work.py, backend/app/modules/store/reports/job_work_challan.py, backend/app/tasks/store_jobwork_reminders.py, frontend/src/app/dashboard/store/job-work/
---

# Store - Job work (subcontracting)

Job work sends material to an outside processor and takes it back, either as the same item or as a different processed item. The Store keeps the material on its books while it is at the vendor. It is valued only while weighted-average valuation is on (`backend/app/modules/store/services/stock_ledger.py:143`). The module overview is in [README.md](README.md). Generated references: [Store API](../../03-reference/api/store.md), [scheduled jobs](../../03-reference/scheduled-jobs.md), [permissions](../../03-reference/permissions.md).

## 1. Screens

| Screen | Route | Purpose | Source |
|---|---|---|---|
| Job Work | `/dashboard/store/job-work` | Four tabs: Challans, Stock with Vendors, Job Work Receipts, ITC-04. A new challan button | `frontend/src/app/dashboard/store/job-work/page.tsx:85` |
| New Job Work Challan | `/dashboard/store/job-work/new` | The material issue form opened for issue type `job_work` | `frontend/src/app/dashboard/store/job-work/new/page.tsx:6` |
| Issue detail | `/dashboard/store/issues/[id]` | Shows the challan with the managed Word document | `frontend/src/app/dashboard/store/issues/[id]/page.tsx:182` |
| Returns | `/dashboard/store/returns/new` | Return material as it is (unprocessed) against the challan | `frontend/src/app/dashboard/store/job-work/page.tsx:210` |

The Job Work page opens on the feature `job_work` / `view` alone. The server routes check only the feature, so the tick decides (`frontend/src/components/store/StoreNav.tsx:100`, `frontend/src/components/store/StoreNav.tsx:51`). The Job Work Receipts tab shows only with the feature `job_work_receipts` / `view` (`frontend/src/app/dashboard/store/job-work/page.tsx:93`).

The page header shows three tiles: open challans, value at vendors (only with the `stock_values` feature), and the count of challan lines past the Rule 45 limit (`frontend/src/app/dashboard/store/job-work/page.tsx:159`, `frontend/src/app/dashboard/store/job-work/page.tsx:161`).

## 2. Workflow

The challan is a material issue of type `job_work`. Its lines post `jobwork_out`, which moves the stock from Free to With vendor. The material stays owned, and valued while valuation is on (`backend/app/modules/store/services/job_work.py:1`, `backend/app/modules/store/routes/material_issues.py:554`). See [issues-and-returns.md](issues-and-returns.md) for the issue form.

Material comes back in one of two ways (`backend/app/modules/store/models/job_work.py:9`):

| Return path | What happens | Source |
|---|---|---|
| The same item comes back, for example a casting machined | A material return against the challan. The return posts `jobwork_in` (With vendor to Free), or `jobwork_to_blocked` for a quarantine condition, or goes to Quality stock under a job work inspection lot when the item is inspection-controlled | `backend/app/modules/store/routes/material_returns.py:196`, `backend/app/modules/store/routes/material_returns.py:213` |
| A different, processed item comes back, for example a bar becomes a shaft | A job work receipt. The challan material used is consumed out of With-vendor stock, and the processed items are received at the component value plus the vendor's job charge | `backend/app/modules/store/services/job_work.py:324` |

```mermaid
flowchart LR
    A[Challan issue, type job_work] -->|jobwork_out| B[With vendor stock]
    B -->|material return, jobwork_in| C[Free stock]
    B -->|job work receipt, jobwork_consume| D[Used or scrap at vendor]
    D --> E[Processed item received at component value plus job charge]
```

The diagram follows `backend/app/modules/store/models/job_work.py:9` and `backend/app/modules/store/services/job_work.py:439`.

A challan posted before job work stock existed (2026-10-13) took the stock out completely as an `issue`. Its returns keep posting back to Free as before, and a job work receipt cannot be raised against it (409) (`backend/app/modules/store/services/job_work.py:40`, `backend/app/modules/store/services/job_work.py:341`).

### Challan line status

The status per challan line is computed, not stored (`backend/app/modules/store/services/job_work.py:144`):

| Status | Meaning |
|---|---|
| `closed` | Nothing is outstanding (sent minus returned, consumed and scrap is zero) |
| `overdue` | Outstanding and today is past the return deadline |
| `due_back` | Outstanding, within the deadline, and past the expected return date |
| `open` | Outstanding and not yet due |

Outstanding quantity is the quantity sent minus approved returns, consumed quantity and scrap. Returns still pending approval are tracked separately and do not reduce the outstanding quantity (`backend/app/modules/store/services/job_work.py:94`, `backend/app/modules/store/services/job_work.py:136`).

### Return deadline (GST Rule 45)

Inputs must come back within 365 days of the challan and capital goods within three years. An item of type `asset` or `tool_equipment` counts as capital goods (`backend/app/modules/store/services/job_work.py:27`, `backend/app/modules/store/services/job_work.py:28`, `backend/app/modules/store/services/job_work.py:29`, `backend/app/modules/store/services/job_work.py:55`).

## 3. Job work receipt

`POST /store/job-work/receipts` records the processed items that came back. It posts, in one transaction (`backend/app/modules/store/services/job_work.py:324`):

1. A `jobwork_consume` movement per component line, for the consumed quantity and for the process scrap, each valued at the stock average (`backend/app/modules/store/services/job_work.py:439`).
2. For each processed item, the component value is split by cost share. The unit cost is the share of the component value plus the job charge, divided by the quantity (when valuation is on) (`backend/app/modules/store/services/job_work.py:307`, `backend/app/modules/store/services/job_work.py:447`).
3. A batch-tracked processed item gets its own batch carrying the components' heat numbers (`backend/app/modules/store/services/job_work.py:458`).
4. An item that needs a job work inspection goes to Quality stock under an inspection lot. Otherwise it is received as a `receipt` movement with cost source `job_work` (`backend/app/modules/store/services/job_work.py:473`, `backend/app/modules/store/services/job_work.py:485`).

The receipt number format is `JWR-[YEAR]-[NNNN]` (`backend/app/modules/store/services/job_work.py:59`).

### Rules

| Rule | Error text (start) | Source |
|---|---|---|
| The issue must be a job-work challan | "Issue <no> isn't a job-work challan ..." | `backend/app/modules/store/services/job_work.py:338` |
| Challan must have posted With-vendor stock | "Challan ... was posted before job-work stock ..." | `backend/app/modules/store/services/job_work.py:341` |
| Receipt date not in the future, not before the challan date | "Receipt date ... is in the future ..." | `backend/app/modules/store/services/job_work.py:346`, `backend/app/modules/store/services/job_work.py:348` |
| At least one processed item, each item once, quantity above zero | "Add at least one processed item that came back ..." | `backend/app/modules/store/services/job_work.py:357`, `backend/app/modules/store/services/job_work.py:366`, `backend/app/modules/store/services/job_work.py:369` |
| The optional job-work PO line must exist, be the challan vendor's, and be issued (not draft or cancelled) | "<PO> is with <vendor>, but the challan went to <vendor> ..."; "<PO> is <status> — the job charge must come from an issued PO." The <PO> in the text is the Tally PO number with the portal number in brackets once Accounts have uploaded the Tally PO, otherwise the portal number | `backend/app/modules/store/services/job_work.py:374`, `backend/app/modules/store/services/job_work.py:377`, `backend/app/modules/store/services/job_work.py:378`, `backend/app/modules/store/services/job_work.py:379`, `backend/app/modules/store/services/job_work.py:380` |
| Job charge and cost share not negative | "Job charge rate for '<item>' can't be negative." | `backend/app/modules/store/services/job_work.py:383`, `backend/app/modules/store/services/job_work.py:385` |
| Cost shares filled on all lines or none, and totalling 100 percent; when blank the split is by standard cost | "Cost shares add up to ...% — they must total 100%." | `backend/app/modules/store/services/job_work.py:390`, `backend/app/modules/store/services/job_work.py:393` |
| At least one component line; each on the challan; consumed and scrap not negative; not more than is still at the vendor (409); a quantity entered | "Say which challan material the vendor used ..."; "Only <n> of '<item>' is still with <vendor> on challan ..." | `backend/app/modules/store/services/job_work.py:397`, `backend/app/modules/store/services/job_work.py:403`, `backend/app/modules/store/services/job_work.py:412`, `backend/app/modules/store/services/job_work.py:416` |
| A stock posting refusal rolls back the receipt | "The job work receipt couldn't be posted: ..." (409) | `backend/app/modules/store/services/job_work.py:493` |

The "Pick the job-work PO line" list on the receipt form is built by `GET /store/job-work/po-lines`. Each option is labelled with the PO number and the item name, for example "1234 (PO-2026-0015) — Flange": the Tally number first when the PO has one, then the portal number. The response carries `po_number` and `tally_po_number` (`backend/app/modules/store/routes/job_work.py:121`, `backend/app/modules/store/routes/job_work.py:123`, `frontend/src/app/dashboard/store/job-work/page.tsx:523`). See the PO number rule in [receipts.md](receipts.md).

Processed items can be loaded from a file with the columns `item_code`, `quantity`, `job_charge_rate` and the cost share, at most 200 rows per receipt (`backend/app/modules/store/routes/job_work.py:135`, `backend/app/modules/store/routes/job_work.py:167`, `backend/app/modules/store/routes/job_work.py:178`).

A challan can name several items to receive back (one plate cut into a flange and a ring), each with an optional quantity. When none is named, the same items are expected back (`backend/app/modules/store/routes/material_issues.py:456`, `backend/app/modules/store/routes/material_issues.py:468`).

## 4. Stock with vendors and the ITC-04 report

- **Stock with vendors** lists, per vendor and item, the quantity at the vendor, its value, the oldest challan date and an overdue flag (`backend/app/modules/store/services/job_work.py:177`).
- **ITC-04** is the quarterly return on goods sent to and received back from job workers. Table 4 lists challans issued in the period. Table 5A lists goods received back in the period: approved returns, and the consumed quantity and process scrap of job work receipts. It also lists outstanding and overdue lines (`backend/app/modules/store/services/job_work.py:200`). The period must run from a date to a later date (422 otherwise) (`backend/app/modules/store/routes/job_work.py:98`). The Excel download needs the feature action `export` (`backend/app/modules/store/routes/job_work.py:101`, `backend/app/modules/store/services/job_work.py:248`).

## 5. Reminders

The daily job `store_jobwork_reminders` runs at 09:50 and flags a challan that still holds material at each reminder step (`backend/app/main.py:985`, `backend/app/main.py:987`, [scheduled-jobs.md](../../03-reference/scheduled-jobs.md)). Inputs: 300, 330 and 360 days out. Capital goods: 1000 and 1080 days. Each step is sent once per challan, and the step reached is stored on the issue (`backend/app/modules/store/services/job_work.py:31`, `backend/app/modules/store/services/job_work.py:32`, `backend/app/modules/store/services/job_work.py:545`, `backend/app/tasks/store_jobwork_reminders.py:47`, `backend/app/tasks/store_jobwork_reminders.py:71`, `backend/app/modules/store/models/material_issue.py:45`).

- Direct recipients: the person who posted the challan, the store's manager and the users flagged as Store managers. They get a direct notification of type `store_jobwork_return_due`, with Teams (`backend/app/tasks/store_jobwork_reminders.py:27`, `backend/app/tasks/store_jobwork_reminders.py:59`).
- The role event `jobwork_due_back` goes to the other role members whose Store scope covers the store (`backend/app/tasks/store_jobwork_reminders.py:67`).
- The message states the days out, the deadline, and that GST becomes payable if the goods do not come back (`backend/app/tasks/store_jobwork_reminders.py:54`).

See [notification-events.md](../../03-reference/notification-events.md).

## 6. Who can do what

| Action | Permission | Data scope | Source |
|---|---|---|---|
| List challans, open a challan, stock with vendors, ITC-04 | Feature `store` / `issues` / `job_work` / `view` | Stores in the user's store scope | `backend/app/modules/store/routes/job_work.py:51`, `backend/app/modules/store/routes/job_work.py:67` |
| Download ITC-04 | Feature `job_work` / `export` | Same | `backend/app/modules/store/routes/job_work.py:101` |
| Send material out on a challan | `store` / `issues` / `create` and feature `job_work` / `create` | The store in scope | `backend/app/modules/store/routes/material_issues.py:409`, `backend/app/modules/store/routes/material_issues.py:434` |
| List and open receipts | Feature `store` / `issues` / `job_work_receipts` / `view` | Receipt store in scope | `backend/app/modules/store/routes/job_work.py:125`, `backend/app/modules/store/routes/job_work.py:216` |
| Record a receipt, job-work PO lines, receipt file import | Feature `job_work_receipts` / `create` | Challan store and receiving store in scope | `backend/app/modules/store/routes/job_work.py:109`, `backend/app/modules/store/routes/job_work.py:225` |
| Return material as it is | `store` / `returns` / `create` | Store scope | `backend/app/modules/store/routes/material_returns.py:273` |
| Edit the challan Word document | `store` / `issues` / `edit` | Issue scope | `frontend/src/app/dashboard/store/issues/[id]/page.tsx:183` |

The features are registered in `backend/app/core/features/store.py:45` and `backend/app/core/features/store.py:49`. The note on the receipts feature says sending material back unprocessed is a Store return and needs Returns create (`backend/app/core/features/store.py:52`). Values (value at vendors, component values) are blanked without the `stock_values` feature (`backend/app/modules/store/services/stock_values.py:8`).

## 7. Approvals

A job work issue and a job work receipt have no approval type. A material return against a challan follows the material return approval (see [issues-and-returns.md](issues-and-returns.md)).

## 8. Numbering and generated documents

| Item | Format | Source |
|---|---|---|
| Challan | The material issue number `MI-[YEAR]-[NNNN]` plus the delivery challan number typed on the issue (required, at most 50 characters) | `backend/app/modules/store/service.py:22`, `backend/app/modules/store/issue_forms.py:74` |
| Job work receipt | `JWR-[YEAR]-[NNNN]` | `backend/app/modules/store/services/job_work.py:59` |
| Delivery challan document | Managed Word document `store_job_work_challan` on the company letterhead. It carries consignor and consignee GSTIN, HSN, quantity, taxable value and the items to receive back. The same challan number is what ITC-04 reports | `backend/app/modules/store/reports/job_work_challan.py:1`, `backend/app/modules/store/reports/job_work_challan.py:23` |
| ITC-04 | Excel workbook | `backend/app/modules/store/services/job_work.py:248` |

## 9. Links to other modules

| Module | What | Source |
|---|---|---|
| Procurement | Vendor master; optional job-work PO line gives the job charge | `backend/app/modules/store/services/job_work.py:374` |
| Quality | Job work inspection lot for processed items and for returned items | `backend/app/modules/store/services/job_work.py:450`, `backend/app/modules/store/routes/material_returns.py:188` |
| Production | A Production lookup lists job-work challans from the caller's stores | `backend/app/modules/production/routes/engineering_lookups.py:62` |
| Batches | A processed batch-tracked item gets a batch with the components' heat | `backend/app/modules/store/services/job_work.py:458` |
| Finance | Valuation of component value and job charge; GST ITC-04 | `backend/app/modules/store/services/job_work.py:430`, `backend/app/modules/store/services/job_work.py:200` |

## 10. Not built or switched off

- There is no cancel or reversal of a job work receipt in the Store routes (see [api/store.md](../../03-reference/api/store.md)).
- Job work issues made before 2026-10-13 are not tracked in With-vendor stock, so no receipt can be raised against them (`backend/app/modules/store/services/job_work.py:341`).
- Values on the challan lines, receipts and At-vendor figures appear only when valuation is on. With valuation off the component value and unit cost are not set (`backend/app/modules/store/services/job_work.py:431`, `backend/app/modules/store/services/job_work.py:443`).

## Open questions

None found in the code for this area. The job-work receipt has no reversal endpoint, which is listed under section 10 rather than as a question.
