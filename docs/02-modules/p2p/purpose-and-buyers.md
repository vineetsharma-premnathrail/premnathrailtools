---
doc_id: ERP-MOD-P2P-003
title: Procurement - Purpose, charge, buyers and desk access
category: Module
status: Draft
version: 1.0
owner: Vineet Sharma (Project Lead)
audience: Procurement team, requesters, administrators, developers
last_verified: 2026-11-28
review_cycle: Monthly
source_commit: ff742397 plus uncommitted working-tree changes
sources: backend/app/modules/p2p/purpose.py, backend/app/modules/p2p/account_assignment.py, backend/app/modules/p2p/buyer_responsibility.py, backend/app/modules/p2p/default_access.py, backend/app/modules/p2p/access.py, backend/app/modules/p2p/routes/purpose_rules.py, backend/app/modules/p2p/routes/account_assignment.py, backend/app/modules/p2p/routes/buyer_responsibility.py, backend/app/modules/p2p/routes/pr_lines.py, backend/app/modules/p2p/routes/po_desk.py, backend/app/modules/p2p/models/p2p_request.py, backend/app/core/permission_registry.py, frontend/src/app/dashboard/p2p/settings/, frontend/src/components/p2p/PurposeRulesCard.tsx, frontend/src/components/p2p/BuyerResponsibilityCard.tsx
---

# Procurement - Purpose, charge, buyers and desk access

This document covers four things that decide what a purchase requisition may contain and who works it: the **purpose** of the requisition and its editable rules, the **charge** (what the purchase is charged to), the **buyer** of each line, and the **Purchase Desk** access with the default Procurement roles. The life of the requisition itself (create, edit, approval, stock check, close) is in [requisitions.md](requisitions.md).

Generated references: [Procurement API](../../03-reference/api/p2p.md), [permissions](../../03-reference/permissions.md), [approval types](../../03-reference/approval-types.md), [notification events](../../03-reference/notification-events.md).

## 1. Place in the business flow

The purpose is the first question on the requisition form. It decides what the purchase is charged to, which item types may be bought and whether lines belong to a project (`backend/app/modules/p2p/purpose.py:1`). The buyer of a line decides who quotes and orders it, in the Store / Purchase step (`backend/app/modules/p2p/line_progress.py:1`).

## 2. Screens

| Screen | Route | Purpose | Source |
|---|---|---|---|
| Purpose field of the requisition form | `/dashboard/p2p/new` | Pick the purpose. A role may offer only some purposes. A saved requisition keeps its own purpose in the list | `frontend/src/app/dashboard/p2p/new/page.tsx:687`, `frontend/src/app/dashboard/p2p/new/page.tsx:638` |
| Procurement settings, Purpose rules card | `/dashboard/p2p/settings` | A table of the six purposes with Category, Requirement type, Item types, Charged to, Project on lines. Click a row to open its rules. A "Changed" mark shows a rule that differs from the default | `frontend/src/app/dashboard/p2p/settings/page.tsx:24`, `frontend/src/components/p2p/PurposeRulesCard.tsx:147`, `frontend/src/components/p2p/PurposeRulesCard.tsx:155` |
| Purpose rules dialog | same page | Sections Category (what is bought), Requirement type, Items and charge, What the form will show. Buttons Reset to default, Cancel, Save rules. A user who cannot edit sees "View only — you can’t change these rules." | `frontend/src/components/p2p/PurposeRulesCard.tsx:185`, `frontend/src/components/p2p/PurposeRulesCard.tsx:194`, `frontend/src/components/p2p/PurposeRulesCard.tsx:251` |
| Buyer responsibility card | `/dashboard/p2p/settings` | Which buyer owns which Item Master category. Hidden while buyer by category is switched off | `frontend/src/app/dashboard/p2p/settings/page.tsx:13`, `frontend/src/app/dashboard/p2p/settings/page.tsx:24` |
| My Lines | `/dashboard/p2p/my-lines` | The buyer's worklist, with "Move to another buyer" for the Purchase head (see [requisitions.md](requisitions.md)) | `frontend/src/app/dashboard/p2p/my-lines/page.tsx:101` |
| Move line to another buyer | dialog on My Lines and the tracker | New buyer and a reason of at least 5 characters | `frontend/src/components/p2p/ReassignLineDialog.tsx:77`, `frontend/src/components/p2p/ReassignLineDialog.tsx:90`, `frontend/src/components/p2p/ReassignLineDialog.tsx:94` |

The settings page opens for Procurement › Settings › View. It is read-only unless the user may edit settings (`frontend/src/app/dashboard/p2p/settings/page.tsx:16`, `frontend/src/app/dashboard/p2p/settings/page.tsx:18`).

## 3. Purpose of a requisition

### Purposes

A requisition has one purpose, one of six fixed codes with fixed labels (`backend/app/modules/p2p/models/p2p_request.py:135`). The columns below are the code defaults (`backend/app/modules/p2p/purpose.py:52`, `backend/app/modules/p2p/purpose.py:71`, `backend/app/modules/p2p/purpose.py:121`). An administrator may change them (section 4).

| Code | Label | Categories offered | Default category | Default requirement type | Item types, most usual first | Charged To kinds | Charged To required | Lines |
|---|---|---|---|---|---|---|---|---|
| `customer_order` | Project | RAW, PNH, ELE, HWC, MKT, JOB | none | Material | material, consumable, tool_equipment, service | work_order, internal_order, sales_order, order_project | no | Project |
| `machine_project` | Service | PNH, ELE, HWC, MKT, JOB, SRV | none | Material + Service | material, consumable, service, tool_equipment | work_order, internal_order, sales_order, order_project | no | Project |
| `development` | New development | RAW, PNH, ELE, HWC, MKT, JOB, SRV | none | Material | material, consumable, tool_equipment, service | rnd_project | yes | Inhouse |
| `department` | Department OPEX | ADM, HWC, MKT, SRV, ELE | ADM | Material | consumable, service, material, tool_equipment | none (a cost centre is accepted for old requisitions only) | no | Inhouse |
| `capital` | Asset / capital purchase | CAP, ELE, PNH, SRV | CAP | Capital Equipment | asset, tool_equipment, service | internal_order | yes | Inhouse |
| `stock` | Store stock requirement | HWC, RAW, PNH, ELE, MKT | HWC | Material | material, consumable, tool_equipment | none | no | Inhouse |

