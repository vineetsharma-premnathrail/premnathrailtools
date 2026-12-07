---
doc_id: ERP-MOD-CRM-013
title: CRM - Dashboard, reports and exports
category: Module
status: Draft
version: 1.0
owner: Vineet Sharma (Project Lead)
audience: Business development users, sales managers, partners, administrators, developers
last_verified: 2026-12-07
review_cycle: Monthly
source_commit: 3cdd5ead plus uncommitted working-tree changes
sources: backend/app/modules/crm/routes/dashboard.py, backend/app/modules/crm/routes/exports.py, backend/app/modules/crm/routes/opportunity.py, backend/app/modules/crm/reporting.py, backend/app/modules/crm/schemas/dashboard.py, backend/app/modules/crm/services/opportunity.py, backend/app/core/reporting/router.py, backend/app/core/reporting/engine.py, backend/app/core/reporting/dashboards.py, backend/app/core/reporting/registry.py, backend/app/core/reporting/features.py, backend/app/core/reporting/dates.py, backend/app/core/reporting/xlsx.py, backend/app/core/features/crm.py, backend/app/core/data_scope.py, backend/app/modules/erp/importing.py, backend/app/modules/main/routes/home.py, backend/app/modules/main/routes/analytics.py, frontend/src/app/dashboard/crm/page.tsx, frontend/src/app/dashboard/crm/reports/page.tsx, frontend/src/app/dashboard/crm/followups/page.tsx, frontend/src/components/reports/ModuleDashboardPage.tsx, frontend/src/components/crm/CrmNav.tsx, frontend/src/lib/crmShortcuts.ts, frontend/src/lib/sdApi.ts, frontend/src/lib/tour/configs/crmDashboard.ts, frontend/src/lib/tour/configs/crmReports.ts
---

# CRM - Dashboard, reports and exports

This document states exactly what CRM shows as numbers: the CRM Dashboard (landing page), the follow-up buckets behind its cards, the Reports tab (a "Leads" dashboard built on the shared reports framework), the Excel exports of the Organizations and Inquiries & Tenders lists, and the opportunity endpoints that exist in the API. It also lists what does not exist. The records behind the numbers are described in [inquiries.md](inquiries.md), [tenders.md](tenders.md), [quotations.md](quotations.md), [organizations-and-customer-master.md](organizations-and-customer-master.md) and [activities-and-followups.md](activities-and-followups.md). Permission keys and the module-wide matrix are in [crm-settings-and-access.md](crm-settings-and-access.md).

Generated references: [CRM API](../../03-reference/api/crm.md), [CRM tables](../../03-reference/database/crm.md), [permissions](../../03-reference/permissions.md).

## 1. Place in the business flow

The dashboard and the reports serve the Customer and BD steps of the core flow: how much new business is coming in, where it stands and what was quoted. They only read; nothing on these screens changes a record.

## 2. Screens

| Screen | Route | Needs | Purpose | Source |
|---|---|---|---|---|
| CRM Dashboard | `/dashboard/crm` | `crm:dashboard:view` | Count cards, "recently viewed" lists, "Recent Follow Ups" | `frontend/src/app/dashboard/crm/page.tsx:64`, `backend/app/modules/crm/routes/dashboard.py:22` |
| Follow-ups | `/dashboard/crm/followups` | CRM app and View on an Organizations or Inquiries & Tenders tab | Target of three cards; described in [activities-and-followups.md](activities-and-followups.md) | `frontend/src/app/dashboard/crm/followups/page.tsx:38` |
| Reports | `/dashboard/crm/reports` | `crm:reports:view` | One dashboard page, "Leads" | `frontend/src/app/dashboard/crm/reports/page.tsx:6`, `backend/app/modules/crm/reporting.py:437` |
| Lists with counters | `/dashboard/crm/organizations`, `/dashboard/crm/inquiries` | per list | The cards of the dashboard link here; the lists carry their own filter chips and "Export" | `frontend/src/app/dashboard/crm/page.tsx:87`, `frontend/src/app/dashboard/crm/inquiries/page.tsx:349` |

The CRM navigation shows the tabs Dashboard, Customer Organizations, Inquiries & Tenders, Products, Knowledge Hub, Reports; Settings is a gear next to the bell. Each tab shows only when the user holds View on it (`frontend/src/components/crm/CrmNav.tsx:16`, `frontend/src/components/crm/CrmNav.tsx:80`, `frontend/src/components/crm/CrmNav.tsx:81`, `frontend/src/components/crm/CrmNav.tsx:82`).

### Landing rule

"CRM" opens the Dashboard when the role may view it. A role without View on the Dashboard is redirected to the first CRM tab it may open (Organizations, Inquiries & Tenders, Products, Knowledge Hub, Reports, in that order), and, only if none, to Settings; a role with the CRM app but no tab sees: "Your role opens the CRM app but no CRM tab (Dashboard, Customer Organizations, Inquiries & Tenders, Products, Knowledge Hub or Reports). Ask an admin to tick View on the tabs you need in Organization › Role & Permissions › CRM." (`frontend/src/components/crm/CrmNav.tsx:37`, `frontend/src/components/crm/CrmNav.tsx:38`, `frontend/src/components/crm/CrmNav.tsx:39`, `frontend/src/components/crm/CrmNav.tsx:40`, `frontend/src/app/dashboard/crm/page.tsx:26`, `frontend/src/app/dashboard/crm/page.tsx:57`, `frontend/src/app/dashboard/crm/page.tsx:58`). The same guard sends a user without View on the Reports (or Settings) tab to their CRM home instead of rendering a page that would answer 403 (`frontend/src/components/crm/CrmNav.tsx:48`, `frontend/src/components/crm/CrmNav.tsx:53`).

## 3. CRM Dashboard

