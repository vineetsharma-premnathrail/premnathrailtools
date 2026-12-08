# Permission catalogue

> **GENERATED FILE. Do not edit by hand.** Source: `app/core/permission_registry.py`. Generated on 2026-12-08 from commit 9d964419 plus uncommitted changes in the working tree. Regenerate with `python docs/_tools/refresh.py`. To change this file, change the code or the generator.


Permission id format: `module:tab:action`. Feature id: `module:tab.feature:action`. The Role editor shows exactly these modules (no phantom modules). Authority comes from the ticked grant; data scope is set separately per module.

Actions: view, create, edit, delete, submit, approve, reject, cancel, export, print, import.

## Organization (`organization`)

| Tab | Tab id | Actions |
|---|---|---|
| Info | `info` | view, edit |
| Branches | `branches` | view, create, edit, delete |
| Department | `department` | view, create, edit, delete |
| Users | `users` | view, create, edit |
| Role & Permissions | `roles` | view, create, edit, delete |
| Approval Workflows | `workflows` | view, edit |
| Delegations | `delegations` | view, create, edit, delete |
| Security & Sessions | `security` | view, edit |
| Audit Logs | `audit_logs` | view |
| Access Reviews | `access_reviews` | view, edit |
| Access Risk (SoD) | `grc` | view, edit |
| System Monitor | `monitor` | view, edit |
| Cockpit | `cockpit` | view |

Features (sub-tabs, sections, extra actions):

