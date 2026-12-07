---
doc_id: ERP-MOD-P2P-003
title: Procurement - Purpose, charge, buyers and desk access
category: Module
status: Draft
version: 1.0
owner: Vineet Sharma (Project Lead)
audience: Procurement team, requesters, administrators, developers
last_verified: 2026-12-07
review_cycle: Monthly
source_commit: 3cdd5ead plus uncommitted working-tree changes
sources: backend/app/modules/p2p/purpose.py, backend/app/modules/p2p/account_assignment.py, backend/app/modules/p2p/buyer_responsibility.py, backend/app/modules/p2p/default_access.py, backend/app/modules/p2p/access.py, backend/app/modules/p2p/routes/purpose_rules.py, backend/app/modules/p2p/routes/account_assignment.py, backend/app/modules/p2p/routes/buyer_responsibility.py, backend/app/modules/p2p/routes/pr_lines.py, backend/app/modules/p2p/routes/po_desk.py, backend/app/modules/p2p/models/p2p_request.py, backend/app/core/permission_registry.py, frontend/src/app/dashboard/p2p/settings/, frontend/src/components/p2p/PurposeRulesCard.tsx, frontend/src/components/p2p/BuyerResponsibilityCard.tsx
---

# Procurement - Purpose, charge, purchasers and desk access

This document covers four things that decide what a purchase requisition may contain and who works it: the **purpose** of the requisition and its editable rules, the **charge** (what the purchase is charged to), the **purchaser** of each line, and the **Purchase Desk** access with the default Procurement roles. The life of the requisition itself (create, edit, approval, stock check, close) is in [requisitions.md](requisitions.md).

Generated references: [Procurement API](../../03-reference/api/p2p.md), [permissions](../../03-reference/permissions.md), [approval types](../../03-reference/approval-types.md), [notification events](../../03-reference/notification-events.md).

## 1. Place in the business flow

The purpose is the first question on the requisition form. It decides what the purchase is charged to, which item types may be bought and whether lines belong to a project (`backend/app/modules/p2p/purpose.py:1`). The purchaser of a line decides who quotes and orders it, in the Store / Purchase step (`backend/app/modules/p2p/line_progress.py:1`).

## 2. Screens

| Screen | Route | Purpose | Source |
|---|---|---|---|
| Purpose field of the requisition form | `/dashboard/p2p/new` | Pick the purpose. A role may offer only some purposes. A saved requisition keeps its own purpose in the list | `frontend/src/app/dashboard/p2p/new/page.tsx:691`, `frontend/src/app/dashboard/p2p/new/page.tsx:642` |
| Procurement settings, Purpose rules card | `/dashboard/p2p/settings` | A table of the six purposes with Category, Requirement type, Item types, Charged to, Project on lines. Click a row to open its rules. A "Changed" mark shows a rule that differs from the default | `frontend/src/app/dashboard/p2p/settings/page.tsx:24`, `frontend/src/components/p2p/PurposeRulesCard.tsx:147`, `frontend/src/components/p2p/PurposeRulesCard.tsx:155` |
| Purpose rules dialog | same page | Sections Category (what is bought), Requirement type, Items and charge, What the form will show. Buttons Reset to default, Cancel, Save rules. A user who cannot edit sees "View only — you can’t change these rules." | `frontend/src/components/p2p/PurposeRulesCard.tsx:185`, `frontend/src/components/p2p/PurposeRulesCard.tsx:185`, `frontend/src/components/p2p/PurposeRulesCard.tsx:251` |
| Purchaser responsibility card | `/dashboard/p2p/settings` | Which purchaser owns which Item Master category. Hidden while purchaser by category is switched off | `frontend/src/app/dashboard/p2p/settings/page.tsx:13`, `frontend/src/app/dashboard/p2p/settings/page.tsx:24` |
| My Lines | `/dashboard/p2p/my-lines` | The purchaser's worklist, with "Move to another purchaser" for the Purchase head (see [requisitions.md](requisitions.md)) | `frontend/src/app/dashboard/p2p/my-lines/page.tsx:105` |
| Move line to another purchaser | dialog on My Lines and the tracker | New purchaser and a reason of at least 5 characters | `frontend/src/components/p2p/ReassignLineDialog.tsx:77`, `frontend/src/components/p2p/ReassignLineDialog.tsx:90`, `frontend/src/components/p2p/ReassignLineDialog.tsx:94` |

The settings page opens for Procurement › Settings › View. It is read-only unless the user may edit settings (`frontend/src/app/dashboard/p2p/settings/page.tsx:16`, `frontend/src/app/dashboard/p2p/settings/page.tsx:18`).

## 3. Purpose of a requisition

### Purposes

A requisition has one purpose, one of six fixed codes with fixed labels (`backend/app/modules/p2p/models/p2p_request.py:135`). The columns below are the code defaults (`backend/app/modules/p2p/purpose.py:52`, `backend/app/modules/p2p/purpose.py:71`, `backend/app/modules/p2p/purpose.py:122`). An administrator may change them (section 4).

| Code | Label | Categories offered | Default category | Default requirement type | Item types, most usual first | Charged To kinds | Charged To required | Lines |
|---|---|---|---|---|---|---|---|---|
| `customer_order` | Project | RAW, PNH, ELE, HWC, MKT, JOB | none | Material | material, consumable, tool_equipment, service | work_order, internal_order, sales_order, order_project | no | Project |
| `machine_project` | Service | PNH, ELE, HWC, MKT, JOB, SRV | none | Material + Service | material, consumable, service, tool_equipment | work_order, internal_order, sales_order, order_project | no | Project |
| `development` | New development | RAW, PNH, ELE, HWC, MKT, JOB, SRV | none | Material | material, consumable, tool_equipment, service | rnd_project | yes | Inhouse |
| `department` | Department OPEX | ADM, HWC, MKT, SRV, ELE | ADM | Material | consumable, service, material, tool_equipment | none (the server still accepts a cost centre on an older requisition, but no purpose offers it) | no | Inhouse |
| `capital` | Asset / capital purchase | CAP, ELE, PNH, SRV | CAP | Capital Equipment | asset, tool_equipment, service | internal_order | yes | Inhouse |
| `stock` | Store requirement | HWC, RAW, PNH, ELE, MKT | HWC | Material | material, consumable, tool_equipment | none | no | Inhouse |

