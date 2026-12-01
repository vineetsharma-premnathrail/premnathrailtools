---
doc_id: ERP-WF-HR-001
title: HR and Administration: business processes and workflows
category: Workflow
status: Draft
version: 1.0
owner: Vineet Sharma (Project Lead)
audience: Business users, analysts, developers, auditors
last_verified: 2026-11-25
review_cycle: Monthly
---

# HR and Administration: business processes and workflows

## 1. Process map
```mermaid
flowchart LR
  A[Employee record<br/>profile, documents, assignment] --> B[Lifecycle<br/>joining, move, exit]
  A --> C[Time<br/>roster, punches, attendance, leave]
  C --> D[Time evaluation<br/>worked hours, overtime]
  D --> E[Lock period]
  E --> F[(ADP payroll<br/>outside the portal)]
  A --> G[Travel and expense claims]
  G --> H[Finance<br/>journal and payment]
  C --> I[Statutory registers<br/>Form 12, 25, 14]
  A --> J[Safety incidents<br/>Form 18]
```
Figure 1: HR processes and the ADP and Finance boundaries. Text equivalent: the employee record feeds lifecycle, time, claims, registers and safety; time feeds time evaluation, the period lock and the ADP file; approved claims go to Finance.

Process list: 2.1 Employee record, 2.2 Worker without login, 2.3 Org assignment change, 2.4 Leave, 2.5 Attendance and correction, 2.6 Roster, 2.7 Biometric punches, 2.8 Time evaluation, overtime and payroll lock, 2.9 Travel and expense claim, 2.10 Safety incident, 2.11 Assets and visitors, 2.12 Statutory registers, 2.13 Lifecycle and exit.

All dates are IST. Approval steps run on the central approval engine (workflows start switched off; see [Approval types](../../12-reference/approval-types.md)).

## 2. Processes

### 2.1 Employee record, documents and masking
**Trigger:** a person joins or HR opens Employees. **Actors:** HR (Employees grants), the employee (My HR). **Result:** a complete, verified record.
```mermaid
flowchart TD
  A[Add or open record] --> B{Worker category and type}
  B --> C[Form shows required fields]
  C --> D{Save as draft?}
  D -- yes --> E[Draft, checks skipped]
  D -- no --> F[Server checks rules and age]
  F --> G[Record: Complete or Incomplete]
  G --> H[Upload documents]
  H --> I{HR verifies}
  I -- Verified --> J[Counts as received]
  I -- Rejected with remarks --> H
```
Figure 2: record completion. Text equivalent in the table.

| Step | Actor | Action | System response | Next |
|---|---|---|---|---|
| 1 | HR | Employees > open a person or **+ Add Employee** | Form sections: Workforce Information, Employment & Organisation, Contact & Personal Information, Portal Access, Contractor Details, Documents, Statutory & Compliance, Exit, HR Administration. Fields show and become required by category. | 2 |
| 2 | HR | Save, or save as draft | Rules enforced on the server. Age check on every save. Manager checked for self and loops. Sections the viewer cannot edit keep their stored values. | 3 |
| 3 | HR | Upload documents (type, expiry, confidentiality) | File to SharePoint, status Pending; identity and statutory types become HR Only | 4 |
| 4 | HR | Verify or reject | Status Verified or Rejected (remarks required); audit entry | Record status updates |
| 5 | Employee | My HR > Profile > Edit My Details | Only personal contact, blood group, marital status, addresses, emergency contact are saved; HR Only documents are not listed | – |

**States:** record status Draft, Incomplete, Complete (computed). Employment Status: onboarding, active, notice, exited (exited only through an Exit event). Probation: Not applicable, On probation, Confirmed.

