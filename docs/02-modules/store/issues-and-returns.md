---
doc_id: ERP-MOD-STO-004
title: Store - Material issues, issue types and material returns
category: Module
status: Draft
version: 1.0
owner: Vineet Sharma (Project Lead)
audience: Store team, department heads, Quality team, developers, administrators
last_verified: 2026-12-07
review_cycle: Monthly
source_commit: 3cdd5ead plus uncommitted working-tree changes
sources: backend/app/modules/store/routes/material_issues.py, backend/app/modules/store/issue_forms.py, backend/app/modules/store/routes/doc_types.py, backend/app/modules/store/routes/material_returns.py, backend/app/modules/store/services/approvals.py, frontend/src/app/dashboard/store/issues/, frontend/src/app/dashboard/store/returns/
---

# Store - Material issues, issue types and material returns

This document covers material leaving a store (issues), the fixed list of issue types and what each asks for, and unused or damaged material coming back (returns). Returns to a vendor are covered in [receipts.md](receipts.md). Job work challans are issues of one type and are covered in [job-work.md](job-work.md). The module overview is in [README.md](README.md). Generated references: [Store API](../../03-reference/api/store.md), [approval types](../../03-reference/approval-types.md).

## 1. Screens

| Screen | Route | Purpose | Source |
|---|---|---|---|
| Issues list | `/dashboard/store/issues` | Material issues; Print Register, Gate Outward Register, New Issue | `frontend/src/app/dashboard/store/issues/page.tsx:68` |
| New Material Issue | `/dashboard/store/issues/new` | Issue form built from the issue type standard | `frontend/src/app/dashboard/store/issues/new/page.tsx:5` |
| Issue detail | `/dashboard/store/issues/[id]` | Read-only issue; Print Slip (builds the F/STR/04 slip as a PDF and opens the browser print dialog); job work challan document | `frontend/src/app/dashboard/store/issues/[id]/page.tsx:85` |
| Returns list | `/dashboard/store/returns` | Material returns with status and a "your action" marker | `frontend/src/app/dashboard/store/returns/page.tsx:19` |
| New Material Return | `/dashboard/store/returns/new` | Return form | `frontend/src/app/dashboard/store/returns/new/page.tsx:153` |
| Return detail | `/dashboard/store/returns/[id]` | Lines, approval steps, Approve and Reject | `frontend/src/app/dashboard/store/returns/[id]/page.tsx:115` |
| Issue Types | `/dashboard/store/settings/issue-types` | Rename the fixed issue types (see section 7) | `frontend/src/app/dashboard/store/settings/issue-types/page.tsx:5` |

The issue list and form are the same form component for the job work challan, opened from the Job Work tab at `/dashboard/store/job-work/new` (`frontend/src/app/dashboard/store/job-work/new/page.tsx:6`).

## 2. Material issue workflow

A material issue has no status and no approval. It posts to stock when it is saved. The Store permission matrix states the same: "Issues post at once - no approval, so no approve/reject action" (`backend/app/core/permission_registry.py:198`, `backend/app/modules/store/services/approvals.py:27`). The issue routes offer no cancel or edit (see the material issue routes in [api/store.md](../../03-reference/api/store.md)). Corrections are made with a return (unused material) or an adjustment.

### Posting sequence on create

`POST /store/material-issues` runs these steps in order (`backend/app/modules/store/routes/material_issues.py:406`):