Sources: charged-to kinds and "required" come from the allowed list of each purpose, where a blank entry means optional (`backend/app/modules/p2p/purpose.py:34`, `backend/app/modules/p2p/purpose.py:105`, `backend/app/modules/p2p/purpose.py:105`). Lines are "Inhouse" for `development`, `department`, `capital` and `stock` (`backend/app/modules/p2p/purpose.py:34`, `backend/app/modules/p2p/purpose.py:105`). The category codes are Market Items (MKT), Pneumatic & Hydraulic (PNH), Raw Material (RAW), Electrical (ELE), Hardware & Consumables (HWC), Job Work (JOB), Services (SRV), Office & Admin (ADM), Capital Equipment (CAP) (`backend/app/modules/p2p/models/p2p_request.py:76`). The requirement types are Material, Service, Material + Service, Capital Equipment, Others (`backend/app/modules/p2p/models/p2p_request.py:141`). The item types are `material`, `service`, `asset`, `consumable`, `tool_equipment` (`backend/app/modules/store/models/item.py:12`). The category "Others" is never offered on a new requisition (`backend/app/modules/p2p/purpose.py:175`).

The form shows a hint for each purpose except `customer_order` (`frontend/src/app/dashboard/p2p/new/page.tsx:41`). The hints read: Service "Service work on a project: spares, repair, warranty, commissioning support. Pick the project (any stage); every line is for it."; New development "New product development (R&D)."; Department OPEX "Day-to-day requirement of a department: cleaning material, stationery, small tools, office repairs, AMC, housekeeping."; Asset / capital purchase "Something the company owns and uses for years (machine, laptop, AC, welding set)."; Store requirement "Store requirement for consumables (fasteners, oil, gloves)." The labels shown on every page come from one map (`frontend/src/app/dashboard/p2p/new/page.tsx:42`, `frontend/src/app/dashboard/p2p/new/page.tsx:45`, `frontend/src/app/dashboard/p2p/new/page.tsx:47`, `frontend/src/lib/p2pPurpose.ts:2`, `backend/app/modules/p2p/models/p2p_request.py:136`). No cost centre is offered or required on a requisition or a purchase order (`backend/app/modules/p2p/purpose.py:99`, `backend/app/modules/p2p/purpose.py:230`).

### What a purpose decides

- **Project type.** `project_type` is derived from the purpose: `new` for `development`, `existing` for every other purpose. Approval conditions are written on it, and an empty project type marks a requisition from before the manager-role matrix (`backend/app/modules/p2p/purpose.py:344`).
- **Item types.** On a new or draft requisition submitted with a purpose, each Item Master line must be of an item type the purpose buys. Only the five standard types are judged. An item with no type, or a type Store added, is left alone. The error is 422 "Line N (<code> <name>) is a <type> item, which isn't bought on a <purpose> requisition — pick an item of type: ..., or change the purpose." (`backend/app/modules/p2p/purpose.py:268`, `backend/app/modules/p2p/routes/p2p_requests.py:843`).
- **Line project mode.** The mode `inherit` marks every line "Project", tied to the project of the header. The mode `inhouse` marks every line "Inhouse" and clears the project unit. A vehicle or lot that an older requisition's line already carries is kept (`backend/app/modules/p2p/purpose.py:117`, `backend/app/modules/p2p/purpose.py:317`, `backend/app/modules/p2p/routes/p2p_requests.py:834`).
- **Header checks on submit.** `header_problems` answers 400 with the messages joined. The texts are: "Choose the purpose of this requisition — project, service, new development, department OPEX, asset / capital purchase or store requirement." when no purpose is given; "A <purpose> requisition can't be charged to a <kind>charge it to: ..." for a kind the purpose does not take; "A <purpose> requisition isn't charged to anything when it is bought ... Set Charged To back to blank, or pick another purpose." when a purpose with no charge kinds gets one; and "Pick the machine project this requisition is for." when a Project or Service requisition has no project label (`backend/app/modules/p2p/purpose.py:360`, `backend/app/modules/p2p/routes/p2p_requests.py:851`).
- **Charged To is not required today.** The switch `CHARGE_ON_PR` is `False` ("Charged To is hidden on the requisition form for now"). A blank charge is accepted for every purpose, including `development` and `capital`, whose rules mark Charged To as required (`backend/app/modules/p2p/purpose.py:354`, `backend/app/modules/p2p/purpose.py:357`, `backend/app/modules/p2p/purpose.py:372`).
- **The form asks more than the server.** The web form requires a typed project for `customer_order` and `machine_project`, a Project Head for those two purposes, and an R&D project for `development`. The server requires only a project label for the first two (`frontend/src/app/dashboard/p2p/new/page.tsx:514`, `frontend/src/app/dashboard/p2p/new/page.tsx:514`, `frontend/src/app/dashboard/p2p/new/page.tsx:516`, `backend/app/modules/p2p/purpose.py:386`).
- **Draft submit.** A draft is checked again when submitted, including a closed or handed-over R&D project (`backend/app/modules/p2p/routes/p2p_requests.py:2270`, `backend/app/modules/p2p/routes/p2p_requests.py:2276`).
- **Approval conditions.** For a requisition with the category `ITM`, approval conditions on Category see the default category of its purpose (`backend/app/modules/p2p/approvals.py:158`).
- **Cost centre removed from requisitions and purchase orders.** Since the owner's decision of 2026-12-05 the Charged To kinds a purpose offers or an administrator may pick no longer include a cost centre (`department` allows only `internal_order`), and a saved purpose rule that still lists it is filtered out when the rules are resolved. The old rule that sent a department OPEX PO for approval only with a cost centre or an internal order (`check_po_charge`) no longer exists. A requisition that already carries a cost centre stays valid (`backend/app/modules/p2p/purpose.py:103`, `backend/app/modules/p2p/purpose.py:230`, `backend/app/modules/p2p/account_assignment.py:33`). Leftover: a database listener still copies the requisition's cost centre, or for `department` the one active cost centre of the requester's department, onto each new PO, and the PO schemas and RFQ routes still accept a `cost_center_id`; no screen of the PO flow asks for it and nothing requires it before approval (`backend/app/modules/p2p/purpose.py:399`, `backend/app/modules/p2p/routes/rfq.py:1281`, `backend/app/modules/p2p/routes/rfq.py:1488`).

### Role options for the purpose

A role's Visibility rule may offer only some purposes and priorities. `/p2p/requests/meta` returns every purpose with an `allowed` flag for the user, and the form lists the allowed ones. The server refuses the rest with 422 "Purpose '...' isn't available to your role — you can pick: .... Ask an admin to widen it in Organization › Role & Permissions › ... › Visibility." A requisition that is submitted with no purpose is also refused when the role limits Purpose: 422 "Pick a Purpose — your role allows: ...". On an edit only a changed value is checked (`backend/app/modules/p2p/routes/p2p_requests.py:597`, `backend/app/modules/p2p/routes/p2p_requests.py:606`, `backend/app/modules/p2p/routes/p2p_requests.py:736`, `backend/app/core/visibility.py:360`, `backend/app/core/visibility.py:371`, `backend/app/core/features/p2p.py:174`).

The import file has no Purpose column, so a role that limits Purpose cannot import (`backend/app/modules/p2p/routes/pr_transfer.py:132`).

