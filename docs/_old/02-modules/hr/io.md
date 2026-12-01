---
doc_id: ERP-IO-HR-001
title: HR and Administration: inputs and outputs
category: Input/Output
status: Draft
version: 1.0
owner: Vineet Sharma (Project Lead)
audience: Business users, analysts, developers, support
last_verified: 2026-11-25
review_cycle: Monthly
---

# HR and Administration: inputs and outputs

## 1. Inputs

### 1.1 Forms
Field labels are as shown in the application (`workforce_rules.py` labels for the employee form). "Rule" shows when a field is required.

**Employee form (Employees > + Add Employee, or open a person > edit)**
| Section | Field | Type | Required | Validation / limits | Notes |
|---|---|---|---|---|---|
| Workforce Information | Workforce ID | Text, 30 | No | Unique | Blank = next `WF-` number |
| | Full Name | Text, 150 | Workers without login | – | Account holders take the name from the account |
| | Worker Category | List | Yes | Office staff, Factory / workshop, Housekeeping / cleaning, Contract labour, Other | Role visibility can narrow the list |
| | Employment Type | List | Yes | Permanent, Fixed-term, Contractual, Trainee / Apprentice (older records may hold intern or consultant) | |
| | Designation, Employment Status, Date of Joining | List, list, date | Per rules | Status exited only through Exit event | Designation may fill a default Grade |
| Employment & Organisation | Plant / Site | List | Non-office | – | Sets calendar and data scope |
| | Department | List | Office, Factory | – | |
| | Grade, Cost center | List | No | Cost center active and in the plant | |
| | Reporting Manager / Supervisor | List | Factory, Housekeeping, Contract | Not self, active, no loop | |
| | Work Location | Text, 150 | No | – | |
| | Probation Status; Probation End Date; Confirmation Date | List; dates | End date when On probation; confirmation date when Confirmed | – | |
| | Contract Start Date; Contract End Date | Dates | Fixed-term, Contractual, Contract labour | – | Expired contracts flagged on the list |
| | Shift, Weekly Off, Attendance Policy, Overtime Eligible | List, text, list, yes/no | Shift for shop-floor | Attendance Policy not yet used by screens | Overtime Eligible No refuses overtime |
| Contact & Personal Information | Mobile Number | Text, 30 | Workers and non-office | – | |
| | Personal Email, Date of Birth, Gender, Blood Group, Marital Status | Text, date, lists | Date of Birth for non-office | DOB in the past; age rules | Personal section grant |
| | Current Address, Permanent Address | Text | Current: complete level for non-office | – | |
| | Emergency Contact Name, Relationship, Phone | Text | Shop-floor | Relationship list | |
| Portal Access | Portal Access, Work Email, Application Role | Yes/No, email, role | Email and role when Yes | Company domain only; unique | Only for records without an account |
| Contractor Details | Contractor Company, Contractor Worker ID, Contact Person, Contact Number, Agreement / Work Order Ref., Contractor Verification | Text, list | Company and agreement for Contract labour | Verification Pending keeps record Incomplete | |
| Statutory & Compliance | PAN, Aadhaar (last 4), UAN / PF Number, ESIC Number | Text (4 for Aadhaar) | No | Statutory IDs grant | Reference for ADP |
| | Safety Induction (+ date), Medical Clearance (+ date) | List, date | Shop-floor | Pending keeps record Incomplete | |
| Exit | Last Working Day, Exit Reason, Clearance Complete | Date, text, yes/no | When exited | Workers only for clearance | |
| HR Administration | HR Internal Notes; HR owns department, designation, manager and plant (`org_fields_locked`, default on) | Text; switch | No | HR remarks grant | When on, sign-in and sync do not overwrite those fields |

**My HR > Edit My Details:** personal email and phone, blood group, marital status, current and permanent address (with "Same as current"), emergency contact. Anything else is refused.