1. At least one line; store must exist and be inside the user's store scope; each item must exist; each quantity above zero (`backend/app/modules/store/routes/material_issues.py:412`, `backend/app/modules/store/routes/material_issues.py:416`, `backend/app/modules/store/routes/material_issues.py:422`).
2. Role visibility check of the issue type (`backend/app/modules/store/routes/material_issues.py:428`).
3. A job work issue also needs the feature `store` / `issues` / `job_work` / `create` (`backend/app/modules/store/routes/material_issues.py:434`).
4. The issue date cannot be in the future (`backend/app/modules/store/routes/material_issues.py:437`).
5. The issue type standard is validated (see section 3) and remarks are required for the type that asks for them (`backend/app/modules/store/routes/material_issues.py:438`, `backend/app/modules/store/routes/material_issues.py:441`).
6. The challan number is at most 50 characters (`backend/app/modules/store/routes/material_issues.py:447`).
7. For a `dispatch` issue, Quality checks the final inspection and any third-party certificate, then Finance checks the credit position. A refusal returns 409 "Dispatch blocked by Quality ..." or "Dispatch blocked by Finance ..." (`backend/app/modules/store/routes/material_issues.py:480`, `backend/app/modules/store/routes/material_issues.py:488`).
8. Per line: the bin must belong to the store and hold the quantity; serial numbers are picked (`backend/app/modules/store/routes/material_issues.py:504`, `backend/app/modules/store/routes/material_issues.py:508`).
9. The issue number is generated, and batch-tracked lines are split over batches (FIFO, or FEFO for expiry-controlled items) into one issue line per batch (`backend/app/modules/store/routes/material_issues.py:515`, `backend/app/modules/store/routes/material_issues.py:541`).
10. Project stock rules apply (see section 8) (`backend/app/modules/store/routes/material_issues.py:563`).
11. One ledger movement per line, sorted by item id. The movement type is `jobwork_out` for a job work issue and `issue` for every other type (`backend/app/modules/store/routes/material_issues.py:554`, `backend/app/modules/store/routes/material_issues.py:579`). A refusal from the ledger rolls the whole issue back (409).
12. Serial units are marked issued with what they went against. A `service` issue books the spares on the service request. A `dispatch` issue against a project refreshes the project lifecycle stage (`backend/app/modules/store/routes/material_issues.py:598`, `backend/app/modules/store/routes/material_issues.py:605`, `backend/app/modules/store/routes/material_issues.py:613`).

Each issue line can carry a "Name on DC" (`dc_name`, at most 255 characters): the item's name as on the vendor's bill, printed on the delivery challan. Stock and cost stay on the item. The column shows on the form for issue types that list a challan number, and `GET /store/material-issues/bill-names` fills it with the names vendors' bills gave the item, learnt from goods receipts (`backend/app/modules/store/models/material_issue.py:110`, `backend/app/modules/store/schemas/material_issue.py:11`, `frontend/src/components/store/MaterialIssueForm.tsx:174`, `frontend/src/components/store/MaterialIssueForm.tsx:394`, `backend/app/modules/store/routes/material_issues.py:135`, `frontend/src/lib/api.ts:2436`).

Other places create an issue without the Store form:

| Creator | Issue shape | Source |
|---|---|---|
| Procurement "issue from stock" on an approved PR line | No issue type; `p2p_request_id` set; movement type `issue` with reference type `p2p_request` | `backend/app/modules/p2p/routes/p2p_requests.py:1952` |
| Service request spares (ERP) | Issue type `service` | `backend/app/modules/erp/spares.py:132` |

## 3. Issue types and the form standard

The issue types are fixed in code. The form and the server validation both read one table, so they cannot disagree (`backend/app/modules/store/issue_forms.py:10`, `backend/app/modules/store/issue_forms.py:60`). Fields a type does not list are cleared on save (`backend/app/modules/store/issue_forms.py:12`).

| Value | Label (default) | Leaves the factory | Fields and rules | Source |
|---|---|---|---|---|
| `production` | Production | No | Project or machine optional | `backend/app/modules/store/issue_forms.py:64` |
| `maintenance` | Maintenance | No | Maintenance work order or asset (one of) | `backend/app/modules/store/issue_forms.py:65` |
| `project` | Project / Site | Yes | Project or machine required; site address optional; returnable optional, then expected return date; challan number required; vehicle optional | `backend/app/modules/store/issue_forms.py:66` |
| `general` | General / Office | No | Department required | `backend/app/modules/store/issue_forms.py:69` |
| `rework` | Rework | No | NCR or work order number (one of) | `backend/app/modules/store/issue_forms.py:70` |
| `testing` | Testing | No | Inspection lot or NCR (one of); destructive flag required; expected return date required when not destructive | `backend/app/modules/store/issue_forms.py:71` |
| `job_work` | Job Work / Subcontracting | Yes | Vendor, process, expected return date and challan number required; vehicle optional | `backend/app/modules/store/issue_forms.py:74` |
| `scrap` | Scrap / Disposal | No (write-off) | Remarks required with the prompt "Reason for scrapping / disposal"; scrap buyer optional, then challan number required | `backend/app/modules/store/issue_forms.py:77` |
| `customer_sample` | Customer Sample / Trial | Yes | Customer, purpose and returnable required; return date when returnable; challan required | `backend/app/modules/store/issue_forms.py:79` |
| `dispatch` | Dispatch to customer | Yes | Machine required unless a sales order or delivery row is given; challan required; transporter, vehicle, LR number optional | `backend/app/modules/store/issue_forms.py:84` |
| `service` | Service / Spares to site | Yes | Service request and challan number required; site address and vehicle optional | `backend/app/modules/store/issue_forms.py:89` |

