---
doc_id: ERP-IO-QUA-001
title: Quality (incoming inspection): inputs and outputs
category: Input/Output
status: Draft
version: 1.0
owner: Vineet Sharma (Project Lead)
audience: Business users, analysts, developers, support
last_verified: 2026-11-26
review_cycle: Monthly
---

# Quality (incoming inspection): inputs and outputs

Live slice only (see the [overview](overview.md)). Not-live forms (NCR, CAPA, plans, gauges, complaints, calls, first article, standards) are not listed.

## 1. Inputs
### 1.1 Forms
| Form | Field | Type | Required | Validation / limits | Notes |
|---|---|---|---|---|---|
| New lot (manual) | Inspection type | Pick | Yes | Not Incoming, not First article; a role's visibility list may offer fewer | Types: Stock re-inspection, Sales return, In-process, Job work receipt, Final (production), Customer / third-party |
| | Item | Pick | Yes | Must be in the Item Master | |
| | Quantity | Number | Yes | Above zero | |
| | Store, Take from Free stock | Pick, tick | Store needed when taking from Free | Free stock must cover it | |
| | Batch, Vendor, Source reference, Remarks | Text | No | | |
| | Inspector | Pick | No | Needs Assign inspector grant; role's assign-to rule | |
| Lot: Sampling state | Normal, Tightened, Reduced | Pick | | One of the three | |
| Lot: Results | Per characteristic: measured values or defective units, defect code, remarks | Numbers, pick | Yes for every characteristic before submit | Values not above sample size; defective units 0 to sample size; defect code for a failure | |
| Lot: Test certificate / MTC | Received, number | Tick, text | Number needed to mark received | | Blocks acceptance when required and missing |
| Lot: Usage decision | Decision, accepted and rejected quantity (partial), deviation reference, remarks | Pick, numbers, text | Decision | Partial: both above zero, sum equals lot quantity; deviation reference where rules need it | |
| Lot: Cancel | Reason | Text | Yes | Manual lot, no stock | |
| Masters | Inspection characteristic (code, name, type, unit, method, classification, description), Defect code, Disposition code | | Code and name | Standard F/STR/01 characteristics protected | |
| Settings | Rules, numbering prefixes, thresholds, KPI targets, sampling defaults | Choice, text, numbers | | Prefix 1 to 10 letters or digits; numbers within min and max; weights total 100% | A bad value saves nothing |
| Settings: Master lists | Inspection agencies (RITES, RDSO, Customer, Other by default), add value | Text | Label | | Only this list is live |
| Settings: Quality roles | Grant Quality Role (user and role) | Pick | Yes | Adds the role's matrix grants to the user | |

### 1.2 Imports
None in the live slice.

### 1.3 Uploads
| Upload | Allowed | Size | Stored in | Who can view |
|---|---|---|---|---|
| Lot photos | Images (verify: types) | verify: limit | verify: SharePoint folder | Users with Inspection Lots > Photos view and lot scope |
| Test certificate (document) | verify | | | |

## 2. Outputs
### 2.1 Documents (Word first; PDF secondary)
| Document | Built from | Numbering | Who can generate / edit |
|---|---|---|---|
| Inspection report | A lot: results per characteristic, decision, NCRs, company letterhead | Lot number | Inspection Lots print. verify: Word or PDF |
| Test certificate | Accepted quantity of a lot | Lot number | verify |
| Excel inspection report | A lot, in the F/STR/01 layout, with the results; text that looks like a formula is kept as text | Lot number | Inspection Lots > Print |

### 2.2 Reports and exports
| Report / export | Columns | Filters | Permission |
|---|---|---|---|
| Dashboard cards | Lots waiting, In inspection, Lots waiting too long, Decided this month, Rejected qty (this month), Rejection rate (this month) | Click a card to filter the lot list | Dashboard view |
| Incoming Inspection list | Lot number, item, source, vendor, status, decision | Status, search, card view | Inspection Lots view |
| Quality Reports: Defect Pareto | Defect code counts by item and period | Item, period | Reports view |

### 2.3 Notifications and emails
| Trigger | Recipient | Channel | Content |
|---|---|---|---|
| New lot | Assigned inspector or lot editors | Bell | Lot, quantity, item, source; "Open it from My Inspections" |
| No checklist | Quality engineers | Bell and Teams | How to fix: ask a Quality head, then press Attach checklist |
| Lot waiting too long | Quality engineers | Teams and bell | Daily 09:45 job `quality_reminders` |

## 3. Data flow
```mermaid
flowchart LR
  R[GRN / Before PO / manual lot] --> LOT[Inspection lot]
  LOT --> RES[Results + decision]
  RES --> ST[Store ledger: Quality to Free or Blocked]
  RES --> GRN[GRN line accepted / rejected]
  RES --> OUT[Report, certificate, dashboard]
```
Figure 1: A lot receives stock from Store and returns the decision to Store and to the GRN.

## Open points
- verify: photo and certificate upload types, size and storage folder.
- verify: format (Word or PDF) of Inspection report and Test certificate.

## Related documents
- [Overview](overview.md) · [Requirements](requirements.md) · [Workflows](workflows.md)
- [API reference](../../12-reference/api/quality.md) · [Permissions](../../12-reference/permissions.md#quality-quality) · [Store inputs and outputs](../store/io.md)