**Exceptions (real messages):**
- Child under 14: "<name> is <age> years old. Children under 14 can't be employed in a factory ... Check the date of birth."
- 15 to 18 without clearance: "... They need a certificate of fitness from a certifying surgeon before shop-floor work ... Set Medical Clearance to Cleared with its date."
- Own record: "You can't change your own HR record here ... Ask another HR user."
- Rejecting a document without remarks: "Say why the document is rejected (e.g. 'blurred scan', 'expired', 'name doesn't match'), so it can be fixed and uploaded again."
- File over 25 MB: "'<file>' is <n> MB; the limit is 25 MB. Compress or split the file and upload again."
- Storage not configured: "Document storage (SharePoint) is not configured on the server ... Ask the portal admin to set SHAREPOINT_SITE_ID in the backend .env."
- Stale save: a 409 naming who changed the record and when (optimistic lock).

### 2.2 Worker without portal login
**Trigger:** HR adds a factory, housekeeping, contract or other worker with no company email. **Actors:** HR. **Result:** an HR-only record, optionally linked to an account later.

| Step | Actor | Action | System response | Next |
|---|---|---|---|---|
| 1 | HR | **+ Add Employee** for a worker; Full Name, category, plant, mobile, and for contract labour contractor details and agreement reference | Workforce ID is assigned (`WF-` number) if blank; contract dates required for fixed-term and contract | 2 |
| 2 | HR | Optional: Portal Access = Yes, Work Email, Application Role | Work email must be a company address; role must be one HR may hand out | 3 |
| 3 | System | If the account exists, link now; otherwise link at first sign-in or Azure sync | Documents move to the account; manager and joining date move to the user; the role is given and audited | End |

**Exceptions:** "Work email must be a company address ending in @<domain> ... If <name> has no company email, set Portal Access to No."; "<email> is already the work email on <name>'s record ..."; "The portal account <email> already has its own HR record ..."; a deactivated account: "... A rehire must go through HR > Lifecycle > New > Joining so the account is re-activated properly."

### 2.3 Org assignment change
**Trigger:** department, designation, grade, plant, cost center, manager or employment type changes. **Actors:** HR (Employees edit, Assignment history).

| Step | Actor | Action | System response | Next |
|---|---|---|---|---|
| 1 | HR | Employee > Assignment history > record a change from a date | The slice covering that date is closed the day before; a later slice limits the new one's end; an identical slice is not written | 2 |
| 2 | System | Date today or past: apply now. Future: store as scheduled | Applied values mirror to the user record (department, designation, plant) | 3 |
| 3 | Daily job 00:30 | Apply slices that have come due | Latest due slice per employee wins; manager change reroutes pending requests; audit entry | End |

**Controls:** a cost center must exist, be active, and belong to the employee's plant ("Cost center <code> belongs to <plant> ..."). A future change can be withdrawn; one already in effect cannot ("... is already in effect, so it stays in the history. Record a new change from the date it should end instead."). Exit closes the open slice and deletes later unapplied ones. "Who was where" on a date reads the slices (`GET /hr/org-assignments/as-of`).

### 2.4 Leave
**Trigger:** employee applies. **Actors:** employee, approver, HR. **Result:** an approved leave, balance reduced, attendance marked.
```mermaid
flowchart TD
  A[HR: Allot year] --> B[Balances]
  C[Employee: Apply Leave] --> D[Live preview: days, balance, approver]
  D --> E[Submit to approval]
  E --> F{Decision}
  F -- Approve --> G[Used + days; attendance rows as leave]
  F -- Reject with reason --> H[Rejected]
  E -- cancel by owner --> I[Cancelled]
  G -- cancel before start --> I
```
Figure 3: leave. Text equivalent in the table.

| Step | Actor | Action | System response | Next |
|---|---|---|---|---|
| 1 | HR | Leave > Balances > Allot year | Joiners of earlier years get the full quota; this-year joiners get quota x months / 12 (joining month counts on or before the 15th), rounded down to 0.5; carry-forward types get opening = lower of last year's available and the carry-forward cap; gender-restricted types skipped when gender differs or is blank; safe to re-run | 2 |
| 2 | Employee (or HR on behalf) | My HR > Leave > Apply | Preview shows days counted (sandwich setting), balance, approver and rule errors | 3 |
| 3 | System | Submit | Approval request to the reporting manager (or HR approvers when there is no manager) | 4 |
| 4 | Approver | Approve or reject (reason required) | Approve re-counts days, re-checks balance and attendance clash, adds to Used, writes attendance rows | End |