`GET /crm/dashboard` requires the tab permission `crm:dashboard:view` (`backend/app/modules/crm/routes/dashboard.py:19`, `backend/app/modules/crm/routes/dashboard.py:22`). The page title is "CRM Dashboard" with "Welcome back, <name>. Here is the state of your business development pipeline." (`frontend/src/app/dashboard/crm/page.tsx:69`, `frontend/src/app/dashboard/crm/page.tsx:71`). A load failure shows "Could not load the CRM dashboard. Reload the page; if it persists, check your connection and that you still have CRM access." with a Reload button (`frontend/src/app/dashboard/crm/page.tsx:39`, `frontend/src/app/dashboard/crm/page.tsx:79`).

### Data scope of the dashboard

Every count and every "recent" list is limited to the user's CRM data scope: organizations, inquiries and tenders through `apply_scope`, follow-ups through the follow-up scope filter; deleted records are excluded (`backend/app/modules/crm/routes/dashboard.py:25`, `backend/app/modules/crm/routes/dashboard.py:26`, `backend/app/modules/crm/routes/dashboard.py:29`). Customer organizations are shared master data, so their count is the same for every CRM user (`backend/app/core/data_scope.py:212`). A note above the cards ("Showing records within your data access: <level>. ...") shows when the user's scope is narrower than the entire organization (`frontend/src/app/dashboard/crm/page.tsx:85`, `frontend/src/components/shared/ScopeNote.tsx:27`). The scope levels and their meaning are in [crm-settings-and-access.md](crm-settings-and-access.md).

### The count cards

Each card is a link; clicking it opens the list the number comes from (`frontend/src/app/dashboard/crm/page.tsx:154`, `frontend/src/app/dashboard/crm/page.tsx:165`).

| Card (label on screen) | Value (field of the response) | Definition in code | Opens | Source |
|---|---|---|---|---|
| Organizations | `total_organizations` | Live customer organizations in scope | `/dashboard/crm/organizations` | `backend/app/modules/crm/routes/dashboard.py:31`, `frontend/src/app/dashboard/crm/page.tsx:87` |
| Inquiries | `total_inquiries` | Live inquiries in scope, any status, closed ones included | `/dashboard/crm/inquiries?type=inquiry` | `backend/app/modules/crm/routes/dashboard.py:32`, `frontend/src/app/dashboard/crm/page.tsx:88` |
| Tenders | `total_tenders` | Live tenders in scope, any status | `/dashboard/crm/inquiries?type=tender` | `backend/app/modules/crm/routes/dashboard.py:33`, `frontend/src/app/dashboard/crm/page.tsx:89` |
| Open follow-ups | `open_followups` | Follow-ups in scope with status `Open` | `/dashboard/crm/followups?bucket=open` | `backend/app/modules/crm/routes/dashboard.py:35`, `frontend/src/app/dashboard/crm/page.tsx:90` |
| Overdue follow-ups | `overdue_followups` | Status `Open` and `next_followup` before today | `/dashboard/crm/followups?bucket=overdue` | `backend/app/modules/crm/routes/dashboard.py:36`, `frontend/src/app/dashboard/crm/page.tsx:91` |
| Due today | `today_activities` | Status `Open` and `next_followup` equal to today | `/dashboard/crm/followups?bucket=today` | `backend/app/modules/crm/routes/dashboard.py:37`, `frontend/src/app/dashboard/crm/page.tsx:92` |
| Pending tenders | `pending_tenders` | Tenders in scope whose status is not "Closed – Ordered", "Closed – Not Ordered" or "Tender Cancelled" | `/dashboard/crm/inquiries?type=tender&stat=pending` | `backend/app/modules/crm/routes/dashboard.py:39`, `frontend/src/app/dashboard/crm/page.tsx:93` |

"Today" is the server's calendar date (`date.today()`), not an explicit India date (`backend/app/modules/crm/routes/dashboard.py:24`). The Inquiries & Tenders list applies the same "pending" rule when it opens with `stat=pending` and has its own chips Leads, Inquiries, Tenders published, Tender participation and Pending tenders (`frontend/src/app/dashboard/crm/inquiries/page.tsx:50`, `frontend/src/app/dashboard/crm/inquiries/page.tsx:88`, `frontend/src/app/dashboard/crm/inquiries/page.tsx:135`).

### The lists

| Block | Content | Source |
|---|---|---|
| Recently Viewed Customer Organizations, Recently Viewed Inquiries, Recently Viewed Tenders | The last 5 records of each kind that this user opened, newest first, kept in the browser's `localStorage` under a key with the user id; they cannot be removed. Until the user has opened any record the block says "You haven't opened any yet — showing the newest." and lists the 5 newest records the API returned (by creation time). "View all →" opens the full list | `frontend/src/lib/crmShortcuts.ts:24`, `frontend/src/lib/crmShortcuts.ts:27`, `frontend/src/lib/crmShortcuts.ts:34`, `frontend/src/app/dashboard/crm/page.tsx:224`, `backend/app/modules/crm/routes/dashboard.py:43`, `backend/app/modules/crm/routes/dashboard.py:44`, `backend/app/modules/crm/routes/dashboard.py:45` |
| Recent Follow Ups | The 5 follow-ups in scope created most recently: type, remarks (formatting stripped) and status; a row opens its inquiry or tender, an organization follow-up is not clickable | `backend/app/modules/crm/routes/dashboard.py:46`, `frontend/src/app/dashboard/crm/page.tsx:124`, `frontend/src/app/dashboard/crm/page.tsx:135`, `frontend/src/app/dashboard/crm/page.tsx:137` |

Empty blocks show "No records yet." (`frontend/src/app/dashboard/crm/page.tsx:186`, `frontend/src/app/dashboard/crm/page.tsx:221`). Opening a record from the lists uses its signed page link; a visit saved before signed links existed opens the list instead (`frontend/src/app/dashboard/crm/page.tsx:46`, `frontend/src/app/dashboard/crm/page.tsx:48`). Pins of inquiries and tenders on the list page use the same browser storage (`frontend/src/lib/crmShortcuts.ts:21`).

