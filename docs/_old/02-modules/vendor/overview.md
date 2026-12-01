---
doc_id: ERP-MOD-VND-001
title: Vendor master (Procurement and Finance): overview
category: Module
status: Draft
version: 1.0
owner: Vineet Sharma (Project Lead)
audience: Product owner, developers, analysts, administrators
last_verified: 2026-11-25
review_cycle: Monthly
---

# Vendor master (Procurement and Finance): overview

Replaces the overview of 2026-08-29, which described a backend module `vendor` (statuses active, blacklisted, under_review; Vendor Development fields; `/vendors` routes). That module no longer exists in `backend/app/modules/`. There is now one shared vendor master, owned by Finance (`accounts`) and managed from Procurement.

## 1. Purpose and place in the business flow
The vendor master is the single list of suppliers used in the Store/Purchase step (RFQ, quotes, PO, GRN) and the Finance step (invoice, payment, debit note) of the core flow: Customer > BD > R&D > Design/EHP > BOM > **Store/Purchase** > Production > QC > Dispatch > Commissioning > Machine > Service > **Finance**. One record serves both teams so Finance can match a vendor invoice to the PO (owner decision 2026-10-07).

## 2. Scope
| In scope | Out of scope / deferred |
|---|---|
| Vendor record: company, contact, address, GSTIN, PAN, GST registration type, terms, status, MSME fields, referral | Vendor qualification workflow: handled by Quality (supplier quality, approved vendor list, vendor block / unblock approval) |
| Documents per vendor (GST, PAN, MSME, cheque, ISO, catalog, other) | Vendor portal for suppliers (none) |
| Catalog and item rates per vendor and item | Merging duplicate vendors (Find duplicates only lists them) |
| Import, export, duplicate finder, delete of unused vendors | Bank, credit and ledger accounts are Finance-only fields (see section 4) |

## 3. Screens and navigation
| Tab / screen | Purpose | Main actions |
|---|---|---|
| Procurement > Vendors (`/dashboard/p2p/vendors`) | List with search (name, code, GSTIN, city, contact), status filter (Active by default; Inactive, Blocked, All statuses), counts | + Add Vendor, Export, Import, Find duplicates, Clear |
| Vendor page (`/dashboard/p2p/vendors/<signed ref>`) | Details, Documents, catalog | Edit, Delete, upload and delete documents, catalog Add, Import, Export, Delete |
| Procurement > Item Rates | Saved vendor rates per item, approved vendors, price history | See [p2p overview](../p2p/overview.md) |
| Finance > Masters > Vendors | The same records for Finance, including bank, credit and ledger fields | Add, edit, delete (verify: tab name in the live screen) |
Lists load sorted by vendor code ascending.

## 4. Roles and access
Permission ids from [Permissions](../../12-reference/permissions.md): Procurement tab `vendors` (view, create, edit, delete, export, import) with features `documents` (sub-tab), `catalog` (sub-tab), `info_records` (Item Rates tab), `prices` (switch). Finance tab `vendors` with the section `bank_details`.
| Role / grant | Can do | Data scope |
|---|---|---|
| `p2p:vendors:view` | See list, vendor page | All vendors |
| `p2p:vendors:create`, `edit` | Add or edit commercial and contact fields, tax, MSME, terms, status, documents, catalog | All vendors |
| `p2p:vendors:delete` | Delete a vendor nothing uses; delete only own uploaded documents | Own rule via `ensure_can_delete` |
| `p2p:vendors:import`, `export` | Vendor and catalog import and export; catalog export also needs the prices switch | |
| Purchase desk, or view on R.F.Q or Purchase Orders, or Finance (`accounts`) module access | Read the vendor list and catalog as a lookup when picking vendors | Read only |
| `accounts:vendors` plus section `bank_details` | Enter and change bank name, account number, IFSC, account holder; a Finance role without it gets those fields blanked | Finance only |
Procurement edits the commercial and contact fields; bank, credit and ledger fields stay with Finance (segregation of duties, comment in `routes/vendors.py`). Role-wise Visibility can narrow the GST registration type and status options on the Finance form.

## 5. Approvals
There is no approval document for a vendor record itself. Related approvals:
| Document type | Approver rule | Setting that controls it |
|---|---|---|
| `quality.vendor_approval` | Quality head (Trial to Approved) | Organization > Approval workflows |
| `quality.vendor_block` | Partner | Same |
Blocking in the Quality list is a different thing from the vendor master status; both stop a PO (see section 7).

## 6. Data
| Item | Detail |
|---|---|
| `vendors` | Code `V-NNNN` (next free; typed code allowed, unique); name up to 200; GSTIN, PAN, GST registration type (regular, composition, unregistered, overseas, sez); status active, inactive, blocked; MSME fields; referral fields; created by |
| `vendor_documents` | doc_type (Catalog / price list, GST certificate, PAN card, MSME / Udyam certificate, Cancelled cheque, ISO / quality certificate, Other), file in SharePoint |
| `vendor_catalog_items` | Item rate lines; linked to an Item Master item by `store_item_id`, with price, currency, validity, MOQ, lead time, last PO number, date and price |
| `p2p_source_list` | Approved vendors per item (Procurement) |
Column detail: [Database dictionary](../../12-reference/database/README.md). Rule: one GSTIN belongs to one vendor, checked on the model for every path (Procurement, Finance, import); only a new or changed GSTIN is checked, so old duplicates remain until cleaned (owner decision 2026-11-14). A database unique index is still pending (memory note; verify).

## 7. Interfaces
- API: Procurement routes `/p2p/vendors...` and `/p2p/vendor-duplicates` ([API reference: p2p](../../12-reference/api/p2p.md)); Finance routes `/accounts/vendors` ([API reference: accounts](../../12-reference/api/accounts.md)).
- Used by: RFQ invites and quotes (vendor picked from the master), PO upload (vendor must be Active), GRN, vendor returns, Finance invoices, payments, debit notes, Quality supplier scorecards, Maintenance and Production job work.
- A PO is refused for a vendor that is not Active ("Vendor <name> is <status> in the vendor master...") and for one Quality has blocked for the items.
- Notifications: `vendor_create` rule "New Vendor Added" (see [events](../../12-reference/notification-events.md)).
- Jobs: none.

## 8. Settings (gear icon)
No vendor-specific switch. MSME payment limits and Finance behaviour are in Finance settings (see [finance](../finance/overview.md)).

## 9. Known limits and deferred items
- Delete is allowed only when no document uses the vendor; otherwise the message says set the vendor Inactive or Blocked.
- Duplicates are found, not merged (`Find duplicates` groups: same GSTIN, same name after noise words, similar name at 0.88, same PAN with different GSTIN which is allowed).
- `vendor_id` columns on several Procurement tables are plain integers; delete protection scans every `*vendor_id` column by metadata.

## Open points
- verify: the Finance screen name for the vendor list and the tab id in the Role editor.
- verify: whether a unique index on GSTIN now exists in the database (memory note of 2026-11-14 says pending).
- verify: whether `blacklisted` and `under_review` statuses were migrated to `blocked` and `inactive` for old rows.
- Inconsistency: the old overview said access was gated by `purchase`; the code now gates on the Procurement `vendors` tab ticks, with the Purchase desk and Finance as read-only lookups.

## Related documents
- [Requirements](requirements.md) · [Workflows](workflows.md) · [Inputs and outputs](io.md)
- [Procurement overview](../p2p/overview.md) · [Finance overview](../finance/overview.md) · [Purchase (deprecated)](../purchase/overview.md)