**States:** pending, approved, rejected, cancelled. Cancel: owner or HR while pending; approved only before the first day.

**Exceptions:** leave type rules (half day not allowed, over the maximum consecutive days, document needed above N days, gender restriction, overlap with own pending or approved leave, insufficient balance); approval with a day already marked present fails with 409; after the leave started: ask HR to correct attendance and adjust the balance; a locked month blocks apply and cancel.

### 2.5 Attendance and correction
| Step | Actor | Action | System response | Next |
|---|---|---|---|---|
| 1 | Employee | My HR > Attendance > Check in / Check out | Row with source `self`; late if after shift start plus grace | – |
| 2 | HR | Attendance > Daily register: mark one or bulk; Import (template, dry run, import) | Rows with source `manual` or `import`; approved-leave rows skipped; own attendance refused | – |
| 3 | Employee | Click a past day > Request correction (status, times, reason) | Request `AR-YYYY-NNNN` to approval; allowed within 60 days; not for a full-day leave; one pending per date | 4 |
| 4 | Approver | Approve or reject | Approve overwrites the row (source `regularization`) | End |

**Exceptions:** "<date> is more than 60 days ago, which is outside the regularization window. Ask HR to correct it directly."; HR cannot mark their own day; a future date only On duty, Work from home or Absent; `on_leave` never set by hand; a locked month: "... attendance for <plant> is locked for payroll (sent to ADP)... Ask HR to unlock the period (a Partner approves the unlock with a reason), then try again."

### 2.6 Shift roster
**Actors:** HR with the Shift roster grant (view, edit, import).

| Step | Actor | Action | System response | Next |
|---|---|---|---|---|
| 1 | HR | Masters: create a shift pattern (cycle of up to 62 days of shift codes or `off`) | Each shift must exist, be active and belong to the plant or all plants | 2 |
| 2 | HR | Attendance > Shift roster: set cells, generate from a pattern, or import (`employee_code` or `email`, `date`, `shift`, `weekly_off`) | Writes roster rows; range up to 92 days; import up to 20,000 rows; an employee cannot roster themself; locked months refused | 3 |
| 3 | System | Roster overrides the profile shift for late marking, planned hours and weekly off | – | End |

**Exceptions:** "The pattern is empty ...", "Day <n> of the pattern: shift '<code>' doesn't exist. Use a shift code from HR > Masters > Shifts, or 'off'.", "You can't change your own shift roster. Ask another HR user to do it."

### 2.7 Biometric punches
| Step | Actor | Action | System response | Next |
|---|---|---|---|---|
| 1 | HR | Attendance > Biometric punches: download template, upload CSV or XLSX (`employee_code`, `email`, `timestamp`, `direction`, `device_id`) | Punches stored; a same-minute duplicate is skipped; file up to 15 MB and 100,000 rows | 2 |
| 2 | HR | Evaluate a date range | Check-in is the first IN, check-out the last OUT inside the shift window (shift start minus 4 hours to shift end plus 6 hours); status from worked minutes (Present, Half day, Absent) | 3 |
| 3 | System | Report exceptions | Never overwrites leave, correction, manual or self rows; locked days listed, not changed; one punch only is a missing punch; repeats inside the window are ignored | End |

**Exceptions:** "'<file>' isn't a CSV or Excel (.xlsx) file. Export the punch log from the biometric software as CSV or XLSX."; "'<file>' is larger than 15 MB. Export a shorter date range ..."; unrecognised direction message.