The response contains full inquiry, tender, organization and follow-up objects for these five-row lists, not only the fields the page shows (`backend/app/modules/crm/schemas/dashboard.py:8`, `backend/app/modules/crm/schemas/dashboard.py:16`).

### Other places CRM numbers appear

| Place | Number | Source |
|---|---|---|
| Home screen card "Overdue follow-ups" | Open follow-ups in scope with a past date; shown only to users with the CRM app and View on Customer Organizations or on Inquiries & Tenders; inquiry and tender follow-ups are left out when the role lacks the Follow-ups feature; opens the Overdue bucket | `backend/app/modules/main/routes/home.py:41`, `backend/app/modules/main/routes/home.py:52`, `backend/app/modules/main/routes/home.py:56` |
| Management cockpit KPI "Open enquiries & tenders" | Open inquiries plus open tenders, company-wide, with "<n> new this month"; shown according to the cockpit rules of the Organization module | `backend/app/modules/main/routes/analytics.py:69`, `backend/app/modules/main/routes/analytics.py:81`, `backend/app/modules/main/routes/analytics.py:167` |
| Inquiries & Tenders list chips | Leads, Inquiries, Tenders published, Tender participation, Pending tenders; each chip toggles a filter of the list | `frontend/src/app/dashboard/crm/inquiries/page.tsx:344`, `frontend/src/app/dashboard/crm/inquiries/page.tsx:348` |
| Knowledge Hub counts | Folders, Documents, Videos, Expired; each toggles a filter | see [document-library.md](document-library.md) |

## 4. Reports tab (the "Leads" dashboard)

The page `/dashboard/crm/reports` is the shared `ModuleDashboardPage` with module `crm`, title "Reports", subtitle "How many leads came in, from where and for which products", and no "Detailed data" tab (`dataTab={false}`) (`frontend/src/app/dashboard/crm/reports/page.tsx:10`, `frontend/src/app/dashboard/crm/reports/page.tsx:14`, `frontend/src/app/dashboard/crm/reports/page.tsx:15`). In CRM the Reports tab has the actions `view` and `export` (`backend/app/core/permission_registry.py:95`). The dashboard definition and every report registered by CRM use the tab key `reports` by default (`backend/app/core/reporting/registry.py:135`, `backend/app/core/reporting/registry.py:307`). An unused leftover grant `crm:reports:print` is retired (`backend/app/core/permission_registry.py:528`).

Only one dashboard page exists. The owner removed Open pipeline, Won & Lost, Quotations, Sales team, Detailed data, Win rate and Expected value pages from CRM Reports on 2026-10-27 (comment in the registration) (`backend/app/modules/crm/reporting.py:434`, `backend/app/modules/crm/reporting.py:435`).

### Framework endpoints used

These are mounted once for all modules under `/reports` (`backend/app/core/reporting/router.py:35`).

| Method and path | Purpose | Permission | Source |
|---|---|---|---|
| `GET /reports/crm` | Catalogue: what this user may use (datasets, dashboards, presets, `can_export`, `sees_money`, `sees_people`) | `crm:reports:view`; otherwise HTTP 403 | `backend/app/core/reporting/router.py:104`, `backend/app/core/reporting/router.py:109`, `backend/app/core/reporting/router.py:196` |
| `POST /reports/crm/dashboard/overview` | Evaluate the page with a period and filters | tab view | `backend/app/core/reporting/router.py:221` |
| `GET /reports/crm/dashboard/overview/export` (`?visual=<id>` for one card) | Excel of the page or of one chart | `crm:reports:export` | `backend/app/core/reporting/router.py:229`, `backend/app/core/reporting/dashboards.py:150` |
| `GET /reports/crm/{report}` | Run a report at summary or detail level | tab view | `backend/app/core/reporting/router.py:271`, `backend/app/core/reporting/engine.py:605` |
| `GET /reports/crm/{report}/options/{filter}` | Scoped lookup for a filter, at most 50 values | tab view | `backend/app/core/reporting/router.py:279` |
| `GET /reports/crm/{report}/export` | Designed Excel of a report | `crm:reports:export` | `backend/app/core/reporting/router.py:319`, `backend/app/core/reporting/engine.py:607` |

The two registered reports are `lead_explorer` ("Lead list") and `quotation_explorer` ("Quotation list"), section "Explore", kind pivot; they back the "Show data" popup and the export, and defaults are the preset `this_fy`, level `detail` (`backend/app/modules/crm/reporting.py:408`, `backend/app/modules/crm/reporting.py:410`, `backend/app/modules/crm/reporting.py:415`). No chart of the Leads page uses the quotation dataset, so the quotation list cannot be opened from the screen; it is reachable only through the API and export (`backend/app/modules/crm/reporting.py:436`, `backend/app/modules/crm/reporting.py:460`).

### Page controls

- A period bar with the presets This month, Last month, This quarter, Last quarter, This financial year, Last financial year, Last 30 days, Last 90 days and Custom; the page opens on This month. A comparison switch offers "Previous period" and "Same period last year" (`backend/app/core/reporting/dates.py:13`, `backend/app/core/reporting/dates.py:19`, `frontend/src/components/reports/ModuleDashboardPage.tsx:29`).
- The date basis of the page is "Received date" (the day the inquiry was created, Indian time) (`backend/app/modules/crm/reporting.py:438`, `backend/app/modules/crm/reporting.py:325`).
- Slicers (filters): BD owner, Customer, Railway zone, Lead source, Product category, Stage, Priority (`backend/app/modules/crm/reporting.py:430`).
- Clicking a bar, slice or point filters every other card (hold Ctrl or Shift to pick more; click again to unselect); the "..." on a card opens "Show data" and "Export this to Excel"; "Clear" removes all filters (`frontend/src/lib/tour/configs/crmReports.ts:24`, `frontend/src/components/reports/ModuleDashboardPage.tsx:164`, `frontend/src/components/reports/ModuleDashboardPage.tsx:171`).
- A button "Export to Excel" ("Preparing..." while busy) exports the current page (`frontend/src/components/reports/ModuleDashboardPage.tsx:254`).
- When nothing matches: "Nothing to show for this period and these filters. Widen the dates or clear a filter." (`frontend/src/components/reports/ModuleDashboardPage.tsx:28`). When the records behind a card are not available for the user's access: "The records behind this chart are not available for your access." (`frontend/src/components/reports/ModuleDashboardPage.tsx:158`).