The default labels are in `backend/app/modules/store/models/doc_type.py:42`. Rules in a type definition: `required`, `optional`, `one_of:<group>`, `if:<field>=<value>`, `unless:sales_order` (`backend/app/modules/store/issue_forms.py:53`). A leaves-factory type needs a delivery challan (`backend/app/modules/store/issue_forms.py:8`).

Process values for job work: `machining`, `plating`, `heat_treatment`, `fabrication`, `outside_testing`, `other`. Purpose values for a customer sample: `sample`, `trial` (`backend/app/modules/store/issue_forms.py:22`, `backend/app/modules/store/issue_forms.py:26`).

Validation errors:

| Case | Error text (start) | Source |
|---|---|---|
| Missing fields | "Issue type '<label>' needs: <list>." | `backend/app/modules/store/issue_forms.py:157` |
| Invalid process or purpose | "<label> must be one of: ..." | `backend/app/modules/store/issue_forms.py:162` |
| Return date before the issue date | "Expected return date (...) is before the issue date (...)." | `backend/app/modules/store/issue_forms.py:165` |
| Linked record not found | "<label> #<id> wasn't found — pick it again from the list." | `backend/app/modules/store/issue_forms.py:198` |
| Remarks missing for a type that needs them | "Issue type '<label>' needs Remarks: ..." | `backend/app/modules/store/routes/material_issues.py:441` |

The `manager_only` flag on `scrap` only makes the form warn about a write-off. It is not a gate. The matrix tick and the role's Issue Type list decide (`backend/app/modules/store/issue_forms.py:57`, `backend/app/modules/store/routes/material_issues.py:442`).

The form reads `GET /store/material-issues/form-standard` (`backend/app/modules/store/routes/material_issues.py:159`). The pick lists for the "against" fields return at most 500 rows each (`backend/app/modules/store/routes/material_issues.py:165`, `backend/app/modules/store/routes/material_issues.py:178`).

### Issue lines import

An issue's lines can be loaded from a file with the columns `item_code`, `quantity`, `batch_number`, `remarks`, at most 1000 lines per issue (`backend/app/modules/store/routes/material_issues.py:23`, `backend/app/modules/store/routes/material_issues.py:266`).

## 4. Material return workflow

### Statuses

Return status values: `pending_approval`, `approved`, `rejected`, `cancelled` (`backend/app/modules/store/models/material_return.py:22`). The screens label `cancelled` as "Withdrawn" (`frontend/src/app/dashboard/store/returns/page.tsx:19`).

| From | To | Trigger | Source |
|---|---|---|---|
| (new) | `pending_approval` | A return is saved. Nothing is posted yet | `backend/app/modules/store/routes/material_returns.py:370` |
| `pending_approval` | `approved` | The last approval step is approved. The return then posts to stock. If no stage applies, or the workflow is off, it is approved and posted at once | `backend/app/modules/store/routes/material_returns.py:110`, `backend/app/modules/store/routes/material_returns.py:393` |
| `pending_approval` | `rejected` | Any single rejection, with a reason. Nothing is posted | `backend/app/modules/store/routes/material_returns.py:494`, `backend/app/modules/store/routes/material_returns.py:502` |
| `pending_approval` | `cancelled` | The approval request is cancelled in the approval engine | `backend/app/modules/store/routes/material_returns.py:128` |

The engine's "returned for changes" outcome also sets the return to `rejected` (`backend/app/modules/store/routes/material_returns.py:125`).

```mermaid
stateDiagram-v2
    [*] --> pending_approval: save
    pending_approval --> approved: approved, stock posted
    pending_approval --> rejected: rejected or returned
    pending_approval --> cancelled: request cancelled
```

### Return fields

- Return source: `issue` ("Against a Material Issue", needs the source issue) or `other` ("Other (no issue reference)") (`backend/app/modules/store/models/doc_type.py:59`).
- Line condition: `good` (usable), `damaged` (quarantine), `rejected` ("Rejected (quality)", quarantine) (`backend/app/modules/store/models/doc_type.py:63`).
- Each line carries item, quantity, condition, batch, remarks, bin and serial numbers (`backend/app/modules/store/models/material_return.py:57`).

