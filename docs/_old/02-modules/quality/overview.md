---
doc_id: ERP-MOD-QUA-001
title: Quality: module overview (live slice: incoming inspection)
category: Module
status: Draft
version: 1.0
owner: Vineet Sharma (Project Lead)
audience: Quality engineers, Store users, Procurement, developers, auditors
last_verified: 2026-11-26
review_cycle: Monthly
---

# Quality: module overview

## 1. Purpose and place in the core flow
Quality checks purchased material before the plant uses it. In the core business flow (... BOM > Store/Purchase > Production > **QC** > Dispatch ...) it sits behind goods receipt: an item flagged Quality check on receipt lands in Quality stock instead of Free stock, an inspection lot is opened, an inspector records results against a checklist, and a usage decision releases the quantity to Free stock or holds it in Blocked stock.

**What is live.** By owner decision on 2026-11-06 only the incoming-inspection slice is live ("store se quality alag"). One list controls it in code: `frontend/src/components/quality/qualityLive.ts` (`LIVE_QUALITY_PATHS`). The navigation and a guard in `frontend/src/app/dashboard/quality/layout.tsx` both read it. A hidden page opened by its address shows "Not live yet - This part of Quality is not live yet - use Incoming Inspection" and a button Go to Incoming Inspection.

| Status | Part of Quality |
|---|---|
| Live | Dashboard, My Inspections, Incoming Inspection (lot list, new lot, lot detail), Masters (inspection characteristics, defect codes, disposition codes, sampling), Reports (Defect Pareto), Settings gear (settings, the Inspection agencies list, Quality roles) |
| Not live (hidden, code kept) | NCR, Inspection Plans, Gauges, In-process, First Article, Inspection Calls, RRV Final Inspections, CAPA, Complaints, Supplier Quality, Standards, Documents |

Not-live parts are described in this document only where a live part touches them, and only as "not live". Nothing in the not-live list is a shipped feature. Important: the hiding is in the web screens. The matching server routes still exist and answer to users who hold the grants (verify: whether the server should also refuse them; see Open points).

## 2. Screens (live)
Tab names are as shown in `QualityNav.tsx`; Role editor names are in [permissions](../../12-reference/permissions.md#quality-quality).

| Tab | Role editor tab | What it shows |
|---|---|---|
| Dashboard | Dashboard | Six count cards: Lots waiting, In inspection, Lots waiting too long, Decided this month, Rejected qty (this month), Rejection rate (this month). Each card opens Incoming Inspection already filtered |
| My Inspections | My Inspections | Open lots assigned to you plus unassigned open lots anyone who inspects may pick up |
| Incoming Inspection | Inspection Lots | Register of all lots with filters; New lot; lot page with checklist, results, usage decision, photos, documents |
| Masters | Masters | Inspection characteristics, Defect codes, Disposition codes, Sampling (ISO 2859-1) with a sample size calculator. Gauges tab only with Masters > Gauges tab feature (not live) |
| Reports | Reports | Quality Reports: Defect Pareto by item and period |
| Gear icon | Quality Settings | Quality Settings: rules, numbering, thresholds, KPI targets, sampling defaults; Master lists (Inspection agencies is the live list); Quality roles (Grant Quality Role) |

## 3. Roles and grants
The matrix tick decides. Key grants of Inspection Lots (see [permissions](../../12-reference/permissions.md)):
- **Edit** or My Inspections > Edit: start a lot, attach checklist, set sampling state, enter results; My Inspections > Edit applies only to lots assigned to you or not yet assigned.
- Feature **Inspection results** (edit, submit), **Assign inspector** (picker), **Photos**, **Usage decision** (approve).
- **Usage decision > Approve** is required to make the decision. It inherits Inspection Lots > Approve for a role that never customised the feature.
- Accepting with deviation needs a different person from the one who recorded the results, and a deviation reference.
- Print on Inspection Lots opens the Excel inspection report; Documents section generates the Inspection report and Test certificate.
- Quality roles (Settings): a user can be granted a Quality role's matrix ticks from the Settings page (Grant Quality Role).
- Store users without Quality grants cannot start, decide or open a lot (tested in `test_quality_incoming_live.py`); the GRN shows the lot status to Store read-only.

## 4. Approvals
There is no approval document in the live slice. The usage decision is a controlled action (tick plus rules above). Deviation acceptance, and accepting part of a lot that has failures, need a deviation reference (Design or customer concession number), the Usage decision > Approve tick, and a person other than the one who recorded the results. A lot with a failed critical characteristic can never be accepted, in full or in part: it must be rejected. The NCR disposition approval workflow belongs to NCR, which is not live.

## 5. Numbering and settings
Lots are numbered `<prefix>-YYYY-NNNN`, default prefix `IL`. Other prefixes (NCR, FAI, IC, CAPA, COMP, VA) exist in settings for parts that are not live. All values live in Quality Settings (`services/settings.py`); changes are audit-logged. Live-relevant settings: Lot waiting alert after (days, default 2), First article before accepting a new item / vendor / drawing revision (default Off), Raise a non-conformance report (NCR) when a lot is rejected or accepted with deviation (default **Off**), sampling switching (Reduced after 10 accepted lots, Tightened to normal after 5), Skip-lot settings, default sampling (AQL 1.0, level II, state Normal). With the NCR setting Off, rejected quantity still moves to Blocked stock and the lot decision is the record.

Default checklist: the ISO format F/STR/01 "Incoming Inspection Standard", created in code the first time a lot needs it, six pass/fail checks (Grade as per MTC, Qty, Weight, Shape, Dimension, Appearance), sample of 5, zero defects accepted; a Tightened lot doubles the sample. An item's own approved incoming plan wins over it.

## 6. Dependencies
Store (Quality stock, Blocked stock, Free stock, item flags Quality check on receipt and Test certificate required, ledger), Procurement (GRN and Before-PO receipts create lots; the decision writes accepted and rejected quantity back to the GRN line), Store Material Return (job-work receipt lots), Production (output lots, upcoming), Finance and Projects (dispatch release rule 8 calls Quality from the Store issue, see [Store](../store/overview.md)).

## 7. Known limits
- Only incoming inspection (GRN and Before-PO lots, manual lots) is live; the rest is hidden.
- Test certificate / MTC and photo evidence are per lot; there is no vendor-level approval flow in the live slice (Supplier Quality is not live, but a Blocked vendor still blocks lot acceptance for that item in code; verify whether any vendor can be Blocked while that screen is hidden).
- A lot with Quality stock cannot be cancelled; it must be decided (reject it if the material must not be used).
- A lot is not edited after the decision; corrections are a new lot.

## Open points
- verify: the server still answers not-live Quality routes (NCR, CAPA, plans and others) to users with grants; decide whether to gate them.
- verify: Role editor still lists the not-live tabs (NCR, Inspection Plans, In-process, ...), which conflicts with the owner rule of 2026-10-19 (no phantom modules in the Role editor) while they are hidden in the screens.

## Related documents
- [Requirements](requirements.md) · [Workflows](workflows.md) · [Inputs and outputs](io.md)
- [Store overview](../store/overview.md) · [Procurement overview](../p2p/overview.md)
- Reference: [API](../../12-reference/api/quality.md) · [Permissions](../../12-reference/permissions.md#quality-quality)
