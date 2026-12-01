---
doc_id: ERP-DB-004
title: Cross-area relationships and references that have no foreign key
category: Database
status: Draft
version: 2.0
owner: Vineet Sharma (Project Lead)
audience: Developers, architects, technical reviewers
last_verified: 2026-11-26
review_cycle: Quarterly
---

# Cross-area relationships and references that have no foreign key

## 1. Purpose
The database is one PostgreSQL schema shared by all modules (a modular monolith, see [ADR 0001](../11-decisions/0001-modular-monolith.md)). This document explains **which areas depend on which**, the hub tables everyone points at, and the references that the database does not enforce. Per-area drawings are in [ER diagrams](er-diagram.md). Exact counts of cross-area foreign keys are generated: see the table "Cross-area foreign keys" in the [Database dictionary index](../12-reference/database/README.md). Do not copy those numbers here; they change every week.

## 2. Hub tables
These tables are referenced from many areas. A change to one of them (rename, delete rule, new required column) has a wide effect.

| Hub table | Owning area | Referenced by (examples, verified in the dictionary) | Why it is a hub |
|---|---|---|---|
| `users` | main | Almost every area (owner, assignee, approver, creator columns) | Single identity record; sign-in is Microsoft SSO ([ADR 0002](../11-decisions/0002-microsoft-sso.md)) |
| `branches` (plants) | organization | store, production, p2p, quality, hr, projects, maintenance, accounts | Plant-wise data and data scope |
| `departments`, `cost_centers` | organization | users, hr, projects, p2p, production, accounts | Approval routing, cost booking |
| `store_items` | store | p2p lines, design BOM lines, production BOM items and work orders, quality lots, accounts invoice lines, maintenance spares, electrical and hydraulic BOMs, products | The Item Master. Lines carry `store_item_id`, never an item name (owner decision 2026-10-11) |
| `vendors` | accounts | p2p (invites, quotations, landed cost), store (job work, before-PO receipts), production operations, quality, maintenance, accounts | One vendor master shared by Purchase and Finance (owner decision 2026-10-07) |
| `crm_organizations` | crm | sales orders, erp machines and contracts, accounts invoices and notes, design, projects, store issues | The customer master |
| `products` | products | crm inquiries and quotation lines, erp machines, rnd projects, sales order lines | Finished-product master |
| `sales_orders` and lines | sales | pm projects, production work orders and builds, p2p requests, accounts payments and guarantees | The order book |
| `pm_projects` and `pm_project_elements` | projects | p2p, store, design, production, quality, electrical, hydraulic (columns `order_project_id`, `order_project_element_id`) | Execution hub: one project per confirmed order (owner decision 2026-10-27) |
| `erp_projects` (machines) | erp | design, production, quality, store serial numbers, electrical, hydraulic, rnd, hr safety | The machine that was sold; unique serial number |
| `p2p_requests` | p2p | store receipts, quality inspections, erp service materials, maintenance, electrical BOM | Purchase requests raised from many places |
| `gl_accounts`, `journal_entries` | accounts | store categories and items, organization cost centres, hr expense claims | Ledger postings |

## 3. Direction of dependency
The core flow is Customer > BD > R&D > Design/EHP > BOM > Store/Purchase > Production > QC > Dispatch > Commissioning > Machine > Service > Finance. Foreign keys mostly point **backwards along this flow** (a later step refers to an earlier record): production points at design BOM, store receipt points at purchase order, service request points at machine. That keeps earlier modules usable alone.