## 4. Purpose rules (settings)

### What a rule holds

A rule has these fields (`backend/app/modules/p2p/purpose.py:122`):

| Field | Meaning |
|---|---|
| `categories`, `default_category`, `lock_category` | Categories offered, the pre-filled category, and whether it is fixed |
| `requirement_types`, `default_requirement_type`, `lock_requirement_type` | Requirement types offered, the pre-filled one, and whether it is fixed |
| `item_types` | Item types that may be bought |
| `charged_to_kinds`, `charged_required` | What the purchase may be charged to, and whether a charge is required |
| `line_project_mode` | `inherit` ("Every line is for the header's project") or `inhouse` ("Every line is Inhouse (no project)") |

How the defaults and the saved rule combine:

- The code defaults are in `purpose.py`. A saved rule is one row of `module_settings` per purpose, with the key `purpose_rules.<purpose>` and no branch. A rule that equals the default deletes the row, so later changes to the code defaults stay live (`backend/app/modules/p2p/purpose.py:90`, `backend/app/modules/p2p/routes/purpose_rules.py:133`, `backend/app/modules/p2p/routes/purpose_rules.py:125`).
- `resolve_purpose_rules` is the one place the form and the server validators read. A saved rule that no longer validates, for example a category retired in code, falls back to the default and does not break the form (`backend/app/modules/p2p/purpose.py:242`).
- A category or requirement type is fixed when exactly one option is offered, or when the lock is on and a default exists (`backend/app/modules/p2p/purpose.py:217`).

### Saving

| Rule | Source |
|---|---|
| Reading needs View on Procurement › Settings. Saving and resetting need Edit on Settings, held explicitly (an admin passes). Otherwise 403 "Only admins or users granted Settings → Edit in the Procurement permission matrix can change purpose rules — ask an admin." | `backend/app/modules/p2p/routes/purpose_rules.py:18`, `backend/app/modules/p2p/routes/purpose_rules.py:18`, `backend/app/modules/p2p/routes/purpose_rules.py:58`, `backend/app/core/settings_framework.py:530` |
| An unknown purpose answers 404 "'<purpose>' is not a purpose - use one of: ..." | `backend/app/modules/p2p/routes/purpose_rules.py:58` |
| A rule that fails validation answers 422 with the field, the rule and the fix | `backend/app/modules/p2p/routes/purpose_rules.py:120` |
| Two editors at once: 409 "Someone else changed these rules at the same moment — nothing was saved; reload the page and save again." | `backend/app/modules/p2p/routes/purpose_rules.py:105`, `backend/app/modules/p2p/routes/purpose_rules.py:143` |
| Every save and reset writes an audit entry on the `module_setting` with the old and new rule | `backend/app/modules/p2p/routes/purpose_rules.py:100`, `backend/app/modules/p2p/routes/purpose_rules.py:100`, `backend/app/modules/p2p/routes/purpose_rules.py:141` |
| `POST /p2p/purpose-rules/{purpose}/reset` deletes the saved row | `backend/app/modules/p2p/routes/purpose_rules.py:149` |

`validate_rules` refuses (422) an unknown rule field; a list that is not a list of text, repeats an option, or holds an invalid option; an empty list for categories, requirement types or item types ("pick at least one option for ...- with none, the requisition form could not be filled."); a default that is not among the options offered; a lock with no default when several options exist; "Charged To is marked required but no kind is allowed"; and a line project mode that is not `inherit` or `inhouse`. The categories exclude `OTH` and `ITM`. The Charged To kinds must be among those valid for the purpose (`backend/app/modules/p2p/purpose.py:145`, `backend/app/modules/p2p/purpose.py:119`, `backend/app/modules/p2p/purpose.py:172`).

The screen: the table lists the six purposes. The dialog asks to confirm a reset with "Reset to default?" and the text "<purpose> goes back to the standard rules of the portal. Requisitions already raised are not affected." (`backend/app/modules/p2p/routes/purpose_rules.py:58`, `frontend/src/components/p2p/PurposeRulesCard.tsx:266`).

### Which rules take effect, and where

| Rule | Where the server applies it | Source |
|---|---|---|
| Item types | On a new or draft requisition submitted with a purpose | `backend/app/modules/p2p/routes/p2p_requests.py:843` |
| Charged To kinds | `header_problems` on submit. A blank charge is still accepted (see above) | `backend/app/modules/p2p/purpose.py:360` |
| Line project mode | On create and edit, for every line | `backend/app/modules/p2p/routes/p2p_requests.py:823` |
| Categories offered, default and lock | Only when the caller sends a category other than `ITM` and the requisition is new or a draft | `backend/app/modules/p2p/routes/p2p_requests.py:843`, `backend/app/modules/p2p/routes/p2p_requests.py:854`, `backend/app/modules/p2p/routes/p2p_requests.py:856` |
| Requirement types offered, default and lock | Only when the caller sends a requirement type and the requisition is new or a draft. If none is sent, the purpose's default is stored without a check | `backend/app/modules/p2p/routes/p2p_requests.py:858`, `backend/app/modules/p2p/routes/p2p_requests.py:761` |

The web form sends no category and no requirement type (`frontend/src/app/dashboard/p2p/new/page.tsx:551`). For a requisition raised from the web form, the category and requirement type rules therefore do not stop anything. They matter for internal callers that send a category together with a purpose. The category (default of the purpose) is still what approval conditions see for `ITM` requisitions (`backend/app/modules/p2p/approvals.py:158`).

## 5. What a requisition is charged to (account assignment)

A requisition can be charged to one record. The charge is a real link, one of six kinds, and exactly one foreign key matches the kind (`backend/app/modules/p2p/account_assignment.py:25`, `backend/app/modules/p2p/account_assignment.py:33`).

| Kind (`account_assignment`) | Label | Linked record | Refused when its status is | Source |
|---|---|---|---|---|
| `sales_order` | Sales order | Sales order number | `cancelled`, `closed` | `backend/app/modules/p2p/account_assignment.py:26`, `backend/app/modules/p2p/account_assignment.py:35` |
| `cost_center` | Cost centre (offered by no purpose since 2026-12-05; kept for older requisitions) | Cost centre code and name | `inactive`, `closed` | `backend/app/modules/p2p/account_assignment.py:27`, `backend/app/modules/p2p/account_assignment.py:36` |
| `work_order` | Production work order | Work order number | `closed`, `cancelled` | `backend/app/modules/p2p/account_assignment.py:28`, `backend/app/modules/p2p/account_assignment.py:35` |
| `internal_order` | Internal order | Finance internal order | `closed`, `settled` | `backend/app/modules/p2p/account_assignment.py:29`, `backend/app/modules/p2p/account_assignment.py:35` |
| `order_project` | Project | Project Management project (the key is kept, the label is "Project") | `closed`, `cancelled` | `backend/app/modules/p2p/account_assignment.py:30`, `backend/app/modules/p2p/account_assignment.py:36` |
| `rnd_project` | R&D project | R&D project that is not deleted | `cancelled`, `closed`, `handover`, or a project that was handed over | `backend/app/modules/p2p/account_assignment.py:31`, `backend/app/modules/p2p/account_assignment.py:37`, `backend/app/modules/p2p/account_assignment.py:97` |