### Leads dataset: what one row is

A lead is one live inquiry in the viewer's data scope (an inquiry is the CRM lead). Rows are built in Python from narrow selects and then filtered by the engine (`backend/app/modules/crm/reporting.py:6`, `backend/app/modules/crm/reporting.py:89`, `backend/app/modules/crm/reporting.py:92`, `backend/app/modules/crm/reporting.py:94`).

- Outcome: `won` when the inquiry is at stage Order Received or status Closed - Ordered; `lost` at stage or status Closed - Not Ordered; otherwise `open` (`backend/app/modules/crm/reporting.py:106`, `backend/app/modules/crm/reporting.py:107`, `backend/app/modules/crm/reporting.py:386`).
- Closed date: the close time, else, for older or imported won or lost leads, the last change time (`backend/app/modules/crm/reporting.py:109`, `backend/app/modules/crm/reporting.py:110`).
- Age of an open lead in days from the received date; age buckets 0-7, 8-30, 31-90, 91-180, "Over 180 days" (`backend/app/modules/crm/reporting.py:44`, `backend/app/modules/crm/reporting.py:58`, `backend/app/modules/crm/reporting.py:111`).
- A lead is "Quoted" when it has at least one quotation (a count of quotations by inquiry) (`backend/app/modules/crm/reporting.py:98`, `backend/app/modules/crm/reporting.py:130`).
- "Follow-up overdue" is an open lead whose `next_followup_date` (a field of the inquiry) is before today (`backend/app/modules/crm/reporting.py:129`).
- Text values missing on the record show "Not set"; a lead without a BD owner shows "No BD owner" (`backend/app/modules/crm/reporting.py:47`, `backend/app/modules/crm/reporting.py:119`).
- Lost reasons come from the lost-reason list of the opportunity service; the competitor is the typed text (`backend/app/modules/crm/reporting.py:121`, `backend/app/modules/crm/reporting.py:122`).

### KPI cards

| Card title | Measure | Definition printed on the card | Source |
|---|---|---|---|
| Leads received | `count` | "Counts the leads received in the chosen period. Every inquiry created, whatever its stage." | `backend/app/modules/crm/reporting.py:441`, `backend/app/modules/crm/reporting.py:431` |
| Customers | `customers` | "... Different customers who sent a lead." | `backend/app/modules/crm/reporting.py:442` |
| Still open | `open` | "... Of those, leads not yet won or lost." | `backend/app/modules/crm/reporting.py:443` |
| Won | `won` (better = up) | "... Of those, leads that became an order." | `backend/app/modules/crm/reporting.py:444` |
| Lost | `lost` (better = down) | "... Of those, leads closed as not ordered." | `backend/app/modules/crm/reporting.py:445` |
| Leads quoted % | `quote_rate` (better = up) | "... Share of leads that got at least one quotation." | `backend/app/modules/crm/reporting.py:446` |

The KPI cards for Still open, Won, Lost and Leads quoted drill down to the leads behind them (`drill` filters `f_outcome=open`, `won`, `lost` and `f_quoted=1`) (`backend/app/modules/crm/reporting.py:273`, `backend/app/modules/crm/reporting.py:274`, `backend/app/modules/crm/reporting.py:275`, `backend/app/modules/crm/reporting.py:278`).

### Charts

| Chart | Kind | Grouped by | Measure | Window and size | Definition printed | Source |
|---|---|---|---|---|---|---|
| Leads by month | column | Month | count | last 12 months, double width | "Leads received each month over the last 12 months." | `backend/app/modules/crm/reporting.py:449` |
| Leads by source | donut | Lead source | count | | "Where the leads came from (website, referral, exhibition ...)." | `backend/app/modules/crm/reporting.py:451` |
| Received, won and lost by month | line | Month | count, won, lost | last 12 months, double width | "For each month: leads received and how many of those were won or lost." | `backend/app/modules/crm/reporting.py:452` |
| Leads by stage | donut | Stage | count | | "Where the leads of the period stand now." | `backend/app/modules/crm/reporting.py:454` |
| Leads by product category | horizontal bar | Product category | count | top 10 | "Product categories asked for most." | `backend/app/modules/crm/reporting.py:455` |
| Leads by railway zone | column | Railway zone | count | top 12 | "Railway zones the leads came from." | `backend/app/modules/crm/reporting.py:456` |
| Top 10 customers | horizontal bar | Customer | count | top 10 | "Customers who sent the most leads." | `backend/app/modules/crm/reporting.py:457` |

None of the page's cards shows money (expected value, won value) and none is grouped by BD owner; money and per-person measures exist in the dataset and in the exports (next sections) (`backend/app/modules/crm/reporting.py:441`, `backend/app/modules/crm/reporting.py:458`).

### Dimensions, measures, filters and columns of the Leads dataset

The dataset `lead` ("Leads (inquiries)", noun "leads") has the following (`backend/app/modules/crm/reporting.py:396`, `backend/app/modules/crm/reporting.py:398`, `backend/app/modules/crm/reporting.py:400`).