Exceptions and rules to keep:
1. R&D points at CRM only through `rnd_requirements.source` and `record_id` (no foreign key), so R&D can be changed without touching CRM tables.
2. Finance references operational tables (orders, invoices, goods) but operational tables rarely reference ledger rows. The few that do (store category GL accounts, HR expense claim posting) are optional columns.
3. Do not add foreign keys to modules that are not live. By owner decision (2026-11-05, 2026-11-06 for Quality) only live modules are linked; the Quality dictionary tables beyond incoming inspection exist but are not linked from live flows. `verify:` the current live list with the owner before adding a link.
4. A new cross-area foreign key needs: a check against the core flow, an index on the new column (PostgreSQL does not index foreign keys automatically), the model import lists in `backend/alembic/env.py` and `backend/app/main.py`, and an update to the area diagram. See [Migrations](migrations.md).

## 4. References the database does not enforce
| Reference | Columns | Resolved by | Risk |
|---|---|---|---|
| Audit trail | `audit_logs.entity_type`, `entity_id` | audit helpers and the audit screens | Only `entity_type` and `module_key` are indexed, not the pair (see [Indexes](indexes.md)) |
| Approval target | `approval_requests.entity_type`, `entity_id` | approval engine, `url` template with signed reference | Orphan if the document is hard-deleted |
| Managed Word documents | `managed_documents.entity_type`, `entity_id` (index on the pair) | `managed_documents` adapters | Adapter must exist for the type |
| CRM shared records | `crm_documents` and `crm_stage_logs` (`related_module`, `related_id`, required); `crm_activities` (optional pair) | `crm/services/cascade.py` marks children deleted with the parent | Index on `related_id` only |
| Finance attachments | `accounts_attachments.entity_type`, `entity_id` (both indexed) | accounts routes | None known |
| R&D requirement source | `rnd_requirements.source`, `record_id` (unique pair) | R&D services | Inquiry or tender can be soft-deleted without notice |
| Who-did-it columns | `created_by_id`, `performed_by_id`, plain `user_id` on logs, sessions, notifications, feedback | application | No orphan check; no index on many of them |
| Free-text links kept for history | Legacy and imported numbers (`legacy_sr_number`, `legacy_code`) | import services | Unique but not linked |

## 5. Delete behaviour
- Business records are soft-deleted (`is_deleted`), so a foreign key is almost never violated by a user delete.
- Declared database rules: `ON DELETE SET NULL` on many user references; `ON DELETE CASCADE` on a few child tables (for example vendor catalogue items and documents, controlling plan and run lines); the rest is "no action".
- Hard deletes by routes (`db.delete(...)`) remove masters and child rows. A foreign key from another table blocks the delete and surfaces as a translated message (`backend/app/core/db_errors.py`, `describe_db_error`), for example "in use, cannot delete". Child tables without a database cascade are removed by the route or by ORM `cascade="all, delete-orphan"` on the relationship (`verify:` per relationship).

## 6. Ownership rules
1. A table belongs to exactly one area (the backend module that owns its model). Other modules read it through that module's service or directly through SQLAlchemy; they do not write into it without going through its rules (stock only through store documents, ledger only through posting services).
2. Stock quantity changes only by posting a store document to `store_stock_transactions`; balances are maintained alongside.
3. A source document posts to the ledger at most once: partial unique indexes on `journal_entries` enforce it (see [Indexes](indexes.md)).
4. Purchase lines keep `store_item_id`; a quantity or rate shown on a goods receipt traces back through `po_item_id` and `pr_item_id` to the request line.

## Open points
- verify: the live-module list for rule 3 in section 3 (owner decisions are dated 2026-11-05 and 2026-11-06).
- verify: ORM-level cascades per relationship (section 5); not listed in the generated dictionary.
- Decision needed: add foreign keys for the "who-did-it" columns, or keep them as plain integers (see [Database design](schema.md), section 5).
- Decision needed: should `rnd_requirements` get a real foreign key to inquiries and tenders (needs two nullable columns or a join table)?

## Related documents
- [Database design](schema.md) · [ER diagrams](er-diagram.md) · [Indexes](indexes.md) · [Migrations](migrations.md)
- [Database dictionary and cross-area table (generated)](../12-reference/database/README.md)
- [Architecture](../01-architecture/architecture.md)
