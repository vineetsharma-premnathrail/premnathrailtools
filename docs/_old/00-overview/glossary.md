---
doc_id: ERP-OVR-004
title: Glossary
category: Overview
status: Draft
version: 1.0
owner: Vineet Sharma (Project Lead)
audience: Everyone who reads or writes portal documentation
last_verified: 2026-11-25
review_cycle: Quarterly
---

# Glossary

Terms and abbreviations used in the portal screens, code and documents. Screen names match the application. Items marked `verify:` were not confirmed in code.

## 1. Business and flow terms
| Term | Meaning |
|---|---|
| ERP | Enterprise resource planning: one system for the company's departments |
| Core business flow | Customer, BD, R&D, Design/EHP, BOM, Store/Purchase, Production, QC, Dispatch, Commissioning, Machine, Service, Finance |
| BD | Business development: the sales side, handled in CRM |
| CRM | Customer relationship management module: customers, inquiries, tenders, quotations |
| Customer organization | A company the business deals with; kept once in CRM |
| Inquiry | A customer's request for a product or quote |
| Tender | A formal bid process with its own stages (for example Bid Submitted, Awarded / Lost) |
| Quotation | Priced offer to a customer; goes through an approval workflow |
| Customer PO | The order the customer places; basis for a sales order |
| SO | Sales order: the confirmed order. A New Project order creates a project |
| Order category | New Project, Service or Rental: decides where an SO leads |
| R&D | Research and development: studies requirements, builds prototypes, prepares technical offers |
| TOR | Technical offer request: the customer requirement sent to R&D heads (the TOR document and number were removed on 2026-10-30; the term remains in screens and code) |
| Technical offer | R&D's written answer on how the requirement can be met |
| Prototype / Research | An R&D project type, separate from a customer project |
| Design | Drawings, BOM revisions, reviews, change notices |
| EHP / E/H/P | Electrical, Hydraulic and Pneumatic engineering disciplines (verify: exact expansion is used informally in plans) |
| BOM | Bill of materials: the list of parts and quantities to make a product |
| EBOM | Engineering BOM: the design's parts list |
| ECR | Engineering change request: a request to change a released design |
| ECN | Engineering change notice: the approved change that is released |
| RRV | Rail-road vehicle: the main product Premnath Rail Tools builds |
| Production | Building the RRV: builds, work orders, shop floor |
| QC / Quality | Quality control: inspection and release of material and product |
| Incoming inspection | Check of received material; the only live Quality slice |
| Inspection lot | A group of received items to be inspected |
| NCR | Non-conformance report: record of a defect and its disposition |
| CAPA | Corrective and preventive action |
| First article | First-piece inspection of a new part (verify: the Role editor tab is First Article) |
| Dispatch | Sending the finished machine to the customer |
| Commissioning | Setting the machine up and handing it over at the customer's site |
| Machine | A sold unit with serial, warranty and service history |
| Service | After-sales support |
| SR | Service request: a customer or field issue on a machine |
| AMC | Annual maintenance contract |
| CMC | Comprehensive maintenance contract |
| Warranty | Free-service period tracked on the machine |
| Service contract | AMC or CMC record, approved through the engine |

