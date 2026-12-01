# Frontend dead code report (frontend/src) — 2026-11-27

Read-only scan; no repo file changed. Tools: `npx knip@5 --reporter json` (output: knip.json, no files modified - git status identical before/after) + custom grep/import-graph scripts in this folder (orphan_pages2.py, graph.py, fe_api_methods_fast.py, tour_targets.py, tour_patterns.py, broken_links.py).
Link sources scanned for pages: every `'/dashboard...'` string/template in frontend/src AND backend/app (notification/email/approval URLs), plus `recordPath/safePath/safeHref/recPath/rndPath(base, …)` → `base/[id]`.
NOTE: `lib/api.ts` and `types/index.ts` have uncommitted edits from another session; results reflect the current working tree.

## 1. Orphan pages

### 1a. Real pages with no inbound link (HIGH)
| Path | Evidence | Confidence | Notes |
|---|---|---|---|
| `app/dashboard/p2p/purchase-orders/new/page.tsx` (573 lines) | `grep "purchase-orders/new"` across frontend/src, backend/app, mobile = 0 hits (only the file's own back-links). Not in any visibilityPreviews dynamic import. The `/purchase-orders/[id]` page redirects to the PR page, not here. | high | Header comment itself says "POs are not created here (owner, 2026-10-30)". Uses `?rfq=`/`?po=` query - nothing builds such a link. Removing it also orphans `components/p2p/POAmendmentPanel.tsx` (its only importer) and these API methods used only there: `rfqApi.updatePoDraft`, `rfqApi.submitPoDraft`, `rfqApi.uploadTallyPo`, `mmQuotationsApi.updateDraftDetails`, `prePoProcurementApi.byPo`, `managedDocumentsApi.create/get/downloadDocx`; via POAmendmentPanel: `poAmendmentsApi.list/create/context/versions`. Also the only user of `OrderProjectChip` (Order Project removed). Keep `purchase-orders/amendments/[id]` - NotificationBell `p2p_po_amendment` still links to it. |
| `app/dashboard/crm/technical-offer/[id]/page.tsx` (76 lines) | `grep "technical-offer/"` in frontend + backend = 0 link hits. Backend `_send_requirement_to_rnd` (crm/routes/inquiries.py:500,543; tenders.py:440,484) now emails `/dashboard/rnd/requirements/...`. | high (medium if old emails must still open) | "Technical Offer Request viewer" for emailed TOR PDFs; TOR document removed 2026-10-30. Tour entry `lib/tour/modules/crm.ts:16` + `configs/crmTechnicalOfferViewer.ts` go with it. |

### 1b. Redirect-only shim pages with no inbound link (LOW - keep unless owner wants old bookmarks/emails to 404)
All ≤15 lines, only `router.replace`/`redirect`; grep of the path in frontend+backend+mobile = 0 inbound links.
| Path | Redirects to |
|---|---|
| `app/dashboard/crm/bulk-import/page.tsx` | /dashboard/crm/organizations |
| `app/dashboard/crm/payment-terms/page.tsx` | /dashboard/crm/settings?section=payment-terms |
| `app/dashboard/crm/tenders/new/page.tsx` | /dashboard/crm/inquiries/new?type=tender |
| `app/dashboard/erp/projects/page.tsx`, `[id]/page.tsx`, `[id]/edit/page.tsx`, `new/page.tsx` | /dashboard/projects/service-projects/... (backend "erp/projects" hits are API prefixes only) |
| `app/dashboard/projects/service-projects/new/page.tsx` | /dashboard/projects/new (only reached from erp/projects/new shim - chain) |
| `app/dashboard/finance/ar-ap/page.tsx` | /dashboard/finance/purchase |
| `app/dashboard/organization/approvals/page.tsx` | /dashboard/approvals |
| `app/dashboard/p2p/po-tracking/page.tsx` | /dashboard/p2p/purchase-orders?view=tracking |
| `app/dashboard/p2p/project-work/page.tsx` | /dashboard/ongoing-projects |
| `app/dashboard/quality/in-process-inspection/new/page.tsx` | /dashboard/quality/lots/new |
| `app/dashboard/quality/rejections/page.tsx` | /dashboard/quality/ncr |
Not orphans (verified): `sales/[[...slug]]` (retired-Sales landing for old links, by design), `electrical/approval/[entityType]/[id]` (NotificationBell:55-56 + backend electrical/access.py:63), `maintenance/scan/[code]` (QR URL from backend maintenance/routes/asset_tags.py:37), `rnd/tasks/{project,requirement}/[id]` (dynamic `recordPath(\`/dashboard/rnd/tasks/${kind}\`)`), `p2p/rfq/[id]/comparison` (rfq/[id]/page.tsx:234), `p2p/po-approval` (p2p/[id]/page.tsx:477 back link), `hydraulic/systems/new`, `crm/organizations/[id]/edit`.

## 2. Unused components (never imported; verified by import-path grep + word grep = 0 outside own file)
| Path | Lines | Confidence | Notes |
|---|---|---|---|
| `components/FeedbackBell.tsx` | 163 | high | name appears only in its own file |
| `components/Navbar.tsx` | 100 | high | last touched 2026-09-02; Sidebar/top bar replaced it |
| `components/Tooltip.tsx` | 24 | high | other "Tooltip" hits are chart.js `Tooltip` |
| `components/crm/DiscussionDocumentPicker.tsx` | 112 | high | requirement Discussion removed (R&D rework 10-30) |
| `components/p2p/POOpenItems.tsx` | 264 | high | "Open Items tab removed" in commit c3d68eee (10-27) |
| `components/p2p/PRApprovalQueue.tsx` | 42 | high | |
| `components/projects/work/DeptTasks.tsx` | 520 | high | only importer of MilestoneDetail |
| `components/projects/work/MilestoneDetail.tsx` | 404 | high (dead via DeptTasks) | |
| `components/projects/work/MyTasks.tsx` | 70 | high | |
| `components/projects/work/ProjectDiscussions.tsx` | 150 | high | |
| `components/reports/ModuleReportsPage.tsx` | 383 | high | replaced by ModuleDashboardPage. Its exclusive children become dead too: `reports/ExportReportSheet.tsx`, `GroupBySelect.tsx`, `KpiChips.tsx`, `MeasuresChooser.tsx`, `ReportCharts.tsx`, `SavedViews.tsx`, `SummaryTable.tsx`, `lib/reports/savedViews.ts` (each imported only by ModuleReportsPage / SavedViews) |
| `components/p2p/POAmendmentPanel.tsx` | - | high, conditional | dead only once `p2p/purchase-orders/new` is removed |

### R&D - DO NOT TOUCH (listed only)
| Path | Evidence |
|---|---|
| `components/rnd/ToolCalculatorPage.tsx` (217 lines) | zero importers - R&D calculator, untouchable |
| `components/rnd/StatCard.tsx` | zero importers (braking page has its own local StatCard) - calculator-adjacent, do not touch |
| `components/rnd/AnchoredPopover.tsx` | zero importers of `rnd/AnchoredPopover` (everyone uses shared/AnchoredPopover) - calculator-adjacent, owner decides |
| `lib/api.ts:3837 rndApi.toolPath` | name appears only at definition - R&D tools, do not touch |
toolStyles / CalcResults are used by the calculator pages (not dead).

## 3. Unused exports in lib/

### 3a. Whole API objects never referenced (high; name appears once = definition)
- `lib/api.ts:1978 itemsApi` (incl. `bulkCreate`)
- `lib/mmLogisticsApi.ts:125 inTransitApi`
- `lib/sdApi.ts:9 crmAddressApi`, `lib/sdApi.ts:50 salesProformaApi` (Sales retired)

### 3b. API methods never called (high: method name occurs exactly once in all of frontend/src = its definition; no `xxxApi[...]` dynamic access, no spread/Object.keys over api objects found). 133 methods, file:line
- **accountsApi** (api.ts): rebuildBalances:2707, getGLAccountBalance:2728, matchPreview:2853, getVendorInvoice:2868, getARTransaction:2902, getNote:2949, getPayment:2975, payInvoice:2983, collectARTransaction:3003, receivablesMeta:3019, creditPosition:3020, getLiquidityForecast:3092
- **crmApi**: searchOrganizationName:450, listAllOrgContacts:485, listRndAssignees:557, addInquiryStage:574, addTenderStage:632, listTeamMembers:650, listDiscussion:746, postDiscussion:750, deleteDiscussion:760, discussionPeople:761, listPastQuotations:779, listInquiryTechnicalOffers:780, technicalOfferPdf:781, deleteQuotation:784, listProducts:791, createProduct:796, updateProduct:797, deleteProduct:798, listProductCategories:800, createProductCategory:801, updateProductCategory:802, deleteProductCategory:803 (old CRM products + Discussion - moved to Products module / removed)
- **designApi**: getMilestoneEvidence:4808
- **erpApi**: getInstalledBase:849, getProjectFilterOptions:854, previewProjectAttachment:954, updateProjectAttachmentPermissions:994, addMaterial:1058, updateMaterial:1063, listSrStoreIssues:1086, srWarrantyCheck:1089, getPrFormMeta:1158
- **hrApi**: getDirectory:4018, getLeaveRequest:4226, uploadLeaveAttachment:4235, getVisitor:4297, getTravel:4307; **hrRosterApi**.updatePattern:4408; **hrTimeApi**.myOvertime:4385
- **hydraulicApi**: listPlans:4980, getPlan:4981, createPlan:4982, updatePlan:4983, deletePlan:4984, getServiceRecord:4987, createServiceRecord:4988, updateServiceRecord:4989, deleteServiceRecord:4990, startServiceRecord:4991, completeServiceRecord:4992, cancelServiceRecord:4993, getSpare:4996, createSpare:4997, updateSpare:4998, lookupSpares:5013, lookupPlans:5015, lookupStoreLocations:5017 (hydraulic maintenance dropped - decision 10-07)
- **maintenanceApi**.assetQrPath:4470; **managedDocumentsApi**.uploadDocx:414
- **organizationApi**: createBranchUserAssignment:3375, updateBranchUserAssignment:3379, deleteBranchUserAssignment:3383, deleteDepartment:3426
- **p2pApi**: assignBuyer:1324, approvalFlow:1410; **pmWorkApi**.departmentMilestones:1729
- **productsApi**: listApplications:5069, createApplication:5070, updateApplication:5071
- **projectsApi**: createMilestone:1672, updateMilestone:1673, deleteMilestone:1674, cancelMilestone:1677, moveMilestone:1678
- **qualityApi**: getInspectionPlanMeta:1480, getMastersMeta:1501, listCodeLetters:1512, updateNcr:1527, deleteNcr:1528, traceBatch:1553, deleteComplaintPhoto:1562
- **rfqApi**: updateAttachment:1821, listVendorQuotations:1847, listReopenRequests:1922
- **rndApi**: linkedProjects:3564, linkableProjects:3565, linkProject:3566, unlinkProject:3567, listWorkDocuments:3569, requirementMyAccess:3579, updateTechnicalOffer:3671, changeProjectStage:3876, getFeasibility:3884, saveFeasibility:3888 (toolPath:3837 - see R&D do-not-touch)
- **storeApi**: listStockTransactions:2384, listStockVendorOptions:2404, getPlantAccess:2497, setPlantAccess:2501, createStockReservation:2581
- **usersApi**: updateRole:302, listUserAssignments:339
- `lib/eamApi.ts`: maintenanceCountersApi.updatePoint:61, serviceVisitsApi.reportPdf:86
- `lib/financeAssetsFxApi.ts`: assetAccountingApi.createBlock:151, updateBlock:152
- `lib/financeCoApi.ts`: financeCoApi.deleteSheetRow:111
- `lib/financePaymentsApi.ts`: deductionReasons:9, setPaymentBlock:29, getProposal:39, approveProposal:55
- `lib/financeTreasuryApi.ts`: updateGuarantee:265
- `lib/mmPurchasingApi.ts`: infoRecordsApi.sourceList:389, mmQuotationsApi.splitProposal:356
- `lib/productionEngineeringApi.ts`: ecnAffectedOrders:47, listJobWorkChallans:51
- `lib/sdApi.ts`: crmOpportunityApi.winLoss:42
- `lib/sdServiceApi.ts`: pricingApi.orderFreight:129, finishedProducts:130
- `lib/storePrintApi.ts`: issueSlip:57
Medium (name used elsewhere but never as `obj.method`): `erpApi.getProjectLetterDefaults` (api.ts:964), `maintenanceApi.getAssetQrObjectUrl` (api.ts:4472) - 2 word hits, check before removing.
Note: a method unused in the frontend may still be needed by the mobile app via the backend route - removing the frontend wrapper is safe, removing the backend route is a separate check.

### 3c. Helper exports never referenced anywhere (high; word count = 1)
- `lib/crmShortcuts.ts:52 getPinnedInquiryTenderKeys`, `:60 setPinnedInquiryTenderKeys`
- `lib/priority.ts:11 DEFAULT_PRIORITY`
- `lib/salesLibraryApi.ts:240 pathParts`
- `lib/lockVersion.ts:35 forgetLockVersion`
- `lib/p2pRoles.ts:57 PO_PICKED_ROLE_SETS`
- `lib/reports/styles.ts:4 REPORT_INK`, `:28 popoverCard`; `lib/reports/palette.ts:3 STATUS_COLOR`
Export-only-used-internally (drop `export`, low value): theme BG/PURPLE, permissions canDelete, p2pRoles PR_/PO_APPROVAL_ROLE_SETS, P2P_ROLE_FLAGS, P2P_ROLE_LABELS, reports/dashboard normSpec/normPage/normResult/filterParams, reports/params PAGE_SIZE/MAX_MEASURES/rollPreset/filterCount, reports/format NONE_TOKEN, reports/dates addDays, hooks/useAttachmentBlobUrl isSafeToOpenInTab.

### 3d. Component-file exports never referenced anywhere (high; word count = 1)
- `components/sales/labels.ts`: SO_STATUS_LABELS:5, SO_STATUS_HEX:12, ROW_STATUS_LABELS:17, ROW_STATUS_HEX:21, ORDER_CATEGORY_LABELS:27, HIRE_RATE_BASIS_LABELS:29, ORDER_TYPE_LABELS:37, isVehicleOrderType:42, PRICE_BASIS_LABELS:70, LD_PERIOD_LABELS:73, LD_BASIS_LABELS:74, WARRANTY_RULE_LABELS:75, LINE_TYPE_LABELS:78, LEVEL_LABELS:85, DEVIATION_LABELS:86, EXTENSION_REASON_LABELS:91 (Sales retired; file itself still imported for other labels)
- `components/crm/constants.ts`: RELATED_MODULES:35, PRODUCT_CATEGORIES:109, CUSTOMER_RESPONSES:210
- `components/hydraulic/labels.ts`: MAINTENANCE_TYPE_LABELS:46, SPARE_CATEGORY_LABELS:58, CRITICALITY_HEX:64
- `components/p2p/POTrackingShared.tsx`: PO_CREATE_BTN:15, FiltersSheet:44
- `components/production/rrvMeta.ts`: RRV_BUILD_STATUS_LABELS:27, RRV_BUILD_STATUS_HEX:30
- `components/projects/work/pmUi.tsx:169 FilePicker`; `components/crm/ui.tsx:445 SpecInfoRow`; `components/erp/serviceTypes.ts:14 serviceTypeLabel`; `components/finance/RecordLink.tsx:45 grnHref`; `components/hr/admin/adminUi.tsx:102 formInputStyle`; `components/quality/useQualityScreen.ts:28 visChoices`; `components/rnd/projectLink.ts:19 projectLinkHref`; `components/organization/RoleMemberAccess.tsx:31 useCanSeeApprovesIn`; `components/crm/LostReasonDialog.tsx:13 LOST_STAGE`; `components/projects/ProjectForm.tsx:25 emptyProjectForm`; `types/rndIntake.ts:168 RndTaskBucket`
Also flagged by knip: `components/sales/ProjectUnitPicker.tsx` exports `ProjectUnitChip` and `OrderProjectChip` as duplicates of the same component (OrderProjectChip only used by the orphan PO page).

## 4. Unused types in types/index.ts (high; name occurs exactly once in all of frontend/src = its declaration)
AuthResponse:197, ApiResponse:203, ApiError:209, InquiryLineItemInput:609, CrmTeamMember:774, RndRequirementAccessRow:987, RndTorOption:1028, DeptRequirementRow:1097, DeptRequirementDetail:1104, RndMilestone:1215, RndMilestoneInput:1251, VendorQuotationInput:1837, P2PPurchaseOrderItemInput:2138, JournalEntryLineInput:2625, LiquidityForecast:3338, GLAccountBalance:3504, StoreBin:4292, P2PGoodsReceiptItemInput:4375, QualityStandardInput:4498, QualityInspectionInput:4850, PmOngoingProject:5706, RndFeasibilityStudy:5922, ProductionBomItemInput:7508, ProductionBomOperationInput:7538, HydBomItemInput:9397, HydTestReadingInput:9499, HydMaintenancePlan:9538, HydSparePart:9631, SalesDeliveryEvent:10130, SalesOrder:10223, SalesAmendment:10344, SalesExtension:10374, SalesAttachment:10397, SalesCrmDocument:10411, SalesTimelineEntry:10424, SalesDashboard:10437, LifecycleStageOption:10966.
Medium: knip lists 50 more exported types that are used only inside index.ts by other types (Sales* order/billing cluster, Report* catalogue cluster used only by dead ModuleReportsPage, Rnd share/offer types, Discussion* types). They die together once the top-level types above are removed. Line numbers are from the working tree (file has another session's uncommitted edits).

## 5. Tour configs / nav
- Every file in `lib/tour/configs/` is imported (registry, module ENTRIES or shared step files). No nav/Sidebar/link points to a missing route (broken_links.py: all hits were recordPath bases to `[id]` routes - fine).
- Tour entries whose route is only a redirect shim (tour can never show) - high:
  - `lib/tour/registry.ts:130` `/dashboard/p2p/approval` → `configs/p2pApprovalList.ts` (page redirects to /dashboard/p2p?view=approvals)
  - `lib/tour/registry.ts:134` `/dashboard/p2p/po-approval` → `configs/p2pPoApprovalList.ts`
  - `lib/tour/modules/erp.ts:20` `/dashboard/projects/service-projects/new` → `configs/erpProjectForm.ts` (redirects to /dashboard/projects/new)
  - `lib/tour/modules/erp.ts:32` `/dashboard/projects/service-projects` → `configs/erpProjectsList.ts` (redirect; all 6 targets erp-proj-heading/add-btn/stats/search/filter-btn/table exist nowhere)
  - `lib/tour/modules/p2p.ts:8` `/dashboard/p2p/po-tracking` → `configs/p2pPoTracking.ts` (p2p.ts has uncommitted edits by another session)
- Config never loaded: `configs/projectsMilestoneForm.ts` - loaded only when `[data-tour="pm-ms-form-save"]` exists (modules/projects.ts:12); none of its 9 targets (pm-ms-form-*) exist in any component. high.
- Tour steps whose `data-tour` target exists nowhere (medium - stale steps, the tour skips them):
  - `crmTorDialog.ts`: tor-reason, tor-note (dialog TechnicalOfferPickerDialog has tor-due-date/tor-send-btn but no reason/note)
  - `crmInquiryDetailPage.ts`: change-req-reason, change-req-note
  - `crmQuotationForm.ts`: quot-delivery-time
  - `crmReports.ts` / `erpReports.ts`: rep-slicers, rep-selection (+ rep-tabs in erpReports) - ModuleDashboardPage stamps `${prefix}-tabs/charts/kpis/...` but no slicers/selection
  - `hydraulicComponentDetail.ts`: hyd-compd-spares, hyd-compd-add-spare; `hydraulicSystemDetail.ts`: hyd-sysd-circuits-new, hyd-sysd-boms-new, hyd-sysd-tests-new
  - `storeIssueForm.ts`: issue-project
  (False positives removed: maintenance/p2p settings targets and RichTextEditor toolbar targets are built from `tourPrefix`/`tourId`.)

## Other
- knip: `package.json` dependencies `@tanstack/react-query` and `js-cookie` not imported anywhere in src (verify before removing); `postcss` used by postcss.config.mjs but not listed.
- `e2e/auth.setup.ts` flagged unused by knip - it's a Playwright setup project, NOT dead.
