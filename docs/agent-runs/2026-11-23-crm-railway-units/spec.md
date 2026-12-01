# SPEC: CRM Railway zones with units, Region, merge + cleanup, Railways view

Source: ba-agent 2026-11-23, accepted by the Manager with the open-point decisions at the end (M1-M6).
Decisions D1-D6 in requirement.md are final.

## 1. Scope
In: units on any organization; seeded zone/division master; "Set as zone organization"; "+ Add zone
divisions from master"; optional unit on Inquiry, Tender, Contact (zone/division text derived by the
SERVER from the unit); one "Customer / Railway unit" lookup on Inquiry and Tender forms; Region on
domestic organizations (back-filled from N/S/E/W/C/NE); merge A into B (plain or as a unit of B) with
preview, reason, audit, merge log; Cleanup screen with suggestions, per-row Apply / Ignore; Railways tree
view with clickable counts and "+ Inquiry"; duplicate-name warning on New Organization.
Out: region-wise BD auto-assignment; auto-creating zone orgs in production; master maintenance screen;
unit on Sales Order / Machine / Quotation; unit columns in bulk import (export gains Region + Unit);
mobile app changes (API additive); R&D calculators.

## 2. Permissions (no new module, no new CrmNav tab)
| Screen / action | Permission |
|---|---|
| Railways view | organizations View; counts only with inquiries_tenders View, counted inside data scope; machine count needs Projects/Machines view |
| "+ Inquiry" on a row | inquiries_tenders Create |
| Units tab | organizations View + new feature `units` (subtab, inherits tab action until customised, like `contacts` in core/features/crm.py) |
| Add/edit/deactivate/reactivate/delete-unused unit, Set as zone org, Add divisions from master | feature `units` create/edit/delete + organizations Edit data scope (ensure_can_change) |
| Region on form/list | organizations Create/Edit; list column `region` in visibility table |
| Lookup | any CRM user (like picker=true; not scope-narrowed; returns name, code, city, zone only) |
| Merge | organizations Edit AND Delete AND both orgs inside the user's Edit scope. Admin no exception. |
| Cleanup view / Ignore | organizations Edit |
| Cleanup Apply | same rule as underlying action (unit/merge = Edit+Delete; zone org = units create; delete = existing delete rules; person->contact also Contacts create) |
| Contact unit field | Contacts feature create/edit |
Registry additions by Manager: feature `units` under crm/organizations; visibility sections `detail_units`,
`units_form`; table column `region`; crmPreviewSamples.ts. Merge is not an approval flow.

## 3. Data
### crm_org_units
id; org_id FK; unit_type CHECK in (Headquarters, Division, Workshop, Production Unit, Depot / Shed, Project
site, Office); name 150 (unique per org_id + unit_type + lower(name)); code 30 (unique per org when set);
city; state; is_active default true; master_division_id FK crm_railway_divisions nullable;
created_by_id, created_at, updated_at. At most one ACTIVE Headquarters per org.
### Masters (seed, D6)
crm_railway_zones: id, code unique, name, hq_city, sort_order, is_active (18 rows, zones.md).
crm_railway_divisions: id, zone_id FK, name (short "Agra"), is_active; unique (zone_id, lower(name)).
Zone names = existing RAILWAY_ZONES spelling for the 16 known ones ("Metro Railway Kolkata",
"Northeast Frontier Railway"); new: South East Central Railway, South Coast Railway. Never deleted.
### Columns
- crm_organizations.region (North/South/East/West/Central/North-East, nullable; cleared when scope ->
  International)
- crm_organizations.zone_master_id FK crm_railway_zones, unique among live orgs (this org IS the zone)
- crm_organizations.merged_into_id FK self, merged_at, merged_by_id (row stays is_deleted = true)
- crm_inquiries.unit_id, crm_tenders.unit_id, crm_org_contacts.unit_id FK crm_org_units ON DELETE RESTRICT
- crm_org_merge_log: id, source_org_id, target_org_id, unit_id, reason, performed_by_id, performed_at,
  manifest JSONB {table: [ids moved/skipped]}, filled_fields JSONB