## 2. Purchase, store and inventory
| Term | Meaning |
|---|---|
| P2P | Procure to pay: the Procurement module (code key `p2p`) |
| PR | Purchase requisition (purchase request). Number format P2P-YYYY-NNNN |
| PR line | One item and quantity on a PR; the unit of work for buyers |
| Purpose (PR) | First question on a PR form (six values); decides Charged To |
| Charged To | Cost target of a PR line |
| Buyer | Person who buys; assigned per PR line by Item Master category |
| Purchase Desk | Role tick that lets a buyer see and work every PR |
| RFQ | Request for quotation sent to vendors |
| Award | Choice of vendor and quantity after RFQ quotes |
| PO | Purchase order sent to a vendor |
| Upload PO | Action on a PR that records the Tally PO number, PDF and prices, and builds the PO (no PO creation screen) |
| Tally | External accounting tool whose PO number is recorded on the portal PO |
| Vendor master | Shared list of vendors used by Procurement and Finance |
| GSTIN | A vendor's or company's GST registration number; unique per vendor in the model |
| MIS | Management information system report (M.I.S Report in Procurement) |
| GRN | Goods receipt note: record of material received into the store |
| Before PO / BPO | Receipt booked before a PO exists; stock is available at once |
| Quality check flag | Item flag: flagged items go to inspection, unflagged post straight to Free stock |
| Free stock | Stock that can be issued |
| Item Master | The list of items; every purchase and stock line carries its `store_item_id` |
| `store_item_id` | The Item Master id carried by PR, PO and GRN lines; items are never matched by name |
| Item code | Global number series 01, 02, 03 and onwards, never reused |
| Item type | Master class of an item; only the portal admin changes item types |
| Category | Item category; drives buyer assignment |
| UoM | Unit of measure |
| Store / Warehouse | A stocking location |
| Bin | Rack, shelf or bin inside a store |
| Batch | A lot of stock with a batch number |
| Serial No. | Unique number of one stock unit or machine |
| Movement | Any stock change recorded with date and reason |
| Issue | Material taken out of the store; posts at once with no approval |
| Issue type | Fixed reasons for an issue (renamed only by the portal admin) |
| Transfer | Stock moved between stores |
| Reservation | Stock held for a project or order |
| Adjustment | Stock correction after count |
| Return / RTV | Return to vendor |
| Reorder | Minimum-stock rule that triggers a buying need |
| Material request | Item and quantity request on a service request; the server splits store stock from PR need |
| 3-way match | Comparison of PO, GRN and vendor invoice before posting |

## 3. Finance
| Term | Meaning |
|---|---|
| Finance & Accounting | The module with ledgers, vouchers, invoices, payments, GST |
| GL | General ledger |
| Ledger | An account that collects postings |
| Account group | Heading under which ledgers are grouped |
| JV / Journal voucher | Manual accounting entry that needs approval |
| AP | Accounts payable: money the company owes vendors |
| AR | Accounts receivable: money customers owe |
| Purchase invoice | Vendor bill posted in Finance |
| Sales invoice | Bill raised to a customer |
| Debit note / Credit note | Documents that reduce a payable or receivable |
| Payment run | Batch payment proposal approved by Finance and Partner |
| GST | Goods and services tax (India) |
| GST rates | Rate master used on documents |
| e-invoice | Government invoice registration; Finance keeps the fields only (no generation) |
| TDS | Tax deducted at source; not used in the portal (owner decision) |
| IO | Internal order in Finance: a cost-collecting order. In documentation file names IO also means inputs and outputs |
| BRS | Bank reconciliation statement |
| FY | Financial year; voucher series restart each year |
| Period close | Locking an accounting month after approval |
| Year-end close | Closing a financial year |
| EMD | Earnest money deposit |
| Bank guarantee / LC | Bank instruments tracked under Guarantees & EMD |
| FX / Currency | Foreign currency and revaluation at month end |
| Depreciation | Periodic reduction of an asset's value |
| Costing | Product cost estimates and profit centre reports |
| Periodic inventory | Stock is valued by period, not per movement (owner decision) |
| Dunning | Reminder process for overdue receivables |

