# Cleanup dry-run (QA, 2026-11-23) - READ ONLY

Method: a scratch script (not in the repo) opened a read-only transaction on the local dev DB, loaded the live organizations
the same way routes/railways.py does (`_facts`), called `org_cleanup.build_suggestions`, then rolled back. No writes.
The owner's name list was run in memory (OrgFacts, 1 record each, no city, no GSTIN), so near-match-by-city rules did not
apply to it.

Local DB facts: 132 organizations (114 live), 0 linked to a zone, 0 units, region empty everywhere, no single-letter
railway_zone left (so the region back-fill had nothing to move on this DB: the migration back-fill SQL is proven by neither this data nor a test).

## 1. Live organizations (114 live, 28 suggestions, 86 none)
| org (code) | kind | confidence | target | reason |
| MUMBAI DIVISION - WR (ORG-2026-0008; 1 rec) | unit_of_zone | high | WESTERN RAILWAY - HQ [zone WR] -> division 'Mumbai Division' | 'MUMBAI DIVISION - WR' is the Mumbai Division of Western Railway. Make 'WESTERN RAILWAY - HQ' the Western Railway organization first (its own row), then apply this. |
| WESTERN RAILWAY - HQ (ORG-2026-0009; 1 rec) | zone_org | high | [zone WR] | 'WESTERN RAILWAY - HQ' is Western Railway: make it the railway zone organization, so its divisions and workshops can sit under it. |
| CENTRAL RAILWAY - HQ (ORG-2026-0010; 2 rec) | zone_org | high | [zone CR] | 'CENTRAL RAILWAY - HQ' is Central Railway: make it the railway zone organization, so its divisions and workshops can sit under it. |
| SOUTH EASTERN RAILWAY - HQ (ORG-2026-0019; 2 rec) | zone_org | high | [zone SER] | 'SOUTH EASTERN RAILWAY - HQ' is South Eastern Railway: make it the railway zone organization, so its divisions and workshops can sit under it. |
| METRO RAILWAY KOLKATA (ORG-2026-0023; 1 rec) | zone_org | high | [zone MRK] | 'METRO RAILWAY KOLKATA' is Metro Railway Kolkata: make it the railway zone organization, so its divisions and workshops can sit under it. |
| EASTERN RAILWAY - HQ (ORG-2026-0028; 4 rec) | zone_org | high | [zone ER] | 'EASTERN RAILWAY - HQ' is Eastern Railway: make it the railway zone organization, so its divisions and workshops can sit under it. |
| NORTH CENTRAL RAILWAY - HQ (ORG-2026-0032; 7 rec) | zone_org | high | [zone NCR] | 'NORTH CENTRAL RAILWAY - HQ' is North Central Railway: make it the railway zone organization, so its divisions and workshops can sit under it. |
| SOUTH WESTERN RAILWAY - HQ (ORG-2026-0033; 1 rec) | zone_org | high | [zone SWR] | 'SOUTH WESTERN RAILWAY - HQ' is South Western Railway: make it the railway zone organization, so its divisions and workshops can sit under it. |
| TIRUCHIRAPPALLI DIVISION - SR (ORG-2026-0037; 1 rec) | unit_of_zone | high | SOUTHERN RAILWAY - HQ [zone SR] -> division 'Tiruchirappalli Division' | 'TIRUCHIRAPPALLI DIVISION - SR' is the Tiruchirappalli Division of Southern Railway. Make 'SOUTHERN RAILWAY - HQ' the Southern Railway organization first (its own row), then apply this. |
| SOUTHERN RAILWAY - HQ (ORG-2026-0040; 2 rec) | zone_org | high | [zone SR] | 'SOUTHERN RAILWAY - HQ' is Southern Railway: make it the railway zone organization, so its divisions and workshops can sit under it. |
| KHARAGPUR WORKSHOP (ORG-2026-0042; 1 rec) | unit_of_zone | high | SOUTH EASTERN RAILWAY - HQ [zone SER] -> workshop 'Kharagpur Workshop' | 'KHARAGPUR WORKSHOP' is the Kharagpur Workshop of South Eastern Railway. Make 'SOUTH EASTERN RAILWAY - HQ' the South Eastern Railway organization first (its own row), then apply this. |
| NORTHEAST FRONTIER RAILWAY - HQ (ORG-2026-0043; 5 rec) | zone_org | high | [zone NFR] | 'NORTHEAST FRONTIER RAILWAY - HQ' is Northeast Frontier Railway: make it the railway zone organization, so its divisions and workshops can sit under it. |
| NORTHERN RAILWAY - HQ (ORG-2026-0048; 3 rec) | zone_org | high | [zone NR] | 'NORTHERN RAILWAY - HQ' is Northern Railway: make it the railway zone organization, so its divisions and workshops can sit under it. |
| JHANSI DIVISION (ORG-2026-0052; 1 rec) | unit_of_zone | high | NORTH CENTRAL RAILWAY - HQ [zone NCR] -> division 'Jhansi Division' | 'JHANSI DIVISION' is the Jhansi Division of North Central Railway. Make 'NORTH CENTRAL RAILWAY - HQ' the North Central Railway organization first (its own row), then apply this. |
| BHOPAL DIVISION (ORG-2026-0054; 2 rec) | unit_of_zone | high | [zone WCR] -> division 'Bhopal Division' | 'BHOPAL DIVISION' is the Bhopal Division of West Central Railway. West Central Railway has no organization yet. Set it up first (Railways view > Create zone organization), then apply this. |
| AMBALA DIVISION (ORG-2026-0055; 1 rec) | unit_of_zone | high | NORTHERN RAILWAY - HQ [zone NR] -> division 'Ambala Division' | 'AMBALA DIVISION' is the Ambala Division of Northern Railway. Make 'NORTHERN RAILWAY - HQ' the Northern Railway organization first (its own row), then apply this. |
| NORTH WESTERN RAILWAY - HQ (ORG-2026-0062; 3 rec) | zone_org | high | [zone NWR] | 'NORTH WESTERN RAILWAY - HQ' is North Western Railway: make it the railway zone organization, so its divisions and workshops can sit under it. |
| JODHPUR WORKSHOP - NWR (ORG-2026-0064; 1 rec) | unit_of_zone | high | NORTH WESTERN RAILWAY - HQ [zone NWR] -> workshop 'Jodhpur Workshop' | 'JODHPUR WORKSHOP - NWR' is the Jodhpur Workshop of North Western Railway. Make 'NORTH WESTERN RAILWAY - HQ' the North Western Railway organization first (its own row), then apply this. |
| JODHPUR CARRIAGE DEPOT (ORG-2026-0065; 1 rec) | unit_of_zone | high | NORTH WESTERN RAILWAY - HQ [zone NWR] -> depot 'Jodhpur Carriage Depot' | 'JODHPUR CARRIAGE DEPOT' is the Jodhpur Carriage Depot of North Western Railway. Make 'NORTH WESTERN RAILWAY - HQ' the North Western Railway organization first (its own row), then apply this. |
| BIKANER WORKSHOP (ORG-2026-0066; 1 rec) | unit_of_zone | high | NORTH WESTERN RAILWAY - HQ [zone NWR] -> workshop 'Bikaner Workshop' | 'BIKANER WORKSHOP' is the Bikaner Workshop of North Western Railway. Make 'NORTH WESTERN RAILWAY - HQ' the North Western Railway organization first (its own row), then apply this. |
| BIKANER DIVISION (ORG-2026-0067; 1 rec) | unit_of_zone | high | NORTH WESTERN RAILWAY - HQ [zone NWR] -> division 'Bikaner Division' | 'BIKANER DIVISION' is the Bikaner Division of North Western Railway. Make 'NORTH WESTERN RAILWAY - HQ' the North Western Railway organization first (its own row), then apply this. |
| KOTA WORKSHOP - WCR (ORG-2026-0068; 4 rec) | unit_of_zone | high | [zone WCR] -> workshop 'Kota Workshop' | 'KOTA WORKSHOP - WCR' is the Kota Workshop of West Central Railway. West Central Railway has no organization yet. Set it up first (Railways view > Create zone organization), then apply this. |
| KOTA DIVISION - WCR (ORG-2026-0069; 1 rec) | unit_of_zone | high | [zone WCR] -> division 'Kota Division' | 'KOTA DIVISION - WCR' is the Kota Division of West Central Railway. West Central Railway has no organization yet. Set it up first (Railways view > Create zone organization), then apply this. |
| EAST COAST RAILWAY - HQ (ORG-2026-0073; 1 rec) | zone_org | high | [zone ECoR] | 'EAST COAST RAILWAY - HQ' is East Coast Railway: make it the railway zone organization, so its divisions and workshops can sit under it. |
| SAMASTIPUR DIVISION - ECR (ORG-2026-0080; 1 rec) | unit_of_zone | high | [zone ECR] -> division 'Samastipur Division' | 'SAMASTIPUR DIVISION - ECR' is the Samastipur Division of East Central Railway. East Central Railway has no organization yet. Set it up first (Railways view > Create zone organization), then apply this. |
| BENGALURU DIVISION - SWR (ORG-2026-0099; 1 rec) | unit_of_zone | high | SOUTH WESTERN RAILWAY - HQ [zone SWR] -> division 'Bengaluru Division' | 'BENGALURU DIVISION - SWR' is the Bengaluru Division of South Western Railway. Make 'SOUTH WESTERN RAILWAY - HQ' the South Western Railway organization first (its own row), then apply this. |
| SOUTH EAST CENTRAL RAILWAY - HQ (ORG-2026-0104; 1 rec) | zone_org | high | [zone SECR] | 'SOUTH EAST CENTRAL RAILWAY - HQ' is South East Central Railway: make it the railway zone organization, so its divisions and workshops can sit under it. |
| NFR HQ (ORG-2026-0130; 3 rec) | merge_into | high | NORTHEAST FRONTIER RAILWAY - HQ [zone NFR] | 'NFR HQ' is another name of Northeast Frontier Railway, which is 'NORTHEAST FRONTIER RAILWAY - HQ'. Merge it into that organization. |

