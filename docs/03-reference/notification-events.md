# Notification events

> **GENERATED FILE. Do not edit by hand.** Source: `app/core/notification_events.py`. Generated on 2026-12-08 from commit 9d964419 plus uncommitted changes in the working tree. Regenerate with `python docs/_tools/refresh.py`. To change this file, change the code or the generator.


459 role-routed events and 277 direct types.

Channels: Portal bell, Email, Microsoft Teams. Role > Notifications decides who gets what; defaults below apply until customised.

## accounts

| Event | Label | Trigger | Needs access | Kind | Default channels |
|---|---|---|---|---|---|
| `closing_stock_posted` | Closing stock posted | a month-end closing-stock valuation is posted to the ledger | `accounts:inventory.closing_stock:view` | info | bell |
| `cost_estimate_marked` | Cost estimate waiting for release | a product cost estimate is marked for release to the standard price | `accounts:product_costing:approve` | approval | bell |
| `credit_release_decided` | Credit release decided | a credit block release is approved or rejected | `accounts:credit_management:view` | info | bell |
| `credit_release_requested` | Credit block release requested | a sales order confirmation or dispatch stopped by the credit check asks Finance for a release | `accounts:credit_management:approve` | approval | bell, teams |
| `depreciation_requested` | Depreciation run waiting for approval | someone requests the monthly depreciation run and it waits for approval | `accounts:depreciation:approve` | approval | bell |
| `direct:accounts_bg_expiring` | Bank guarantee expiring | a bank guarantee or similar instrument is nearing expiry or its claim period and needs extending or… | `` | reminder | bell, teams |
| `direct:accounts_dispute_assigned` | Dispute assigned to you | a customer dispute is raised with you as its owner | `` | assignment | bell, teams |
| `direct:collections_follow_up` | Collection follow-up today | the follow-up date of a collection note is today | `` | reminder | bell, teams |
| `direct:collections_promise_broken` | Promise to pay broken | a customer's promised payment date passes without the promised amount received | `` | reminder | bell, teams |
| `direct:credit_release_decision` | Your credit release was decided | Finance releases or refuses a credit release you asked for | `` | info | bell |
| `direct:sales_billing_due` | Billing due on a sales order | a billing milestone of a sales order becomes due to be invoiced | `` | info | bell |
| `direct:security_vendor_bank` | Security alert: vendor bank details | a vendor's bank details are first entered, a change is asked for, approved, rejected or withdrawn (… | `` | security | bell, teams |
| `dispute_raised` | Customer dispute raised | a customer disputes an invoice (the amount is held out of collections) | `accounts:disputes:view` | info | bell |
| `dispute_resolved` | Customer dispute resolved | a customer dispute is closed (credit note, paid, written off …) | `accounts:disputes:view` | info | bell |
| `guarantee_approved` | Bank guarantee approved — apply to the bank | a bank guarantee / LC / EMD application is fully approved | `accounts:guarantees.lifecycle:edit` | info | bell |
| `guarantee_expiring` | Bank guarantee expiring | an active guarantee / LC / EMD's expiry or claim period ends in 30, 15, 7 or 1 day(s), or has passe… | `accounts:guarantees.lifecycle:edit` | reminder | bell, teams |
| `guarantee_invoked` | Bank guarantee invoked | the beneficiary invokes (claims) a guarantee — given by us or in our favour | `accounts:guarantees:view` | info | bell, teams |
| `guarantee_rejected` | Bank guarantee returned / rejected | an approver returns or rejects a bank guarantee / LC / EMD application | `accounts:guarantees:view` | info | bell |
| `guarantee_submitted` | Bank guarantee waiting for approval | a bank guarantee / LC / EMD we are applying for is sent for approval | `accounts:guarantees:approve` | approval | bell, teams |
| `journal_submitted` | Journal voucher waiting for approval | a manual journal voucher is submitted for approval (maker-checker) | `accounts:journal_vouchers:approve` | approval | bell, teams |
| `payment_run_approved` | Payment run approved — ready to execute | a payment run passes its last approval and can be executed into payment vouchers | `accounts:payment_runs.execution:create` | info | bell, teams |
| `payment_run_executed` | Payment run executed — upload the bank file | a payment run is executed (payment vouchers posted); the bank upload file is ready | `accounts:payment_runs.bank_file:export` | info | bell |
| `payment_run_submitted` | Payment run waiting for approval | a payment proposal (vendor bills picked for payment) is sent for approval | `accounts:payment_runs:approve` | approval | bell, teams |
| `payment_submitted` | Payment voucher waiting for approval | a vendor payment (or a receipt / expense payment above the Finance Settings limit) is held for appr… | `accounts:payments:approve` | approval | bell, teams |
| `period_close_requested` | Period close waiting for approval | someone asks to close an accounting month and it waits for its approver (Period Close › Approve) | `accounts:period_close:approve` | approval | bell, teams |
| `period_closed` | Accounting period closed | an accounting month is closed — no more vouchers can be posted into it | `accounts:period_close:view` | info | bell |
| `promise_broken` | Customer promise to pay broken | a customer's promise to pay passed its date without the promised amount coming in | `accounts:collections:view` | reminder | bell |
| `purchase_invoice_posted` | Vendor bill posted — due for payment | a vendor bill is approved and posted to the books, so it now falls due for payment | `accounts:payments:create` | info | bell |
| `purchase_invoice_submitted` | Purchase invoice waiting for approval | a recorded vendor bill (within 3-way-match tolerance) is submitted for posting approval | `accounts:purchase_invoices:approve` | approval | bell |
| `purchase_invoice_variance` | Purchase invoice variance waiting for approval | a vendor bill outside 3-way-match tolerance (PO / GRN / invoice differ) is submitted and needs vari… | `accounts:purchase_invoices.variance_approval:approve` | approval | bell, teams |
| `sales_invoice_e_invoice_pending` | Sales invoice issued without e-invoice (IRN) | a sales invoice is issued with no IRN recorded — generate it on the IRP portal and record it | `accounts:sales_invoices.e_invoice:edit` | info | bell |
| `sales_invoice_submitted` | Sales invoice waiting for approval | a draft sales invoice is submitted to be issued / posted | `accounts:sales_invoices:approve` | approval | bell |
| `standard_price_released` | Standard price released | a cost estimate is released and becomes the item's new standard price | `accounts:product_costing:view` | info | bell |
| `year_close_requested` | Financial year close waiting for approval | someone asks to close a financial year and it waits for its approver (Year-end Close › Approve) | `accounts:year_end_close:approve` | approval | bell, teams |

## crm

| Event | Label | Trigger | Needs access | Kind | Default channels |
|---|---|---|---|---|---|
| `direct:activity_followup_due_today` | Follow-up due today | an open follow-up is due today | `` | reminder | bell, teams |
| `direct:activity_followup_due_tomorrow` | Follow-up due tomorrow | an open follow-up is due tomorrow | `` | reminder | bell, teams |
| `direct:activity_followup_overdue` | Follow-up overdue | an open follow-up is past its due date | `` | reminder | bell, teams |
| `direct:crm_library_share` | Knowledge Hub file shared with you | someone shares a Knowledge Hub file with you | `` | info | bell |
| `direct:crm_tender_deadline` | Tender closing soon | a tender is a few days from its closing or submission date | `` | reminder | bell, teams |
| `direct:rnd_file_shared_with_bd` | R&D shared a file with BD | someone in R&D shares a requirement file with the BD team with one click | `` | info | bell |
| `direct:rnd_request_closed` | R&D closed your request | R&D closes a Technical Offer Request without a response | `` | info | bell |
| `direct:rnd_request_details_asked` | R&D needs more details | R&D asks for more details on a requirement you sent — reply to R&D on the record (no re-send needed) | `` | info | bell |
| `direct:rnd_request_responded` | R&D responded to your request | R&D responds to a Technical Offer Request you sent | `` | info | bell |
| `direct:rnd_requirement_accepted` | R&D accepted the requirement | R&D accepts a revision of your customer requirement | `` | info | bell |
| `direct:rnd_requirement_returned` | R&D returned the requirement | R&D returns a revision of your customer requirement for correction | `` | assignment | bell, teams, email |
| `followup_overdue` | Follow-up overdue | an open inquiry / tender follow-up passed its follow-up date yesterday | `crm:inquiries_tenders.followups:view` | reminder | bell |
| `inquiry_received` | New inquiry received | a new customer inquiry is logged in CRM | `crm:inquiries_tenders:view` | info | bell |
| `quotation_approved` | Quotation approved | a quotation is released (approved) and can be sent to the customer | `crm:inquiries_tenders.quotations:view` | info | bell |
| `quotation_expired` | Quotation expired | a sent / approved quotation's validity ended without a customer decision | `crm:inquiries_tenders.quotations:view` | info | bell |
| `quotation_expiring` | Quotation validity ending soon | a sent / approved quotation's validity ends in 3 days | `crm:inquiries_tenders.quotations:view` | reminder | bell, teams |
| `quotation_rejected` | Quotation rejected | an approver rejects a quotation | `crm:inquiries_tenders.quotations:view` | info | bell |
| `quotation_returned` | Quotation returned for changes | an approver returns a quotation to its creator for changes | `crm:inquiries_tenders.quotations:view` | info | bell |
| `quotation_submitted` | Quotation sent for approval | a quotation is submitted for approval | `crm:inquiries_tenders.quotations:approve` | approval | bell, teams |
| `rnd_accepted` | R&D accepted a requirement | R&D accepts a requirement (or a new revision of it) that BD sent | `crm:inquiries_tenders.send_tor:view` | info | bell |
| `rnd_returned` | R&D returned a requirement | R&D returns a requirement to BD with the reason to fix before it is sent again | `crm:inquiries_tenders.send_tor:view` | info | bell |
| `tender_received` | New tender added | a new tender is added in CRM | `crm:inquiries_tenders:view` | info | bell |
| `tender_submission_due` | Tender submission date approaching | a live tender's last date (closing date-time, else submission date) is 7, 3 or 1 day(s) away | `crm:inquiries_tenders:view` | reminder | bell, teams |
| `tor_closed` | R&D closed a Technical Requirement without a response | R&D closes a Technical Requirement (TOR) without a response — nothing to deliver; BD continues and … | `crm:inquiries_tenders.send_tor:view` | info | bell |
| `tor_responded` | R&D answered a Technical Requirement | R&D submits its response to a Technical Requirement (TOR) sent from an inquiry / tender | `crm:inquiries_tenders.send_tor:view` | info | bell |

## design

