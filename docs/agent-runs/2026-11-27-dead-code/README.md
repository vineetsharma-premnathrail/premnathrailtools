# Dead code list and how to verify it (2026-11-27)

> **Nothing has been deleted.** This is only a list. Deletion happens after the owner's "yes".
> Detailed evidence (file:line, what was searched): [frontend_dead_code.md](frontend_dead_code.md), [backend_dead_code.md](backend_dead_code.md)

## Short summary

| # | What | Count | Confidence | Safe to remove? |
|---|---|---|---|---|
| 1 | Pages that cannot be opened from anywhere | 2 | High | Yes, after checking |
| 2 | Redirect pages (only old bookmarks land on them) | 15 | Low | Better to keep |
| 3 | Frontend components imported nowhere | ~20 | High | Yes |
| 4 | `api.ts` methods never called | 133 (+4 whole API objects) | High | Yes, but check the backend route separately |
| 5 | Unused TypeScript types | 37 (+~50 used only by dead types) | High | Yes |
| 6 | Guided tours that can never show | 6 | High | Yes |
| 7 | npm packages imported nowhere | 2 (`@tanstack/react-query`, `js-cookie`) | High | Yes |
| 8 | Backend API routes called by nothing | ~20 | High | Yes, after checking |
| 9 | Backend routes called only by tests | ~10 | Medium | Check first |
| 10 | Backend routes reached only through an api.ts method nobody calls | 49 | Medium | Check together with #4 |
| 11 | Python files that nothing imports | 5 | High | Yes |
| 12 | Python functions/classes never used | ~75 | High/Medium | Mostly yes |
| 13 | Settings nobody reads | 1–2 | Medium | Check |
| ❌ | R&D calculator code (some is unused) | – | – | **Never touch** (project rule) |

---

## 1. Most important: the PO-in-portal code

| Item | Status | Reason |
|---|---|---|
| Page `p2p/purchase-orders/new` (573 lines) | **Dead** | No link anywhere: frontend, backend email or mobile |
| Its 4 draft routes (update draft, details, document, submit) | **Dead** | Only that page called them |
| Component `POAmendmentPanel` + ~15 api.ts methods | **Dead** | Only that page used them |
| **Word PO** (`p2p/reports/purchase_order.py`) | **Live** ❗ | Shown on PO Tracking › Documents tab and in the mobile app's "Download Word document" |
| "Company terms & conditions" setting | **Live, but the text is misleading** | Copied onto every uploaded PO, and from there into the Word PO. The real PO (Tally PDF) never shows it |

**Owner decision needed:** can a returned PO be sent back to draft for changes?
- **If not:** the page and the 4 draft routes can go.
- **Is the Word PO needed at all?** It isn't the real PO. Removing it means the PO Tracking tab and the mobile screen change too.

---

## 2. Frontend

**Pages (High):**
- `app/dashboard/p2p/purchase-orders/new/page.tsx`: see above.
- `app/dashboard/crm/technical-offer/[id]/page.tsx`: the old Technical Offer viewer. Emails now link to `rnd/requirements/...`.

**Redirect pages (Low, keep):**
- crm: `bulk-import`, `payment-terms`, `tenders/new`
- erp: `projects` (list, `[id]`, `[id]/edit`, `new`)
- `projects/service-projects/new`
- `finance/ar-ap`
- `organization/approvals`
- p2p: `po-tracking`, `project-work`
- quality: `in-process-inspection/new`, `rejections`

**Components imported nowhere:**
- `FeedbackBell`, `Navbar`, `Tooltip`
- `crm/DiscussionDocumentPicker`
- `p2p/POOpenItems`, `p2p/PRApprovalQueue`
- projects: `DeptTasks` (+`MilestoneDetail`), `MyTasks`, `ProjectDiscussions`
- `reports/ModuleReportsPage`, plus 7 report components and `lib/reports/savedViews.ts`

**api.ts:**
- Whole objects never used: `itemsApi`, `inTransitApi`, `crmAddressApi`, `salesProformaApi`.
- 133 methods never called. Biggest groups: crmApi 22, hydraulicApi 18, accountsApi 12, rndApi 10, erpApi 9, qualityApi 7.

**Tours that never show:** `p2pApprovalList`, `p2pPoApprovalList`, `erpProjectForm`, `erpProjectsList`, `p2pPoTracking`, `projectsMilestoneForm`.

---

## 3. Backend