### 2.8 Time evaluation, overtime and payroll lock
**Result:** approved overtime and a locked month ready for the ADP file.
```mermaid
flowchart TD
  A[Attendance with check-in and out] --> B[Time evaluation: worked, short, late, overtime]
  B --> C{Overtime found}
  C -- Employee claims --> D[Overtime request]
  C -- HR generates for month --> D
  D --> E{Approver decides}
  E -- Approve, maybe fewer minutes with reason --> F[Approved overtime]
  E -- Reject with reason --> G[Rejected]
  F --> H[HR locks the month]
  H --> I[ADP export released]
  H -. Partner only, with reason .-> J[Unlock]
```
Figure 4: time evaluation to payroll lock.

| Step | Actor | Action | System response | Next |
|---|---|---|---|---|
| 1 | HR / employee | Time evaluation page, or My HR own month | Figures derived live; nothing stored | 2 |
| 2 | Employee | Claim overtime for a past day | Only if eligible, has check-in and out, overtime above the minimum, minutes not above computed | 4 |
| 3 | HR | Generate overtime for a month | One request per day with overtime and no live request; employees with no approver are listed, not raised; own days skipped | 4 |
| 4 | Approver | Approve (fewer minutes need a reason) or reject (reason) | `approved_minutes` stored; feeds Form 25 | 5 |
| 5 | HR | Attendance > Payroll periods > lock a month (not a future month) | All attendance writes for the month blocked; role event to subscribed roles | 6 |
| 6 | HR | Export for ADP | CSV only for a locked period | End |

**Unlock:** Payroll periods > unlock with a reason of at least 3 characters; only a Partner. Message otherwise: "Only a Partner can unlock a closed period (set Partners in Organization > Company Info > Partners). Admin access alone does not unlock it. Ask a Partner to unlock it, with the reason." Export on an open month: "Lock <month> for <plant> first (Attendance > Periods), then export for ADP ..."

**Overtime exceptions:** "Your HR record says you are not eligible for overtime ... ask HR to set Overtime Eligible to Yes"; "<date> has no check-in and check-out ... Raise an attendance regularization with your actual times first."; "You can claim at most <n> minutes ..."; duplicate: "You already have overtime request <no> ... Cancel it first if the hours are wrong."

### 2.9 Travel and expense claim
```mermaid
flowchart TD
  A[Travel request] --> B{Manager approves}
  B -- yes --> C[Approved] --> D[HR marks completed]
  B -- no --> E[Rejected]
  F[New claim, optional trip link] --> G[Add lines and receipts] --> H[Submit]
  H --> I{Approver decides}
  I -- Approve --> J[Journal posted to Finance]
  J --> K[Finance payment voucher] --> L[Paid]
  I -- Reject or return --> M[Edit and resubmit]
```
Figure 5: travel and claims.

| Step | Actor | Action | System response | Next |
|---|---|---|---|---|
| 1 | Employee | Travel: purpose, from, to (different), dates, mode, estimated cost, advance needed (information only) | Request `TR-YYYY-NNNN` to approval | 2 |
| 2 | Approver | Approve or reject | Employee notified; approved trips show Claim expenses; HR can mark completed | 3 |
| 3 | Employee | **+ New Claim** (title, date, optional own approved or completed trip), add lines, attach receipts | Draft `EXP-YYYY-NNNN`; any line above Rs 500 needs a receipt (10 MB) | 4 |
| 4 | Employee | Submit | Approval request; role event to subscribed roles | 5 |
| 5 | Approver | Approve, reject, or return | Approve posts a journal (expense by category at the claim cost center; credit employee payable). Failure sets a posting error; the claim stays approved. Role event "ready to pay" | 6 |
| 6 | Finance (or HR for an unposted claim) | Pay | Posted claims: Finance payment voucher clears the payable. Unposted claims: HR "Mark paid" with date and reference | End |

**Cancel:** owner may cancel a draft, rejected or submitted claim; submitted is withdrawn from the approver's inbox. Approved or paid: "Ask HR if the payment should be reversed."

