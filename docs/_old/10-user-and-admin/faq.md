---
doc_id: ERP-USR-003
title: Premnathrail Portal - Frequently asked questions
category: USR
status: Draft
version: 2.0
owner: Vineet Sharma (Project Lead)
audience: All portal staff and administrators
last_verified: 2026-11-26
review_cycle: Monthly
---

# Frequently asked questions

Short answers to the questions people ask most. Step-by-step help is in [user-manual.md](user-manual.md); administrator tasks are in [admin-manual.md](admin-manual.md). Words in bold are the names you see on screen.

## A. Signing in

**1. Does the portal have its own user name and password?**
No. You sign in with your company Microsoft account. The only password the portal itself asks for is the app password (question 8), and only if your company has switched it on.

**2. I clicked sign in and got "Your Microsoft account's email domain is not authorized for this portal."**
You used an account outside the company, for example a personal one. Sign in with your company work email.

**3. It says "Your account has been deactivated. Contact an administrator."**
An administrator switched your account off. Ask them to switch it on again.

**4. It says my employment was closed in HR & Administration.**
HR has recorded that you left, so sign-in is disabled. If you have rejoined, ask HR to complete a joining event for you in HR > Lifecycle.

**5. Why did the portal sign me in without asking?**
If you are already signed in to Microsoft in the browser (or to Teams), the portal uses that session. This is normal.

**6. I clicked Sign out but the portal asks me to sign in again, and does not do it by itself.**
After a deliberate sign-out the portal waits for you to click **Sign in with Microsoft**. This is normal.

**7. I was signed in and now I am signed out.**
Your session ended (idle sign-out or no visit for the number of days your administrator set). Sign in again. Unsaved form data is usually restored (question 31).

## B. App password and lock

**8. What is the app password?**
Your own short password for the portal. Laptops often share one Windows password, so the portal asks for your own after each sign-in and after you leave it idle. Nobody else can then work in your name.

**9. How do I set or change it?**
First time: the page **Set your app password** appears after sign-in. Later: click your name at the bottom of the left menu, then **Change app password**.

**10. The page says "Portal locked".**
You were idle, or you clicked **Lock now**. Type your app password and click **Unlock**. Your open pages stay as they were.

**11. I forgot my app password.**
Click **Forgot app password?** on the lock page. The portal emails you a temporary password that works once for a short time. Enter it and set a new app password. An administrator can also send one from Security & Sessions.

**12. "Too many wrong tries - locked until ..."**
Five wrong tries lock the app password for 15 minutes. Wait until the time shown, or use **Forgot app password?**.

## C. Permissions and empty screens

**13. A module is missing from my left menu.**
Your role does not include it. Ask your administrator to add the module to your role.

**14. I can open a module but a tab, button or field is missing.**
Each tab, action and sensitive figure (prices, costs) needs its own tick in your role. The portal hides what you may not do. Ask your administrator.

**15. A list is empty but I know records exist.**
Your role also limits how many records you see (your own, your department, your plant or everything). Check the active filters and the count chips first (questions 27 and 28). If still empty, ask your administrator about your data access.

**16. I can see a record but cannot change it.**
Seeing and changing are set separately. A person may see more records than they may edit.

**17. Does being an administrator let me approve things?**
No. Administrators can reassign an approver, but they do not approve just because they are administrators.

**18. I have a title such as Department Head. Does that give me extra rights?**
No. That flag only decides who receives approvals. Your rights come from the ticks in your role.

**19. I do not see "My Approvals" in the menu.**
It appears only for people who are named as approvers in some approval workflow.

**20. I got "Invalid link".**
The address was cut or changed. Record links are signed so they cannot be guessed. Open the record from its list, or ask for the link again.

## D. Approvals

**21. Where do I decide an item sent to me?**
**My Approvals**, tab **Waiting for me**. Click **Open document** to read it, then **Decide**.

**22. Can I approve from my email?**
Yes. The email has Approve and Reject buttons. They open a confirmation page; nothing is approved just by opening the link.

**23. Where do I see what I sent and what happened to it?**
**My Approvals**, tab **My submissions**. **Decided by me** shows your own past decisions.

**24. I will be away. How do I hand over my approvals?**
**My Approvals > My delegations > + New delegation**. Pick the stand-in under **Approved by (delegate)**, set **From** and **To**, save. Click **End now** to stop early. The stand-in still needs the module's Approve right where the workflow requires it, and each decision records that it was made on your behalf.

**25. A document was submitted but nobody has to approve it.**
Approval workflows start switched off. Until an administrator switches one on in Approval Workflows, documents of that type are approved when submitted.