`resolve` checks a payload and raises a text with the fix (`backend/app/modules/p2p/account_assignment.py:68`). The route turns it into 422 (`backend/app/modules/p2p/routes/p2p_requests.py:267`).

- A linked record without a kind: "Pick the account assignment (sales order, project, R&D project, cost centre, work order or internal order) for the record you linked." (`backend/app/modules/p2p/account_assignment.py:72`).
- A kind that is not one of the six: "Account assignment must be one of: ..." (`backend/app/modules/p2p/account_assignment.py:81`).
- A second record next to the first: "A requisition charged to a <kind> can't also carry ...— keep one account assignment." A sales order may carry its derived project, and an R&D project its derived internal order (`backend/app/modules/p2p/account_assignment.py:72`).
- No record picked, or one that no longer exists: "Pick the <kind> this requisition is charged to." and "The <kind> picked no longer exists — pick it again." (`backend/app/modules/p2p/account_assignment.py:96`, `backend/app/modules/p2p/account_assignment.py:96`).
- A closed record: "<Kind> <label> is <status>— nothing more can be charged to it. Pick an open one." For an R&D project the text names the R&D head (`backend/app/modules/p2p/account_assignment.py:101`, `backend/app/modules/p2p/account_assignment.py:105`).

When the charge is applied (`backend/app/modules/p2p/account_assignment.py:114`):

- A sales order that has a project also fills `order_project_id`. The lines then take the project (`backend/app/modules/p2p/account_assignment.py:117`).
- An R&D project opens or reuses Finance's internal order for it, and fills `internal_order_id` (`backend/app/modules/p2p/account_assignment.py:121`).
- A blank project label is filled with the label of the linked record (`backend/app/modules/p2p/account_assignment.py:121`). Older free-text labels are not converted to links (`backend/app/modules/p2p/account_assignment.py:17`).
- An internal order flows onto a PO that is drafted without one (`backend/app/modules/p2p/routes/rfq.py:1162`).

`GET /p2p/account-assignment/options?kind=...&search=...` lists open records for a picker, at most 50. It needs app access to `p2p` only, so a requester needs no access to Sales, Production or Finance. An unknown kind answers 422 (`backend/app/modules/p2p/routes/account_assignment.py:16`, `backend/app/modules/p2p/account_assignment.py:131`).

**Where the form uses it.** The form hides Charged To. It asks for a typed project for Project and Service, an optional typed project for Store requirement, and an open R&D project for New development (`frontend/src/app/dashboard/p2p/new/page.tsx:231`, `frontend/src/app/dashboard/p2p/new/page.tsx:701`, `frontend/src/app/dashboard/p2p/new/page.tsx:731`). An older requisition keeps its charge when edited (`frontend/src/app/dashboard/p2p/new/page.tsx:366`).

**Project Head.** For the purposes `customer_order`, `machine_project` and `stock` (Project, Service and Store requirement) the form picks a Project Head from the user directory, with users marked as Project head listed first. The form requires it for Project and Service and offers it as "(if for a project)" for Store requirement, which also takes an optional project ("Project" with "(if for a project)"). The server stores the head and the name, and clears them for any other purpose. The workflow stage "Project head" (Person named on the record, field `project_head_id`) sends the approval to that person. After the requisition is raised, `PUT /p2p/requests/{id}/project-head` adds or changes the head: the requester or a holder of Edit on Purchase Orders may do it, never while the requisition (status `submitted`) or one of its POs (status `issued`) is waiting for approval, never on a cancelled, closed or rejected requisition, and the head cannot be the caller or the requester. It is the way to add a head after an approval was returned (`backend/app/modules/p2p/routes/p2p_requests.py:772`, `backend/app/modules/p2p/routes/p2p_requests.py:1495`, `backend/app/modules/p2p/routes/p2p_requests.py:1520`, `frontend/src/components/p2p/ProjectHeadPicker.tsx:14`, `frontend/src/app/dashboard/p2p/new/page.tsx:223`, `frontend/src/app/dashboard/p2p/new/page.tsx:701`).

**Project link of lines.** A Project line of a requisition with a project in scope is tied to that project. The unit (vehicle or lot) is filled when it can be derived from the work order or from the only live unit of the project. A line that is Inhouse never carries a project. A line that names a unit while Inhouse, or while the requisition is charged to a cost centre, internal order or R&D project, is refused with 422 (`backend/app/modules/p2p/order_project_links.py:83`, `backend/app/modules/p2p/order_project_links.py:104`, `backend/app/modules/p2p/order_project_links.py:108`).

## 6. Purchasers

### What the code does today

Purchaser by category is switched off in code. The constant `BUYER_BY_CATEGORY_ENABLED` is `False`, and `resolve_line_buyer_id` returns `None` while it is off. A requisition line is saved with no purchaser, and Purchase assigns it by hand. The "Default buyer" and "Buyer for each item type" (names of the removed settings) settings were removed: `default_buyer_id` and `resolve_auto_buyer_id` always return `None` (`backend/app/modules/p2p/models/p2p_request.py:90`, `backend/app/modules/p2p/models/p2p_request.py:97`, `backend/app/modules/p2p/models/p2p_request.py:107`, `backend/app/modules/p2p/models/p2p_request.py:107`, `backend/app/modules/p2p/models/p2p_request.py:120`). The settings screen hides the Purchaser responsibility card with the same switch, and its comment says to turn both on together (`frontend/src/app/dashboard/p2p/settings/page.tsx:12`, `frontend/src/app/dashboard/p2p/settings/page.tsx:12`).

So a requisition raised from the form has no main purchaser and no line purchaser. Requisitions raised from a Service Request or from a maintenance work order use the same resolver and get no purchaser either (`backend/app/modules/erp/routes/service_requests.py:1658`, `backend/app/modules/maintenance/routes/wo_procurement.py:161`). The purchaser of a line is `effective_buyer_id`: the line's own purchaser, else the main purchaser of the requisition (`backend/app/modules/p2p/po_split.py:59`).

### How a line gets a purchaser now

