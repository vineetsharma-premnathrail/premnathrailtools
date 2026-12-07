# Organization & Administration Module

The Organization module is the administration area of the portal. It holds the company master (company info, legal and tax registrations, financial years, branding, Directors, company stamp), the plant/branch master (with its addresses, stores, cost centers, user postings and documents), departments and their heads, the list of portal users, roles and the Permission Matrix (who may see and do what, and which records they see), the central Approval Workflows engine (who approves each kind of document in every module), approval delegations, session/security policy (including the app password lock), access reviews and access risk checks, the System Monitor, the Management Cockpit, the Mobile App release page, and the audit trail. It is not a step in the business flow (Customer → BD → R&D → Design/EHP → BOM → Store/Purchase → Production → QC → Dispatch → Commissioning → Machine → Service → Finance); it is the foundation every step depends on: every module checks the roles and permissions set here, every approval in every module (purchase requisitions and orders, sales orders, NCR dispositions, BOM releases, invoices, leave, and so on) is routed by the workflows set here, plants/departments/cost centers set here are picked on transactions everywhere, and the company details, the company stamp and the Directors set here are used on generated letters and documents. Sign-in itself is Microsoft Entra ID (Azure AD) single sign-on; users, their department and office location are synced from Azure.

## 1. Navigation Tabs

The module sub-nav (OrganizationNav) sits at the top of every Organization page. A tab is shown only if the user holds the "view" permission on that tab (admins see every tab; the Mobile App tab is shown to administrators only). The screens of Access Reviews, Access Risk (SoD), System Monitor, Cockpit and Mobile App are described in the security reference documents (segregation of duties and access reviews; security settings, System Monitor and device apps), not in this guide. "My Approvals" has no permission key and is shown to every signed-in user. A "guided tour" icon button sits at the right end of the nav.

| Tab | Route | What it opens |
|---|---|---|
| Info | /dashboard/organization/info | Company master: Basic, Address, Legal & Registration, Tax Configuration, Directors, Contacts, Financial Year, Branding, Documents, Defaults & Controls |
| Branches | /dashboard/organization/plants | List of plants/branches; add, view, edit, activate/deactivate, delete |
| Department | /dashboard/organization/department | Department list with heads and members |
| Users | /dashboard/organization/users | Read-only list of users with their modules and approval roles |
| Role & Permissions | /dashboard/organization/roles | Roles (named bundles of permissions), their data access and holders |
| Approval Workflows | /dashboard/organization/workflows | Every document type that needs approval, grouped by module, and its approval stages |
| Delegations | /dashboard/organization/delegations | Everyone's approval hand-overs (out-of-office) |
| Security & Sessions | /dashboard/organization/security | Session policy, app password lock, live sessions with sign-out and app password reset, sign-in activity |
| Audit Logs | /dashboard/organization/audit-logs | Read-only record of who did what and when, across all modules |
| Access Reviews | /dashboard/organization/access-reviews | Periodic recertification: each manager confirms the access their team still needs; a revoke removes the role at once |
| Access Risk (SoD) | /dashboard/organization/access-risk | Conflicting-access rules and the report of users and roles that break them |
| System Monitor | /dashboard/organization/monitor | Background jobs, system errors and denied access |
| Cockpit | /dashboard/organization/cockpit | Management Cockpit: a read-only page of business indicators along the order-to-cash flow (administrators, Directors and holders of the Cockpit view permission) |
| Mobile App | /dashboard/organization/mobile-app | Administrators only: publish the Android app versions that phones update to |

My Approvals is not an Organization tab: it has its own Sidebar entry (/dashboard/approvals, every signed-in user) with the user's approval inbox, submissions, decisions and own delegations. The old address /dashboard/organization/approvals redirects there.

Related screens outside the sub-nav: **Users** at /dashboard/users (the working list, titled "Users — Manage portal users, roles, and module access") and /dashboard/users/[ref] (one user). This is where a user's roles, approval flags, extra permissions, data access, login history and documents are managed, and where an administrator links the account to its HR employee record. The working list is reached from a user's page (its ← Back button returns to /dashboard/users) or from the link on a role's Users tab. The Organization sub-nav tab "Users" stays highlighted on these pages. They use the same "Users" tab permission.

## 2. Dashboard

The Organization module has no dashboard page. Opening /dashboard/organization (from the sidebar "Organization" link or the home page "Organization" card) immediately redirects the user to the first Organization tab they are allowed to view, in nav order (Info, Branches, Department, Users, Role & Permissions, Approval Workflows, Delegations, Security & Sessions, Audit Logs, Access Reviews, Access Risk (SoD), System Monitor, Cockpit). A user who can view none of them is sent to the main dashboard.

The sidebar "Organization" link is shown to admins and to any user holding at least one "organization:<tab>:view" permission.

Summary statistics exist on the Audit Logs screen (Total Logs, Today, Last 7 Days, Most Active User), described with that screen. The Users list shows its counts on the status tabs (All Users, Active Users, Inactive Users).

## 3. Screens

### Info (Company Info) — /dashboard/organization/info

The single company record ("Master information about this organization — used on letterheads, invoices, and other generated documents"). There is only ever one company row.

#### View page

**Header:** "Organization / Info". Button **Edit** (or **Set Up Company Info** when no company row exists yet) — shown only to users with Company Info "Edit"; opens /dashboard/organization/info/edit.

If the company has not been set up, the page shows "Company info hasn't been set up yet" instead of the tabs. Load errors show in an error dialog with a Reload button.

The view has ten inner tabs:

**Basic**

| Field | Meaning |
|---|---|
| Company Name | Trading name |
| Legal Name | Registered legal name |
| Short Name | Short form |
| Code | Company code (stored in capitals) |
| Company Type | e.g. Private Limited |
| Industry | Industry |
| Business Nature | Nature of business |
| Website | Website |
| Description | Free text |
| Date of Incorporation | Date |
| Country | Country |
| Default Currency | e.g. INR |
| Default Language | e.g. English |
| Time Zone | e.g. Asia/Kolkata |

**Address** — one card per company address: address type (or "Address"), PRIMARY badge, INACTIVE badge, and the joined address (line 1, line 2, landmark, city, district, state, country, PIN). "No addresses added yet." when empty.

**Legal & Registration**

| Field | Meaning |
|---|---|
| Legal Entity Type | e.g. Private Limited Company |
| Legal Status | e.g. Active |
| CIN | Corporate Identification Number |
| PAN | PAN |
| TAN | TAN |
| GSTIN | GST number |
| Udyam Registration No. | Udyam number |
| IEC | Import Export Code |
| MSME Registration No. | MSME number |
| PF Registration No. | Provident Fund number |
| ESIC Registration No. | ESIC number |
| Other Registration Type / Registration Number / Registration Date / Issuing Authority / Expiry Date | Any one additional registration |
| Authorized Capital | Number |
| Paid-up Capital | Number |
| Legal Representative | Name |

**Tax Configuration**

| Field | Meaning |
|---|---|
| GST Registration Type | e.g. Regular |
| TDS Applicable | Yes / No |
| TCS Applicable | Yes / No |
| Default Tax Region | Text |
| Tax Deductibility | Text |
| Tax Registration Status | e.g. Active |
| Tax Effective Date | Date |

**Directors** — the company's Directors: portal users who are the top approval level (in older screens and in the system the flag is still called "partner"; the word shown to people is Director). The tab is visible to users with the "Directors" feature of Company Info. Text on screen: Directors are "the company's top approval level: final approvers on purchase orders, escalation contacts for overdue PM milestones, and the default signatory on letters and certificates. Pick them from the users synced from Azure. A Director's signature is printed, together with the company stamp, on every page of the purchase orders they give the final approval to." Directors are listed as a tree: each top-level Director followed, indented, by the Directors who report to them ("reports to …"). Each row shows the name (a link to the user), an Inactive badge if deactivated, designation and email, and the signature: a small preview, "Signature saved", or "No signature". "No directors set yet — use “+ Add directors” to pick them from the user list." when empty.
- **Actions** (users with the Directors feature "Edit"):
  - **Manage directors** (or **+ Add directors** when none) opens the popup "Manage Directors" with a user picker ("Director users"). A warning shows if the list is emptied: "With no directors, nobody can give the final approval on purchase orders still waiting for a Director." Buttons **Cancel** and **Save directors**.
  - **Set hierarchy** (shown when there are two or more Directors) opens "Director hierarchy" — "Who each Director reports to. Shown here and on the HR org chart." Each Director has a "Reports to" list with the other Directors or "Top level". Buttons **Cancel** and **Save hierarchy**. This sets the reporting line only; any one Director can still give the final approval on purchase orders. At least one Director must stay at the top level, and Directors cannot report to each other in a circle.
  - **+ Add signature** / **Replace signature** / **Remove** next to each active Director: a PNG or JPG of the signature on white paper, up to 2 MB; the white background is removed automatically. **Remove** asks "Remove {name}'s signature?" — purchase orders this Director approves will go out without a signature until a new one is added.
  - **Company stamp** (one image for the whole company): **+ Add stamp** / **Replace stamp** / **Remove** ("Remove the company stamp?" — purchase orders approved from now on will be printed without the stamp). Printed with the approving Director's signature on every page of an approved purchase order.
- **Rules (server):** every picked user must exist and be active (a deactivated user is refused with their name). A person who is not an administrator can never add or remove themselves as a Director, or change their own place in the hierarchy; an administrator can. A Director who is removed loses the saved signature. Every change writes an audit entry (for example "… added X and removed Y as director"; "… set the Director hierarchy: …"), notifies holders of the setting and sends a security alert to the administrator and every Director. This is the only place the Director flag is set; the user page shows it read-only.