| Kind | Items | Source |
|---|---|---|
| Dimensions | BD owner (people), Customer, Railway zone, Division, Lead source, Product category, Product, Stage, Status, Priority, Open / won / lost, Lost reason, Lost to (competitor), Age of open lead, Quotation made, and the time buckets Week, Month, Quarter, Financial year | `backend/app/modules/crm/reporting.py:257`, `backend/app/modules/crm/reporting.py:250` |
| Measures, counts | Leads, Customers, Open, Won, Lost, Closed (won + lost), Quoted, Follow-up overdue, BD owners with leads (people) | `backend/app/modules/crm/reporting.py:271`, `backend/app/modules/crm/reporting.py:281` |
| Measures, percentages | Win rate % = Won / Closed; Leads quoted % = Quoted / Leads | `backend/app/modules/crm/reporting.py:277`, `backend/app/modules/crm/reporting.py:279` |
| Measures, time | Avg days to close, Avg age of open leads (days), Oldest open lead (days) | `backend/app/modules/crm/reporting.py:282`, `backend/app/modules/crm/reporting.py:284` |
| Measures, money (need Prices & margins) | Expected value (₹), Open pipeline value (₹), Won value (₹) | `backend/app/modules/crm/reporting.py:285`, `backend/app/modules/crm/reporting.py:287` |
| Filters | BD owner, Customer, Railway zone, Division, Lead source, Product category, Product, Stage, Status, Priority, Open / won / lost, Quotation made | `backend/app/modules/crm/reporting.py:290`, `backend/app/modules/crm/reporting.py:297` |
| Date fields | Received date (default), Closed date (won or lost), Expected order date, All dates | `backend/app/modules/crm/reporting.py:324`, `backend/app/modules/crm/reporting.py:329` |
| Columns of the record list (default ticked in brackets) | Inquiry No (default, link to the inquiry), Received on (default), Customer (default), Railway zone (default), Division, Lead source (default), Product category (default), Product, Stage (default), Status, Priority, BD owner (default), Quotations (default, total), Expected value (₹) (default, money, total), Probability %, Expected order date, Closed on, Days to close, Age (days), Lost reason, Lost to | `backend/app/modules/crm/reporting.py:306`, `backend/app/modules/crm/reporting.py:322` |

Money measure definitions printed under "Definitions": "Expected value: The expected order value typed on the inquiry, in rupees. Needs Prices & margins." (`backend/app/modules/crm/reporting.py:388`). The other definitions are Lead, Won, Closed date, Lost, Win rate %, Quoted value, Acceptance %, BD owner (`backend/app/modules/crm/reporting.py:383`, `backend/app/modules/crm/reporting.py:391`).

### Quotation dataset

The dataset `quotation` ("Quotations") has one row per quotation of a live inquiry or tender in scope, with the lead fields copied in (a tender's row shows the tender number where an inquiry's shows the inquiry number). Quoted value is kept apart per currency: Domestic quotations in rupees (`value_inr`), Export quotations in US dollars (`value_usd`); the two are never added together. The quotation total is as printed: lump sum = price plus GST (zero GST for Export), item-wise = sum of line totals minus the discount (percent or flat) (`backend/app/modules/crm/reporting.py:13`, `backend/app/modules/crm/reporting.py:66`, `backend/app/modules/crm/reporting.py:151`, `backend/app/modules/crm/reporting.py:167`, `backend/app/modules/crm/reporting.py:179`). A tender's quotation has product category "Not set" and its BD owner is matched from the typed owner name to a user (`backend/app/modules/crm/reporting.py:135`, `backend/app/modules/crm/reporting.py:146`).

| Kind | Items | Source |
|---|---|---|
| Dimensions | BD owner, Customer, Railway zone, Lead source, Product category, Quotation status, Domestic / Export, Pricing, Week, Month, Quarter, Financial year | `backend/app/modules/crm/reporting.py:331` |
| Measures | Quotations, Leads quoted, Sent to customer (sent, accepted, lost, expired), Accepted, Lost, Accepted + lost, Acceptance %, Quoted value (₹, Domestic), Quoted value ($, Export), Accepted value (₹, Domestic) | `backend/app/modules/crm/reporting.py:340`, `backend/app/modules/crm/reporting.py:352` |
| Filters | BD owner, Customer, Quotation status, Domestic / Export, Railway zone, Lead source, Product category | `backend/app/modules/crm/reporting.py:355` |
| Quotation status labels | Draft, Waiting for approval, Approved, Sent to customer, Accepted, Lost, Expired | `backend/app/modules/crm/reporting.py:45` |
| Date fields | Quote date (default), All dates | `backend/app/modules/crm/reporting.py:377` |
| Columns | Quotation No (default), Quote date (default), Inquiry / Tender No (default), Customer (default), Status (default), Domestic / Export (default), Pricing, Items, Revisions, BD owner (default), Railway zone, Value (₹) (default, money, total), Value ($) (default, money, total) | `backend/app/modules/crm/reporting.py:365` |

### Who sees what: scope, money and people

- Data scope: every row starts from the viewer's CRM data scope of inquiries (and tenders for quotations); a quotation whose parent is outside the scope or deleted is left out (`backend/app/modules/crm/reporting.py:92`, `backend/app/modules/crm/reporting.py:94`, `backend/app/modules/crm/reporting.py:164`). The export header carries a label of the viewer's scope (`backend/app/core/reporting/engine.py:792`, `backend/app/core/reporting/router.py:247`).
- Money: measures, columns and filters marked money need the feature "Prices & margins" (`crm:inquiries_tenders.prices:view`); without it they are not offered, a card that needs money is hidden, and the explorer cannot show them (`backend/app/modules/crm/reporting.py:41`, `backend/app/modules/crm/reporting.py:400`, `backend/app/core/reporting/engine.py:80`, `backend/app/core/reporting/dashboards.py:95`).
- People: the BD owner dimension, filter and the "BD owners with leads" measure need the feature "People & performance" (`crm:reports.management:view`), which is explicit-only (never inherited, never granted by a wildcard). Without it the BD owner filter lists only "Me (<your name>)" (`backend/app/core/reporting/features.py:4`, `backend/app/core/features/crm.py:83`, `backend/app/core/features/crm.py:84`, `backend/app/modules/crm/reporting.py:219`, `backend/app/modules/crm/reporting.py:221`). The explorer reports are declared with `self_only_without_management=False`, so the viewer is not forced to their own leads; the scope alone limits the rows (`backend/app/modules/crm/reporting.py:416`).
- Export: `crm:reports:export` is needed; the route refuses without it (`backend/app/core/reporting/dashboards.py:150`, `backend/app/core/reporting/dashboards.py:151`).