| Way | Who | Source |
|---|---|---|
| A purchaser puts the line on their own RFQ and so takes it over. Any purchaser may take a line that has no purchaser yet or another purchaser's line, as long as the line is ready (stock check decided, quantity left to order) and not on another live RFQ. No Purchase Desk grant is needed beyond Create on R.F.Q. The line then carries the purchaser who raised the RFQ. A line on another live RFQ is refused with "'<item>' is already on RFQ <number> (<name>). Quote it there, or ask <name> to take it off that RFQ first." | Create on R.F.Q. (the route checks it) | `backend/app/modules/p2p/routes/rfq.py:321`, `backend/app/modules/p2p/routes/rfq.py:321`, `backend/app/modules/p2p/po_split.py:98` |
| The Purchase head moves the line, including an unassigned one ("Move to another purchaser") | All purchasers' lines (Edit) and the Assign purchaser feature | `backend/app/modules/p2p/routes/pr_lines.py:156` |
| The main purchaser of an approved requisition is assigned by `POST /p2p/requests/{id}/assign-buyer`. The web client defines this call and no screen uses it | Edit and the Assign purchaser feature (Edit) | `backend/app/modules/p2p/routes/p2p_requests.py:1880`, `frontend/src/lib/api.ts:1336` |
| The Purchase team member who gives the final PR approval becomes the main purchaser when the requisition has none yet (a Purchase Desk holder: never the requester, never an admin; lines with no purchaser of their own then follow it). The audit entry is `buyer_assigned` | the approver | `backend/app/modules/p2p/approvals.py:229`, `backend/app/modules/p2p/approvals.py:229` |

Purchaser status for these rules is `is_purchaser`: the Purchase Desk grant and Create on R.F.Q. together. A module wildcard never grants the desk, so a role with all of Procurement does not make its holder a purchaser (`backend/app/modules/p2p/po_split.py:76`).

### Move a line to another purchaser

`POST /p2p/requests/{id}/lines/{item_id}/reassign-buyer` hands the not-yet-ordered quantity of one line to another purchaser. Quantity already on a PO stays with that PO's purchaser (`backend/app/modules/p2p/routes/pr_lines.py:156`).

1. The user needs Edit on Purchase Requisitions and Edit on the Assign purchaser feature (`backend/app/modules/p2p/routes/pr_lines.py:167`, `backend/app/modules/p2p/routes/pr_lines.py:168`).
2. Only an admin or a holder of All purchasers' lines (Edit) may move a line. Otherwise 403 "Moving a line from one purchaser to another is for the Purchase head. ..." (`backend/app/modules/p2p/routes/pr_lines.py:171`, `backend/app/modules/p2p/po_split.py:65`).
3. The requisition must be with procurement, else 409. No purchaser picked answers 422 "Pick the purchaser who should take this line over ...". The reason needs at least 5 characters, else 422 (`backend/app/modules/p2p/routes/pr_lines.py:180`, `backend/app/modules/p2p/routes/pr_lines.py:180`, `backend/app/modules/p2p/routes/pr_lines.py:180`).
4. The new purchaser must be an active user (404), and must not be the requester (422 "The requester can't be the purchaser of their own requisition ..."). The new purchaser needs View on Purchase Requisitions and either the Purchase Desk or the My Lines feature, else 409 (`backend/app/modules/p2p/routes/pr_lines.py:188`, `backend/app/modules/p2p/routes/pr_lines.py:188`, `backend/app/modules/p2p/routes/pr_lines.py:188`).
5. The role's "Assign purchaser to" rule must allow the new purchaser, else 403 "Your role doesn't let you assign this to <name>. ..." (`backend/app/modules/p2p/routes/pr_lines.py:197`, `backend/app/core/assignee_rules.py:155`, `backend/app/modules/p2p/routes/p2p_requests.py:76`).
6. The requisition row is locked. The same purchaser answers 409. A line with nothing left to order answers 409 "All N ... of '<item>' are ... There is nothing left to reassign. Quantity on a PO stays with that PO's purchaser." (`backend/app/modules/p2p/routes/pr_lines.py:199`, `backend/app/modules/p2p/routes/pr_lines.py:203`, `backend/app/modules/p2p/routes/pr_lines.py:206`).
7. A vendor of the old purchaser's RFQ that is already sent to Accounts keeps its awards, and the move is refused until the purchaser asks to reopen (`backend/app/modules/p2p/routes/pr_lines.py:220`).
8. The line takes the new purchaser. The old purchaser's RFQ line is withdrawn with the reason and kept as history. Awards of that line that have no PO yet are cleared, with an audit entry `award_cleared` for each. The audit entry `line_buyer_reassigned` names the quantity moved. The requisition status is rolled up again (`backend/app/modules/p2p/routes/pr_lines.py:259`, `backend/app/modules/p2p/routes/pr_lines.py:259`, `backend/app/modules/p2p/routes/pr_lines.py:265`, `backend/app/modules/p2p/routes/pr_lines.py:278`, `backend/app/modules/p2p/routes/pr_lines.py:280`).
9. The old purchaser, the new purchaser and the requester each get a bell notice of type `p2p_line_buyer_reassigned` (never Teams) (`backend/app/modules/p2p/routes/pr_lines.py:282`, `backend/app/core/events/direct_supply_finance.py:67`).

### Assign the main purchaser

`POST /p2p/requests/{id}/assign-buyer` (`backend/app/modules/p2p/routes/p2p_requests.py:1880`):

- Needs Edit on Purchase Requisitions and Edit on the Assign purchaser feature, and the requisition inside the Edit data scope: 403 "<number> is outside your Edit scope, so you can't assign its purchaser. ..." (`backend/app/modules/p2p/routes/p2p_requests.py:1892`, `backend/app/modules/p2p/routes/p2p_requests.py:1892`, `backend/app/modules/p2p/routes/p2p_requests.py:1892`).
- The requisition must be with procurement (approved up to received), else 409 "A purchaser can only be assigned while the PR is with procurement —... To move one line to another purchaser use 'Move to another purchaser' on that line." (`backend/app/modules/p2p/routes/p2p_requests.py:1895`).
- The purchaser must exist (404 "Purchaser not found") and be active (409). A change of purchaser is checked against the role's "Assign purchaser to" rule (403) (`backend/app/modules/p2p/routes/p2p_requests.py:1899`, `backend/app/modules/p2p/routes/p2p_requests.py:1899`, `backend/app/modules/p2p/routes/p2p_requests.py:1899`).
- The assignment date defaults to today. Every line with no purchaser takes the new main purchaser. The audit entry is `buyer_assigned`. The purchaser gets the direct notice "Assigned as Purchaser" (type `p2p_request_buyer_assigned`, bell and Teams), and the role event `buyer_assigned` goes to the followers (`backend/app/modules/p2p/routes/p2p_requests.py:1911`, `backend/app/modules/p2p/routes/p2p_requests.py:1911`, `backend/app/modules/p2p/routes/p2p_requests.py:1911`, `backend/app/modules/p2p/routes/p2p_requests.py:1918`, `backend/app/modules/p2p/notify.py:111`).

