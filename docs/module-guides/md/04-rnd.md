# R&D Module

Last verified against the application code: 2026-12-07.

The R&D (Research & Development) module is where the R&D team receives customer requirements from the Business Development (BD) team, works on them, and sends back a formal technical answer. In the company's core business flow (Customer → BD → **R&D** → Design/EHP → BOM → Store/Purchase → Production → QC → Dispatch → Commissioning → Machine → Service → Finance), R&D sits directly after BD. A requirement arrives in R&D when BD clicks "Send Technical Requirement to R&D" on a CRM Inquiry or Tender. R&D gives it an R&D ID (for example RDR-2026-0001) and a revision number (R0 for the first send, R1, R2 … when BD changes the requirement later). The R&D head accepts the requirement; after that R&D can give tasks, upload a Technical Offer (a Word or PDF file that the R&D head releases to BD so BD can quote against it), and answer BD (a final response, a question back to BD, or "Close without response"). The module also holds R&D's own Prototype / Research projects (with their tasks, members, budget card and attachments), the R&D Tasks board that shows every R&D task in one place, a document library, and seven engineering calculators with a saved Calculation History. (Experiments & Tests and Prototypes with a BOM and "Release to Production" were removed on 2026-11-17.)

## 1. Navigation Tabs

The R&D sub-nav sits at the top of every R&D page. A tab only shows if the user has View permission on its Permission Matrix key (shown in brackets below). The Settings page is not shown as a text tab. It appears as a round gear icon on the right of the nav, next to the guided-tour button and the notification bell, and needs R&D › Requirements › "R&D Settings (gear)".

| Tab | Route | What it opens |
|---|---|---|
| Dashboard | /dashboard/rnd | R&D dashboard: counters, recently received requirements and ongoing projects. (rnd:dashboard) |
| Requirements | /dashboard/rnd/requirements | Inbox of CRM Inquiries and Tenders sent to R&D, each with an R&D ID. (rnd:requirements) |
| R&D Tasks | /dashboard/rnd/tasks | Every R&D task (requirement tasks, Prototype tasks and Project tasks) with filters, summary tiles and Create Task. (rnd:tasks) |
| Prototype / Research | /dashboard/rnd/projects | List of R&D projects, with + New R&D Project. (rnd:projects) |
| Documents | /dashboard/rnd/documents | R&D document library across projects. (rnd:documents) |
| Engineering Tools | /dashboard/rnd/tools | Landing page with a card for each calculator and for Calculation History. (rnd:all) |
| Settings (gear icon) | /dashboard/rnd/settings | R&D Settings: shows who the R&D head is and where the Technical Offer team is given. Read-only. |

Calculators open from the cards on the Engineering Tools page; while a calculator is open the Engineering Tools tab stays highlighted. Each calculator card and page needs View on its own key:

| Tool | Route | Permission key |
|---|---|---|
| Braking | /dashboard/rnd/braking | rnd:braking |
| Hydraulic | /dashboard/rnd/hydraulic | rnd:hydraulic |
| Qmax | /dashboard/rnd/qmax | rnd:qmax |
| Load | /dashboard/rnd/load-distribution | rnd:load_distribution |
| Tractive | /dashboard/rnd/tractive-effort | rnd:tractive_effort |
| Vehicle | /dashboard/rnd/vehicle-performance | rnd:vehicle_performance |
| Spline | /dashboard/rnd/spline | rnd:spline |
| History | /dashboard/rnd/history | rnd:history |

Pages that belong to R&D but are not tabs:

- A single task opens on its own page from R&D Tasks (/dashboard/rnd/tasks/requirement/… or /dashboard/rnd/tasks/project/…); see "Task page" in Section 3.
- The R&D tasks of a Project Management (All Projects) project, or of a past machine, open at /dashboard/rnd/project-tasks/… and /dashboard/rnd/machine-tasks/… from the "By project / requirement" view of R&D Tasks.
- The Experiments & Tests and Prototypes pages no longer exist (removed 2026-11-17).
- /dashboard/rnd/project-work is an old link. It redirects to the company-wide Ongoing Projects page (/dashboard/ongoing-projects), keeping any ?id= that was in the link.

## 2. Dashboard

Route: /dashboard/rnd. Needs R&D app access. Heading "Research & Development" with the line "Requirements from the business team, ongoing projects and your tasks at a glance." The page loads three things separately, so a missing permission on one part only hides that part:

