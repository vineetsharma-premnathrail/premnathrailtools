---
doc_id: ERP-USR-001
title: Premnathrail Portal - User manual
category: USR
status: Draft
version: 2.0
owner: Vineet Sharma (Project Lead)
audience: Every employee who uses the portal
last_verified: 2026-11-25
review_cycle: Monthly
---

# Premnathrail Portal - User manual

## 1. About this manual
This manual covers what every employee does in the portal, whatever department they work in: signing in, finding your way around, your tasks and approvals, notifications, finding records, creating and saving, documents, uploads, and what to do when a message appears. It does not describe module work such as raising a purchase requisition or logging a service request. Those are in the module guides listed in [guide-library.md](guide-library.md).

Screenshots are shown as `[Screenshot: ...]` placeholders to be filled in.

If you cannot see a module you need, or a button is missing, your role does not include it. Ask your administrator (see section 14).

## 2. Signing in
**Who can do this:** every employee with a company Microsoft account. **Time:** about 1 minute.

The portal has no user name or password of its own. You sign in with your company Microsoft account.

**Before you start:** use your official work email address. A personal Microsoft account will not work.

**In a web browser**
1. Open the portal address. If you are already signed in to Microsoft in this browser, the portal signs you in by itself.
2. If you see the page "Welcome back", click **Sign in with Microsoft**. `[Screenshot: sign-in page]`
3. Choose your work account and finish any Microsoft verification.
4. You arrive on the Dashboard.

**In Microsoft Teams**
1. Open the portal tab. The portal signs you in with your Teams account without asking anything.
2. If Teams needs your permission or an extra check, a Microsoft window opens. Complete it.
3. If automatic sign-in did not finish, the page shows a message and the **Sign in with Microsoft** button. Click it. `[Screenshot: Teams sign-in message]`

**On the Android phone app**
1. Open Premnath ERP and tap **Login with Microsoft**. See section 13 for installing it.

**What happens next:** your first sign-in creates your portal account. You see only the modules your administrator has given you. A new person with no role sees an empty Dashboard until an administrator adds a role.

**After Sign out:** the portal does not sign you in again by itself. Click **Sign in with Microsoft** when you return.

**If you see an error**
| Message | What it means | What to do |
|---|---|---|
| Your Microsoft account's email domain is not authorized for this portal. | You used an account outside the company | Sign in with your company account |
| Your account has been deactivated. Contact an administrator. | An administrator switched your account off | Ask your administrator to switch it on |
| Your employment was closed in HR & Administration, so portal sign-in is disabled. If you have rejoined, ask HR to complete a joining event for you in HR > Lifecycle. | HR has recorded that you left | Ask HR |
| Automatic sign-in didn't keep you signed in — this browser may be blocking the portal's cookies. | The browser refuses the portal's cookies | Allow cookies for the portal site, then click the button |
| Microsoft sign-in worked, but the portal could not load your profile | The portal could not read your account after sign-in | Click the button to try again; if it repeats, tell your administrator |
| Sign-in failed. Please try again. | Sign-in stopped for a reason the portal did not name | Try again; if it repeats, tell your administrator the time and your email |

**Who to ask:** your administrator.

## 3. The app password (lock screen)
**Who can do this:** every user, when your company has switched the app password on. **Time:** about 1 minute.

Many laptops share one Windows or Microsoft password. The portal therefore asks for your own **app password** after each sign-in and after you leave it idle. Nobody else can then work in your name. If the company has switched this off, you will never see it.

**Set it the first time**
1. After signing in, the page "Set your app password" appears. `[Screenshot: Set your app password]`
2. Type a new app password. The page says the minimum length (your administrator sets it).
3. Type it again.
4. Click **Save app password**.

**Unlock after idle time**
1. The page "Portal locked" appears. Your open pages stay as they were.
2. Type your app password and click **Unlock**.

**Lock it yourself:** click your name at the bottom of the left menu, then **Lock now**.
**Change it:** your name, then **Change app password**. Enter the current one, then the new one twice, then **Save app password**.

**If you forget it**
1. On the lock page click **Forgot app password?**
2. The portal emails you a temporary password. It works once and expires after the time shown on screen.
3. Enter it, then set a new app password.

**If you see an error**
| Message | What to do |
|---|---|
| The app password must be at least N characters. | Make it longer |
| The two passwords don't match — type the same password twice. | Type both again |
| Too many wrong tries — locked until HH:MM. | Wait until that time, or use Forgot app password? |
| Not you? Sign out | Use this link if someone else's name shows |

**Who to ask:** your administrator can email you a temporary app password.

## 4. The Dashboard and the left menu
After sign-in you see a greeting, today's date and **YOUR APPLICATIONS**: one card for each module you may open. Click a card, or click the module in the left menu. `[Screenshot: Dashboard]`