LIVE org names without suggestion: 86
REGION_COUNTS=[(None, 132)]
LEFTOVER_LETTER_ZONES=[]
ORG_TOTAL/ZONE_LINKED=(132, 0)
UNITS=0
## 2. Owner's names (in memory)
| org name | kind | confidence | target | reason |
| NORTHERN RAILWAY HQ | zone_org | high | [zone NR] | 'NORTHERN RAILWAY HQ' is Northern Railway: make it the railway zone organization, so its divisions and workshops can sit under it. |
| CENTRAL RAILWAY - HQ | zone_org | high | [zone CR] | 'CENTRAL RAILWAY - HQ' is Central Railway: make it the railway zone organization, so its divisions and workshops can sit under it. |
| EASTERN RAILWAY HQ | zone_org | high | [zone ER] | 'EASTERN RAILWAY HQ' is Eastern Railway: make it the railway zone organization, so its divisions and workshops can sit under it. |
| NFR HQ | zone_org | high | [zone NFR] | 'NFR HQ' is Northeast Frontier Railway: make it the railway zone organization, so its divisions and workshops can sit under it. |
| Northeast Frontier Railway | merge_into | high | NFR HQ [zone NFR] | 'Northeast Frontier Railway' is another name of Northeast Frontier Railway, which is 'NFR HQ'. Merge it into that organization. |
| North East Frontier Railway | merge_into | high | NFR HQ [zone NFR] | 'North East Frontier Railway' is another name of Northeast Frontier Railway, which is 'NFR HQ'. Merge it into that organization. |
| AMBALA DIVISION | unit_of_zone | high | NORTHERN RAILWAY HQ [zone NR] -> division 'Ambala Division' | 'AMBALA DIVISION' is the Ambala Division of Northern Railway. Make 'NORTHERN RAILWAY HQ' the Northern Railway organization first (its own row), then apply this. |
| BHOPAL DIVISION | unit_of_zone | high | [zone WCR] -> division 'Bhopal Division' | 'BHOPAL DIVISION' is the Bhopal Division of West Central Railway. West Central Railway has no organization yet. Set it up first (Railways view > Create zone organization), then apply this. |
| BHUSAVAL DIVISION - CR | (none) | | | | 
| BIKANER DIVISION | unit_of_zone | high | [zone NWR] -> division 'Bikaner Division' | 'BIKANER DIVISION' is the Bikaner Division of North Western Railway. North Western Railway has no organization yet. Set it up first (Railways view > Create zone organization), then apply this. |
| BIKANER WORKSHOP | unit_of_zone | high | [zone NWR] -> workshop 'Bikaner Workshop' | 'BIKANER WORKSHOP' is the Bikaner Workshop of North Western Railway. North Western Railway has no organization yet. Set it up first (Railways view > Create zone organization), then apply this. |
| JHANSI DIVISION | unit_of_zone | high | [zone NCR] -> division 'Jhansi Division' | 'JHANSI DIVISION' is the Jhansi Division of North Central Railway. North Central Railway has no organization yet. Set it up first (Railways view > Create zone organization), then apply this. |
| MUMBAI DIVISION - WR | unit_of_zone | high | [zone WR] -> division 'Mumbai Division' | 'MUMBAI DIVISION - WR' is the Mumbai Division of Western Railway. Western Railway has no organization yet. Set it up first (Railways view > Create zone organization), then apply this. |
| SAMASTIPUR DIVISION ECR | (none) | | | | 
| NFR LUMDING DIVISION | (none) | | | | 
| DRM BENGALURU-SWR | unit_of_zone | high | [zone SWR] -> division 'Bengaluru Division' | 'DRM BENGALURU-SWR' is the Bengaluru Division of South Western Railway. South Western Railway has no organization yet. Set it up first (Railways view > Create zone organization), then apply this. |
| KHARAGPUR WORKSHOP | unit_of_zone | high | [zone SER] -> workshop 'Kharagpur Workshop' | 'KHARAGPUR WORKSHOP' is the Kharagpur Workshop of South Eastern Railway. South Eastern Railway has no organization yet. Set it up first (Railways view > Create zone organization), then apply this. |
| LOCO WORKSHOP CHENNAI | unit_of_zone | high | [zone SR] -> workshop 'Loco Workshop Chennai' | 'LOCO WORKSHOP CHENNAI' is the Loco Workshop Chennai of Southern Railway. Southern Railway has no organization yet. Set it up first (Railways view > Create zone organization), then apply this. |
| MATUNGA WORKSHOP | (none) | | | | 
| JAGADHARI WORKSHOP | (none) | | | | 
| CLW | (none) | | | | 
| CLW/Tender | merge_into | high | CLW | 'CLW/Tender' has the same name as 'CLW' (apart from Ltd / Tender). Merge it into the one with more records. |
| CWC-Tender | (none) | | | | 
| CWC/Tender | (none) | | | | 
| BEML | (none) | | | | 
| BEML BENGALURU | (none) | | | | 
| BEML Limited, Bangalore | (none) | | | | 
| BEML Limited, Bangalore Tender | (none) | | | | 
| PGHSB - Malaysia | (none) | | | | 
| PGHSB-Malaysia | (none) | | | | 
| KPIL | (none) | | | | 
| KPIL/Suman ji | person_to_contact | high | KPIL -> contact 'Suman ji' | 'Suman ji' is a person at 'KPIL': keep the name as a contact of that organization. |
| KPIL/DMRC | person_to_contact | high | KPIL -> contact 'DMRC' | 'DMRC' is a person at 'KPIL': keep the name as a contact of that organization. |
| RVNL | (none) | | | | 
| RVNL/Anirudh Sapre | person_to_contact | high | RVNL -> contact 'Anirudh Sapre' | 'Anirudh Sapre' is a person at 'RVNL': keep the name as a contact of that organization. |
| RVNL AMBALA | (none) | | | | 
| L&T | (none) | | | | 
| L&T/MAHSR D-2 Project | project_site_unit | high | L&T -> project_site 'MAHSR D-2 Project' | 'L&T/MAHSR D-2 Project' is a project of 'L&T': keep it as a Project site unit of that organization. |
| InnoTrans24 | not_customer | medium |  | 'InnoTrans24' looks like an event or fair, not a customer. Delete it (when it has no records) or ignore this suggestion. |
| InnoTrans26 | not_customer | medium |  | 'InnoTrans26' looks like an event or fair, not a customer. Delete it (when it has no records) or ignore this suggestion. |
| IREE/CII-2025 | not_customer | medium |  | 'IREE/CII-2025' looks like an event or fair, not a customer. Delete it (when it has no records) or ignore this suggestion. |
| SECR-Bilaspur | (none) | | | | 
| SECR/Tender | (none) | | | | 
| ER/Tender | (none) | | | | 
| NFR/Tender | (none) | | | | 
| Zonal Railways - Maharashtra/Tender | (none) | | | | 
| Tata Steel Jamshedpur | (none) | | | | 
| NTPC KAHALGAON | (none) | | | | 
| NTPC, Kahalgaon/Tender | merge_into | high | NTPC KAHALGAON | 'NTPC, Kahalgaon/Tender' has the same name as 'NTPC KAHALGAON' (apart from Ltd / Tender). Merge it into the one with more records. |