**26. An approver has left or is away and the item is stuck.**
Tell your administrator. They can reassign the approver, or the approver can use a delegation. Deactivating an approver shows a warning for this reason.

## E. Finding records

**27. How do I filter a list?**
Click the **Filter** button (funnel). A number on it shows how many filters are on. **Clear** removes them.

**28. What do the count chips do?**
Click a chip such as "Overdue" to show only those records. Click again to show all.

**29. In what order are lists shown?**
Lists with a code or number open in ascending order. Many lists let you change the order from the column heading.

## F. Creating and saving

**30. A popup form is open. How do I close it without saving?**
Click **Cancel**, the **X**, or press **Esc**. Clicking the dark area outside does not close it.

**31. My page closed while I was typing. Is my work lost?**
No. When you open the form again a blue strip says your unsaved data was filled back in. Check it and save, or click **Discard**. Attached files are not kept; attach them again.

**32. I pressed Save twice or the network dropped. Will I get two records?**
No. A repeated save of the same data does not create a second record.

**33. What does the red star mean?**
The field is required.

**34. The form shows a red message at the top.**
It says what is wrong and how to fix it. Fix the named field and save again.

## G. Documents and Word

**35. How are letters, quotations and certificates made?**
As Word documents. On the record click **Create in Word**; Word opens with the company letterhead. Later the button reads **Word document · v1** and opens a menu: **Edit in Word**, **Download .docx**, **What was edited in Word**, **History**.

**36. Is there a PDF?**
Where the record offers **Download PDF**, yes. It is a copy. The Word document is the original.

**37. The menu says "Rebuild from current revision & edit".**
The record changed after the draft was made. This option builds a fresh draft from the current details and opens it.

**38. "Could not download the Word file."**
Click **Retry**. If it repeats, tell your administrator.

**39. Can someone else change my Word document?**
Every save is recorded under the person's name in **History**.

## H. Uploads and imports

**40. Which files can I attach?**
It differs by page; look at the file box on that page. Names and sizes are shown after you choose.

**41. How do I import a spreadsheet?**
On lists with **Import**: **Download template**, fill it, choose the file (`.csv` or `.xlsx`), click **Import**.

**42. The import says "Skipped: N".**
Those rows were not imported. The table **Where** and **Why it was skipped** names each row and the reason. Fix them in the file and import again.

**43. "Import failed - check the file against the template and try again."**
The file type or headings do not match the template. Download a fresh template and copy your data into it.

## I. Notifications

**44. How do I read or clear my notifications?**
Click the **bell**. Click an item to open the record; click **Mark all read** to clear the count.

**45. How do I stop notifications?**
In the bell, use the **On / Off** switch. When off, you get no new alerts in the portal or in Teams until you turn it on again.

**46. Windows popups are blocked.**
Allow notifications for the portal site from the lock icon next to the address bar, then reload.

**47. Why do I get no notification for something I did?**
The portal never notifies you of your own actions. Other events depend on your role's notification settings.

## J. Teams and mobile

**48. In Teams the portal signed me in, or asked me to click a button. Which is right?**
Both. Teams signs you in silently when it can; otherwise a Microsoft window opens or the button appears.

**49. The camera does not work inside Teams.**
Camera permission comes from the Teams app package. After an update you may need to reinstall the current Teams app package. Ask your administrator.

**50. How do I get the Android app?**
Click your name, then **Get the Android app**. On your phone tap **Download for Android**, open the file, allow the install once when Android asks, install, open Premnath ERP and tap **Login with Microsoft**. The app updates itself later.

**51. Is there an iPhone app?**
No. The mobile app is for Android only. On an iPhone use the portal in the browser.

**52. Why does the phone say "Logout" and the website say "Sign out"?**
The two wordings differ by design. They do the same thing.

## K. Help

**53. How do I report a problem or suggest something?**
Click **Send Feedback** at the bottom of the left menu, write your message and click **Submit**.

**54. How do I see what changed recently?**
Click **What's New** at the bottom of the left menu. A red dot shows new items.

**55. A red message shows an error reference. What do I do?**
Copy the reference and send it to your administrator; they can look it up in System Monitor.

## Open points
- `verify:` The idle sign-out time and session length are administrator settings; answers describe them without values.
- `verify:` Question 49 repeats the earlier FAQ (Teams package); not re-tested.
- `verify:` Question 51 follows the owner decision of 2026-10-30 (Android only).

## Related documents
- [user-manual.md](user-manual.md), [admin-manual.md](admin-manual.md), [guide-library.md](guide-library.md)
- [../13-ui-ux/content-and-messaging-style.md](../13-ui-ux/content-and-messaging-style.md)