Sources: charged-to kinds and "required" come from the allowed list of each purpose, where a blank entry means optional (`backend/app/modules/p2p/purpose.py:38`, `backend/app/modules/p2p/purpose.py:134`, `backend/app/modules/p2p/purpose.py:135`). Lines are "Inhouse" for `development`, `department`, `capital` and `stock` (`backend/app/modules/p2p/purpose.py:34`, `backend/app/modules/p2p/purpose.py:118`). The category codes are Market Items (MKT), Pneumatic & Hydraulic (PNH), Raw Material (RAW), Electrical (ELE), Hardware & Consumables (HWC), Job Work (JOB), Services (SRV), Office & Admin (ADM), Capital Equipment (CAP) (`backend/app/modules/p2p/models/p2p_request.py:66`). The requirement types are Material, Service, Material + Service, Capital Equipment, Others (`backend/app/modules/p2p/models/p2p_request.py:144`). The item types are `material`, `service`, `asset`, `consumable`, `tool_equipment` (`backend/app/modules/store/models/item.py:12`). The category "Others" is never offered on a new requisition (`backend/app/modules/p2p/purpose.py:174`).

The form shows a hint for each purpose except `customer_order`. For `department` the hint says that Purchase picks the cost centre on the PO (`frontend/src/app/dashboard/p2p/new/page.tsx:41`).

### What a purpose decides

- **Project type.** `project_type` is derived from the purpose: `new` for `development`, `existing` for every other purpose. Approval conditions are written on it, and an empty project type marks a requisition from before the manager-role matrix (`backend/app/modules/p2p/purpose.py:334`).
- **Item types.** On a new or draft requisition submitted with a purpose, each Item Master line must be of an item type the purpose buys. Only the five standard types are judged. An item with no type, or a type Store added, is left alone. The error is 422 "Line N (<code> <name>) is a <type> item, which isn't bought on a <purpose> requisition — pick an item of type: ..., or change the purpose." (`backend/app/modules/p2p/purpose.py:258`, `backend/app/modules/p2p/routes/p2p_requests.py:839`).
- **Line project mode.** The mode `inherit` marks every line "Project", tied to the project of the header. The mode `inhouse` marks every line "Inhouse" and clears the project unit. A vehicle or lot that an older requisition's line already carries is kept (`backend/app/modules/p2p/purpose.py:116`, `backend/app/modules/p2p/purpose.py:312`, `backend/app/modules/p2p/routes/p2p_requests.py:819`).
- **Header checks on submit.** `header_problems` answers 400 with the messages joined. The texts are: "Choose the purpose of this requisition — project, service, new development, department OPEX, asset / capital purchase or store stock requirement." when no purpose is given; "A <purpose> requisition can't be charged to a <kind>charge it to: ..." for a kind the purpose does not take; "A <purpose> requisition isn't charged to anything when it is bought ... Set Charged To back to blank, or pick another purpose." when a purpose with no charge kinds gets one; and "Pick the machine project this requisition is for." when a Project or Service requisition has no project label (`backend/app/modules/p2p/purpose.py:350`, `backend/app/modules/p2p/routes/p2p_requests.py:846`).
- **Charged To is not required today.** The switch `CHARGE_ON_PR` is `False` ("Charged To is hidden on the requisition form for now"). A blank charge is accepted for every purpose, including `development` and `capital`, whose rules mark Charged To as required (`backend/app/modules/p2p/purpose.py:344`, `backend/app/modules/p2p/purpose.py:347`, `backend/app/modules/p2p/purpose.py:362`).
- **The form asks more than the server.** The web form requires a typed project for `customer_order` and `machine_project`, a Project Head for those two purposes, and an R&D project for `development`. The server requires only a project label for the first two (`frontend/src/app/dashboard/p2p/new/page.tsx:511`, `frontend/src/app/dashboard/p2p/new/page.tsx:512`, `frontend/src/app/dashboard/p2p/new/page.tsx:513`, `backend/app/modules/p2p/purpose.py:376`).
- **Draft submit.** A draft is checked again when submitted, including a closed or handed-over R&D project (`backend/app/modules/p2p/routes/p2p_requests.py:2088`, `backend/app/modules/p2p/routes/p2p_requests.py:2094`).
- **Approval conditions.** For a requisition with the category `ITM`, approval conditions on Category see the default category of its purpose (`backend/app/modules/p2p/approvals.py:144`).
- **Department OPEX on the PO.** Every new PO of a requisition takes the requisition's cost centre. For a `department` requisition with none, it takes the one active cost centre of the requester's department, if there is exactly one. Sending such a PO for approval without a cost centre or an internal order answers 400 "PO '<number>' is for department OPEX (...) but has no cost centre — pick the cost centre on the PO before sending it for approval. ..." (`backend/app/modules/p2p/purpose.py:383`, `backend/app/modules/p2p/purpose.py:408`).

### Role options for the purpose

A role's Visibility rule may offer only some purposes and priorities. `/p2p/requests/meta` returns every purpose with an `allowed` flag for the user, and the form lists the allowed ones. The server refuses the rest with 422 "Purpose '...' isn't available to your role — you can pick: .... Ask an admin to widen it in Organization › Role & Permissions › ... › Visibility." A requisition that is submitted with no purpose is also refused when the role limits Purpose: 422 "Pick a Purpose — your role allows: ...". On an edit only a changed value is checked (`backend/app/modules/p2p/routes/p2p_requests.py:594`, `backend/app/modules/p2p/routes/p2p_requests.py:603`, `backend/app/modules/p2p/routes/p2p_requests.py:733`, `backend/app/core/visibility.py:357`, `backend/app/core/visibility.py:371`, `backend/app/core/features/p2p.py:166`).

The import file has no Purpose column, so a role that limits Purpose cannot import (`backend/app/modules/p2p/routes/pr_transfer.py:140`).

## 4. Purpose rules (settings)

### What a rule holds

A rule has these fields (`backend/app/modules/p2p/purpose.py:121`):

