# Backend dead-code audit (backend/app), 2026-11-27. Read-only, nothing in the repo was changed.

## How this was checked
- **Routes:** I loaded the live app with `backend/venv` and walked `app.routes`, opening up `_IncludedRouter` through `include_context.prefix` and `original_router.routes`. That gave **2,138** `/api/v1` routes.
  - Every string and template literal in frontend/src, mobile/lib (Dart `$x` / `${x}`) and desktop/*.js was normalised: `${..}` became `{}`, the query string was cut off and `/api/v1` was removed.
  - Each route path was then matched against those strings. A `{}` stands for one segment, except a leading `${BASE}`, which can stand for any prefix.
  - Backend app and test strings were collected separately. They count only as notes, never as a caller.
- **Second pass:** some routes are called only from a `frontend/src/lib/*Api.ts` method. For those I found the enclosing method and counted `.method` / `method(` uses across frontend/src. A route counts as uncalled when every one of those methods is used 0 times, and mobile and desktop do not call it either.
- **Vulture 2.x:** I ran it over app/ (tests and alembic excluded) at min-confidence 80 and then 60. I removed:
  - route handlers (any endpoint in the live route table);
  - functions under `@field_validator`, `@model_validator`, `@event.listens_for` or `@app.exception_handler`;
  - anything whose name appears more than once in backend Python (app, alembic and scripts; tests counted separately).
- **Orphan files:** an AST import graph with relative imports resolved, plus string module references. `core/events/*` and `core/features/*` are auto-imported by `pkgutil` in their `__init__`, so they are not dead.
- **Settings and features:** every `SettingSpec(` key, and every `permission_registry.FEATURES` entry read at runtime, was grepped for readers. Matching was done by module/tab/feature triple, picker key `mod:tab.feature`, or a wrapper.

Confidence levels: **high** = no caller anywhere and not a public, email or OAuth link. **medium** = only tests call it, or the only frontend caller is an unused api.ts method. **low** = plausible but dynamic use cannot be ruled out.

---

## 1. API routes with no client caller

### 1a. No frontend, mobile or desktop string matches at all

| Module | Route | Endpoint | Evidence | Conf. | Risk if removed |
|---|---|---|---|---|---|
| main/grc | GET /organization/grc/sod/roles/{role_id} | main/routes/grc.py:217 `sod_role` | no reference anywhere, tests included | high | none known |
| main/presence | POST /presence/heartbeat, GET /presence/{resource_type}/{resource_id} | main/routes/presence.py | frontend has no "presence" or "viewers" call; only app/tests/test_presence.py | medium (tests only) | remove the test too; registered in main.py:803 |
| main/users | GET /users/{user_id}/documents/{document_id}/content | main/routes/users.py:699 | frontend lists, uploads and deletes user documents (api.ts:352-366) but never fetches /content | medium | the UI may open the SharePoint web_url instead; confirm before removing |
| organization | GET /organization/company/documents/{id}/content, GET /organization/branches/{bid}/documents/{id}/content | organization/routes/company.py, branch.py | same pattern: list, upload and delete are used, content is not | medium | same as above |
| organization | GET /organization/workflows/-/data-scope-models | organization/routes/workflows.py:309 | docstring says "for the admin's reference"; no caller | high | none |
| erp | POST /erp/service-requests/{sr_id}/resend-client-email | erp/routes/service_requests.py:2175 | no caller in any client or test | high | a possible manual "re-send" button that was never built |
| p2p/rfq | PATCH /p2p/rfqs/{id}/vendor-quotations/{vq}, POST start-technical-evaluation, POST vendor-quotations/{vq}/technical-evaluation, POST start-commercial-evaluation, POST vendor-quotations/{vq}/commercial-evaluation, POST select-vendor-quotation | p2p/routes/rfq.py:944-971 | deliberate **410 stubs** (`_gone()`, "replaced by line quotations"), include_in_schema=False | high | old mobile builds would get a 404 instead of a clear 410; safe once old APKs are gone |
| p2p | GET /p2p/vendor-returns/{rtv_id} | p2p/routes/vendor_returns.py | the list and create are used (frontend and mobile); the single-item GET is not | high | low |
| p2p | GET /p2p/tally-po-import/{po_id}/document/content (the router's **only** route) | p2p/routes/tally_po_import.py:37, main.py:651 | serves the PDFs of the pre-2026-10-27 bulk Tally import; no client calls it (tests only) | medium | old source="tally" POs would lose their PDF download. The data is still in SharePoint; check whether any UI should link it |
| accounts | GET /accounts/collections/letters/{letter_id} | accounts/routes/receivables.py `get_letter` | list, cancel and letter.pdf are used; the single GET is not | high | low |
| accounts/co | GET /accounts/co/allocation-meta | co_controlling.py:197 | no caller | high | low |
| accounts/co | GET /accounts/co/overhead-runs/{run_id} | co_controlling.py:347 | list and reverse are used; get-one is not | high | low |
| accounts | POST /accounts/product-costing/preview, GET /accounts/product-costing/workstations | product_costing.py:173, :287 | tests only | medium | low |
| accounts | GET /accounts/profit-centers/report/line-items | profit_centers.py:226 | no caller (the cost-center version *is* used) | high | low |
| store | POST /store/stock/entries (410), GET /store/stock/entries/{entry_id} | store/routes/stock_entries.py:158 | "Record Stock Entry removed 2026-10-12"; frontend uses `entries/by-number/...` and attachments only | high (POST is a 410 stub), high (GET) | old entries stay viewable through by-number |
| store | GET /store/stock/transaction-types | store/routes/stock.py:302 | no caller (it was for the removed manual entry form) | high | low |
| store | GET /store/stock-reservations/{reservation_id}, GET /store/stock-reservations/meta/statuses | stock_reservations.py:285 | list, create, bulk and import are used; these two are not | high | low |
| rnd | GET /rnd/tasks/filter-options, /requirement-options, /project-options, /assignees | rnd/routes/tasks.py:81... | tests only. Frontend uses `/rnd/tasks/pm-project-options`, not these | medium | low |
| rnd | GET /rnd/requirement-work/document-categories | rnd/routes/requirement_work.py | tests only | medium | low |
| hr | GET /hr/lifecycle/events/{event_id}/exit-impact | hr/routes/lifecycle.py:589 | "preview before completing an exit"; no client shows it | high | a useful feature that was never wired; decide whether to wire it or drop it |
| hr | PATCH /hr/safety/incidents/{id}/actions/{action_id} | hr/routes/safety.py | tests only | medium | low |
| sales | ANY /sales/{path:path} | sales/retired_routes.py | intentional 410 catch-all (Sales retired) | n/a, keep | removing it turns 410 into 404 for old clients |
| rnd/tools | GET /rnd/tools/spline/ `spline_page` | rnd/tools/spline/api.py | no caller | **DO NOT TOUCH (R&D calculators)** | n/a |

These look uncalled but are **not dead**, so keep them:
- **GET /auth/callback** and **/auth/microsoft-login:** the OAuth redirect. The login page uses `${API}/auth/microsoft-login`.
- **GET/POST /approvals/email:** the link in approval emails.
- **GET /crm/documents/{id}/shared-content?token=:** a public link inside emails (crm/routes/inquiries.py:513, tenders.py:453, owasp.py:189).