### Purchaser responsibility (category to purchaser)

This is the rule behind purchaser by category. One category has one purchaser. One purchaser may own many categories. Only top-level Item Master categories (no parent) take a purchaser (`backend/app/modules/p2p/buyer_responsibility.py:6`).

- **Storage.** One `module_settings` row, module `p2p`, key `buyer_responsibility`, value `{"<category_id>": user_id}` (`backend/app/modules/p2p/buyer_responsibility.py:25`, `backend/app/modules/p2p/buyer_responsibility.py:59`).
- **Who can be a purchaser.** An active user with access to the app `p2p` or `purchase` (`backend/app/modules/p2p/buyer_responsibility.py:25`, `backend/app/modules/p2p/buyer_responsibility.py:75`, `backend/app/modules/p2p/buyer_responsibility.py:75`).
- **Resolution.** The item's category text is matched to a top-level active category by name or code, case-insensitive. A category of the item's own type wins, then one for every type, then any. The result is the owner of that category when the owner is active, else nobody. This runs only when purchaser by category is enabled (`backend/app/modules/p2p/buyer_responsibility.py:75`, `backend/app/modules/p2p/buyer_responsibility.py:121`, `backend/app/modules/p2p/models/p2p_request.py:119`).
- **When it is applied.** A new line, or a line whose item changed, on a requisition with the category `ITM` (`backend/app/modules/p2p/routes/p2p_requests.py:887`).
- **Routes.** `GET /p2p/buyer-responsibility` needs View on Settings. `PUT` needs Edit on Settings, held explicitly, else 403 "Only admins or users granted Settings → Edit in the Procurement permission matrix can change purchaser responsibility - ask an admin." (`backend/app/modules/p2p/routes/buyer_responsibility.py:16`, `backend/app/modules/p2p/routes/buyer_responsibility.py:16`, `backend/app/modules/p2p/routes/buyer_responsibility.py:37`, `backend/app/modules/p2p/routes/buyer_responsibility.py:37`, `backend/app/modules/p2p/routes/buyer_responsibility.py:42`). The routes work while the card is hidden.
- **Save.** The body is `{"buyers": [{"user_id", "category_ids"}]}`. A save that fails validation answers 422 with the reason and the fix. A save made on an older map answers 409 "Someone else just changed purchaser responsibility — reload and make your change again." The editor sends the version of the map it loaded (`backend/app/modules/p2p/buyer_responsibility.py:181`, `backend/app/modules/p2p/buyer_responsibility.py:265`, `backend/app/modules/p2p/routes/buyer_responsibility.py:42`).
- **Validation texts.** A purchaser row with no `user_id`; a user that does not exist; "<name> is deactivated — pick an active purchaser, or reactivate them in Users first."; "<name> has no access to Procurement or Purchase — pick a purchaser who does, or give them the module in Users first."; a category that does not exist; "<category> (<code>) is a sub-category — a purchaser is picked for the main category above it. Remove it from <name>."; an inactive category; and a category given to two purchasers: "<category> is with both <a> and <b>— keep it with one purchaser." (`backend/app/modules/p2p/buyer_responsibility.py:233`, `backend/app/modules/p2p/buyer_responsibility.py:233`, `backend/app/modules/p2p/buyer_responsibility.py:233`, `backend/app/modules/p2p/buyer_responsibility.py:233`).
- **Audit.** Every change writes an audit entry "Purchaser responsibility changed: ..." on the setting (`backend/app/modules/p2p/buyer_responsibility.py:303`).
- **Other use.** The HR exit checklist lists the categories a leaving person owns (`backend/app/modules/p2p/buyer_responsibility.py:137`, `backend/app/modules/hr/services/lifecycle.py:472`).
- **Where the map is not used.** The payload marks categories with no purchaser. While purchaser by category is on, such a line is saved without a purchaser and the requisition is never blocked (`backend/app/modules/p2p/buyer_responsibility.py:175`, `backend/app/modules/p2p/models/p2p_request.py:119`).

## 7. Purchase Desk and default access

### Purchase Desk

The permission `p2p:purchase_desk:view` is labelled "Purchase Desk (purchaser — sees and works every requisition, not only own / assigned)" (`backend/app/core/permission_registry.py:111`, `backend/app/core/permission_registry.py:421`).

- **It is a data-scope right only.** It never gates a tab, page or button. Those follow their own tab and feature ticks. The role's data access still applies on top (`backend/app/modules/p2p/routes/p2p_requests.py:203`, `backend/app/modules/p2p/routes/p2p_requests.py:1311`).
- **Explicit tick only.** A module wildcard (`p2p:*:*`) never grants it. Only a tick on a role, or an extra grant, does (`backend/app/core/permission_registry.py:420`, `backend/app/core/permission_registry.py:420`).
- **It gives the internal app `purchase`.** Holding the grant adds `purchase` to the user's apps. An admin has every app (`backend/app/modules/main/models/user.py:10`, `backend/app/modules/main/models/user.py:198`, `backend/app/modules/main/models/user.py:198`).
- **What it changes.** The holder sees and works every requisition the data scope allows, not only own and assigned ones. The holder may act on someone else's requisition (cancel, submit, attachments, edit, reject once approved), sees the PO commercials of every requisition, and may be picked as a purchaser (`backend/app/modules/p2p/routes/p2p_requests.py:210`, `backend/app/modules/p2p/routes/p2p_requests.py:217`, `backend/app/modules/p2p/routes/p2p_requests.py:419`, `backend/app/modules/p2p/routes/pr_lines.py:189`).
- **Purchaser status.** A purchaser holds the Purchase Desk and Create on R.F.Q. A purchaser sees all lines like the Purchase head. Any purchaser may take a line that nobody buys yet, or another purchaser's line, by raising the RFQ for it (no Purchase Desk grant is checked at that step, only Create on R.F.Q.). Awarding, uploading a PO, reassigning and short-closing another purchaser's line stay with All purchasers' lines (Edit) (`backend/app/modules/p2p/po_split.py:65`, `backend/app/modules/p2p/po_split.py:76`, `backend/app/modules/p2p/po_split.py:86`, `backend/app/modules/p2p/po_split.py:98`, `backend/app/modules/p2p/routes/rfq.py:321`).
- **Old grants.** The grants of the old Purchase Team module alias to the desk, and a user of the old `purchase` app keeps the desk grant (`backend/app/core/permission_registry.py:419`, `backend/app/core/permission_registry.py:885`).

### Accounts desk access to requisitions