| Field | Meaning |
|---|---|
| `categories`, `default_category`, `lock_category` | Categories offered, the pre-filled category, and whether it is fixed |
| `requirement_types`, `default_requirement_type`, `lock_requirement_type` | Requirement types offered, the pre-filled one, and whether it is fixed |
| `item_types` | Item types that may be bought |
| `charged_to_kinds`, `charged_required` | What the purchase may be charged to, and whether a charge is required |
| `line_project_mode` | `inherit` ("Every line is for the header's project") or `inhouse` ("Every line is Inhouse (no project)") |

How the defaults and the saved rule combine:

- The code defaults are in `purpose.py`. A saved rule is one row of `module_settings` per purpose, with the key `purpose_rules.<purpose>` and no branch. A rule that equals the default deletes the row, so later changes to the code defaults stay live (`backend/app/modules/p2p/purpose.py:90`, `backend/app/modules/p2p/routes/purpose_rules.py:133`, `backend/app/modules/p2p/routes/purpose_rules.py:125`).
- `resolve_purpose_rules` is the one place the form and the server validators read. A saved rule that no longer validates, for example a category retired in code, falls back to the default and does not break the form (`backend/app/modules/p2p/purpose.py:238`).
- A category or requirement type is fixed when exactly one option is offered, or when the lock is on and a default exists (`backend/app/modules/p2p/purpose.py:216`).

### Saving

| Rule | Source |
|---|---|
| Reading needs View on Procurement › Settings. Saving and resetting need Edit on Settings, held explicitly (an admin passes). Otherwise 403 "Only admins or users granted Settings → Edit in the Procurement permission matrix can change purpose rules — ask an admin." | `backend/app/modules/p2p/routes/purpose_rules.py:29`, `backend/app/modules/p2p/routes/purpose_rules.py:34`, `backend/app/modules/p2p/routes/purpose_rules.py:39`, `backend/app/core/settings_framework.py:515` |
| An unknown purpose answers 404 "'<purpose>' is not a purpose - use one of: ..." | `backend/app/modules/p2p/routes/purpose_rules.py:51` |
| A rule that fails validation answers 422 with the field, the rule and the fix | `backend/app/modules/p2p/routes/purpose_rules.py:120` |
| Two editors at once: 409 "Someone else changed these rules at the same moment — nothing was saved; reload the page and save again." | `backend/app/modules/p2p/routes/purpose_rules.py:105`, `backend/app/modules/p2p/routes/purpose_rules.py:143` |
| Every save and reset writes an audit entry on the `module_setting` with the old and new rule | `backend/app/modules/p2p/routes/purpose_rules.py:98`, `backend/app/modules/p2p/routes/purpose_rules.py:130`, `backend/app/modules/p2p/routes/purpose_rules.py:141` |
| `POST /p2p/purpose-rules/{purpose}/reset` deletes the saved row | `backend/app/modules/p2p/routes/purpose_rules.py:149` |

`validate_rules` refuses (422) an unknown rule field; a list that is not a list of text, repeats an option, or holds an invalid option; an empty list for categories, requirement types or item types ("pick at least one option for ...- with none, the requisition form could not be filled."); a default that is not among the options offered; a lock with no default when several options exist; "Charged To is marked required but no kind is allowed"; and a line project mode that is not `inherit` or `inhouse`. The categories exclude `OTH` and `ITM`. The Charged To kinds must be among those valid for the purpose (`backend/app/modules/p2p/purpose.py:144`, `backend/app/modules/p2p/purpose.py:98`, `backend/app/modules/p2p/purpose.py:174`).

The screen: the table lists the six purposes. The dialog asks to confirm a reset with "Reset to default?" and the text "<purpose> goes back to the standard rules of the portal. Requisitions already raised are not affected." (`backend/app/modules/p2p/routes/purpose_rules.py:56`, `frontend/src/components/p2p/PurposeRulesCard.tsx:266`).

### Which rules take effect, and where

| Rule | Where the server applies it | Source |
|---|---|---|
| Item types | On a new or draft requisition submitted with a purpose | `backend/app/modules/p2p/routes/p2p_requests.py:839` |
| Charged To kinds | `header_problems` on submit. A blank charge is still accepted (see above) | `backend/app/modules/p2p/purpose.py:361` |
| Line project mode | On create and edit, for every line | `backend/app/modules/p2p/routes/p2p_requests.py:819` |
| Categories offered, default and lock | Only when the caller sends a category other than `ITM` and the requisition is new or a draft | `backend/app/modules/p2p/routes/p2p_requests.py:839`, `backend/app/modules/p2p/routes/p2p_requests.py:850`, `backend/app/modules/p2p/routes/p2p_requests.py:852` |
| Requirement types offered, default and lock | Only when the caller sends a requirement type and the requisition is new or a draft. If none is sent, the purpose's default is stored without a check | `backend/app/modules/p2p/routes/p2p_requests.py:854`, `backend/app/modules/p2p/routes/p2p_requests.py:758` |

The web form sends no category and no requirement type (`frontend/src/app/dashboard/p2p/new/page.tsx:548`). For a requisition raised from the web form, the category and requirement type rules therefore do not stop anything. They matter for internal callers that send a category together with a purpose. The category (default of the purpose) is still what approval conditions see for `ITM` requisitions (`backend/app/modules/p2p/approvals.py:144`).

## 5. What a requisition is charged to (account assignment)

A requisition can be charged to one record. The charge is a real link, one of six kinds, and exactly one foreign key matches the kind (`backend/app/modules/p2p/account_assignment.py:25`, `backend/app/modules/p2p/account_assignment.py:33`).

| Kind (`account_assignment`) | Label | Linked record | Refused when its status is | Source |
|---|---|---|---|---|
| `sales_order` | Sales order | Sales order number | `cancelled`, `closed` | `backend/app/modules/p2p/account_assignment.py:26`, `backend/app/modules/p2p/account_assignment.py:35` |
| `cost_center` | Cost centre | Cost centre code and name | `inactive`, `closed` | `backend/app/modules/p2p/account_assignment.py:27`, `backend/app/modules/p2p/account_assignment.py:36` |
| `work_order` | Production work order | Work order number | `closed`, `cancelled` | `backend/app/modules/p2p/account_assignment.py:28`, `backend/app/modules/p2p/account_assignment.py:35` |
| `internal_order` | Internal order | Finance internal order | `closed`, `settled` | `backend/app/modules/p2p/account_assignment.py:29`, `backend/app/modules/p2p/account_assignment.py:35` |
| `order_project` | Project | Project Management project (the key is kept, the label is "Project") | `closed`, `cancelled` | `backend/app/modules/p2p/account_assignment.py:30`, `backend/app/modules/p2p/account_assignment.py:36` |
| `rnd_project` | R&D project | R&D project that is not deleted | `cancelled`, `closed`, `handover`, or a project that was handed over | `backend/app/modules/p2p/account_assignment.py:31`, `backend/app/modules/p2p/account_assignment.py:37`, `backend/app/modules/p2p/account_assignment.py:97` |