**Contacts** — one card per contact: contact person, designation badge, PRIMARY / INACTIVE badges, then department · mobile · email.

**Financial Year** — one card per year: name, status badge (OPEN green / CLOSED red), start date → end date and fiscal year code.

**Branding**

| Field | Meaning |
|---|---|
| Company Logo | Logo URL |
| Primary Brand Color | Hex color with swatch |
| Secondary Brand Color | Hex color with swatch |
| Accent Color | Hex color with swatch |
| Company Header | Multi-line header text for documents |
| Company Footer | Multi-line footer text |
| Watermark | Text (e.g. DRAFT) or image URL |
| Email Signature | Multi-line signature |

**Documents** — one card per company document: document name, type badge, confidentiality badge, file name, expiry date, issuing authority, and an **Open** link (opens the file in SharePoint).

**Defaults & Controls**

| Field | Meaning |
|---|---|
| Default Tax | Text, e.g. GST 18% |
| Default Plant | Shown as "#" plus the plant's id |
| Default Store | Shown as "#" plus the store location id |
| Default Cost Center | Text |
| Default Profit Center | Text |

#### Edit — /dashboard/organization/info/edit

Opened by Edit / Set Up Company Info. Needs Company Info "Edit" (otherwise the user is sent to their first allowed Organization tab). Same inner tabs as the view except Directors (Directors are managed on the view page). If the company does not exist yet, a note explains: fill at least Name and Code and save; Address, Contacts, Financial Year and Documents can only be added after that first save (those tabs show a "save first" message).

Single-record tabs (Basic, Legal & Registration, Tax Configuration, Branding, Defaults & Controls) share **Cancel** (back to Info) and **Save Changes** buttons at the bottom. Save creates the company (first time) or updates it, then returns to the Info page. List tabs (Address, Contacts, Financial Year, Documents) save each row on its own and have no page-level Save.

**Basic tab fields**

| Field | Type | Required | Options / source of values | Rules & validation |
|---|---|---|---|---|
| Company Name | text | Yes | Free text | Must not be blank (checked on screen and by the server) |
| Legal Name | text | Marked * | Free text | Not enforced |
| Short Name | text | No | Free text | |
| Code | text | Yes | Free text | Converted to capitals as you type; must not be blank |
| Company Type | text | No | Placeholder "Private Limited" | |
| Industry | text | No | | |
| Business Nature | text | No | | |
| Website | text | No | | |
| Description | text area | No | | |
| Date of Incorporation | date | No | | |
| Country | text | Marked * | | Not enforced |
| Default Currency | text | Marked * | Placeholder "INR" | Not enforced |
| Default Language | text | No | Placeholder "English" | |
| Time Zone | text | Marked * | Placeholder "Asia/Kolkata" | Not enforced |

**Legal & Registration tab fields** — all optional text unless stated: Legal Entity Type, Legal Status, CIN, PAN, TAN, GSTIN, Udyam Registration No., IEC, MSME Registration No., PF Registration No., ESIC Registration No., Other Registration Type, Registration Number, Registration Date (date), Issuing Authority, Expiry Date (date), Legal Representative, Authorized Capital (number), Paid-up Capital (number).

**Tax Configuration tab fields** — GST Registration Type (text, placeholder "Regular"), Default Tax Region (text), Tax Deductibility (text), Tax Registration Status (text), Tax Effective Date (date), TDS Applicable (checkbox), TCS Applicable (checkbox).

