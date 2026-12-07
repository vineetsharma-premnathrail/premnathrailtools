# Procurement (P2P) Module

Last verified: 2026-12-07

The Procurement module (internally "P2P", procure-to-pay) is where any department asks the company to buy something and where the Purchase team turns that request into an order for a vendor.

The journey in one paragraph. A requester raises a **Purchase Requisition (PR)**, starting with its **Purpose**. The PR goes through the approval workflow set for it. After approval, every line is checked against Store stock: what Store has is issued, what must be bought goes to a **purchaser**. The purchaser raises an **RFQ** (Request for Quotation) to vendors, records the quotes, compares them and awards the quantity to one or more vendors. The purchaser then uses **Send to Accounts for PO**. Accounts make the purchase order in Tally and use **Upload PO** (Tally PO number and the Tally PDF). The purchaser adds the two terms pages, and the PO goes to the **Director** for approval. After approval the purchaser uses **Send to vendor** and **Move to GRN**. Store then receives the goods on a Goods Receipt Note (GRN), and Finance matches the vendor bill.

Important: **purchase orders are not created in the portal.** The PO is made in Tally. The portal holds the Tally number and PDF, the terms pages, the approval, the vendor mail and the tracking.

In the company's core business flow (Customer, BD, R&D, Design/EHP, BOM, **Store/Purchase**, Production, QC, Dispatch, Commissioning, Machine, Service, Finance) this module is the **Purchase** half of the Store/Purchase step. It takes material needs from Design/BOM, Production, Maintenance, Service and Store, buys what Store cannot supply, and hands vendors and PO values to Finance for invoice matching.

**Which PO number do I see?** Once Accounts have uploaded the Tally PO, the **Tally PO number is shown first** on every screen, mail, approval and notification, with the portal's own number (PO-year-number) small beside it. Before the upload, only the portal number is shown. Searches find a PO by either number.

## 1. Who does what

| Person | What they do in this module |
|---|---|
| Requester | Raises a Purchase Requisition, follows it on the Procurement tab, gets told when it is approved, issued, ordered, delayed or closed. |
| Approver | Approves, returns or rejects a PR or a PO. Nobody approves their own PR. |
| Purchaser | Works the PR lines: raises RFQs, records quotes, awards, sends the vendor to Accounts, adds the PO terms pages, sends the approved PO to the vendor, moves it to GRN, changes delivery dates. |
| Purchase head | Everything a purchaser does, for any purchaser. Can raise an RFQ for another purchaser and use "Move to another purchaser". |
| Accounts (PO maker) | Receives the vendors sent by the purchaser, makes the PO in Tally, uploads it, uploads a corrected Tally PO if an approver finds a PO mistake, closes a PO. Accounts are the users whose role has the tick "Accounts: make the PO". |
| Store | Issues stock against a PR and receives goods on a GRN against an approved PO. |
| Administrator | Sets roles, approval workflows and settings. Can revert RFQ awards. An administrator is never an approver just by being administrator. |

## 2. Navigation tabs

The sub-navigation sits at the top of every Procurement page. Tabs show only for roles that have access to them. Settings is the **gear icon next to the bell** (tooltip "Purchase settings"), not a tab.

| Tab | What it opens |
|---|---|
| Purchase Requisitions | The requisition list. The start page of the module. |
| My Lines | The purchaser's own worklist of requisition lines still to quote, order or chase. |
| R.F.Q | Requisitions waiting for an RFQ, and the RFQs already raised. |
| Purchase Orders | All POs, Before PO, and the vendors sent to Accounts that have no PO yet. |
| Item Rates | Saved vendor rates per item, price history, approved vendors and rate contracts. |
| M.I.S Report | Procurement KPIs, charts, and the Purchase tracking Excel. |
| Vendors | The vendor master, shared with Finance. Also shown to Accounts users. |

Notes:
- Each tab also needs its own permission in Organization › Role & Permissions. If a tab is missing, ask your administrator to add it.
- Old bookmarks still work: the old approval and PO tracking links open Purchase Requisitions and Purchase Orders. The old project work link opens the company-wide Ongoing Projects page.

## 3. Purchase Requisitions

### 3.1 The list

Open **Purchase Requisitions**. The segments you see depend on your role:
- **My requisitions** - requisitions you raised, in any status.
- **Approved by me** - requisitions on which you approved a step.
- **All PRs** - every requisition your role may see (given only to the Purchase desk and similar roles).

Count chips: **Requisitions**, **Pending approval**, **In progress**, **Closed**. Click a chip to filter the list; click again to clear. Use search, the funnel **Filters** button (Status, Category, Purchaser, Project, Raised by me), **Export** and **Import** (each only with that permission), and **+ New Purchase Requisition**.