`resolve` checks a payload and raises a text with the fix (`backend/app/modules/p2p/account_assignment.py:68`). The route turns it into 422 (`backend/app/modules/p2p/routes/p2p_requests.py:264`).

- A linked record without a kind: "Pick the account assignment (sales order, project, R&D project, cost centre, work order or internal order) for the record you linked." (`backend/app/modules/p2p/account_assignment.py:74`).
- A kind that is not one of the six: "Account assignment must be one of: ..." (`backend/app/modules/p2p/account_assignment.py:80`).
- A second record next to the first: "A requisition charged to a <kind> can't also carry ...— keep one account assignment." A sales order may carry its derived project, and an R&D project its derived internal order (`backend/app/modules/p2p/account_assignment.py:86`).
- No record picked, or one that no longer exists: "Pick the <kind> this requisition is charged to." and "The <kind> picked no longer exists — pick it again." (`backend/app/modules/p2p/account_assignment.py:93`, `backend/app/modules/p2p/account_assignment.py:96`).
- A closed record: "<Kind> <label> is <status>— nothing more can be charged to it. Pick an open one." For an R&D project the text names the R&D head (`backend/app/modules/p2p/account_assignment.py:101`, `backend/app/modules/p2p/account_assignment.py:105`).

When the charge is applied (`backend/app/modules/p2p/account_assignment.py:111`):

- A sales order that has a project also fills `order_project_id`. The lines then take the project (`backend/app/modules/p2p/account_assignment.py:117`).
- An R&D project opens or reuses Finance's internal order for it, and fills `internal_order_id` (`backend/app/modules/p2p/account_assignment.py:121`).
- A blank project label is filled with the label of the linked record (`backend/app/modules/p2p/account_assignment.py:126`). Older free-text labels are not converted to links (`backend/app/modules/p2p/account_assignment.py:17`).
- An internal order flows onto a PO that is drafted without one (`backend/app/modules/p2p/routes/rfq.py:1075`).

`GET /p2p/account-assignment/options?kind=...&search=...` lists open records for a picker, at most 50. It needs app access to `p2p` only, so a requester needs no access to Sales, Production or Finance. An unknown kind answers 422 (`backend/app/modules/p2p/routes/account_assignment.py:15`, `backend/app/modules/p2p/account_assignment.py:147`).

**Where the form uses it.** The form hides Charged To. It asks for a typed project for Project and Service, and an open R&D project for New development (`frontend/src/app/dashboard/p2p/new/page.tsx:229`, `frontend/src/app/dashboard/p2p/new/page.tsx:697`, `frontend/src/app/dashboard/p2p/new/page.tsx:725`). An older requisition keeps its charge when edited (`frontend/src/app/dashboard/p2p/new/page.tsx:363`).

**Project Head.** For the purposes `customer_order` and `machine_project` the form picks a Project Head from the user directory, with users marked as Project head listed first. The server stores the head and the name, and clears them for any other purpose. The workflow stage "Project head" (Person named on the record, field `project_head_id`) sends the approval to that person (`backend/app/modules/p2p/routes/p2p_requests.py:768`, `backend/app/modules/p2p/routes/p2p_requests.py:771`, `frontend/src/app/dashboard/p2p/new/page.tsx:222`).

**Project link of lines.** A Project line of a requisition with a project in scope is tied to that project. The unit (vehicle or lot) is filled when it can be derived from the work order or from the only live unit of the project. A line that is Inhouse never carries a project. A line that names a unit while Inhouse, or while the requisition is charged to a cost centre, internal order or R&D project, is refused with 422 (`backend/app/modules/p2p/order_project_links.py:83`, `backend/app/modules/p2p/order_project_links.py:104`, `backend/app/modules/p2p/order_project_links.py:108`).

## 6. Buyers

### What the code does today

Buyer by category is switched off in code. The constant `BUYER_BY_CATEGORY_ENABLED` is `False`, and `resolve_line_buyer_id` returns `None` while it is off. A requisition line is saved with no buyer, and Purchase assigns it by hand. The "Default buyer" and "Buyer for each item type" settings were removed: `default_buyer_id` and `resolve_auto_buyer_id` always return `None` (`backend/app/modules/p2p/models/p2p_request.py:90`, `backend/app/modules/p2p/models/p2p_request.py:97`, `backend/app/modules/p2p/models/p2p_request.py:104`, `backend/app/modules/p2p/models/p2p_request.py:107`, `backend/app/modules/p2p/models/p2p_request.py:120`). The settings screen hides the Buyer responsibility card with the same switch, and its comment says to turn both on together (`frontend/src/app/dashboard/p2p/settings/page.tsx:11`, `frontend/src/app/dashboard/p2p/settings/page.tsx:13`).

So a requisition raised from the form has no main buyer and no line buyer. Requisitions raised from a Service Request or from a maintenance work order use the same resolver and get no buyer either (`backend/app/modules/erp/routes/service_requests.py:1658`, `backend/app/modules/maintenance/routes/wo_procurement.py:161`). The buyer of a line is `effective_buyer_id`: the line's own buyer, else the main buyer of the requisition (`backend/app/modules/p2p/po_split.py:59`).

### How a line gets a buyer now

| Way | Who | Source |
|---|---|---|
| The buyer puts the line on their own RFQ. A line with no buyer is claimed by the buyer who ticks it, or by the Purchase head. Anyone else sees "'<item>' has no buyer yet. A buyer takes it by ticking it on their RFQ." | A buyer (Purchase Desk and Create on R.F.Q.), or All buyers' lines (Edit), or an admin | `backend/app/modules/p2p/routes/rfq.py:327`, `backend/app/modules/p2p/po_split.py:98` |
| The Purchase head moves the line, including an unassigned one ("Move to another buyer") | All buyers' lines (Edit) and the Buyer feature | `backend/app/modules/p2p/routes/pr_lines.py:155` |
| The main buyer of an approved requisition is assigned by `POST /p2p/requests/{id}/assign-buyer`. The web client defines this call and no screen uses it | Edit and the Buyer feature (Edit) | `backend/app/modules/p2p/routes/p2p_requests.py:1698`, `frontend/src/lib/api.ts:1325` |