**Branding tab fields** — Company Logo URL (text), Primary / Secondary / Accent Brand Color (text hex, placeholders #FF7A45, #1F1108, #3B82F6), Company Header (text area), Company Footer (text area), Watermark (text, "e.g. DRAFT, or a watermark image URL"), Email Signature (text area).

**Defaults & Controls tab fields**

| Field | Type | Required | Options / source of values | Rules & validation |
|---|---|---|---|---|
| Default Tax | text | No | Placeholder "GST 18%" | |
| Default Plant | dropdown | No | All branches | |
| Default Store | dropdown | No | All store locations (Store module) | |
| Default Cost Center | text | No | | Free text |
| Default Profit Center | text | No | | Free text |

**Address tab (add / edit form plus list)**

| Field | Type | Required | Options / source of values | Rules & validation |
|---|---|---|---|---|
| Address Type | text | No | Placeholder "Registered Office" | |
| Landmark | text | No | | |
| Address Line 1 | text | Yes | | "Address Line 1 is required" |
| Address Line 2 | text | No | | |
| Country | text | No | | |
| State / UT | text | No | | |
| City | text | No | | |
| District | text | No | | |
| PIN Code | text | No | | |
| Primary | checkbox | No | | Ticking it clears Primary on every other company address |
| Active | checkbox | No | Default ticked | |

Buttons: **Save Address** (or **Save Changes** when editing), **Cancel edit**. Each listed address has **Edit** and **Delete** (Delete asks for confirmation; cannot be undone).

**Contacts tab** — fields: Contact Type (text, placeholder "Primary"), Contact Person (text, required — "Contact Person is required"), Designation, Department, Mobile, Phone, Email, Alternate Email, Communication Preference (text, placeholder "Email"), Primary (checkbox), Active (checkbox). Buttons **Save Contact** / **Save Changes**, per-row **Edit** and **Delete** (with confirmation).

**Financial Year tab**

| Field | Type | Required | Options / source of values | Rules & validation |
|---|---|---|---|---|
| Financial Year Name | text | Yes | Placeholder "FY 2025-26" | |
| Start Date | date | Yes | | |
| End Date | date | Yes | | Must be on or after the start date |
| Fiscal Year Code | text | No | | |
| Status | dropdown | No | Open, Closed | Default Open; any other value is refused ("use Open or Closed; to freeze books up to a date, set the Lock Date instead") |
| Lock Date | date | No | | Freezes books up to this date |
| Period Closing Rule | text | No | | |
| Reset number series | checkbox | No | | |

Server rules for financial years:
- Years may not overlap; the error names the clashing year and its dates.
- A year cannot be set to Open here if Accounts has posted a year-end closing entry for it (reopen from Accounts > Year-end close).
- A year with postings but no year-end closing entry cannot be set to Closed here (close it from Accounts > Year-end close).
- A Closed year cannot be deleted; a year with posted journal entries in its dates cannot be deleted (the error gives the count).

Buttons **Save Financial Year** / **Save Changes**, per-row **Edit** and **Delete** (with confirmation).

**Documents tab**

| Field | Type | Required | Options / source of values | Rules & validation |
|---|---|---|---|---|
| Document File | file | Yes | Uploaded to SharePoint (folder company-documents) | "Select a file to upload"; refused if SharePoint is not configured |
| Document Type | dropdown | Yes | License, Certificate, Registration, Agreement, Legal, Tax, Other | |
| Document Name | text | Yes | | "Document Name is required" |
| Document Number | text | No | | |
| Issue Date | date | No | | |
| Expiry Date | date | No | | |
| Issuing Authority | text | No | | |
| Confidentiality | dropdown | No | Public, Internal, Confidential | |
| Tags | text | No | Comma separated | Split into a list on save |
| Description | text | No | | |
| Remarks | text | No | | |

Button **Save Document** (shows "Uploading…"). Each listed document has **Open** (SharePoint link) and **Delete** (with confirmation). Documents cannot be edited, only re-uploaded.

#### Statuses & workflow

No approval workflow. Financial year status is Open or Closed (see rules above). All company-record edits are recorded automatically in the audit trail.

### Branches — /dashboard/organization/plants

Branches (also called plants or units in messages) are the company's locations. They are also created automatically when a user signs in or is synced from Azure with an office location that does not yet exist as a branch.

#### List view

Title "All Branches". A search box ("Search Branch…") filters on branch name, code, company, branch type, branch manager and industry/function.

| Column | What it shows |
|---|---|
| Branch Code | Code |
| Branch Name | Name |
| Company | Company name |
| Branch Type | e.g. Manufacturing |
| Branch Manager | Manager's name |
| Industry / Function | Text |
| Status | Colored badge: Active (green), Inactive (grey), Under Maintenance (amber), Under Construction (blue), Closed (red) |
| Created Date | Date created |
| Last Updated | Date last changed |
| (actions) | Row actions |

Clicking a row opens the branch view. **Top button:** **+ Add Branch** (needs Branches "Create").

**Row actions:**
- **View** — opens the branch view.
- **Edit** — opens the edit page (needs Branches "Edit").
- **Deactivate / Activate** — toggles status between Active and Inactive in one click (needs Branches "Edit").
- **Delete** — needs Branches "Delete" (and, for non-admins, having created the branch). A browser confirmation asks "Delete branch …? This cannot be undone." The server refuses the delete if anything uses the branch — users, departments, the company default-plant setting, cost centers, store locations, maintenance assets, production workstations/work orders, RRV builds, HR employee profiles/holidays/shifts/assets/visitors/lifecycle events, electrical jobs, hydraulic systems, sales orders, or any other table pointing at it — and lists the counts, advising "Set the plant to Inactive instead". When the delete is allowed, the branch's own addresses, user assignments, documents (also removed from SharePoint) and per-plant settings are deleted with it.

#### Create form — /dashboard/organization/plants/new

Title "Add Branch" with breadcrumb "Branches › New" and a **← Back** button. The tab bar shows all eight branch tabs but only Basic is usable; clicking another tab shows "Save this branch first — Address, Users, Stores, Cost Centers, and Documents can be added from the Edit page once the branch exists." Needs Branches "Create".

| Field | Type | Required | Options / source of values | Rules & validation |
|---|---|---|---|---|
| Branch Name | text | Yes | Placeholder "Unit 3" | "Branch name is required" |
| Branch Code | text | Yes | Placeholder "Unit 3" | Must be unique ("Plant code '…' already exists") |
| Company | dropdown | Yes | The single company record | "Company is required" |
| Branch Type | text | Yes | Placeholder "Manufacturing" | "Branch type is required" |
| Branch Status | dropdown | Yes | Active, Inactive, Under Maintenance, Under Construction, Closed | Default Active |
| Branch Head | dropdown | No | User directory | |
| Branch Manager | dropdown | No | User directory | |
| Established Date | date | No | | |
| Industry / Function | text | No | | |
| Active From | date | No | | |
| Description | text area | No | | |
| Remarks | text area | No | | |

Buttons **Cancel** and **Save Branch**. After saving, the user lands on the new branch's Edit page.

#### View page — /dashboard/organization/plants/[ref]

**Header:** branch name, status badge, "Code: …". Buttons **← Back** (to the list) and **Edit** (needs Branches "Edit"). An edited or invalid link shows an "Invalid link" message with "Back to branches".

Eight tabs:

**Basic** — Company, Branch Type, Branch Head, Branch Manager, Established Date, Industry / Function, Active From, Description, Remarks.

**Address** — cards with address type, PRIMARY / INACTIVE badges and the joined address.

**Operational Configuration**

| Field | Meaning |
|---|---|
| Working Calendar | Text |
| Working Days | e.g. Mon–Fri |
| Working Hours | e.g. 09:00–18:00 |
| Time Zone | e.g. Asia/Kolkata |
| Default Store | Name of the default store location of this branch |
| Default Cost Center | Name of the default cost center |
| Default Profit Center | Text |
| Currency | e.g. INR |

**Branch Users** — users posted to this branch: name, role badge, PRIMARY badge (primary branch of that user), then designation · department · access level · employee ID.

**Branch Departments** — departments belonging to this branch (name, code, head names). Note "Managed from Organization > Department."

**Branch Stores** — store locations of this branch: name, DEFAULT badge if it is the branch's default store, then code · type · manager · status.

**Branch Cost Centers** — cost centers: name, DEFAULT badge, then code · type · department · head.

**Branch Documents** — documents: name, type badge, file name, expiry date, version (v…), **Open** link.

#### Edit — /dashboard/organization/plants/[ref]/edit

Needs Branches "Edit". Same eight tabs, all editable except Branch Departments (read-only list; "Departments are created and edited from Organization > Department").

**Basic** — Branch Name *, Branch Code * (converted to capitals; must stay unique), Branch Type *, Branch Status * (same five values), Branch Head, Branch Manager (user directory), Established Date, Industry / Function, Description, Active From, Remarks. Company is not shown on edit. Screen checks: name and code must not be blank. **Cancel** and **Save Changes** appear at the bottom on Basic and Operational Configuration.

**Operational Configuration** — Working Calendar (marked *, not enforced), Working Days (placeholder "Mon–Fri"), Working Hours ("09:00–18:00"), Time Zone ("Asia/Kolkata"), Default Store (dropdown of this branch's stores), Default Cost Center (dropdown of this branch's cost centers), Default Profit Center (text), Currency ("INR"). Note: stores and cost centers are created on their own tabs and then chosen as defaults here.

**Address** (add/edit form plus list):

| Field | Type | Required | Options / source of values | Rules & validation |
|---|---|---|---|---|
| Address Type | text | Marked * | Placeholder "Main Plant" | Only Address Line 1 is actually checked |
| Landmark | text | No | | |
| Address Line 1 | text | Yes | | "Address Line 1 is required" |
| Address Line 2 | text | No | | |
| Country | text | Marked * | | Not enforced |
| State / UT | text | Marked * | | Not enforced |
| City | text | Marked * | | Not enforced |
| District | text | No | | |
| PIN Code | text | Marked * | | Not enforced |
| Primary Address | checkbox | No | | |
| Active | checkbox | No | | |

Buttons **Save Address** / **Save Changes**, **Cancel edit**, per-row **Edit** / **Delete** (with confirmation).

**Branch Users** (user posting / assignment):

| Field | Type | Required | Options / source of values | Rules & validation |
|---|---|---|---|---|
| User | dropdown | Yes | User directory | "User is required" |
| Employee ID | text | No | | |
| Department | dropdown | No | Departments of this branch | |
| Designation | text | No | | |
| Role | text | No | Free text label | Not a security role |
| Access Level | dropdown | No | View, Edit, Admin | |
| Effective From | date | No | | |
| Effective To | date | No | | |
| Status | dropdown | No | Active, Inactive | |
| Primary Branch for this user | checkbox | No | | Ticking it clears the primary flag on that user's other branch assignments |

Buttons **Save Branch User** / **Save Changes**, per-row **Edit** / **Remove** (with confirmation). Either Branches "Edit" or Users "Edit" allows a posting to be maintained. A user's branch assignments are what the "Multiple plants" data access level uses.

**Branch Stores** (creates Store module locations under this branch):

| Field | Type | Required | Options / source of values | Rules & validation |
|---|---|---|---|---|
| Store Name | text | Yes | | "Store Name and Code are required" |
| Store Code | text | Yes | | Converted to capitals |
| Store Type | text | Marked * | Placeholder "Raw Material" | |
| Store Manager | dropdown | No | User directory | |
| Address | text | No | | |
| Storage Type | text | No | | |
| Inventory Type | text | No | | |
| Operating Hours | text | No | Placeholder "09:00–18:00" | |
| Status | dropdown | Marked * | Active, Inactive, Under Maintenance | |

Buttons **Save Store** / **Save Changes**, per-row **Edit** / **Delete** (with confirmation; the Store module may refuse if the store is in use).

**Branch Cost Centers**

| Field | Type | Required | Options / source of values | Rules & validation |
|---|---|---|---|---|
| Cost Center Code | text | Yes | | Converted to capitals; must be unique |
| Cost Center Name | text | Yes | | |
| Cost Center Type | text | No | | |
| Department | dropdown | No | Departments of this branch | |
| Cost Center Head | dropdown | No | User directory | |
| Parent Cost Center | dropdown | No | Other cost centers of this branch, or None | |
| Effective From | date | No | | |
| Effective To | date | No | | |
| Status | dropdown | No | Active, Inactive | |

Buttons **Save Cost Center** / **Save Changes**, per-row **Edit** / **Delete**. The server refuses deleting a cost center that is a branch's default cost center or that other cost centers use as parent. Creating, editing and deleting cost centers needs Branches "Edit".

**Branch Documents**

| Field | Type | Required | Options / source of values | Rules & validation |
|---|---|---|---|---|
| Document File | file | Yes | Uploaded to SharePoint | "Select a file to upload" |
| Document Type | dropdown | Yes | License, Certificate, Registration, Agreement, Compliance, Other | |
| Document Name | text | Yes | | "Document Name is required" |
| Document Number | text | No | | |
| Issue Date | date | No | | |
| Expiry Date | date | No | | |
| Issuing Authority | text | No | | |
| Version | text | No | | |
| Status | text | No | Placeholder "Active" | |
| Confidentiality | dropdown | No | Public, Internal, Confidential | |
| Tags | text | No | Comma separated | |
| Remarks | text | No | | |

Button **Save Document**; per-row **Open** and **Delete** (with confirmation).

#### Statuses & workflow

Branch status: Active, Inactive, Under Maintenance, Under Construction, Closed. Any value can be chosen directly in the form; the list's Activate/Deactivate link switches between Active and Inactive. No approval. Edits are recorded in the audit trail automatically.

### Department — /dashboard/organization/department

Departments are created automatically from Azure sign-in and Azure sync (the user's free-text Azure department becomes a department under their branch; a new department's head is seeded from the user's Azure manager only when that manager is in the same branch; once any head exists, sync never changes heads). They can also be added manually here.

#### List view

| Column | What it shows |
|---|---|
| Name | Department name, with an expand arrow |
| Code | Department code (the full name; a number is added when the same name exists in another branch) |
| Branch | Branch name. Clicking the column header opens a filter list: All Branches or one branch |
| Head | All head names joined with " / " |

Empty state: "No departments yet — sign in or run Azure sync to populate this." **Top button:** **+ Add Department** (needs Department "Create").

**Expanding a row** (click it) shows the members as a tree: heads first in bold with a HEAD badge, then name · designation · email. Members are users whose department is this department.
- **Remove** next to a non-head member (needs Department "Edit") clears that user's department. Heads cannot be removed here.
- **+ Add member — search name or email…** (needs Department "Edit"): type to search the user directory (up to 8 matches), click a person to move them into this department; their branch is also set to the department's branch. Adding and removing members are written to the audit log.

#### Create form (Add Department pop-up)

| Field | Type | Required | Options / source of values | Rules & validation |
|---|---|---|---|---|
| Name | text | Yes | Placeholder "Accounts" | "Department name is required" |
| Branch | dropdown | No | All branches | Changing the branch drops already-picked heads who are not in the new branch |
| Head of Department (one or more) | multi-select chips with search | No | User directory, filtered to people posted in the selected branch | Server: every head must exist and belong to the department's branch, otherwise the error names who is not in that branch |

The first head picked is stored as the head, the second as secondary head, the rest as additional heads. Buttons **Cancel** and **Save Department**. The code is generated from the name automatically.

#### Edit

There is no edit form on this screen. The server supports editing (name, branch, heads) and deleting a department; deletion is refused while members still belong to it, while any head is set, or while other records use it (cost centers, plant user assignments, employee profiles, HR designations, lifecycle events, design documents, maintenance assets, production workstations, project WBS elements, material issues/returns, and so on).

#### Statuses & workflow

No statuses. Department heads are used by approval workflows ("Requester's department head" stages).

### Users — /dashboard/organization/users

A view-only list. Text on screen: "Click a user to open their page — approval roles (Purchase Head, Department Head…) are set there. Module access comes from Organization > Role & Permissions." Search box ("Search by name or email...") filters by name or email. Clicking a row opens the user page.

#### List view

| Column | What it shows |
|---|---|
| User | Name |
| Email | Email |
| Department | Department (from Azure) |
| Branch | Branch name |
| Role | "admin" or "user" |
| Modules | "All" for admins, "None" if no module, otherwise one badge per module the user can open |
| Approval Roles | Badges for each approval flag held: Director, Senior manager, Department Head, Plant Head, Project Head, Purchase Head, Finance Manager, Purchase Manager, Store Manager, Production Manager, Design Manager, R&D Manager, Project Manager |
| Status | Active / Inactive |

No row actions and no buttons.

### Users (working list) — /dashboard/users

Title "Users", subtitle "Manage portal users, roles, and module access". Uses the Users tab permission.

#### List view

Status tabs with counts: **All Users**, **Active Users**, **Inactive Users**. Search by name or email. The button **Sync from Microsoft (Entra ID)** (needs Users "Create") asks "Sync users from Microsoft (Entra ID)?" — "This pulls the latest names, emails, designations and departments from Microsoft Entra ID and adds new joiners. New people get no module access until you give them a role." After **Sync now** it pulls every member of the tenant into the users table (also creating or linking branches and departments) and refreshes the list; shared mailboxes and guests are filtered out. If it fails, the dialog "Microsoft sync failed" gives the reason; the usual cause is that the app has no directory-read permission in Entra.

| Column | What it shows |
|---|---|
| User | Initials avatar and name |
| Email | Email |
| Designation | From Azure |
| Department | From Azure |
| Office Location | From Azure |
| Role | "Admin", the names of the roles the user holds, or "No extra role" |
| Apps | "All" for admins, "None", or one badge per module |
| Status | Active / Inactive |

Clicking a row opens the user page. There is no separate Edit or View button.

### User page — /dashboard/users/[ref]

**Header:** user name, Active/Inactive badge, email. Buttons: guided tour, **← Back** (to /dashboard/users). Seven tabs: User Details, Roles & Permissions, Data Access, Permission History, Login History, User Activity, User Documents. A tab is shown only to a viewer who may see it: Roles & Permissions needs Role & Permissions "View"; Data Access needs the Role & Permissions feature "Data access"; Permission History and User Activity need the Users feature "Activity"; Login History needs the Users feature "Login history"; User Documents needs the Users feature "Documents". There is no Assignments tab; a user's branch postings are maintained on the branch (Branches › Edit › Branch Users).

**User Details** — the Profile card and the group "Work & contact", read-only: Designation, Department, Office location, Branch, Reporting manager, Date of joining, Phone; "Portal role: Admin / User" and the joining date in the card line. Note: name, email, designation, department and office location are synced from Azure AD and can't be edited here. When approvals are waiting on this person, an amber badge "N approval(s) waiting" shows.
- **Deactivate User / Activate User** (needs Users "Edit"; disabled on your own account: "You cannot deactivate your own account"). Before deactivating an approver the page asks **Deactivate an approver?** and lists the approval stages where the person is the only approver (those documents will be refused on submit until another approver is set in Organization › Approval Workflows) and the number of approvals waiting on them (they stay with them until escalation or an administrator acts; if the person is leaving or moving, complete their exit or transfer in HR › Lifecycle first, which hands the approvals to the handover person). The confirm button is **Deactivate anyway**. Deactivating immediately signs the user out of every device and records an audit entry (which also stops Azure sync re-activating them). Activation is refused if the person was exited in HR ("complete a joining event in HR > Lifecycle"). Only an admin may change an admin account.
- **HR employee record** (visible to administrators only). The row "Linked record" shows the HR employee record that belongs to this account (name and "ID" plus the employee ID), or "Not linked — this account has no attendance, leave or My HR yet." with the button **Link HR employee** (disabled with the hint "Activate the user first" for an inactive account). The button opens the popup "Link HR employee": pick the person under **Employee record** ("Pick the person's HR record…"; each entry shows the name, ID and work email, and "(same email)" when it equals the account's email), then **Link** (**Cancel** to leave). After linking, the record's machine punches with that Employee ID, leave and My HR belong to this account. Linking gives no role; roles stay under Role & Permissions. Only records that have no account yet and are not marked Exited are offered; if there are none the popup says "Every HR record already has a portal account. HR adds a new record in HR › Employees › Add Employee." If nothing is picked: "Pick the HR employee record that belongs to this person." There is no button to unlink an account again.

**Roles & Permissions** (needs Role & Permissions "View"). For an admin user it only says admins can do everything and roles don't apply. Otherwise four sections:
1. **Roles** — search box and a tick-box per assignable role (inactive roles hidden unless already held; built-in presets marked BUILT-IN). Text lists the "applies to everyone" roles every user gets automatically. Link **Manage roles →**. **Save Roles** (needs Role & Permissions "Edit"; enabled only when something changed). A non-admin cannot change their own roles, and cannot assign a role that grants permissions they do not hold themselves.
2. **Approval Roles** — who approvals are routed to (not permissions). Director is shown read-only ("✓ Director" / "Not a Director") with a link "change in Company Info →"; Directors are set in Organization › Info › Directors. Tick-boxes with hover hints: Senior manager, Department Head, Plant Head, Project Head, Purchase Head, Finance Manager, Purchase Manager, Store Manager, Production Manager, Design Manager, R&D Manager, Project Manager. **Save** needs Users "Edit"; nobody but an admin can change their own flags.
3. **Extra permissions (this user only)** — collapsed by default (Show / Hide). A Permission Matrix for one-off grants on top of roles; ticks that come from roles appear faded and locked, with the role names on hover. **Save Extra Permissions** needs Role & Permissions "Edit".
4. **Effective access** — read-only matrix of everything the user can do now (roles + extras), only modules with at least one grant, plus the list of modules they can open. Hovering a tick shows which role gives it.

**Data Access** — one row per module: module name, a dropdown (Follow roles, Own records, Own + assigned, Department, Plant / branch, Multiple plants, Entire organization) and "now: …" showing the effective level. A personal override beats every role. **Save data access** needs Role & Permissions "Edit"; applies on the user's next page load.

**Permission History** — list of permission changes for this user (summary or action, date/time).

**Login History** — "Login History · N live". One card per session: sign-in time, a badge if ended (SIGNED OUT, SIGNED OUT BY ADMIN, IDLE TIMEOUT, RENEWED, DEVICE LIMIT, DEACTIVATED, or REVOKED), last used, expiry, IP address, browser string. **Sign out everywhere** (needs Security & Sessions "Edit", shown when live sessions exist) ends every live session after confirmation.

**User Activity** — list of the user's recorded actions: action, entity type badge, summary and date/time.

**User Documents** — upload form (needs Users "Edit"):

| Field | Type | Required | Options / source of values | Rules & validation |
|---|---|---|---|---|
| Document File | file | Yes | Uploaded to SharePoint | "Select a file to upload" |
| Document Type | dropdown | Yes | ID Proof, Offer Letter, Certificate, Agreement, Other | Default Other |
| Document Name | text | Yes | | "Document Name is required" |
| Document Number | text | No | | |
| Issue Date | date | No | | |
| Expiry Date | date | No | | |
| Issuing Authority | text | No | | |
| Confidentiality | dropdown | No | Public, Internal, Confidential | Default Confidential |
| Tags | text | No | Comma separated | |
| Remarks | text | No | | |

Button **Save Document**. List rows show name, type, file name, expiry, **Open** link and **Delete** (Users "Edit", with confirmation).

### Role & Permissions (role list) — /dashboard/organization/roles

Explanation on screen: a role is a job's access — which modules, tabs and actions it allows; users get one or more roles and their access is everything their roles allow; users can delete only records they created themselves (admins can delete anything).

#### List view

Search box ("Search roles…") on name and description. Filter pills: **Custom roles** (default), **Built-in presets**, **All**.

| Column | What it shows |
|---|---|
| Role | Role name (inactive roles shown faded) |
| Description | Description |
| Type | Built-in or Custom badge; "Everyone" badge if it applies to all users; "Inactive" badge |
| Users | Number of holders, or "All" for an everyone role |

Clicking a row opens the role. **Top button:** **+ New Role** (opens /dashboard/organization/roles/new; the server requires Role & Permissions "Create" to save). Guided-tour button.

### Role page — /dashboard/organization/roles/[ref] (and /roles/new)

**Header:** role name (or "New Role"), "N permission(s) across M module(s) · held by K user(s)" or "· applies to everyone". Buttons: guided tour, **Copy** (existing roles), **Delete** (custom roles only), **← Back**. A built-in preset shows a blue note: it can be assigned but not changed; use Copy to make an editable role.

#### Create / edit form (top section)

| Field | Type | Required | Options / source of values | Rules & validation |
|---|---|---|---|---|
| Role name | text | Yes | Placeholder "e.g. Store Keeper" | At least 2 characters; must be unique (case-insensitive) |
| Description | text | No | | |
| Active | checkbox | No | Default on | An inactive role gives nobody anything |
| Applies to everyone | checkbox | No | | Every user gets the role without being assigned (e.g. Employee self-service) |

All fields are locked on built-in presets.

#### Tabs

**Permissions** — the Permission Matrix. A search box ("Search module or tab…"), **Expand all** / **Collapse all**. One card per module showing the module name and a count badge (No access, Full, or granted/total). Preset buttons per module: **No access**, **View only** (view every tab), **Contributor** (view, create, edit on every tab), **Full access** (every action on every tab, including approvals and settings). Expanded, the card is a table: one row per tab (grouped sub-tabs under a heading), one column per action (View, Create, Edit, Delete, Submit, Approve, Reject, Cancel, Export, Print, Import); a dash means that action doesn't exist on that tab. Ticking any action also ticks View; unticking View clears the row; clicking the tab name ticks/unticks the whole row. Presets save as module wildcards so they keep covering tabs added later. **Create Role** / **Save Role**.

**Data access** — one dropdown per module the role opens (Organization excluded): Own records, Own + assigned, Department, Plant / branch, Multiple plants, Entire organization. Choosing the server default removes the setting ("Not set = …"). On-screen rules: anyone always sees records they must approve; with several roles the widest access wins; a personal override on the user page beats all roles. **Create Role** / **Save Role**.

**Notifications** (shown with the Role & Permissions feature "Notifications") — pick the events this role's members are told about, and how: portal bell, email, or Microsoft Teams. A member only gets an event for a record they can open (they need the permission shown under the event and data access to that record), and nobody is notified of what they did themselves. The people named in each module's own Settings › Notifications still get those notices too. Saved with **Save Role**; read-only on a built-in preset.

**Users** (disabled until the role is saved) — for an everyone role, a note only. Otherwise a search box "Add a user — type a name or email…", the list of holders (click a name to open the user page) with **Remove**, and **Save Users** (enabled when changed; needs Role & Permissions "Edit"). **Save Users** saves only who holds the role; **Save Role** saves only the role's details and access. If one tab has unsaved changes while you are on the other, a note reminds you to save both.

**Approves in** (shown for a saved role; the tab title carries the count) — "The approval stages this role's holders take part in. Read-only — approvals are set up per document in Organization › Approval Workflows, which is the only place that decides who approves." Each row names the document, the stage and how the role qualifies (badges "Approver", "May also decide" or "Escalation"), and marks a stage where nobody else can approve ("Only approver of this stage — nobody else can approve it."). With none it says "This role isn't an approver in any workflow."

#### Visibility (what the role sees inside a screen)

Visibility is one level below the Permission Matrix. The matrix says what a role may **do** on a tab. Visibility says what a member **sees** on that screen. It only shows or hides things that already exist. Nobody can add a field, a section, a dropdown value or a column from here, and a required field never becomes optional.

**What an admin can set (per role)**

| Item | What it does | Enforced by |
|---|---|---|
| Sections | Hide a block of a form, for example "Remarks" or "Attachments" on the Purchase Requisition form | Screen only |
| Dropdown values | Give the role only some of the values of a coded dropdown, for example only "Store stock requirement" in Purpose | Screen and server |
| Table columns | Hide columns of a list, for example "Priority" in the requisitions list, or "Ship To" on the item lines of the form | Screen only |

At launch only Procurement > Purchase Requisitions has these items. Other modules are added by the developers, with no new screen needed.

**How to set it**

1. Open **Organization > Role & Permissions**, open the role (a built-in preset is read-only: use **Copy** first).
2. On the **Permissions** tab, find the tab row, for example Procurement > Purchase Requisitions. Rows that have visibility options show a chip: **Visibility: shows everything**.
3. Click the chip. A pop-up opens with three groups: **Sections** (a tick means shown), **Dropdowns** (switch **All values** off, then tick only the values this role should get; at least one must stay ticked) and **Tables** (untick a column to hide it).
4. Click **Apply**. The chip now reads like "Visibility: 1 section hidden, Purpose: 1 of 6 values".
5. Click **Save Role**. Members get the change on their next page load. **Reset to show everything** in the pop-up clears the rule.

Saving the visibility needs the same Role & Permissions "Edit" permission as the matrix.

**How roles combine.** Only the roles that open that screen (the member holds its View permission) are counted. A section or column is hidden only if **every** such role hides it. A dropdown is limited only if every such role limits it, and the member gets all values allowed by any of them. In short: the wider role wins, as with permissions. Admins and Directors always see everything. A role with no rule shows everything.

**Locked sections.** A section that holds a required field (on the PR form: Purpose & Charging, and Item Details) shows ticked and greyed with the note "Always shown (has a required field)". It cannot be hidden.

**What the server refuses**

- Saving the role with a locked section hidden: "'Purpose & Charging' holds a required field, so it can't be hidden. Leave it visible." Fix: leave that section ticked.
- Saving a dropdown with no value ticked: "Pick at least one Purpose value, or reset it to all values." Fix: tick at least one value or switch back to All values.
- Saving a rule that points to something that no longer exists: "... isn't in the current catalogue - reload the page." Fix: reload the role page and set it again.
- A member creating or editing a PR with a Purpose their role does not give: "Purpose 'Project' isn't available to your role - you can pick: Store stock requirement. Ask an admin to widen it in Organization > Role & Permissions > Procurement > Purchase Requisitions > Visibility." Fix: pick an allowed value, or ask an admin. An old PR that already holds a value the role no longer gets can still be edited, as long as that value is not changed.

**Worked example: Store Keeper sees Purpose = Store stock requirement only**

1. Open the role "Store Keeper" (make a copy if it is a built-in preset).
2. Permissions tab > Procurement > Purchase Requisitions > click **Visibility: shows everything**.
3. Under **Dropdowns > Purpose**, switch **All values** off and tick only **Store stock requirement**. Click **Apply**, then **Save Role**.
4. A Store Keeper now opens **New PR** and the Purpose dropdown offers only "Store stock requirement". If the same person also holds another role that opens Purchase Requisitions with no Purpose limit, they get all six values (the wider role wins).
5. If the Store Keeper's tool sends another Purpose anyway, the server refuses it with the message above.

**What this is not.** It does not choose which records a person sees (that is **Data access**), does not make fields required or optional, and is not a way to protect secret data: hidden sections and columns are hidden on screen only. Use permissions or Data access to protect data.

#### Statuses & workflow and server rules

- Saving shows "Role saved. Users holding it get the new access on their next page load."
- Unknown permission ids are refused. A non-admin cannot put into a role, or hand out a role with, any permission they do not hold themselves.
- Built-in presets cannot be edited or deleted.
- **Copy** asks for a new name and creates an editable copy (same permissions and data access), then opens it. Needs Role & Permissions "Create".
- **Delete** asks for confirmation. Refused while any user holds the role ("remove it from them first, or mark it inactive"). Needs Role & Permissions "Delete" and, for non-admins, having created the role.
- Every create, update, copy, delete and change of holders is written to the audit log (with before/after values).

### Approval Workflows (list) — /dashboard/organization/workflows

Explanation on screen: who approves each kind of document, in what order. The workflow decides who approves; the approver's role permissions decide whether they are allowed to. Changes apply to documents submitted after saving; documents already waiting keep their approvers.

#### List view

A filter button (**Show**: All, Customised, Approval off) and a search box ("Search…"). One card per module, listing each approval type that module has registered in code. Each row shows:
- the document type name and "<tab> tab";
- the stage chain, e.g. "Department head → Director (final approval)", or "Approval switched off — documents are approved on submit";
- the badge **⏻ Off** when approval is switched off for that document, and a badge **Custom** (saved by an administrator) or **Standard** (running on the module's built-in default).

Click a row to open the workflow editor.

**Important — approval is off until you switch it on.** Every approval workflow starts switched off (owner decision of 2026-11-07). While a workflow is off, a document submitted for approval is approved at once, with no approver. Open each document type you want controlled, review the stages, tick **Approval required** and click **Save workflow**. **Reset to default** restores the module's standard stages but also switches approval off again.

Registered types include, for example: Purchase requisition, Purchase order (Procurement); Sales order, Sales order amendment (Sales); NCR disposition, Inspection plan, CAPA effectiveness (D8), Customer complaint close / reject, Vendor approval (Trial → Approved), Vendor block / unblock (Quality); BOM revision release, Drawing / document revision release, Engineering change notice without ECR (Design); Material return, Stock adjustment, Stock transfer (Store); Work order release, BOM activation, RRV sign-off (Production); Hydraulic / pneumatic circuit, Hydraulic BOM release, Hydraulic test result (Hydraulic); Electrical component selection, Electrical drawing revision (Electrical); Manual journal voucher, Purchase invoice, Sales invoice, Debit note, Credit note, Accounting period close, Depreciation run, Financial year close (Finance); New machine, Service request closure (Service); Maintenance work order close-out; WBS acceptance (Projects); Leave request (HR). The list on screen is always the live set from the code.

### Workflow editor — /dashboard/organization/workflows/[key]

**Header:** the document type name, with the line "<Module> › <Tab> — description", and **← Back**. **Footer:** "Unsaved changes" while there are edits, **Reset to default** (needs the Approval Workflows feature "Reset to default"; confirmation "Reset to default now?" — it puts back the module's default stages and switches approval OFF straight away; unsaved edits are discarded; documents already waiting keep their approvers) and **Save workflow**. A user with only "View" sees everything read-only with the note "You can view this workflow; changing it needs Organization › Approval Workflows › Edit." Leaving the page with unsaved changes asks "Leave without saving?".

Next to the flow diagram, an **"In plain words"** card states each stage as a sentence and ends with the workflow-level rules (for example "Nobody approves their own document.").

**Flow diagram** at the top: Submitted → each stage (number, name, who approves, "all must sign" or "any one signs", "When: …" conditions, escalation hours, "skippable") → Approved. If approval is off: Submitted → Approval off → Approved. Stages with problems are red with a "N to fix" badge; conditional stages are blue. Clicking a stage scrolls to it.

#### 1. General settings

| Setting | Type | Meaning |
|---|---|---|
| Approval required | checkbox | Off = documents are approved as soon as they are submitted |
| Requester may approve own document | checkbox | Off = four-eyes: the requester is never their own approver (recommended off) |
| Different person per stage | checkbox | One person can approve only one stage of the same document |
| Approver also needs the Approve permission | checkbox | On = the resolved approver must also hold <module>:<tab>:approve (or reject for reject/return) |

Only an administrator can change these four switches; for everyone else they are greyed out with the note "Only an administrator can change this." A workflow editor who is not an administrator can still edit the stages. A note links to Organization › Delegations for approvers going on leave.

**Nobody approves under rules they wrote for themselves.** The page refuses a save in which you name yourself as an approver or escalation contact (as a specific user), or in which you would become an approver of a stage through a role, permission, Director, Senior manager or flag rule that you hold and that the saved workflow did not already give you. Ask an administrator or another workflow editor to add you or to save that stage.

#### 2. Approval stages

**Start from a template (optional)** offers: Department head; Department head, then a Director above an amount; Purchase head, then a Director above an amount; Reporting manager, then department head; Any one Director. The two "above an amount" templates ask **Director above (₹)** and name the last stage "Director (final approval)". Choosing a template (confirmation "Apply template") replaces the stages on screen only, switches approval on, switches self-approval off and, when it has more than one stage, turns on "Different person per stage". Nothing is saved until **Save workflow**.

Each stage card has **↑ Up**, **↓ Down**, **Remove** (asks "Remove this stage?" for a named stage), and these fields:

| Field | Type | Required | Options / source of values | Rules & validation |
|---|---|---|---|---|
| Stage name | text | Yes | e.g. "Department head" | |
| Approver | dropdown | Yes | Requester's reporting manager; Requester's department head; Plant head (the record's plant, else the requester's); Any company Director; Any Senior manager; Users with an approval flag (e.g. Finance manager); Specific users; Holders of a role; Holders of a permission; Person named on the record (e.g. chosen approver, project head) | |
| When several people match | dropdown | Yes | Any one of them approves; Every one must approve | |
| Users | multi-select | When Approver = Specific users | User directory | |
| Role | dropdown | When Approver = Holders of a role | Active roles | |
| Permission | dropdown | When Approver = Holders of a permission | Every approve/reject permission in the registry | |
| Approval flag | dropdown | When Approver = Users with an approval flag | Department head, Project head, Plant head, Purchase head, Senior manager, Director, Design manager, R&D manager, Production manager, Project manager, Store manager, Purchase manager, Finance manager | |
| Person on the document | dropdown | When Approver = Person named on the record | The document's user fields | "This document names no people" if none |
| Also allow holders of (optional) | dropdown | No | Nobody else, or an approve/reject permission | Holders may also decide this stage |
| Same plant only | checkbox | No | | Keep only approvers whose plant is the document's plant |
| Applies when (conditions) | rows of field / operator / value, joined by AND | No | Fields come from the document type; operators =, ≠, >, ≥, <, ≤, is one of, is not one of, is yes, is no (number operators only for numbers, yes/no only for yes/no fields); value is a dropdown when the field has fixed choices | No condition = "Always" |
| Skip this stage if nobody matches | checkbox | No | | Off (recommended) = submission is refused with the reason. A document is never approved with every stage skipped |
| Escalate after (hours) | number | No | Empty = off | 1–1440 hours |
| Escalate to | dropdown | When hours set | The late approver's reporting manager; Requester's department head; Any company Director; Any Senior manager; Specific users | Specific users needs "Escalation users" picked |

**+ Add stage** adds a blank stage. With no stages a red note says to switch "Approval required" off instead; the server refuses saving an active workflow with no stages.

#### 3. Check & preview

**Setup check** runs automatically about a second after every edit, against every active user who can raise this document ("Checked against N people"). Results:
- **Must fix** (red) — some people's documents would be refused because nobody can approve a stage for them (names and reason), or the requester is the only approver of a stage for their own documents.
- **Weak control** (amber) — approval switched off, self-approval allowed, a stage skipped for some people, more than 3 people who must all approve, every stage conditional.
- **Suggestion** (blue) — no escalation on a stage, "every Director or Senior manager must approve (usually any one is enough)", different person per stage not switched on, every stage skippable.
Each issue tied to a stage has **Go to stage**. "✓ No problems" when clean.

**Try it** — pick a Requester and fill the document's other fields, then **Preview**: shows for the saved workflow, stage by stage, the approvers who would get it ("any one"/"all"), "skipped: reason", or "submission would be refused: reason"; or "No stage applies — the document would be approved on submit".

#### 4. Save & history

**Show change history** lists who changed the workflow and when, with a summary ("Not changed since it was set up" if never saved). **Save workflow** (shows "(N to fix)" when the check found errors). Before saving, the page runs the check on the draft: a blocking problem (for example you named yourself as approver, or nobody at all could submit) stops the save with "Not saved — fix these first"; errors ask "Save with problems?" and weak controls ask "Save with weak controls?", each with **Save anyway**. After saving: the change applies to documents submitted from now on. Every save is recorded in the change history and in the audit log; a save that removes stages, switches approval off, lets people approve their own documents, drops the Approve-permission requirement or changes who approves also sends a "workflow weakened" security alert to the administrator and every Director (names of stages only).

#### Statuses & workflow (the approval engine)

- When a module submits a record, the engine checks no approval is already pending for it, works out which stages apply (conditions) and who approves each (rules, Same plant, Also allow, four-eyes exclusions). If any non-skippable stage has nobody, submission is refused with the stage name and reason. If the workflow is off or no stage applies, the record is approved immediately.
- Request statuses: pending (Waiting), approved, rejected, returned (Returned for changes), cancelled. Step statuses: waiting (Not yet), pending (Waiting), approved, rejected, returned, skipped (Not needed), cancelled.
- Stages run in order. "Any one" mode: the first approval closes the stage. "All" mode: every approver must approve. Reject or Return ends the request at once (a comment is required). Some document types also require a comment on approval.
- Who may decide: the step's approver, an active delegate of that approver, an escalation target after escalation, or a holder of the "Also allow" permission. **An administrator is never an approver by being an administrator**: an administrator who is not named as an approver cannot approve, reject or return; the only thing an administrator can do is **Reassign approver** (see below). Four-eyes ("Requester may approve own document" off) and "different person per stage" are enforced for everybody. When "Approver also needs the Approve permission" is on, deciders also need the tab's approve/reject permission. A comment is required to reject or return (and to approve on document types that ask for one).
- When approving is refused, the message names who the request is waiting for and why you cannot decide it. For an administrator it adds: "Being an admin does not let you decide it. If the approver is away or has left, use 'Reassign approver' to hand this step to someone else."
- **Reassign approver** (administrators only, for one open step): choose the step, the new approver and a reason of up to 500 characters (the reason goes on the approval trail). The administrator cannot reassign a document they raised or prepared themselves, cannot pick themselves, and cannot pick someone who is not an active user, has been exited in HR, already holds a place in the same stage, raised or prepared the document (four-eyes), lacks the Approve permission the workflow asks for, or has delegated their approvals to the administrator. When the step is open, the new approver is notified by bell, Teams and email.
- **Live approvers** (owner decision of 2026-12-07): a stage that is still open follows the setup as it is now. If a person is removed from a role, loses a permission or flag, is deactivated, or if a department head, plant head or reporting manager changes, they drop off the waiting approvals; people who now qualify are added and are notified at once if the stage is already open. Stages already decided never change. A stage an administrator reassigned by hand, or one sent back to the person who returned it, is left alone. People named directly on the workflow ("Specific users") keep their place unless deactivated, and editing a workflow itself only affects documents submitted afterwards. If nobody holds an open stage any more, the step is kept so the request is not lost and every administrator receives the notice "No approver left: <title>" — open the request and use **Reassign approver**, or fix the setup.
- **Returning a document** asks for a comment and, for purchase orders, a reason that decides who fixes what (the list on screen is "Why is it being returned?"). When an earlier stage has already approved, the approver also chooses where it goes after the fix: **Back to me only** (the approvals already given stay and it comes straight back to the one who returned it; the default) or **All approvers again**.
- Withdraw (cancel): by the requester, an admin, or anyone with the tab's Cancel permission; modules also cancel automatically when the record is deleted/cancelled.
- Escalation: a scheduled job runs every hour (at minute 5) and escalates every pending step past its "escalate after" time once, to the configured targets. The engine sends no repeated reminders for a waiting approval.
- Every submission, decision, cancellation, reassignment, approver change and escalation is written to the audit log; decisions made by a delegate or escalation target record "on behalf of" the original approver.
- Documents of the leave type use the same engine. How leave days are counted when a leave is approved is controlled by HR › Settings (see "Settings that belong to other modules" below).

### Delegations — /dashboard/organization/delegations

Explanation: while a delegation is active, the delegate can decide every approval addressed to the person who is away (all modules, one module, or one document type); decisions show "as delegate" in the approval history. Users manage their own under My Approvals; this tab lets an authorised person set one up for someone else.

#### Create form (New delegation) — needs Delegations "Create"

| Field | Type | Required | Options / source of values | Rules & validation |
|---|---|---|---|---|
| Whose approvals | single user picker | Yes | User directory, placeholder "Person going away…" | "Pick whose approvals are being delegated." |
| Approved by (delegate) | single user picker | Yes | User directory, placeholder "Stand-in…" | Must be an active user and not the same person |
| From | date | Yes | Default today | |
| To | date | Yes | Default today | Must not be before From |
| For | dropdown | No | All approvals; "<Module> — all" per module; "<Module> — <document type>" per approval type | |
| Reason | text | No | Placeholder "e.g. On leave" | |

Button **Add delegation**. Server also refuses two people delegating to each other for overlapping dates.

#### List view

Checkbox **Show ended** (ended delegations hidden by default).

| Column | What it shows |
|---|---|
| Away | Person whose approvals are delegated |
| Delegate | Stand-in |
| From | Start date |
| To | End date |
| For | Document type, "<Module> (all)", or "All approvals" |
| Reason | Reason |
| Status | active (green), upcoming (blue), ended (grey) |
| (action) | **End now** — shown when not ended and the viewer has Delegations "Edit" |

#### Statuses & workflow

Status is computed: upcoming (start date in the future), active (today within the dates), ended (end date passed or ended manually). End now sets it ended; allowed for the delegator, the person who created it, or Delegations "Edit". Creating and ending are audited.

### Security & Sessions — /dashboard/organization/security

An information box explains that sign-in uses Microsoft Entra ID; multi-factor authentication, password rules and lockout are set in the Entra admin center, not here; disabling a user in Entra or deactivating them in the portal blocks sign-in.

#### Session policy (settings)

| Field | Type | Required | Options / source of values | Rules & validation |
|---|---|---|---|---|
| Access token (minutes) | number | Yes | Default from server config | 5–120. How long a page session is trusted before it silently renews |
| Stay signed in (days) | number | Yes | Default from server config | 1–30. Days without opening the portal before the session ends. Every visit restarts the count; after it ends the portal signs the user back in with Microsoft on its own |
| Idle sign-out (minutes) | number | Yes | Default 0 | 0 = off, up to 10080 (7 days). Signs out a session nobody has used for this long |
| Devices per user | number | Yes | Default 0 | 0 = unlimited, up to 20. Signing in on one more device signs out the oldest |

#### App password lock (same card)

Text on screen: laptops share one Windows / Microsoft password, so the portal asks each user's own app password after every sign-in and after idle time. Users set it themselves at their first sign-in and reset it by email (a one-time temporary password). Five wrong tries lock it for 15 minutes.

| Field | Type | Required | Options / source of values | Rules & validation |
|---|---|---|---|---|
| App password lock | checkbox (On / Off) | Yes | | Off = Microsoft sign-in alone opens the portal |
| Lock after idle (minutes) | number | Yes | | 1–480. No mouse or keyboard for this long locks the portal |
| Minimum length | number | Yes | | 4–32. Shortest app password allowed |

Each field shows its default. **Save policy** (needs Security & Sessions "Edit"; the page shows "Unsaved changes" and a **Discard** button while there are edits); changes apply from each user's next sign-in or token refresh and are audited with old → new values.

#### Signed-in sessions

Table of live sessions (not revoked, not expired; up to 500): User (name and email), Device (browser on operating system), IP address, Signed in / renewed, Expires, App lock (Unlocked, Locked or Resetting). Actions (needs Security & Sessions "Edit"): **Sign out** (that one device, after confirmation), **Everywhere** (every session of that user, after confirmation) and **Reset app password** ("Email a temporary app password?" — the user receives a one-time temporary password by email, valid 15 minutes, enters it on the lock screen and sets a new app password; you do not see it, and their current app password keeps working until they change it). All are audited.

#### Sign-in activity

Table of the latest 200 sign-in events: When, Event (Signed in, Blocked, Signed out, Signed out by admin), Details, IP address, Device. Toggle button **Show blocked only** / **Showing blocked only**.

### Audit Logs — /dashboard/organization/audit-logs

"A read-only record of who did what, when — system-generated on every tracked action. Nothing here can be added or edited manually."

#### Dashboard cards

| Card | Value |
|---|---|
| Total Logs | Count of all audit entries |
| Today | Entries since midnight (server time, UTC) |
| Last 7 Days | Entries in the last 7 days |
| Most Active User (7d) | User with the most entries in the last 7 days, and their action count |

**Activity by Module** — one pill per module with its entry count (module taken from the entry, or inferred from the record type).

#### List view

Filters: Module (All Modules, Organization, Service Module, CRM Module, Procurement, Quality, Store, Production, Hydraulic & Pneumatic, Design, R&D, Other), Action (create, created, update, updated, delete, deleted, restored, approve, approved, reject, rejected, status_change, line_added, item_added, item_removed, member_added, member_removed), and a text search on the summary with a **Search** button. The latest 200 matching entries are shown, newest first.

Each entry card shows: #id, action, module badge, record type and id, date/time, summary and "by <user>", a **Changes** section (field, before, after — open by default when 3 or fewer fields changed; for a delete, "Record as it was before deletion"), and IP Address, Device / Browser, Session ID, and API / Application Source (Web App, or API Client (Bearer Token)).

### My Approvals — /dashboard/approvals

Open to every signed-in user. Four tab buttons:

| Tab | What it lists |
|---|---|
| Waiting for me | Every pending request the user can act on now — as approver, delegate or escalation target (count shown) |
| My submissions | The user's own submitted requests (latest 100) |
| Decided by me | Requests the user decided (latest 100) |
| My delegations | Delegations where the user is the delegator or the delegate |

Each request row shows: reference — title; document type · from requester · submitted date · amount in rupees (if any) · "on behalf of …" (when acting as delegate/escalation); status badge (Waiting, Approved, Rejected, Returned, Cancelled); **Open document** (goes to the record in its module); **Decide** (inbox) or **Details**, which expands the approval panel.

The approval panel shows the request status, every stage step with its status (Not yet, Waiting, Approved, Rejected, Returned, Not needed, Cancelled), escalation due time and comments, and the history of earlier requests. When the user can act: a comment box ("Comment (required to reject or return)") and buttons **Approve**, **Return for changes**, **Reject**. **Return for changes** opens the popup "Return for changes" (reason where the document type asks for one, a required comment "What is wrong", and, when an earlier stage has approved, "After the fix, send it to": **Back to me only** or **All approvers again**; the popup closes only through **Cancel** or its close button). An administrator who is not a named approver sees no Approve, Return or Reject buttons; while the step is open an administrator who did not raise or prepare the document sees **Reassign approver** ("Approver away or left? Hand this step to someone else — an admin never decides it"), which opens a popup with the step, the new approver and a reason. The requester (or a user with Cancel) sees **Withdraw approval request**, which asks "Withdraw approval request?" — "The approvers will no longer see it. You can submit it again later." After a request is returned, it shows on the requester's home page under "Returned to you for changes".

**My delegations** tab: the same New delegation form without the "Whose approvals" field (the user delegates their own approvals), with the note that the delegate still needs the module's Approve permission where the workflow requires it. Below, each delegation: "You → X" or "X → you", dates, scope, reason, state, and **End now** for the user's own active/upcoming delegations.

## 4. Settings / Masters

| Setting / master | Where | What it controls |
|---|---|---|
| Company master | Info | Company name, code, registrations, tax flags, branding (header, footer, watermark, colors, logo, email signature) used on generated documents; defaults (tax, plant, store, cost/profit center) |
| Directors | Info › Directors | Top approval level: the "Any company Director" approver and escalation rule, final approval on purchase orders, escalation of overdue project milestones, default signatory; the Director hierarchy; each Director's signature |
| Company stamp | Info › Directors | One company image printed with the approving Director's signature on every page of an approved purchase order |
| Financial years | Info › Financial Year | The company's financial years, open/closed status (kept consistent with Accounts year-end close), lock date |
| Branch / plant master | Branches | Plants, their addresses, operational calendar, default store and cost center, user postings (used by "Plant" and "Multiple plants" data access and "Same plant only" approvals), documents |
| Store locations | Branches › Branch Stores | Store module locations under each plant |
| Cost centers | Branches › Branch Cost Centers | Cost centers per plant (also visible to Finance) |
| Departments | Department | Departments, heads (used by "department head" approval stages and "Department" data access) and members |
| Roles | Role & Permissions | Permission Matrix grants and data access per module, and holders |
| Approval flags | User page › Roles & Permissions | Which users are Director, Department Head, Finance Manager, etc. for flag-based approval stages |
| Approval workflows | Approval Workflows | Stages, approvers, conditions, escalation and controls for every approval type in every module |
| Delegations | Delegations, My Approvals | Temporary approval hand-overs |
| Session policy | Security & Sessions | Token lifetime, stay-signed-in days, idle sign-out, devices per user |
| App password lock | Security & Sessions | Whether users must enter their own app password after sign-in and after idle time, the idle minutes and the minimum length |
| Default data scope | Server setting (DEFAULT_DATA_SCOPE) | Data access for modules a role does not set; falls back to "Own + assigned" |

### Settings that belong to other modules but affect approvals

Each module keeps its own Settings page. Two items that were released together with the live approvers on 2026-12-07 are on the HR Settings page, not in Organization. They are listed here because an administrator who sets up approvals is often asked about them.

**Leave: Sandwich rule (HR › Settings, group "Leave").** When the rule is on, weekly offs and plant holidays that fall between two days of leave are counted as leave, both inside one request and between two separate requests of the same employee (Saturday leave + Sunday off + Monday leave = 3 days). The days are charged once, to the later request. A day in the gap on which the employee actually worked breaks the sandwich. It is checked when the employee applies and again when the leave is approved, so the number of days charged at approval can differ from what the approver saw earlier if the setting or the holiday calendar changed in between. Three settings:

| Setting | Default | Choices |
|---|---|---|
| Sandwich rule | Off | Off means only working days are charged |
| Sandwich rule: which off days count | Only between two leaves (Sat leave + Sun off + Mon leave) | Also a leave between non-working days (Fri holiday + Sat leave + Sun off); Any weekly off / holiday next to a leave |
| Sandwich rule: half-day leave | Counts when it is the half next to the off days | Any half day counts; Only full-day leave counts |

The last two apply only while the rule is on. Present and half-day-present days never bring an off day in; only leave does. Editing these settings needs administrator rights or an explicit grant of HR Settings "Edit".

**Try a sandwich scenario (HR › Settings, below the settings).** A practice panel: pick one of seven ready scenarios (for example "1. Sat leave, Sun off, Mon leave") or set each day yourself (Leave — full day, first half, second half; Present; Half-day present; Holiday; Weekly off; Holiday — worked; Weekly off — worked; **+ Add day** for up to 31 days), optionally choose "Which off days count" and "Half-day leave" (each starts at "Saved setting"), and the panel shows for every day "Counted as leave (sandwich)", "Leave: N day" or "Not counted", with a sentence such as "Sandwich applies: 1 weekly off / holiday day counted as leave. Total 3 leave day(s)." Nothing is saved. If the Sandwich rule is off, the panel says so: "The Sandwich rule is OFF in Leave settings, so real leave requests are not charged this way until it is turned on." The tester uses the same rule as real leave requests, so it is the safe way to check a policy before switching it on. This panel is about leave days only; there is no practice panel for approval workflows other than **Try it** in the workflow editor (section "Workflow editor" above).

**Time settings in hours and minutes.** Duration settings on a module Settings page (today, the twelve time-evaluation and overtime settings of HR) are shown as "9 h", "9 h 30 min" or "15 min" and are typed in two boxes, **h** and **min** (minutes up to 59 when hours are shown), instead of as a total number of minutes. A value outside the allowed range is refused with the allowed range in hours and minutes, for example "must be between 1 h and 24 h — enter hours and minutes in that range." The session policy on Security & Sessions is not one of these: it still takes minutes and days as plain numbers.

## 5. Permissions

Permission ids have the form organization:<tab>:<action>. Admins (role "admin", or Azure tenant Global Administrators, who are made admin automatically at sign-in) pass every check. Everyone else is denied unless a role or an extra grant gives the permission. Any action on a tab implies View.

| Tab key | Tab | Actions available | What they unlock |
|---|---|---|---|
| info | Company Info | view, edit | View company info, Directors, addresses, contacts, FYs, documents / edit all of them and manage Directors (two features of this tab: "Directors", and "Legal & Registration and Tax Configuration tabs") |
| branches | Branches | view, create, edit, delete | View branches / add a branch / edit branch, addresses, stores, cost centers, documents, user postings, activate/deactivate / delete (own records only unless admin) |
| department | Department | view, create, edit, delete | View / add department / add or remove members and edit / delete (own records only unless admin) |
| users | Users | view, create, edit | View users and user pages / Sync from Microsoft (Entra ID) / activate, deactivate, approval flags, user documents, plant assignments |
| roles | Role & Permissions | view, create, edit, delete | View roles, catalog, a user's effective permissions and data access / create and copy roles / edit roles, holders, a user's roles, extra permissions and data access / delete roles |
| workflows | Approval Workflows | view, edit | View workflows / save workflows. Features of this tab: "Preview & check a workflow" (view), "Reset to default" (view, edit), "Change history" (view) |
| delegations | Delegations | view, create, edit, delete | See everyone's delegations / create one for someone else / end anyone's delegation |
| security | Security & Sessions | view, edit | View policy, sessions, sign-ins / save policy, sign users out (also "Sign out everywhere" on the user page) |
| audit_logs | Audit Logs | view | View audit logs and stats |
| access_reviews | Access Reviews | view, edit | View campaigns / start or close a campaign and decide any line |
| grc | Access Risk (SoD) | view, edit | View the rules and the report / record or withdraw a mitigation |
| monitor | System Monitor | view, edit | View background jobs, system errors and denied access / re-run a job |
| cockpit | Cockpit | view | View the Management Cockpit (administrators and Directors always can) |

The Mobile App tab has no permission: it is for administrators only.

Additional rules:
- Organization is not a portal "app": the sidebar link appears for anyone with any organization view permission.
- The branch list is also readable by Users viewers and Store users (pickers); the department list by Branches viewers, Users viewers and Store users; cost centers by Branches viewers and Finance users.
- Plant user assignments: Branches or Users permission (view/edit) either works.
- Only an admin can make someone admin, remove admin rights, or change an admin's account. Nobody can deactivate themselves or change their own admin role.
- A non-admin cannot change their own roles, extra permissions or approval flags, and cannot grant (in a role, to a user, or by assigning a role) any permission they do not hold themselves.
- A person who is not an administrator, even with the Directors feature "Edit", cannot add or remove themselves as a Director or change their own place in the Director hierarchy.
- Delete anywhere in this module follows the company rule: Delete permission and the record was created by you (admins excepted).
- My Approvals and one's own delegations need no permission.
- Data scope levels (per module, per role, with a per-user override): Own records, Own + assigned, Department, Plant / branch, Multiple plants, Entire organization; the widest across roles wins; approvers always see records they must approve.

## 6. Documents, Notifications & Integrations

**Documents:** this module generates no Word or PDF documents. Company, branch and user documents are uploaded files stored in SharePoint (opened through the Open link); upload is refused if SharePoint is not configured. Company branding, registrations, company stamp and Directors set here are used by other modules when they generate letters, invoices and certificates.

**Notifications (from the approval engine):**
- When a stage becomes active: "Approval needed: <title>" to each approver and their active delegates — bell, Microsoft Teams and an approval email.
- When a step is escalated: "Escalated: <title>" to the escalation targets (bell, Teams and email) and "Overdue approval: <title>" to the late approver (bell and Teams).
- When approvals are handed over (for example on an HR exit) or an administrator reassigns a step, or a person is added to an open stage because the setup changed: "Approval needed" to the new approver — bell, Teams and email.
- When a request is approved or rejected by someone other than the requester: "<reference> <outcome>" to the requester — bell only. When it is returned: "<reference> returned for changes" — bell and Teams by default (the channels follow the role's Notifications tab).
- When nobody holds an open stage any more: "No approver left: <title>" to every administrator — bell and Teams.
- When a workflow is saved or reset: "Approval workflow changed" to holders of Approval Workflows "View" who subscribed (bell by default); a weakening save or a reset also sends a security alert to the administrator and every Director.

**Approval emails.** The approval email carries the document's details and two buttons, **Approve** and **Reject**. A button opens a short confirm page where the approver may add a comment (a reason is needed to reject) and presses the final button; nothing is decided by merely opening the link. The page needs no portal sign-in: the link is personal to the approver, works for 72 hours, and must not be forwarded. There is no Return button in the email; returning for changes is done in the portal. Emails are sent only after the change is saved, and only when the company mail sender is configured and the person has notifications switched on.

**Audit:** company/branch/department edits are audited automatically; Directors and the Director hierarchy, roles (with before/after), role holders, user changes, activation/deactivation, department membership, delegations, security settings, session sign-outs, sign-ins and blocked sign-ins, workflow saves and every approval action are written to the audit log shown on Audit Logs.

**Integrations and links to other modules:**
- Microsoft Entra ID (Azure AD): single sign-on; nightly and manual "Sync from Microsoft (Entra ID)" create/update users, branches (from office location), departments (from department) and first branch assignments; Global Administrators become portal admins; deactivated users are not re-activated by sync.
- HR: an HR employee profile with locked organisation fields owns the user's plant and department (Azure sync does not overwrite them); users exited in HR cannot be re-activated here. HR lists only HR employee records; it does not create or link portal accounts. An administrator links an account to its HR record from Users › the user › User Details › **Link HR employee**, and from then on that record's attendance, leave and My HR belong to the account.
- Devices: Android app versions are published on the Mobile App tab (administrators only). The Windows app installer is uploaded by the administrator from the Windows app page (profile menu › Windows app); users download it from the same page. The Microsoft Teams app package is uploaded in Teams, not in the portal; version 1.8.0 of the package asks Teams to grant location access to the portal tab, so a copy installed from an older package has to be replaced by uploading the new package before location works inside Teams. Details are in the security reference "Security settings, System Monitor and device apps".
- Accounts / Finance: financial year open/closed status must agree with Accounts year-end close; cost centers are shared with Finance.
- Store: store locations are created under branches here; branch and department lists feed Store pickers.
- Every module: permission checks (Permission Matrix), data scope, and approval routing for all registered approval types (Procurement, Sales, Quality, Design, Store, Production, Hydraulic, Electrical, Finance, Service, Maintenance, Projects, HR).
- My Approvals "Open document" links to the record's page in its own module.