### Excel export of the reports

- The workbook has the company name, module label, user, "generated" time in IST and the scope label; it contains the key numbers, one sheet per chart, the records (the "Records" sheet) and the definitions (`backend/app/core/reporting/router.py:244`, `backend/app/core/reporting/router.py:247`, `backend/app/core/reporting/router.py:250`, `frontend/src/lib/tour/configs/crmReports.ts:35`).
- A report's records are capped at 50,000 rows; over that the export is refused with "This export would have <n> records (limit 50,000). Narrow the period or add a filter, then export again." (`backend/app/core/reporting/engine.py:28`, `backend/app/core/reporting/dashboards.py:524`, `backend/app/core/reporting/router.py:303`).
- Every export writes an audit-log entry of type `report_export` with module CRM, the report or page, the period, the filters and the record count (`backend/app/core/reporting/router.py:262`, `backend/app/core/reporting/router.py:263`, `backend/app/core/reporting/router.py:365`).
- If the export failed, the page shows "The export failed - check your connection and try again. If it keeps failing, choose a shorter period." (`frontend/src/components/reports/ModuleDashboardPage.tsx:190`).
- The file name is built from the module label, the page or report label and the period (`backend/app/core/reporting/router.py:265`, `backend/app/core/reporting/router.py:368`).

Messages of the framework that a CRM user can meet: "None of the CRM reports are open to your role. Ask an admin to add them in Organization › Role & Permissions." (HTTP 403 text of the catalogue, with the module label) and "The dashboards could not be loaded - check your connection and press Reload." / "The dashboard could not be loaded - check your connection and press Reload." (`backend/app/core/reporting/router.py:193`, `frontend/src/components/reports/ModuleDashboardPage.tsx:63`, `frontend/src/components/reports/ModuleDashboardPage.tsx:113`).

## 5. Excel exports of lists

Two routes under `/crm/exports` produce an `.xlsx` file of the Organizations list and of the Inquiries & Tenders list. They are used by the "Export" dialogs of the two lists (`frontend/src/lib/api.ts:743`, `frontend/src/app/dashboard/crm/organizations/page.tsx:289`, `frontend/src/app/dashboard/crm/inquiries/page.tsx:389`). Both exist under `/crm/exports/...` so the paths never collide with `/crm/organizations/{id}` (`backend/app/modules/crm/routes/exports.py:6`).

| Method and path | Permission | Output | Source |
|---|---|---|---|
| `GET /crm/exports/organizations` | CRM app and `crm:organizations:export` | `organizations.xlsx`, one sheet "Customer Organizations" | `backend/app/modules/crm/routes/exports.py:71`, `backend/app/modules/crm/routes/exports.py:78`, `backend/app/modules/crm/routes/exports.py:79`, `backend/app/modules/crm/routes/exports.py:114` |
| `GET /crm/exports/inquiries-tenders` | CRM app and `crm:inquiries_tenders:export` | `inquiries_tenders.xlsx`, sheets "Inquiries" and "Tenders" | `backend/app/modules/crm/routes/exports.py:117`, `backend/app/modules/crm/routes/exports.py:126`, `backend/app/modules/crm/routes/exports.py:127`, `backend/app/modules/crm/routes/exports.py:189` |

### Modes and filters

- **Selected rows**: query `ids` (organizations) or `inquiry_ids` and `tender_ids` (inquiries and tenders), comma-separated numbers: "exactly the ticked records". A non-numeric id: "Selected <what> list has an invalid id '<x>' — clear the selection and tick the rows again." (422); an empty list: "No <what> selected — tick at least one row, or export by date range instead." (422) (`backend/app/modules/crm/routes/exports.py:1`, `backend/app/modules/erp/importing.py:28`, `backend/app/modules/erp/importing.py:38`, `backend/app/modules/erp/importing.py:41`).
- **Everything matching the list's search**, optionally narrowed by `date_from` and `date_to` on the date the record was created, both ends inclusive, days in India time. A record with no date is outside any range (`backend/app/modules/crm/routes/exports.py:94`, `backend/app/modules/erp/importing.py:53`, `backend/app/modules/erp/importing.py:62`). A reversed range gives "From date (<dd-mm-yyyy>) is after To date (<dd-mm-yyyy>) — swap them or pick a later To date." (422) (`backend/app/modules/erp/importing.py:45`, `backend/app/modules/erp/importing.py:49`).
- Organizations search matches name, org code, city, GSTIN and Tax / VAT id; inquiries search matches inquiry id, product and product category; tenders search matches tender id, name and number; both also match the customer organization name. Ordering: organizations by name; inquiries and tenders newest first (`backend/app/modules/crm/routes/exports.py:89`, `backend/app/modules/crm/routes/exports.py:143`, `backend/app/modules/crm/routes/exports.py:146`, `backend/app/modules/crm/routes/exports.py:147`, `backend/app/modules/crm/routes/exports.py:150`, `backend/app/modules/crm/routes/exports.py:151`).
- `type` (inquiries and tenders): `all`, `inquiry` or `tender`; any other value: "Type must be all, inquiry or tender." (422) (`backend/app/modules/crm/routes/exports.py:130`, `backend/app/modules/crm/routes/exports.py:131`).
- A selection where nothing survives the data scope: organizations "None of the selected customer organizations can be exported — they were deleted, or are outside your CRM data access. Refresh the list." (404); inquiries and tenders "None of the selected records can be exported — they were deleted, or are outside your CRM data access. Refresh the list." (404) (`backend/app/modules/crm/routes/exports.py:87`, `backend/app/modules/crm/routes/exports.py:149`).
- Data scope applies to both exports (`apply_scope`); organizations are shared, so every CRM user with Export gets all of them (`backend/app/modules/crm/routes/exports.py:83`, `backend/app/modules/crm/routes/exports.py:139`).
- No row cap is applied to these two exports.