Buyer status for these rules is `is_purchaser`: the Purchase Desk grant and Create on R.F.Q. together. A module wildcard never grants the desk, so a role with all of Procurement does not make its holder a buyer (`backend/app/modules/p2p/po_split.py:76`).

### Move a line to another buyer

`POST /p2p/requests/{id}/lines/{item_id}/reassign-buyer` hands the not-yet-ordered quantity of one line to another buyer. Quantity already on a PO stays with that PO's buyer (`backend/app/modules/p2p/routes/pr_lines.py:155`).

1. The user needs Edit on Purchase Requisitions and Edit on the Buyer feature (`backend/app/modules/p2p/routes/pr_lines.py:166`, `backend/app/modules/p2p/routes/pr_lines.py:167`).
2. Only an admin or a holder of All buyers' lines (Edit) may move a line. Otherwise 403 "Moving a line from one buyer to another is for the Purchase head. ..." (`backend/app/modules/p2p/routes/pr_lines.py:170`, `backend/app/modules/p2p/po_split.py:65`).
3. The requisition must be with procurement, else 409. No buyer picked answers 422 "Pick the buyer who should take this line over ...". The reason needs at least 5 characters, else 422 (`backend/app/modules/p2p/routes/pr_lines.py:177`, `backend/app/modules/p2p/routes/pr_lines.py:178`, `backend/app/modules/p2p/routes/pr_lines.py:180`).
4. The new buyer must be an active user (404), and must not be the requester (422 "The requester can't be the buyer of their own requisition ..."). The new buyer needs View on Purchase Requisitions and either the Purchase Desk or the My Lines feature, else 409 (`backend/app/modules/p2p/routes/pr_lines.py:181`, `backend/app/modules/p2p/routes/pr_lines.py:184`, `backend/app/modules/p2p/routes/pr_lines.py:188`).
5. The role's "Assign buyer to" rule must allow the new buyer, else 403 "Your role doesn't let you assign this to <name>. ..." (`backend/app/modules/p2p/routes/pr_lines.py:196`, `backend/app/core/assignee_rules.py:147`, `backend/app/modules/p2p/routes/p2p_requests.py:73`).
6. The requisition row is locked. The same buyer answers 409. A line with nothing left to order answers 409 "All N ... of '<item>' are ... There is nothing left to reassign. Quantity on a PO stays with that PO's buyer." (`backend/app/modules/p2p/routes/pr_lines.py:198`, `backend/app/modules/p2p/routes/pr_lines.py:202`, `backend/app/modules/p2p/routes/pr_lines.py:205`).
7. A vendor of the old buyer's RFQ that is already sent to Accounts keeps its awards, and the move is refused until the buyer asks to reopen (`backend/app/modules/p2p/routes/pr_lines.py:219`).
8. The line takes the new buyer. The old buyer's RFQ line is withdrawn with the reason and kept as history. Awards of that line that have no PO yet are cleared, with an audit entry `award_cleared` for each. The audit entry `line_buyer_reassigned` names the quantity moved. The requisition status is rolled up again (`backend/app/modules/p2p/routes/pr_lines.py:232`, `backend/app/modules/p2p/routes/pr_lines.py:236`, `backend/app/modules/p2p/routes/pr_lines.py:258`, `backend/app/modules/p2p/routes/pr_lines.py:263`, `backend/app/modules/p2p/routes/pr_lines.py:269`).
9. The old buyer, the new buyer and the requester each get a bell notice of type `p2p_line_buyer_reassigned` (never Teams) (`backend/app/modules/p2p/routes/pr_lines.py:276`, `backend/app/core/events/direct_supply_finance.py:67`).

### Assign the main buyer

`POST /p2p/requests/{id}/assign-buyer` (`backend/app/modules/p2p/routes/p2p_requests.py:1698`):

- Needs Edit on Purchase Requisitions and Edit on the Buyer feature, and the requisition inside the Edit data scope: 403 "<number> is outside your Edit scope, so you can't assign its buyer. ..." (`backend/app/modules/p2p/routes/p2p_requests.py:1706`, `backend/app/modules/p2p/routes/p2p_requests.py:1707`, `backend/app/modules/p2p/routes/p2p_requests.py:1709`).
- The requisition must be with procurement (approved up to received), else 409 "A buyer can only be assigned while the PR is with procurement —... To move one line to another buyer use 'Move to another buyer' on that line." (`backend/app/modules/p2p/routes/p2p_requests.py:1712`).
- The buyer must exist (404 "Buyer not found") and be active (409). A change of buyer is checked against the role's "Assign buyer to" rule (403) (`backend/app/modules/p2p/routes/p2p_requests.py:1715`, `backend/app/modules/p2p/routes/p2p_requests.py:1718`, `backend/app/modules/p2p/routes/p2p_requests.py:1721`).
- The assignment date defaults to today. Every line with no buyer takes the new main buyer. The audit entry is `buyer_assigned`. The buyer gets the direct notice "Assigned as Buyer" (type `p2p_request_buyer_assigned`, bell and Teams), and the role event `buyer_assigned` goes to the followers (`backend/app/modules/p2p/routes/p2p_requests.py:1725`, `backend/app/modules/p2p/routes/p2p_requests.py:1726`, `backend/app/modules/p2p/routes/p2p_requests.py:1729`, `backend/app/modules/p2p/routes/p2p_requests.py:1732`, `backend/app/modules/p2p/notify.py:111`).

### Buyer responsibility (category to buyer)

This is the rule behind buyer by category. One category has one buyer. One buyer may own many categories. Only top-level Item Master categories (no parent) take a buyer (`backend/app/modules/p2p/buyer_responsibility.py:1`).