## 3. Wrong or missed suggestions

Wrong (suggests something false):
1. **KPIL/DMRC -> person_to_contact "DMRC"** (reason says "'DMRC' is a person at 'KPIL'"). DMRC is a customer (Delhi Metro), so the
   owner would be told to turn an organization into a contact. services/org_cleanup.py `_looks_like_person` (L174) accepts any 1-4 word
   right-hand side without digits. Fix idea: an all-capitals single token (DMRC, NHAI) is not a person; suggest low-confidence "check".
   Severity Medium (Apply is confirm-gated, but the text is wrong).

Missed (owner names that get no suggestion although an obvious one exists):
2. **BHUSAVAL DIVISION - CR**: master spells it "Bhusawal" (railway_master.py L96); no alias "Bhusaval". Live DB has the same name. Medium.
3. **SAMASTIPUR DIVISION ECR** (zone code after a space, no dash): only "- ECR" / "-ECR" is read as a qualifier
   (`parts_of` L74). Low.
4. **NFR LUMDING DIVISION** (zone code as a prefix, also in live data): Lumding is an NFR division in the master but the leading
   "NFR" makes the body not match. Medium (real live name).
5. **Zone names with /Tender**: "SECR/Tender", "ER/Tender", "NFR/Tender" get nothing. Rule 1 requires every part to be a zone
   variant, and the "TENDER" part is not (L208). Expected: treat as another name of the zone (merge into the zone organization once it
   exists). "CLW/Tender" works only because "CLW" exists as a normal duplicate. Medium.
