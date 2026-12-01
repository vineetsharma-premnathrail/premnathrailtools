---
doc_id: ERP-USR-002
title: Premnathrail Portal - Administrator manual
category: USR
status: Draft
version: 2.0
owner: Vineet Sharma (Project Lead)
audience: Portal administrators, HR and IT staff who manage users and access
last_verified: 2026-11-25
review_cycle: Monthly
---

# Premnathrail Portal - Administrator manual

## 1. About this manual
This manual covers organization setup and day-to-day administration: company, branches, departments, users, roles and data access, approval workflows, notifications, module settings, security, monitoring and imports, with a periodic checklist at the end. Employee tasks are in [user-manual.md](user-manual.md). The earlier edition of this manual described a single "admin" switch and a fixed module list per user; the portal now works through roles, and this edition replaces it.

All screens are under **Organization** in the left menu unless stated. You see only the tabs your role allows. `[Screenshot: ...]` marks pictures to be added.

## 2. Who administers the portal
- A **portal administrator** is a user whose account role is admin. Administrators see every module and every Organization tab, and they can change the settings that remove approval controls.
- Other people can administer a part of the portal when their role carries the matching Organization tabs (for example Users, or Role & Permissions). The **Organization** menu item appears for administrators and for anyone with View on at least one Organization tab.
- By owner decision on 2026-11-04, being an administrator does not make a person an approver. An administrator can reassign an approver, but does not approve by being admin.
- A Microsoft (Azure) global administrator is not automatically a portal administrator.
- Authority comes from the ticked grant in the role matrix alone (owner decision 2026-11-14). A flag such as Department Head only decides who receives an approval; it never grants permission.

## 3. The Organization tabs
| Tab | Use it to |
|---|---|
| Info | Company details, legal and tax registration, Partners, financial years, documents |
| Branches | Plants and branches, their heads, users and documents |
| Department | Departments, their members and who each person reports to |
| Users | See everyone, open a person to set roles and approval roles |
| Role & Permissions | Create roles, tick what each can do, set data access and notifications |
| Approval Workflows | Decide who approves each kind of document |
| Delegations | See and manage approval hand-overs |
| Security & Sessions | Session rules, app password lock, signed-in sessions, sign-in log |
| Audit Logs | The record of changes |
| Access Reviews | Periodic review of who has access |
| Access Risk (SoD) | Combinations of access that should not sit with one person |
| System Monitor | Background jobs, errors, denied access |
| Cockpit | Overview for administrators |
| Mobile App | Publish Android app versions (portal administrators only) |

`verify:` The screens Audit Logs, Access Reviews, Access Risk (SoD), Cockpit, Delegations (admin view) and Mobile App were not read for this edition; only their names and permissions are stated.

## 4. Company setup (Info)
**Who can do this:** people with Edit on Info. **Time:** 30 to 60 minutes the first time.

1. Open **Organization > Info** and click **Edit**.
2. Work through the tabs: **Basic**, **Address**, **Legal & Registration**, **Tax Configuration**, **Contacts**, **Financial Year**, **Branding**, **Documents**, **Defaults & Controls**. `[Screenshot: company edit tabs]`
3. Required fields carry a red star (for example **Legal Name**).
4. On the list tabs (Address, Contacts, Financial Year, Documents) each row saves on its own with its Save button.
5. **Legal & Registration**, **Tax Configuration**, **Financial Year** and **Documents** show only to people with the matching feature grant.

**Partners.** Who is a Partner is set only in the Partners tab of Company Info. Partners are the top approval level: use them for final approval, escalation and signatory. A user's page shows "Partner" read-only.

**What happens next:** company values appear on generated documents and in approvals. `verify:` which documents use which field.

**If you see an error:** the red box names the field and the rule. Fix that field and save again.

## 5. Branches and departments
**Branches**
1. Open **Branches** (list "All Branches") and click **Add Branch**. `[Screenshot: branch list]`
2. Fill the branch form and save. Open a branch to add its users and documents. The branch head you set there is used by workflow stages that route to the plant head.
3. A person's branch is shown on their user page and in the Users list.

**Departments**
1. Open **Department**. Each department lists its members.
2. Use **Reports to** on a member to choose their reporting manager. This reporting line drives approval routing and the task team. By owner decision on 2026-11-03 it is not tied to HR leave or claims.
3. The department head flag is set on the user page (see section 6).