### Posting

On approval each line posts to stock (`backend/app/modules/store/routes/material_returns.py:181`):

| Case | Movement | Source |
|---|---|---|
| Usable condition | `return_in` (back to Free stock) | `backend/app/modules/store/routes/material_returns.py:214` |
| Quarantine condition | `quarantine_in` (Blocked stock) | `backend/app/modules/store/routes/material_returns.py:214` |
| Material returning against a job work challan whose stock went to With-vendor stock | `jobwork_in` or `jobwork_to_blocked`, value-neutral | `backend/app/modules/store/routes/material_returns.py:196`, `backend/app/modules/store/routes/material_returns.py:213` |
| Usable material back from a job worker, item inspection-controlled | Quality stock under a job work inspection lot instead | `backend/app/modules/store/routes/material_returns.py:188` |

### Create rules

| Rule | Error text (start) | Source |
|---|---|---|
| At least one line | "Add at least one item to return." | `backend/app/modules/store/routes/material_returns.py:276` |
| Return date not in the future | "Return date ... is in the future ..." | `backend/app/modules/store/routes/material_returns.py:278` |
| A source that requires an issue needs one | "'<label>' needs the Material Issue the material came from ..." | `backend/app/modules/store/routes/material_returns.py:285` |
| The issue must be from the same store | "Issue ... was issued from '<store>', not '<store>' ..." | `backend/app/modules/store/routes/material_returns.py:297` |
| Return date not before the issue date | "Return date ... is before issue ... was made ..." | `backend/app/modules/store/routes/material_returns.py:300` |
| Item must be on the source issue, and quantity within issued minus already returned (rejected and cancelled returns do not count; quantities the job worker used up count as returned) | "Item '<name>' was not part of issue ..."; "Cannot return ... of '<name>' — only ... was issued and ... already returned ..." | `backend/app/modules/store/routes/material_returns.py:322`, `backend/app/modules/store/routes/material_returns.py:348` |
| Bin must be of the store; serial numbers must be units that are out on issue | Messages from the bin and serial checks | `backend/app/modules/store/routes/material_returns.py:376`, `backend/app/modules/store/services/serials.py:272` |
| No approver found (422), with a hint such as "You are the manager of '<store>' and can't approve your own return ..." | The engine message plus hints | `backend/app/modules/store/routes/material_returns.py:165`, `backend/app/modules/store/routes/material_returns.py:405` |
| Posting failure at approval | "Return ... can't be posted to stock: ... Fix the stock problem first, then approve it again." | `backend/app/modules/store/routes/material_returns.py:119` |

## 5. Approvals

| Document | Approval type | Approver | Source |
|---|---|---|---|
| Material return | `store.material_return` | One stage per source or condition that needs approval. Stage "Store in-charge — Other (no issue reference)": the manager of the return store. Stage "Department head — Damaged": head or heads of the department the material was issued to. Stage "Designated approver — Rejected (quality)": the designated users of that condition, or the store manager when none are named | `backend/app/modules/store/services/approvals.py:77`, `backend/app/modules/store/models/doc_type.py:59` |

Rules:

- Workflows start off by default. An admin switches each one on in the approval workflow screen. While the workflow is off, a submitted document is approved at once (`backend/app/modules/organization/services/approval_engine.py:52`, `backend/app/modules/organization/services/approval_engine.py:789`).
- The creator cannot approve their own return (four-eyes). The check applies to admins too (`backend/app/modules/store/routes/material_returns.py:227`, `backend/app/modules/store/routes/material_returns.py:436`).
- Approvers need no Store grant. A department head usually has none (`backend/app/modules/store/routes/material_returns.py:226`). A user who is an approver can open the return without Store access (`backend/app/modules/store/routes/material_returns.py:261`).
- Admin status alone does not allow approval of the older step-based returns (`backend/app/modules/store/routes/material_returns.py:457`). Returns raised before the central engine finish on their own `store_material_return_approvals` steps (`backend/app/modules/store/models/material_return.py:74`, `backend/app/modules/store/routes/material_returns.py:473`).
- Who approves is not set in the Issue Types screen. It is set in the approval workflow "Material return" (`backend/app/modules/store/routes/doc_types.py:126`).

