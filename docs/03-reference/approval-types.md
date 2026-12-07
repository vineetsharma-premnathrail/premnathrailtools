# Approval document types

> **GENERATED FILE. Do not edit by hand.** Source: `approval_engine.transaction_types()`. Generated on 2026-12-07 from commit 3cdd5ead plus uncommitted changes in the working tree. Regenerate with `python docs/_tools/refresh.py`. To change this file, change the code or the generator.


**50 document types** go through the central approval engine. Workflows start **OFF** by default; an admin switches each one on in Organization > Approval workflows. One workflow per document type; roles only name approvers.

| Key | Module | Label | Self-approval default | Distinct approvers | Permission required | Default stages |
|---|---|---|---|---|---|---|
| `accounts.bank_guarantee` | accounts | Bank guarantee / LC / EMD | no | no | yes | Finance approver > Director (final approval) |
| `accounts.credit_note` | accounts | Credit note | no | no | yes | Credit note approver |
| `accounts.credit_release` | accounts | Credit block release | no | no | yes | Finance approver > Director (large excess) |
| `accounts.debit_note` | accounts | Debit note | no | no | yes | Debit note approver |
| `accounts.depreciation_run` | accounts | Depreciation run | yes | no | yes | Depreciation approver |
| `accounts.internal_order_reopen` | accounts | Reopen closed internal order | yes | no | no | Director |
| `accounts.journal_voucher` | accounts | Manual journal voucher | no | no | yes | Journal approver |
| `accounts.payment_run` | accounts | Payment run (proposal) | no | no | yes | Finance approver > Director (final approval) |
| `accounts.payment_voucher` | accounts | Payment voucher | no | no | yes | Finance approver > Director (final approval) |
| `accounts.period_close` | accounts | Accounting period close | yes | no | yes | Period close approver |
| `accounts.purchase_invoice` | accounts | Purchase invoice | no | no | yes | 3-way-match variance > Posting approver |
| `accounts.sales_invoice` | accounts | Sales invoice | no | no | yes | Invoice approver |
| `accounts.year_end_close` | accounts | Financial year close | yes | no | yes | Year-end close approver |
| `crm.quotation` | crm | CRM quotation | no | no | yes | BD Head > Senior manager > Director |
| `design.bom_revision` | design | BOM revision release | no | yes | yes | Check > Approval |
| `design.change_notice` | design | Engineering change notice (without ECR) | no | no | yes | Approval |
| `design.document_revision` | design | Drawing / document revision release | no | yes | yes | Check > Approval |
| `electrical.bom_selection` | electrical | Electrical component selection | yes | no | yes | Electrical jobs approver |
| `electrical.drawing_revision` | electrical | Electrical drawing revision | no | no | yes | Drawings approver |
| `erp.machine` | projects | New machine | no | no | no | Machine approval (Director) |
| `erp.service_contract` | erp | Service contract (AMC / CMC) | no | yes | yes | Service contract approvers > Director (final approval) |
| `erp.sr_closure` | erp | Service request closure | no | no | no | SR closure approval (Director) |
| `hr.attendance_regularisation` | hr | Attendance regularization | no | no | no | Reporting manager |
| `hr.expense` | hr | Expense claim | no | no | no | Reporting manager |
| `hr.geo_punch` | hr | Punch outside punch locations | no | no | no | Reporting manager |
| `hr.leave` | hr | Leave request | no | no | no | Reporting manager |
| `hr.overtime` | hr | Overtime | no | no | no | Reporting manager |
| `hr.safety_closure` | hr | Safety incident closure | no | no | no | Plant head / EHS approver > Director |
| `hr.travel` | hr | Travel request | no | no | no | Reporting manager |
| `hydraulic.bom_release` | hydraulic | Hydraulic BOM release | yes | no | yes | BOM approver |
| `hydraulic.circuit` | hydraulic | Hydraulic / pneumatic circuit | no | no | yes | Circuit approver |
| `hydraulic.test_result` | hydraulic | Hydraulic test result | yes | no | yes | Test approver |
| `maintenance.work_order` | maintenance | Maintenance work order close-out | yes | no | yes | Work order approver |
| `p2p.po_amendment` | p2p | Purchase order amendment | no | yes | no | Director (final approval) |
| `p2p.purchase_order` | p2p | Purchase order | no | yes | no | Director (final approval) |
| `p2p.purchase_requisition` | p2p | Purchase requisition | yes | no | no | PR approvers |
| `p2p.rfq_reopen` | p2p | RFQ reopen after Send to Accounts | no | no | no | Accounts > RFQ purchaser |
| `production.bom_activation` | production | BOM activation | yes | no | yes | BOM approver |
| `production.rrv_signoff` | production | RRV sign-off | yes | no | yes | Build manager or production manager |
| `production.work_order_release` | production | Work order release | yes | no | yes | Work order approver |
| `projects.milestone_acceptance` | projects | WBS acceptance | yes | no | no | Management acceptance |
| `quality.capa_closure` | quality | CAPA effectiveness (D8) | yes | no | yes | Quality head |
| `quality.complaint_decision` | quality | Customer complaint close / reject | yes | no | yes | Quality head |
| `quality.inspection_plan` | quality | Inspection plan | yes | no | yes | Quality head |
| `quality.ncr_disposition` | quality | NCR disposition | yes | yes | no | Quality engineer > Quality head > Design > Purchase > Director |
| `quality.vendor_approval` | quality | Vendor approval (Trial → Approved) | yes | no | yes | Quality head |
| `quality.vendor_block` | quality | Vendor block / unblock | yes | no | no | Director |
| `store.material_return` | store | Material return | no | no | no | Store in-charge — Other (no issue reference) > Department head — Damaged > Designated app… |
| `store.stock_adjustment` | store | Stock adjustment | no | no | yes | Store manager named on the adjustment |
| `store.stock_transfer` | store | Stock transfer | no | no | yes | Manager of the sending store |