| Event | Label | Trigger | Needs access | Kind | Default channels |
|---|---|---|---|---|---|
| `bom_released` | BOM revision released | a BOM revision is released — the one Purchase buys, Store issues and Production builds to | `design:boms:view` | info | bell |
| `bom_returned` | BOM revision returned | a checker or approver returns a BOM revision to its author | `design:boms:view` | info | bell |
| `bom_submitted` | BOM revision sent for check | a BOM revision is submitted for check and release | `design:boms.check_release:approve` | approval | bell, teams |
| `comment_action_added` | Customer comment action added | a customer comment on a submission is logged as an action for a designer | `design:reviews.comment_actions:view` | assignment | bell |
| `customer_approval_needed` | Drawing ready for customer approval | a drawing revision is approved internally and must go to the customer in a submission | `design:reviews.customer_submissions:create` | assignment | bell |
| `customer_response_overdue` | Customer response overdue | a sent customer submission passed its response due date (repeats weekly) | `design:reviews.customer_submissions:view` | reminder | bell, teams |
| `customer_response_recorded` | Customer response recorded | the customer's response to a drawing submission is recorded | `design:reviews.customer_submissions:view` | info | bell |
| `direct:design_approval_requested` | Design approval needed | the checker passes a document or BOM revision and it waits for approval | `` | approval | bell, teams |
| `direct:design_bom_released` | BOM released | a BOM revision is released and can be used for material planning, purchasing and production | `` | info | bell |
| `direct:design_customer_approved` | Customer approved a drawing | the customer approves a submitted document revision | `` | info | bell |
| `direct:design_customer_comment` | Customer comment to address | a customer's comment on a submission is logged as an action and assigned to someone | `` | assignment | bell, teams |
| `direct:design_customer_overdue` | Customer response overdue | a drawing or document sent to the customer has had no response past its due date | `` | reminder | bell, teams |
| `direct:design_customer_rejected` | Customer rejected a drawing | the customer rejects a submitted document revision | `` | info | bell |
| `direct:design_ecn_ack_pending` | Change notice acknowledgement pending | an implemented engineering change notice has not been acknowledged by a department after 3 days | `` | reminder | bell, teams |
| `direct:design_ecn_approved` | Engineering change notice approved | an ECN is approved, or opened from an approved ECR, and the affected revisions must be raised under… | `` | info | bell |
| `direct:design_ecn_cancelled` | Engineering change notice cancelled | a submitted ECN is cancelled or withdrawn, so no decision is needed | `` | info | bell |
| `direct:design_ecn_closed` | Engineering change notice closed | every department has acknowledged an ECN and it is closed | `` | info | bell |
| `direct:design_ecn_implemented` | Engineering change released | an ECN is implemented; the departments must acknowledge it | `` | info | bell |
| `direct:design_ecn_rejected` | Engineering change notice rejected | an ECN is rejected | `` | info | bell |
| `direct:design_ecr_decided` | Engineering change request decided | an ECR is approved, rejected or deferred | `` | info | bell |
| `direct:design_ecr_raised` | Engineering change request raised | an engineering change request (ECR) is raised | `` | info | bell |
| `direct:design_ecr_ready` | Change board has voted | every change board member has voted and the ECR is ready for a decision | `` | approval | bell, teams |
| `direct:design_ecr_vote` | Change board vote needed | the impact of an ECR is checked and the board is asked to vote | `` | approval | bell, teams |
| `direct:design_new_item_request` | New item code needed for a BOM | a BOM revision lists items that do not exist in the Item Master yet | `` | info | bell |
| `direct:design_request_assigned` | Design request assigned | a design request is accepted with, or changed to, a new lead designer | `` | assignment | bell, teams |
| `direct:design_request_new` | New design request | a design request is raised (including the one opened when a sales order is confirmed) and needs a l… | `` | info | bell |
| `direct:design_request_overdue` | Design request overdue | a design request is past its due date and still with Design | `` | reminder | bell, teams |
| `direct:design_request_status` | Design request status changed | the status of a design request changes | `` | info | bell |
| `direct:design_request_waiting` | Design waiting for input | Design marks a request as waiting on the requester for input, or the request is marked back with De… | `` | assignment | bell, teams |
| `direct:design_requirement_revised` | Design requirement revised | the technical requirement of a design request is revised | `` | info | bell |
| `direct:design_review_overdue` | Design review waiting on you | a document or BOM revision has waited too many days for its check or approval | `` | reminder | bell, teams |
| `direct:design_revision_approved` | Revision ready for customer approval | a document revision is approved internally and still needs the customer's approval | `` | info | bell |
| `direct:design_revision_recalled` | Revision recalled | the author recalls a revision to draft, so no action is needed for now | `` | info | bell |
| `direct:design_revision_released` | Revision released | a document or BOM revision is released as the controlled revision | `` | info | bell |
| `direct:design_revision_returned` | Revision returned to draft | a checker or approver returns a document or BOM revision to draft with a comment | `` | info | bell |
| `drawing_released` | Drawing revision released | a drawing / document revision is released (it supersedes the previous one) | `design:documents:view` | info | bell |
| `drawing_returned` | Drawing revision returned | a checker or approver returns a drawing revision to its author | `design:documents:view` | info | bell |
| `drawing_submitted` | Drawing revision sent for check | a drawing / document revision is submitted for check and release | `design:documents.check_release:approve` | approval | bell, teams |
| `ecn_acknowledgement_needed` | Released ECN needs acknowledgement | an ECN is released and departments must acknowledge they acted on it | `design:change_notices.ecn_acknowledge:submit` | assignment | bell, teams |
| `ecn_released` | Engineering change released | an ECN is released (implemented) with its new drawing / BOM revisions | `design:change_notices:view` | info | bell |
| `ecr_decided` | ECR decided | the Design head approves, rejects or defers an ECR | `design:change_notices:view` | info | bell |
| `ecr_raised` | Change request (ECR) raised | someone raises an engineering change request — its impact needs checking | `design:change_notices.ecr_impact:edit` | assignment | bell |
| `ecr_ready_for_decision` | ECR ready for decision | every change-board member has voted on an ECR | `design:change_notices.ecr_decision:approve` | approval | bell, teams |
| `request_accepted` | Design request accepted | the Design head accepts a design request with its lead designer | `design:project_work:view` | info | bell |
| `request_overdue` | Design request overdue | an active design request passed its due date while waiting on Design (daily) | `design:project_work:view` | reminder | bell, teams |
| `request_raised` | New design request | a design request is brought to Design and waits to be accepted | `design:project_work.request_progress:approve` | approval | bell |

## electrical

| Event | Label | Trigger | Needs access | Kind | Default channels |
|---|---|---|---|---|---|
| `bom_selection_approved` | BOM component selection approved | a BOM line's component selection is approved | `electrical:jobs.bom:view` | info | bell |
| `bom_selection_submitted` | BOM component selection sent for approval | a BOM line's make + part number is submitted for approval | `electrical:jobs.bom:approve` | approval | bell, teams |
| `direct:electrical_drawing_approved` | Electrical drawing approved | a drawing revision is approved and becomes the drawing in force | `` | info | bell |
| `direct:electrical_drawing_rejected` | Electrical drawing rejected | a drawing revision is rejected and a corrected revision must be raised | `` | info | bell |
| `direct:electrical_drawing_submitted` | Electrical drawing awaiting approval | a drawing revision is submitted for approval | `` | approval | bell, teams |
| `direct:electrical_inspection_requested` | Electrical QC inspection requested | an electrical job asks for its final electrical inspection | `` | info | bell |
| `direct:electrical_issue_assigned` | Electrical issue assigned | an issue on an electrical job is assigned or re-assigned | `` | assignment | bell, teams |
| `direct:electrical_issue_resolved` | Electrical issue resolved | an issue on an electrical job is resolved | `` | info | bell |
| `direct:electrical_job_assigned` | Electrical job assigned | an electrical job is created with, or changed to, a new lead engineer | `` | assignment | bell, teams |
| `direct:electrical_job_handed_over` | Electrical job handed over | the handover stage of an electrical job is completed | `` | info | bell |
| `direct:electrical_stage_assigned` | Electrical stage assigned | a stage of an electrical job is given a new owner | `` | assignment | bell, teams |
| `drawing_approved` | Drawing revision approved | a drawing revision is approved (it supersedes the previous one) | `electrical:jobs.drawings:view` | info | bell |
| `drawing_rejected` | Drawing revision rejected | an approver rejects a drawing revision | `electrical:jobs.drawings:view` | info | bell |
| `drawing_submitted` | Drawing revision waiting for approval | a drawing revision of an RRV electrical job is submitted for approval | `electrical:drawings:approve` | approval | bell, teams |
| `issue_logged` | Electrical issue logged | a troubleshooting issue is logged on a job | `electrical:troubleshooting:view` | info | bell |
| `job_assigned` | Electrical job assigned | a lead engineer is set (or changed) on an RRV electrical job | `electrical:jobs:view` | assignment | bell |
| `job_cancelled` | Electrical job cancelled | an RRV electrical job is cancelled | `electrical:jobs:view` | info | bell |
| `job_closed` | Electrical job closed | a handed-over job is closed and its records become final | `electrical:jobs:view` | info | bell |
| `job_handed_over` | RRV electrical handed over | the RRV Electrical Handover stage is completed | `electrical:jobs:view` | info | bell |
| `job_on_hold` | Electrical job put on hold | an RRV electrical job is put on hold | `electrical:jobs:view` | info | bell |
| `qc_requested` | Final QC inspection requested | a job raises its final electrical inspection in Quality | `electrical:jobs.handover:view` | info | bell |
| `test_failed` | Electrical test failed | a factory / commissioning test is recorded as failed | `electrical:testing:view` | info | bell |

## erp

| Event | Label | Trigger | Needs access | Kind | Default channels |
|---|---|---|---|---|---|
| `contract_billing_failed` | Contract billing period could not be invoiced | the daily contract job could not draft a due billing period's invoice | `erp:service_contracts.billing_plan:view` | reminder | bell |
| `contract_expiring` | Service contract ending — renewal due | an active AMC / CMC contract ends soon (daily contract job) | `erp:service_contracts.renew:view` | reminder | bell, teams |
| `contract_submitted` | Service contract waiting for approval | an AMC / CMC contract is sent for approval | `erp:service_contracts:approve` | approval | bell, teams |
| `direct:erp_contract_billing_failed` | Contract invoice could not be drafted | a billing period of a service contract fell due but its invoice could not be drafted | `` | info | bell |
| `direct:erp_contract_expiring` | Service contract ending | an active service contract is a set number of days from its end date and has not been renewed | `` | reminder | bell, teams |
| `direct:erp_import_result` | Machine or service request import finished | a machine or service request import finishes, with the counts created, skipped and failed | `` | info | bell |
| `direct:erp_sla_resolution_breach` | Resolution time breached | a service request passes its resolution due time without being resolved | `` | reminder | bell, teams |
| `direct:erp_sla_resolution_warning` | Resolution time about to breach | a service request has used 80 percent of its resolution time | `` | reminder | bell, teams |
| `direct:erp_sla_response_breach` | Response time breached | a service request passes its response due time without a first response | `` | reminder | bell, teams |
| `direct:erp_sla_response_warning` | Response time about to breach | a service request has used 80 percent of its response time | `` | reminder | bell, teams |
| `direct:pr_raised` | Purchase requisition raised for a service request | spares for a service request are sent to Purchase as a new purchase requisition | `` | info | bell |
| `direct:pr_received` | Purchase requisition fully received | every item of a service request's purchase requisition has been received | `` | info | bell |
| `direct:project_approved` | Machine approved | a machine registration is approved, so service requests can be raised on it | `` | info | bell |
| `direct:project_rejected` | Machine rejected | a machine registration is rejected; correcting and saving it sends it back for approval | `` | info | bell |
| `direct:sr_assigned` | A service request was assigned to you | a service request is assigned (or re-assigned) to you | `` | assignment | bell, teams |
| `direct:sr_close_approved` | Service request closure approved | the approver approves closing the service request | `` | info | bell |
| `direct:sr_close_rejected` | Service request closure sent back | the approver sends the service request back to In Progress instead of closing it | `` | info | bell |
| `direct:sr_closed` | Service request closed | a service request is closed | `` | info | bell |
| `direct:sr_spare_issued` | Spare issued for your service request | Store issues a spare against a service request assigned to you | `` | info | bell |
| `sr_assigned` | Service request assigned to an engineer | a service engineer is assigned (or re-assigned) to a service request — the engineer is told directly | `erp:service_requests:view` | assignment | bell |
| `sr_closed` | Service request closed | a service request is closed (directly or by closure approval) | `erp:service_requests:view` | info | bell |
| `sr_closure_pending` | Service request closure waiting for approval | the engineer finishes the work and sends the SR to Review for closure approval | `erp:service_requests:view` | approval | bell, teams |
| `sr_pr_raised` | Purchase requisition raised from a service request | spares for a service request are requisitioned to Purchase | `erp:service_requests.purchase_requisition:view` | info | bell |
| `sr_raised` | New service request raised | a customer complaint / service request is logged on a machine | `erp:service_requests:view` | info | bell |
| `sr_sla_alert` | Service request SLA at risk / breached | the daily SLA check finds an SR's response or resolution time about to run out or already passed | `erp:service_requests:view` | reminder | bell, teams |
| `sr_spare_issued` | Spare issued from Store for a service request | Store issues a spare to site against a service request (challan posted) | `erp:service_requests.spare_issue:view` | info | bell |

## hr