## 6. Users
### 6.1 How accounts appear
There is no manual "create user" form. An account is created the first time a person signs in with their company Microsoft account, or when you run the Microsoft sync. A new person has no module access until you give a role.

**Run the sync**
1. Open the Users page that has the button **Sync from Microsoft (Entra ID)**. `[Screenshot: sync button]` This list (tabs **All Users**, **Active Users**, **Inactive Users**) is the one reached with **← Back** from a user's page. `verify:` there is no link to it from the Organization > Users list.
2. Click the button and confirm **Sync now**. The portal pulls names, emails, designations and departments, and adds new joiners.
3. Only people with Create on Users see the button.

**If the sync fails:** the message "The Microsoft (Entra ID) sync failed — check the app has directory-read permission in Entra and try again." means the Microsoft app registration lacks directory read permission. This is fixed by whoever manages Microsoft Entra, not inside the portal.

### 6.2 Give a person access
**Who can do this:** people with Edit on Users and on Role & Permissions. **Time:** 2 minutes.
1. Open **Organization > Users**, search by name or email, and click the person. The page opens with tabs **User Details**, **Roles & Permissions**, **Data Access**, **Permission History**, **Login History**, **User Activity**, **User Documents** (each shows only if you may see it). `[Screenshot: user page]`
2. Open **Roles & Permissions**. Tick the roles the person should hold. The role "Everyone" (default role) applies to all users and cannot be unticked.
3. Click **Save Roles**. The message says the person gets the new access on their next page load.
4. Under **Approval Roles** tick the flags that route approvals to this person (for example Director, Department Head, Plant Head, Purchase Head, Finance Manager, Store Manager). These flags are not permissions. Click **Save**.
5. If someone needs one extra right on top of their roles, use **Extra permissions** and click **Save Extra Permissions**. Prefer a proper role.
6. If the system warns of an access conflict (separation of duties), read the reason and follow your company rule before confirming.

**What happens next:** the person's menu and tabs change within about a minute, or on reload.

### 6.3 Switch a person off or on
1. Open the person's page and click **Deactivate User** (or **Activate User**). You cannot deactivate yourself.
2. If the person is an approver, the portal asks "Deactivate an approver?" and explains the effect. Reassign their approvals first, then choose **Deactivate anyway** only if you are sure.
3. A deactivated person cannot sign in ("Your account has been deactivated. Contact an administrator.").

### 6.4 People who left
When HR records an exit, sign-in is disabled automatically and the person sees the "employment was closed" message. A returning employee needs HR to complete a joining event in HR > Lifecycle.

## 7. Roles, grants and data access
### 7.1 What a role holds
Open **Role & Permissions**, then a role. The tabs are **Permissions**, **Data access**, **Notifications**, **Users** and **Approves in**. `[Screenshot: role editor]`
- **Permissions** is a matrix: module, then tab, then feature (sub-tab, section, sensitive figure or action), then the actions (view, create, edit, delete, submit, approve, reject, cancel, export, print, import as offered). The full catalogue is generated in [../12-reference/permissions.md](../12-reference/permissions.md).
- **Sensitive features** (for example prices, costs, statutory IDs) have their own tick. Without it the figures are blanked on screen.
- **Data access** sets, per module, how many records the holder sees: Own, Own + assigned, Department, Plant, Multiple plants or Entire organization. A second column sets which of those records they may change; it is never wider than what they see. If no level is set, the default applies and an amber note says so. People always see records they must approve.
- **Notifications** picks the events the role is told about and the channel (bell, email, Microsoft Teams). See section 9.
- **Users** lists holders; add or remove people and click **Save Users**.
- **Approves in** (read-only) shows the workflow stages where holders take part. Approvers themselves are set only in Approval Workflows.

### 7.2 Create or change a role
1. Click **+ New Role**, or open an existing one.
2. Built-in presets cannot be changed. Click **Copy**, enter a name for the editable copy (for example "Store Keeper – Plant 2"), and work on the copy.
3. Tick permissions, set Data access and Notifications, then click **Save Role**.
4. If you also changed holders, click **Save Users**. The two Save buttons save different parts; an on-screen warning reminds you if one is pending.
5. **Delete** removes a role after confirmation.