- **Storage.** One `module_settings` row, module `p2p`, key `buyer_responsibility`, value `{"<category_id>": user_id}` (`backend/app/modules/p2p/buyer_responsibility.py:25`, `backend/app/modules/p2p/buyer_responsibility.py:42`).
- **Who can be a buyer.** An active user with access to the app `p2p` or `purchase` (`backend/app/modules/p2p/buyer_responsibility.py:26`, `backend/app/modules/p2p/buyer_responsibility.py:64`, `backend/app/modules/p2p/buyer_responsibility.py:68`).
- **Resolution.** The item's category text is matched to a top-level active category by name or code, case-insensitive. A category of the item's own type wins, then one for every type, then any. The result is the owner of that category when the owner is active, else nobody. This runs only when buyer by category is enabled (`backend/app/modules/p2p/buyer_responsibility.py:102`, `backend/app/modules/p2p/buyer_responsibility.py:121`, `backend/app/modules/p2p/models/p2p_request.py:120`).
- **When it is applied.** A new line, or a line whose item changed, on a requisition with the category `ITM` (`backend/app/modules/p2p/routes/p2p_requests.py:883`).
- **Routes.** `GET /p2p/buyer-responsibility` needs View on Settings. `PUT` needs Edit on Settings, held explicitly, else 403 "Only admins or users granted Settings → Edit in the Procurement permission matrix can change buyer responsibility - ask an admin." (`backend/app/modules/p2p/routes/buyer_responsibility.py:20`, `backend/app/modules/p2p/routes/buyer_responsibility.py:25`, `backend/app/modules/p2p/routes/buyer_responsibility.py:30`, `backend/app/modules/p2p/routes/buyer_responsibility.py:36`, `backend/app/modules/p2p/routes/buyer_responsibility.py:41`). The routes work while the card is hidden.
- **Save.** The body is `{"buyers": [{"user_id", "category_ids"}]}`. A save that fails validation answers 422 with the reason and the fix. A save made on an older map answers 409 "Someone else just changed buyer responsibility — reload and make your change again." The editor sends the version of the map it loaded (`backend/app/modules/p2p/buyer_responsibility.py:154`, `backend/app/modules/p2p/buyer_responsibility.py:265`, `backend/app/modules/p2p/routes/buyer_responsibility.py:44`).
- **Validation texts.** A buyer row with no `user_id`; a user that does not exist; "<name> is deactivated — pick an active buyer, or reactivate them in Users first."; "<name> has no access to Procurement or Purchase — pick a buyer who does, or give them the module in Users first."; a category that does not exist; "<category> (<code>) is a sub-category — a buyer is picked for the main category above it. Remove it from <name>."; an inactive category; and a category given to two buyers: "<category> is with both <a> and <b>— keep it with one buyer." (`backend/app/modules/p2p/buyer_responsibility.py:233`, `backend/app/modules/p2p/buyer_responsibility.py:235`, `backend/app/modules/p2p/buyer_responsibility.py:250`, `backend/app/modules/p2p/buyer_responsibility.py:256`).
- **Audit.** Every change writes an audit entry "Buyer responsibility changed: ..." on the setting (`backend/app/modules/p2p/buyer_responsibility.py:300`).
- **Other use.** The HR exit checklist lists the categories a leaving person owns (`backend/app/modules/p2p/buyer_responsibility.py:137`, `backend/app/modules/hr/services/lifecycle.py:422`).
- **Where the map is not used.** The payload marks categories with no buyer. While buyer by category is on, such a line is saved without a buyer and the requisition is never blocked (`backend/app/modules/p2p/buyer_responsibility.py:175`, `backend/app/modules/p2p/models/p2p_request.py:115`).

## 7. Purchase Desk and default access

### Purchase Desk

The permission `p2p:purchase_desk:view` is labelled "Purchase Desk (buyer — sees and works every requisition, not only own / assigned)" (`backend/app/core/permission_registry.py:111`, `backend/app/core/permission_registry.py:421`).

- **It is a data-scope right only.** It never gates a tab, page or button. Those follow their own tab and feature ticks. The role's data access still applies on top (`backend/app/modules/p2p/routes/p2p_requests.py:200`, `backend/app/modules/p2p/routes/p2p_requests.py:1196`).
- **Explicit tick only.** A module wildcard (`p2p:*:*`) never grants it. Only a tick on a role, or an extra grant, does (`backend/app/core/permission_registry.py:419`, `backend/app/core/permission_registry.py:423`).
- **It gives the internal app `purchase`.** Holding the grant adds `purchase` to the user's apps. An admin has every app (`backend/app/modules/main/models/user.py:10`, `backend/app/modules/main/models/user.py:188`, `backend/app/modules/main/models/user.py:197`).
- **What it changes.** The holder sees and works every requisition the data scope allows, not only own and assigned ones. The holder may act on someone else's requisition (cancel, submit, attachments, edit, reject once approved), sees the PO commercials of every requisition, and may be picked as a buyer (`backend/app/modules/p2p/routes/p2p_requests.py:207`, `backend/app/modules/p2p/routes/p2p_requests.py:214`, `backend/app/modules/p2p/routes/p2p_requests.py:416`, `backend/app/modules/p2p/routes/pr_lines.py:188`).
- **Buyer status.** A buyer holds the Purchase Desk and Create on R.F.Q. A buyer sees all lines like the Purchase head, and may claim an unassigned line. Working another buyer's line, awarding, uploading a PO, reassigning and short-closing it stay with All buyers' lines (Edit) (`backend/app/modules/p2p/po_split.py:65`, `backend/app/modules/p2p/po_split.py:76`, `backend/app/modules/p2p/po_split.py:86`, `backend/app/modules/p2p/po_split.py:98`).
- **Old grants.** The grants of the old Purchase Team module alias to the desk, and a user of the old `purchase` app keeps the desk grant (`backend/app/core/permission_registry.py:419`, `backend/app/core/permission_registry.py:885`).

### Accounts desk access to requisitions

People who make the PO in Accounts hold Create on Procurement › Purchase Orders (`is_po_maker`). They may read, never change, a requisition once an RFQ of it was sent to Accounts, and every PO that Accounts uploaded, through a GET request only (`backend/app/modules/p2p/access.py:57`, `backend/app/modules/p2p/access.py:63`, `backend/app/modules/p2p/access.py:119`, `backend/app/modules/p2p/access.py:129`). The Accounts routes under `/p2p/po-desk` are guarded by the tick on Purchase Orders: View, Create or Edit (`backend/app/modules/p2p/routes/po_desk.py:45`, `backend/app/modules/p2p/routes/po_desk.py:50`). The papers the buyer shared with Accounts open only for those with the Purchase Orders feature "Vendor papers sent to Accounts" (`backend/app/modules/p2p/routes/po_desk.py:89`, `backend/app/core/features/p2p.py:100`).