- crm_org_cleanup_ignore: org_id, kind, user_id, at
Old text columns stay (D4).
### Server-derived text when unit_id is set
zone text = zone name of the unit's organization. Inquiry: division = unit name (Headquarters -> empty).
Tender: Division -> division; Workshop / Production Unit / Depot / Shed -> workshop; HQ/Project site/Office
-> neither. Empty unit_id keeps typed text.
### Back-fill
Seed masters idempotently. region from railway_zone letters N,S,E,W,C,NE (trim, case-insensitive) and
clear railway_zone for those only; downgrade restores letters. No unit_id back-fill. RAILWAY_ZONES
constant gains SECR + SCoR.

## 4. Flows
(a) Inquiry/Tender "Customer / Railway unit": one search (2+ chars, debounced) -> GET
/crm/organizations/lookup?q=. Matches org name/code, unit name/code/city, zone name/code, ignoring case and
Division/Div/Dn. Units first ("Agra Division · North Central Railway", sub-line type+city+code), then orgs.
Max 20. No inactive units, merged or deleted orgs. Pick sets org_id + unit_id. Contacts grouped "This unit",
"Whole organization", "Other units"; exactly one unit contact -> preselected. Zone org without unit allowed
with hint. Edit shows inactive saved unit "(inactive)". Changing org clears unit + contact. Legacy Railway
Zone Select + Division text only when no unit picked and org has no units. "+ Inquiry" from Railways passes
signed refs (recordPath/useRecordId). useFormDraft stores unit_id. Existing duplicate/contact gating kept.
Replace the load-all org picker with the lookup.
(b) Organization detail Units tab (after Contacts): table code asc then name; Code, Name, Type, City/State,
Inquiries, Tenders (clickable), Active; FilterMenu Active/Inactive. "+ Add unit" icon button -> FormSheet
(Type, Name, Code, City, State). Row: Edit, Deactivate/Reactivate, Delete only when unused. Zone controls
(org_type Railway / Govt Department or already zone): "Set as railway zone organization" (Select of unlinked
zones) or badge "Railway zone: X" + "+ Add zone divisions from master" FormSheet checklist (HQ + divisions;
present ones ticked+disabled; creates "<X> Division" and "Headquarters" with hq_city; idempotent via
master_division_id). Org form: Region Select for domestic; old zone Select labelled "Belongs to railway zone".
(c) Railways view /dashboard/crm/organizations/railways via "All | Railways" switch above the org list header.
18 zones by code asc; expand -> Headquarters, divisions, workshops, "No unit selected". Zone without org:
"Not set up" + "Link existing organization" / "Create zone organization" (Edit/Create only). Columns
Inquiries, Tenders, Won, Machines (zone rows only). Counts link to Inquiries & Tenders filtered org+unit
(+Won). Top chips toggle "only rows with >=1". FilterMenu: date range, search. "+ Inquiry" icon on zone/unit
rows. Footer: "N railway organizations are not linked to a zone. Review them in Cleanup".
Won = inquiry status in (Order Received, Closed - Ordered) + tender in (LOA / Order Received, Closed – Ordered)
using shared INQ_STATUSES / TND_STATUSES constants.
(d) Merge dialog (portal, closes only via Cancel/X). Entry: org detail header "Merge into..." (Edit+Delete),
Duplicates report row, Cleanup row. Fields: source (read-only + counts), target (SearchableSelect, excludes
source/merged), toggle "Merge as a unit of the target" (unit type + name prefilled, or existing unit),
optional "Keep as contact person" name, reason (required, >= 10 chars). Preview POST
/crm/organizations/{id}/merge-preview: counts per kind + warnings (GSTIN conflict, finance present,
reconciliation account differs, source is zone org). Final ConfirmDialog with "cannot be undone" checkbox.
One transaction, both rows locked. Survivorship: target wins; only blank target fields filled from source;
credit terms never copied. Contacts with same mobile/email folded (references re-pointed), else moved. As
unit: moved contacts + source inquiries/tenders get unit_id; source address+GSTIN become bill-to OrgAddress
of target. Source with own units + as unit -> refused; plain merge moves units (same type+name folded).
Backend registry of every column referencing crm_organizations + test that fails on unregistered FK.
(e) Cleanup /dashboard/crm/organizations/cleanup (button beside Duplicates). Table org_code asc, scope-limited:
Code, Name, Counts, Suggestion, Why, Target (Select), Apply / Ignore. Kind chips + FilterMenu (kind, show
ignored). Deterministic rules on normalised names (case, punctuation, Ltd/Limited/Pvt/Private, /Tender, HQ):
S1 make zone org (matches master zone name/code/"<zone> HQ"; one per zone = most records, tie oldest; others S3);
S2 become unit of zone X (contains master division/workshop name; ambiguous zone -> Select empty, Apply
disabled until chosen; disabled "Set up <zone> first" when zone has no org);
S3 merge into Y (same normalised name; default target most records);
S4 person -> contact ("LEFT/RIGHT", LEFT = existing org);
S5 project site ("X/... Project", X existing org -> unit type Project site);
S6 event/not a customer (innotrans, expo, exhibition, conference, summit, IREE, year suffix) -> Delete
(existing rules) or Ignore. Nothing pre-ticked; Apply via ConfirmDialog; multi-row apply, each row own
transaction, per-row result. Ignore -> crm_org_cleanup_ignore (shared, reversible).
(f) Duplicate-name warning: debounced name check on New Organization (and unit name), non-blocking banner
listing near matches (code, city, counts, Open). Exact-name 409 stays.