**What happens next:** holders get a bell notification; open pages pick up new access within a minute or on reload.

**Good practice:** build roles per job (store keeper, buyer, BD executive), not per person; use Entire organization data access sparingly; review the Approves in tab before deleting a role.

## 8. Approval workflows
**Who can do this:** people with Edit on Approval Workflows. By design every document type has one workflow, and roles only name approvers. All workflows start switched **off** (owner decision); until you switch one on, documents of that type are approved as soon as they are submitted. The list of document types is generated in [../12-reference/approval-types.md](../12-reference/approval-types.md).

1. Open **Approval Workflows**. Documents are grouped by module. Each row shows the stages in order, and a badge **Standard** or **Custom**, plus **Off** when switched off. Use **Filter** to show Customised or Approval off. `[Screenshot: workflow list]`
2. Click a document type to open its workflow. Edit the stages and who approves at each (a named person, a role, a flag such as Plant Head, or users with a flag).
3. Use **Preview** to see who would approve for a chosen requester, and **Check** to test your edit. Saving runs the check first; warnings are listed in "Save with problems?" or "Save with weak controls?" so you can fix them or choose **Save anyway**.
4. Click **Save workflow**. Changes apply to documents submitted after you save; documents already waiting keep their approvers.
5. **Reset to default** returns to the built-in stages. **Change history** shows who changed what and when.
6. Switches that remove a control (switching a workflow off, allowing self-approval) can be changed by portal administrators only.

The workflow decides who approves; the approver's role permission decides whether they are allowed to. Make sure each approver holds Approve on the right tab.

**Delegations.** Staff hand over their approvals in **My Approvals > My delegations**. Administrators can see and manage them in **Delegations**. Approval emails to approvers carry Approve and Reject buttons that open a confirmation page.

## 9. Notifications
- **By role:** Role & Permissions > a role > **Notifications**. A person receives an event only for a record they can open, and never for what they did themselves.
- **By module:** each module's gear > Settings can name people who also receive that module's notices.
- **By person:** each user can switch their own notifications off from the bell.
- **Channels:** bell, email and Microsoft Teams. Approvals, reminders and assignments use bell and Teams; results use the bell (owner decision 2026-11-03).
- Scheduled reminders (for example approval escalations, PO overdue, R&D task reminders) come from background jobs; see section 11. The event catalogue is generated in [../12-reference/notification-events.md](../12-reference/notification-events.md).

## 10. Settings per module
Each module with settings has a **gear** next to the bell (never a tab). It appears only for people who may view or edit the module's settings. Modules with a gear in the code: Service Module, CRM, R&D, Procurement, Store & Inventory, Quality, Maintenance, Design, HR & Admin, and Finance & Accounting (`verify:` placement for Finance).

1. Click the gear. The settings page lists each setting with a one-line explanation.
2. Change the value and save. **Reset to default** returns a setting to its starting value.
3. Settings differ per module (for example item types and units in Store, categories and payment terms in CRM). The module documents in `docs/02-modules` describe them.

## 11. Security
Open **Security & Sessions**. Sign-in is by Microsoft Entra ID, so multi-factor sign-in, password rules and account lockout are set in Entra, not here. The button **Open Entra admin** goes there.

**Session policy** (each field shows its allowed range and default when changed):
| Setting | Meaning |
|---|---|
| Access token (minutes) | How long a page session is trusted before it renews silently |
| Stay signed in (days) | Days without opening the portal before the session ends. Every visit restarts the count. After it ends the portal signs the person in again with Microsoft |
| Idle sign-out (minutes) | 0 means off. Signs out a session nobody used for this long |
| Devices per user | 0 means unlimited. A new device signs out the oldest |

**App password lock.** Users set their own app password at first sign-in and it is asked after each sign-in and after idle time. Settings: **App password lock** (On or Off; Off means Microsoft sign-in alone opens the portal), **Lock after idle (minutes)**, **Minimum length**. Five wrong tries lock it for 15 minutes. Click **Save policy** to save; **Discard** drops unsaved changes.

**Signed-in sessions.** The table lists each live session (user, device, IP address, signed in or renewed, expires, app lock state). Actions: **Sign out** (one session), **Everywhere** (all devices of that user), **Reset app password** (emails a one-time temporary password valid 15 minutes; you cannot see it).