The left menu shows:
- **Dashboard**, **My Approvals** (only if you approve something), then your modules.
- **UPCOMING**: modules still being rolled out; click the heading to open or fold the list.
- **Send Feedback** and **What's New** at the bottom.
- Your name. Click it for your profile and **Lock now**, **Change app password**, **Get the Android app** and **Sign out**.
- A button at the top to make the menu narrow (icons only) or wide again. The portal remembers your choice in this browser.

On a phone or narrow window the menu opens from the top bar with the button **Open menu**.

## 5. Inside a module
Every module page has the same shape. `[Screenshot: module page with labels]`
1. **Tab row** at the top: the parts of the module you may use. If there are more tabs than fit, click the arrows at the ends of the row.
2. At the right end of the tab row: a **gear** (module settings, shown only if you may change them), **Take a Tour** (a short guided walk through the page) and the **bell** (notifications).
3. **Page title** and, on the right, the main button and **← Back** (opens the list you came from).
4. **Search and Filter**, then the list or the record.

## 6. My Tasks
**Who can do this:** the page is meant for every employee. **Time:** a minute to review.

My Tasks is in **Project Management > My Tasks**. It shows the milestones given to you, your tasks inside other people's milestones, and the milestones you gave to others. `[Screenshot: My Tasks]`

1. Open **Project Management** in the left menu, then the **My Tasks** tab.
2. Open a milestone or task to read it and to update it.
3. When you finish a task, mark it complete. If it needs an approval, ask for it from the task.

`verify:` the exact button names inside a task, and whether someone without the Project Management module can open My Tasks. Ask your administrator if the tab is missing.

## 7. My Approvals
**Who can do this:** people named as approvers in a workflow. If you are not one, the menu item does not appear. **Time:** 1 to 3 minutes per item.

Click **My Approvals** in the left menu. `[Screenshot: My Approvals]` There are four tabs:
| Tab | What it shows |
|---|---|
| Waiting for me (with a count) | Items waiting for your decision |
| My submissions | Items you sent for approval and where they stand |
| Decided by me | Items you approved or rejected |
| My delegations | People who approve for you while you are away, and people you approve for |

**Decide an item**
1. Open **Waiting for me**.
2. Read the line: reference and title, the type of document, who sent it, the date and the amount.
3. Click **Open document** to read the full record.
4. Click **Decide**. The approval panel opens under the line and shows the stages and your choices. `[Screenshot: approval panel]`
5. Choose your decision. Give a reason where the panel asks for one.

You may also decide from the email sent to you: the email has Approve and Reject buttons that open a confirmation page. Nothing is approved just by opening the link.

**Hand over while you are away**
1. Open **My delegations** and click **+ New delegation**.
2. Under **Approved by (delegate)** pick your stand-in. Set **From** and **To** dates. **For** is optional: leave it empty for all your approvals, or pick one module or one document type. **Reason** is optional (for example "On leave").
3. Save. The person can decide in your place during those dates, and each decision records that it was made on your behalf. To stop early click **End now** on the line.

**What happens next:** the sender is told of your decision. If the workflow has more stages, the next approver is told.

**If you see an error:** "Could not load this list — see the message above." Read the red message above the list; reload the page. A person you delegate to still needs the module's Approve permission where the workflow requires it.

**Who to ask:** your administrator (who sets approvers in Approval Workflows).

## 8. Notifications
**Who can do this:** everyone. The portal tells you about work addressed to you through the **bell**, and, depending on your role, by email and Microsoft Teams.

1. Click the **bell**. The list **Notifications** opens. `[Screenshot: notification list]`
2. Click an item to open the record. Click **Mark all read** to clear the count.
3. The small switch **On / Off** at the top turns notifications off for you. When off, the portal says: "Notifications are turned off. You won't receive new alerts here or in Teams until you turn them back on."
4. Your computer can also show a **Windows popup** for new notifications. Use the second switch to turn it on or off for this computer only.

**If you see an error**
| Message | What to do |
|---|---|
| No notifications yet. | Nothing is waiting |
| Windows popups are blocked for this site. Allow them from the lock icon next to the address bar › Notifications, then reload. | Change the browser setting, then reload |

Which events reach you, and by which channel, is set for your role by an administrator.

## 9. Finding records
1. **Search** box on the page: type part of a name, number or title.
2. **Filter** button (funnel): opens a panel of choices such as status or period. A number on the button shows how many filters are on. Use **Clear** in the panel to remove them.
3. **Count chips and cards** (for example "Overdue"): click one to show only those records; click again to show all.
4. **Sorting:** lists open with codes and numbers in ascending order. On many lists you can change the order from the column heading.
5. **Open a record:** click its row. Links in emails and notifications open the same record.
6. **Share a link:** copy the address of a record page and send it. It works only for people who may see that record.