People who make the PO in Accounts hold Create on Procurement › Purchase Orders (`is_po_maker`). They may read, never change, a requisition once an RFQ of it was sent to Accounts, and every PO that Accounts uploaded, through a GET request only (`backend/app/modules/p2p/access.py:69`, `backend/app/modules/p2p/access.py:69`, `backend/app/modules/p2p/access.py:131`, `backend/app/modules/p2p/access.py:168`). The Accounts routes under `/p2p/po-desk` are guarded by the tick on Purchase Orders: View, Create or Edit (`backend/app/modules/p2p/routes/po_desk.py:184`, `backend/app/modules/p2p/routes/po_desk.py:184`). The papers the purchaser shared with Accounts open only for those with the Purchase Orders feature "Vendor papers sent to Accounts" (`backend/app/modules/p2p/routes/po_desk.py:184`, `backend/app/core/features/p2p.py:100`). Who counts as an Accounts user is decided by the Purchase Orders feature "Accounts: make the PO" (`p2p:purchase_orders.accounts_desk:edit`), an explicit tick only; the former Procurement setting `po_desk_users` is no longer read (`backend/app/modules/p2p/rfq_handoff.py:91`, `backend/app/core/features/p2p.py:107`, `backend/app/modules/p2p/settings.py:30`).

### Default Procurement roles (code defaults)

`default_access.py` holds the roles and workflows that migration `e8b4c2d6f1a3` applies once, so a new database starts with a working setup. After that the administrator changes everything in Organization (`backend/app/modules/p2p/default_access.py:3`, `backend/alembic/versions/e8b4c2d6f1a3_default_procurement_roles_workflows.py:20`). The four roles overwrite only the Procurement ticks and the Procurement scope of an existing role of the same name. Other modules' ticks are kept (`backend/app/modules/p2p/default_access.py:178`).

| Role | Description in code | Procurement data scope | Purchase Requisitions ticks | Source |
|---|---|---|---|---|
| PR Requester ("Everyone" role; the role first named "purchase user" is renamed to it) | Every employee: raise and track own requisitions | assigned | Tab: view, create, edit, submit, cancel. Features: my_requisitions, approvals, fulfilment (view), attachments (view, create), history (view) | `backend/app/modules/p2p/default_access.py:46`, `backend/app/modules/p2p/default_access.py:127`, `backend/app/modules/p2p/default_access.py:127` |
| Procurement - Approver | Department heads, project heads and partners (the code text of the role description still says "partners") | assigned | Tab: view. Features: approvals, my_requisitions, purchase_order, fulfilment, attachments, history, prices (view). Also view on R.F.Q. (with vendor quotes, comparison and prices) and on Purchase Orders (with PO document, prices, history and amendments) | `backend/app/modules/p2p/default_access.py:56`, `backend/app/modules/p2p/default_access.py:66`, `backend/app/modules/p2p/default_access.py:66`, `backend/app/modules/p2p/default_access.py:69`, `backend/app/modules/p2p/default_access.py:70`, `backend/app/modules/p2p/default_access.py:114` |
| Purchaser | Purchasers | organization | Purchase Desk view. Tab: view, edit. Features: my_requisitions, all_requisitions, approvals, purchase_order, my_lines, history, prices (view), fulfilment (view, create, edit), attachments (view, create). Also R.F.Q. create, edit and export, vendors, M.I.S, and view, export and print on Purchase Orders | `backend/app/modules/p2p/default_access.py:70`, `backend/app/modules/p2p/default_access.py:114` |
| Purchase Head | Purchaser plus every purchaser's lines | organization | All Purchaser ticks, plus all_lines (view, edit), the Assign purchaser feature, key `buyer` (view, edit), close (view, edit), and cancel on Purchase Orders and amendments | `backend/app/modules/p2p/default_access.py:110`, `backend/app/modules/p2p/default_access.py:110` |

Members are added from data, never from names: Approver = every department head and every user flagged `is_partner` (called Director on the screens), except Purchase Heads; Purchase Head = the head or heads of the department named "Purchase" and users flagged as Purchase head; Purchaser = members of the "Purchase" department who are not a Purchase Head. Existing members are never removed. Admins are not added (`backend/app/modules/p2p/default_access.py:15`, `backend/app/modules/p2p/default_access.py:190`, `backend/app/modules/p2p/default_access.py:226`).

The Purchaser role holds Create on the Stock check & issue feature. Issuing from stock still needs the Store Manager picked on the requisition, or an admin (see [requisitions.md](requisitions.md)).

The default workflows, applied by the same migration with the workflow set active and permission checks off (`backend/app/modules/p2p/default_access.py:131`, `backend/app/modules/p2p/default_access.py:138`, `backend/app/modules/p2p/default_access.py:143`, `backend/app/modules/p2p/default_access.py:203`):

| Workflow | Stages | Self approval | Different person per stage |
|---|---|---|---|
| `p2p.purchase_requisition` | 1 Department head (skipped when none); 2 Project head picked on the requisition (skipped when none); 3 Purchase team, holders of `p2p:purchase_desk:view`, any one approves | no | no |
| `p2p.purchase_order` | 1 Purchase head (holders of `p2p:purchase_requisitions.all_lines:edit`); 2 Project head (skipped when none); 3 Director (final approval; stage rule key `partner`) | no | yes |

The Accounts role "Accounts - Purchase Orders" is created by a later migration only when no role of that name (or of its first name "PO Desk (Accounts)") exists. It has no members, the Procurement scope `assigned`, and these ticks on Purchase Orders: view, create, edit, submit; features documents (view), po_document (view, create), prices, history (view); also Store GRN view, R.F.Q. view with comparison and prices, and Vendors view with documents. The workflow `p2p.rfq_reopen` is created the same way when absent (`backend/app/modules/p2p/default_access.py:248`, `backend/app/modules/p2p/default_access.py:246`, `backend/app/modules/p2p/default_access.py:277`, `backend/alembic/versions/a5c7e9b1d3f6_rfq_handoff_po_desk.py:223`). The role does not carry the "Accounts: make the PO" tick; an administrator ticks it separately (`backend/app/modules/p2p/default_access.py:277`).

## 8. Who can do what