| Tab | Feature | Kind | Label | Hint |
|---|---|---|---|---|
| `info` | `statutory` | subtab | Legal & Registration and Tax Configuration tabs | The Legal & Registration and Tax Configuration tabs of Company Info (CIN, PAN, TAN, GSTIN, registra… |
| `info` | `partners` | subtab | Directors | The Directors tab of Company Info — who is a Director (the top approval level). Edit changes the li… |
| `info` | `financial_years` | subtab | Financial Year | The Financial Year tab of Company Info: see, add, change and remove financial years. |
| `info` | `documents` | subtab | Company documents | The Documents tab of Company Info: see the list, upload, delete and download / open documents. |
| `branches` | `user_assignments` | subtab | Branch › Users | The Branch Users tab of a branch: who works at the branch, and adding / changing / removing them (a… |
| `branches` | `documents` | subtab | Branch › Documents | The Branch Documents tab of a branch: see the list, upload, delete and download documents. |
| `users` | `assignments` | subtab | User › Assignments | The Assignments tab of a user: the plants / departments they work in, and changing them. |
| `users` | `documents` | subtab | User › Documents | The User Documents tab: see the list, upload, delete and download a user's documents. |
| `users` | `login_history` | subtab | User › Login history | The Login History tab of a user: their sessions, devices and sign-ins. |
| `users` | `activity` | subtab | User › Activity & permission history | The User Activity and Permission History tabs of a user. |
| `roles` | `members` | subtab | Role users / user roles | The Users tab of a role and the Roles part of a user's Roles & Permissions tab: see who holds a rol… |
| `roles` | `extra_permissions` | section | Extra permissions of a user | The Extra permissions block of a user's Roles & Permissions tab: grants given to one person on top … |
| `roles` | `data_access` | subtab | Data access (scope) | The Data access tab of a role and of a user: how much data (own / department / plant / all) they se… |
| `roles` | `notifications` | subtab | Notifications | The Notifications tab of a role: which events its holders are told about, and on which channels. |
| `workflows` | `simulate` | action | Preview & check a workflow | Run a workflow as a chosen requester (Preview) and dry-run an edited workflow (Check). |
| `workflows` | `reset` | action | Reset to default | Throw away a workflow's customisation and go back to the built-in stages. |
| `workflows` | `history` | subtab | Change history | Who changed a workflow, when, and what changed. |

## Service Module (`erp`)

| Tab | Tab id | Actions |
|---|---|---|
| Dashboard | `dashboard` | view |
| Service Requests | `service_requests` | view, create, edit, delete, export, import |
| Contracts | `service_contracts` | view, create, edit, delete, submit, approve, reject, cancel |
| Reports | `reports` | view, export |
| Recycle Bin | `recycle_bin` | view, edit |
| Settings | `settings` | view, edit |

Features (sub-tabs, sections, extra actions):

| Tab | Feature | Kind | Label | Hint |
|---|---|---|---|---|
| `service_requests` | `rca` | subtab | Diagnostics & RCA | The Diagnostics & RCA tab: see the root cause, corrective and preventive actions; edit them (SR cre… |
| `service_requests` | `materials` | subtab | Materials | The Materials tab: see spare lines; add, change, mark received and remove lines and their photos (S… |
| `service_requests` | `purchase_requisition` | action | Raise PR from SR | Raise a purchase requisition to Purchase for the SR's spares (and attach its documents) from the Ma… |
| `service_requests` | `spare_issue` | action | Issue / return spares from Store | See Store issues posted against the SR; issue a spare to site (create) and return unused quantity (… |
| `service_requests` | `visits` | subtab | Visits | Engineer visits on an SR: see, log, change, remove and print the field service report. Only the vis… |
| `service_requests` | `invoice` | action | Warranty & service invoice | The Warranty & Invoice card: see the warranty check and the Finance invoice, and raise the service … |
| `service_requests` | `attachments` | subtab | Attachments | The Attachments tab of an SR: see / open files, upload and remove them (SR creator only). |
| `service_requests` | `audit_trail` | subtab | Audit trail | The Audit Trail tab of an SR: every field change, status change and upload with who and when. |
| `service_requests` | `charges` | sensitive | Charges, costs & billing amounts | Money on service requests: service / transport / stay / misc charges, tax, total bill, spare prices… |
| `service_contracts` | `billing_plan` | section | Billing plan & period invoices | The billing plan of an AMC / CMC: see the billing periods and raise a period's sales invoice into F… |
| `service_contracts` | `renew` | action | Renew contract | Renew an active or expired contract into a new draft for the next term. |
| `service_contracts` | `service_requests` | section | Service requests on the contract | The list of service requests raised under a contract. |
| `reports` | `management` | sensitive | People & performance | Per-person figures across the team: engineer / purchaser / owner performance tables, grouping and f… |

## CRM (`crm`)

| Tab | Tab id | Actions |
|---|---|---|
| Dashboard | `dashboard` | view |
| Customer Organizations | `organizations` | view, create, edit, delete, export, import |
| Inquiries & Tenders | `inquiries_tenders` | view, create, edit, delete, approve, reject, export, print |
| Products | `products` | view, create, edit, delete |
| Knowledge Hub | `sales_library` | view, create, edit, delete |
| Reports | `reports` | view, export |
| Settings | `settings` | view, edit |

Features (sub-tabs, sections, extra actions):

| Tab | Feature | Kind | Label | Hint |
|---|---|---|---|---|
| `organizations` | `contacts` | subtab | Contacts | The Contacts sub-tab of a customer organization: see its contact persons, add, edit and remove them… |
| `organizations` | `linked_records` | subtab | Inquiries and Tenders tabs | The Inquiries and Tenders sub-tabs on a customer organization (the records themselves still need CR… |
| `organizations` | `audit_trail` | subtab | Audit trail | The Audit Trail sub-tab of a customer organization: who created and changed it, and when. |
| `inquiries_tenders` | `quotations` | subtab | Quotations | The Quotations sub-tab of an inquiry or tender: see, create / revise (and send / record the custome… |
| `inquiries_tenders` | `documents` | subtab | Documents | The Documents sub-tab of an inquiry / tender: open the Client and Internal documents, upload files,… |
| `inquiries_tenders` | `technical_offer` | subtab | Technical Offers | The Technical Offers sub-tab of an inquiry / tender: see the offers, upload BD's own Word / PDF off… |
| `inquiries_tenders` | `followups` | subtab | Follow-ups | The Follow Ups sub-tab of an inquiry / tender: see, log, edit and delete follow-ups, and export Mee… |
| `inquiries_tenders` | `timeline` | subtab | Timeline | The Timeline sub-tab of an inquiry / tender: created / deleted events, stage moves and every info c… |
| `inquiries_tenders` | `tender_dates` | subtab | Dates | The Dates sub-tab of a tender: publish, pre-bid, submission, opening and award dates. |
| `inquiries_tenders` | `send_tor` | action | Send Technical Requirement (TOR) to R&D | The "Send Technical Requirement to R&D" button on an inquiry / tender — emails R&D the requirement;… |
| `inquiries_tenders` | `stage` | action | Move pipeline stage | Move an inquiry / tender to another pipeline stage (moving back needs a reason, kept on the timelin… |
| `inquiries_tenders` | `bd_owner` | picker | BD owner | Only carries the "Set BD owner to" assign-to rule of an inquiry's BD Owner field (who this role may… |
| `inquiries_tenders` | `sales_engineer` | picker | Sales engineer | Only carries the "Set sales engineer to" assign-to rule of an inquiry's Sales Engineer field (who t… |
| `inquiries_tenders` | `customer_contact` | section | Customer Organization & contact person | The Customer Organization / Contact Person card on an inquiry / tender's Info tab (GST number, addr… |
| `inquiries_tenders` | `prices` | sensitive | Prices & margins | Quotation prices, discounts and totals, an inquiry's Expected Value and a tender's Tender / Contrac… |
| `reports` | `management` | sensitive | People & performance | Per-person figures across the team: engineer / purchaser / owner performance tables, grouping and f… |
| `sales_library` | `confidential` | section | Confidential folders | See folders marked Confidential in the Knowledge Hub (Pricing & Quotations by default) and the file… |
| `products` | `specifications` | section | Technical specifications | The Technical specifications table on a product (parameter / value / unit). |
| `products` | `prices` | sensitive | Prices & sales values | Amounts in a product page's Pricing section (country prices). Without it the section still shows (P… |
| `products` | `pricing` | section | Pricing | Country prices inside a product: see them, add (create), change (edit) and remove (delete) a price. |

## Procurement (`p2p`)

| Tab | Tab id | Actions |
|---|---|---|
| Purchase Requisitions | `purchase_requisitions` | view, create, edit, delete, submit, approve, reject, cancel, export, print |
| Vendors | `vendors` | view, create, edit, delete, export, import |
| R.F.Q | `rfq` | view, create, edit, delete, export |
| Purchase Orders | `purchase_orders` | view, create, edit, delete, submit, approve, reject, cancel, export, print |
| M.I.S Report | `mis` | view, export |
| Purchase Desk (purchaser — sees and works every requisition, not only own / assigned) | `purchase_desk` | view |
| Settings | `settings` | view, edit |

Features (sub-tabs, sections, extra actions):

| Tab | Feature | Kind | Label | Hint |
|---|---|---|---|---|
| `purchase_requisitions` | `my_requisitions` | subtab | Approved / Rejected segments | The Approved and Rejected segments on the Purchase Requisitions page. |
| `purchase_requisitions` | `all_requisitions` | subtab | All segment (other people's requisitions) | The All segment on the Purchase Requisitions page: every requisition this person's data access allo… |
| `purchase_requisitions` | `approvals` | subtab | Waiting for me segment | The Waiting for me segment: requisitions waiting for this person's decision. Only people named as P… |
| `purchase_requisitions` | `purchase_order` | section | Purchase order block | The Purchase Order card on a requisition (vendor, PO lines, PO document) for the people who buy or … |
| `purchase_requisitions` | `fulfilment` | action | Stock check & issue from stock | See each line's store-stock check, issue lines from stock (only the PR's Store Manager or an admin … |
| `purchase_requisitions` | `buyer` | action | Assign purchaser | Assign or change the Purchase-team purchaser of an approved requisition, or move one line's not-yet… |
| `purchase_requisitions` | `my_lines` | subtab | My Lines tab | The My Lines tab of Procurement (Purchase team): requisition lines this person buys — to quote, ord… |
| `purchase_requisitions` | `all_lines` | action | All purchasers' lines (purchase head) | See and work every purchaser's lines: raise RFQs, award, upload POs and short-close lines bought by… |
| `purchase_requisitions` | `attachments` | section | Attachments | See, upload and remove supporting files. Uploading still needs Create (own PR) or Edit; removing on… |
| `purchase_requisitions` | `close` | action | Close / short-close | Close a fully received requisition, or short-close a partly received one (writes the balance off). |
| `purchase_requisitions` | `history` | section | Audit history | The requisition's change / approval history log. |
| `purchase_requisitions` | `prices` | sensitive | Prices & PO values | PO value, PO unit prices, tax and line totals shown on a requisition. Off = blanked on screen and i… |
| `rfq` | `vendor_quotes` | subtab | Vendor quotations | Vendor quotation files and line-wise quotes on an RFQ: add, change and remove them (only your own f… |
| `rfq` | `comparison` | subtab | Quotation comparison | The side-by-side quotation comparison and its Excel export. |
| `rfq` | `award` | action | Award / split award | Select the winning vendor quotation, or award lines to several vendors. |
| `rfq` | `send_to_accounts` | action | Send to Accounts for PO | Send the awarded vendors of an RFQ to Accounts with the vendor's files, and take awards back before… |
| `rfq` | `reopen` | action | Ask to reopen after Send to Accounts for PO | Ask to take a vendor back from Accounts (its PO is cancelled if nothing was received or billed). Ne… |
| `rfq` | `prices` | sensitive | Prices & rates | Unit prices, tax, line totals and order values. Off = those figures are blanked on screen and in th… |
| `mis` | `purchase_tracking` | action | Purchase tracking Excel | Excel of every requisition line: RFQ, vendor, rates, PO, approvals, goods receipt. Prices follow ea… |
| `purchase_orders` | `amendments` | subtab | Amendments & versions | PO amendments (raise / withdraw) and the PO's version history. |
| `purchase_orders` | `delivery_costs` | section | Delivery costs | Freight / packing / other delivery charges on a PO and their landed-cost vouchers. |
| `purchase_orders` | `service_entries` | section | Service entries | Confirm services received against a PO's service lines, accept or cancel service entries. |
| `purchase_orders` | `po_document` | action | PO document | Download the PO document, and upload the Tally PO (number + PDF) on a draft PO — needed before it g… |
| `purchase_orders` | `link_item` | action | Link PO line to Item Master | Link an older PO line to its Item Master item so goods can be received against it. |
| `purchase_orders` | `history` | section | PO history | The PO's receipt / invoice / change history. |
| `purchase_orders` | `documents` | section | Vendor papers sent to Accounts | GST certificate, bank proof and other files the purchaser sent with the RFQ when the vendor was sen… |
| `purchase_orders` | `prices` | sensitive | Prices & rates | Unit prices, tax, line totals and order values. Off = those figures are blanked on screen and in th… |
| `purchase_orders` | `accounts_desk` | action | Accounts: make the PO | This person is an Accounts user: vendors a purchaser sends to Accounts come to them (notices, the S… |
| `vendors` | `documents` | subtab | Vendor documents | A vendor's documents (GST, PAN, MSME, agreements …): see, upload and remove (only your own). |
| `vendors` | `catalog` | subtab | Vendor catalog | The items a vendor supplies: add, change, remove, import and export catalog lines. |
| `vendors` | `info_records` | subtab | Item Rates tab | The Item Rates tab of Procurement: saved vendor rates per item (rate contracts, last PO and quoted … |
| `vendors` | `prices` | sensitive | Prices & rates | Unit prices, tax, line totals and order values. Off = those figures are blanked on screen and in th… |

## R&D (`rnd`)

| Tab | Tab id | Actions |
|---|---|---|
| Dashboard | `dashboard` | view |
| Requirements | `requirements` | view |
| R&D Tasks | `tasks` | view, create |
| Prototype / Research | `projects` | view, create, edit, delete, approve |
| Documents | `documents` | view, create, delete |
| Engineering Tools | `all` | view |
| Braking | `braking` | view |
| Hydraulic | `hydraulic` | view |
| Qmax | `qmax` | view |
| Load Distribution | `load_distribution` | view |
| Tractive Effort | `tractive_effort` | view |
| Vehicle Performance | `vehicle_performance` | view |
| Spline | `spline` | view |
| Calculation History | `history` | view, delete |

Features (sub-tabs, sections, extra actions):

| Tab | Feature | Kind | Label | Hint |
|---|---|---|---|---|
| `requirements` | `customer` | section | Customer & contact | The Customer block of a requirement: organization, type, city and the customer's contact person (na… |
| `requirements` | `crm_info` | section | From CRM (commercial) | The 'From CRM' block — BD owner, CRM status, priority — and a tender's value. |
| `requirements` | `product_requirement` | section | Product requirement | The Product Requirement / Tender Details block: product, quantity, delivery, specification and requ… |
| `requirements` | `crm_request` | section | CRM request & response | The Technical Offer Request card (what CRM asked and when). Submit = respond to CRM (remarks / docu… |
| `requirements` | `tasks` | subtab | Tasks | Tasks tab: see tasks, create tasks / sub-tasks (once the requirement is accepted), edit / reopen / … |
| `requirements` | `history` | subtab | Timeline | The Timeline tab of a requirement: revisions BD sent (with what changed), accept / return, response… |
| `requirements` | `review` | action | Review (accept) | Approve = accept a requirement (or a new revision of it) that BD sent. The R&D head can always acce… |
| `requirements` | `technical_offers` | subtab | Technical Offers | Technical Offers sub-tab: see offers; create = upload a Word / PDF offer (Technical Offer team or t… |
| `requirements` | `offer_team` | action | Technical Offer team (every requirement) | View = see every requirement and its Technical Offers and download them, without being added to eac… |
| `requirements` | `documents` | subtab | Documents | Documents sub-tab: list the requirement's files by category, upload (create, one category per file)… |
| `requirements` | `share_bd` | action | Share with BD | Tick Submit to allow it. Submit = the 'Share with BD' button on the Documents tab: show an R&D file… |
| `requirements` | `settings` | subtab | R&D Settings (gear) | The R&D Settings page behind the gear next to the bell: who heads R&D and where the Technical Offer… |
| `projects` | `tasks` | subtab | Project tasks | The Tasks board of a Prototype / Research project: see tasks, create tasks / sub-tasks, edit / reop… |
| `projects` | `team` | picker | Project lead & team | Only carries the role's 'Assign to' rule for the Project Lead(s) and Team Members pickers of a Prot… |
| `projects` | `costs` | sensitive | Budget & costs | The project's budget card: budget, committed (open POs), actual spend and available. People with 'e… |
| `tasks` | `analytics` | action | All R&D tasks & analytics | Without it a person sees only the R&D tasks assigned to or created by them. With it: every R&D task… |

## Design (`design`)

| Tab | Tab id | Actions |
|---|---|---|
| Dashboard | `dashboard` | view |
| Requests | `project_work` | view |
| My Work | `tasks` | view |
| Drawings | `documents` | view, delete, submit, approve |
| BOMs | `boms` | view, delete, submit, approve |
| Reviews & Approvals | `reviews` | view, approve |
| Changes | `change_notices` | view, delete, submit, approve, reject |
| Library | `library` | view, delete |
| Reports | `reports` | view, export |
| Settings | `settings` | view, edit |

Features (sub-tabs, sections, extra actions):

| Tab | Feature | Kind | Label | Hint |
|---|---|---|---|---|
| `documents` | `check_release` | action | Check, approve & release | Submit a drawing revision for check, pass / return it as checker, approve / release it as approver,… |
| `documents` | `revisions` | action | Revisions | Start a new revision of a released drawing, edit the draft revision's summary and signatories, and … |
| `documents` | `files` | section | Revision files | The Files block of a revision: see / download the controlled PDF and CAD files, upload and remove f… |
| `documents` | `obsolete` | action | Obsolete & reactivate | Mark a released drawing obsolete (owner or admin) and reactivate it (admin). Applies to roles that … |
| `documents` | `where_used` | section | Where used | The Where used block: the BOMs and projects that use this drawing. Applies to roles that hold the D… |
| `documents` | `timeline` | section | Timeline & comments | The record's timeline (audit history) and posting comments on it. Applies to roles that hold the Dr… |
| `documents` | `owner` | picker | Owner | Only carries the role's 'Assign to' rule for the Owner picker of a drawing (new drawing, hand-over)… |
| `boms` | `check_release` | action | Check & release | Submit a BOM revision for check, pass / return it as checker, release / return it as approver, and … |
| `boms` | `revisions` | action | Revisions & lines | Start a new BOM revision, edit the draft revision and its lines, and discard a draft revision. Appl… |
| `boms` | `explosion` | section | Explosion & export | The multi-level explosion of a BOM and its CSV export (the hand-over sheet for Store / Purchase). A… |
| `boms` | `obsolete` | action | Obsolete & reactivate | Mark a released BOM obsolete (owner or admin) and reactivate it (admin). Applies to roles that hold… |
| `boms` | `where_used` | section | Where used | The Where used block: parent BOMs and projects that use this BOM's product. Applies to roles that h… |
| `boms` | `timeline` | section | Timeline & comments | The record's timeline (audit history) and posting comments on it. Applies to roles that hold the BO… |
| `boms` | `owner` | picker | Owner | Only carries the role's 'Assign to' rule for the Owner picker of a BOM (new BOM, hand-over). Record… |
| `change_notices` | `ecr_impact` | action | ECR impact check | Record / update the impact of a change request (stock, open orders, delivery) and name its change b… |
| `change_notices` | `ecr_vote` | action | Change board vote | See the change board of an ECR and vote Approve / Reject / Defer (only people on that ECR's board c… |
| `change_notices` | `ecr_decision` | action | Decide ECRs | Approve an ECR or reject / defer it after the board voted, and reopen a deferred ECR. Design head o… |
| `change_notices` | `ecr_to_ecn` | action | Create ECN from ECR | Turn an approved ECR into its change notice (ECN) with effectivity and disposition. Design head onl… |
| `change_notices` | `ecn_effectivity` | action | ECN effectivity & disposition | Change an ECN's effectivity and stock / WIP disposition until it is released (head, raiser or appro… |
| `change_notices` | `ecn_release` | action | Release ECN | Release (implement) an approved ECN once its revisions are released — this asks departments to ackn… |
| `change_notices` | `ecn_acknowledge` | action | Acknowledge ECN | Acknowledge a released ECN for a department (only people named in Design › Settings or holders of t… |
| `change_notices` | `cost_impact` | sensitive | Cost impact of changes | See the cost impact figure of change requests. Without it the figure is hidden and an impact check … |
| `reviews` | `customer_submissions` | section | Customer submissions | Customer drawing submissions: see them, prepare / edit / delete a draft, send it to the customer an… |
| `reviews` | `customer_response` | action | Record customer response | Record the customer's response to a submission (approved / with comments / rejected) and attach the… |
| `reviews` | `comment_actions` | section | Customer comment actions | The customer comment actions of a submission: add an action and close it (assignee or head). Applie… |
| `project_work` | `technical_requirement` | section | Technical requirement | The technical requirement of a design request and its revisions: revise it (requester or head) and … |
| `project_work` | `request_progress` | action | Accept & progress requests | Accept a request, start / hold / resume / complete / reopen it, change who it waits on, and cancel … |
| `project_work` | `deliverables` | section | Deliverables | The drawings and BOMs produced for a request and their release status. Applies to roles that hold t… |
| `project_work` | `timeline` | section | Timeline & comments | The request's timeline (audit history) and posting comments on it. Applies to roles that hold the R… |
| `library` | `standards` | subtab | Standards | The Standards list: add, edit, attach files to and remove standards (Design head). Applies to roles… |
| `library` | `standard_parts` | subtab | Standard parts | The Standard parts list: add, edit and remove standard parts (Design team). Applies to roles that h… |
| `library` | `approved_makes` | subtab | Approved makes | The Approved makes list: approve, change and delete makes (team; delete by head). Applies to roles … |
| `library` | `templates` | subtab | Templates | The Templates list: publish and remove drawing / document templates (Design head). Applies to roles… |
| `library` | `checklists` | subtab | Review checklists | The review checklists: create, edit and delete checklists used when checking drawings and BOMs (Des… |

## Electrical (`electrical`)

| Tab | Tab id | Actions |
|---|---|---|
| Dashboard | `dashboard` | view |
| RRV Jobs | `jobs` | view, create, edit, delete, submit, approve |
| Drawings | `drawings` | view, delete, approve |
| Purchase Req. | `purchase` | view, edit |
| Testing | `testing` | view, create, edit, delete |
| Troubleshooting | `troubleshooting` | view, create, edit, delete |

Features (sub-tabs, sections, extra actions):

| Tab | Feature | Kind | Label | Hint |
|---|---|---|---|---|
| `jobs` | `lead_engineer` | picker | Lead engineer | Only carries the role's 'Assign to' rule for the Lead engineer picker of a job (new job, hand-over)… |
| `jobs` | `stages` | subtab | Stages | The Stages sub-tab of a job: see the stage list, and plan / start / complete / mark not applicable … |
| `jobs` | `requirement` | section | Electrical requirement | The Electrical Requirement block (system voltage, battery, alternator, standards, customer spec, re… |
| `jobs` | `bom` | subtab | BOM | The BOM sub-tab: see, add, change and delete BOM lines, submit a component selection for approval a… |
| `jobs` | `panels` | subtab | Panels | The Panels sub-tab: see, add, change (incl. assembly status) and delete the job's panels. |
| `jobs` | `cables` | subtab | Cables | The Cables sub-tab: see the cable schedule, add, change, bulk-update status and delete cables. |
| `jobs` | `drawings` | subtab | Drawings | The Drawings sub-tab: see drawings, add drawings and revisions, upload files, submit revisions for … |
| `jobs` | `tests` | subtab | Tests | The Tests sub-tab: see, record, change and delete factory / commissioning tests. Electrical › Testi… |
| `jobs` | `issues` | subtab | Troubleshooting | The Troubleshooting sub-tab: see, raise, change, resolve / close / reopen and delete issues. Electr… |
| `jobs` | `handover` | subtab | QC & Handover | The QC & Handover sub-tab: see it, save commissioning / handover details, and request the final QC … |
| `jobs` | `documents` | subtab | Documents | The Documents sub-tab: see and open job documents, upload (create) and delete them. |
| `jobs` | `job_status` | action | Hold, resume, cancel & close | Put a job on hold, resume it and close it (edit), and cancel it (cancel). |
| `jobs` | `costs` | sensitive | BOM costs | Estimated unit costs of BOM lines and the job's BOM cost total (job page and Purchase Requirements)… |
| `testing` | `tester` | picker | Tester | Only carries the role's 'Assign to' rule for the Tested by picker of a test record. Setting it stil… |

## Hydraulic & Pneumatic (`hydraulic`)

| Tab | Tab id | Actions |
|---|---|---|
| Dashboard | `dashboard` | view |
| Systems | `systems` | view, create, edit, delete |
| Components | `components` | view, create, edit, delete |
| Circuits | `circuits` | view, create, edit, delete, approve |
| BOM | `bom` | view, create, edit, delete, submit, approve, export |
| Calculations | `calculations` | view, create, edit, delete |
| Testing | `testing` | view, create, edit, delete, submit, approve |

Features (sub-tabs, sections, extra actions):

| Tab | Feature | Kind | Label | Hint |
|---|---|---|---|---|
| `systems` | `documents` | section | Documents | The system documents panel: see / open the files, upload (create) and delete them. |
| `systems` | `owner` | picker | System owner | Only carries the role's 'Assign to' rule for the Owner picker of a system (new system, hand-over). … |
| `components` | `documents` | section | Documents | The component (datasheets & drawings) documents panel: see / open the files, upload (create) and de… |
| `circuits` | `documents` | section | Documents | The circuit drawing documents panel: see / open the files, upload (create) and delete them. |
| `circuits` | `revisions` | section | Revision history | The circuit's revision history block, and raising a new revision of an approved circuit (create). |
| `circuits` | `submit_review` | action | Submit for review | Send a draft circuit to the circuit approvers for review. |
| `bom` | `revise` | action | Raise new revision | Copy a released BOM into its next revision as a new draft. |
| `bom` | `costs` | sensitive | Prices & costs | Unit costs, line costs and BOM totals across Hydraulic & Pneumatic (BOMs, Component Master, service… |
| `testing` | `documents` | section | Documents | The test certificate & report documents panel: see / open the files, upload (create) and delete the… |
| `testing` | `retest` | action | Raise re-test | Raise a re-test from a completed test. |
| `testing` | `tester` | picker | Tester | Only carries the role's 'Assign to' rule for the Tested by picker of a test (planning it, changing … |

## Maintenance (`maintenance`)

| Tab | Tab id | Actions |
|---|---|---|
| Dashboard | `dashboard` | view |
| Requests | `requests` | view, create, edit |
| Work Orders | `work_orders` | view, create, edit, approve, reject |
| Assets | `assets` | view, create, edit, delete, export, import |
| PM Schedule | `schedule` | view, create, edit, delete |
| Spares | `spares` | view |
| Reports | `reports` | view, export |
| Settings | `settings` | view, edit |

Features (sub-tabs, sections, extra actions):

| Tab | Feature | Kind | Label | Hint |
|---|---|---|---|---|
| `requests` | `triage` | action | Acknowledge / reject requests | Acknowledge a breakdown request (approve) or reject it with a reason. Converting it to a work order… |
| `work_orders` | `assign` | action | Assign technician | Assign or reassign the technician of a work order. |
| `work_orders` | `checklist` | section | Checklist | The job checklist: see it, add checks, record results and remove lines. |
| `work_orders` | `spares` | section | Spares | Spares on a job: see them, plan / issue from Store (create), return unused (edit), remove a planned… |
| `work_orders` | `labour` | section | Labour | Labour on a job: see time logged, log time, delete an entry. |
| `work_orders` | `permits` | section | Work permits (PTW / LOTO) | Permits to work: see, issue (create), accept at site (approve — the job's assignee, others need Wor… |
| `work_orders` | `purchase` | section | Outside purchase (PR) | Purchase requisitions raised from a job for parts or outside service: see them and raise a new PR. |
| `work_orders` | `documents` | section | Service reports & photos | Files on a work order: see / open, upload, delete (uploader only). |
| `work_orders` | `close_out` | action | Verify, close, reopen & cancel | Close-out authority on a work order: verify & close (approve) or send back (reject) the close-out, … |
| `work_orders` | `costs` | sensitive | Maintenance costs | Money on work orders and assets: spare costs, labour rates and cost, outside-service cost, job tota… |
| `assets` | `history` | subtab | History | The History tab of an asset: its requests and work orders. |
| `assets` | `pm_plans` | subtab | PM Plans tab | The PM Plans tab of an asset: the preventive maintenance plans on it. Opening / adding a plan still… |
| `assets` | `spare_parts` | subtab | Spares | The Spares tab of an asset (its bill of spares — which Store items fit it): see and change it. |
| `assets` | `readings` | subtab | Counters & Readings | The Counters & Readings tab of an asset: see measuring points and readings, record a reading (also … |
| `assets` | `documents` | subtab | Documents | The Documents tab of an asset (manuals, certificates, photos): see / open, upload, delete (uploader… |
| `assets` | `contracts` | subtab | AMC & Warranty tab | The AMC & Warranty page: AMC contracts and warranties of every asset with their expiry (view) and i… |
| `schedule` | `default_assignee` | picker | Default technician | Carries the 'Set PM default technician' Assign-to rule: whom this role may make the default technic… |

## Production (`production`)

| Tab | Tab id | Actions |
|---|---|---|
| Dashboard | `dashboard` | view |
| RRV Builds | `rrv_builds` | view, create, edit, delete, approve, print |
| Work Orders | `work_orders` | view, create, edit, delete, approve, print |
| Shop Floor | `shop_floor` | view, edit, delete |
| Planning | `planning` | view, create, edit |
| BOM & Routing | `bom` | view, create, edit, delete, approve, print |
| Workstations | `workstations` | view, create, edit, delete |
| Reports | `reports` | view, export |

Features (sub-tabs, sections, extra actions):

| Tab | Feature | Kind | Label | Hint |
|---|---|---|---|---|
| `bom` | `routing` | section | Routing | The routing operations block of a BOM (sequence, workstation / vendor, hours, quality gates, instru… |
| `bom` | `design_link` | section | Design BOM link | Compare a Production BOM with its Design BOM revision (view) and take a released Design BOM revisio… |
| `bom` | `discipline_merge` | action | Electrical & hydraulic merge | See the electrical / hydraulic BOMs merged into a BOM, merge another one into a draft (create) and … |
| `bom` | `explosion` | section | Multi-level explosion | The indented explosion through every sub-assembly's own BOM, with cumulative quantities. |
| `bom` | `lifecycle` | action | Activate, obsolete & new versions | Submit a draft BOM for activation (submit), activate it directly / mark an active BOM obsolete (app… |
| `bom` | `costs` | sensitive | BOM costs | Standard / actual costs, unit costs, order values and variances. Without it the figures are blanked… |
| `work_orders` | `materials` | subtab | Materials | The Materials sub-tab: see the material requirement, issue from Store / top up the reservation (cre… |
| `work_orders` | `operations` | subtab | Operations | The Operations sub-tab of a work order. Starting / completing operations is Shop Floor › Run operat… |
| `work_orders` | `output` | subtab | Output & stock | The Output & Stock sub-tab: Store ledger movements of the order (view) and receiving finished goods… |
| `work_orders` | `time_logs` | subtab | Time logs | The Time Logs sub-tab: hours booked against the order's operations. |
| `work_orders` | `sub_orders` | section | Sub-assembly orders | The dependent-orders block: see the sub-assembly work orders of an order and raise them from its BO… |
| `work_orders` | `release` | action | Release to shop floor | Submit a draft work order for release (submit) or release it directly as a work-order approver (app… |
| `work_orders` | `lifecycle` | action | Complete, close & cancel | Complete and close a work order (approve) and cancel a released one (cancel). |
| `work_orders` | `job_card` | action | Job card | Print the work order's job card (PDF). |
| `work_orders` | `supervisor` | picker | Supervisor | Carries the 'Set work-order supervisor' Assign-to rule: whom this role may make the supervisor of a… |
| `work_orders` | `costs` | sensitive | Work-order costing | The Costing sub-tab and the order values on stock movements. Standard / actual costs, unit costs, o… |
| `shop_floor` | `run_operations` | action | Run operations | Start and complete work-order operations, book time against them and request the Quality gate inspe… |
| `shop_floor` | `job_work` | action | Link job-work challan | Link a Store job-work challan to an external (subcontracted) operation. |
| `rrv_builds` | `build_manager` | picker | Build manager | Carries the 'Set build manager' Assign-to rule: whom this role may make the build manager of an RRV… |
| `rrv_builds` | `stages` | picker | Stages | Carries the 'Assign build stages to' Assign-to rule: whom this role may assign a stage of an RRV bu… |
| `rrv_builds` | `work_orders` | subtab | Work Orders & Material | The Work Orders sub-tab of a build: linked work orders and material consumption (view); link / unli… |
| `rrv_builds` | `tests` | subtab | Tests | The Tests sub-tab: required tests and test history (view), record a test (create), remove a recorde… |
| `rrv_builds` | `rework` | subtab | Rework | The Rework sub-tab: raise rework (create), start / mark it done (edit), verify it (approve) or reje… |
| `rrv_builds` | `handover` | subtab | Handover | The Handover sub-tab: handover details (edit) and the handover certificate — PDF (print), Word docu… |
| `rrv_builds` | `timeline` | subtab | Timeline | The Timeline sub-tab: every event recorded on the build. |
| `rrv_builds` | `costs` | sensitive | Consumption values | Unit costs and consumed values in the build's material consumption. Standard / actual costs, unit c… |
| `planning` | `mrp_run` | action | Run MRP | Run material requirements planning (MRP) for a horizon. |
| `planning` | `planned_orders` | action | Planned orders | Add a manual planned order (create), change / firm one (edit) and delete one (delete). |
| `planning` | `convert_wo` | action | Convert to work order | Turn a planned production order into a draft work order (also needs Work Orders › Create). |
| `planning` | `convert_pr` | action | Convert to purchase requisition | Turn planned purchase orders into a purchase requisition (also needs Procurement › Purchase Requisi… |
| `reports` | `costs` | sensitive | Cost & WIP reports | The work-order cost / variance table and the WIP valuation. Without it only output, scrap and utili… |

## Store (`store`)

| Tab | Tab id | Actions |
|---|---|---|
| Item Master | `items` | view, create, edit, delete, export, import |
| Stock | `stock` | view, export, print |
| Bins (rack / shelf / bin) | `bins` | view, create, edit, delete |
| Movements | `movements` | view, export, print |
| Adjustments | `adjustments` | view, create, edit, delete, approve, reject, export, print |
| GRN & Quality check | `grn` | view, create, edit, delete, approve, reject, export, print |
| Returns | `returns` | view, create, edit, delete, approve, reject, export, print |
| Issues | `issues` | view, create, edit, delete, export, print |
| Transfers | `transfers` | view, create, edit, delete, approve, reject, export, print |
| Reservations | `reservations` | view, create, edit, delete |
| Settings gear (opens Store settings) | `settings` | view, edit |
| Item Types (only the portal admin changes them) | `item_types` | view |
| Units of Measure | `uoms` | view, create, edit, delete |
| Categories | `categories` | view, create, edit, delete |
| Stores | `warehouses` | view, create, edit, delete |
| Issue Types (fixed; only the portal admin renames one) | `issue_types` | view |

Features (sub-tabs, sections, extra actions):

| Tab | Feature | Kind | Label | Hint |
|---|---|---|---|---|
| `items` | `plant_data` | section | Plant data (MRP per plant) | The per-plant MRP block of an item (MRP type, procurement type, reorder point, lot size per plant):… |
| `items` | `vendor_suggestions` | section | Who can supply this item | The vendor suggestions block of an item: preferred vendor, vendor catalog prices and the last PO ra… |
| `items` | `stock_values` | sensitive | Stock value & rates | Money in Store (stock is valued at the PO rate): weighted average and last receipt rate of items, u… |
| `stock` | `as_of` | section | Stock on a date | The 'Stock on a date' report (opening, receipts, issues, closing per item and store for a period): … |
| `stock` | `batches` | subtab | Batches tab | The Batches page (Inventory › Batches): batches by heat no. with their mill TC, stock per batch and… |
| `stock` | `serials` | subtab | Serial Nos. tab | The Serial Nos. page (Inventory › Serial Nos.): every unit of a serialised item and its history. |
| `stock` | `reorder` | subtab | Reorder tab | The Reorder page (Inventory › Reorder): items at or below their reorder point, net of what is on or… |
| `issues` | `job_work` | subtab | Job work (subcontracting) | The Job Work page: challans at vendors, stock with vendors and the GST ITC-04 report; create = send… |
| `issues` | `job_work_receipts` | action | Receive processed items (job work receipt) | See job work receipts and receive the processed item back from the job worker (challan material is … |
| `adjustments` | `approver` | picker | Name the approving Store Manager | Carries the 'Send stock adjustments to' Assign-to rule: which Store Managers this role may name as … |
| `adjustments` | `cycle_count` | subtab | Physical Count tab | The Physical Count page (Inventory › Physical Count): see counts, start a count (freezes the items)… |
| `adjustments` | `quarantine_clear` | action | Clear blocked stock | Clear blocked (quarantine) stock: scrap it, record it as returned to the vendor, or release it to u… |
| `adjustments` | `batch_status` | action | Block / release a batch | Change a batch's status (block or release a batch, e.g. after a failed test). |
| `transfers` | `dispatch` | action | Dispatch a transfer | Dispatch an approved store-to-store transfer (vehicle, transporter, e-way bill) — the stock goes in… |
| `transfers` | `receive` | action | Receive a transfer | Receive an in-transit transfer at the destination store (into the bins picked there). |
| `transfers` | `bin_moves` | action | Bin-to-bin moves (put-away) | Move stock between bins of the same store (put-away after receipt, re-slotting) from the Bin Stock … |
| `grn` | `inspection` | action | Quality inspection decision | Complete the inspection of a GRN (accepted / rejected split per line, rejected serials) — accepted … |
| `grn` | `return_to_vendor` | action | Return to vendor | See the returns to vendor of a GRN and send goods back to the vendor (leaves stock at the PO rate, … |
| `grn` | `reverse` | action | Reverse a GRN | Undo a GRN entered by mistake: its stock is taken back out and the PO opens again. |
| `grn` | `mill_tc` | action | Upload mill test certificates | Attach the mill test certificate (TC) to a received batch. |
| `grn` | `before_po` | subtab | Before PO tab | The Before PO page (Inward › Before PO): goods that arrived before their PO, held out of stock unti… |

## Quality (`quality`)

| Tab | Tab id | Actions |
|---|---|---|
| Dashboard | `dashboard` | view |
| My Inspections | `my_inspections` | view, edit |
| Inspection Lots | `inspection_lots` | view, create, edit, delete, approve, print |
| NCR | `ncr` | view, create, edit, delete, approve, reject, export, print |
| Inspection Plans | `inspection_plans` | view, create, edit, delete, submit, approve, cancel |
| Masters | `masters` | view, create, edit |
| In-process | `in_process_inspection` | view, create, edit, delete, approve |
| RRV Final Inspections | `final_inspection` | view, create, edit, delete, approve, print |
| First Article | `first_article` | view, create, edit, approve, print |
| Inspection Calls | `inspection_calls` | view, create, edit, approve, print |
| Standards | `standards` | view, create, edit, delete |
| CAPA | `capa` | view, create, edit, approve |
| Complaints | `complaints` | view, create, edit, approve |
| Supplier Quality | `supplier_quality` | view, create, edit, approve |
| Documents | `documents` | view, create, edit, delete |
| Reports | `reports` | view, export, print |
| Quality Settings | `settings` | view, edit |

Features (sub-tabs, sections, extra actions):

| Tab | Feature | Kind | Label | Hint |
|---|---|---|---|---|
| `ncr` | `disposition` | action | Disposition | Propose a disposition (submit — a Quality engineer / head) and sign / reject a pending disposition … |
| `ncr` | `action_verify` | action | Action & verification | Record that the disposition action was carried out and verify the NCR (a Quality engineer / head). |
| `ncr` | `closure` | action | Close & cancel | Close an NCR with its cost of non-quality (approve) and cancel an NCR (cancel) — a Quality head. |
| `ncr` | `costs` | sensitive | Cost of non-quality | The NCR's estimated value and material / rework / other cost of non-quality. Without it the amounts… |
| `inspection_lots` | `results` | action | Inspection results | Record results characteristic by characteristic (edit) and submit them for the usage decision (subm… |
| `inspection_lots` | `usage_decision` | action | Usage decision | Take the usage decision on a lot (accept / reject / partial / deviation) — releases or blocks the s… |
| `inspection_lots` | `assign` | picker | Assign inspector | Pick the inspector of a lot: when raising a manual lot (create) and assign / reassign it later (edi… |
| `inspection_lots` | `photos` | section | Photos | The lot's photo evidence: see, add (create) and remove (delete) photos. |
| `capa` | `owner` | picker | CAPA owner | The owner (champion) of a CAPA: pick one on a new CAPA (create) and change it (edit). |
| `capa` | `team` | section | D1 — Team | The 8D team block: see and change the CAPA team. |
| `capa` | `actions` | section | D5 / D7 — Actions | Corrective / preventive actions: add an action (create) and cancel one (cancel). The action owner m… |
| `capa` | `effectiveness` | action | D8 — Effectiveness & closure | Record the D8 effectiveness verdict (closes or reopens the 8D) and reopen a closed CAPA — a Quality… |
| `first_article` | `decision` | action | First-article decision | Approve or reject a first article — releases the item / revision / vendor for regular supply. |
| `masters` | `calibration` | subtab | Gauges tab | Shows the Gauges tab (next to Masters) with each gauge's calibration history, and lets the role rec… |
| `complaints` | `owner` | picker | Complaint owner | The owner investigating a customer complaint: set on a new complaint (create), on edit or when star… |
| `complaints` | `costs` | sensitive | Cost of the complaint | Replacement / travel / rework / other cost and the total of a customer complaint. Editing the costs… |
| `supplier_quality` | `audits` | subtab | Vendor audits | The Vendor audits sub-tab of Supplier Quality: see it, schedule an audit with its auditor (create) … |

## Project Management (`projects`)

| Tab | Tab id | Actions |
|---|---|---|
| Dashboard | `dashboard` | view |
| All Projects | `all_projects` | view, create, edit, delete, export, print, import |
| Department Board | `department_board` | view |
| Department work (milestone heads) | `department_work` | view, edit |
| My Tasks | `my_tasks` | view, edit |
| Overview | `overview` | view, edit |
| Milestone accept / reject (WBS) | `milestones` | view, create, edit, delete |
| Documents | `documents` | view, create, edit, delete |
| History | `project_history` | view |

Features (sub-tabs, sections, extra actions):

| Tab | Feature | Kind | Label | Hint |
|---|---|---|---|---|
| `all_projects` | `technical_specs` | subtab | Technical specs & operator | The Technical Specs tab of a machine: operator details, software version, options and engineering n… |
| `all_projects` | `client_contacts` | section | Client & site contacts | The Client & Site block of a machine's Overview: customer contact names, phones, e-mails, GST and s… |
| `all_projects` | `warranty` | section | Warranty & AMC | The Warranty & AMC block and the warranty status tile of a machine (warranty dates, terms, extended… |
| `all_projects` | `service_history` | subtab | Maintenance history | The Maintenance History tab of a machine: the service requests raised on it (opening one still need… |
| `all_projects` | `production` | subtab | Production work orders | The Production tab of a machine: the production work orders that built it. |
| `all_projects` | `documents` | subtab | Uploaded documents | Uploaded files on a machine (Documents tab): see / open, upload, change who a private file is share… |
| `all_projects` | `letters` | action | Delivery letters & certificates | Created documents on a machine (cover letter, delivery confirmation, guarantee certificate): see, c… |
| `all_projects` | `audit_trail` | subtab | Audit trail | The Audit Trail tab of a machine: who registered, edited, approved or uploaded what, and when. |
| `all_projects` | `store_issues` | subtab | Store Issues | The Store Issues list on a machine: material issued to it, to its service requests or to its projec… |
| `all_projects` | `purchases` | subtab | Purchases | The Purchases list on a machine: requisitions, purchase orders and goods receipts of its project (P… |
| `all_projects` | `task_history` | subtab | Tasks | The Tasks list on a machine: every task of the project it was built under. |
| `project_history` | `store_issues` | subtab | Store Issues | The Store Issues list on a project's History tab: material issued to the project. |
| `project_history` | `purchases` | subtab | Purchases | The Purchases list on a project's History tab: requisitions, purchase orders and goods receipts cha… |
| `project_history` | `task_history` | subtab | Tasks | The Tasks list on a project's History tab: every task of the project, open ones first. |
| `overview` | `milestones` | subtab | Milestones | The Milestones sub-tab of a project: see the plan; add, edit and delete milestones on projects insi… |
| `overview` | `milestone_status` | action | Achieve, reopen & cancel milestones | Approve = Mark achieved, Edit = Reopen an achieved milestone, Cancel = cancel an open one (also lim… |
| `overview` | `tasks` | action | Tasks in a milestone | Create tasks inside a milestone, edit them (incl. status) and remove them (also limited to the mile… |
| `overview` | `task_checklist` | subtab | Task › Checklist | The Checklist tab of a task: see it, add items, tick / untick (Edit) and remove items. |
| `overview` | `task_files` | subtab | Task › Files | The Files tab of a task: see the list, attach (Create), remove (Delete — uploader only) and downloa… |
| `overview` | `task_comments` | subtab | Task › Comments | The Comments tab of a task: read the remarks and post new ones. |
| `overview` | `task_log` | subtab | Task › Activity Log | The Activity Log tab of a task: everything that happened to it (created, edited, status changes). |
| `overview` | `units` | subtab | Units tab | The Units tab of a project: one row per vehicle / lot (or one 'Whole project' row) with what each d… |

## Finance & Accounting (`accounts`)

| Tab | Tab id | Actions |
|---|---|---|
| Company & FY | `company_fy` | view |
| Account Groups | `account_groups` | view, create, edit, delete |
| Ledgers | `ledgers` | view, create, edit, delete, export, import |
| Ledger Settings | `ledger_settings` | view, edit |
| GST Rates | `gst_rates` | view, create, edit, delete |
| Bank & Cash | `bank_cash_accounts` | view, create, edit, delete |
| Vendors | `vendors` | view, create, edit, delete, export, import |
| Internal Orders | `internal_orders` | view, create, edit, delete |
| Opening Balances | `opening_balances` | view, edit, import |
| Finance Settings | `settings` | view, edit |
| Currencies & FX | `currencies` | view, create, edit, approve, export |
| Journal Vouchers | `journal_vouchers` | view, create, edit, delete, submit, approve, reject, cancel, export, print |
| Day Book | `day_book` | view, export, print |
| Ledger Statement | `ledger_statement` | view, export, print |
| Period Close | `period_close` | view, edit, approve |
| Purchase Invoices | `purchase_invoices` | view, create, edit, delete, submit, approve, reject, cancel, export, print |
| Debit Notes | `debit_notes` | view, create, edit, delete, submit, approve, reject, cancel, export, print |
| Sales Invoices | `sales_invoices` | view, create, edit, delete, submit, approve, reject, cancel, export, print |
| Credit Notes | `credit_notes` | view, create, edit, delete, submit, approve, reject, cancel, export, print |
| Payments & Receipts | `payments` | view, create, edit, delete, approve, reject, export, print |
| Payment Runs | `payment_runs` | view, create, edit, delete, submit, approve, reject, cancel, export, print |
| Bank / Cash Book | `bank_book` | view, export, print |
| Reconciliation (BRS) | `reconciliation` | view, create, edit, delete, export |
| Liquidity Forecast | `liquidity` | view, create, edit, delete, export, print |
| Guarantees & EMD | `guarantees` | view, create, edit, delete, submit, approve, reject, cancel, export, print |
| GST Registers & Returns | `gst` | view, edit, export, print |
| Receivables & Payables | `outstanding` | view, export, print |
| Collections & Dunning | `collections` | view, create, edit, export, print |
| Disputes | `disputes` | view, create, edit, export |
| Credit Management | `credit_management` | view, approve, export |
| Inventory | `inventory` | view, edit, export, print |
| Asset Register | `fixed_assets` | view, create, edit, delete, export |
| Depreciation | `depreciation` | view, approve, export |
| Tax Depreciation & Deferred Tax | `tax_depreciation` | view, edit, export |
| Financial Reports | `financial_reports` | view, export, print |
| Year-end Close | `year_end_close` | view, approve |
| Cost Estimates | `product_costing` | view, create, edit, delete, approve, export, print |
| Profit Centres | `profit_centers` | view, create, edit, delete |
| Profitability | `profitability` | view, export, print |
| Planning | `co_planning` | view, create, edit, delete, approve, export, import |
| Activity Rates | `activity_rates` | view, create, edit, delete |
| Allocations | `allocations` | view, create, edit, delete, approve |
| Overhead | `overhead` | view, create, edit, delete, approve |

Features (sub-tabs, sections, extra actions):

| Tab | Feature | Kind | Label | Hint |
|---|---|---|---|---|
| `journal_vouchers` | `reversal` | action | Reverse posted journals | Reverse a posted journal with a reason (a mirror entry is posted). |
| `journal_vouchers` | `change_history` | section | Change history | The change log of a posted voucher (narration / remark edits, posting and reversal events) on the v… |
| `journal_vouchers` | `proof` | section | Supporting documents | Files behind a manual journal (working, approval mail): see / open them, upload, and delete your ow… |
| `purchase_invoices` | `variance_approval` | action | Approve 3-way-match variance | Accept a price / quantity difference between the PO, GRN and vendor invoice so the invoice can be p… |
| `purchase_invoices` | `settlements` | section | Payments against the invoice | The payments, advances and debit notes settled against a purchase invoice. |
| `purchase_invoices` | `proof` | section | Supporting documents | Files behind a purchase invoice (the vendor's bill): see / open them, upload, and delete your own w… |
| `debit_notes` | `proof` | section | Supporting documents | Files behind a debit note (vendor's note, rejection report): see / open them, upload, and delete yo… |
| `sales_invoices` | `bill_from_so` | action | Bill from sales order | See the sales orders due for billing and raise an invoice from a billing milestone / dispatch. |
| `sales_invoices` | `e_invoice` | action | E-invoice details | Record the e-invoice IRN, acknowledgement and e-way bill details on a sales invoice. |
| `sales_invoices` | `settlements` | section | Receipts against the invoice | The receipts, advances and credit notes settled against a sales invoice. |
| `sales_invoices` | `proof` | section | Supporting documents | Files behind a sales invoice (customer PO, signed delivery copy): see / open them, upload, and dele… |
| `sales_invoices` | `billing_due` | subtab | Billing Due tab | The Billing Due sub-tab of Finance › Sales: historic sales-order billing milestones waiting for an … |
| `credit_notes` | `proof` | section | Supporting documents | Files behind a credit note (customer's debit note, return proof): see / open them, upload, and dele… |
| `payments` | `allocation` | action | Allocate payments to bills | Knock an on-account payment / advance off against open invoices, or undo an allocation. |
| `payments` | `write_offs` | action | Write-offs & short payments | Write off a small balance or record a short-payment deduction (TDS, bank charges, discount), and ca… |
| `payments` | `cancellation` | action | Cancel payment vouchers | Cancel a posted payment / receipt / contra voucher with a reason (its GL entry is reversed). |
| `payments` | `proof` | section | Supporting documents | Files behind a payment or receipt voucher (bill, bank advice / UTR): see / open them, upload, and d… |
| `payments` | `advances` | subtab | Advances & write-offs page | The Advances & write-offs page (button on Finance › Payments): open advances to adjust and the writ… |
| `payment_runs` | `execution` | action | Execute payment runs | Execute an approved payment run: post the payment vouchers for every line. |
| `payment_runs` | `bank_file` | action | Download bank payment file | Download the bank upload file (beneficiary account numbers and amounts) of a payment run. |
| `vendors` | `bank_details` | section | Vendor bank details | See, enter and change a vendor's bank name, account number, IFSC and account holder. Changing them … |
| `reconciliation` | `bank_statements` | section | Bank statement import | The imported bank statement lines of a reconciliation: import a statement file, see its lines and r… |
| `reconciliation` | `book_statement_lines` | action | Book from statement | Post a voucher straight from an unmatched statement line (bank charges, interest, direct credits). |
| `reconciliation` | `completion` | action | Complete reconciliation | Lock a balanced BRS as the record for its statement date. |
| `guarantees` | `lifecycle` | action | Issue, extend & release | Mark an approved instrument as issued by the bank, extend its validity, or release / close it. |
| `guarantees` | `bank_postings` | action | Margin money & commission | Post the margin money / deposit payment and book the bank's commission (both create accounting entr… |
| `guarantees` | `invocation` | action | Record invocation | Record that the beneficiary invoked a guarantee (the claim is booked against us / in our favour). |
| `guarantees` | `instrument_copy` | section | Instrument copy | Open and upload the scanned copy of the guarantee / LC / EMD instrument. |
| `fixed_assets` | `capitalisation` | subtab | Capitalisation | The Capitalisation sub-tab: invoice lines and internal orders waiting to become assets, and capital… |
| `fixed_assets` | `retirements` | subtab | Retirements | The Retirements sub-tab: retire (sell / scrap) all or part of an asset and see past retirements. |
| `fixed_assets` | `asset_reconciliation` | subtab | Asset reconciliation | The Reconciliation sub-tab: asset register vs the fixed-asset ledgers. |
| `depreciation` | `reversal` | action | Reverse depreciation runs | Reverse a posted monthly depreciation run (its journal is reversed). |
| `gst` | `gstr1` | subtab | GSTR-1 | The GSTR-1 sub-tab: outward supplies working figures for a return period. |
| `gst` | `gstr3b` | subtab | GSTR-3B | The GSTR-3B sub-tab: summary return working figures for a return period. |
| `gst` | `itc_setoff` | subtab | ITC set-off | The ITC Set-off sub-tab: preview the monthly input-credit set-off and post it. |
| `currencies` | `exchange_rates` | action | Exchange rates | Record a new exchange rate for a currency (used to convert foreign-currency invoices and payments). |
| `currencies` | `revaluation` | subtab | FX revaluation | The Revaluation sub-tab: preview, post and cancel month-end revaluation of open foreign-currency it… |
| `inventory` | `purchase_sales_impact` | subtab | Purchase / sales impact | The Purchase / Sales Impact sub-tab: how purchases and sales moved the stock value in a period. |
| `inventory` | `closing_stock` | subtab | Closing stock | The Closing Stock sub-tab: create a month-end valuation, adjust its lines, post and cancel it. |
| `outstanding` | `receivables` | subtab | Receivables (customers) | Customer outstanding, open bills and customer statements. |
| `outstanding` | `payables` | subtab | Payables (vendors) | Vendor outstanding, open bills and vendor statements. |
| `outstanding` | `msme_dues` | subtab | MSME dues | The MSME Dues page: MSME vendor bills nearing / past the 45-day limit and the section 43B(h) disall… |
| `collections` | `dunning` | action | Dunning & reminder letters | Run dunning, see / print / edit (Word) the reminder letters and cancel a letter. |
| `disputes` | `resolution` | action | Resolve disputes | Close a dispute with its outcome (accepted, credit note, rejected …). |
| `product_costing` | `order_variance` | subtab | Order variance | The Order Variance sub-tab: plan vs actual cost per work order. (Production › BOM viewers keep seei… |
| `product_costing` | `price_history` | section | Standard price history | The history of released standard prices of an item on a cost estimate. |
| `profit_centers` | `pl_report` | subtab | Profit centre P&L | The Profit Centre P&L sub-tab and its line-item drill-down. (Financial Reports viewers keep seeing … |
| `profit_centers` | `assignment` | action | Assign & re-derive | Assign cost centres / products to profit centres and re-derive the profit centre on posted entries. |
| `profitability` | `line_items` | section | Line-item drill-down | Open the individual revenue / cost postings behind a contribution-margin figure. |
| `co_planning` | `plan_vs_actual` | subtab | Plan vs actual | The Plan vs Actual sub-tab: planned vs posted cost per cost centre and ledger. |
| `allocations` | `reversal` | action | Reverse allocation runs | Reverse a posted assessment / distribution run. |
| `overhead` | `reversal` | action | Reverse overhead runs | Reverse a posted overhead (costing sheet) run. |

## HR & Admin (`hr`)

| Tab | Tab id | Actions |
|---|---|---|
| Dashboard | `dashboard` | view |
| My HR (self-service) | `me` | view, create, edit |
| Approvals | `approvals` | view, approve, reject |
| Employees | `employees` | view, create, edit, delete |
| Org Chart | `org_chart` | view, edit, export |
| Lifecycle | `lifecycle` | view, create, edit, delete, approve |
| Leave | `leave` | view, create, edit, delete, approve, reject, export |
| Attendance | `attendance` | view, create, edit, delete, export, import |
| Holidays | `holidays` | view, create, edit, delete |
| Assets | `assets` | view, create, edit, delete |
| Visitors | `visitors` | view, create, edit, delete |
| Travel | `travel` | view, create, edit, delete, approve, reject |
| Safety | `safety` | view, create, edit, delete, approve, export, print |
| Reports | `reports` | view, export, print |
| Masters | `masters` | view, create, edit, delete |
| Settings | `settings` | view, edit |

Features (sub-tabs, sections, extra actions):

| Tab | Feature | Kind | Label | Hint |
|---|---|---|---|---|
| `employees` | `personal` | section | Personal details & contact | Gender, date of birth, blood group, marital status, personal email / phone, addresses and emergency… |
| `employees` | `statutory_ids` | sensitive | Statutory IDs (PAN, Aadhaar, UAN, ESIC) | PAN, the last 4 digits of Aadhaar, UAN (PF) and ESIC number. Without 'view' they are blanked in eve… |
| `employees` | `hr_notes` | section | HR remarks | The internal HR remarks on an employee record (never shown to the employee). Without it they are hi… |
| `employees` | `assignment` | subtab | Assignment history | The dated org-assignment history (department, designation, grade, plant, cost center, manager): see… |
| `employees` | `documents` | subtab | Documents | Employee documents (joining papers, statutory and identity copies): list, upload, verify / reject, … |
| `employees` | `lifecycle` | subtab | Lifecycle sub-tab | The employee's joining / confirmation / transfer / exit events on the employee record. |
| `employees` | `leave` | subtab | Leave sub-tab | The employee's leave balances and requests on the employee record. |
| `employees` | `attendance` | subtab | Attendance sub-tab | The employee's monthly attendance calendar on the employee record. |
| `employees` | `assets` | subtab | Assets sub-tab | Company assets issued to / returned by the employee, on the employee record. |
| `employees` | `history` | section | History | Every change to the employee record (who changed what, from what to what, when), plus lifecycle eve… |
| `leave` | `balance_admin` | action | Allot & adjust leave balances | Yearly allotment of leave balances (create) and manual credit / debit adjustments of one balance (e… |
| `attendance` | `roster` | subtab | Shift roster | The shift roster grid: see it, set shifts / weekly offs and generate from a pattern (edit), import … |
| `attendance` | `punches` | subtab | Biometric punches | Raw biometric punch log: see punches, import a punch file and evaluate punches into attendance (imp… |
| `attendance` | `periods` | subtab | Payroll periods | Lock a month's attendance for the ADP payroll cut-off (create), unlock it (cancel — Directors only,… |
| `attendance` | `time_evaluation` | subtab | Time evaluation page | The Time evaluation & overtime page (link on Attendance): worked hours per employee and month and t… |
| `travel` | `complete_trip` | action | Mark trip completed | Close an approved travel request once the trip is over. |
| `visitors` | `gate_desk` | action | Gate check-in / check-out | Check a visitor in at the gate (ID verified, pass issued) and check them out when they leave. |
| `safety` | `investigation` | picker | Investigation | Carries only the 'Investigation lead' assign-to rule: who this role may make the lead when starting… |
| `safety` | `capa` | action | CAPA actions | Add, change and cancel corrective / preventive actions on an incident. The incident's investigation… |
| `safety` | `statutory` | section | Statutory reporting (Form 18) | The statutory block of an incident (reportable flag, Form 18 / authority intimation details): see i… |
| `lifecycle` | `checklist` | action | Manage checklist items | Add, change (owner, due date, status) and remove checklist items on a lifecycle event as HR. A task… |