**Other forms (selected)**
| Form | Fields | Rules |
|---|---|---|
| Apply Leave | Leave type, From, Session, To, End session, Reason, Contact during leave, Supporting document | Preview shows days and balance; document required above the type's day limit |
| Allot year | Year, Pro-rate for joiners (default on), leave type chips | Safe to re-run; never touches Used or Adjusted |
| Adjust balance | Employee, Leave type, Year, Days (+/- in 0.5), Reason | Reason required; no negative balance |
| Correction | Date, Correct status, Check-in, Check-out, Reason | Within 60 days; not a full-day leave |
| Overtime claim | Work date, claimed minutes, reason | See BR-HR-014 |
| Travel request | Purpose, From, To, Depart, Return, Mode (Air, Train, Bus, Own/hired car, Company vehicle, Other), Estimated cost, Advance needed, Project/reference, Accommodation required | From and To differ; edit only while pending |
| Expense claim and lines | Title, Claim date, Linked trip; line: Date, Category (Travel/tickets, Lodging, Food, Local conveyance, Fuel, Phone/data, Other), Description, Amount, Receipt | Receipt above Rs 500; 10 MB |
| Mark paid | Paid on, Payment reference | Own claim refused; posted claims refused (use Finance) |
| Asset | Asset code, Name, Category, Make, Model, Serial/IMEI, Purchase date, Cost, Warranty until, Condition, Vendor, Invoice no., Plant, Remarks | Code blank = `AST-NNNN`; name required |
| Issue / Return asset | Issue to, Issued on, Expected return, Condition; Returned on, Condition on return, Send to, Remarks | Expected return not before issue |
| Visitor | Visitor name, Company, Phone, Email, Persons, Purpose, Host, Plant, Walk-in, Badge no., ID proof type and last 4, Expected date/time, Vehicle no., Items carried, Remarks | Name required; ID last 4 only |
| Safety incident | Title, type (Near miss, First-aid case, Injury no lost time, Injury lost time, Fatality, Dangerous occurrence, Property damage, Fire, Environmental), severity (Low, Medium, High, Fatal), plant, department, location, occurred at, description, immediate action, machine, customer machine, witnesses, people involved | Description required; attachments 15 MB |
| Corrective / preventive action | Type, description, owner, due date | Owner and due date required |
| Lifecycle event | By type: person (existing account or "Not in the portal yet" with name and email), dates, new department, plant, designation, grade, manager, successor, exit type (resignation, termination, retirement, absconding, contract end, death), resignation date, last working day, notice days, handover person, reason, remarks | Last working day required for exit |
| Org assignment change | Valid from, department, designation, grade, plant, cost center, manager, employment type, reason | See workflow 2.3 |
| Shift | Code, Name, Start, End, Grace (default 10), Work hours, Plant, Active | End before start = night shift |
| Shift pattern | Code, Name, Plant, cycle of days (up to 62), description | Each entry a shift code or `off` |
| Leave type | Code, Name, Annual quota, Paid, Half days, Carry forward, Max carry forward, Document after days, Max days at a stretch, Gender restriction, Order, Active | Cannot be deleted |
| Grade, Designation, Checklist template, Holiday | As in Masters and Holidays screens | In-use grade or designation cannot be deleted: deactivate instead |

### 1.2 Imports (CSV and Excel)
| Import | Template | Columns | Duplicate rule | Limits | Who can run it |
|---|---|---|---|---|---|
| Attendance | Attendance > Import > download template | `email` or `employee_code`, `date`, `status` (P, A, HD, OD, WFH, H, WO), `check_in`, `check_out`, `remarks` | Same person and day updates that day unless protected (leave); locked month refused | CSV only, 5 MB, 20,000 rows; dry run first | `hr:attendance:import` |
| Shift roster | Attendance > Shift roster > template | `employee_code`, `email`, `date`, `shift`, `weekly_off` | A person-day holds one roster row | 20,000 rows | Roster feature import |
| Biometric punches | Attendance > Biometric punches > template | `employee_code`, `email`, `timestamp`, `direction` (in, out), `device_id` | Same person and same minute is skipped | CSV, TXT or XLSX; 15 MB; 100,000 rows | Punches feature import |
| Holidays | Holidays > Bulk add | date, name, type, plant | Duplicates skipped and reported | 200 rows | `hr:holidays:create` |

No bulk import exists for employees, leave balances or assets (`verify:` none found in `routes/`).