6. **Workshops whose place is not in the master get nothing, even when the name carries the zone**: MATUNGA WORKSHOP (CR),
   JAGADHARI WORKSHOP (NR), and live "C&W WORKSHOP - SR", "NEW BONGAIGAON C&W WORKSHOP - NFR" (explicit "- SR" / "- NFR").
   `_zones_for_place` returns no hit, so `build_suggestions` skips the row (L259) instead of using the qualifier zone. Medium
   for the "- ZONE" ones (the zone is stated), Low for the plain ones (nothing to infer from; needs a workshop master or manual).
7. **Live: "EAST CENTRAL RAILWAY - HQ, HAJIPUR"** is not recognised as the zone organization (trailing ", HAJIPUR" city after HQ). Low/Medium
   (the other 8 "<ZONE> - HQ" rows work).
8. **Duplicates not grouped**: "PGHSB - Malaysia" vs "PGHSB-Malaysia" (spaced dash splits into two parts, unspaced does not);
   "BEML Limited, Bangalore" vs "BEML Limited, Bangalore Tender" (a trailing word "Tender" is only dropped when it is its own "/" or " - "
   part; the comma is dropped but "Tender" stays); "BEML" / "BEML BENGALURU" / "BEML Limited, Bangalore" (different names; only the city
   rule could join them and needs a stored city - not in this in-memory run). Medium for the Tender-suffix and dash cases (norm_key L82).