### Columns

| Sheet | Columns (in order) | Source |
|---|---|---|
| Customer Organizations | Org Code, Customer Organization, Type, Parent, Railway Zone, Division / Workshop, Address, City, State, PIN, Country, Scope, GST No., PAN, GST State Code, Tax / VAT ID, Company Registration No, Phone, Email, Website, Contacts (count), Primary Contact, Primary Contact Mobile, Credit Limit, Credit Days, Created On, Created By | `backend/app/modules/crm/routes/exports.py:101`, `backend/app/modules/crm/routes/exports.py:103` |
| Inquiries | Inquiry ID, Customer Organization, Product, Specification, Status, Priority, Lead Source, BD Owner, Sales Engineer, Expected Value, Probability %, Expected Order Date, Next Follow-up, Technical Offer No., Sent to R&D On, Created On, Created By | `backend/app/modules/crm/routes/exports.py:162`, `backend/app/modules/crm/routes/exports.py:165` |
| Tenders | Tender ID, Customer Organization, Tender Name, Tender No., Authority, Portal, Type, Category, Tender Value, Currency, Status, Stage, Tender Details, Priority, BD Owner, Railway Zone, Division, Publish Date, Pre-bid Meeting, Submission Date, Closing Date & Time, Opening Date, Participate (Yes / No), Awarded To, Contract Value, Technical Offer No., Created On, Created By | `backend/app/modules/crm/routes/exports.py:172`, `backend/app/modules/crm/routes/exports.py:175` |

- Without `crm:inquiries_tenders.prices:view` the Expected Value, Tender Value and Contract Value columns are exported empty (`backend/app/modules/crm/routes/exports.py:157`, `backend/app/modules/crm/routes/exports.py:160`, `backend/app/modules/crm/access.py:241`). The organization export has no such switch and always includes Credit Limit and Credit Days (`backend/app/modules/crm/routes/exports.py:113`).
- Each workbook sheet has a bold header filled `FDF1E6`, column widths from 12 to 40 characters, date cells formatted `DD-MM-YYYY`, a frozen header row and an auto filter. Sheet names are cut to 31 characters. A cell whose text starts with `=`, `+`, `-`, `@`, a tab or a carriage return is written with a leading apostrophe so a spreadsheet shows it as text (`backend/app/modules/crm/routes/exports.py:32`, `backend/app/modules/crm/routes/exports.py:40`, `backend/app/modules/crm/routes/exports.py:42`, `backend/app/modules/crm/routes/exports.py:48`, `backend/app/modules/crm/routes/exports.py:53`, `backend/app/core/reporting/xlsx.py:72`, `backend/app/core/reporting/xlsx.py:78`).
- The workbook for inquiries and tenders contains an "Inquiries" sheet when inquiries were exported, or when no selection was given and the type includes them; likewise "Tenders" (`backend/app/modules/crm/routes/exports.py:184`, `backend/app/modules/crm/routes/exports.py:187`).
- These two exports write no audit-log entry; only the framework report export does (`backend/app/modules/crm/routes/exports.py:71`, `backend/app/core/reporting/router.py:262`).

## 6. Opportunity endpoints (API only)

Three endpoints under `/crm/opportunity` hold pipeline and win-loss analysis. The module docstring describes them as pipeline and win/loss analysis "limited to the user's CRM data scope" (`backend/app/modules/crm/routes/opportunity.py:1`, `backend/app/modules/crm/routes/opportunity.py:24`).

| Method and path | Permission | Returns | Source |
|---|---|---|---|
| `GET /crm/opportunity/meta` | View on Customer Organizations or on Inquiries & Tenders | Lost-reason codes and labels, and the CRM users for owner pickers | `backend/app/modules/crm/routes/opportunity.py:32`, `backend/app/modules/crm/routes/opportunity.py:33` |
| `GET /crm/opportunity/win-loss?date_from&date_to` | `crm:dashboard:view` | Closed inquiries in the period (by close time): won, lost, win rate, won and lost value, lost by reason and by competitor, per owner, and the 50 newest lost inquiries. Default period is the Indian financial year start (1 April) to today; a reversed range: "'To' (<dd-mm-yyyy>) is before 'From' (<dd-mm-yyyy>) — swap the dates." (422) | `backend/app/modules/crm/routes/opportunity.py:50`, `backend/app/modules/crm/routes/opportunity.py:41`, `backend/app/modules/crm/routes/opportunity.py:46` |
| `GET /crm/opportunity/forecast` | `crm:dashboard:view` | Open pipeline: count, value, value weighted by the inquiry's probability %, by expected order month, by owner, and the open inquiries without an expected date | `backend/app/modules/crm/routes/opportunity.py:96`, `backend/app/modules/crm/routes/opportunity.py:105`, `backend/app/modules/crm/routes/opportunity.py:121` |

Only `meta` is used by a screen: the lost-reason dialog (`frontend/src/components/crm/LostReasonDialog.tsx:36`). The client methods `winLoss` and `forecast` exist in `sdApi.ts` but no page calls them (`frontend/src/lib/sdApi.ts:42`, `frontend/src/lib/sdApi.ts:45`). The lost-reason list and the win and lost rules are in [pipeline-stages-and-workflow.md](pipeline-stages-and-workflow.md).

## 7. Guided tours that cover these screens