Click a row to open it in place and see its lines. Click the PR number to open the requisition page.

The Status pill tells you how far the work has gone. After approval it follows the least-advanced open line:

| Status shown | Meaning |
|---|---|
| Pending Approval | Waiting for an approver. |
| PR approved - stock check | Approved; Store stock is being checked. |
| PR approved - with purchaser | A purchaser has to quote the lines. |
| RFQ sent to vendors | Vendors have been asked for quotes. |
| Vendor selected | A vendor has been chosen. |
| PO in approval | The PO is waiting for approval. |
| PO created - with vendor | The PO is approved and goes to or is with the vendor. |
| Partly received | Part of the goods has arrived. |
| GRN complete | Everything has been received. |
| Issued from stock | Store issued it from stock. |
| Closed short | Closed with a quantity that will not be bought. |

Other statuses are Draft, Returned, Rejected, Cancelled and Closed.

### 3.2 Raising a requisition (+ New Purchase Requisition)

The form is one page with four parts. A role may hide some parts or limit the choices (for example the Purposes offered).

**Purpose & Charging - the first question.**
1. **Purpose** (required): "What is this being bought for?" The choices are **Project**, **Service**, **New development**, **Department OPEX**, **Asset / capital purchase** and **Store requirement**. A short hint under the field explains the choice. The Purpose decides which other fields appear and which kinds of item may be bought.
2. **Project** - appears for Project, Service and Store requirement. Type the project, for example "PEW-17A". It is required for Project and Service, optional for Store requirement ("if for a project").
3. **Project Head** - appears with the Project field. Required for Project and Service. The requisition and its PO go to the Project Head for approval when the approval workflow has that step.
4. **R&D project** - appears for New development and is required. Only open R&D projects are listed. If the list is empty, create the prototype or research project in R&D first.

No cost centre is asked on a requisition or a PO.

**Request Details.**
- **Required Date** and **Priority** (Standard or Urgent).
- **Notify** (optional): pick people of any department, up to 25. They get a notification when you submit. They are informed only and never approve.

**Item Details** - click **Add Item** for each line. For each line:
- Pick **1. Item type** and **2. Category**, then the item from the list; or choose "Not in the list - type it by hand" and type **1. Category**, **2. Item name** and **Technical details**. Store gives a typed item its item code when the goods arrive on the GRN.
- **Make**, **Part code** (optional), **UOM**, **Quantity**, and **Ship to** (a plant, or "Custom address..." to type a delivery address; the building button returns to the plant list).
- The paperclip attaches up to 10 files to the line (drawing, photo, datasheet).
- The bin icon removes a line (shown when there is more than one).

**Remarks** (optional): why it is needed, references, anything the purchaser should know.

**Buttons.** **Cancel**, **Save as Draft** (stays private to you until submitted) and **Submit Purchase Requisition**. When you edit a requisition that was already submitted, the button reads **Save & Submit for Approval**. What you type is kept in the browser and restored if you refresh, with a banner to continue or discard.

If something is wrong, a "Cannot Save Request" message states the reason, for example "Add at least one item line before submitting the requisition." Fix what it names and submit again. If some files could not be attached, the requisition stays saved and a message lists the files; add them again from the requisition page.

Purchasers: the form does not ask for a purchaser. See section 3.6.

### 3.3 The requisition page

Header buttons depend on the status and on your role: **Approve** (for the approver), **Submit for Approval**, **Resubmit for Approval**, **Edit Draft** or **Edit Requisition**, **Discard Draft**, **Close Requisition** or **Short-close Requisition**, **Raise RFQ**, **Cancel Requisition** and **Back**.