## 5. Error messages (real reason + fix) - use these texts
- Self merge: "Can't merge 'CLW' into itself. Pick a different organization to merge into."
- Target merged: "'BEML (C-0044)' was already merged into 'BEML Ltd (C-0012)'. Merge into 'BEML Ltd' instead."
- Source merged: "This organization was merged into 'X' on <date>. Reload and use 'X'."
- Scope: "You can't merge 'X': it is outside your Edit data scope. Ask an admin to widen it (Organization > Role & Permissions > Data access), or ask a colleague who owns it."
- Permission: "Merging needs both Edit and Delete on CRM > Customer Organizations. You have Edit only. Ask an admin to add Delete to one of your roles."
- Reason: "Write why these two are the same customer (at least 10 characters). It is kept in the audit trail."
- GSTIN: "'A' has GSTIN X and 'B' has GSTIN Y: different tax identities. Merge A as a unit of B (its GSTIN is kept as a bill-to address), or correct one GSTIN first."
- Source has units: "'A' has 3 units of its own. Merge it normally (its units move across), or move those units first."
- Zone org: "'A' is the railway zone organization for Northern Railway. Merge the other organization into it instead."
- Unit duplicate: "A Division named 'Agra Division' already exists in North Central Railway (inactive). Reactivate it instead of adding a new one."
- Unit used: "Agra Division is used on 12 inquiries, 3 tenders and 2 contacts, so it can't be deleted. Deactivate it: old records keep it, new ones can't pick it."
- Wrong org: "Unit 'Agra Division' belongs to North Central Railway, not to 'Tata Steel'. Pick a unit of the selected customer, or clear the unit."
- Inactive: "'Agra Division' is inactive. Reactivate it in the organization's Units tab, or pick another unit."
- Second HQ: "North Central Railway already has an active Headquarters ('Prayagraj HQ'). Edit that one or deactivate it first."
- Zone clash: "Northern Railway is already linked to 'NORTHERN RAILWAY HQ (C-0007)'. Open it, or merge this organization into it."
- Merged link: banner "Merged into 'B' on <date>. Open B".
- Restore merged: "'A' was merged into 'B', so its records now live under 'B'. It can't be restored."
- Concurrent: "Someone else changed 'A' while you were merging. Reload and try again; nothing was moved."
- Failure: "Nothing was moved. Reason: <real reason>."
- Different receivable accounts with AR rows: "Different receivable accounts: align them in Finance first."