- The project numbers from the backend endpoint /rnd/dashboard (needs rnd:dashboard view; limited to the user's R&D data scope).
- The requirement list (the same list as the Requirements tab). If the user has no access to Requirements, the requirement counters and card are hidden.
- The user's open tasks: requirement tasks assigned to the user plus project tasks assigned to the user.

If the dashboard numbers fail to load, a red box shows the real error.

### Counter chips (top row)

Each chip is a link; clicking it opens the page named below.

| Chip | Number | Opens |
|---|---|---|
| Requirements | All requirements the user can see | Requirements tab |
| Awaiting review | Requirements whose latest revision is still "Awaiting R&D review" | Requirements tab |
| Ongoing projects | Prototype / Research projects with status Active whose stage is not Closed (deleted projects never count) | Prototype / Research list |
| On hold | Projects with status On Hold | Prototype / Research list |
| My open tasks | Open requirement tasks plus open project tasks assigned to the user | R&D Tasks |
| Overdue | Open tasks of the user whose due date is before today | R&D Tasks |

### Recently Received Requirements

Shows up to 6 requirements (same order as the Requirements list). Each row shows the R&D ID, the customer name and product joined with "·", the date it was last sent to R&D, and a status pill (Awaiting R&D review, Accepted by R&D, Returned to BD, Responded, Closed by R&D, Superseded). If there are none the card says "No requirements yet — they arrive, with an R&D ID, when the business team sends a Technical Offer Request."

**Actions:** "View all" opens the Requirements tab; clicking a row opens that requirement's page.

### Ongoing Projects

Shows up to 6 ongoing projects (status Active, stage not Closed), most recently updated first. Each row shows the project number, title, lead name and a stage pill (Initiation, Research, Development, Feasibility, Handover, Closed). If none, the card says there are no ongoing R&D projects.

**Actions:** "View all" opens the Prototype / Research list; clicking a row opens that project.

## 3. Screens

### Requirements — /dashboard/rnd/requirements

The inbox of customer requirements that BD sent from CRM. A requirement is a CRM Inquiry or Tender that has been sent to R&D at least once. Heading "Requirements" with the line "Customer requirements sent from CRM, each with an R&D ID and revisions — open one and accept it.", followed when it applies by "[n] waiting for your review", "[n] awaiting your response ([n] overdue)" and "[n] edited in CRM since last sent."

Who sees which rows: the R&D head(s), people with R&D › Requirements › "Technical Offer team (every requirement)", and administrators see every requirement. Everyone else is governed by the R&D data access of their role (Organization › Role & Permissions): with Department access or wider they see every requirement; with Own or Own + assigned they see only the requirements on which they hold a task or gave a task. A note above the list states the scope that applies. People outside R&D (for example Design) who hold a task on a requirement can open it, view and download it, and work on their task. Requirements still list for people whose role hides a column; a role can hide the columns Rev, Source, Customer, Product / Tender, R&D Response, BD Owner and Last Received (Role editor › R&D › Requirements › Visibility). R&D ID and Status always show.

#### List view

Filters (all apply automatically; search waits a quarter of a second after typing):

- Search box: "Search by R&D ID, inquiry/tender ID, product or customer…".
- Source: two round choices, "Inquiries only" and "Tenders only". Picking neither shows both; clicking the picked one again clears it.
- Filter button (funnel) with one field, "Assigned": Everyone's, "Waiting for my review" (the user may accept it), or "Awaiting my response" (an open, accepted request the user may answer).
- List tabs with counts: **Pending** (waiting for review, accepted and being worked on, or with BD), **Completed** (R&D responded to CRM), **Closed / Cancelled** (closed without a response, or replaced by a newer send), **All**.

Rows needing the user's review come first, then rows are sorted by R&D ID, lowest first. An Urgent requirement has a light red row.

| Column | What it shows |
|---|---|
| R&D ID | The R&D ID (RDR-year-number). Tags: "Review" (waiting for the user to accept it), "New revision" (BD sent a changed requirement), "With BD" (R&D asked BD for details; R&D's due date is paused). |
| Rev | R0, R1, R2 … the revision number. |
| Status | Awaiting review, Accepted, Returned, Responded, Closed or Superseded. |
| Source | "Inquiry" or "Tender" and its ID. The ID opens the CRM page only for people who may open CRM inquiries. |
| Customer | Customer organization name. |
| Product / Tender | Product (inquiry) or tender name, with the category underneath. |
| R&D Response | A short state coloured by how it stands: for example "5d left", "Due today", "2d late", "Waiting for BD", "Done on time", "Done · 3d late", "With BD", "Closed", "Re-sent", "Taken back". Under it: "Team", "You" or the person's first name, and the due date as dd/mm ("due paused" while BD owes an answer). "Not assigned" if there is no request. |
| BD Owner | BD owner of the CRM record. |
| Last Received | Date and time it was last sent to R&D, and "by [name]". |

**Row actions:** click the row to open the requirement page.

There is no "New Technical Offer" button here any more. Technical Offers are uploaded on the requirement itself (see the Technical Offers tab).

#### View page — /dashboard/rnd/requirements/[inquiry or tender]/[signed id]

The link uses a signed reference; an edited or invalid link shows an "Invalid link" message with "Back to requirements". A notification link can add ?tab=tasks, documents, technical-offers or timeline to open that tab directly (older links for milestones, departments, discussion or access land on the nearest tab).

**Header:** the R&D ID (and, for sends made before 2026-10-30, the old TOR number), "Inquiry"/"Tender" and its ID (opens CRM for people who may open it); the title (product for an inquiry, tender name for a tender); "[customer] · last sent [date time]". **← Back** button top right.

**Review bar:** R&D ID, "Revision R1 · RDR-…-R1", a status pill (Awaiting R&D review, Accepted by R&D, Returned to BD, Responded, Closed by R&D, Superseded), "Sent by [name] · [date time]" and who reviewed it. When there is more than one revision, one pill per revision. Tasks, Technical Offers and the response open only after the latest revision is accepted; until then the bar says "Waiting for the R&D head to accept it. Tasks, offers and the response open after it is accepted."

- **Accept** (button; for the R&D head, or a person with R&D › Requirements › Review › Approve). Confirm dialog "Accept [revision]?" — "Accepting commits R&D to this requirement. BD is told, and R&D can then give tasks, upload a Technical Offer and respond to CRM." An administrator can accept only when also named as an R&D head. Only the latest revision can be accepted. "Return to BD" no longer exists; an older returned revision still shows its reason ("Returned to BD: …").
- When BD sent a changed requirement (R1 or later, still awaiting review), a blue box shows "BD sent [revision] on [date]", the reason (Customer changed requirement, Correction of BD's mistake, Other), BD's note, the changed fields, and each changed field with "Before" and "Now". "BD fixed a typo on [date] before acceptance." appears when BD corrected a typing mistake before R&D accepted.

**Assignment strip** (when there is an R&D request): the headline says what is next: "Waiting for R&D to accept this requirement", "CRM is waiting for your response", "Waiting for the R&D head to respond", "Waiting for [name] to respond", "Waiting for BD to send the details", "Response sent to CRM" or "Closed by R&D — no response needed"; then "Requested by [name] · Due [date]" with "(n days left / due today / n days overdue)". While BD owes details the due date shows "paused until BD replies". A status pill follows (Awaiting R&D, Overdue, Waiting for BD, Responded on time, Responded late, Closed by R&D, Superseded by re-send, Taken back by BD). Buttons for a person who may answer (the R&D head, an administrator, or the engineer named on an older request) while the request is open:

- **Respond to CRM** (disabled with the reason until the requirement is accepted). Opens the response form (below).
- **Close without response** — for when R&D has nothing to share. Opens a popup "Close without response" with "Reason *" (at least 10 characters, for example "Standard product — no R&D input needed") and the button "Close requirement". BD is notified and can send the requirement again later. Before acceptance only a person who may accept can close it.

**Response form** ("Respond to CRM" popup). Choose the response type:

| Field | Type | Required | Rules & validation |
|---|---|---|---|
| Response type | Two choices: "Final response" or "Ask BD for more details" | Yes | "Ask BD for more details" keeps the request open and pauses R&D's due date; BD replies with the details and a new due date (no new revision). It is not offered while a question to BD is already open. |
| Response remarks (or "Details R&D needs") | Long text | Yes | At least 10 characters: "Write your response to BD (at least 10 characters), e.g. feasibility, deviations or the answer itself." |
| Reason for delay | Long text | Yes, only when today is past the due date | "This response is late — it was due on [date]. Enter the reason for the delay." |
| How did BD give the details | Choice: Portal, Phone, Email, Meeting | Yes, only when a question to BD is open and the final response is given | "Pick how BD gave you the details …" |
| What BD told | Long text | Yes, in the same case | At least 10 characters. No delay reason is needed while R&D was waiting for BD. |

Buttons: Cancel; **Submit Response to CRM** (or **Send question to BD**). The BD owner is notified. The form carries no file upload: add response documents on the Documents tab and click "Share with BD".

**Questions to BD:** when R&D has asked BD for details, a card lists each question ("R&D asked for more details — [name] · [date time]"), BD's reply (or "What BD told R&D" when R&D noted it), the channel, the new R&D due date and any reply documents.

**Edited warning** (orange box): shown when CRM edited the requirement after the last send. It explains that the Requirement tab shows current CRM values and asks the user to ask the BD owner to re-send if the changes affect the offer.

**Tabs:** Requirement, Tasks, Technical Offers, Documents, Timeline. A tab shows only if the role has View on the matching feature of R&D › Requirements (Tasks, Technical Offers, Documents, Timeline).

##### Requirement tab

One card with label-and-value rows (empty values show "—"). A role can hide the blocks Customer & contact, From CRM (commercial) and Product requirement.

1. **Product Requirement** (inquiry) or **Tender Details** (tender):

| Field (inquiry) | Meaning |
|---|---|
| Product | Product the customer wants |
| Specification | Product specification |
| Project Details | Project details |

| Field (tender) | Meaning |
|---|---|
| Tender Name | Name of the tender |
| Tender No. | Tender number |
| Category | Tender category |
| Authority | Tendering authority |
| Tender Value | Currency and value |
| Submission Date | Bid submission date |
| Pre-bid Meeting | Pre-bid meeting date |

2. **Customer** — Organization, Type, City / State; and **Contact Person** (Name, Designation, Department, Mobile, Email) if the record has a contact.
3. **From CRM** — BD Owner, CRM Status, Priority (Standard or Urgent), Last sent to R&D.
4. **Revisions** — one row per revision: its code, a status pill, "Sent [date time] by [name]", who reviewed it and when, and, for R1 and later, "Changed from R[n]: [fields]" with **See changes** / **Hide changes**, which shows the old value (before) and the new value (now) side by side.

##### Tasks tab

The task board of the requirement (described under "Task board" below). New tasks wait until R&D has accepted the latest revision; until then "Add Task" is off and the page says "Accept the requirement first (…)." The Assignee list holds every active person that the role's "Assign to" rule allows (placeholder "Select person in R&D…"). Anyone with R&D › Requirements › Tasks › Create who can open the requirement may give tasks. A person who may not see every task (R&D data access Own or Own + assigned) sees only their own tasks and their sub-tasks. Giving someone a task automatically opens the requirement to them for viewing and downloading.

##### Technical Offers tab

R&D's formal technical answer to the requirement. It is uploaded, never created in the portal. The tab text reads: "R&D's answer to this requirement — upload the final Word or PDF file. The R&D head releases it to the BD team (they can then quote it) or returns it with a reason."

- **Upload Technical Offer** (for the R&D head and people with R&D › Requirements › Technical Offers › Create, once the requirement is accepted). Popup "Upload Technical Offer" with **Title \*** (for example "Technical Offer — 600 mm platform trolley"), **Offer date \*** (printed on the quotation), **Notes** (optional context for the reviewer) and **Offer file** (one Word .docx or PDF file; other types and empty files are refused with the reason). Button **Upload Offer**. A typed-but-not-saved form is kept as a draft.
- The offer number is "TO-" plus the Inquiry/Tender ID (for example TO-INQ-2026-0042); revisions add -R1, -R2.
- Each offer row shows the number, a status pill, the title, "Dated [date] · by [name] · [date time]", the file name and size, "released by [name] on [date time]", Notes, "Quoted in: [quotation numbers]", and the tag "Based on an earlier revision" when BD sent a newer revision of the requirement after the offer.

Statuses: **Upload needed** (nothing uploaded yet, or the head returned it) → **Pending release** (uploaded, waiting for the R&D head) → **Released to BD** → **Superseded** (when a later revision is released).

| Button | Who | When | What it does |
|---|---|---|---|
| Download | Anyone who may download on this requirement | A file exists | Downloads the uploaded file. |
| Release to BD | R&D head (with Technical Offers › Approve) | Pending release | Confirm dialog "Release [number] to the BD team?". The BD team is notified and can quote against it; the offer is locked from now on; an offer released earlier becomes Superseded. The person who uploaded the offer cannot release it themselves ("somebody else must sign it off"); with only one head, an administrator names a second R&D head in Organization › Department. |
| Return for changes | R&D head | Pending release | Prompt "Return [number] for changes?" with the reason (at least 10 characters, for example "Add the deviation on wheel diameter and upload again"). The uploader sees the reason on the offer and uploads a corrected file. |
| Upload revision / Upload corrected file | Uploaders | "Upload revision" on a released offer; "Upload corrected file" on an offer that needs a new upload | Opens the upload popup; the new file becomes the next revision. A new revision cannot be uploaded while the latest offer is pending release; the page says to wait for the head's decision. |
| Delete | Uploader or R&D head | Offer not released yet | Confirm dialog; removes the offer record. A released or superseded offer cannot be deleted because a quotation may cite it. |

People without upload rights see "No Technical Offer uploaded yet. The R&D head, or people given the Technical Offer team permission in Organization › Role & Permissions, upload it." BD can also upload its own offer on the CRM inquiry or tender; such an offer is quotable at once and R&D cannot change it.

##### Documents tab

Every file on the requirement that the user may see, in one searchable list. Files uploaded by R&D stay inside R&D until someone clicks "Share with BD".

- Search: "Search file name, uploaded by, task…". A Filter button has the field "Category".
- Group chips with counts: All, Business team (CRM) (the requirement files BD sent), Tasks (task brief and work files), R&D (R&D's own documents, Technical Offer files and response files).
- Each row: a group pill, the category (a person who uploaded the file or the R&D head can change it in the row), file name, where it came from and size, the uploader and date-time.
- **Share with BD** (on R&D and task files, for anyone who may open the file): lists the file under the inquiry's or tender's Internal Documents in CRM, for everyone who can see that record. It can be done at any time, before or after the response. The BD owner is notified. A shared file shows "Shared with BD"; the person who shared it or the R&D head can click it to stop sharing. Files sent as R&D's response stay with BD.
- View / Download buttons appear only for people with the Download right; otherwise a note says to ask the R&D head.
- **Upload documents** (needs the Upload right and R&D › Requirements › Documents › Create). Popup "Upload Documents" with **Category \*** (Customer Specification, Technical Specification, Reference Standard, Drawing, Calculation, Test Report, Datasheet, Other; one category for all files of the upload; "Technical Offer" is set only by the Technical Offers tab) and **Files \***. Button **Upload**.

##### Timeline tab

A read-only list of everything that happened, newest first and grouped by day: revisions from BD (with what changed), reviews (accept), the requirement itself, tasks, responses, questions to BD, Technical Offers and documents. Search "Search who, task, file…" and chips by type with counts.

##### Task board (used on requirements and on projects)

The board is a flat list of tasks. There are no milestones and no department chips. Above the list: "Tasks ([n])", chips **All**, **Pending**, **Completed**, **Overdue**, **Assigned to me**, **Given by me** (each with a count; a chip with no tasks is hidden), a search box "Search task, person, status or date…" (matches title, details, checklist, assignee, status, priority and dates such as 16/10/2026) and the button **Add Task** (shown to people who may give tasks). If there are no tasks the board says "No tasks yet" and shows the same button.

The table has the columns **#**, **Task Name**, **Assignee**, **Given by**, **Priority** (Standard or Urgent), **Due Date**, **Status** and **Progress** (a bar and a percentage). Under a task name small notes show "Requirement changed", "Sub-tasks n/n", the checklist count, the file count and "Approval waiting". Open tasks come first (overdue first, then soonest due); completed and cancelled tasks sink to the bottom. Sub-tasks are indented under their main task. **Status** is one chip: Cancelled, Completed, Overdue, Approval pending, or the assignee's work status (Not started, In progress, On hold).

**Add Task** opens the popup "Create Task" (on a requirement or project page; "Create Task" on the R&D Tasks page is described separately below):

| Field | Type | Required | Options / source of values | Rules & validation |
|---|---|---|---|---|
| Task Name | Text (max 200) | Yes | Free text | "Give the task a title — what should be done." |
| Description | Long text | No | Free text | What is needed back, references, constraints. |
| Assignee | Searchable dropdown | Yes | Requirement: people the role's "Assign to" rule allows. Project: the project's Team Members only. | "Pick who should do this task." |
| Start Date | Date | No | Date picker | Must be on or before the due date. |
| Due Date | Date | Yes | Date picker | Cannot be in the past ("Due Date is in the past — pick today or a later date."). A sub-task cannot be due after its main task. |
| Priority | Dropdown | No | Standard (default), Urgent | — |
| Status | Dropdown | No | Not started (default), In progress, On hold | This is the work status; the Completed state is separate. |
| Checklist | List of steps (max 300 characters each) | No | Type a step and press Enter or click "Add"; × removes | All steps must be ticked before the task can be completed. |
| Attachments | Files | No | File picker; for a sub-task or when editing, also "Or pick files already given" (the main task's files and the requirement's or project's documents; a copy goes on the task) | — |

**Buttons:** Cancel, **Create Task**. A form that was typed but not saved is kept as a draft and offered again.

**Opening a task.** Click a row. The board changes to a split view: the task list on the left and the task on the right. The header shows the task name, its state chip, "Given by [name] on [date]", the button **Edit** (for the person who gave the task, the R&D head or project lead, with the Tasks › Edit right, while the task is open), Previous / Next arrows and a close (×) button that returns to the table. A sub-task shows "Sub-task of [main task]".

The task has these tabs:

- **Overview:** Description; Checklist (n) with "x / n completed", each step a tick box (the assignee, or whoever reviews the task, ticks; the tooltip shows who ticked it and when); Latest activity with "See all (n)"; **Task Information** (Status, Priority, Assignee, Start Date, Due Date with "(re-dated n×, was [date])", the completion date, and Progress); **Related Items** (Requirement, Main task, Sub-tasks, Files, Approvals). Progress follows the ticked checklist steps; without a checklist the assignee or reviewer types a whole number from 0 to 100 and clicks **Save progress** ("Progress must be a whole number from 0 to 100."). Completing a task sets 100%. If BD has sent a newer, not yet accepted revision of the requirement, an open task shows "The requirement changed since this task was created — check the latest revision before you continue."
- **Sub-tasks** (n of n completed): a table of sub-tasks with a button **Add Sub-task** for the assignee of a main task. The main task can complete only when every sub-task is completed or cancelled.
- **Files:** the files given with the task ("From the person who gave the task"), the assignee's work ("Work & updates from the assignee") and files sent with approval requests ("With approval requests"). Each file has **View** and **Download**, and the buttons **Replace** and **Delete** described below. The button **Upload files** lets the assignee, or the person who gave the task, add files.
- **Approvals:** the approval requests of the task, described below.
- **Activity:** a timeline, newest first: who did what, when, what they wrote, and old and new due dates.

**Actions and when they appear:**

| Button | Who sees it | When | What it does |
|---|---|---|---|
| Complete task | Assignee | Task open | Popup "Complete Task": "What you did \*", "Reason for the delay \*" if overdue, optional "Attach work". Blocked if sub-tasks are still open, an approval request is pending, or checklist steps are not ticked (the message names them). Closes the task; the person who gave it is notified. |
| Work status list (Not started, In progress, On hold, Completed) | Assignee, or whoever reviews the task | Task open | Changes how the task stands. Choosing **Completed** opens the same Complete Task form: the person who gave the task, or the R&D head or project lead, can complete it on the assignee's behalf; the assignee is notified and the task can be reopened. |
| Add update | Assignee | Task open | Popup "Add Update": "Update / remarks" (or just attach files). The task stays open; the person who gave it is notified. |
| Share files | The person who gave the task (when not the assignee) | Task open | Popup "Share Files": attach files or write a note; the assignee is notified and the files show under "From the person who gave the task". |
| Ask for approval | Assignee | Task open and no request pending (otherwise the button reads "Approval pending" and is disabled) | Popup "Ask for Approval": "What do you need approved? \*" and optional files. Goes to the person who gave the task (and the R&D head for top-level requirement tasks) as a bell and Microsoft Teams notification. The task stays open. |
| Need more time / Reason & new date | Assignee | Task open ("Reason & new date" in red when overdue) | Popup "Need More Time": "Reason it isn’t complete \*" and "New completion date \*" (must be after the current due date). The new date becomes the due date; the original stays on record; the person who gave the task is notified. |
| Sub-task | Assignee of a top-level open task | Task open | Popup "Add Sub-task" (same form; assignees as above; the date cannot be after the main task). The creator of a sub-task reviews it. |
| Edit | Person who gave the task, R&D head (requirement) or project lead / admin (project) | Task open | Popup "Edit Task" (name, description, assignee, dates, priority, status, checklist, and files when the user may share). Changes are recorded in Activity and the assignee is notified. |
| Reopen | Person who gave the task / head / lead | Task completed | Popup "Reopen Task": "What still needs to be done \*"; "New due date" is required if the due date has passed. The assignee is notified. |
| Cancel task | Person who gave the task / head / lead | Task open | Popup "Cancel Task": "Why is it cancelled? \*". Its open sub-tasks are cancelled too. The assignee is notified. |
| Delete task | Person who gave the task / head / lead | Task cancelled | Confirm dialog "Delete cancelled task": the task, its history, approval requests and its own files (and its cancelled sub-tasks) are removed for good. Files shared from the main task or from the documents stay where they are. |
| Approve / Reject | Person who gave the task / head / lead (not the assignee) | Approval pending | Remarks are optional to approve and required to reject ("Enter why you reject it — the assignee needs to know what to change."). The requester is notified. The task stays open. |
| Withdraw request | The person who asked | Approval pending | Withdraws the request. |

An assignee whose task is past its due date sees a red note: use "Reason & new date" to give the reason and a new completion date, or complete the task with a delay reason.

The Tasks tab of a role can be limited by the role's rights (Create, Edit, Approve, Cancel); a button the role does not have is hidden. An administrator does not decide approval requests just by being an administrator; only the person who gave the task, or a named R&D head or project lead, decides.

Task statuses: Open → Completed (by the assignee, or on their behalf) → can be Reopened (back to Open); Open → Cancelled → can be Deleted. Work status (Not started / In progress / On hold) applies only while open. Approval request statuses: Waiting for decision, Approved, Rejected, Withdrawn.

**Delete and Replace on task files.** On the Files tab of a task, a file shows the buttons **Replace** and **Delete** to the person who uploaded it, the person who gave the task (for a sub-task also the main task's giver and assignee), the R&D head (requirement tasks) or the project lead / project manager (project tasks), and an administrator. **Replace** opens the file picker; the new file takes the place of the old one, with the same task and the same place in the list (the file record is kept; it does not become a new file). **Delete** asks in a confirm dialog "Delete file": "Remove “[file name]” from this task? This can't be undone from here." Buttons are hidden for everyone else, and the server checks again. If it refuses, the page shows the reason, for example "You can delete only the task files you uploaded — '[file]' was uploaded by [name]. Ask them, the person who gave the task or the project lead / R&D head to delete it." Replace and delete on a requirement task are written to its Activity ("Replaced file …", "Removed file …"). Deleting a file from a task does not remove it from the requirement's own Documents tab.

### R&D Tasks — /dashboard/rnd/tasks

Heading "R&D Tasks" — "Tasks on requirements, on prototype / research projects and on projects from Project Management — create, track and see progress." People without R&D › R&D Tasks › "All R&D tasks & analytics" (and who are not R&D heads or administrators) see only the tasks assigned to them or created by them, and the page says so. R&D tasks on a Project Management project are given and tracked here; Project Management shows them read-only on the project's Tasks tab, and its own tasks stay in Project Management › My Tasks.

Toolbar: **+ Create Task** (needs rnd:tasks Create), a search box "Search task, R&D ID, project or person…", a Filter button, two date boxes "Due from" and "Due to", and **Clear**. The Filter button has these fields:

| Field | Values |
|---|---|
| Project / requirement | "Prototype / Research · …", "All Projects · …" (running projects and past machines, by PEW code) and "Requirement · [R&D ID]" |
| Assigned user | Everyone, or one person |
| Department | The person's department |
| Type | Requirement, Prototype or Project |
| Status | Pending (open, not overdue), Overdue, Completed, Cancelled (cancelled tasks are hidden unless picked) |
| Priority | Standard, Urgent |
| Completion progress | 0% — not started, 1–49%, 50–99%, 100% — done |

List tabs with counts: **Open** (pending and overdue), **Given by me** (open tasks the user gave to someone else), **Completed**, **All**.

Summary tiles over the same filtered set: **Total**, **Pending**, **Completed**, **Overdue**, **Average progress**. Cancelled tasks are left out of the tiles and of progress.

Three views: **By task**, **By person**, **By project / requirement**.

| By task column | What it shows |
|---|---|
| Task | Title (with "Requirement changed since this task was created" when a newer revision waits for acceptance) |
| Type | Requirement, Prototype or Project |
| Project / Requirement | The R&D ID or project number (opens the requirement or project), with the title underneath |
| Assignee, Department | Who does it and their department |
| Priority | Standard or Urgent |
| Status | Cancelled, Completed, Overdue, or Not started / In progress / On hold |
| Progress | Bar and percentage |
| Start, Due, Completed on, Days overdue | Dates; days overdue in red for open tasks |

"By person" lists, per person and department, the counts Tasks, Pending, Completed, Overdue and a Progress bar. "By project / requirement" lists the same for each project or requirement and opens it on click. The table shows 100 tasks per page with Previous and Next.

**Row actions:** click a task row to open the task on its own page; the By project view opens the requirement, project or machine page.

#### Create Task (from R&D Tasks)

Popup "Create Task" — "Give R&D work to a person — on a requirement R&D has accepted, on a prototype / research project, or on a project from Project Management."

| Field | Type | Required | Options / source of values | Rules & validation |
|---|---|---|---|---|
| Task type | Three choices: Requirement (default), Prototype, Project | Yes | — | Choosing another type clears the record and assignee. |
| Requirement | Searchable dropdown | Yes, for type Requirement | Requirements the user can open whose latest revision is accepted, shown by R&D ID | If the list is empty the form explains why (no accepted requirement the user can open). |
| Prototype / Research project | Searchable dropdown | Yes, for type Prototype | Active projects inside the user's R&D data access, by RND number | The user must be a lead of the project, an administrator, or hold a role that ticks task Create with the project inside their Edit scope. |
| Project (All Projects) | Searchable dropdown | Yes, for type Project | Every project in Project Management › All Projects and past machine, by PEW code | Only the R&D head(s), the project's project manager, management, or an administrator may give R&D tasks here. The task stays R&D work. |
| Task Name | Text (max 200) | Yes | — | "Give the task a title — what should be done." |
| Details | Long text | No | — | — |
| Assignee | Searchable dropdown | Yes | People for the chosen record, after the role's "Assign to" rule | A hint explains when the user may not give tasks on the chosen record. |
| Start Date | Date | No | — | Must be on or before the due date. |
| Due Date | Date | Yes | — | Cannot be in the past. |
| Priority | Dropdown | No | Standard (default), Urgent | A role can limit the values offered. |
| Checklist | Steps | No | Type a step and press Enter | Progress then follows the ticked steps. |
| Attachments | Files | No | — | — |

Buttons: Cancel, **Create Task**. A role can hide the optional sections of this form (Role editor › R&D › R&D Tasks › Visibility).

#### Task page — /dashboard/rnd/tasks/requirement/[signed id] and /dashboard/rnd/tasks/project/[signed id]

One task on its own page, so the person doing the work sees only the task: brief, checklist, updates, approval requests, complete and sub-tasks. The page shows "R&D Tasks", "Task" and the parent line (Requirement, Prototype / Research, Project or Machine with its reference and title). Buttons: **Open requirement →** (on a project task it reads "Open prototype / research →", "Open project →" or "Open machine →") when the user may open that page too, and **← Back** (to R&D Tasks). The task view is the one described under "Task board" (without Previous / Next / close). An edited or invalid link shows "Invalid link" with "Back to R&D Tasks".

### Prototype / Research — /dashboard/rnd/projects

R&D's own projects (internal research, a new prototype, or work to improve a project or machine already built).

#### List view

Toolbar: **+ New R&D Project** (needs rnd:projects Create), a search box "Search by project number, title, or objective…", a Filter button (Stage: Initiation, Research, Development, Feasibility, Handover, Closed; Status: Active, On Hold, Cancelled; Priority: Standard, Urgent; Origin: Existing Projects, New Project) and **Clear**. The list shows only projects in the user's R&D data scope (by default, projects the user created, leads or is a team member of); a note above the table states the scope.

| Column | What it shows |
|---|---|
| ID | Auto number RND-[year]-[0001] |
| Title | Project title |
| Origin | Why the project exists: Existing Projects, New Project or "Not recorded" |
| Priority | Standard or Urgent |
| Status | Active, On Hold or Cancelled |
| Lead | Lead name(s) |
| Target End | Target end date, or "Not decided" |

A role can hide the columns Origin, Priority, Lead and Target End. The list is sorted by project number, lowest first.

**Row actions:** click the row to open the project.

#### Create form — /dashboard/rnd/projects/new

Page "New Prototype / Research Project" — "Start a prototype / research project — what it should achieve and who works on it." **← Back** top right. Needs rnd:projects Create. A form that was typed but not saved is kept as a draft.

Section "Project Origin" (required — "Why does this project exist?"):

| Field | Type | Required | Options / source of values | Rules & validation |
|---|---|---|---|---|
| Origin | Two cards: Existing Projects, New Project | Yes | Existing Projects = fix or improve a project / machine already built (complaint, NCR, service issue, cost or production). New Project = a new product, process or technology. | "Pick the project origin — why this project exists (Existing Projects or New Project)." |
| Existing project being improved | Searchable dropdown | Yes, for Existing Projects | Search by PEW number, model or client | "Pick the existing project being improved (PEW number) — Project Origin › Existing Projects." |
| Reason | Dropdown | Yes, for Existing Projects | Customer complaint, NCR (non-conformance), Service report / field issue, Cost reduction, Production difficulty | "Pick the reason for the improvement …" |
| Who proposed it and why | Long text | Yes for New Project; optional for Existing Projects | Free text | "Fill 'Who proposed it and why' in Project Origin — it is required for a New Project." |

A New Project also needs at least one proof document in Attachments (the proposal, management note, cost study or production report): "Attach at least one proof document in Attachments — the proposal, management note or study behind this New Project."

Section "Project Initiation":

| Field | Type | Required | Options / source of values | Rules & validation |
|---|---|---|---|---|
| Project Title | Text | Yes | Free text | "Project title is required." |
| Objective | Long text | Yes | What the project should achieve and why | "Objective is required — describe what this R&D project should achieve." |
| Scope | Long text | No | In / out of scope, key deliverables | — |

Section "Priority & Schedule":

| Field | Type | Required | Options / source of values | Rules & validation |
|---|---|---|---|---|
| Priority | Dropdown | No (default Standard) | Standard, Urgent | A role can limit the values offered. |
| Start Date | Date | No | Defaults to today | — |
| Target End Date | Date | No | Blank = "Not decided" | "Target end date can't be before the start date." |

Section "Budget" (optional):

| Field | Type | Required | Options / source of values | Rules & validation |
|---|---|---|---|---|
| Finance budget | Dropdown | No | Budgets that Finance created | When picked, the amount is set by Finance and purchases charged to this project are booked on it. |
| Budget amount (₹) | Number | No | Shown only when no Finance budget is picked | 0 or more: "Budget amount must be a number of rupees (0 or more), or leave it blank." Finance then opens a development budget with the first purchase charged to this project. |

Section "Project Members":

| Field | Type | Required | Options / source of values | Rules & validation |
|---|---|---|---|---|
| Project Leads | Multi-select chip picker (search name or email) | No | User directory after the role's "Pick project lead & team" rule; defaults to the creator | A person cannot be both lead and team member. |
| Team Members | Multi-select chip picker | No | User directory | Only Team Members can be given top-level tasks. |

Section "Remarks" (optional, long text) and section "Attachments" (optional; **required** as proof for a New Project): a file drop area for any file type, several at once, duplicates ignored. Files are uploaded to the project's documents after the project is saved (type "Other").

**Buttons:** Cancel, **Create Project**. On success the project opens on its Tasks tab. New projects start at stage Initiation, status Active. If the project saves but a file fails, a red box lists each failed file with its reason and an "Open project" link (Create is then disabled to avoid duplicates).

#### View page — /dashboard/rnd/projects/[signed id]

**Header:** the project number. Buttons: **Edit** (rnd:projects Edit), **Delete** (rnd:projects Delete, within data scope), **← Back**. A green "Changes saved." appears after an edit.

**Tabs:** Overview, Members, Tasks (needs View on Project tasks), Documents, Timeline. A link with ?tab=tasks or ?tab=timeline opens that tab.

**Overview tab** (a role can hide each block): the summary (project title, objective, then "[priority] · [start] → [target end] · Lead: [names]"); "Why it exists" (Existing Projects / New Project), the linked source record when there is one (opens its page), "Existing project being improved", "Product", "Reason", "Who proposed it and why"; "Scope"; "Team Members" and "Remarks"; "Attachments" (click a file to open it) with **Manage in Documents**; "Created [date]". If the origin is not recorded, a project lead or administrator sees **Set origin**. Below the card, the **Budget & spend** card shows the Finance budget code and Budget, Committed ("Purchase orders not yet invoiced"), Actual spent and Available (red when over budget) with a progress bar; or "Nothing charged yet — Finance opens the budget with the first purchase charged to this project."; or "No budget yet — use Edit to pick a budget Finance created, or type an amount." If your role does not have R&D › Prototype / Research › Budget & costs and you cannot edit projects, the card says "Costs are hidden for your role (R&D › Prototype / Research › Budget & costs). Ask an admin if you need to see the budget."

**Members tab:** "Project Members" — "Project Leads manage the members and give tasks to the team. Only people listed here can be given tasks on this project." A table with Name, Role on project (Project Lead or Team Member), Email and Department; clicking a row opens that person. **Edit members** (needs rnd:projects Edit) opens a popup with Project Leads and Team Members pickers and the button **Save members** ("Could not save the project members. Check that each person still has an active account, then try again.").

**Tasks tab:** the task board (see Requirements › Task board). Labels: due date "Due Date", assignee placeholder "Select team member…". Project leads and administrators, and people whose role ticks Project tasks › Create for a project inside their Edit scope, give top-level tasks; tasks can only go to Team Members. The assignee can split a task into sub-tasks for anyone on the team (members and leads). Notifications: see Section 6.

**Documents tab:** "Attachments (n)" — **+ Upload Document** (popup "Upload Document": Title \*, Type (Specification, Drawing, Test Report, Research Note, Process Document, Other), Version, Description, Files \* — every file is filed under the same title, type and version; button **Upload**). Each row shows the type pill, title and "Rev [version]", file name, size, uploader and date, **View** and **Delete** (confirm dialog; also deletes the file from SharePoint). Delete is for the person who uploaded the file, and for project leads and administrators, and needs rnd:documents Delete. Uploading needs rnd:documents Create or rnd:projects Edit.

**Timeline tab:** a read-only list of what happened on the project, newest first, with search and chips by type.

Stage, status, feasibility study and handover checklist exist in the database but are not shown or editable on this page, and no screen changes them. verify: whether any screen or process moves a project to Handover or Closed (the matrix has an "approve" action on Prototype / Research).

#### Edit

Clicking **Edit** opens the full-page form "Edit R&D Project" (same sections and order as Create: Project Origin, Project Initiation, Priority & Schedule, Budget, Project Members, Remarks, Attachments). Same validation as Create (the proof document is checked only on create). **Discard** reverts; **Save changes** saves, reloads, and shows "Changes saved." Changing leads updates who can manage tasks and files.

#### Delete

Confirm dialog "Delete this project?". The server refuses only if the project still has attachments or documents: "Can't delete [project number]: it still has [n] attachment(s)/document(s). Delete those first — attachments are in the project's Attachments section." (Delete the files on the Documents tab, then delete the project.) Deletion is a soft delete kept for audit.

#### Statuses & workflow

- Status: Active, On Hold, Cancelled.
- Stage: Initiation → Research → Development → Feasibility → Handover → Closed (set to Initiation on creation; not changeable from the current screens).

### Engineering Tools — /dashboard/rnd/tools

Heading "R&D Engineering Tools" — "Calculation tools for braking, hydraulics, load capacity, and traction analysis." One card per tool the user may open (Braking Calculator, Hydraulic Calculator, Qmax Calculator, Load Distribution, Tractive Effort, Vehicle Performance, Spline Calculator, Calculation History), each with a one-line description. Clicking a card opens it. With no calculator permission: "You have no calculator access yet. Ask an administrator to grant the calculator tabs you need under R&D in the Permission Matrix."

Common behaviour of every calculator:

- Every successful **Calculate** is saved automatically to Calculation History with a default name (for example "Braking — 11280kg @ 50km/h").
- Opening a saved calculation from History (link with ?load=) fills every field with the saved inputs and recalculates (without saving again).
- "Import CSV" buttons read a simple two-column CSV (key,value) and fill matching fields.
- Errors show in red with the real reason from the server.

### Braking Calculator — /dashboard/rnd/braking

Title "Braking Performance Calculator", tag "DIN EN 15746-2", "Rail & Road Braking Performance Analysis". After a calculation, four stat cards: GBR (%), Max Braking Force (kN), Vehicle Mass (kg), Reaction Time (s).

| Card / Field | Type | Required | Default / options | Rules |
|---|---|---|---|---|
| Document Details: Doc No., Made By, Checked By, Approved By | Text | No | BRK-001, blank | Printed on the reports. |
| Vehicle Data: GVW (kg) | Number | Yes | 11280 | Must be above 0. |
| Max Speed km/h (comma separated) | Text | Yes | 50 | At least one valid speed. |
| Driving Wheels | Number | Yes | 4 | At least 1. Braked Wheels shows the same value (read-only). |
| Reaction Time (s) | Number | Yes | 1 | — |
| Wheel Dia (mm) | Number | No | 730 | — |
| Track Data: Track Standard | Radio | — | CUSTOM, IR, HSR | IR/HSR fill curve, super-elevation, cant and gauge presets. |
| Max Gradient (comma separated) | Text + unit radio | Yes | 33, unit 1 in G (also Degree, %) | At least one value ≥ 0. |
| Max Curve (m), Super-elevation (mm), Max Cant (mm), Gauge (mm) | Number (read-only) | — | From the preset | — |
| Road Parameters (only with Road Mode): Road Speed km/h, Road Gradient (% or °), Friction Coefficient (μ) | Text / number | No | 30; 5 %; 0.7 | — |
| Brake Configuration: Brake Type | Radio | — | Disc Brake, Tread Brake | — |
| Calculate | Radio | — | Force, Distance, Detail | Force: "Total Stop Distance (m)" with Standard = Custom or EN Standard (auto). Distance: "Target Stopping Distance (m)" (default 50) — solves the required deceleration and force. Detail: click any result row to see the step-by-step calculation. |
| Control & Actions: Mode | Tick box | — | Road Mode | Adds road scenarios. |
| Scenarios | Tick boxes | — | Straight, Moving Up, Moving Down | Filters the result rows shown. |
| Options | Tick box | — | Show GBR % | Adds a GBR column. |

**Buttons:** Calculate; Inputs (CSV of inputs); Outputs (CSV of results); Word Report (.docx); PDF; History (opens Calculation History). "Import CSV" on Vehicle Data and Track Data.

**Results table** ("Calculation Results", row count): Mode, Gradient, Scenario, Speed km/h, v m/s, App. Force kN, Grav. Force kN, Net Force kN, Decel m/s², Brake Dist m, Total Dist m, Std Dist m, (Distance mode: Req. Decel m/s², Req. Force kN), Compliance (✓ PASS / ✗ FAIL against the EN standard distance; N/A for road rows), GBR %. Side table "EN Std. Distances" lists the maximum stopping distance per speed.

### Hydraulic Calculator — /dashboard/rnd/hydraulic

Title "Hydraulic Motor Calculator". Buttons top right: Export Report (.docx), Download PDF.

Calculation Mode (radio): Pump & Motor (cc), Speed (km/h), Motor Pressure, Gear Ratio. Only the fields used by the chosen mode are shown, grouped in cards Vehicle Data (with Import CSV), Hydraulic Motor, Track Parameters (with Import CSV) and Pump.

| Field | Default |
|---|---|
| Weight (t) | 18.500 |
| Total Axles | 2 |
| Wheel Dia (mm) | 560 |
| Target Speed (km/h) | 35 |
| Max Vehicle RPM | 2700 |
| Split Shaft PTO Ratio | 1 |
| Eng. Gear Box Ratio | 3.5 |
| Axle Gear Box Ratio | 5.1 |
| Total Motors / Motor/Axle / Total Drive Axles | 2 / 1 / 2 |
| Pressure (bar) | 150 |
| Motor Mech Eff (%) / Motor Vol Eff (%) | 95 / 95 |
| Motor Displacement (cc) | 28 |
| Max Motor RPM | 500 |
| Slope (%) / Curve (degree) | 0.0 / 0.0 |
| Pump Vol Eff (%) / Pump Mech Eff (%) | 95 / 95 |
| Total Pumps / Pump Displacement (cc) | 1 / 65 |

After a calculation, Motor Displacement and Pump Displacement show "Suggested: [x] cc" with a **Use** button that copies the suggestion into the field. **Execute Calculation** runs it; the result report shows in a terminal-style panel "hydraulic_output.log".

### Qmax Calculator — /dashboard/rnd/qmax

Maximum permissible wheel load on a rail. Cards:

| Field | Type | Default | Rules |
|---|---|---|---|
| Material Selection (σB) | Tiles | 880 (Grade 880), 680 (Grade 680), Custom | Custom shows "Custom σB (N/mm²)" — must be above 0. |
| Worn Rail Head Diameter — d (mm) | Number | 134.5 | Must be above 0. |
| Additional Parameter — e (mm) | Number, optional | 0 | Adjusts the effective diameter. |
| Safety Factor — v_head | Number | 1.1 | Must be above 0. |
| Applied Wheel Load — Q_applied (kN) | Number, optional | 0 | When given, a ✓ PASS / ✗ FAIL compliance and margin are shown. |

Results: Qmax result card with σB Material, Allowable σ, Safety Factor, Diameter d, and compliance; Formula Reference card (Qmax = C × (d/2) × (σB / v_head)², EN 13674 / UIC 861-3); terminal panel "qmax_output.log". **Buttons:** Calculate, Export CSV, Export Report (.docx), History (opens Calculation History); Import CSV on Rail Parameters.

### Load Distribution — /dashboard/rnd/load-distribution

Wheel loads Q1–Q4 and the ΔQ/Q check. Buttons top right: Export CSV, Export Report (.docx).

| Field | Type | Default | Rules |
|---|---|---|---|
| Configuration Mode | Tiles | BOGIE (2 bogies × 2 axles = Q1–Q4) or AXLE (single axle, 2 wheel loads) | Switching sets Total Load to 28.0 (Bogie) or 19.0 (Axle). |
| Total Load (Ton) | Number | 28.0 | All fields required. |
| Front Load (%) | Number | 50.0 | 0–100. |
| Q1 (% of Front Load) | Number | 50.0 | 0–100. |
| Q3 (% of Rear Load) | Number | 50.0 | 0–100. |

Results: Front Bogie (Q1 Left, Q2 Right, sum) and Rear Bogie (Q3, Q4, sum) boxes; QL (Min), Q (Heavier Avg), ΔQ = Q − QL; ΔQ/Q ratio % against the limit and a PENDING / ✓ PASS / ✗ FAIL badge; Formula Reference (UIC 518 / EN 14363); Q Values Summary; log panel. Import CSV on Vehicle & Load Data.

### Tractive Effort — /dashboard/rnd/tractive-effort

Buttons: Export CSV, Export Report (.docx).

| Field | Type | Default / options |
|---|---|---|
| Calculation Mode | Tiles | RUNNING (speed-dependent rolling resistance, Davis formula) or START (static starting resistance; speed only used for HP/OHE) |
| Shunting / Train Load (tons) | Number | 2400 |
| GVW of Locomotive (tons) | Number | 110 |
| Speed (km/h) | Number (0 or more) | 30 — set 0 for pure starting TE |
| Gradient + Unit | Number + dropdown | 80, unit 1 in G or Degree |
| Curvature + Unit | Number + dropdown | 10, unit Degree or Radius(m) |

All fields are required. **» Calculate TE** shows: Tractive Effort (kg), Rail Horsepower (HP), OHE Current (25kV, Amps), the resistance breakdown T1 Wagon, T2 Loco, T3 Gradient, T4 Curve, Formula Reference, Specific Values (TE / total weight, T1 per ton, T3 per ton, dominant component) and a log panel.

### Vehicle Performance — /dashboard/rnd/vehicle-performance

Buttons: Export CSV, Save Doc (downloads the Word report .docx). After calculation: Max Traction (N), Traction (No Slip) (N), and a Status tile (red when the wheels would slip).

| Card | Fields (defaults) |
|---|---|
| Document Details | Doc No. (PEW-VP-001), Date (today), Made By, Checked By (Jasbir Singh), Approved By (Madhav Arora) |
| Vehicle Data | GVW (kg) 28000, Max Speed (km/h) 50, No. of Axles 2, Rear Axle Ratio 5.29, Gear Ratios (comma) 8.81,6.55,4.77,3.55,2.48,1.85,1.34,1, Shunting Load (t) 500 |
| Track Parameters | Max Curve 5 with Curve Unit degree / m (radius); Max Slope 3.5 with Slope Unit % / degree |
| RRV Data | Peak Power (kW) 223.7, Friction Coeff. (μ) 0.55, Wheel Dia (m) 0.56, Min RPM 100, Max RPM 2200 |
| Torque Curve | Editable table of RPM and Torque (N·m) rows (× removes; "+ Add Row"), Import CSV and Export CSV of the curve. Only rows with RPM above 0 are used. |

**› Calculate Performance** shows a Speed vs Slope table (slope % and max speed), charts "Tractive Effort vs Speed" and "Shunting Capability vs Speed", and a log panel "vehicle_perf.log".

### Spline Calculator — /dashboard/rnd/spline

Title "Spline Design Calculator". Buttons: Export CSV, Export DOCX, Download PDF.

| Card | Fields (defaults) |
|---|---|
| Document Details | Doc No. (PEW57-003-00), Made By, Checked By, Approved By |
| Geometry (Import CSV) | No. of Teeth 8, Diametral Pitch 0.19, Pressure Angle (°) 0, Outer Diameter (mm) 44.8, Inner Diameter (mm) 39, Length of Engagement (mm) 57 |
| Material | Yield Strength (MPa) 310, Material Type EN-9 (text) |
| Operating Conditions | Loco Weight (t) 11, No. of Axles 2, Wheels per Axle 2, Speed (km/h) 60, Wheel Diameter (m) 0.73, Friction Coeff. (μ) 0.3 |

Every numeric field except Pressure Angle and Speed must be above 0 ("Invalid value for [field]"). **Execute Calculation** shows Torque Capacity (N·m), Working Torque (N·m), Factor of Safety, a verdict bar with the reason, Geometry Details (Pitch Diameter, Base Diameter, Tooth Thickness, Tooth Height, Shear Stress, Allowable Shear) and a log panel "spline_calc.log".

### Calculation History — /dashboard/rnd/history

Heading "Calculation History" — "My saved R&D calculations · View · Rename · Delete". Admins see a **View All Users** button that switches to "Admin view — all users' calculations" with an All Users / single user dropdown (and back with **My History**).

Stat cards: Total Records, Tools Used, Latest (date of the newest record). Filter pills: All, Braking, Hydraulic, Qmax, Load Distribution, Tractive Effort, Vehicle Performance, Spline. Search "Search by name…".

| Column | What it shows |
|---|---|
| # | Row number |
| Calculation Name | Saved name (editable inline when renaming) |
| User | Only in admin view |
| Tool | Tool pill |
| Saved On | Date and time saved |
| Actions | Open (eye), Rename (pencil), Delete (bin) |

**Actions:** Open — opens the tool with the saved inputs and recalculates. Rename — inline box, Enter or ✓ saves (name required, up to 255 characters), × cancels. Delete — only with rnd:history delete; confirm dialog "Delete this saved calculation? This cannot be undone."

### Settings — /dashboard/rnd/settings

The R&D Settings page. See Section 4.

### Experiments & Tests and Prototypes — removed

Both features (experiment records with pass / fail results, and prototype builds with a BOM and "Release to Production") were removed on 2026-11-17. Their pages, numbers (EXP-, PRT-) and data are gone. The "Prototype / Research" tab and projects stay. Documents now attach to a project only.

### Documents — /dashboard/rnd/documents

Heading "R&D Documents" — specifications, drawings, test reports and process documents across every R&D project. The tab needs rnd:documents View. Filters: a search box ("Search by title or file name…"), a project picker ("All projects", Prototype / Research projects) and a type list (All types, Specification, Drawing, Test Report, Research Note, Process Document, Other). Below, the documents panel: **+ Upload Document** (popup "Upload Document") asks for **Project \*** as well as the fields listed under the project's Documents tab; the project picker offers Prototype / Research projects ("Prototype / Research · [number] — [title]") and projects or past machines from Project Management › All Projects ("All Projects · …"). Rows show the type, title, file name, size, project number, uploader and date; **View**; **Delete** for users with rnd:documents Delete who uploaded the file or lead the project (data scope applies). Requirement documents are not listed here; they live on each requirement's Documents tab.

## 4. Settings / Masters

### R&D Settings (/dashboard/rnd/settings)

Heading "R&D Settings" — "Who heads R&D and who works on Technical Offers — both are set elsewhere; this page explains where." Opened from the gear icon. It needs R&D › Requirements › "R&D Settings (gear)" (View); without it the page says "R&D Settings needs R&D › Requirements › "R&D Settings (gear)" on your role. Ask an admin to add it in Organization › Role & Permissions." The page is read-only. It has two cards:

- **R&D Head** — the name(s) of the head(s) of the R&D department, taken from **Organization › Department** (head, secondary head and additional heads). The head receives new requirements and reminders, accepts requirements, can always upload Technical Offers and releases them to BD, and reviews every requirement task. If no R&D head is named there, the page says so. On the server, with no head named, "R&D head" notices go to administrators only and no one except an administrator can do the head's management actions; an administrator should name the R&D head in Organization › Department first. verify: the Settings page text for the no-head case ("every R&D user acts as head until one is") differs from this server rule.
- **Technical Offer team** — who can see or upload Technical Offers is given in Organization › Role & Permissions → R&D → Requirements → "Technical Offer team (every requirement)": **View** = see every requirement and its offers; **Create** = also upload offers on any requirement. It is ticked on a role, or for one person as an extra permission. It is not given by the standard role presets.

There are no other masters in R&D. Calculator defaults are fixed in the code. There is no longer a team list, "Save team" button or per-requirement Access tab in the screens.

## 5. Permissions

App access "rnd" is required for every R&D page and endpoint. Tab and action keys (Permission Matrix, module R&D):

| Key | Actions | What it gates |
|---|---|---|
| rnd:dashboard | view | Dashboard tab and its numbers |
| rnd:requirements | view | Requirements tab, requirement pages and the Settings gear visibility. Its features are listed below. |
| rnd:tasks | view, create | R&D Tasks tab; Create Task |
| rnd:tasks.analytics (feature "All R&D tasks & analytics") | view | Every R&D task and the By person / By project analytics, not only the user's own (the R&D head and administrators always see all). Not given by presets. |
| rnd:projects | view, create, edit, delete, approve | Prototype / Research list, New R&D Project, Edit, Delete. verify: the "approve" action is in the matrix; no current screen uses it. |
| rnd:projects.tasks (feature "Project tasks") | view, create, edit, approve, cancel | The Tasks tab of a project |
| rnd:projects.team (feature "Project lead & team") | view | Carries the role's "Pick project lead & team" rule for the lead and team pickers |
| rnd:projects.costs (feature "Budget & costs") | view | Shows the project budget card. People with rnd:projects Edit always see it. |
| rnd:documents | view, create, delete | Documents tab; upload (create, or rnd:projects Edit) and delete |
| rnd:all | view | Engineering Tools tab (landing) |
| rnd:braking, rnd:hydraulic, rnd:qmax, rnd:load_distribution, rnd:tractive_effort, rnd:vehicle_performance, rnd:spline | view | Each calculator page and its calculation/report endpoints |
| rnd:history | view, delete | Calculation History; delete button |

Features of R&D › Requirements (Organization › Role & Permissions):

| Feature | Actions | What it gates |
|---|---|---|
| Customer & contact; From CRM (commercial); Product requirement | view | The matching block of the Requirement tab |
| CRM request & response | view, submit | The request card; submit = Respond to CRM, Ask BD, Close without response |
| Tasks | view, create, edit, approve, cancel | The Tasks tab of a requirement. Record rules stay: only whoever gave a task, or the R&D head, reviews it. |
| Timeline | view | The Timeline tab (R&D side only) |
| Review (accept) | approve | Accept a requirement or a new revision. The R&D head can always accept. Not given by presets. |
| Technical Offers | view, create, edit, delete, approve | Technical Offers tab; create = upload, approve = release to BD (R&D head) |
| Technical Offer team (every requirement) | view, create | See every requirement and its offers; upload offers on any requirement. Not given by presets. |
| Documents | view, create, export | Documents tab; upload; open / download |
| R&D Settings (gear) | view | The Settings page |

Role rules inside the module:

- **R&D head:** the head(s) of the R&D department in Organization › Department. A portal administrator does not accept requirements, release or return offers, or decide task approvals just because they are an administrator; an administrator decides only when also named as an R&D head (an administrator can still do management actions such as deleting task files).
- **Requirements:** the head, the Technical Offer team and administrators see every requirement; others follow the R&D data access of the role (see Section 3). People outside R&D who hold a task on a requirement may view and download it.
- **Accepting:** the R&D head or a person with Review › Approve. Only the latest revision can be accepted.
- **Responding to CRM:** the R&D head (and administrators), or the engineer named on an older request; the role also needs CRM request & response › Submit. Closing before acceptance is for a person who may accept. verify: the per-requirement Respond tick is no longer set from any screen.
- **Technical Offers:** upload and edit — the R&D head and people with Technical Offers › Create (or the Technical Offer team), only after the requirement is accepted; release or return — the R&D head, and never the person who uploaded the offer; delete a not-yet-released offer — its uploader or the head.
- **Requirement tasks:** people with Tasks › Create who can open an accepted requirement give tasks; the person who gave a task and the R&D head review, edit, reopen, cancel and decide approvals. The assignee completes, updates, re-dates, asks for approval and creates sub-tasks; the giver or head may also complete a task for the assignee (2026-12-01).
- **Project tasks and files:** project leads, administrators, and roles ticking Project tasks › Create (inside their Edit scope) give top-level tasks; tasks go to Team Members only. For R&D tasks on a Project Management project or a past machine, the R&D head, the project manager or management give tasks.
- **Task files:** the uploader, the person who gave the task, the head or lead, and administrators may delete or replace a task file.
- **Data scope:** projects, documents and saved calculations follow the central R&D data scope (owner = creator/uploader; assigned = project lead and team members; documents inherit their project's team). Calculation History shows the user's own calculations; administrators can view all users.

## 6. Documents, Notifications & Integrations

### Generated documents

- **Technical Offer:** a Word (.docx) or PDF file uploaded by R&D on the requirement and stored in SharePoint; it is locked once released to BD. A corrected file is a new revision. Download is on the Technical Offers tab. (The portal no longer builds the offer in Word from a template.)
- **Calculator reports:** Braking (Word .docx and PDF), Hydraulic (Word .docx and PDF), Qmax (Word), Load Distribution (Word), Tractive Effort (Word), Vehicle Performance (Word), Spline (Word and PDF). Most tools also export inputs/results as CSV.
- **R&D response files and requirement documents** are stored in SharePoint with the CRM record. R&D files become visible to BD (Documents › Internal Documents in CRM) only when someone clicks "Share with BD".
- Project documents and task files are stored in SharePoint; deleting a project document deletes the file.

### Notifications (bell; Teams where noted)

| Event | Who is notified |
|---|---|
| BD sends or re-sends a requirement | The R&D head(s) (bell) |
| A requirement stays unaccepted for 2 working days | Each R&D head — **Teams and bell**, repeated every 3 days until it is accepted |
| R&D accepts a requirement | The BD person who sent it and the BD owner |
| R&D responds to a Technical Offer Request | The CRM user who sent the request |
| R&D asks BD for details, or closes without response | The BD side of the request |
| Technical Offer uploaded | The R&D head(s) other than the uploader ("needs your release") |
| Technical Offer released | The uploader, and the CRM record's creator ("Technical Offer [no.] received from R&D") |
| Technical Offer returned | The uploader, with the reason |
| R&D file shared with BD | The BD owner and the creator of the CRM record |
| New task / sub-task on a requirement | The assignee; the assignee's department head(s) (or the R&D heads if the department has no head); and the assignee's **Reports-to manager** (Organization › Department) |
| New task / sub-task on a project | The assignee; and the assignee's **Reports-to manager** |
| Task due tomorrow, due today, overdue | The assignee — **Teams and bell** (overdue every day) |
| Task overdue by 2 or more days | The person who gave the task and the R&D head(s), every 3 days — **Teams and bell** |
| Task re-dated, completed, updated (requirement or project) | The task creator, and for top-level tasks the R&D head(s) or, on a project, the project leads |
| Task edited, reopened or cancelled | The assignee |
| Approval requested on a task | The task creator and, for top-level requirement tasks, the R&D head(s) — **bell and Microsoft Teams** |
| Approval approved or rejected | The person who asked |

The Reports-to manager is not told if they are the assignee or the person who gave the task, or if they were already told as a department head. The channels can be changed per role in Organization › Role & Permissions › Notifications.

### Links to other modules

- **CRM:** requirements come from CRM Inquiries/Tenders ("Send Technical Requirement to R&D"). After the first send, BD changes the Customer Requirement through "Change requirement" and R&D gets a new revision (R1, R2 …) with the reason BD gave; a pure typing correction can be fixed before R&D accepts. The R&D response and the released Technical Offer go back to CRM, where BD picks the offer in the quotation's Technical Offer field. R&D files shared with BD appear under the record's Internal Documents.
- **Design, Electrical, Hydraulic & Pneumatic:** their engineers work with R&D through tasks. A person outside R&D who is given a task on a requirement can view and download that requirement and work the task from R&D › R&D Tasks. verify: the older "share a requirement with a department for a feasibility reply" flow was removed in the 2026-10-30 R&D rework; no such screen remains.
- **Projects (Project Management):** R&D tasks can be given on any All Projects project and on past machines (type "Project" in Create Task) and are worked in R&D › R&D Tasks. The old R&D Ongoing Projects link redirects to /dashboard/ongoing-projects. A New Prototype can be started from Project Management as well (it opens the R&D project form). verify: the exact Project Management button name.
- **Store and Production:** no direct link any more. The prototype BOM, "Release BOM to Production" and the Item Master lookup were removed on 2026-11-17. Draft Production BOMs released earlier stay in Production.
- **Finance:** the project budget card reads a linked Finance budget (open POs and posted vouchers); a typed amount makes Finance open a development budget with the first purchase charged to the project.