| Event | Label | Trigger | Needs access | Kind | Default channels |
|---|---|---|---|---|---|
| `capa_assigned` | Safety CAPA action assigned | a corrective / preventive action is added to an incident or handed to a new owner | `hr:safety.capa:view` | assignment | bell |
| `checklist_item_assigned` | Lifecycle checklist item assigned | joining / exit / transfer checklist items go to their owners | `hr:lifecycle.checklist:edit` | assignment | bell |
| `direct:hr_approval_pending_reminder` | HR request pending for days | an HR request (leave, claim and similar) has been waiting for a decision for several days | `` | reminder | bell, teams |
| `direct:hr_approval_rerouted` | Pending requests moved to you | an employee's reporting manager changes and their pending requests move to the new approver | `` | approval | bell, teams |
| `direct:hr_asset_issued` | Asset issued to you | HR issues a company asset (laptop, phone, tools …) to an employee | `` | info | bell |
| `direct:hr_asset_returned` | Asset return recorded | HR records that an asset was received back from the employee | `` | info | bell |
| `direct:hr_attendance` | Attendance correction decision | an attendance correction request is approved or rejected | `` | info | bell |
| `direct:hr_checklist_assigned` | Lifecycle checklist tasks assigned | a joining, exit, transfer or similar checklist is started and tasks are assigned to them | `` | assignment | bell, teams |
| `direct:hr_document_expiring` | Employee document expiring | an employee's document (licence, certificate, ID) is about to expire | `` | reminder | bell, teams |
| `direct:hr_exit_handover` | Handover from a leaver | an employee's exit is completed and their approvals, records and reportees are handed over to them | `` | assignment | bell, teams |
| `direct:hr_expense_approved` | Expense claim approved | an expense claim is approved | `` | info | bell |
| `direct:hr_expense_cancelled` | Expense claim withdrawn | the employee withdraws a claim that was waiting for a decision | `` | info | bell |
| `direct:hr_expense_paid` | Expense claim paid | Finance records the payment of an expense claim | `` | info | bell |
| `direct:hr_expense_rejected` | Expense claim rejected or returned | an expense claim is rejected or returned for changes | `` | info | bell |
| `direct:hr_leave` | Leave update | a leave request is approved, rejected or cancelled, HR adjusts a leave balance, or leave is applied… | `` | info | bell |
| `direct:hr_leave_entered` | Leave entered for an employee with no login | HR enters leave for an employee who has no portal login (saved approved at once) | `` | info | bell |
| `direct:hr_lifecycle_apply_failed` | Scheduled HR change not applied | a scheduled lifecycle event (promotion, transfer, confirmation) could not be applied on its effecti… | `` | info | bell |
| `direct:hr_lifecycle_completed` | Lifecycle event completed | a joining, exit, transfer, promotion or similar lifecycle event is completed | `` | info | bell |
| `direct:hr_manager_changed` | Your reporting manager has changed | their reporting manager leaves and they are moved to the handover person | `` | info | bell |
| `direct:hr_overtime_entered` | Overtime entered for your team member | HR enters overtime for an employee who has no portal login (saved approved at once) | `` | info | bell |
| `direct:hr_probation_ending` | Probation ending | an employee's probation period is about to end | `` | reminder | bell, teams |
| `direct:hr_safety` | Safety incident and follow-up | a safety incident is reported, someone is asked to lead its investigation, or a corrective action i… | `` | assignment | bell, teams |
| `direct:hr_travel_approved` | Travel request approved | a travel request is approved | `` | info | bell |
| `direct:hr_travel_cancelled` | Travel request cancelled | an employee cancels a travel request that was pending or approved | `` | info | bell |
| `direct:hr_travel_rejected` | Travel request rejected or returned | a travel request is rejected or returned for changes | `` | info | bell |
| `direct:hr_visitor_cancelled` | Visitor cancelled | a visit is cancelled by someone other than the host | `` | info | bell |
| `direct:hr_visitor_checked_in` | Your visitor has arrived | reception checks a visitor in | `` | info | bell |
| `direct:hr_visitor_registered` | Visitor registered for you | a visitor is registered to meet them, or the host of a visit is changed to them | `` | info | bell |
| `leave_submitted` | Leave request waiting for approval | an employee (or HR on their behalf) applies for leave | `hr:leave:approve` | approval | bell, teams |
| `overtime_submitted` | Overtime claim waiting for approval | overtime is claimed by an employee or generated from punches | `hr:approvals:approve` | approval | bell, teams |
| `period_locked` | Attendance period locked for payroll | a month's attendance is locked for the ADP payroll cut-off | `hr:attendance.periods:view` | info | bell |
| `period_unlocked` | Attendance period unlocked | a Director unlocks a locked attendance month (with a reason) | `hr:attendance.periods:view` | info | bell, teams |
| `regularization_submitted` | Attendance correction waiting for approval | an employee asks to regularize a past day's attendance | `hr:approvals:approve` | approval | bell, teams |
| `safety_incident_reported` | Safety incident reported | a safety incident (injury, near miss, dangerous occurrence …) is reported | `hr:safety:view` | info | bell, teams |
| `travel_submitted` | Travel request waiting for approval | an employee raises a travel request | `hr:travel:approve` | approval | bell, teams |
| `visitor_checked_in` | Visitor checked in at the gate | a visitor is checked in at the gate (pre-registered or walk-in) | `hr:visitors:view` | info | bell |

## hydraulic

| Event | Label | Trigger | Needs access | Kind | Default channels |
|---|---|---|---|---|---|
| `bom_released` | BOM released | a BOM revision is released (the previous released revision becomes obsolete) | `hydraulic:bom:view` | info | bell |
| `bom_revised` | New BOM revision raised | a released BOM is copied into a new draft revision | `hydraulic:bom:view` | info | bell |
| `bom_submitted` | BOM sent for release approval | a draft hydraulic / pneumatic BOM is submitted for release | `hydraulic:bom:approve` | approval | bell, teams |
| `circuit_approved` | Circuit approved | a circuit revision is approved and becomes the revision in force | `hydraulic:circuits:view` | info | bell |
| `circuit_returned` | Circuit returned for changes | a reviewer returns (or rejects) a circuit revision to draft | `hydraulic:circuits:view` | info | bell |
| `circuit_submitted` | Circuit submitted for review | a circuit diagram revision is sent for review | `hydraulic:circuits:approve` | approval | bell, teams |
| `direct:hyd_circuit_approved` | Hydraulic circuit approved | a circuit revision is approved | `` | info | bell |
| `direct:hyd_circuit_returned` | Hydraulic circuit returned for changes | a circuit revision is sent back with the reviewer's remarks | `` | info | bell |
| `direct:hyd_circuit_review` | Hydraulic circuit needs review | a circuit revision is submitted for approval | `` | approval | bell, teams |
| `test_failed` | Hydraulic / pneumatic test failed | a test / inspection is signed off with result 'fail' | `hydraulic:testing:view` | info | bell, teams |
| `test_result_submitted` | Test result waiting for sign-off | a tester submits a test / inspection result for sign-off | `hydraulic:testing:approve` | approval | bell, teams |

## maintenance

| Event | Label | Trigger | Needs access | Kind | Default channels |
|---|---|---|---|---|---|
| `amc_expiring` | Asset AMC / warranty expiring | an asset's AMC or warranty is about to expire / just expired (daily job) | `maintenance:assets:view` | reminder | bell, teams |
| `critical_breakdown` | Breakdown on a critical asset | a request reports a machine down on a criticality-A asset | `maintenance:requests:view` | info | bell, teams |
| `direct:maintenance_amc_expiring` | AMC or warranty expiring | an asset's AMC or warranty is about to expire or has just expired | `` | reminder | bell, teams |
| `direct:maintenance_permit_issued` | Work permit issued | a permit is issued on a work order and must be accepted before the work starts | `` | assignment | bell, teams |
| `direct:maintenance_pm_overdue` | Preventive maintenance overdue | a preventive maintenance job is past its due date and still open | `` | reminder | bell, teams |
| `direct:maintenance_reading_limit_breach` | Reading outside its limit | a meter or condition reading is outside its limits and a request is raised automatically | `` | info | bell |
| `direct:maintenance_request_acknowledged` | Maintenance request acknowledged | maintenance acknowledges the request | `` | info | bell |
| `direct:maintenance_request_raised` | Maintenance request raised | a maintenance request or breakdown is raised on an asset | `` | info | bell |
| `direct:maintenance_request_rejected` | Maintenance request rejected | a request is rejected or marked duplicate, with the reason | `` | info | bell |
| `direct:maintenance_spare_below_min` | Critical spare below minimum | a critical spare's total stock drops below its minimum or reorder level (once a day per spare) | `` | reminder | bell, teams |
| `direct:maintenance_wo_assigned` | Work order assigned to you | a work order, including a preventive-maintenance job, is assigned or re-assigned | `` | assignment | bell, teams |
| `direct:maintenance_wo_completed` | Work order completed | the technician completes a work order | `` | info | bell |
| `direct:maintenance_wo_confirmation_rejected` | Requester says the machine is not OK | the requester reports the machine is still not OK and the work order goes back to In Progress | `` | info | bell |
| `direct:maintenance_wo_confirmed` | Requester confirmed the machine is OK | the requester confirms the machine is working, so the job can be verified and closed | `` | info | bell |
| `direct:maintenance_wo_reopened` | Work order reopened | a completed work order is reopened after verification is rejected or sent back | `` | assignment | bell, teams |
| `permit_issued` | Work permit waiting for acceptance | a permit to work (PTW / LOTO) is issued and must be accepted at site | `maintenance:work_orders.permits:approve` | approval | bell, teams |
| `pm_overdue` | Preventive maintenance overdue | a PM work order is past its due date and not done (daily PM job) | `maintenance:schedule:view` | reminder | bell, teams |
| `reading_limit_breach` | Meter / condition reading out of limits | a reading is outside its measuring point's limits and a request is raised | `maintenance:assets.readings:view` | info | bell |
| `request_acknowledged` | Maintenance request acknowledged | Maintenance acknowledges a request (the requester is told directly) | `maintenance:requests:view` | info | bell |
| `request_raised` | Maintenance request raised | someone reports a fault / asks for maintenance on an asset | `maintenance:requests:view` | info | bell |
| `request_rejected` | Maintenance request rejected / duplicate | Maintenance rejects a request or marks it a duplicate (the requester is told directly) | `maintenance:requests:view` | info | bell |
| `spare_below_min` | Critical spare below minimum | a maintenance spare's total stock falls below its minimum / reorder level | `maintenance:spares:view` | reminder | bell, teams |
| `wo_assigned` | Work order assigned to a technician | a work order is assigned / re-assigned (incl. PM jobs) — the technician is told directly | `maintenance:work_orders:view` | assignment | bell |
| `wo_completed` | Work order completed — waiting for verification | the technician marks a job completed; it needs verifying and closing | `maintenance:work_orders.close_out:approve` | approval | bell, teams |
| `wo_pr_raised` | Purchase requisition raised from a work order | parts or outside service for a job are requisitioned to Purchase | `maintenance:work_orders.purchase:view` | info | bell |

## organization

| Event | Label | Trigger | Needs access | Kind | Default channels |
|---|---|---|---|---|---|
| `direct:access_changed` | Your access changed | a role they hold is changed, they are given or removed from a role, or their extra permissions or d… | `` | info | bell |
| `direct:access_expired` | Access expired | a time-limited role or permission reaches its end date and is removed | `` | info | bell |
| `direct:access_review` | Access review: confirm your team's access | an access review is started and their reports' roles and grants need a confirm or revoke | `` | assignment | bell, teams |
| `direct:access_review_reminder` | Access review reminder | an access review still has lines waiting for the reviewer's decision | `` | reminder | bell, teams |
| `direct:approval` | Approval needed, handed over or escalated | a request in any module waits for your approval, is handed over to you, is escalated or is overdue | `` | approval | bell, teams |
| `direct:approval_decided` | Your request was approved or rejected | an approver approves or rejects a request you raised (any module) | `` | info | bell |
| `direct:approval_returned` | Your request was returned for changes | an approver returns a request you raised for changes (any module) - you must change it and submit i… | `` | approval | bell, teams, email |
| `direct:feedback` | New feedback received | a user sends feedback from the portal | `` | info | bell |
| `direct:job_failed` | Background job failing | a scheduled background job fails twice in a row | `` | info | bell |
| `direct:security_org_change` | Security alert: department / plant heads changed | a department head, reporting manager, plant head or manager, or a plant's user assignment is changed | `` | security | bell, teams |
| `direct:security_role_change` | Security alert: role changed | someone creates, edits, copies or deletes a role, changes who holds a role, or widens a role's data… | `` | security | bell, teams |
| `direct:security_user_access` | Security alert: a person's access changed | someone changes a person's roles, extra permissions, personal data access, plants or approval-head … | `` | security | bell, teams |
| `direct:security_workflow_change` | Security alert: approval workflow changed | an approval workflow is saved with stages removed, switched off or reset | `` | security | bell, teams |
| `direct:sod_mitigated` | Conflicting duties accepted | someone accepts a high-risk segregation-of-duties conflict for a user | `` | info | bell |
| `financial_year_changed` | Financial year added or its status changed | a financial year is added, or its status changes (open / closed) | `organization:info.financial_years:view` | info | bell |
| `partners_changed` | Directors changed | someone is added to or removed from the company's Directors (the top approval level) | `organization:info.partners:view` | info | bell, teams |
| `role_changed` | Role permissions changed | a role's permissions, data access or active / everyone flags are changed | `organization:roles:view` | info | bell |
| `role_members_changed` | Role holders changed | people are given or removed from a role (from the role's Users tab or a user's Roles) | `organization:roles.members:view` | info | bell |
| `statutory_changed` | Legal / tax details changed | a company registration or tax detail (GSTIN, PAN, TAN, CIN, registrations, tax set-up) is changed | `organization:info.statutory:view` | info | bell |
| `user_deactivated` | User deactivated / reactivated | a portal user is deactivated (can no longer sign in) or reactivated | `organization:users:view` | info | bell |
| `workflow_changed` | Approval workflow changed | an approval workflow is saved with new stages / rules, or reset to its default | `organization:workflows:view` | info | bell |