The CRM guided tours are listed in [crm-settings-and-access.md](crm-settings-and-access.md). For this document: the dashboard tour (`crmDashboard`) has steps for the navigation tabs Dashboard, Customer Organizations, Inquiries & Tenders, Products, Reports, Settings and Notifications, and for each of the count cards and the lists; the reports tour (`crmReports`) covers period and comparison, filters, key numbers, charts, "What is showing" and "Export to Excel"; the follow-ups tour (`crmFollowUps`) covers the three buckets, the table and the Back button (`frontend/src/lib/tour/configs/crmDashboard.ts:8`, `frontend/src/lib/tour/configs/crmDashboard.ts:48`, `frontend/src/lib/tour/configs/crmReports.ts:8`, `frontend/src/lib/tour/configs/crmFollowUps.ts:5`).

## 8. Not built and code observations

State of the features, exactly:

| Item | State | Source |
|---|---|---|
| CRM Dashboard with count cards and lists | Built | `frontend/src/app/dashboard/crm/page.tsx:86` |
| Pipeline value, weighted forecast and win-loss charts on a screen | Not built: the API exists, no screen calls it | `backend/app/modules/crm/routes/opportunity.py:50`, `frontend/src/lib/sdApi.ts:42` |
| Open pipeline, Won & Lost, Quotations, Sales team and Detailed data report pages | Removed by owner decision on 2026-10-27 | `backend/app/modules/crm/reporting.py:434` |
| Quotation list and quotation figures on a screen | Dataset and report exist, no chart uses them | `backend/app/modules/crm/reporting.py:401`, `backend/app/modules/crm/reporting.py:436` |
| BD-owner, money and per-person charts | Dataset supports them; none is on the Leads page | `backend/app/modules/crm/reporting.py:441`, `backend/app/modules/crm/reporting.py:458` |
| Targets, quotas, commission, sales funnel conversion by stage | Not built: no code in the CRM module | `backend/app/modules/crm/reporting.py:436` |
| Scheduled or e-mailed reports | Not built for CRM | `backend/app/main.py:953` |
| Export of follow-ups, documents, products or quotations as Excel | Not built (only the two lists and the reports) | `backend/app/modules/crm/routes/exports.py:71`, `backend/app/modules/crm/routes/exports.py:117` |

Code observations:

1. The dashboard checks only `crm:dashboard:view`. Its follow-up counts and the "Recent Follow Ups" list include inquiry and tender follow-ups even when the role lacks `crm:inquiries_tenders.followups:view`, whereas the follow-ups list and the home card leave them out; its "recent" lists likewise return inquiries and tenders without checking View on that tab (`backend/app/modules/crm/routes/dashboard.py:29`, `backend/app/modules/crm/routes/dashboard.py:35`, `backend/app/modules/crm/routes/activities.py:138`, `backend/app/modules/main/routes/home.py:52`).
2. The dashboard response carries full `InquiryResponse` and `TenderResponse` objects, which include `expected_value`, `tender_value` and `contract_value`; the route does not blank them for roles without Prices & margins (`backend/app/modules/crm/schemas/dashboard.py:17`, `backend/app/modules/crm/schemas/inquiry.py:51`, `backend/app/modules/crm/schemas/tender.py:16`, `backend/app/modules/crm/access.py:254`). The Prices feature hint says the dashboard's pipeline values are not covered by it (`backend/app/core/features/crm.py:75`).
3. `GET /crm/opportunity/win-loss` and `/forecast` return value sums (`expected_value`) to anyone with `crm:dashboard:view`, with no Prices & margins check (`backend/app/modules/crm/routes/opportunity.py:61`, `backend/app/modules/crm/routes/opportunity.py:98`).
4. The dashboard guided tour says the Recent Follow Ups block shows follow-ups "whoever they belong to", the cards "Total ... on record", and Open follow-ups "not yet marked done"; the code limits all of them to the user's data scope and uses the statuses `Open`, `Closed`, `Hold` (`frontend/src/lib/tour/configs/crmDashboard.ts:50`, `frontend/src/lib/tour/configs/crmDashboard.ts:68`, `frontend/src/lib/tour/configs/crmDashboard.ts:108`, `backend/app/modules/crm/routes/dashboard.py:25`).
5. The dashboard tour has no step for the Knowledge Hub tab: its navigation steps cover the targets `crm-nav-grid`, `-building`, `-file`, `-box`, `-chart`, `-settings` and `-bell`, and the Knowledge Hub tab uses `crm-nav-folder` (`frontend/src/lib/tour/configs/crmDashboard.ts:8`, `frontend/src/components/crm/CrmNav.tsx:23`, `frontend/src/components/crm/CrmNav.tsx:94`).
6. The "Inquiries" card counts closed inquiries as well, while the Inquiries & Tenders list's own "Inquiries" chip counts only qualified or later open inquiries; the card opens the list with `type=inquiry`, which is not the chip's filter (`backend/app/modules/crm/routes/dashboard.py:32`, `frontend/src/app/dashboard/crm/inquiries/page.tsx:80`, `frontend/src/app/dashboard/crm/page.tsx:88`).
7. The registered quotation dataset and `quotation_explorer` report cannot be reached from the screen (section 4).
8. "Today" for the dashboard and follow-up counts is `date.today()` of the server; the reports use India time (`backend/app/modules/crm/routes/dashboard.py:24`, `backend/app/modules/crm/reporting.py:50`, `backend/app/core/reporting/engine.py:631`).

## Open questions

- Which time zone does the production server run in? The dashboard counts use the server date, the daily job and the reports use India time (`backend/app/main.py:925`, `backend/app/modules/crm/routes/dashboard.py:24`).
- Should the opportunity win-loss and forecast views get a screen, and should they follow the Prices & margins switch? No screen consumes them today.
- Which roles hold `crm:reports.management:view` in production? The code defines only that it is explicit-only.