| Action | Permission | Data scope and record rule | Source |
|---|---|---|---|
| Read purpose rules | View on `p2p:settings` | none | `backend/app/modules/p2p/routes/purpose_rules.py:58` |
| Save or reset purpose rules | Edit on `p2p:settings`, held explicitly (admin passes) | none | `backend/app/modules/p2p/routes/purpose_rules.py:58`, `backend/app/core/settings_framework.py:530` |
| Read purchaser responsibility | View on `p2p:settings` | none | `backend/app/modules/p2p/routes/buyer_responsibility.py:16` |
| Save purchaser responsibility | Edit on `p2p:settings`, held explicitly | none | `backend/app/modules/p2p/routes/buyer_responsibility.py:37` |
| Pick a purpose on the form | Create on `p2p:purchase_requisitions` and the role's Visibility | the purposes the role allows | `backend/app/modules/p2p/routes/p2p_requests.py:664`, `backend/app/modules/p2p/routes/p2p_requests.py:736` |
| Load the form options | View on Purchase Requisitions or on Purchase Orders | none | `backend/app/modules/p2p/routes/p2p_requests.py:590`, `backend/app/modules/p2p/routes/p2p_requests.py:166` |
| List records for the charge picker | App access `p2p` | none | `backend/app/modules/p2p/routes/account_assignment.py:16` |
| Assign the main purchaser | Edit on Purchase Requisitions and `p2p:purchase_requisitions.buyer:edit` | Edit data scope; the role's "Assign purchaser to" rule | `backend/app/modules/p2p/routes/p2p_requests.py:1889`, `backend/app/modules/p2p/routes/p2p_requests.py:1889` |
| Move a line to another purchaser | Edit and `p2p:purchase_requisitions.buyer:edit` | Admin or `p2p:purchase_requisitions.all_lines:edit`; the role's "Assign purchaser to" rule | `backend/app/modules/p2p/routes/pr_lines.py:167`, `backend/app/modules/p2p/routes/pr_lines.py:171` |
| Take a line (no purchaser yet, or another purchaser's) by raising its RFQ | Create on R.F.Q. | none beyond the line being ready and not on another live RFQ | `backend/app/modules/p2p/routes/rfq.py:321`, `backend/app/modules/p2p/po_split.py:98` |
| Grant the Purchase Desk | Role & Permissions in Organization | explicit tick only | `backend/app/core/permission_registry.py:423` |

The rule "Assign purchaser to" is a picker registered for Purchase Requisitions › Purchaser. A role may list the users it may assign (`backend/app/core/features/p2p.py:125`, `backend/app/core/assignee_rules.py:147`).

## 9. Approvals

The purpose and the Project Head feed the PR approval: stage conditions can test the purpose, the project type, the category and the Project Head picked on the requisition (`backend/app/modules/p2p/approvals.py:112`, `backend/app/modules/p2p/approvals.py:167`). The approval itself is described in [requisitions.md](requisitions.md). Changes to purpose rules and purchaser responsibility have no approval and are audited (`backend/app/modules/p2p/routes/purpose_rules.py:98`, `backend/app/modules/p2p/buyer_responsibility.py:300`).

## 10. Numbering and generated documents

This area has no numbered documents. Rule changes are written to the audit log as entries on the entity type `module_setting` (`backend/app/modules/p2p/routes/purpose_rules.py:100`, `backend/app/modules/p2p/buyer_responsibility.py:301`).

## 11. Links to other modules

| Module | What | Source |
|---|---|---|
| Store | Item Master items, item types and top-level categories feed the item type rule and the purchaser map | `backend/app/modules/p2p/purpose.py:273`, `backend/app/modules/p2p/buyer_responsibility.py:25` |
| R&D | A New development requisition is charged to an open R&D project. Finance's internal order for it is opened on first use | `backend/app/modules/p2p/account_assignment.py:121`, `backend/app/modules/p2p/account_assignment.py:180` |
| Finance | Internal orders and cost centres as charges. A department PO needs a cost centre or an internal order | `backend/app/modules/p2p/account_assignment.py:188`, `backend/app/modules/p2p/purpose.py:384` |
| Sales, Production | A sales order or a production work order as a charge | `backend/app/modules/p2p/account_assignment.py:131`, `backend/app/modules/p2p/account_assignment.py:131` |
| Projects | A project as a charge, and the project link of the lines | `backend/app/modules/p2p/account_assignment.py:174`, `backend/app/modules/p2p/order_project_links.py:96` |
| HR | The exit checklist lists a person's purchaser duties | `backend/app/modules/hr/services/lifecycle.py:472` |
| Organization | Role & Permissions (scopes, Visibility, assign-to rules, the desk), the approval engine, cost centres | `backend/app/core/permission_registry.py:98`, `backend/app/core/assignee_rules.py:147` |

## 12. Rules and limits

- Purpose rules and purchaser responsibility are stored as `module_settings` rows without a branch, so they are company-wide (`backend/app/modules/p2p/routes/purpose_rules.py:58`, `backend/app/modules/p2p/buyer_responsibility.py:25`).
- The purpose of a requisition cannot be empty on submit, and must be one of the six values (`backend/app/modules/p2p/routes/p2p_requests.py:816`, `backend/app/modules/p2p/purpose.py:364`).
- A requisition raised before purposes existed keeps an empty purpose and the older project rules: project label and project type are required on submit (`backend/app/modules/p2p/routes/p2p_requests.py:861`, `backend/app/modules/p2p/purpose.py:19`).
- A saved purpose rule that fails validation falls back to the default on read (`backend/app/modules/p2p/purpose.py:251`).
- Only a new requisition or a draft is held to the item type rule. A requisition already submitted is not re-judged (`backend/app/modules/p2p/routes/p2p_requests.py:1041`).

## 13. Not built or switched off

- **Purchaser by category is off.** `BUYER_BY_CATEGORY_ENABLED` is `False` and the card is hidden (`backend/app/modules/p2p/models/p2p_request.py:107`, `frontend/src/app/dashboard/p2p/settings/page.tsx:12`).
- **Default purchaser and purchaser per item type are removed.** Their old settings rows are no longer read (`backend/app/modules/p2p/settings.py:33`, `backend/app/modules/p2p/models/p2p_request.py:90`).
- **Charged To is not enforced.** `CHARGE_ON_PR` is `False` (`backend/app/modules/p2p/purpose.py:357`).
- **The main-buyer assignment has no screen.** The API method exists in the web client and no page calls it (`frontend/src/lib/api.ts:1336`).
- **The category and requirement type rules do not bite on the web form.** The form sends neither (section 4).

## Open questions

- Whether the four default roles and the two default workflows exist on the live database, and how an administrator has changed them since, cannot be read from the code. The migration applies them once (`backend/app/modules/p2p/default_access.py:1`).
- Purchaser by category is off for now by the comment "Set True to bring back ... routing" (`backend/app/modules/p2p/models/p2p_request.py:106`). Whether and when it returns is an owner decision. The map saved in the setting is not read while it is off.
- The server enforces Charged To only through `header_problems`, and the `CHARGE_ON_PR` switch makes a blank charge valid. The rules of `development` and `capital` still say "required" in the Purpose rules screen (`frontend/src/components/p2p/PurposeRulesCard.tsx:164`, `backend/app/modules/p2p/purpose.py:372`). Whether the screen should say so while the form hides the field is not stated in the code.
- A Purchaser holds Create on the Stock check & issue feature by default, but issuing needs the Store Manager picked on the requisition or an admin (`backend/app/modules/p2p/default_access.py:80`, `backend/app/modules/p2p/routes/p2p_requests.py:2069`). See [requisitions.md](requisitions.md) for how that Store Manager is set.