## p2p

| Event | Label | Trigger | Needs access | Kind | Default channels |
|---|---|---|---|---|---|
| `buyer_assigned` | Purchaser assigned to a requisition | a purchaser is assigned to (or changed on) an approved requisition | `p2p:purchase_requisitions.buyer:view` | assignment | bell |
| `direct:p2p_ev_pre_po_receipt_recorded` | Material received before PO (purchaser) | Store receives material before a purchase order exists and the purchaser has to create the PO | `` | assignment | bell, teams |
| `direct:p2p_grn_completed` | Goods received on your requisition | a goods receipt against the requisition's PO is completed | `` | info | bell |
| `direct:p2p_grn_invoice_for_accounts` | Vendor invoice on a GRN | the store uploads the vendor invoice on a GRN, or a GRN with the invoice on it completes after the … | `` | assignment | bell, teams |
| `direct:p2p_grn_recorded` | Goods receipt recorded | Store records a goods receipt against the PO (short supply is called out) | `` | info | bell |
| `direct:p2p_line_buyer_reassigned` | Line moved to another purchaser | a requisition line is moved from one purchaser to another | `` | info | bell |
| `direct:p2p_line_short_closed` | Requisition line short-closed | a quantity on a requisition line is short-closed and will not be purchased | `` | info | bell |
| `direct:p2p_po_approval_pending` | Purchase order awaiting final approval | the PO approvers have approved and the purchase order needs one Director's final approval | `` | approval | bell, teams |
| `direct:p2p_po_approved` | Purchase order fully approved | the purchase order has all its approvals and is active | `` | info | bell |
| `direct:p2p_po_cancelled_after_approval` | Approved PO cancelled (vendor taken back) | an approved RFQ reopen cancels a purchase order that had all its approvals | `` | info | bell |
| `direct:p2p_po_closed` | PO closed | Accounts closes a PO (any balance not received is written off) | `` | info | bell |
| `direct:p2p_po_delivery_redated` | PO delivery date changed | the purchaser changes the delivery date of an overdue PO on the requisition | `` | info | bell |
| `direct:p2p_po_desk_new` | RFQ sent to Accounts - make the PO | a purchaser sends an RFQ's selected vendor to Accounts to make and upload the PO | `` | assignment | bell, teams |
| `direct:p2p_po_desk_po_ready` | PO approved - send it to the store | a PO Accounts uploaded is fully approved and waits for Move to GRN | `` | assignment | bell, teams |
| `direct:p2p_po_desk_reupload` | PO returned - upload a corrected Tally PO | an approver returns a PO as a PO mistake: the Tally PO itself is wrong and Accounts must upload a c… | `` | assignment | bell, teams |
| `direct:p2p_po_desk_uploaded` | PO uploaded - add the terms pages | Accounts uploads the Tally PO, or a corrected one after a return; the PO then waits for the purchas… | `` | assignment | bell, email, teams |
| `direct:p2p_po_discarded` | Draft purchase order discarded | a draft purchase order is discarded and its quantity is open to order again | `` | info | bell |
| `direct:p2p_po_rejected` | Purchase order rejected | an approver rejects the purchase order (the reason is in the message) | `` | info | bell |
| `direct:p2p_po_released_to_store` | PO sent to store | Accounts sends an approved PO to the store for goods receipt | `` | info | bell |
| `direct:p2p_po_returned` | Purchase order returned for changes | an approver returns the purchase order for changes (the reason is in the message) | `` | info | bell |
| `direct:p2p_po_send_to_vendor` | PO approved - send it to the vendor | a PO you buy gets its final approval: send it to the vendor (Send to vendor on the PO) | `` | assignment | bell, teams, email |
| `direct:p2p_po_terms_waiting_head` | PO waiting for its terms pages - no purchaser on the RFQ | Accounts uploads a Tally PO and its RFQ has no purchaser on record, so nobody was asked to add the … | `` | assignment | bell, teams |
| `direct:p2p_request_approved` | Requisition approved | an approver approves the requisition | `` | info | bell |
| `direct:p2p_request_buyer_assigned` | Assigned as purchaser | a requisition is assigned to the purchaser | `` | assignment | bell, teams |
| `direct:p2p_request_cancelled` | Requisition cancelled | someone other than the requester cancels the requisition | `` | info | bell |
| `direct:p2p_request_closed` | Requisition closed | the requisition is closed or short-closed (the balance will not be supplied) | `` | info | bell |
| `direct:p2p_request_item_issued_from_stock` | Item issued from store stock | an item on the requisition is issued from existing store stock instead of being purchased | `` | info | bell |
| `direct:p2p_request_notify` | Requisition raised (you were notified) | a requisition that names you under Notify is submitted | `` | info | bell |
| `direct:p2p_request_rejected` | Requisition rejected | an approver rejects the requisition (the reason is in the message) | `` | info | bell |
| `direct:p2p_rfq_awards_cleared` | Your awards were taken back | someone else takes the awards of your RFQ back to the quotes | `` | info | bell |
| `direct:p2p_rfq_reopen_decided` | RFQ reopen decided | a request to take a vendor back from Accounts is approved or rejected | `` | info | bell |
| `direct:p2p_stock_routing` | Requisition approved, stock check result | an approved requisition has been checked against store stock and routed to purchase or to store iss… | `` | assignment | bell, teams |
| `direct:po_overdue` | Purchase order delivery overdue | a purchase order has passed its expected delivery date without being received | `` | reminder | bell, teams |
| `direct:rfq_notify` | RFQ sent (you are in CC) | an RFQ that names you under CC is sent to the vendors | `` | info | bell, teams |
| `direct:rfq_quotes_due` | Quote-by date passed | the quote-by date of an RFQ has passed and quotes may still be outstanding | `` | reminder | bell, teams |
| `direct:rfq_raised_for_buyer` | RFQ raised for you | a department head starts an RFQ on behalf of the purchaser | `` | assignment | bell, teams |
| `po_amendment_submitted` | PO amendment waiting for approval | an amendment of a released purchase order is sent for approval | `p2p:purchase_orders:approve` | approval | bell, teams |
| `po_decided` | Purchase order approved / rejected / returned | a purchase order gets its final approval (released to the vendor), is rejected or is returned for c… | `p2p:purchase_orders:view` | info | bell |
| `po_delivery_overdue` | PO delivery overdue | a released PO passes its expected delivery date with goods still to come (daily job; sent once per … | `p2p:purchase_orders:view` | reminder | bell, teams |
| `po_submitted` | Purchase order waiting for approval | a purchase order is sent for approval | `p2p:purchase_orders:approve` | approval | bell, teams |
| `pr_decided` | Purchase requisition approved / rejected / returned | a purchase requisition gets its final approval, is rejected, or is returned for changes | `p2p:purchase_requisitions:view` | info | bell |
| `pr_submitted` | Purchase requisition waiting for approval | a purchase requisition is submitted (or resubmitted) and goes to its approvers | `p2p:purchase_requisitions:approve` | approval | bell, teams |
| `pr_to_procurement` | Requisition lines sent to procurement | requisition lines need buying (approved and not in stock, or sent to procurement by the purchaser) | `p2p:purchase_requisitions:edit` | assignment | bell |
| `pre_po_receipt_recorded` | Material received before its PO — PO to be made | Store records goods that arrived before their purchase order (Store › Inward › Before PO); Procurem… | `p2p:purchase_orders:create` | assignment | bell |
| `rfq_created` | RFQ created | an RFQ is created for a requisition | `p2p:rfq:view` | info | bell |
| `rfq_evaluation_waiting` | RFQ quotations waiting for evaluation | an RFQ moves to technical or commercial evaluation of its vendor quotations | `p2p:rfq:edit` | approval | bell, teams |
| `service_entry_waiting` | Service entry waiting for acceptance | a service entry is recorded against a PO's service lines and waits to be accepted | `p2p:purchase_orders.service_entries:approve` | approval | bell, teams |
| `vendor_added` | Vendor added | a new vendor is added to the vendor master | `p2p:vendors:view` | info | bell |
| `vendor_quote_received` | Vendor quotation recorded | a vendor's quotation is recorded on an RFQ | `p2p:rfq.vendor_quotes:view` | info | bell |

## production

| Event | Label | Trigger | Needs access | Kind | Default channels |
|---|---|---|---|---|---|
| `bom_activated` | BOM activated | a BOM version becomes the product's active (or scheduled) version | `production:bom:view` | info | bell |
| `bom_activation_submitted` | BOM sent for activation | a draft BOM is submitted for activation and waits for a BOM approver | `production:bom.lifecycle:approve` | approval | bell, teams |
| `direct:production_inspection_requested` | Final vehicle inspection requested | Production requests the final inspection of a finished vehicle | `` | info | bell |
| `direct:production_inspection_result` | Quality gate result on a work order | an inspection on a work order operation passes or fails (production and in-process quality both sen… | `` | info | bell |
| `direct:production_rework_done` | Rework ready for verification | rework is finished and someone else has to verify it | `` | assignment | bell, teams |
| `direct:production_rework_raised` | Rework raised on a vehicle build | a rework order is raised on a vehicle build | `` | assignment | bell, teams |
| `direct:production_rework_rejected` | Rework sent back | a verifier sends rework back because it failed verification | `` | assignment | bell, teams |
| `direct:production_rrv_completed` | Vehicle build complete | all stages of a vehicle build are complete and it is ready for handover | `` | info | bell |
| `direct:production_rrv_handed_over` | Vehicle handed over | a finished vehicle is handed over to the customer and becomes a machine in service | `` | info | bell |
| `direct:production_rrv_inspection_passed` | Final inspection passed | the final vehicle inspection passes and the Final Quality Inspection stage can be completed | `` | info | bell |
| `direct:production_wo_change_flag` | Engineering change on an open work order | an engineering change affects a work order that is still open | `` | info | bell |
| `direct:work_order_completed` | Work order completed | a work order is completed | `` | info | bell |
| `direct:work_order_released` | Work order released | a work order is released to the shop floor with you as its supervisor | `` | assignment | bell, teams |
| `rework_raised` | Rework raised on an RRV build | a rework order is raised on an RRV build (failed test / inspection, or manually) | `production:rrv_builds.rework:edit` | assignment | bell |
| `rrv_ready_for_handover` | RRV ready for handover | an RRV build completes (registered in the machine registry) and can be handed over | `production:rrv_builds.handover:edit` | info | bell |
| `rrv_test_failed` | RRV test failed | a test recorded on an RRV build fails | `production:rrv_builds.tests:view` | info | bell |
| `wo_completed` | Work order completed | a work order is completed (finished goods received, operations done) | `production:work_orders:view` | info | bell |
| `wo_material_short` | Material short for a released work order | a work order is released but Store couldn't reserve all of its material | `production:work_orders.materials:create` | info | bell |
| `wo_release_submitted` | Work order sent for release | a draft work order is submitted for release to the shop floor | `production:work_orders.release:approve` | approval | bell, teams |
| `wo_released` | Work order released | a work order is released to the shop floor (its material is reserved) | `production:work_orders:view` | info | bell |

## projects

| Event | Label | Trigger | Needs access | Kind | Default channels |
|---|---|---|---|---|---|
| `direct:pm_chat_files` | Files sent in WBS chat | a department sends files in the chat of a WBS element | `` | info | bell |
| `direct:pm_dept_task` | Milestone or sub-task activity | a milestone is given to you, handed over, removed, reopened or cancelled, or a sub-task of it is do… | `` | assignment | bell, teams |
| `direct:pm_evidence` | WBS evidence attached | a WBS lead attaches evidence files to a WBS element | `` | info | bell |
| `direct:pm_goal_due_soon` | Milestone or sub-task due tomorrow | a project milestone or sub-task is due tomorrow | `` | reminder | bell, teams |
| `direct:pm_goal_due_today` | Milestone or sub-task due today | a project milestone or sub-task is due today | `` | reminder | bell, teams |
| `direct:pm_goal_overdue` | Milestone or sub-task overdue | a project milestone or sub-task is past its due date and not done | `` | reminder | bell, teams |
| `direct:pm_mention` | You were mentioned | someone tags you in a task comment or a WBS chat message | `` | info | bell |
| `direct:pm_milestone_achieved` | WBS accepted | the project manager accepts a WBS element as achieved | `` | info | bell |
| `direct:pm_milestone_assigned` | You are on a project WBS | a WBS element of a project is given to you, or you are added to it | `` | assignment | bell, teams |
| `direct:pm_milestone_at_risk` | Milestone at risk | a project milestone has blocked or overdue tasks | `` | reminder | bell, teams |
| `direct:pm_milestone_awaiting_acceptance` | Milestone awaiting your acceptance | a department has submitted a milestone and it is still waiting for acceptance | `` | reminder | bell, teams |
| `direct:pm_milestone_cancelled` | WBS cancelled | a WBS element of a project is cancelled | `` | info | bell |
| `direct:pm_milestone_date_changed` | WBS date changed | the due date of a WBS element is moved | `` | info | bell |
| `direct:pm_milestone_overdue` | Milestone overdue | a project milestone is past its due date | `` | reminder | bell, teams |
| `direct:pm_milestone_overdue_escalated` | Milestone overdue, escalated | a project milestone is more than 7 days overdue | `` | reminder | bell, teams |
| `direct:pm_milestone_rejected` | WBS sent back | a WBS element you submitted is rejected and sent back with a reason | `` | assignment | bell, teams |
| `direct:pm_milestone_unlocked` | Your WBS can start now | the step a WBS element was waiting for is done, so its work can start | `` | assignment | bell, teams |
| `direct:pm_project_cancel` | Project cancelled | a project that is in progress is cancelled | `` | info | bell |
| `direct:pm_project_hold` | Project put on hold | a project that is in progress is put on hold | `` | info | bell |
| `direct:pm_project_manager` | You are project manager | someone makes you the project manager of a project | `` | assignment | bell, teams |
| `direct:pm_project_resume` | Project resumed | a project that was on hold is resumed | `` | info | bell |
| `direct:pm_project_task_done` | Milestone done | the owner marks a milestone of a project as done | `` | info | bell |
| `direct:pm_project_technically_complete` | Project technically complete | every WBS of a project is accepted and it only needs its closure checklist and final report | `` | info | bell |
| `direct:pm_subtask` | Sub-task given to you | someone gives you a sub-task or task on a milestone, or adds you as a collaborator | `` | assignment | bell, teams |
| `direct:pm_task_assigned` | Task assigned | someone gives you a task on a WBS element, or hands an existing task to you | `` | assignment | bell, teams |
| `direct:pm_task_blocked` | Task blocked | someone in the team reports a task as blocked | `` | info | bell |
| `direct:pm_task_cancelled` | Task cancelled | a task given to you is cancelled or removed, alone or together with its WBS element | `` | info | bell |
| `direct:pm_task_comment` | Task comment | someone comments on a task | `` | info | bell |
| `direct:pm_task_done` | Task done | someone in the team completes a task | `` | info | bell |
| `direct:pm_task_due_soon` | Task due tomorrow | a project task is due tomorrow | `` | reminder | bell, teams |
| `direct:pm_task_overdue` | Task overdue | a project task is past its due date | `` | reminder | bell, teams |
| `direct:pm_task_overdue_escalated` | Team task overdue | a project task has been overdue for 2 or more days | `` | reminder | bell, teams |
| `direct:pm_task_reassigned` | Task reassigned | a task you held is reassigned to someone else | `` | info | bell |
| `direct:pm_task_remark` | Remark or file on a task | someone adds a remark or attaches a file on a milestone or sub-task | `` | info | bell |
| `direct:pm_task_reopened` | Task sent back | a finished task is sent back to you with a reason | `` | assignment | bell, teams |
| `direct:pm_task_self_added` | Team member added a task | a team member adds a task for themselves on a WBS element | `` | info | bell |
| `direct:sales_order_project_needed` | Confirmed order waiting for its project | a confirmed New Project order is waiting for its project to be created | `` | info | bell |
| `machine_registered` | New machine registered | a machine is registered in the installed base (the notice says when it is waiting for approval) | `projects:all_projects:view` | info | bell |
| `milestone_achieved` | Milestone achieved | a project milestone is marked achieved | `projects:overview.milestone_status:view` | info | bell |
| `milestone_assigned` | Milestone given to someone | a project milestone is given to a responsible person (new, or handed to someone else) | `projects:overview.milestones:view` | assignment | bell |
| `milestone_cancelled` | Milestone cancelled | an open milestone is cancelled (with the reason) | `projects:overview.milestone_status:view` | info | bell |
| `milestone_overdue` | Milestone overdue | a project milestone passed its expected date and is not achieved (repeats every few days) | `projects:overview.milestones:view` | reminder | bell, teams |
| `milestone_reopened` | Milestone reopened | an achieved milestone is reopened (with the reason) | `projects:overview.milestone_status:view` | info | bell |
| `project_cancelled` | Project cancelled | a project is cancelled (its open milestones and tasks stop) | `projects:all_projects:view` | info | bell, teams |
| `project_closed` | Project closed | a project is closed from its closure panel | `projects:all_projects:view` | info | bell |
| `project_on_hold` | Project put on hold | a running project is put on hold (its open work is frozen) | `projects:all_projects:view` | info | bell, teams |
| `project_resumed` | Project resumed | a project on hold is resumed | `projects:all_projects:view` | info | bell |

## quality

| Event | Label | Trigger | Needs access | Kind | Default channels |
|---|---|---|---|---|---|
| `capa_action_assigned` | CAPA action assigned | a corrective / preventive action is added to a CAPA with an owner and due date | `quality:capa.actions:view` | assignment | bell |
| `capa_action_overdue` | CAPA action overdue | a CAPA action passed its due date (daily Quality reminders) | `quality:capa.actions:view` | reminder | bell |
| `complaint_received` | Customer complaint received | a customer complaint is logged in Quality | `quality:complaints:view` | info | bell, teams |
| `direct:quality_capa_action_assigned` | CAPA action assigned | an action with a due date is added to a CAPA and given to someone | `` | assignment | bell, teams |
| `direct:quality_capa_action_overdue` | Corrective action overdue | a corrective or preventive action is past its due date | `` | reminder | bell, teams |
| `direct:quality_capa_actions_done` | CAPA actions completed | every action on a CAPA is done and the effectiveness check is scheduled | `` | info | bell |
| `direct:quality_capa_assigned` | CAPA assigned to you | someone is made the owner of a CAPA | `` | assignment | bell, teams |
| `direct:quality_capa_closed` | CAPA closed | a CAPA is verified effective and closed | `` | info | bell |
| `direct:quality_capa_effectiveness_due` | Effectiveness check due | the effectiveness check of a corrective action is due | `` | reminder | bell, teams |
| `direct:quality_capa_raised` | CAPA raised | a corrective or preventive action (CAPA) is raised, manually or from an NCR, complaint or vendor ra… | `` | info | bell |
| `direct:quality_capa_reopened` | CAPA not effective, reopened | the effectiveness check finds a CAPA not effective and it is reopened | `` | info | bell |
| `direct:quality_capa_team` | Added to a CAPA team | someone is added to the 8D team of a CAPA | `` | assignment | bell, teams |
| `direct:quality_complaint_received` | Customer complaint received | a customer complaint is logged | `` | info | bell |
| `direct:quality_fai_decided` | First article decided | a first article inspection is approved or rejected | `` | info | bell |
| `direct:quality_gauge_calibration_due` | Gauge calibration due | a gauge is due, or overdue, for calibration | `` | reminder | bell, teams |
| `direct:quality_inspection_call` | Inspection call raised or scheduled | a third-party or customer inspection call is raised or given a date | `` | info | bell |
| `direct:quality_inspection_call_due` | Inspection call coming up | a third-party or customer inspection call is today or within the reminder days | `` | reminder | bell, teams |
| `direct:quality_lot_assigned` | Inspection lot waiting for you | an inspection lot is created or assigned and waits for results | `` | assignment | bell, teams |
| `direct:quality_lot_waiting` | Inspection lot waiting | an inspection lot has been waiting for inspection too long | `` | reminder | bell, teams |
| `direct:quality_ncr_critical` | Critical NCR raised | a critical non-conformance (NCR) is raised and needs attention now | `` | assignment | bell, teams |
| `direct:quality_ncr_disposition_approved` | NCR disposition approved | every required approver has signed off the disposition of an NCR | `` | info | bell |
| `direct:quality_ncr_disposition_rejected` | NCR disposition rejected | an approver rejects the proposed disposition of an NCR, so a new one must be proposed | `` | info | bell |
| `direct:quality_ncr_raised` | NCR raised | a non-critical non-conformance (NCR) is raised | `` | info | bell |
| `direct:quality_plan_needed` | Inspection plan needed | a lot cannot be inspected because no approved inspection plan exists for its item and inspection ty… | `` | assignment | bell, teams |
| `direct:quality_vendor_audit_assigned` | Vendor audit assigned | a vendor audit is planned and given to an auditor | `` | assignment | bell, teams |
| `direct:quality_vendor_rating_low` | Vendor rating below limit | a vendor's rating falls below the watch or blocked limit | `` | info | bell |
| `direct:quality_vendor_status` | Vendor approval decision | a vendor's approved-vendor status change (approve, block or unblock) is approved or rejected | `` | info | bell |
| `fai_decision_waiting` | First article waiting for a decision | a first-article lot gets its usage decision, so the first article can be approved or rejected | `quality:first_article.decision:approve` | approval | bell |
| `gauge_calibration_due` | Gauge calibration due | a gauge's calibration is due within the Quality setting's days, or overdue (daily gauge reminders) | `quality:masters.calibration:create` | reminder | bell |
| `lot_waiting_decision` | Inspection lot waiting for the usage decision | an inspector submits a lot's results and it waits for the usage decision | `quality:inspection_lots.usage_decision:approve` | approval | bell, teams |
| `lot_waiting_results` | Inspection lot waiting for results | a new inspection lot (GRN, job work, production gate / output, manual) is waiting to be inspected | `quality:inspection_lots.results:edit` | assignment | bell |
| `ncr_closed` | NCR closed | a Quality head closes an NCR with its cost of non-quality | `quality:ncr:view` | info | bell |
| `ncr_disposition_waiting` | NCR disposition waiting for approval | a disposition is proposed on an NCR and waits for its approvals | `quality:ncr.disposition:approve` | approval | bell, teams |
| `ncr_raised` | NCR raised | a non-conformance report is raised (from an inspection lot or manually) | `quality:ncr:view` | info | bell |

## rnd

| Event | Label | Trigger | Needs access | Kind | Default channels |
|---|---|---|---|---|---|
| `direct:crm_file_shared_with_rnd` | BD shared a file with R&D | someone in BD shares an inquiry or tender file with R&D with one click (any time after the requirem… | `` | info | bell |
| `direct:rnd_project_task_approval_approved` | Task approval granted on a project | your approval request on an R&D project task is approved | `` | info | bell |
| `direct:rnd_project_task_approval_rejected` | Task approval rejected on a project | your approval request on an R&D project task is rejected | `` | info | bell |
| `direct:rnd_project_task_approval_requested` | Task approval requested on a project | the assignee asks for approval on a task of an R&D project | `` | approval | bell, teams |
| `direct:rnd_project_task_assigned` | Task assigned on a project | someone gives you a task or sub-task on an R&D project | `` | assignment | bell, teams |
| `direct:rnd_project_task_cancelled` | Task cancelled on a project | a task of an R&D project that was given to you is cancelled | `` | info | bell |
| `direct:rnd_project_task_completed` | Task completed on a project | the assignee completes a task on an R&D project | `` | info | bell |
| `direct:rnd_project_task_edited` | Task changed on a project | a task on an R&D project is edited, re-assigned or its due date changes | `` | info | bell |
| `direct:rnd_project_task_extended` | Task re-dated on a project | the assignee moves a task's completion date on an R&D project | `` | info | bell |
| `direct:rnd_project_task_reopened` | Task reopened on a project | a closed task of an R&D project is reopened and sent back to you | `` | assignment | bell, teams |
| `direct:rnd_project_task_update` | Task progress update on a project | the assignee posts a progress update on a task of an R&D project | `` | info | bell |
| `direct:rnd_query_answered` | BD replied to R&D's question | BD answers a question R&D asked about a requirement, with R&D's new due date | `` | assignment | bell, teams |
| `direct:rnd_request_assigned` | New requirement for R&D | BD sends a customer requirement (or a new revision of it) to R&D to accept | `` | assignment | bell, teams |
| `direct:rnd_request_withdrawn` | Requirement taken back by BD | BD takes a requirement back from R&D, so nothing is needed from R&D unless it is sent again | `` | info | bell |
| `direct:rnd_requirement_corrected` | BD corrected a requirement before you accepted it | BD fixes a mistake in the Customer Requirement of a revision that is still waiting for review | `` | assignment | bell, teams |
| `direct:rnd_review_reminder` | Requirement waiting for review | a requirement sent by BD has waited for acceptance beyond the reminder days | `` | reminder | bell, teams |
| `direct:rnd_task_approval_approved` | Task approval granted on a requirement | your approval request on a requirement task is approved | `` | info | bell |
| `direct:rnd_task_approval_rejected` | Task approval rejected on a requirement | your approval request on a requirement task is rejected | `` | info | bell |
| `direct:rnd_task_approval_requested` | Task approval requested on a requirement | the assignee asks for approval on a requirement task | `` | approval | bell, teams |
| `direct:rnd_task_assigned` | Task assigned on a requirement | someone gives you a task or sub-task on a customer requirement | `` | assignment | bell, teams |
| `direct:rnd_task_assigned_head` | Your team member got a requirement task | someone in your department is given a task or sub-task on a customer requirement | `` | info | bell |
| `direct:rnd_task_assigned_manager` | Someone who reports to you got a task | anyone gives a task or sub-task (requirement or project) to a person who reports to you | `` | info | bell |
| `direct:rnd_task_cancelled` | Task cancelled on a requirement | a requirement task that was given to you is cancelled | `` | info | bell |
| `direct:rnd_task_completed` | Task completed on a requirement | the assignee completes a requirement task | `` | info | bell |
| `direct:rnd_task_due_soon` | R&D task due tomorrow | an open R&D task (requirement or project) is due tomorrow | `` | reminder | bell, teams |
| `direct:rnd_task_due_today` | R&D task due today | an open R&D task (requirement or project) is due today | `` | reminder | bell, teams |
| `direct:rnd_task_edited` | Task changed on a requirement | a requirement task is edited or taken away from you | `` | info | bell |
| `direct:rnd_task_extended` | Task re-dated on a requirement | the assignee moves a requirement task's completion date | `` | info | bell |
| `direct:rnd_task_overdue` | R&D task overdue | an open R&D task is past its due date — every day until it is submitted or re-dated | `` | reminder | bell, teams |
| `direct:rnd_task_overdue_escalated` | Team R&D task overdue | an open R&D task has been overdue for 2 or more days — every 3 days | `` | reminder | bell, teams |
| `direct:rnd_task_reopened` | Task reopened on a requirement | a closed requirement task is reopened and sent back to you | `` | assignment | bell, teams |
| `direct:rnd_task_update` | Task progress update on a requirement | the assignee posts a progress update on a requirement task | `` | info | bell |
| `direct:rnd_technical_offer_released` | Technical Offer released | R&D releases a Technical Offer to the BD team | `` | info | bell |
| `direct:rnd_technical_offer_returned` | Your Technical Offer was returned | the R&D head returns an uploaded Technical Offer for correction | `` | info | bell |
| `direct:rnd_technical_offer_submitted` | Technical Offer needs release | a Technical Offer is uploaded and waits for you to release it to BD or return it | `` | approval | bell, teams |
| `project_task_assigned` | Someone got a project task (supervisor view) | a project lead gives a task (or an assignee a sub-task) on a Prototype / Research project | `rnd:projects.tasks:view` | assignment | bell |
| `review_pending` | Requirement waiting for R&D review | a requirement sent by BD is still not accepted or returned after 2 working days (repeats every 3 da… | `rnd:requirements:view` | reminder | bell, teams |
| `task_approval_requested` | Requirement task — approval requested | the assignee of a requirement task asks for an approval (drawing, material, deviation …) | `rnd:requirements.tasks:approve` | approval | bell, teams |
| `task_assigned` | Someone got a requirement task (supervisor view) | someone gives a task or sub-task on a requirement | `rnd:requirements.tasks:view` | assignment | bell |
| `task_completed` | Requirement task completed | the assignee completes a requirement task | `rnd:requirements.tasks:view` | info | bell |
| `technical_offer_released` | Technical Offer sent to the BD team | the R&D head releases an uploaded Technical Offer to the BD team | `rnd:requirements.technical_offers:view` | info | bell |
| `tor_received` | New requirement received | BD sends a requirement to R&D, or re-sends it (a new revision) | `rnd:requirements:view` | assignment | bell |

## store

| Event | Label | Trigger | Needs access | Kind | Default channels |
|---|---|---|---|---|---|
| `adjustment_decided` | Stock adjustment approved / rejected | a stock adjustment is approved (stock posted), rejected or returned | `store:adjustments:view` | info | bell |
| `adjustment_submitted` | Stock adjustment waiting for approval | a stock adjustment is raised and goes to its approver | `store:adjustments:approve` | approval | bell, teams |
| `count_submitted` | Physical count differences waiting for approval | a physical / cycle count is submitted and its differences go for approval as one adjustment | `store:adjustments:approve` | approval | bell, teams |
| `direct:material_return_approved` | Material return approved | an approver approves the material return and it is posted to stock | `` | info | bell |
| `direct:material_return_rejected` | Material return rejected | an approver rejects the material return (the reason is in the message) | `` | info | bell |
| `direct:stock_adjustment_approved` | Stock adjustment approved | an approver approves the stock adjustment and it is posted to stock | `` | info | bell |
| `direct:stock_adjustment_rejected` | Stock adjustment rejected | an approver rejects the stock adjustment (the reason is in the message) | `` | info | bell |
| `direct:stock_transfer_approved` | Stock transfer approved | an approver approves the stock transfer and it can be dispatched | `` | info | bell |
| `direct:stock_transfer_dispatched` | Stock transfer dispatched to your store | a stock transfer is dispatched to the store and its receipt must be confirmed | `` | assignment | bell, teams |
| `direct:stock_transfer_received` | Stock transfer received | the receiving store confirms receipt of the stock transfer | `` | info | bell |
| `direct:store_jobwork_return_due` | Job work material due back | material sent out on a job-work challan is approaching or past its allowed return period | `` | reminder | bell, teams |
| `grn_awaiting_inspection` | Goods received — waiting for a quality check | a GRN is saved with asset lines waiting for the accept / reject decision | `store:grn.inspection:approve` | approval | bell, teams |
| `grn_inspected` | GRN quality check done (accepted / rejected) | the quality check of a GRN is completed — accepted goes to Free stock, rejected to Blocked | `store:grn:view` | info | bell |
| `jobwork_due_back` | Job-work material due back (GST Rule 45) | daily job: a job-work challan still holding material reaches a reminder step (300/330/360 days inpu… | `store:issues.job_work:view` | reminder | bell, teams |
| `return_decided` | Material return approved / rejected | a material return is approved (posted to stock), rejected or returned | `store:returns:view` | info | bell |
| `return_submitted` | Material return waiting for approval | a material return needs an approval before it posts to stock | `store:returns:approve` | approval | bell, teams |
| `stock_below_reorder` | Stock fell to / below the reorder level | a stock movement takes an item's available stock at a store from above to at / below its reorder le… | `store:stock:view` | info | bell |
| `stock_blocked` | Material put into Blocked (quarantine) stock | rejected / damaged material is posted to Blocked stock and waits to be scrapped, returned or releas… | `store:adjustments.quarantine_clear:create` | info | bell |
| `transfer_dispatched` | Stock transfer dispatched to your store | an approved transfer is dispatched — the receiving store must confirm receipt | `store:transfers.receive:edit` | assignment | bell, teams |
| `transfer_received` | Stock transfer received | a dispatched transfer is received at the destination store | `store:transfers:view` | info | bell |
| `transfer_submitted` | Stock transfer waiting for approval | a store-to-store transfer is raised and goes to the sending store's approver | `store:transfers:approve` | approval | bell, teams |

## Direct notifications (one recipient, registered by type)

| Type | Module | Label | Recipient |
|---|---|---|---|
| `access_changed` | organization | Your access changed | The person whose access changed |
| `access_expired` | organization | Access expired | The user whose access ended and every admin |
| `access_review` | organization | Access review: confirm your team's access | The reporting manager doing the review |
| `access_review_reminder` | organization | Access review reminder | The reviewer with undecided lines |
| `accounts_bg_expiring` | accounts | Bank guarantee expiring | Everyone who can edit guarantees, and the person who created the guarantee |
| `accounts_dispute_assigned` | accounts | Dispute assigned to you | The owner of the dispute |
| `activity_followup_due_today` | crm | Follow-up due today | The follow-up owner (the person it is assigned to, else its creator) |
| `activity_followup_due_tomorrow` | crm | Follow-up due tomorrow | The follow-up owner (the person it is assigned to, else its creator) |
| `activity_followup_overdue` | crm | Follow-up overdue | The follow-up owner (the person it is assigned to, else its creator) |
| `approval` | organization | Approval needed, handed over or escalated | The approver (and their delegates) |
| `approval_decided` | organization | Your request was approved or rejected | The requester |
| `approval_returned` | organization | Your request was returned for changes | The requester |
| `collections_follow_up` | accounts | Collection follow-up today | The collector who logged the note |
| `collections_promise_broken` | accounts | Promise to pay broken | The collector who logged the promise |
| `credit_release_decision` | accounts | Your credit release was decided | The person who asked for the credit release |
| `crm_file_shared_with_rnd` | rnd | BD shared a file with R&D | The R&D head(s) |
| `crm_library_share` | crm | Knowledge Hub file shared with you | The colleague the file is shared with |
| `crm_tender_deadline` | crm | Tender closing soon | The tender's creator and its BD owner |
| `design_approval_requested` | design | Design approval needed | The approver of the document or BOM revision |
| `design_bom_released` | design | BOM released | Everyone with Store, Purchase or Production access |
| `design_customer_approved` | design | Customer approved a drawing | The approver, the document owner and Design head(s) |
| `design_customer_comment` | design | Customer comment to address | The person the comment is assigned to |
| `design_customer_overdue` | design | Customer response overdue | The Design heads and the project manager of the submission |
| `design_customer_rejected` | design | Customer rejected a drawing | The author and the document owner |
| `design_ecn_ack_pending` | design | Change notice acknowledgement pending | The people named to acknowledge change notices for the department |
| `design_ecn_approved` | design | Engineering change notice approved | The person who raised the ECN and the owners of the affected documents and BOMs |
| `design_ecn_cancelled` | design | Engineering change notice cancelled | The approver of the ECN |
| `design_ecn_closed` | design | Engineering change notice closed | The person who raised the ECN |
| `design_ecn_implemented` | design | Engineering change released | The person who raised the ECN, the people named in each department, the project… |
| `design_ecn_rejected` | design | Engineering change notice rejected | The person who raised the ECN |
| `design_ecr_decided` | design | Engineering change request decided | The person who raised the ECR |
| `design_ecr_raised` | design | Engineering change request raised | Design head(s) |
| `design_ecr_ready` | design | Change board has voted | Design head(s) |
| `design_ecr_vote` | design | Change board vote needed | Each member of the change board |
| `design_new_item_request` | design | New item code needed for a BOM | Everyone with Store access |
| `design_request_assigned` | design | Design request assigned | The lead designer |
| `design_request_new` | design | New design request | Design head(s) |
| `design_request_overdue` | design | Design request overdue | The lead designer of the request and the Design heads |
| `design_request_status` | design | Design request status changed | The person who raised the request |
| `design_request_waiting` | design | Design waiting for input | The person who raised the request (when Design needs input), or the lead design… |
| `design_requirement_revised` | design | Design requirement revised | The lead designer and Design head(s) |
| `design_review_overdue` | design | Design review waiting on you | The reviewer or approver a document or BOM revision is waiting on |
| `design_revision_approved` | design | Revision ready for customer approval | The author, the document owner and Design head(s) |
| `design_revision_recalled` | design | Revision recalled | The checker or approver the revision was waiting on |
| `design_revision_released` | design | Revision released | The author, the checker and the document owner |
| `design_revision_returned` | design | Revision returned to draft | The author (and the checker when the approver returns it) |
| `electrical_drawing_approved` | electrical | Electrical drawing approved | The person who prepared the drawing revision |
| `electrical_drawing_rejected` | electrical | Electrical drawing rejected | The person who prepared the drawing revision |
| `electrical_drawing_submitted` | electrical | Electrical drawing awaiting approval | The lead engineer of the job (when not already asked as an approver) |
| `electrical_inspection_requested` | electrical | Electrical QC inspection requested | Everyone with Quality access |
| `electrical_issue_assigned` | electrical | Electrical issue assigned | The person the issue is assigned to |
| `electrical_issue_resolved` | electrical | Electrical issue resolved | The person who reported the issue |
| `electrical_job_assigned` | electrical | Electrical job assigned | The lead engineer of the job |
| `electrical_job_handed_over` | electrical | Electrical job handed over | The lead engineer of the job |
| `electrical_stage_assigned` | electrical | Electrical stage assigned | The person who owns the stage |
| `erp_contract_billing_failed` | erp | Contract invoice could not be drafted | The creator of the service contract |
| `erp_contract_expiring` | erp | Service contract ending | The contract's creator and everyone who can edit service contracts |
| `erp_import_result` | erp | Machine or service request import finished | The person who ran the import |
| `erp_sla_resolution_breach` | erp | Resolution time breached | The engineer assigned to the service request, its creator and the Service heads |
| `erp_sla_resolution_warning` | erp | Resolution time about to breach | The engineer assigned to the service request and its creator |
| `erp_sla_response_breach` | erp | Response time breached | The engineer assigned to the service request, its creator and the Service heads |
| `erp_sla_response_warning` | erp | Response time about to breach | The engineer assigned to the service request and its creator |
| `feedback` | organization | New feedback received | Every admin |
| `hr_approval_pending_reminder` | hr | HR request pending for days | The approver of the request, or the HR deciders when it has no usable approver |
| `hr_approval_rerouted` | hr | Pending requests moved to you | The new reporting manager (or the HR queue) |
| `hr_asset_issued` | hr | Asset issued to you | The employee the asset is issued to |
| `hr_asset_returned` | hr | Asset return recorded | The employee who held the asset |
| `hr_attendance` | hr | Attendance correction decision | The employee who asked for the correction |
| `hr_checklist_assigned` | hr | Lifecycle checklist tasks assigned | The owner of each checklist task |
| `hr_document_expiring` | hr | Employee document expiring | HR staff, and the document's owner if they can open HR (not for HR-only documen… |
| `hr_exit_handover` | hr | Handover from a leaver | The handover person named for the exit |
| `hr_expense_approved` | hr | Expense claim approved | The employee who raised the claim |
| `hr_expense_cancelled` | hr | Expense claim withdrawn | The claim's approver |
| `hr_expense_paid` | hr | Expense claim paid | The employee who raised the claim |
| `hr_expense_rejected` | hr | Expense claim rejected or returned | The employee who raised the claim |
| `hr_leave` | hr | Leave update | The employee (leave approved, rejected, cancelled by HR, balance adjusted or ap… |
| `hr_leave_entered` | hr | Leave entered for an employee with no login | The person's supervisor (reporting manager's account, else the account of the r… |
| `hr_lifecycle_apply_failed` | hr | Scheduled HR change not applied | Everyone with HR access |
| `hr_lifecycle_completed` | hr | Lifecycle event completed | Everyone with HR access |
| `hr_manager_changed` | hr | Your reporting manager has changed | The employee whose reporting manager changed |
| `hr_overtime_entered` | hr | Overtime entered for your team member | The supervisor of an employee who has no portal login |
| `hr_probation_ending` | hr | Probation ending | The employee, their manager and HR staff |
| `hr_safety` | hr | Safety incident and follow-up | Everyone who edits safety records, the branch head and the directors (serious i… |
| `hr_travel_approved` | hr | Travel request approved | The employee who raised the request |
| `hr_travel_cancelled` | hr | Travel request cancelled | The approver (or the person who approved it) |
| `hr_travel_rejected` | hr | Travel request rejected or returned | The employee who raised the request |
| `hr_visitor_cancelled` | hr | Visitor cancelled | The host being visited |
| `hr_visitor_checked_in` | hr | Your visitor has arrived | The host being visited |
| `hr_visitor_registered` | hr | Visitor registered for you | The host being visited |
| `hyd_circuit_approved` | hydraulic | Hydraulic circuit approved | The person who submitted the circuit |
| `hyd_circuit_returned` | hydraulic | Hydraulic circuit returned for changes | The person who submitted the circuit |
| `hyd_circuit_review` | hydraulic | Hydraulic circuit needs review | The circuit approvers (when the approval workflow has not already asked them) |
| `job_failed` | organization | Background job failing | Every admin |
| `maintenance_amc_expiring` | maintenance | AMC or warranty expiring | The maintenance planners (or users) of the asset's branch |
| `maintenance_permit_issued` | maintenance | Work permit issued | The assigned technician |
| `maintenance_pm_overdue` | maintenance | Preventive maintenance overdue | The technician assigned to the job and the plant's maintenance planners |
| `maintenance_reading_limit_breach` | maintenance | Reading outside its limit | The maintenance team of the asset's branch |
| `maintenance_request_acknowledged` | maintenance | Maintenance request acknowledged | The person who raised the request |
| `maintenance_request_raised` | maintenance | Maintenance request raised | The maintenance team of the asset's branch |
| `maintenance_request_rejected` | maintenance | Maintenance request rejected | The person who raised the request |
| `maintenance_spare_below_min` | maintenance | Critical spare below minimum | Maintenance planners of the branch |
| `maintenance_wo_assigned` | maintenance | Work order assigned to you | The assigned technician |
| `maintenance_wo_completed` | maintenance | Work order completed | The person who raised the request (asked to confirm the machine) and the work o… |
| `maintenance_wo_confirmation_rejected` | maintenance | Requester says the machine is not OK | The assigned technician and the work order's creator |
| `maintenance_wo_confirmed` | maintenance | Requester confirmed the machine is OK | The work order's creator and the person who acknowledged the request |
| `maintenance_wo_reopened` | maintenance | Work order reopened | The assigned technician |
| `material_return_approved` | store | Material return approved | The person who returned the material |
| `material_return_rejected` | store | Material return rejected | The person who returned the material |
| `p2p_ev_pre_po_receipt_recorded` | p2p | Material received before PO (purchaser) | The purchaser of the received items |
| `p2p_grn_completed` | p2p | Goods received on your requisition | The requester |
| `p2p_grn_invoice_for_accounts` | p2p | Vendor invoice on a GRN | The Accounts users (Procurement settings) |
| `p2p_grn_recorded` | p2p | Goods receipt recorded | The person who created the PO |
| `p2p_line_buyer_reassigned` | p2p | Line moved to another purchaser | The old purchaser, the new purchaser and the requester |
| `p2p_line_short_closed` | p2p | Requisition line short-closed | The requester and the purchaser of the line |
| `p2p_po_approval_pending` | p2p | Purchase order awaiting final approval | Every Director except the one who acted |
| `p2p_po_approved` | p2p | Purchase order fully approved | The requester |
| `p2p_po_cancelled_after_approval` | p2p | Approved PO cancelled (vendor taken back) | Every active Director |
| `p2p_po_closed` | p2p | PO closed | The RFQ purchaser and the requester |
| `p2p_po_delivery_redated` | p2p | PO delivery date changed | The requester |
| `p2p_po_desk_new` | p2p | RFQ sent to Accounts - make the PO | The Accounts users (Procurement settings) |
| `p2p_po_desk_po_ready` | p2p | PO approved - send it to the store | The Accounts users |
| `p2p_po_desk_reupload` | p2p | PO returned - upload a corrected Tally PO | The Accounts users and the person who uploaded the PO |
| `p2p_po_desk_uploaded` | p2p | PO uploaded - add the terms pages | The PO's purchaser (the RFQ purchaser or whoever sent the vendor to Accounts); … |
| `p2p_po_discarded` | p2p | Draft purchase order discarded | The requester, the RFQ purchaser and the purchasers of the lines on the PO |
| `p2p_po_rejected` | p2p | Purchase order rejected | The PO purchaser and the requester |
| `p2p_po_released_to_store` | p2p | PO sent to store | The RFQ purchaser and the requester |
| `p2p_po_returned` | p2p | Purchase order returned for changes | The PO purchaser and the requester |
| `p2p_po_send_to_vendor` | p2p | PO approved - send it to the vendor | The PO's purchaser |
| `p2p_po_terms_waiting_head` | p2p | PO waiting for its terms pages - no purchaser on the RFQ | The Purchase head |
| `p2p_request_approved` | p2p | Requisition approved | The requester |
| `p2p_request_buyer_assigned` | p2p | Assigned as purchaser | The purchaser assigned to the requisition |
| `p2p_request_cancelled` | p2p | Requisition cancelled | The requester |
| `p2p_request_closed` | p2p | Requisition closed | The requester |
| `p2p_request_item_issued_from_stock` | p2p | Item issued from store stock | The requester |
| `p2p_request_notify` | p2p | Requisition raised (you were notified) | The people the requester picked under Notify |
| `p2p_request_rejected` | p2p | Requisition rejected | The requester |
| `p2p_rfq_awards_cleared` | p2p | Your awards were taken back | The RFQ purchaser |
| `p2p_rfq_reopen_decided` | p2p | RFQ reopen decided | The person who asked, the RFQ purchaser and the Accounts users |
| `p2p_stock_routing` | p2p | Requisition approved, stock check result | The main purchaser and the purchaser of each line |
| `pm_chat_files` | projects | Files sent in WBS chat | The project manager (every Director and Senior manager when no project manager … |
| `pm_dept_task` | projects | Milestone or sub-task activity | The milestone owner(s); for a finished sub-task also the milestone creator |
| `pm_evidence` | projects | WBS evidence attached | The project manager (every Director and Senior manager when no project manager … |
| `pm_goal_due_soon` | projects | Milestone or sub-task due tomorrow | The owner of the milestone or sub-task |
| `pm_goal_due_today` | projects | Milestone or sub-task due today | The owner of the milestone or sub-task and whoever created it |
| `pm_goal_overdue` | projects | Milestone or sub-task overdue | The owner of the milestone or sub-task and whoever created it |
| `pm_mention` | projects | You were mentioned | The people tagged in the comment or WBS chat message |
| `pm_milestone_achieved` | projects | WBS accepted | The WBS lead and the department head(s) |
| `pm_milestone_assigned` | projects | You are on a project WBS | The WBS lead, the department head(s) and the assistants |
| `pm_milestone_at_risk` | projects | Milestone at risk | The project manager and the department heads |
| `pm_milestone_awaiting_acceptance` | projects | Milestone awaiting your acceptance | The project's owners |
| `pm_milestone_cancelled` | projects | WBS cancelled | The WBS lead and the department head(s) |
| `pm_milestone_date_changed` | projects | WBS date changed | The WBS lead and the department head(s) |
| `pm_milestone_overdue` | projects | Milestone overdue | The project manager and the department heads |
| `pm_milestone_overdue_escalated` | projects | Milestone overdue, escalated | Project management (the directors) |
| `pm_milestone_rejected` | projects | WBS sent back | The WBS lead and the department head(s) |
| `pm_milestone_unlocked` | projects | Your WBS can start now | The WBS lead, the department head(s) and the assistants |
| `pm_project_cancel` | projects | Project cancelled | The WBS leads and department heads of open WBS elements, and the people holding… |
| `pm_project_hold` | projects | Project put on hold | The WBS leads and department heads of open WBS elements, and the people holding… |
| `pm_project_manager` | projects | You are project manager | The new project manager |
| `pm_project_resume` | projects | Project resumed | The WBS leads and department heads of open WBS elements, and the people holding… |
| `pm_project_task_done` | projects | Milestone done | The project manager (every Director and Senior manager when none is set) and th… |
| `pm_project_technically_complete` | projects | Project technically complete | The project manager (every Director and Senior manager when no project manager … |
| `pm_subtask` | projects | Sub-task given to you | The sub-task's assignee, and its collaborators |
| `pm_task_assigned` | projects | Task assigned | The assignee |
| `pm_task_blocked` | projects | Task blocked | The WBS lead and the department head(s) |
| `pm_task_cancelled` | projects | Task cancelled | The task's assignee |
| `pm_task_comment` | projects | Task comment | The task's assignee, or the WBS lead and department head(s) when the assignee c… |
| `pm_task_done` | projects | Task done | The WBS lead and the department head(s) |
| `pm_task_due_soon` | projects | Task due tomorrow | The task's assignee |
| `pm_task_overdue` | projects | Task overdue | The task's assignee |
| `pm_task_overdue_escalated` | projects | Team task overdue | The owners of the task's milestone |
| `pm_task_reassigned` | projects | Task reassigned | The previous assignee |
| `pm_task_remark` | projects | Remark or file on a task | The project manager, the person who gave the milestone, its owner(s) and, for a… |
| `pm_task_reopened` | projects | Task sent back | The task's assignee |
| `pm_task_self_added` | projects | Team member added a task | The WBS lead and the department head(s) |
| `po_overdue` | p2p | Purchase order delivery overdue | The PO's purchaser |
| `pr_raised` | erp | Purchase requisition raised for a service request | Everyone with Purchase access |
| `pr_received` | erp | Purchase requisition fully received | Everyone with Purchase access |
| `production_inspection_requested` | production | Final vehicle inspection requested | Everyone with Quality access |
| `production_inspection_result` | production | Quality gate result on a work order | The work order supervisor and creator |
| `production_rework_done` | production | Rework ready for verification | The build manager and the build creator |
| `production_rework_raised` | production | Rework raised on a vehicle build | The build manager, the build creator and the rework assignee |
| `production_rework_rejected` | production | Rework sent back | The build manager, the build creator, the person who did the rework and its ass… |
| `production_rrv_completed` | production | Vehicle build complete | The build manager and the build creator |
| `production_rrv_handed_over` | production | Vehicle handed over | The build manager and creator, and everyone with ERP access |
| `production_rrv_inspection_passed` | production | Final inspection passed | The build manager and the build creator |
| `production_wo_change_flag` | production | Engineering change on an open work order | The work order supervisor and creator |
| `project_approved` | erp | Machine approved | The person who registered the machine |
| `project_rejected` | erp | Machine rejected | The person who registered the machine |
| `quality_capa_action_assigned` | quality | CAPA action assigned | The person who owns the action |
| `quality_capa_action_overdue` | quality | Corrective action overdue | The action's owner and the Quality heads |
| `quality_capa_actions_done` | quality | CAPA actions completed | Quality head(s) and the CAPA owner |
| `quality_capa_assigned` | quality | CAPA assigned to you | The person made the CAPA owner |
| `quality_capa_closed` | quality | CAPA closed | Quality head(s), the CAPA owner and the CAPA team |
| `quality_capa_effectiveness_due` | quality | Effectiveness check due | The CAPA's responsible person and the Quality heads |
| `quality_capa_raised` | quality | CAPA raised | Quality head(s) and the CAPA owner |
| `quality_capa_reopened` | quality | CAPA not effective, reopened | Quality head(s), the CAPA owner and the CAPA team |
| `quality_capa_team` | quality | Added to a CAPA team | Each person added to the CAPA's 8D team |
| `quality_complaint_received` | quality | Customer complaint received | Quality head(s) |
| `quality_fai_decided` | quality | First article decided | Quality engineers |
| `quality_gauge_calibration_due` | quality | Gauge calibration due | The gauge's custodian, or everyone with Quality access when it has none |
| `quality_inspection_call` | quality | Inspection call raised or scheduled | Quality engineers |
| `quality_inspection_call_due` | quality | Inspection call coming up | The Quality engineers, or everyone with Quality access when none are set |
| `quality_lot_assigned` | quality | Inspection lot waiting for you | The assigned inspector; else every inspector who can edit inspection lots; else… |
| `quality_lot_waiting` | quality | Inspection lot waiting | The Quality engineers, or everyone with Quality access when none are set |
| `quality_ncr_critical` | quality | Critical NCR raised | Quality engineers, Quality head(s) and the Directors |
| `quality_ncr_disposition_approved` | quality | NCR disposition approved | The person who proposed the disposition |
| `quality_ncr_disposition_rejected` | quality | NCR disposition rejected | The person who proposed the disposition |
| `quality_ncr_raised` | quality | NCR raised | Quality engineers |
| `quality_plan_needed` | quality | Inspection plan needed | Quality engineers |
| `quality_vendor_audit_assigned` | quality | Vendor audit assigned | The auditor |
| `quality_vendor_rating_low` | quality | Vendor rating below limit | Quality head(s) and Purchase contacts |
| `quality_vendor_status` | quality | Vendor approval decision | Quality head(s), Purchase contacts and the person who asked for the change |
| `rfq_notify` | p2p | RFQ sent (you are in CC) | The people the purchaser put in CC on the RFQ |
| `rfq_quotes_due` | p2p | Quote-by date passed | The RFQ's purchaser (or its creator) |
| `rfq_raised_for_buyer` | p2p | RFQ raised for you | The purchaser of the lines |
| `rnd_file_shared_with_bd` | crm | R&D shared a file with BD | The BD owner of the inquiry or tender and the person who created it |
| `rnd_project_task_approval_approved` | rnd | Task approval granted on a project | The person who asked for the approval |
| `rnd_project_task_approval_rejected` | rnd | Task approval rejected on a project | The person who asked for the approval |
| `rnd_project_task_approval_requested` | rnd | Task approval requested on a project | The task creator and the project leads (the task creator only for a sub-task) |
| `rnd_project_task_assigned` | rnd | Task assigned on a project | The assignee |
| `rnd_project_task_cancelled` | rnd | Task cancelled on a project | The task's assignee |
| `rnd_project_task_completed` | rnd | Task completed on a project | The task creator and the project leads (the task creator only for a sub-task) |
| `rnd_project_task_edited` | rnd | Task changed on a project | The task's assignee, and the previous assignee when it is handed to someone else |
| `rnd_project_task_extended` | rnd | Task re-dated on a project | The task creator and the project leads (the task creator only for a sub-task) |
| `rnd_project_task_reopened` | rnd | Task reopened on a project | The task's assignee |
| `rnd_project_task_update` | rnd | Task progress update on a project | The task creator |
| `rnd_query_answered` | rnd | BD replied to R&D's question | The R&D engineer who asked, the assigned engineer, or the R&D head(s) |
| `rnd_request_assigned` | rnd | New requirement for R&D | The R&D head(s) |
| `rnd_request_closed` | crm | R&D closed your request | The BD person who sent the requirement |
| `rnd_request_details_asked` | crm | R&D needs more details | The BD person who sent the requirement |
| `rnd_request_responded` | crm | R&D responded to your request | The BD person who sent the requirement |
| `rnd_request_withdrawn` | rnd | Requirement taken back by BD | The R&D head(s) |
| `rnd_requirement_accepted` | crm | R&D accepted the requirement | The BD person who sent the requirement and the BD owner of the inquiry or tender |
| `rnd_requirement_corrected` | rnd | BD corrected a requirement before you accepted it | The R&D head(s) |
| `rnd_requirement_returned` | crm | R&D returned the requirement | The BD person who sent the requirement and the BD owner of the inquiry or tender |
| `rnd_review_reminder` | rnd | Requirement waiting for review | The R&D heads |
| `rnd_task_approval_approved` | rnd | Task approval granted on a requirement | The person who asked for the approval |
| `rnd_task_approval_rejected` | rnd | Task approval rejected on a requirement | The person who asked for the approval |
| `rnd_task_approval_requested` | rnd | Task approval requested on a requirement | The task creator and the R&D head(s) (the task creator only for a sub-task) |
| `rnd_task_assigned` | rnd | Task assigned on a requirement | The assignee |
| `rnd_task_assigned_head` | rnd | Your team member got a requirement task | The assignee's department head(s) |
| `rnd_task_assigned_manager` | rnd | Someone who reports to you got a task | The assignee's Reports-to manager (Organization › Department) |
| `rnd_task_cancelled` | rnd | Task cancelled on a requirement | The task's assignee |
| `rnd_task_completed` | rnd | Task completed on a requirement | The task creator and the R&D head(s) (the task creator only for a sub-task) |
| `rnd_task_due_soon` | rnd | R&D task due tomorrow | The task's assignee |
| `rnd_task_due_today` | rnd | R&D task due today | The task's assignee |
| `rnd_task_edited` | rnd | Task changed on a requirement | The task's assignee, and the previous assignee when it is handed to someone else |
| `rnd_task_extended` | rnd | Task re-dated on a requirement | The task creator and the R&D head(s) (the task creator only for a sub-task) |
| `rnd_task_overdue` | rnd | R&D task overdue | The task's assignee |
| `rnd_task_overdue_escalated` | rnd | Team R&D task overdue | Whoever gave the task and the R&D head(s) |
| `rnd_task_reopened` | rnd | Task reopened on a requirement | The task's assignee |
| `rnd_task_update` | rnd | Task progress update on a requirement | The task creator |
| `rnd_technical_offer_released` | rnd | Technical Offer released | The person who uploaded the offer, and the BD owner of the inquiry or tender |
| `rnd_technical_offer_returned` | rnd | Your Technical Offer was returned | The person who uploaded the offer |
| `rnd_technical_offer_submitted` | rnd | Technical Offer needs release | The R&D head(s) |
| `sales_billing_due` | accounts | Billing due on a sales order | Everyone with Finance access |
| `sales_order_project_needed` | projects | Confirmed order waiting for its project | Every Project Manager who can open Project Management |
| `security_org_change` | organization | Security alert: department / plant heads changed | The portal admin and every Director |
| `security_role_change` | organization | Security alert: role changed | The portal admin and every Director |
| `security_user_access` | organization | Security alert: a person's access changed | The portal admin and every Director |
| `security_vendor_bank` | accounts | Security alert: vendor bank details | The portal admin and every Director |
| `security_workflow_change` | organization | Security alert: approval workflow changed | The portal admin and every Director |
| `sod_mitigated` | organization | Conflicting duties accepted | Every partner |
| `sr_assigned` | erp | A service request was assigned to you | The assigned engineer |
| `sr_close_approved` | erp | Service request closure approved | The person who raised the service request |
| `sr_close_rejected` | erp | Service request closure sent back | The person who raised the service request |
| `sr_closed` | erp | Service request closed | The person who closed it |
| `sr_spare_issued` | erp | Spare issued for your service request | The assigned engineer |
| `stock_adjustment_approved` | store | Stock adjustment approved | The person who raised the adjustment |
| `stock_adjustment_rejected` | store | Stock adjustment rejected | The person who raised the adjustment |
| `stock_transfer_approved` | store | Stock transfer approved | The person who raised the transfer |
| `stock_transfer_dispatched` | store | Stock transfer dispatched to your store | The manager of the receiving store |
| `stock_transfer_received` | store | Stock transfer received | The person who raised the transfer |
| `store_jobwork_return_due` | store | Job work material due back | The issuer, the store location's manager and the store managers |
| `work_order_completed` | production | Work order completed | The person who created the work order |
| `work_order_released` | production | Work order released | The work order supervisor |