### 1b. The only frontend caller is an api.ts method that nothing calls (and no mobile or desktop caller)

Evidence for each row is a 0-use count of `.method` / `method(` over frontend/src. Confidence is **medium**: the backend route works, but no screen reaches it. Several are half-built features rather than leftovers.

| Module | Route | Unused frontend method | Note |
|---|---|---|---|
| erp | GET /erp/projects/{id}/attachments/{aid}/preview | erpApi.previewProjectAttachment | |
| erp | PATCH /erp/projects/{id}/attachments/{aid}/permissions | erpApi.updateProjectAttachmentPermissions | |
| erp | GET /erp/service-requests/{sr}/visits/{v}/report.pdf | serviceVisitsApi.reportPdf (eamApi.ts) | |
| p2p | POST /p2p/requests/{pr}/assign-buyer | p2pApi.assignBuyer | mobile uses `.../lines/{id}/reassign-buyer` instead |
| p2p | GET /p2p/rfqs/{id}/vendor-quotations (the POST is a 410 stub) | rfqApi.listVendorQuotations | |
| p2p | GET /p2p/rfqs/{id}/split-proposal | mmQuotationsApi.splitProposal | |
| maintenance | GET /maintenance/assets/{id}/qr.svg | maintenanceApi.assetQrPath / getAssetQrObjectUrl | |
| maintenance | PATCH /maintenance/measuring-points/{id} | maintenanceCountersApi.updatePoint | |
| accounts | GET /accounts/receivables/meta | accountsApi.receivablesMeta | |
| accounts | GET /accounts/credit/customers/{id} | accountsApi.creditPosition | |
| accounts | GET /accounts/gl-accounts/{id}/balance | accountsApi.getGLAccountBalance | |
| accounts | POST /accounts/ar-transactions/{id}/collect | accountsApi.collectARTransaction | |
| accounts | GET /accounts/liquidity-forecast | accountsApi.getLiquidityForecast | |
| accounts | POST /accounts/maintenance/rebuild-balances | accountsApi.rebuildBalances | admin repair tool; may be kept on purpose |
| accounts | PATCH /accounts/vendor-invoices/{id}/payment-block | financePaymentsApi.setPaymentBlock | |
| production | GET /production/ecm/change-notices/{id}/affected-orders | productionEngineeringApi.ecnAffectedOrders | |
| hydraulic | GET/POST /hydraulic/maintenance-plans, GET/PATCH/DELETE /{id}, GET/PATCH/DELETE /hydraulic/service-records/{id}, GET /hydraulic/lookups/spare-parts, /lookups/maintenance-plans | hydraulicApi.listPlans/createPlan/getPlan/updatePlan/deletePlan/getServiceRecord/... /lookupSpares/lookupPlans | Hydraulic maintenance was retired 2026-10-07: POST/PATCH/DELETE already answer 410 (`raise_retired`). The spare-parts list and get still have weak frontend hits |
| design | GET /design/milestones/{id}/evidence | designApi.getMilestoneEvidence | |
| products | PATCH /products/applications/{id} | productsApi.updateApplication | |
| projects | POST /projects/{id}/milestones/{mid}/move | projectsApi.moveMilestone | |
| projects | GET /pm-work/department/milestones | pmWorkApi.departmentMilestones | |
| store | GET /store/stock/vendor-options | storeApi.listStockVendorOptions | |
| crm | GET /crm/organizations/contacts/all | crmApi.listAllOrgContacts | |
| crm | GET /crm/past-quotations | crmApi.listPastQuotations | |
| crm | GET/POST /crm/products, GET/POST /crm/product-categories | crmApi.listProducts/createProduct/listProductCategories/... | old CRM product master, superseded by the Products app (memory: "crm_products to be merged"). The tables still hold data |
| rnd | POST /rnd/projects/{id}/stage, GET/PUT /rnd/projects/{id}/feasibility | rndApi.changeProjectStage / getFeasibility / saveFeasibility | |
| rnd | GET /rnd/requirement-work/{src}/{id}/my-access, GET/POST /projects, DELETE /projects/{pid}, GET /linkable-projects | rndApi.requirementMyAccess / linkedProjects / linkProject / unlinkProject / linkableProjects | |
| organization | PATCH/DELETE /organization/branches/{b}/user-assignments/{a} | organizationApi.updateBranchUserAssignment / deleteBranchUserAssignment | |
| hr | PATCH /hr/roster/patterns/{id} | hrRosterApi.updatePattern | |