## 4. Access, approval and platform terms
| Term | Meaning |
|---|---|
| Module | A top-level area such as CRM or Store |
| Tab | A page within a module as shown in the Role editor |
| Feature | A sub-tab, section, action or sensitive switch inside a tab |
| Action | view, create, edit, delete, submit, approve, reject, cancel, export, print, import |
| Permission id | `module:tab:action`, for example `store:issues:view` |
| Tick | A permission box ticked in the Role & Permissions matrix; the tick alone decides authority |
| Role | A named bundle of ticks, scopes and notification choices |
| Extra permission | A grant given to one person on top of their roles |
| Wildcard grant | `module:*:*`; covers every tab, except Purchase Desk which needs an explicit tick |
| Data scope | Which records a person sees: own, own + assigned, department, plant, multiple plants, entire organization |
| Deny by default | Nothing is allowed unless granted |
| Admin | The portal administrator role; not an approver by being admin |
| Partner | Person marked `is_partner` in Company Info; top approval level |
| Department head | Head of a department record; heads approve and release |
| Reports to | Department link that defines the approval chain and task team |
| Approval engine | Central service that runs every approval |
| Workflow | The approval stages of one document type; starts OFF until an admin switches it on |
| Stage | One step of a workflow, with named approvers |
| Document type | A kind of document that needs approval, for example `crm.quotation` |
| My Approvals | Sidebar page for people named as approver |
| Delegation | An approver hands approval over for a period |
| Escalation | Automatic move of a late approval to the next level |
| Self-approval | A requester approving their own document, allowed only where the type says so |
| Assignee | Person a task or record is assigned to |
| Branch / Plant | A company location |
| Data access review | Campaign to confirm users still need their access |
| SoD | Segregation of duties: one person must not hold conflicting powers |
| Cockpit | Admin overview page |
| System Monitor | Admin page for job runs, errors and denied access |
| Audit log | Record of who did what and when |
| SSO | Single sign-on with a Microsoft work account |
| Entra ID | Microsoft's identity service (formerly Azure AD) |
| Graph | Microsoft Graph, the Microsoft 365 API used by the backend |
| SharePoint | Microsoft document storage used for business documents |
| Teams | Microsoft Teams, used for notifications and as an app tab |
| Notification channel | Bell, Teams or email, chosen per role and event |

## 5. Technical and document terms
| Term | Meaning |
|---|---|
| Record reference / signed ref | Signed token in a page URL in place of a raw id; an edited one shows Invalid link |
| `recordPath` / `useRecordId` | Frontend helpers that build and read record references |
| Managed document | A generated business document stored by the portal, opened as Word first |
| Save & Edit in Word | Primary button for a generated document; PDF is secondary |
| Idempotency-Key | Header that makes a repeated create call save only once |
| Draft banner | Notice on a create form that restores a saved draft |
| Optimistic lock | Check that stops one user overwriting another's change |
| Recycle Bin | Place where deleted records wait for restore or auto-purge |
| FormSheet | The popup form used for create and edit screens |
| ConfirmDialog / PromptDialog | Portal replacements for browser confirm and prompt dialogs |
| Select | Shared dropdown component used instead of native selects |
| FilterMenu | Single funnel button that holds list filters |
| Count chip | A count on a card or chip that filters the list when clicked |
| Knowledge Hub | CRM area for catalogues, demo videos, price lists and references |
| All Projects | Project Management list that includes current projects and the machine register |
| Lifecycle stage | Project stage such as Delivered, Closed or Cancelled |
| PEW | Project and machine serial series (for example PEW-78); numbers continue the old series and a typed value such as PEW-64A is accepted |
| Milestone / WBS | A planned project step with an owner; accept and reject by milestone heads |
| Modular monolith | One deployable application made of separate modules |
| Alembic / migration | Tool and files that change the database structure; one head, linear chain |
| Dokploy | Hosting tool that deploys the `main` branch to production |
| APScheduler | Library that runs scheduled jobs |
| ADR | Architecture decision record in `docs/11-decisions` |
| SRS / BRD / PRD | Software, business and product requirements documents |
| FR / NFR / BR | Functional requirement, non-functional requirement, business rule ids |

## Open points
- verify: exact expansion of EHP in business use; this glossary uses Electrical, Hydraulic and Pneumatic.
- verify: First article, Charged To values and Order category list against the module documents when they are written.
- Terms from module documents should be added here when new ones appear.

## Related documents
[project-overview.md](project-overview.md), [SRS.md](SRS.md), [stakeholders-and-roles.md](stakeholders-and-roles.md), [../12-reference/permissions.md](../12-reference/permissions.md).