### Default Procurement roles (code defaults)

`default_access.py` holds the roles and workflows that migration `e8b4c2d6f1a3` applies once, so a new database starts with a working setup. After that the administrator changes everything in Organization (`backend/app/modules/p2p/default_access.py:1`, `backend/alembic/versions/e8b4c2d6f1a3_default_procurement_roles_workflows.py:20`). The four roles overwrite only the Procurement ticks and the Procurement scope of an existing role of the same name. Other modules' ticks are kept (`backend/app/modules/p2p/default_access.py:178`).

| Role | Description in code | Procurement data scope | Purchase Requisitions ticks | Source |
|---|---|---|---|---|
| PR Requester ("Everyone" role; the role first named "purchase user" is renamed to it) | Every employee: raise and track own requisitions | assigned | Tab: view, create, edit, submit, cancel. Features: my_requisitions, approvals, fulfilment (view), attachments (view, create), history (view) | `backend/app/modules/p2p/default_access.py:44`, `backend/app/modules/p2p/default_access.py:119`, `backend/app/modules/p2p/default_access.py:127` |
| Procurement - Approver | Department heads, project heads and partners | assigned | Tab: view. Features: approvals, my_requisitions, purchase_order, fulfilment, attachments, history, prices (view). Also view on R.F.Q. (with vendor quotes, comparison and prices) and on Purchase Orders (with PO document, prices, history and amendments) | `backend/app/modules/p2p/default_access.py:53`, `backend/app/modules/p2p/default_access.py:62`, `backend/app/modules/p2p/default_access.py:63`, `backend/app/modules/p2p/default_access.py:69`, `backend/app/modules/p2p/default_access.py:70`, `backend/app/modules/p2p/default_access.py:120` |
| Purchaser | Buyers | organization | Purchase Desk view. Tab: view, edit. Features: my_requisitions, all_requisitions, approvals, purchase_order, my_lines, history, prices (view), fulfilment (view, create, edit), attachments (view, create). Also R.F.Q. create, edit and export, vendors, M.I.S, and view, export and print on Purchase Orders | `backend/app/modules/p2p/default_access.py:73`, `backend/app/modules/p2p/default_access.py:122` |
| Purchase Head | Purchaser plus every buyer's lines | organization | All Purchaser ticks, plus all_lines (view, edit), buyer (view, edit), close (view, edit), and cancel on Purchase Orders and amendments | `backend/app/modules/p2p/default_access.py:108`, `backend/app/modules/p2p/default_access.py:123` |

Members are added from data, never from names: Approver = every department head and every Partner, except Purchase Heads; Purchase Head = the head or heads of the department named "Purchase" and users flagged as Purchase head; Purchaser = members of the "Purchase" department who are not a Purchase Head. Existing members are never removed. Admins are not added (`backend/app/modules/p2p/default_access.py:15`, `backend/app/modules/p2p/default_access.py:190`, `backend/app/modules/p2p/default_access.py:219`).

The Purchaser role holds Create on the Stock check & issue feature. Issuing from stock still needs the Store Manager picked on the requisition, or an admin (see [requisitions.md](requisitions.md)).

The default workflows, applied by the same migration with the workflow set active and permission checks off (`backend/app/modules/p2p/default_access.py:131`, `backend/app/modules/p2p/default_access.py:138`, `backend/app/modules/p2p/default_access.py:143`, `backend/app/modules/p2p/default_access.py:203`):

| Workflow | Stages | Self approval | Different person per stage |
|---|---|---|---|
| `p2p.purchase_requisition` | 1 Department head (skipped when none); 2 Project head picked on the requisition (skipped when none); 3 Purchase team, holders of `p2p:purchase_desk:view`, any one approves | no | no |
| `p2p.purchase_order` | 1 Purchase head (holders of `p2p:purchase_requisitions.all_lines:edit`); 2 Project head (skipped when none); 3 Partner (final approval) | no | yes |

The Accounts role "Accounts - Purchase Orders" is created by a later migration only when no role of that name (or of its first name "PO Desk (Accounts)") exists. It has no members, the Procurement scope `assigned`, and these ticks on Purchase Orders: view, create, edit, submit; features documents (view), po_document (view, create), prices, history (view); also Store GRN view, R.F.Q. view with comparison and prices, and Vendors view with documents. The workflow `p2p.rfq_reopen` is created the same way when absent (`backend/app/modules/p2p/default_access.py:248`, `backend/app/modules/p2p/default_access.py:252`, `backend/app/modules/p2p/default_access.py:276`, `backend/alembic/versions/a5c7e9b1d3f6_rfq_handoff_po_desk.py:188`).

## 8. Who can do what

| Action | Permission | Data scope and record rule | Source |
|---|---|---|---|
| Read purpose rules | View on `p2p:settings` | none | `backend/app/modules/p2p/routes/purpose_rules.py:34` |
| Save or reset purpose rules | Edit on `p2p:settings`, held explicitly (admin passes) | none | `backend/app/modules/p2p/routes/purpose_rules.py:39`, `backend/app/core/settings_framework.py:515` |
| Read buyer responsibility | View on `p2p:settings` | none | `backend/app/modules/p2p/routes/buyer_responsibility.py:25` |
| Save buyer responsibility | Edit on `p2p:settings`, held explicitly | none | `backend/app/modules/p2p/routes/buyer_responsibility.py:30` |
| Pick a purpose on the form | Create on `p2p:purchase_requisitions` and the role's Visibility | the purposes the role allows | `backend/app/modules/p2p/routes/p2p_requests.py:661`, `backend/app/modules/p2p/routes/p2p_requests.py:733` |
| Load the form options | View on Purchase Requisitions or on Purchase Orders | none | `backend/app/modules/p2p/routes/p2p_requests.py:587`, `backend/app/modules/p2p/routes/p2p_requests.py:163` |
| List records for the charge picker | App access `p2p` | none | `backend/app/modules/p2p/routes/account_assignment.py:17` |
| Assign the main buyer | Edit on Purchase Requisitions and `p2p:purchase_requisitions.buyer:edit` | Edit data scope; the role's "Assign buyer to" rule | `backend/app/modules/p2p/routes/p2p_requests.py:1706`, `backend/app/modules/p2p/routes/p2p_requests.py:1707` |
| Move a line to another buyer | Edit and `p2p:purchase_requisitions.buyer:edit` | Admin or `p2p:purchase_requisitions.all_lines:edit`; the role's "Assign buyer to" rule | `backend/app/modules/p2p/routes/pr_lines.py:166`, `backend/app/modules/p2p/routes/pr_lines.py:170` |
| Claim an unassigned line on an RFQ | Create on R.F.Q. | Purchase Desk, or All buyers' lines (Edit) | `backend/app/modules/p2p/po_split.py:98` |
| Grant the Purchase Desk | Role & Permissions in Organization | explicit tick only | `backend/app/core/permission_registry.py:423` |