Notifications: the event `return_submitted` goes to holders of `store:returns:approve`, `return_decided` to holders of `store:returns:view`; on the central engine the decision sends the role event `return_decided` and skips the person who raised the return, who is told by the approval engine (`backend/app/modules/store/routes/material_returns.py:411`, `backend/app/modules/store/routes/material_returns.py:130`, `backend/app/modules/store/routes/material_returns.py:141`). The direct messages `material_return_approved` and `material_return_rejected` are sent only in the older step-based path (`backend/app/modules/store/routes/material_returns.py:487`, `backend/app/modules/store/routes/material_returns.py:515`). See [notification-events.md](../../03-reference/notification-events.md).

## 6. Who can do what

| Action | Permission | Data scope | Source |
|---|---|---|---|
| List and open issues | `store` module; `store` / `issues` / `view` or `store` / `returns` / `create` (the return form picks from issues) | Store data scope: issue owner, requester, or plant of the issue store | `backend/app/modules/store/routes/material_issues.py:123`, `backend/app/modules/store/access.py:123` |
| Create an issue, form standard, lookups, dispatch project list, lines import | `store` / `issues` / `create` | The store must be in the user's store scope | `backend/app/modules/store/routes/material_issues.py:409`, `backend/app/modules/store/routes/material_issues.py:416` |
| Send material out on a job work challan | Additionally feature `issues` / `job_work` / `create` | Same | `backend/app/modules/store/routes/material_issues.py:434` |
| Print slip, print issue register | `store` / `issues` / `print` | Store scope | `backend/app/modules/store/routes/material_issues.py:365`, `backend/app/modules/store/routes/material_issues.py:318` |
| Print Gate Outward Register | `issues` / `print` or `transfers` / `print` | Store scope | `backend/app/modules/store/routes/material_issues.py:351` |
| List returns | `store` / `returns` tab access | Store data scope | `backend/app/modules/store/routes/material_returns.py:237` |
| Open a return | Store `returns` / `view` with scope, or being (or having been) an approver of it | As described | `backend/app/modules/store/routes/material_returns.py:261` |
| Create a return | `store` / `returns` / `create` | Store scope | `backend/app/modules/store/routes/material_returns.py:273` |
| Approve or reject a return | The approver the workflow resolves; no Store grant needed | Approver only | `backend/app/modules/store/routes/material_returns.py:226` |
| Rename an issue type | Portal admin only | None | `backend/app/modules/store/routes/doc_types.py:182` |

Issue Types in the permission matrix is view-only (`backend/app/core/permission_registry.py:210`). Store data scope is described in [README.md](README.md). The data scope registrations for issues and returns are in `backend/app/modules/store/access.py:123` and `backend/app/modules/store/access.py:125`.

A role can limit which issue types its members may use, through the visibility setting on `store:issues`. The server refuses a type the role does not allow and requires a type from a restricted role (`backend/app/core/features/store.py:165`, `backend/app/modules/store/routes/material_issues.py:428`).

## 7. Issue type settings

- The lists in `store_doc_types` are `stock_entry`, `issue`, `return_source`, `return_condition` (`backend/app/modules/store/models/doc_type.py:17`).
- `issue`, `return_source` and `return_condition` are fixed in code. They cannot be added, switched off or deleted. Only a rename by an admin is allowed (409 otherwise) (`backend/app/modules/store/routes/doc_types.py:131`, `backend/app/modules/store/routes/doc_types.py:170`, `backend/app/modules/store/routes/doc_types.py:179`).
- On every load of a fixed list the code defaults are restored: approval rule, "needs an issue", active. Rows not in the code list are switched off. This closes an approval bypass left in old data (`backend/app/modules/store/routes/doc_types.py:134`).
- `stock_entry` types are history only. Create, update and delete return 410, with the text "Stock entry types can't be added or changed any more ..." (`backend/app/modules/store/routes/doc_types.py:110`, `backend/app/modules/store/routes/doc_types.py:352`).
- A type cannot be deleted. It is deactivated instead (`backend/app/modules/store/routes/doc_types.py:346`).

## 8. Project stock on an issue

Material held for a project is a reservation with a project link. Types that may carry a project: `production`, `rework`, `project`, `dispatch` (`backend/app/modules/store/services/project_stock.py:56`).