**Routes called by nothing (High):**
- grc `sod/roles/{id}`
- workflows `/-/data-scope-models`
- SR `resend-client-email`
- GET `vendor-returns/{id}`, GET `collections/letters/{id}`
- CO `allocation-meta`, `overhead-runs/{id}`
- `profit-centers/report/line-items`
- store: `stock/entries`, `stock/entries/{id}`, `stock/transaction-types`, `stock-reservations/{id}`, `meta/statuses`
- HR `exit-impact`
- 6 old RFQ evaluation routes (already answer 410)

**Routes called only by tests (Medium):**
- presence
- product-costing `preview` / `workstations`
- R&D task option lists, `document-categories`
- HR safety action PATCH
- `tally-po-import/{id}/document/content`

**Check before removing:** the `/content` routes for user, company and branch documents. The screens may open the SharePoint link directly.

**Look dead but are live (keep):**
- `/auth/callback` (Microsoft login)
- `/approvals/email` and `/crm/documents/{id}/shared-content` (email links)
- `/sales/*` (answers 410)

**Python files nothing imports (High):**
- `app/core/timeline.py`
- `app/modules/crm/services/won.py`
- `app/modules/crm/reports/technical_offer_pdf.py` (a second copy lives in workflow.py)
- `app/modules/main/services/user.py`
- `app/utils/gstin.py`, plus the `GSTINAPI_KEY` / `GSTINAPI_BASE_URL` config values

**About 75 unused functions/classes** (list in backend_dead_code.md §2b), mainly:
- hydraulic maintenance, spares and service-record schemas
- old vendor-quotation schemas
- Stock Entry leftovers
- `OrgAddress*` schemas
- Sales-era guards

**Settings nobody reads:** `store.valuation_cutover_date` (medium).

---

## 4. How to verify it yourself

You need VS Code with this repo open. Search uses `Ctrl+Shift+F`, and "Find All References" is the right-click menu on a name (`Shift+F12`).

### A. A page (example: `p2p/purchase-orders/new`)
1. **In the portal:** open Procurement, PO Tracking, the PR detail and the RFQ detail. Look for any button or link that opens "New PO" / `purchase-orders/new`.
2. **In VS Code:** search `purchase-orders/new` (`Ctrl+Shift+F`).
   - Only hits inside the page's own folder (`app/dashboard/p2p/purchase-orders/new/`) mean nothing links to it.
   - Also search the `backend/` folder, so email or notification links are covered.
   - Also search the `mobile/` folder.
3. **Optional:** type the URL into the browser directly. The page will open, but nothing else leads there.

### B. A component (example: `POOpenItems`)
1. `Ctrl+Shift+F` → `POOpenItems`.
2. If the only hits are inside `components/p2p/POOpenItems.tsx`, nothing imports it.

### C. An api.ts method (example: `itemsApi`)
1. Open `frontend/src/lib/api.ts`, right-click the name and choose **Find All References**.
2. If only the definition (1 result) shows, nobody calls it.

### D. A backend route (example: `/store/stock/transaction-types`)
1. **Live check:** open that module's screens in the portal, press `F12`, open the **Network** tab and use the screens. Is that URL ever called?
2. **Code check:** search `stock/transaction-types` with `Ctrl+Shift+F` in the `frontend/src`, `mobile/lib` and `desktop` folders. No hits means no client calls it.
3. Hits in tests (`backend/app/tests`) don't count; tests aren't real users.

### E. A Python file or function (example: `app/core/timeline.py`)
1. Search the file's module name: `core.timeline` and `timeline import`.
2. For a function, use **Find All References** on its name.
3. ⚠️ Be careful. Some files load by themselves at startup (`core/events/*`, `core/features/*`, the model imports in `main.py`). They count as **live** even with no references.

### F. A setting (example: `valuation_cutover_date`)
1. Search the key name `valuation_cutover_date` in `backend/app`.
2. If it appears only in the `settings.py` definition, nobody reads it.
3. To confirm, change the value on the settings screen and see whether anything changes.

### G. A guided tour (example: `erpProjectsList`)
1. Open the page that tour belongs to. If it redirects to another page, the tour can never show.

---

## 5. Never touch
- **R&D calculator code:** braking, qmax, tractive-effort, load-distribution, spline, vehicle-performance, hydraulic, history. Some of it is unused (`ToolCalculatorPage`, `tools/spline/calculate.py` and others), but the project rule says do not touch it.
- `e2e/auth.setup.ts`: the Playwright setup step. Tools flag it as unused, but it is live.

## 6. Suggested removal order (after the owner's yes)
1. **No-risk group:** unused components, types, tours, helpers, npm packages, unused Python files and functions.
2. **api.ts methods + their backend routes:** together, after checking mobile.
3. **PO page + draft routes:** after the owner's decision.
4. **Redirect pages:** last, only if old bookmarks may break.