The rule "Assign buyer to" is a picker registered for Purchase Requisitions › Buyer. A role may list the users it may assign (`backend/app/core/features/p2p.py:122`, `backend/app/core/assignee_rules.py:147`).

## 9. Approvals

The purpose and the Project Head feed the PR approval: stage conditions can test the purpose, the project type, the category and the Project Head picked on the requisition (`backend/app/modules/p2p/approvals.py:98`, `backend/app/modules/p2p/approvals.py:121`). The approval itself is described in [requisitions.md](requisitions.md). Changes to purpose rules and buyer responsibility have no approval and are audited (`backend/app/modules/p2p/routes/purpose_rules.py:98`, `backend/app/modules/p2p/buyer_responsibility.py:300`).

## 10. Numbering and generated documents

This area has no numbered documents. Rule changes are written to the audit log as entries on the entity type `module_setting` (`backend/app/modules/p2p/routes/purpose_rules.py:99`, `backend/app/modules/p2p/buyer_responsibility.py:301`).

## 11. Links to other modules

| Module | What | Source |
|---|---|---|
| Store | Item Master items, item types and top-level categories feed the item type rule and the buyer map | `backend/app/modules/p2p/purpose.py:263`, `backend/app/modules/p2p/buyer_responsibility.py:22` |
| R&D | A New development requisition is charged to an open R&D project. Finance's internal order for it is opened on first use | `backend/app/modules/p2p/account_assignment.py:121`, `backend/app/modules/p2p/account_assignment.py:180` |
| Finance | Internal orders and cost centres as charges. A department PO needs a cost centre or an internal order | `backend/app/modules/p2p/account_assignment.py:188`, `backend/app/modules/p2p/purpose.py:408` |
| Sales, Production | A sales order or a production work order as a charge | `backend/app/modules/p2p/account_assignment.py:152`, `backend/app/modules/p2p/account_assignment.py:166` |
| Projects | A project as a charge, and the project link of the lines | `backend/app/modules/p2p/account_assignment.py:174`, `backend/app/modules/p2p/order_project_links.py:83` |
| HR | The exit checklist lists a person's buyer duties | `backend/app/modules/hr/services/lifecycle.py:422` |
| Organization | Role & Permissions (scopes, Visibility, assign-to rules, the desk), the approval engine, cost centres | `backend/app/core/permission_registry.py:98`, `backend/app/core/assignee_rules.py:147` |

## 12. Rules and limits

- Purpose rules and buyer responsibility are stored as `module_settings` rows without a branch, so they are company-wide (`backend/app/modules/p2p/routes/purpose_rules.py:46`, `backend/app/modules/p2p/buyer_responsibility.py:43`).
- The purpose of a requisition cannot be empty on submit, and must be one of the six values (`backend/app/modules/p2p/routes/p2p_requests.py:812`, `backend/app/modules/p2p/purpose.py:354`).
- A requisition raised before purposes existed keeps an empty purpose and the older project rules: project label and project type are required on submit (`backend/app/modules/p2p/routes/p2p_requests.py:857`, `backend/app/modules/p2p/purpose.py:19`).
- A saved purpose rule that fails validation falls back to the default on read (`backend/app/modules/p2p/purpose.py:247`).
- Only a new requisition or a draft is held to the item type rule. A requisition already submitted is not re-judged (`backend/app/modules/p2p/routes/p2p_requests.py:989`).

## 13. Not built or switched off

- **Buyer by category is off.** `BUYER_BY_CATEGORY_ENABLED` is `False` and the card is hidden (`backend/app/modules/p2p/models/p2p_request.py:107`, `frontend/src/app/dashboard/p2p/settings/page.tsx:13`).
- **Default buyer and buyer per item type are removed.** Their old settings rows are no longer read (`backend/app/modules/p2p/settings.py:55`, `backend/app/modules/p2p/models/p2p_request.py:90`).
- **Charged To is not enforced.** `CHARGE_ON_PR` is `False` (`backend/app/modules/p2p/purpose.py:347`).
- **The main-buyer assignment has no screen.** The API method exists in the web client and no page calls it (`frontend/src/lib/api.ts:1325`).
- **The category and requirement type rules do not bite on the web form.** The form sends neither (section 4).

## Open questions

- Whether the four default roles and the two default workflows exist on the live database, and how an administrator has changed them since, cannot be read from the code. The migration applies them once (`backend/app/modules/p2p/default_access.py:1`).
- Buyer by category is off for now by the comment "Set True to bring back ... routing" (`backend/app/modules/p2p/models/p2p_request.py:104`). Whether and when it returns is an owner decision. The map saved in the setting is not read while it is off.
- The server enforces Charged To only through `header_problems`, and the `CHARGE_ON_PR` switch makes a blank charge valid. The rules of `development` and `capital` still say "required" in the Purpose rules screen (`frontend/src/components/p2p/PurposeRulesCard.tsx:164`, `backend/app/modules/p2p/purpose.py:362`). Whether the screen should say so while the form hides the field is not stated in the code.
- A Purchaser holds Create on the Stock check & issue feature by default, but issuing needs the Store Manager picked on the requisition or an admin (`backend/app/modules/p2p/default_access.py:80`, `backend/app/modules/p2p/routes/p2p_requests.py:1887`). See [requisitions.md](requisitions.md) for how that Store Manager is set.