**Exceptions:** posted claim marked paid by HR: "<no> is posted to Finance (employee payable), so its payment must be a payment voucher ... Record it under Finance > HR claims to pay"; own claim: "You cannot record payment of your own expense claim. Another HR user has to mark it paid."; payment date before submission: "Payment date <date> is before the claim was submitted ... Enter the actual payment date."; claim not approved: "<no> is <status>; only approved claims can be marked paid."

### 2.10 Safety incident
```mermaid
flowchart LR
  A[Reported] --> B[Under investigation] --> C[Actions open] --> D[Closure approval pending] --> E[Closed]
  D -- rejected --> C
```
Figure 6: incident states (reported, under_investigation, actions_open, closure_pending, closed).

| Step | Actor | Action | System response | Next |
|---|---|---|---|---|
| 1 | Any employee | Safety > New incident (title, type, severity, plant, when, description, people involved) | `INC-<FY>-NNNN`; role event to Safety viewers, plant head and Partners (bell and Teams for serious cases per role settings) | 2 |
| 2 | HR/EHS | Start investigation, name the lead | Lead notified | 3 |
| 3 | Lead | Record root cause, contributing factors; add corrective and preventive actions with owner and due date | Owners notified (bell and Teams); incident moves to Actions open | 4 |
| 4 | HR/EHS | Statutory block: reportable flag, Form 18 sent date, authority reference | Reportable is computed from the rules and can be set manually | 5 |
| 5 | HR/EHS | Submit closure | Blockers checked (BR-HR-021); closure goes to approval | 6 |
| 6 | Approver | Approve closes; reject returns to Actions open; closure can be withdrawn | Audit entry | End |

**Documents:** Form 18 is a managed Word document of record (revision bumps when facts change); a Form 18 PDF button and an accident register export are also offered. Register layout follows Form 26.

**Exceptions:** "<no> is waiting for closure approval, so it can't be <changed>. Ask the approver to reject the closure if something must change."; "<no> is closed ... Raise a new incident if something new happened."; attachment over 15 MB: "files can be at most 15 MB. Compress the photo or split the scan."

### 2.11 Assets and visitors
**Assets:** create (status in stock) > issue to an employee (holder notified) > return (condition; damaged defaults to Under repair) or mark lost. Delete is a soft delete and is blocked while issued. A held asset blocks an exit.

**Visitors:** an employee pre-registers (always the host) or reception registers a walk-in. Reception checks in (host notified) and checks out (Gate check-in / check-out grant). Only the last 4 characters of the ID proof are stored. A visit can be cancelled by reception, the host or the creator. Exception: "Check-out time is before the check-in time ... Enter a later time, or leave it blank to use now."

### 2.12 Statutory registers
| Step | Actor | Action | System response | Next |
|---|---|---|---|---|
| 1 | HR (Reports > print) | Reports: pick register, plant, year, month; **Generate** | Register row per type, plant and period; Form 12 as on a date (not future), Form 25 monthly with approved overtime hours, Form 14 yearly | 2 |
| 2 | HR | **Word document** | Managed Word document opens for review, signing and printing; regenerating after data change raises the revision | 3 |
| 3 | HR (Reports > export) | **Excel** | Soft copy for the inspector | End |

Who is on a plant's register: the org assignment on the period's last day; exited before the period and not-yet-joined people are left out. Father's or husband's name and relay number are not held and are filled in Word.

### 2.13 Lifecycle and exit
```mermaid
flowchart TD
  A[Create event] --> B[Draft]
  B --> C[In progress: checklist owners notified]
  C --> D{Effective date}
  D -- today or past --> E[Complete]
  D -- future for transfer, promotion, confirmation --> F[Scheduled]
  F -- daily job or Apply now --> E
  C --> G[Cancelled with reason]
  E --> H[Completed, frozen]
```
Figure 7: lifecycle event states (draft, in_progress, scheduled, completed, cancelled).