**If you see an error:** "Invalid link". The address was cut or changed. Open the record from its list instead, or ask the sender for the link again.

`[Screenshot: list with Filter button and count chips]`

## 10. Creating and editing records
**Who can do this:** people whose role allows Create or Edit in that tab. If the button is missing, your role does not allow it.

1. Click the main button in the header row (its name starts with "+ New", for example **+ New delegation**). A popup form opens. `[Screenshot: popup form]`
2. Fill the fields. A red star means the field is required.
3. Press **Enter** in a field, or click the main button at the bottom, to save. The button shows a waiting word such as "Saving…". Do not click twice.
4. The popup closes and the list shows your record.

**Closing without saving:** use **Cancel**, the **X**, or the **Esc** key. Clicking the dark area outside does not close it.

**If you lose your work:** if the page closes or the network drops, the portal keeps what you typed. When you open the form again a blue strip says "Your unsaved data from <time> was filled back in — check it and save." Click **Discard** to start fresh. Attached files are not kept; attach them again.

**If a save is repeated:** if your save reached the server but the answer was lost, pressing Save again does not create a second record.

**If you see an error:** a red box at the top of the popup, or red text under a field, says what is wrong and how to fix it. Fix the named field and save again.

## 11. Documents and Word editing
Letters, quotations, certificates and similar documents are made by the portal as **Word documents**, and the portal keeps them as the document of record.

1. On the record, find the button **Create in Word** the first time. Click it. Word opens with the document on the company letterhead.
2. Edit in Word and save. Every save is recorded under your name.
3. Later the same button reads **Word document · v1** (the version number grows). Click it for the menu:
   - **Edit in Word**: open the latest version.
   - **Download .docx**: the Word file with all edits.
   - **What was edited in Word**: shows changes made after the portal built the draft.
   - **History**: all versions.
4. In the letter editor the main button is **Save & Edit in Word**.
5. **Download PDF**, where the record offers it, gives a PDF copy. The Word document remains the original.

If the record changed after the draft was made, the menu offers **Rebuild from current revision & edit**. This builds a fresh draft from the current details.

**If you see an error:** "Could not download the Word file." Click **Retry**. If the Word window does not open, check that Word is installed and that your browser allows pop-ups from the portal.

## 12. Uploading and importing files
**Attach a file:** in a form or on a record click the file box, choose files, and check the name and size shown. Some pages let you drag files in, or take a photo with the camera. On a record the file is saved when you save the form.

**Import from a spreadsheet** (on lists that offer **Import**):
1. Click **Import**. `[Screenshot: import window]`
2. Click **Download template** and fill the template. Do not change the column headings.
3. Choose your file (`.csv` or `.xlsx` only).
4. Click **Import**. Wait for the result.
5. The result lists what was added and **Skipped: N**. The table **Where** and **Why it was skipped** names each row and the reason. Fix those rows in the file and import again.
6. Click **Done**.

**If you see an error:** "Import failed — check the file against the template and try again." Compare your headings with the template and the file type.

## 13. Updates, feedback, tour and the Android app
- **What's New** (left menu, bottom): lists recent changes. A red dot shows when something new was added since you last looked.
- **Send Feedback**: opens "Send Feedback", where you report an issue or suggest something. Type your message and click **Submit**. It goes to the administrators.
- **Take a Tour** (next to the bell): a guided walk through the current page where a tour exists.
- **Android app**: click your name, then **Get the Android app**. On your phone tap **Download for Android**, open the file, allow the install once when Android asks, install, open Premnath ERP and tap **Login with Microsoft**. The app updates itself later.

## 14. Common situations
| Situation | What to do |
|---|---|
| A module is missing from the menu | Ask your administrator to give your role the module |
| A button is missing | Your role does not allow that action. Ask your administrator |
| The page says the record is not found or "Invalid link" | Open it from its list |
| The page is slow | Wait a moment and try again. If a message asks you to reload, reload |
| You were signed out | Sign in again; your unsaved form data is usually restored |
| A red message mentions an error reference | Copy the reference and send it to your administrator |
| Something looks wrong with a document | Check the version in the Word menu, or **History** |

**Who to ask:** your administrator first. Use **Send Feedback** for suggestions and problems that are not urgent.

## Open points
- `verify:` Button names inside My Tasks and inside the approval panel were not read.
- `verify:` Whether every user can open My Tasks without the Project Management module.
- `verify:` The default length of the app password and the session length are admin settings; values here are described, not fixed.
- `verify:` Windows popups depend on browser support; wording is taken from the bell.
- Screenshots are placeholders only.

## Related documents
- [admin-manual.md](admin-manual.md), [faq.md](faq.md), [guide-library.md](guide-library.md)
- [../13-ui-ux/content-and-messaging-style.md](../13-ui-ux/content-and-messaging-style.md)
- [../05-integration/teams.md](../05-integration/teams.md)