**Sign-in activity** lists signed in, blocked, signed out and signed out by admin, with **Show blocked only**.

**Other checks:** **Audit Logs** (changes), **Access Reviews**, **Access Risk (SoD)**. `verify:` details not read.

**If you see an error:** messages such as "Could not sign out that session." or "Could not save security settings." include the reason; fix it and try again.

## 12. Monitoring and jobs
Open **System Monitor**. `[Screenshot: monitor]`
- **Background jobs**: each job with its last run, result and schedule. **Run now** appears for jobs that are safe to repeat; others show "Scheduled only" and run at their next time. The list of jobs is generated in [../12-reference/scheduled-jobs.md](../12-reference/scheduled-jobs.md). Repeated failure of a job notifies administrators.
- **System errors**: each error has an error reference. Search by reference, message or exception. Users quote the reference; open it to see the full request.
- **Denied access**: who was refused what, to spot missing grants or misuse.
- Use **Filter** for the period (24 hours, 7 days, 30 days, 90 days). Run history, errors and denials older than 90 days are removed by a clean-up job.

## 13. Imports
Imports exist on several lists (for example Item Master, stock, customer organizations, inquiries and tenders, service requests, vendors, assets). For each:
1. Click **Import**, then **Download template**.
2. Fill the template and keep the headings. Only `.csv` and `.xlsx` are accepted.
3. Choose the file and click **Import**.
4. Read the result: lines added and **Skipped: N** with "Where" and "Why it was skipped". Correct and re-import.
Duplicate rules differ per import (for example, a machine is a duplicate by serial number); see the module documents. Importing does not send emails. Give Import only to people who need it.

## 14. Android app
Every signed-in user can open **Get the Android app** from the profile menu. Portal administrators publish app versions in **Mobile App**. `verify:` the publishing steps (page not read).

## 15. Periodic checklist
| When | Check |
|---|---|
| Daily | System Monitor: failed jobs, new system errors. Blocked sign-ins in Security & Sessions. Pending requests for access |
| Weekly | New joiners: run the sync, give roles. Leavers: deactivated or exited by HR. Approvals stuck with absent approvers (Delegations, reassign) |
| Monthly | Access Reviews. Access Risk (SoD) conflicts. Roles with Entire organization access. Workflows still switched off that should be on |
| Quarterly | Session policy and app lock values. Partners list in Company Info. Review audit logs of permission changes |
| On change | Reorganisation: update Departments and Reports to, branch heads, workflows. Financial year: add the new year in Info |

## 16. Common administrator messages
| Message | Meaning and fix |
|---|---|
| Failed to Load Users | The list did not load; use Reload or check the connection and your own access |
| Microsoft sync failed | See section 6.1 |
| No users match your filters / search | Clear the search or the status tab |
| Deactivate an approver? | The person approves something; reassign first |
| Save with problems? / Save with weak controls? | The workflow check found issues; review them |
| Role saved. Its holders are told by a bell notification | Normal; access refreshes within a minute |

## Open points
- `verify:` Audit Logs, Access Reviews, Access Risk (SoD), Cockpit, Delegations (admin view), Mobile App and the module settings pages were not read in detail.
- `verify:` The Sync button sits on the older Users list (`/dashboard/users`), not on Organization > Users. Product gap for the owner.
- `verify:` Default values of the session policy and app lock are shown on the page, not in this manual.
- `verify:` Which documents take which Company Info fields.
- The earlier edition of this manual (admin role switch, `assigned_apps`, ERP sub-permissions, six approval roles) no longer matches the code.

## Related documents
- [user-manual.md](user-manual.md), [faq.md](faq.md), [guide-library.md](guide-library.md)
- [../12-reference/permissions.md](../12-reference/permissions.md), [../12-reference/approval-types.md](../12-reference/approval-types.md), [../12-reference/notification-events.md](../12-reference/notification-events.md), [../12-reference/scheduled-jobs.md](../12-reference/scheduled-jobs.md)
- [../04-security/permission-matrix.md](../04-security/permission-matrix.md), [../04-security/security.md](../04-security/security.md)
- [../11-decisions/0005-role-ui-visibility-rules.md](../11-decisions/0005-role-ui-visibility-rules.md)
