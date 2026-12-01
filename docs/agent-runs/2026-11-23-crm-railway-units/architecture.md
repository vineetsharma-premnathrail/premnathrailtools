# Architecture (architecture-agent 2026-11-23) - accepted with Manager reconciliations

Full report: architecture-agent hand-back (sections 0-10). Builders follow it; where it differs from
spec.md, THIS file wins.

## Reconciliations (Manager)
- R1 Railway master = Python constant `backend/app/modules/crm/railway_master.py` (NOT DB tables).
  Keys `<ZONE>:HQ`, `<ZONE>:<SLUG>` e.g. NCR:AGRA, NR:LUCKNOW, NER:LUCKNOW. Zone names must equal existing
  RAILWAY_ZONES spelling for the 16 known zones ("Metro Railway Kolkata", "Northeast Frontier Railway");
  new: South East Central Railway (SECR), South Coast Railway (SCoR, active_from 2026-06-01). Aliases for
  cleanup matching (Allahabad=Prayagraj, Bangalore=Bengaluru, Hubli, Mysore, Trichy, Trivandrum, Firozpur,
  DDU/Mughalsarai, Waltair=Visakhapatnam, BCT=Mumbai Central, Guwahati=NFR HQ; zone aliases N RLY, NFR...).
  Served at GET /crm/railways/master.
- R2 Org columns: region (keys north/south/east/west/central/north_east, labels North...North-East, CHECK),
  railway_zone_code (partial unique among live orgs), merged_into_id, merged_at, merged_by_id.
  NO zone_master_id, NO master tables.
- R3 crm_org_units per architecture 1.2 (unit_type keys hq, division, workshop, production_unit, depot,
  project_site, office; master_key; unique (org_id, unit_type, lower(name)); unique (org_id, master_key)
  where not null). Also enforce in the service: at most one active hq per org (spec AC-3).
- R4 unit_id on crm_inquiries, crm_tenders, crm_org_contacts: FK ON DELETE SET NULL, indexed; usage check
  before delete in the app (409 "deactivate instead").
- R5 Merge audit = AuditLog rows on both orgs with id manifest in new_value (no crm_org_merge_log table).
- R6 Add table crm_org_cleanup_ignore (id, org_id FK CASCADE, kind String(30), user_id FK users SET NULL,
  created_at; unique (org_id, kind)) - shared Ignore. Endpoints: POST/DELETE
  /crm/org-cleanup/ignore {org_id, kind}; suggestions accept ?show_ignored=.
- R7 GSTIN: both set + different -> PLAIN merge refused; merge AS UNIT allowed: source GSTIN + address are
  copied as a bill_to OrgAddress of the target (then source.gst_number cleared, flushed). (spec M5)
- R8 Contacts: no auto-dedupe (architecture) - preview warns about same mobile/email. Spec AC-36 dropped.
- R9 Merge permission: tab organizations edit AND delete + ensure_can_change on both orgs (not the
  creator-only ensure_can_delete).
- R10 Merged org GET -> 410 with {message, merged_into_id} (+ automatic _ref); frontend shows "Merged into
  B" banner with Open link.
- R11 Bell notification on merge: to the actor only. No Teams.
- R12 Railways view and Cleanup are views inside Organizations (routes /dashboard/crm/organizations/railways
  and /cleanup). New literal API paths use their own prefixes (/crm/railways, /crm/org-units,
  /crm/org-cleanup) to avoid the /crm/organizations/{org_id} collision.

## Endpoint list (contract - frozen for frontend)
1 GET /crm/railways/master -> {zones:[{code,name,hq_city,active,divisions:[{key,name}]}], unit_types:[{key,label}], regions:[{key,label}]}
2 GET /crm/railways?region= -> {scope_label, machines_visible, zones:[{zone_code,zone_name,hq_city,org_id,org_name,org_region,counts,unassigned_counts,units:[{unit_id,unit_type,name,master_key,is_active,counts}],missing_divisions:[{master_key,name}]}], other_railway_orgs:[{org_id,name,counts}]}
   counts = {inquiries, inquiries_open, tenders, tenders_open, won, machines|null}
3 GET /crm/org-units/search?q=&limit=20 -> [{org_id,org_name,org_code,unit_id,unit_name,unit_type,zone_code,zone_name,master_key,is_new_unit,label}]
4 GET /crm/organizations/{org_id}/units?include_inactive= -> [OrgUnitResponse{id,org_id,unit_type,unit_type_label,name,code,master_key,city,state,is_active,inquiry_count,tender_count,contact_count}]
5 POST /crm/organizations/{org_id}/units {unit_type,name,code?,city?,state?,master_key?} -> 201 OrgUnitResponse
6 POST /crm/organizations/{org_id}/units/from-master {zone_code?, keys?, all?} -> {org_id, zone_code, created:[...], skipped:[{master_key,reason}]}
7 PATCH /crm/organizations/{org_id}/units/{unit_id} partial (incl is_active) -> OrgUnitResponse
8 DELETE /crm/organizations/{org_id}/units/{unit_id} -> 204 | 409
9 GET /crm/organizations/{source_id}/merge-preview?target_id=&as_unit_type=&as_unit_name=&as_unit_master_key= -> {source,target,moves:{"table.column":n},blockers:[str],warnings:[str],fills:[{field,value}]}
10 POST /crm/organizations/{source_id}/merge {target_id, reason, as_unit?:{unit_type,name,master_key?,unit_id?}, contact_from_name?:{name,designation?}, fill_blank_fields?} -> {source_id,target_id,unit_id,contact_id,moved,warnings}
11 GET /crm/org-cleanup/suggestions?show_ignored= -> {scope_note, rows:[{org_id,org_name,org_code,org_type,region,ignored,counts:{inquiries,tenders,contacts,sales_orders,machines},suggestion:{kind,confidence,reason,target_org_id?,target_org_name?,zone_code?,unit_type?,unit_name?,master_key?,contact_name?,candidates?:[{zone_code,zone_name,org_id?}]}}]}
   kinds: zone_org, unit_of_zone, merge_into, person_to_contact, project_site_unit, not_customer
12 GET /crm/org-cleanup/similar?name= -> {matches:[{org_id,name,org_code,city,score,reason,counts}]}
13 POST /crm/org-cleanup/ignore {org_id,kind} ; DELETE /crm/org-cleanup/ignore?org_id=&kind=
Existing changed: GET /crm/organizations + region, railway_zone_code, has_units filters; GET org /detail ->
410 when merged; PATCH org accepts region, railway_zone_code; OrganizationResponse + region, region_label,
railway_zone_code, railway_zone_name, unit_count, merged_into_id; Inquiry/Tender create/update + unit_id?,
unit_master_key?; responses + unit_id, unit_name, unit_type; GET /crm/inquiries and /crm/tenders + unit_id,
no_unit, outcome=open|won|lost; contacts + unit_id.
