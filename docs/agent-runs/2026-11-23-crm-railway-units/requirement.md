# CRM: Railway zones with units, Region, merge + cleanup, Railways view

Date: 2026-11-23. Size: L. Core flow: Customer / BD (CRM Organizations, Inquiries, Tenders).

## Owner's ask (in business words)
- A railway zone is not one flat customer: it has a Headquarters, divisions and workshops, and a
  requirement can come from any of them.
- The user must see how many requirements came from each zone and from each division.
- Adding a requirement for a zone/division must take little time.

## What the current data shows (owner's Organization export, ~250 rows)
- Every railway unit is its own organization (AMBALA DIVISION, BIKANER DIVISION, BIKANER WORKSHOP,
  CENTRAL RAILWAY - HQ, NFR HQ, DRM BENGALURU-SWR, LOCO WORKSHOP CHENNAI ...). No link to the zone.
- The "Railway Zone" column holds N / S / E / W / C / NE, also on private companies (Tata Steel
  Jamshedpur = E, NTPC Barh = E): it is used as a geographic BD region, not a railway zone.
- Division / Workshop is almost always empty; the division is inside the organization name.
- Duplicates and wrong things as organizations: "CLW" + "CLW/Tender", "BEML" x4, NFR x4,
  person names ("KPIL/Suman ji", "RVNL/Anirudh Sapre"), project sites ("L&T/MAHSR D-2 Project"),
  events ("InnoTrans24", "IREE/CII-2025").

## Scope
1. Units: an organization can have units (Headquarters, Division, Workshop, Production Unit,
   Depot/Shed, Project site, Office). A railway zone = one organization with its units.
   A reference master of the Indian Railway zones and their divisions (owner's list, 2026) is shipped
   as seed data so units are picked, not typed.
2. Inquiry, Tender and Contact link to a unit (optional). Zone/division text on inquiry/tender keeps
   being filled from the unit (reports and old screens keep working).
3. One "Customer / Railway unit" search on the Inquiry and Tender forms: typing "agra" offers
   "Agra Division · North Central Railway"; one pick sets organization + unit + its contacts.
4. Region field (North, South, East, West, Central, North-East) on every organization; the current
   single letters move into it.
5. Merge: merge organization A into B (optionally as a unit of B). Every record that points at A
   (inquiries, tenders, contacts, addresses, quotations, sales orders, activities, documents, machines,
   finance ...) moves to B; A is closed (soft-deleted, "merged into B"), audited.
6. Cleanup screen: lists organizations with a suggestion (become unit of zone X, merge into Y,
   person name -> contact, event -> not a customer). Nothing changes without the user's tick.
7. Railways view: zones as a tree (zone -> HQ / divisions / workshops) with counts (inquiries,
   tenders, won, machines); every count opens the filtered list; "+ Inquiry" on a unit row prefills.
8. Duplicate-name warning when a new organization is created with a name close to an existing one.

## Decisions taken by the Manager (owner said "build karo"; open points decided, reversible)
- D1. N/S/E/W/C/NE = BD region (territory). Stored in a new Region field. Region-wise BD owner
  auto-assignment is NOT in this run (later, if the owner wants).
- D2. Zone organizations are NOT auto-created in production. The zone/division master is seed data;
  the cleanup screen turns an existing org ("NORTHERN RAILWAY HQ") into the zone org and the other
  orgs into its units. Avoids duplicating the owner's existing records.
- D3. Units are available for every organization type; seed data only for railway zones.
- D4. Old railway_zone / division text columns stay (filled from the unit) - no breaking change.
- D5. Merge is a permanent data move: needs Organizations Edit + Delete permission, a reason, and is
  written to the audit log. Merged org kept soft-deleted with merged_into reference (never hard delete).
- D6. The owner's 2026 zone list (SCoR from 1 Jun 2026, SCR 3 divisions, Rayagada, Jammu) is seeded
  as given; the master rows can be made inactive later, never deleted.