### 1.3 Uploads
| Upload | Allowed content and limit | Stored | Who can view |
|---|---|---|---|
| Employee document | Any file, 25 MB; type and name required | SharePoint folder per document record under `hr/employees/` | HR with Documents grant; the employee, except HR Only documents |
| Leave attachment | Supporting document | SharePoint | Owner, approver, HR |
| Expense receipt | Image or PDF, 10 MB | SharePoint | Owner, approver, HR; streamed by the backend |
| Safety attachment | Photos, reports, statements, 15 MB | SharePoint | Users who can open the incident |

## 2. Outputs

### 2.1 Documents (Word first; PDF secondary)
| Document | Built from | Numbering | Who can generate / edit |
|---|---|---|---|
| Form 12 Register of adult workers | Employees on the plant's rolls as on a date | `F12-<plant>-<date>` | `hr:reports:print` |
| Form 25 Muster roll | Monthly attendance codes, totals and approved overtime hours | `F25-<plant>-<year><month>` | `hr:reports:print` |
| Form 14 Register of leave with wages | Calendar-year leave balances and days worked | `F14-<plant>-<year>` | `hr:reports:print` |
| Form 18 incident report | Incident facts, people, statutory block | Incident number with revision | `hr:safety:statutory` edit to modify, print to download |

Statutory registers and Form 18 are managed Word documents (open with Save and edit in Word; the revision rises when the data changes). The Form 18 PDF button is secondary.

### 2.2 Reports and exports
| Report / export | Columns | Filters | Permission |
|---|---|---|---|
| Monthly attendance summary CSV | Present, Half day, Absent, Leave, On duty, WFH, Holiday, Weekly off, Not marked, Late, Present-equivalent | Month, plant, department | `hr:attendance:export` |
| Time evaluation and ADP export CSV | Worked, planned, short, late, early leaving, overtime, approved overtime per employee for the month (`verify:` exact column names not read) | Month, plant, department, search | Time evaluation export; ADP export only for a locked period (Payroll periods export) |
| Statutory register Excel | One sheet per section with the facts on top | Register, plant, period | `hr:reports:export` |
| Accident register and export | Form 26 layout | Safety filters | Safety grants |
| HR dashboard | Live tiles | – | `hr:dashboard:view` |

### 2.3 Notifications and emails
| Trigger | Recipient | Channel | Content |
|---|---|---|---|
| Submitted for approval | Approver | Bell, Teams | Requester, reference, amount where relevant, link to the record |
| Decision | Requester | Bell | Approved, rejected or returned with remarks |
| Daily reminders (09:00 IST) | Employee, manager, HR | Bell, Teams | Document expiring, probation ending, request pending |
| Safety, lifecycle, asset, visitor events | As listed in [workflows, section 3](workflows.md) | Bell (Teams where listed) | Short message with link |

Approval emails with Approve and Reject links come from the central approval engine, not from the HR module. `verify:` HR-specific email templates were not checked.

## 3. Data flow
```mermaid
flowchart LR
  I1[Forms and uploads] --> P[HR rules, approvals, period lock]
  I2[Attendance, roster, punch files] --> P
  P --> D[(HR tables, SharePoint files)]
  D --> O1[Word registers and Form 18]
  D --> O2[Attendance and ADP CSV]
  D --> O3[Finance journal for claims]
  D --> O4[Bell, Teams, daily reminders]
```
Figure 1: inputs, processing and outputs. Text equivalent: forms, uploads and files pass through HR rules, approval routing and the period lock into HR tables and SharePoint; outputs are Word registers, CSV files for ADP, Finance journals and notifications.

## Open points
- verify: exact columns of the time evaluation CSV (`routes/time_evaluation.py` export).
- verify: whether the Safety new-incident form requires plant and department.
- verify: no employee, balance or asset import exists.
- verify: Form 14 and Form 25 sheet and column layout against the current state Factories Rules (compliance review pending).

## Related documents
- [Overview](overview.md) · [Requirements](requirements.md) · [Workflows](workflows.md)
- [API reference: hr](../../12-reference/api/hr.md) · [Database dictionary: hr](../../12-reference/database/hr.md) · [Permissions](../../12-reference/permissions.md) · [Notification events](../../12-reference/notification-events.md)