Removing any of these also means removing the dead api.ts method. That is frontend work.

---

## 2. Python code that is never used

### 2a. Whole files that nothing imports (AST import graph, string references included)

| File | Evidence | Conf. | Risk |
|---|---|---|---|
| app/core/timeline.py | `compact_timeline()` is never imported or called | high | none |
| app/modules/crm/services/won.py | `mark_won` was the CRM side of the Sales-order handoff; Sales is retired and nothing calls it | high | none (the only mention is a comment in crm/services/opportunity.py:12) |
| app/modules/crm/reports/technical_offer_pdf.py (`build_technical_offer_pdf`) | crm/routes/workflow.py:929 has its own `_technical_offer_pdf` | high | none |
| app/modules/main/services/user.py (`UserService`) | never imported | high | none |
| app/utils/gstin.py (`lookup_gstin`) | its route `main/routes/gstin_lookup.py` was deleted (only a stale .pyc remains); nothing imports it | high | the settings `GSTINAPI_KEY` / `GSTINAPI_BASE_URL` (core/config.py:170-171) are read only by this file and become dead too; .env may still set them |
| app/cli/backfill_sr_warranty.py | a one-time CLI (`python -m app.cli.backfill_sr_warranty`) | low | it is run by hand; keep it until it has been run on prod |
| app/cli/check_db.py | imported only by a test, but **run by docker-entrypoint.sh** | n/a, keep | |
| app/modules/rnd/tools/spline/calculate.py, tractive_effort/calculate.py, vehicle_performance/calculate.py, vehicle_performance/core.py | never imported | n/a | **DO NOT TOUCH (R&D calculators)** |