| Type | What Complete does |
|---|---|
| Joining | Needs a linked user (Link user by email after first sign-in or Sync Azure Users). Creates or updates the profile, sets joining date, manager, department, designation, grade and plant; re-activates the account only for an exited rehire |
| Confirmation | Needs probation or onboarding; sets the confirmation date and moves a probation employment type to permanent |
| Transfer | Applies new values; panel to remove approval roles that do not carry over, decide the old department-head slot, move pending P2P approvals to the successor |
| Promotion | Applies new designation and grade |
| Exit | See steps below |

**Exit steps:** create (profile status becomes notice; cancel returns it to active) > Impact preview (reportees, department-head slots, approval flags, pending approvals, P2P slots, checklist tasks, assets, own requests and claims) > blockers (pending checklist items, assets not returned; override with "Complete anyway" and a reason) > handover person required when needed > Complete in one transaction: reportees to handover person; head slots to the handover person if in the same plant, else cleared; pending approvals, PR approvals, buyer slots, checklist tasks handed over; own pending leave, corrections, travel and draft claims cancelled; submitted and approved claims kept with a warning to settle in full and final in ADP; approval flags cleared (department head, project head, plant head, purchase head, director, partner, finance manager); profile exited with date and reason; account deactivated and sessions revoked; open org slice closed.

**After exit:** Microsoft sign-in refuses the person naming the exit date; Azure sync and the admin Activate action cannot revive them; only a new Joining event can. Disabling the Microsoft 365 account is a manual IT task.

## 3. Notifications raised
Event names and channels are generated in [Notification events](../../12-reference/notification-events.md); defaults below are from `core/events/hr.py` and the direct notices.

| Event | Who | Channel |
|---|---|---|
| Leave, correction, overtime, travel or claim submitted | Approver (engine) and role subscribers | Bell and Teams |
| Decision on leave, correction, travel, claim | Requester | Bell |
| Claim approved and ready to pay | Subscribers with claim payment grant | Bell (role setting) |
| Claim paid | Claimant and subscribers | Bell |
| Balance adjusted, leave applied on behalf | Employee | Bell |
| Safety incident reported; investigation lead named; corrective action assigned | Safety viewers, plant head, Partners; lead; action owner | Bell and Teams |
| Attendance period locked | Subscribers | Bell |
| Attendance period unlocked | Subscribers | Bell and Teams |
| Visitor registered, checked in, cancelled | Host | Bell |
| Asset issued or returned | Holder | Bell |
| Checklist tasks assigned (event started, item added, owner changed) | Item owner | Bell and Teams |
| Manager changed, handover from a leaver | Reportee, handover person | Bell, bell and Teams |
| Lifecycle event completed | HR users | Bell |
| Scheduled change could not be applied | HR users | Bell |
| Pending requests moved to a new manager | New manager or HR queue | Bell and Teams |
| Document expiring (30, 7, 0 days) | Employee and HR (HR Only documents: HR only) | Bell and Teams, daily 09:00 IST |
| Probation ending within 7 days | Employee, manager, HR | Bell and Teams, daily 09:00 IST |
| Request pending more than 2 days | Approver, or HR when none can act | Bell and Teams, daily 09:00 IST |

## Open points
- verify: reminder recipients are narrowed by HR tab grants (`_hr_user_ids` with tabs); the 2026-10-07 overview said they were filtered to HR-app users only, which is now different.
- verify: exact reviewer for plant-head and EHS closure stage (default workflow stages for `hr.safety_closure` were read from the generated approval list, not from `services/safety.py`).
- verify: the Finance ledger roles (`staff_*_expense`, `employee_reimbursement_payable`) must be set in Finance Ledger Settings before approval posts cleanly.
- verify: leave validation order and cancel rules carried from the previous overview, not re-read line by line.

## Related documents
- [Overview](overview.md) · [Requirements](requirements.md) · [Inputs and outputs](io.md)
- [Notification events](../../12-reference/notification-events.md) · [Approval types](../../12-reference/approval-types.md) · [Scheduled jobs](../../12-reference/scheduled-jobs.md)