Tabs:
- **Details** - summary, Purpose, Project Head, Purchaser, the item lines (with the Store stock check and each line's stage) and the approval panel.
- **Procurement** - the progress tracker (section 3.7). Not shown for a draft.
- **History** - who did what and when, shown when your role may read it.

Editing: the requester may edit a draft, a returned requisition, or a submitted requisition until the first approver has acted. After that the page says "Editing is locked:" with the reason, for example that an approver has already approved it. If the requirement has changed, cancel the PR and raise a new one, or ask the approver to return it to you. Editing is also blocked once an RFQ or PO exists or a line has been issued from stock.

### 3.4 Approval of the requisition

- Submitting starts the approval workflow named "Purchase requisition". Who approves is set by an administrator in Organization › Approval Workflows (commonly the department head, the Project Head named on the PR, and the purchase team). **Nobody approves their own requisition.**
- The approver is told by bell, Teams and an email with **Approve** and **Reject** links. Approvals are also done from **My Approvals** or from the approval panel on the requisition page.
- The panel offers **Approve**, **Return for changes** and **Reject**. A **comment is required** for each. A return asks "Why is it being returned?". If the approver approved an earlier step, a return also asks where it goes after the fix: **Back to me only** or **All approvers again**.
- Returned: the requester gets the comment, fixes the PR and uses **Resubmit for Approval**.
- Rejected: the PR ends. Raise a new one if still needed.
- If the Project Head was missing, an approver can return the PR and the Project Head can be added when it is edited.

### 3.5 After approval: stock check

On final approval, each line is checked against Store stock (all stores together):
- Not in stock (or an item typed by hand): the line goes straight to procurement.
- In stock or partly in stock: the line waits for the Store decision.

On the requisition page each line shows its stock and the buttons **Issue from Stock** (or "Issue N & Buy M" for a partial issue) and **Send to procurement**. Issuing needs a comment (for example who received the item) and creates the Store issue. A partial issue sends only the shortfall to be bought. If every line is issued, the requisition closes by itself. A user who may not issue sees "Waiting for the Store Manager to issue from stock".

### 3.6 Who buys a line (the purchaser)

- A line has **no purchaser when the requisition is saved**. The purchaser appears when someone **takes the line onto an RFQ**. Any purchaser may take any open line; there is no need to ask first. The requisition history records who took it.
- The Purchase head can use **Move to another purchaser** on a line (from My Lines or the tracker), with a reason of at least 5 characters.
- A line is "Unassigned" until then.
- **My Lines** lists the lines of the purchaser. A purchaser sees their own lines; the Purchase head can see everyone's.

### 3.7 Following a requisition (Procurement tab)

The **Procurement** tab shows the PR approval trail, then, for every line, the purchaser, the RFQ, the PO with its approval, goods receipts and quantities. It shows no prices. Columns that matter to a requester:
- **Expected delivery** - the earliest promised date of the PO or POs that still owe goods.
- **Received so far** - quantity received on GRNs, including goods still in the quality check.
- **Accepted** - quantity received and passed.
- The **vendor** name of each PO.

A line moves through these stages: Waiting for stock check, Issued from stock, With purchaser - RFQ not sent yet, Waiting for vendor quotes, Vendor chosen - PO to upload, PO in approval (or "PO being prepared"), With vendor, Partly received, Received, Closed short. Where the PO was rejected the line reads "Vendor chosen - PO rejected, upload again".

**Delivery date change.** While goods are awaited, the PO's purchaser (or the Purchase head) can use **Change date**, enter the **New delivery date** (not earlier than today) and a **Reason** (at least 5 characters), then **Save new date**. No approval is needed. The requester receives a notice "New delivery date for your requisition".

### 3.8 Closing, short-closing and cancelling

- **Close Requisition** - once the goods are received. If only part has been received it reads **Short-close Requisition**, needs a reason, writes off the quantity not received, and no more goods can be received against that PO. A requisition cannot close while a PO is still a draft or in approval, or (for a short-close) while a GRN waits for quality inspection.
- **Short-close one line** (purchaser) - writes off the quantity of one line that has not been ordered, with a reason of at least 5 characters.
- **Cancel Requisition** - possible for submitted, returned, approved and in-procurement requisitions. It is refused while a PO is in approval ("a PO approver must reject it, or the purchaser withdraw it") and after goods are received. Cancelling a PO that is already approved needs the Cancel permission on Purchase Orders and a reason. Cancelling also cancels the requisition's POs that are not yet released.
- **Discard Draft** - deletes your own draft.

### 3.9 Export and Import

- **Export** (needs the Export permission) downloads `purchase_requisitions.xlsx`: one bold row per requisition with its lines under it. Prices appear only for users who may see prices.
- **Import** (needs Create) reads a CSV. Download the template from the dialog. Rows with the same PR Ref become one requisition. The file has no Purpose column, so imported requisitions follow the older project rules, and a role that limits the Purposes cannot import. Limits: 10 MB and 5,000 rows. The dialog lists each problem with its row number.

## 4. R.F.Q (Request for Quotation)

An RFQ is raised for **one approved requisition and one purchaser**, and holds that purchaser's lines. One requisition can have several RFQs, one per purchaser.

### 4.1 The R.F.Q list

One table of requisitions waiting for an RFQ ("RFQ pending") and of RFQs already raised. Columns: PR No., RFQ No., Status, Purchaser, Vendor, Created On. Count chips: **RFQ pending**, **RFQs**, **Single vendor**, **Draft**, **Closed**. Use **Start RFQ**, search and the funnel Filters. An RFQ row opens in place to show its lines; **Open** goes to the RFQ.

The stage of an RFQ is shown in plain words: Draft - not sent, Choosing vendor - no PO yet, With Accounts - PO being made, PO made, PO made - sent to store, Closed.

### 4.2 Raise RFQ

Open **Start RFQ** (or **Raise RFQ** on the requisition). The page has five sections:
1. **Purchase Requisition** - the requisition and the lines that go on this RFQ. A line already on another RFQ stays with that RFQ. A line still waiting for the stock check, or issued from stock, cannot be taken. If every line already has an RFQ, the page shows the reason for each line instead of a form.
2. **Vendors to ask for a quotation** - active vendors with an email address in the vendor master.
3. **Quote & terms** - the **quote-by date** (today plus the number of days set in Settings, normally 3) and the commercial terms. If fewer vendors are picked than the minimum set in Settings (normally 3), a written reason is required.
4. **CC** - people who are copied on the vendor mail and told the RFQ went out. They never approve.
5. **Email to the vendors** - the mail exactly as it will go: To, CC, subject, message and the line files. You may edit the subject and the opening message.

Buttons: **Save draft** (nothing is emailed; open Raise RFQ on the same requisition to continue) and **Send RFQ** (locks the RFQ and emails every vendor from your own Microsoft 365 mailbox, so it appears in your Sent Items and vendor replies reach you directly).

If a vendor's email cannot be sent, the reason is shown on the RFQ, for example "<vendor> has no email in the vendor master - add it under Procurement › Vendors, then use Resend." A failed email never undoes the RFQ.

Quote-by reminders: a reminder email goes to vendors who have not quoted the day before the quote-by date, if that setting is on. The purchaser is told the day after how many vendors replied.

### 4.3 The RFQ page

Three tabs: **Details** (summary, commercial terms, CC, lines on this RFQ), **Quotations** (on a locked RFQ it is named **Quotations & POs**: invited vendors, the hand-off panel and the POs of this RFQ) and **With Accounts** (once a vendor was sent to Accounts). Actions on the invited vendors: **Resend**, **Remind**, **Invite more vendors**.

### 4.4 Recording quotes and comparing

Open the comparison page from the RFQ.
1. Section **Vendor**: one tab per invited vendor. Enter the vendor's price for each line the vendor quoted: unit price, discount %, GST %, **Can supply** quantity, delivery days, make offered, plus freight and packing. Attach the vendor's quotation PDF. Click **Save quote**. A vendor can have only one quote on an RFQ; edit it instead of adding another.
2. Section **Comparison & award**: lines are ranked by landed unit cost (price after discount plus a share of freight and packing, GST excluded). A quote that has expired is out of the ranking. **Export Excel** downloads the comparison.
3. **Award by quantity.** By default each line shows its whole open quantity on the lowest quote (L1). Edit the quantities to split a line between vendors, then click **Save awards**. If you award a vendor that is not the lowest on a line, write the reason (at least 5 characters). The total awarded on a line cannot exceed the quantity still to buy.
4. When every line is awarded and saved, only an award summary shows (Item, Quantity, Awarded to) with a **Change awards** button.

### 4.5 Send to Accounts for PO

When awards are saved, click **Send to Accounts for PO** on the RFQ. The dialog lists each awarded vendor with its lines and the vendor papers on file (GST certificate and bank proof for a new vendor; the papers are optional at this step). Accounts are notified by bell, Teams and an email from your mailbox with the awarded lines, ship-to plant, rate, GST and terms.

- The delivery time comes from the quotes (the longest delivery days among the awarded lines), so it is not asked again.
- This needs your role to hold "Send to Accounts" and you must be the RFQ's purchaser (or the Purchase head).
- It is refused with "Nobody is set up to receive the PO work in Accounts. Ask the admin to tick 'Accounts: make the PO' for the Accounts role in Organization › Role & Permissions › Procurement › Purchase Orders" when no Accounts user exists. Ask the administrator to tick it, then send again.
- An RFQ is also refused if a request to take the vendor back is pending, or if nothing is awarded to the vendor.

### 4.6 Changing your mind

| Situation | What to do |
|---|---|
| Awards saved, vendor **not yet** sent to Accounts | **Back to quotes** (asks a reason of at least 5 characters). Awards are cleared; no approval needed. |
| Vendor **already with Accounts** | **Ask to reopen**. Give a reason (at least 10 characters) and pick the vendors. It is decided by approval. If approved, the vendor's POs are cancelled and the awards cleared. The dialog warns that a PO already made must also be cancelled in Tally. |
| Goods, a vendor bill, a service entry, a payment, a bank guarantee, a Before PO receipt, a delivery-cost voucher or an amendment already exists on the vendor's PO | A vendor cannot be taken back. Ask Accounts to **Close PO** instead. |
| Any stage | An **administrator** can use **Revert awards (admin)** on the RFQ. It cancels live POs and the hand-off, clears the awards and returns the RFQ to vendor selection. The purchaser then awards again. It is still blocked if goods were received or a bill was booked. |

## 5. Purchase Orders

### 5.1 The Purchase Orders page

Two views: **All POs** and **Before PO**. There is no button to create a PO.

**All POs** lists every PO with its stage, plus one row for each vendor sent to Accounts that has no PO yet ("Awaiting PO (with Accounts)"). Click a row to open the PO beside the list. Count chips: **All** and **Awaiting PO (with Accounts)**, with the total **Open value**. Search by PO number (portal or Tally), vendor, item or requisition. In the funnel Filters: **Status**, **Delivery** (Overdue, Due in 7 days), **Vendor**, **Purchaser**, **Bill status**, **Sort by**, dates (PO from, PO to) and project.

Columns: PO (Tally number first, portal number small), PO date, Status, Vendor, Requisition, Charged to, Purchaser, Delivery, Delivered, **Billed**, Value, Last activity. The **Billed** column reads Not billed, Part billed, Billed or Received, not billed, from the vendor bills Finance has booked against the PO. Accounts use it to see which POs still await a bill.

PO statuses: Awaiting PO (with Accounts), Returned - Accounts to upload a corrected Tally PO, Waiting for purchaser's terms, Draft, In approval, Approved, Rejected, Returned, With vendor, Partly received, Received (GRN done), Short-closed, Closed, Cancelled.

The side panel has tabs **Items**, **Receipts**, **Approval**, **Accounts**, **Documents** and **Timeline**.

**Before PO** lists goods that Store received before a PO existed. They are stock at once; the PO's GRN later settles them without posting twice.

### 5.2 Accounts: Upload PO

For each vendor the purchaser sent, Accounts:
1. Open the vendor from **Purchase Orders** (the "Awaiting PO" row, or the link in the mail).
2. Make the PO in Tally using the awarded lines.
3. Click **Upload PO** in the "Next step" panel. In the dialog enter the **Tally PO no.**, attach the **Tally PO print (PDF)**, check the prices and GST of each line, choose where the goods are delivered, and click **Upload & send to purchaser**.

Rules: the Tally number is required and cannot be on another live PO. The file must be a PDF of at most 15 MB. Every line needs a unit price above zero and a GST rate (0 is allowed for an exempt item). The quantity cannot exceed what was awarded. The vendor must be active in the vendor master. If something is wrong the dialog says what to correct.

The PO now waits as "Waiting for purchaser's terms". Accounts can also **Close PO** (section 5.6) and, for a PO returned as a PO mistake, **Upload corrected Tally PO**.

### 5.3 Purchaser: terms pages and sending for approval

The purchaser is told "PO ... uploaded - add the terms pages and send it for approval."
1. Open the PO (from All POs, the requisition's PO block, or the Sent to Accounts page).
2. Click **Add terms pages**. The popup **Add terms pages** shows page 2 (Commercial Terms and Conditions: taxes, freight, payment terms, delivery, warranty, inspection, jurisdiction and so on) and page 3 (General Terms). The text starts from the standard wording; Payment terms and Delivery are filled from the awarded quote. Check every value.
3. **Save & download PDF** keeps the values and downloads the pages. **Save & send for approval** asks "Save the terms and send the PO for approval?" and confirms with **Save & send**.
4. From then on the terms are locked, so what the approvers approve is what goes to the vendor. A return unlocks them. **Remove terms pages** deletes saved values while they can still change.
5. **View PO + terms** and **Download PO + terms** give the Tally PO followed by the two terms pages as one PDF.

Other people see the same popup titled **PO terms pages**, read only. Only the purchaser (or the Purchase head) can add the terms; Accounts cannot unless they also hold that role.

For a PO that the purchaser drafted under the older flow, the **Purchase Order draft page** (opened from **Edit & send for approval** on the requisition) lets the purchaser correct prices, quantity, dates, ship-to and Tally PO, **Download PO** (a Word document, saved as PO-<number>.docx, which can be edited in Word), **Send for approval** or **Discard draft PO**. On that page the **Add Project Head** button (shown as **Change** when one is set) names the Project Head who should approve.

### 5.4 PO approval (Director)

- The PO has its own approval, workflow "Purchase order". The standard final stage is the **Director**. Directors are set in Organization › Company Info › Directors. The approver sees the Tally PO, the terms pages, the quotes and flags such as: quantity raised above the requisition, vendor not the lowest quote, single quotation, rate different from the award.
- **Four-eyes:** whoever uploaded the Tally PO, created the PO, or is its purchaser cannot approve it.
- Approvers decide from the approval email, **My Approvals**, or the approval panel on the requisition's Procurement tab. A **comment is required**.
- **Return for changes** asks for a reason:
  - **PO mistake - Accounts upload a corrected Tally PO**: Accounts are told to upload a corrected Tally PO. It then goes back to the purchaser for the terms pages.
  - **PR mistake - the purchaser fixes and resubmits, same Tally PO**: the PO waits for the purchaser to correct and send it again.
  - The popup may also ask whether the return goes **Back to me only** or to **All approvers again**.
- **Reject** cancels that PO. Its quantity returns to the purchaser, who asks Accounts for a new PO or picks another vendor.
- A decision changes only that PO, never the whole requisition.

**Director stamp and signature.** When the final approval is given, the company stamp and the approving Director's signature are printed on every page of the Tally PO and the two terms pages, with "Approved by <name>, <date>". The stamp and signature images are held in the company information. If the Tally file was replaced after approval, nothing is stamped and the PO cannot be sent until it is fixed.

### 5.5 Send to vendor and Move to GRN

After the final approval the PO's purchaser is told "PO ... approved - send it to the vendor" (and "move it to GRN"). The dashboard lists these as **Approved POs to send / move to GRN**.
- **Send to vendor** opens the popup **Send PO to vendor**: To (the vendor's contacts), Cc (you), Subject "Purchase Order <Tally number>", Message and attachments (the stamped PO with terms, plus drawings and specification files that fit in about 3 MB). Edit what you need and click **Send**. It goes from your own mailbox. The PO then shows "Sent to vendor <date>", and the button becomes **Send again**. It is refused if the PO is not yet approved, if no valid address is given, or if the Tally file changed or the stamp or signature is missing; the message says what to fix.
- **Move to GRN** sends an approved PO to Store. It is **the purchaser's step** (the Purchase head or an administrator may do it in the purchaser's absence), not Accounts'. Until it is done, Store cannot receive goods against the PO and the receipt screen says so and names the purchaser. The popup asks "Move to GRN?".

### 5.6 After the PO: delivery, receipt, Close PO

- The purchaser can change the delivery date any time while the goods are awaited (section 3.7). If a delivery date passes, the purchaser is reminded every day by bell, Teams and email.
- Store receives the goods on a GRN against the PO. A line cannot receive more than is still outstanding on the PO. Quality check, stock posting and returns are in the Store guide.
- **Close PO** (Accounts, needs Edit on Purchase Orders) writes off the quantity never received. It is allowed only when the PO is approved and with the store, with no vendor-takeback request, no GRN waiting for the quality check, no pending amendment, and no service entry still in draft. If a balance remains, a reason of at least 10 characters is required. A closed PO takes no further goods.
- **Amendments.** A PO that has been released cannot be edited. A change of quantity, price or terms is a **PO amendment**, approved like a PO. The new quantity cannot go below what is already received or invoiced.
- **Service entries.** Service lines are never received on a GRN. They are accepted as **service entries** against the PO, and accepted entries count as received.
- **Delivery costs** such as freight can be added to the value of the goods through a delivery-cost voucher, so stock is valued with them.

The vendor bill is booked in Finance against the PO and the goods received. It cannot be more than what was received and accepted.

## 6. Vendors and Item Rates

### 6.1 Vendors

Search by name, code, GSTIN, city or contact. The funnel Filters show status (Active is the default; also Inactive, Blocked, All statuses). Actions: **+ Add Vendor**, **Find duplicates** (same GSTIN, same or similar name, same PAN), **Export** and **Import** (each with its permission). The vendor master is shared with Finance. Only an **Active** vendor with an email address can be asked for a quote or given a PO. GSTIN must be unique in the portal.

### 6.2 Item Rates

Search an item by code or name to see the vendors that supplied it, their last quotes and approved POs, price history, the **approved vendors** for the item and **rate contracts** (an agreed rate with a vendor, with validity dates). Rates are updated automatically when a PO is finally approved. The tab needs the Item Rates permission under Vendors.

## 7. M.I.S Report

The module's analytics page, for the Purchase team. It counts requisitions in your Procurement data scope.

- **Period** is chosen in the funnel Filters: Daily, Weekly (the default), Monthly, Yearly or Custom. Custom shows **From** and **To** dates; if From is after To the page says "The From date must be on or before the To date."
- **Count chips:** PRs created, PRs approved, PRs rejected, PRs pending approval, POs raised, POs approved, POs pending approval.
- **Charts:** "Trend - Created vs Approved vs PO Raised" (one bar group per day, or per month for Yearly) and "PRs by Category". A table lists approvers with requests pending.
- **Export** downloads the report as Excel (needs the Export permission).
- **Purchase tracking Excel** downloads one row per requisition line and PO with vendor, RFQ, PO approval, store, GRN and balance.

## 8. Settings (gear icon)

Open the gear next to the bell: **Procurement settings**. It needs the Settings permission; without Edit it is read only.
- **Purpose rules** - a table of the six Purposes. Click a row to see and change its rules: which categories and item types it allows, the requirement type, what it is charged to, and whether lines belong to a project. A "Changed" mark shows a rule that differs from the standard. **Reset to default** returns to the standard rules; requisitions already raised are not affected. Save with **Save rules**.
- The RFQ settings **Days vendors get to quote**, **Minimum vendors per RFQ**, **Remind vendors a day before the quote-by date**.
- The groups **RFQ by email** and **Director stamp and signature on the PO** - the switch for the stamp, and the position and width of the stamp block on the page.

Things that are **not** in Settings: who approves PRs and POs (Organization › Approval Workflows), who is told about what (Organization › Role & Permissions › Notifications), who the Accounts users are (the role tick "Accounts: make the PO"), and the PO terms wording (it starts from the standard text and is edited per PO on the terms pages).

## 9. Permissions

Permissions are given per role in Organization › Role & Permissions › Procurement. The main ones:

| Permission | What it allows |
|---|---|
| Purchase Requisitions: View, Create, Edit, Submit, Cancel, Export | Raise, edit, submit, cancel and export requisitions. |
| Purchase Requisitions: Approve, Reject | Needed in addition to being named as an approver. |
| Purchase Requisitions: My Lines, All purchasers' lines | Work your own lines; the Purchase head sees and moves everyone's. |
| Purchase Requisitions: Stock check & issue | See stock, issue from stock, send a line to procurement. |
| Purchase Requisitions: Close / short-close | Close and short-close requisitions and lines. |
| Purchase Requisitions: Prices | See prices. Without it, rates, tax and values are blank. |
| R.F.Q: View, Create, Edit | See, raise and work RFQs. |
| R.F.Q: Vendor quotes, Comparison, Award, Send to Accounts, Ask to reopen | Each step of the RFQ. |
| Purchase Orders: View, Create, Edit, Submit | See POs; Accounts upload (Create and Submit); edit drafts and Close PO (Edit). |
| Purchase Orders: **Accounts: make the PO** | Marks the Accounts users who receive the PO work. Must be ticked for at least one role, or Send to Accounts fails. |
| Purchase Orders: PO document | Open and upload the Tally PO PDF. |
| Vendors: View, Create, Edit, Export, Import; Item Rates | Vendor master and Item Rates. |
| M.I.S Report: View, Export | Analytics. |
| Settings: View, Edit | The gear page. |

**Data scope.** Each role sees "own and assigned" records unless an administrator sets a wider scope. A requester sees their own requisitions; a purchaser sees requisitions and POs where they are the purchaser; approvers always see what they must approve; people on a Notify list can open the requisition read only. Accounts PO makers can read every PO Accounts uploaded and every requisition that has a vendor sent to Accounts.

## 10. Documents, notifications and links to other modules

**Documents.**
- The PO document in the portal is a managed Word document (it can be edited in Word and is versioned). From the draft page use **Download PO**.
- The Tally PO is a PDF made in Tally and uploaded by Accounts. With its two terms pages and the Director stamp and signature it forms the PDF that goes to the vendor.
- Requisition and RFQ attachments, vendor quotes and the Tally PDF are kept in the company SharePoint.
- Links to a requisition, RFQ or PO are signed links. If a link is edited by hand the page says the link is invalid; open the record from its list instead.

**Notifications.** Who is told is set per role in Role & Permissions › Notifications. By default:
- Approvers (bell, Teams, email with Approve/Reject): a PR or PO waiting for them.
- Requester: PR approved, returned, rejected, cancelled, closed; a line issued from stock; a new delivery date.
- Purchasers: PR approved with lines for them; a line moved to them; a PO uploaded by Accounts (add the terms pages); a PO approved (send to vendor); an RFQ quote-by date reached; a PO overdue.
- Accounts: a vendor sent for PO; a corrected Tally PO needed; a vendor invoice uploaded on a GRN; a request to take a vendor back.
- People on a Notify or CC list: information only.

**Links to other modules.**
- **Store:** stock levels drive the stock check; an issue from stock creates a Store issue; an approved PO feeds the GRN; the GRN posts stock; the item code is given on the GRN for items typed by hand.
- **Finance:** vendors are a shared master; the vendor bill is matched to the PO and the goods received; the Billed column on All POs shows bill progress.
- **Projects and R&D:** a Project, Service or Store requirement PR names the project (and its Project Head); a New development PR is tied to an R&D project.
- **Service and Maintenance:** a service request or a maintenance work order can raise a requisition (a service request raises one already approved).
- **Quality:** a vendor blocked on the approved vendor list cannot be given a PO for those items.
- **Organization:** approval workflows, roles, departments and company information (Directors, stamp, signature).

## 11. Common messages and how to fix them

| Message (or what you see) | Reason | What to do |
|---|---|---|
| Cannot Save Request - "Add at least one item line before submitting the requisition." | A submitted requisition needs a line. | Add an item, then submit. |
| "Editing is locked: ..." | An approver has already acted, or an RFQ, PO or issue exists. | Ask the approver to return it, or cancel and raise a new PR. |
| "Write a comment with your approval - Purchase requisition approvals need one" | Every approval, return and rejection needs a comment. | Type a comment and decide again. |
| "Can't submit for approval - Stage '...'" | No approver can be found for a stage (nobody is eligible, or the only candidate is the requester). | Ask the administrator to fix the stage in Organization › Approval Workflows. |
| "Only the Purchase head can raise an RFQ for another purchaser." | You tried to raise an RFQ in another purchaser's name. | Raise it in your own name, or ask the Purchase head. |
| "Only N vendor(s) picked ... asks for at least M." | Fewer vendors than the minimum and no reason written. | Add vendors, or write the reason. |
| "Set the quote-by date" / "The quote-by date is in the past" | The quote-by date is missing or old. | Pick today or a later date. |
| "<vendor> has no email in the vendor master - add it under Procurement › Vendors, then use Resend." | The vendor cannot be mailed. | Add the email on the vendor, then **Resend**. |
| "... is L2, not L1 ... write why it gets this line" | You awarded a line to a vendor that is not the lowest. | Write the reason and save again. |
| "Nobody is set up to receive the PO work in Accounts ..." | No role has "Accounts: make the PO". | Ask the administrator to tick it for the Accounts role. |
| "... is already with Accounts ... Use 'Ask to reopen'" | A vendor already sent cannot be sent again or have its awards changed. | Use **Ask to reopen**. |
| "... can't be taken back. Ask Accounts to close the PO with a short-close" | Goods, a bill, a payment or another record exists. | Ask Accounts to **Close PO**. |
| Move to GRN is done by <name> (the purchaser of PO ...) | You are not the PO's purchaser. | Ask that purchaser, or the Purchase head when they are away. |
| Store cannot receive: the PO has not been moved to GRN | The PO is approved but the purchaser has not clicked **Move to GRN**. | The purchaser moves it, then Store receives. |
| Tally number already used | The Tally PO number is on another live PO. | Check the number; discard or correct the other PO if it is a mistake. |
| "Only a received or partially received requisition can be closed" | Close needs goods received. | Wait for the GRN, or **Cancel Requisition** if nothing was bought. |
| "Invalid link" | The address of a record was changed. | Open the record from its list. |

## 12. Things to know

- Pick the **Purpose** first; it decides the fields on the form.
- The purchaser is chosen by **taking the line onto an RFQ**, not on the requisition form. (The purchaser by Item Master category setting is switched off at present.)
- Awards are made **by quantity**; one line can go to several vendors, and one PO is made per vendor.
- After **Send to Accounts for PO**, awards for that vendor cannot be edited. Use **Ask to reopen**.
- The Tally PO number and PDF are mandatory before a PO can be approved.
- The purchaser adds the terms pages and sends the PO for approval; Accounts do not.
- Nobody approves their own PR; nobody who uploaded, created or buys a PO can approve it.
- The Director's stamp and signature are printed only on the final approved file. If the Tally PDF is replaced afterwards, it is not stamped.
- **Move to GRN** and **Send to vendor** are the purchaser's steps after approval, and the home dashboard reminds the purchaser of them.
- A requisition cannot be edited once an approver has approved it, an RFQ exists or goods were issued; cancel and raise a new one if the need changed.
- Filters are behind the funnel button; count chips filter the list when clicked.
- Pop-ups close only with **Cancel** or the **X**.