Only tests import these: app/modules/crm/reporting.py, app/modules/erp/reporting.py and app/modules/p2p/approval_mail_lines.py. They are **not dead**: `core/reporting/providers.py:21` and `organization/services/approval_mail.py:183` load providers by name with `importlib`.

Empty untracked directories (no files, not in git): app/common/exceptions, app/common/pagination, app/modules/{crm,main,rnd}/api, app/modules/{crm,rnd}/repositories, app/modules/{crm,main,rnd}/tests, and app/modules/service/** (api, models, repositories, schemas, services, tests). These are cosmetic only.

### 2b. Functions and classes defined but never referenced (vulture plus a whole-word grep over backend Python: only the definition exists)

"Tests" means the name also appears in app/tests. Those rows are medium: the code is test-only.

**Core / middleware**
- core/jobs.py:276 `register_func`: tests only. medium.
- core/reporting/dashboards.py:332 `_label_of`: high.
- core/reporting/registry.py:367 `unregister_module`: tests only. medium.
- core/sod_rules.py:91 `all_rule_permissions`: high.
- core/visibility.py:314 `section_hidden`: tests only. medium.
- middleware/error_handler.py:161 `class SecurityErrorHandler` (and its 3 static methods): never used. high.
- middleware/owasp.py:45 `get_rate_store`: tests only. medium.
- middleware/rate_store.py:19 `RateStore`: a typing Protocol, kept for documentation. low, keep.
- core/audit.py:256 `flush_context`, products/linking.py:121 `flush_context` / `instances`: SQLAlchemy event signature parameters. **Not dead.**

**accounts**
- accounts/service.py:935 `post_payment`: tests only. medium.
- accounts/services/billing.py:98 `milestones_with_invoices`, :109 `invoiced_units_for_row`: high. :333 `open_billing_problems`: tests only, medium.
- accounts/services/guarantees.py:438 `default_claim_expiry`: high.
- accounts/services/vouchers.py:843 `load_voucher`: high.

**crm**
- crm/schemas/organization.py:281 `OrgAddressCreate`, :296 `OrgAddressUpdate`, :312 `OrgAddressResponse`: high.
- crm/services/customer_master.py:70 `check_address_type`, :77 `apply_to_address`, :90 `address_text`: high.
- crm/services/stage_guard.py:14 `ensure_no_live_order`, :21 `ensure_not_with_sales`: Sales-era guards. high.
- crm/routes/workflow.py:13 unused import `ensure_can_change_quotation`: high, trivial.

**design / electrical / erp**
- design/approvals.py:443 `migrate_design_submit_cancel_grants`: tests only. medium. It looks like a one-time grant migration; check that it has already run.
- electrical/access.py:398 `can_approve_bom`: high.
- electrical/service.py:389 `require_any_tab_action`: high.
- erp/routes/projects.py:87 `_require_machine_or_sr_tab`: high.

**hr**
- hr/services/period_lock.py:81 `assert_range_open`: high.
- hr/services/roster.py:176 `next_cycle_day`: high.

**hydraulic** (left over from the retired maintenance, spares and service-record features)
- hydraulic/schemas/maintenance.py:5 `HydMaintenancePlanCreate`, :20 `HydMaintenancePlanUpdate`: high.
- hydraulic/schemas/service_record.py:29 `HydServiceRecordCreate`, :51 `HydServiceRecordUpdate`, :72 `HydServiceRecordCompletePayload`: high.
- hydraulic/schemas/spare_part.py:5 `HydSparePartCreate`, :27 `HydSparePartUpdate`: high.
- hydraulic/service.py:79 `generate_plan_number`, :83 `generate_service_number`, :87 `generate_spare_code`, :243 `mark_plan_done`, :280 `spare_unit_cost`: high.
- hydraulic/service.py:122 `circuit_approvers`: high. It has an important-looking docstring, so check whether the circuit approval flow was meant to call it.
- Risk: none in code. The models and tables stay for the GET history.

**main / organization / maintenance**
- main/routes/users.py:74 `_assignable_app_keys`: high.
- main/schemas/auth.py:4 `TokenResponse`: high.
- main/schemas/user.py:31 `UserHRUpdate`: high.
- main/services/basis_log.py:51 `reset_rate_limiter`: tests only. medium.
- organization/services/mobile_app.py:389 `reset_download_rate`: tests only. medium.
- maintenance/service.py:384 `asset_retired`: high.
- maintenance/routes/requests.py:17 unused import `MAINTENANCE_REQUEST_STATUSES`: high, trivial.

**p2p**
- p2p/approvals.py:661 `latest_po`: high.
- p2p/pre_po.py:320 `unsettled_by_po_line`: high.
- p2p/quotation_compare.py:54 `rfq_line_ids`, :150 `line_l1`: high.
- p2p/rfq_mail.py:122 `quote_due_default`: high.
- p2p/routes/rfq.py:118 `_get_vendor_quotation_or_404`: dead since the evaluation routes became 410 stubs. high.
- p2p/schemas/rfq.py:104 `VendorQuotationCreate`, :113 `VendorQuotationUpdate`, :122 `VendorQuotationEvaluatePayload`, :127 `VendorQuotationSelectPayload`: same reason. high. Keep `VendorQuotationResponse`.
- p2p/schemas/p2p_request.py:221 `P2PRequestCreatePOPayload`: the old "create PO from PR" payload. high.
- p2p/schemas/mm_purchasing.py:119 `POSplitPayload`: high.

**products / projects / quality / rnd / store**
- products/linking.py:75 `match_crm_product`: high.
- products/pricing.py:115 `freight_amount`: high.
- projects/so_projects.py:553 `project_pick_label`: high.
- quality/service.py:63 `generate_rejection_number`: high.
- quality/services/authz.py:545 `migrate_quality_plan_submit_grants`: high (looks like a one-time migration).
- quality/services/lots.py:465 `worst_failed_class`, :623 `ceil_qty`: high.
- quality/services/ncr.py:264 `uses_legacy_approval`: high.
- rnd/routes/project_tasks.py:225 `machine_pickable`: high.
- rnd/services/requirement_access.py:213 `side_label`: high.
- rnd/services/technical_offers.py:55 `record_for`: high.
- store/routes/stock_entries.py:45 `StockEntryCreate`, store/schemas/stock.py:5 `StoreStockTransactionCreate`, store/service.py:179 `generate_stock_entry_number`: all left over from the removed manual Stock Entry. high. The number-series counter row stays in the DB.
- store/services/bins.py:118 `bin_label`: high.
- store/services/iso_registers.py:74 `_copy_row_style`: high.
- store/services/plant_data.py:81 `branch_of_location`, :89 `purchasing_block_message`: high.
- store/services/store_events.py:26 `user_by_id`: high.
- store/services/plant_access.py:40 parameter `config` of `user_plant_ids` is unused: low, it is an API-compat argument.

**R&D tools (list only, DO NOT TOUCH)**
- rnd/tools/load_distribution/service.py:7 `perform_load_distro_calculation`
- vehicle_performance/core.py:78, 118, 145, 150 (`calculate_*`)
- vehicle_performance/service.py:315 `create_report_docx`, :400 `perform_vehicle_performance_calculation`
- spline/docx_builder.py:18 `_bold`
- braking/reports/pdf_builder.py:8 unused import `TypingAny`
- spline/api.py:6 unused import `validation`

The 90%-confidence "unused imports" in app/main.py (`SalesOrderCrmDocument`, `SalesProformaInvoice`, `RndTeamMember`) are **not dead**: they register the models with SQLAlchemy metadata (rule 4 in CLAUDE.md).

Names that appear more than once (73 vulture hits whose names are reused elsewhere) were left out. The grep cannot tell them apart without a deeper per-symbol check.

---

## 3. Settings and feature keys with no reader

### Settings (`SettingSpec` keys with no `get_setting(db, "<key>")` reader anywhere)
- `store/settings.py:20` **valuation_cutover_date**: no reader in backend, frontend or mobile. The help text says it is informational. Possibly unused, medium.
- `store/settings.py:25` **allow_negative_stock**: `locked=True`, documents a rule ("locked off while weighted average is on"); nothing reads it. Possibly unused, low (kept on purpose as a visible locked switch).
- `accounts dunning_level1/2/3_days` look unread, but they **are** read dynamically through `f"dunning_level{n}_days"` (accounts/services/collections.py:50). Not dead.
- Not a SettingSpec, but dead config: `GSTINAPI_KEY` / `GSTINAPI_BASE_URL` in core/config.py (see 2a).

### Features (permission_registry.FEATURES at runtime: 47 entries without a literal module/tab/feature triple)
- All 47 are reached through wrappers or generic consumers, so **none is confirmed dead**. Examples:
  - `require_feature_action("accounts","sales_invoices",...)`;
  - `_sees_pr_feature(user,"purchase_order","view")` in p2p_requests.py:1234;
  - design/features.py helpers;
  - frontend `TAB_FEATURE` maps and `feat('client_contacts')` / `vis.showSection('technical_specs')`;
  - picker keys such as `hr:safety.investigation` used through `assignee_rules`.
- Possibly unused, low: `crm › reports › management` and `erp › reports › management` (kind "sensitive"). No triple, no feature-id-plus-tab co-occurrence outside core/features. They may be consumed generically by the reporting framework's sensitive-section masking. Verify by toggling one in the Role editor.

---

## 4. The PO-in-portal chain (owner: POs come from Tally through Upload PO)

| Piece | Status | Evidence |
|---|---|---|
| `p2p/routes/rfq.py:982 build_po_draft` + `P2PPurchaseOrderCreate` | **LIVE, keep** | called by `_perform_upload` (rfq.py:1272), which serves both POST /p2p/rfqs/{id}/upload-po and the PO Desk POST /p2p/po-desk/handoffs/{id}/upload-po (po_desk.py:135). The upload sends the PO for approval itself (`_send_po_for_approval`, about rfq.py:1299) |
| `_po_terms` (rfq.py:1832) + setting `p2p.company_terms` | **LIVE** | `build_po_draft` sets `po.terms_conditions = _po_terms(...)` (rfq.py:1073), so every uploaded PO still gets company plus vendor terms copied in. That text feeds the Word PO's Declaration (`declaration_points` in reports/purchase_order.py). If the Word PO is dropped, the terms are stored but never shown on the Tally-PO flow |
| `p2p/reports/purchase_order.py` (managed Word PO, entity `p2p_purchase_order`) | **Reachable, so not dead code.** It is an owner-decision suspect | registered as a side effect in p2p/routes/purchase_orders.py:182. Shown read-only on the PO Tracking › Documents tab (frontend components/p2p/POTrackingDetail.tsx:247, `canModify={false}`) and on mobile (mobile/lib/modules/p2p/purchase_orders.dart:483/620, "Download Word document"; pr_detail.dart:861). The portal still generates its own Word PO next to the uploaded Tally PDF. Removing it is a product decision, and the mobile screens must change too |
| PATCH /p2p/rfqs/{id}/po-draft/{po_id} (rfq.py:1457), POST .../po-draft/{po_id}/submit (rfq.py:1671) | **Effectively dead**, medium | the only callers are `rfqApi.updatePoDraft` / `submitPoDraft`, used **only** by frontend/src/app/dashboard/p2p/purchase-orders/new/page.tsx. **Nothing links to that page**: no `purchase-orders/new` href or push anywhere in frontend/src, no backend email or notification URL, no mobile call. The page's header says it is for "a PO returned for changes" |
| PATCH .../po-draft/{po_id}/details, POST .../po-draft/{po_id}/document | **No reachable caller**, medium | `updatePoDraftDetails` and `uploadPoDocument` exist in api.ts and are used 0 times; mobile does not call them |
| POST .../po-draft/{po_id}/discard, GET .../po-draft/{po_id}/document/content | **LIVE** | discard: DiscardPoDraftDialog.tsx and mobile pr_actions.dart:128. Content: p2p/[id]/page.tsx:1050 and mobile pr_detail.dart:821 |
| `P2PRequestCreatePOPayload` (schemas/p2p_request.py:221) | **dead**, high | unreferenced; it was the old create-PO-from-PR payload |
| Any other create-PO route | **none exists** | there is no POST /p2p/purchase-orders in the route table. PO rows come only from upload-po (RFQ or PO Desk), the legacy Tally import (read-only route above) and quotation award paths (purpose.py:383 says "RFQ draft, quotation award, direct"). The award paths were not traced further |
| `tally_po_import.py` | **legacy read-only**, medium | its only route has no client caller (section 1a) |

**Decision for the owner:** can a PO still go back to `draft` ("returned for changes")?
- If not: the page /dashboard/p2p/purchase-orders/new and the PATCH, details, document and submit draft routes can go.
- If yes: that page needs an entry point. Today it is unreachable, so a returned PO can only be discarded and uploaded again.

---

## Files produced (scratch only)
All are under `C:\Users\itsvi\AppData\Local\Temp\claude\bd7e9f5d5fab0d1c\5c76b2a0-924d-4bcb-bfe8-623ace6c743c\scratchpad\deadcode\`:
- routes.json: full route table
- match.json: hits per route
- none.txt: routes with no client hit
- verify_fn.txt: routes reached only through an unused api method
- vulture60.txt: raw vulture output
- vcand3.txt: filtered vulture candidates
- features.txt
- this report