- An issue for the same project consumes that project's holds first. An issue for another project, or none, cannot take held stock and is refused with the name of the holder (`backend/app/modules/store/services/project_stock.py:358`).
- A Store Manager, the store's manager or an admin can override with a recorded reason. The reason is added to the issue remarks and stored in `project_stock_override_reason` (`backend/app/modules/store/routes/material_issues.py:563`, `backend/app/modules/store/routes/material_issues.py:571`).
- A project without units is booked to the project itself. A historic sales-order project needs its unit (`backend/app/modules/store/services/project_stock.py:3`).
- Bought-out material of a project PO line is held automatically when the GRN puts it into Free stock (`backend/app/modules/store/services/project_stock.py:542`).

## 9. Numbering and generated documents

| Item | Format | Source |
|---|---|---|
| Material issue | `MI-[YEAR]-[NNNN]` | `backend/app/modules/store/service.py:22` |
| Material return | `MR-[YEAR]-[NNNN]` | `backend/app/modules/store/service.py:92` |
| Store Requisition Slip (F/STR/04) | Excel in the owner's layout, one issue, or a PDF with `format=pdf` (the Print Slip button asks for the PDF and prints it from a hidden frame; when the browser cannot print from the frame, the PDF opens in a new tab). The Excel download is still served by the route but the issue page no longer offers it | `backend/app/modules/store/services/iso_registers.py:12`, `backend/app/modules/store/services/iso_registers.py:310`, `backend/app/modules/store/routes/material_issues.py:367`, `frontend/src/app/dashboard/store/issues/[id]/page.tsx:42`, `frontend/src/lib/storePrintApi.ts:33` |
| Material Issue Register (F/STR/05) | Excel, issues in a date range of at most 366 days | `backend/app/modules/store/services/iso_registers.py:13`, `backend/app/modules/store/services/iso_registers.py:46` |
| Gate Outward Register (F/STR/03) | Excel: challan issues, returns to vendor, transfers to another plant | `backend/app/modules/store/services/iso_registers.py:16` |
| Job work delivery challan | Managed Word document `store_job_work_challan`, shown on the issue page of a job work issue | `backend/app/modules/store/reports/job_work_challan.py:1`, `frontend/src/app/dashboard/store/issues/[id]/page.tsx:182` |

## 10. Links to other modules

| Module | What | Source |
|---|---|---|
| Procurement | "Issue from stock" on a PR line creates an issue and splits the line between stock and purchase | `backend/app/modules/p2p/routes/p2p_requests.py:1952`, `backend/app/modules/p2p/routes/p2p_requests.py:1979` |
| Quality | Dispatch release; NCR, inspection lot and rework links; job work inspection lot on return | `backend/app/modules/store/routes/material_issues.py:480`, `backend/app/modules/store/issue_forms.py:36` |
| Finance | Credit check on dispatch | `backend/app/modules/store/routes/material_issues.py:488` |
| ERP (service) | Spares issue booked on the service request | `backend/app/modules/store/routes/material_issues.py:602` |
| Projects | Project holds and lifecycle stage on dispatch | `backend/app/modules/store/routes/material_issues.py:613` |
| Maintenance, Departments, Customers (CRM), Vendors | "Against" references of the issue types | `backend/app/modules/store/issue_forms.py:179` |
| Organization | The approval engine, workflows and department heads | `backend/app/modules/store/routes/material_returns.py:12` |

## 11. Not built or switched off

- No cancel, edit or approval of a material issue exists in the code (`backend/app/modules/store/services/approvals.py:27`).
- The Store setting screen for Issue Rules was retired on 2026-10-12. The fixed standard replaced it (`backend/app/modules/store/routes/settings.py:1`).
- Free-form stock entry is removed (410) (`backend/app/modules/store/routes/stock.py:283`).
- Workflows for returns are off until an admin switches them on (`backend/app/modules/organization/services/approval_engine.py:52`).

## Open questions

- The error text for editing a fixed list still says extra mandatory fields are set in "Store › Settings › Issue Rules" (`backend/app/modules/store/routes/doc_types.py:175`), although that screen was retired (`backend/app/modules/store/routes/settings.py:1`). Checked the Store settings navigation, which lists no Issue Rules section (`frontend/src/components/store/StoreSettingsNav.tsx:11`). The owner should confirm the message is to be corrected.
- Whether the approval workflow "Material return" is switched on in the live database cannot be read from the code. The engine default is off (`backend/app/modules/organization/services/approval_engine.py:52`).