9. **CWC/Tender and CWC-Tender**: none, correct for this list because no plain "CWC" row exists (they would merge once one does). "CWC-Tender"
   (dash, no spaces) would NOT group with "CWC/Tender" for the same dash reason as item 8.
10. **SECR-Bilaspur**: nothing (Bilaspur is the SECR HQ city; not a trailing zone code). Low.

Correct (checked by eye): NORTHERN RAILWAY HQ / CENTRAL RAILWAY - HQ / EASTERN RAILWAY HQ / NFR HQ -> zone organization; the two
Northeast Frontier spellings -> merge into the NFR zone organization; AMBALA, BHOPAL (WCR, not set up), BIKANER (division and
workshop, NWR), JHANSI (NCR), MUMBAI DIVISION - WR, DRM BENGALURU-SWR, KHARAGPUR WORKSHOP (SER), LOCO WORKSHOP CHENNAI (SR) as units;
CLW/Tender -> CLW; KPIL/Suman ji and RVNL/Anirudh Sapre -> contact; L&T/MAHSR D-2 Project -> Project site unit; InnoTrans24/26 and
IREE/CII-2025 -> not a customer; KPIL, RVNL, RVNL AMBALA, L&T, Tata Steel Jamshedpur, NTPC KAHALGAON, BEML, PGHSB, CWC -> left alone;
NTPC, Kahalgaon/Tender -> merge into NTPC KAHALGAON.
Live 28 suggestions: all 28 looked right on a read-through (8 zone organizations are offered; every division/workshop row names the
right zone; "Set up <zone> first" shows for WCR and ECR which have no organization).

Nothing was applied. Owner should see this table before any Apply on production (spec M6).