## 6. Edge cases
Chain A->B->C resolves to live org; merged org: not restorable, not target, not editable, absent from
lists/pickers/lookup. Deleted source not mergeable. Price conditions: exact duplicates keep target's, source's
logged as skipped. Same division name in 2 zones = separate units, labels show zone. Used unit (incl. recycle
bin records) never deleted. Org type changed away from Railway keeps zone link. Inquiry and tender lists get
`unit_id` filter; org list gets `region` filter. Idempotency-Key + drafts apply. Lookup/picker unscoped; units
tab, counts, cleanup, merge scoped deny-by-default.

## 7. Acceptance criteria
AC-1..AC-58 as in the BA report (kept verbatim in the BA hand-back; summary):
Units AC-1..6 (add, dup 409, second HQ 409, used unit delete refused/deactivate, unused delete, permission
+ scope 403). Master/zone AC-7..9 (18 zones seeded, Nagpur CR+SECR, Lucknow NR+NER, SCoR 4 divisions, NFR HQ
"Maligaon, Guwahati", MRK none; set zone org + clash 409; add-from-master idempotent incl. after rename).
Region AC-10..12 (back-fill NE->North-East, E->East, full zone name untouched, downgrade; list column +
filter + audit; International clears; invalid 422). Forms/lookup AC-13..22 ("agra" -> Agra Division · NCR;
"nagpur" two rows; derived text inquiry/tender incl. HQ and Workshop; org-only pick; foreign unit 422,
inactive 422 on change, unchanged inactive saves; lookup excludes merged/deleted/inactive, no request <2
chars; changing org clears unit+contact; single unit contact preselected; contact Unit Select only when org
has units). Railways AC-23..28 (18 zones code asc, Not set up; counts zone = units + no-unit; count click
opens filtered list with same number; scope; chips toggle; + Inquiry signed refs; machines zone-level; Won
constants). Merge AC-29..42 (everything moved, source soft-deleted with merged_into; registry test; self 409;
chain; Edit without Delete 403; scope 403; GSTIN plain 409 / as-unit ok with bill-to; sales order + AR moved,
different recon account refused; contact fold; keep-as-contact; blank-fill only; atomic + concurrent; audit
both sides + merge log + timeline + bell, no Teams; merged org hidden/link banner/no restore/GSTIN message;
zone link moves). Cleanup AC-43..50 (owner examples: NORTHERN RAILWAY HQ S1, AMBALA DIVISION S2 NR, NAGPUR
DIVISION S2 ambiguous, CLW+CLW/Tender S3, KPIL/Suman ji S4, L&T/MAHSR D-2 Project S5, InnoTrans24 S6; one S1
per zone; zone not set up disables; nothing changes before confirm; permission; ignore shared; batch partial
success; S6 delete blocked message). Dup warning AC-51..52. UI standards AC-53..58 (FormSheet, shared Select,
portal, no browser dialogs, no SAP words, code asc, clickable counts, role editor, CRM tours updated,
regression of tender dup check, railway_zone filter, exports, import, reports, mobile).

## 8. Manager decisions on open points
- M1 (O1) Merge with finance rows: allowed with Edit + Delete + preview warning + log; no extra approval.
  Owner can ask for a Partner gate later.
- M2 (O2) No master maintenance screen this run.
- M3 (O3) Unit on Sales Order / Machine: next run. Machines count zone-level only.
- M4 (O4) Unit name stored in full ("Agra Division"); the org Division column is almost empty today, so
  the old-text mismatch is small. Tender duplicate check accepted.
- M5 (O5) Yes: a division with its own GSTIN stays one customer with a bill-to address.
- M6 (O6) QA dry-runs cleanup rules on a copy of the owner's org names; results shown to the owner before
  any Apply on production.
