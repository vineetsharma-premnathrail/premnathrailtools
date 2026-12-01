---
doc_id: ERP-DB-001
title: Database design: areas, conventions and columns that every table shares
category: Database
status: Draft
version: 2.0
owner: Vineet Sharma (Project Lead)
audience: Developers, database administrators, technical reviewers
last_verified: 2026-11-26
review_cycle: Quarterly
---

# Database design: areas, conventions and columns that every table shares

## 1. Purpose
This document explains how the Premnathrail Portal database is organised and which rules every table follows. It does **not** list columns. The column-level truth is the generated dictionary in [Database dictionary](../12-reference/database/README.md), refreshed every Friday from the SQLAlchemy models. When this document and the dictionary disagree, the dictionary wins and this document needs a fix.

The previous version of this file (2026-08-31) described 56 tables in 11 modules. That is no longer true and has been replaced.

## 2. At a glance
| Fact | Value | Source |
|---|---|---|
| Database | PostgreSQL (production image uses Python 3.12 and a PostgreSQL server; tests use in-memory SQLite) | `backend/app/db/session.py`, `backend/app/tests/conftest.py` |
| Access layer | SQLAlchemy 2 (typed `Mapped[...]` style), synchronous `Session`, one session per request | `backend/app/db/session.py` (`get_db`) |
| Schema management | Alembic only (`create_all()` is not called by the application) | `backend/app/main.py` comment, `backend/alembic/` |
| Size | See the totals at the top of the [dictionary index](../12-reference/database/README.md) (tables, areas, cross-area foreign keys) | generated |
| Migrations | See [Migration history](../12-reference/database/migrations-history.md); policy in [Migrations](migrations.md) | generated |
| Declarative base | `app.db.base.Base` | `backend/app/db/base.py` |

## 3. Areas
Tables are grouped by the backend module that owns them. Each area has its own dictionary page.

| Area (dictionary page) | What the tables hold | Place in the core business flow |
|---|---|---|
| [main](../12-reference/database/main.md) | Users, roles, sessions, audit trail, notifications, managed Word documents, per-module settings, idempotency keys, job runs, permission denials, system error log, access reviews | Platform (all steps) |
| [organization](../12-reference/database/organization.md) | Company, plants (branches), departments, cost and profit centres, approval workflows and requests, delegations, mobile app releases | Platform (all steps) |
| [platform-shared](../12-reference/database/platform-shared.md) | Two many-to-many link tables with no model class of their own: `user_roles`, `product_application_links` | Platform, Products |
| [crm](../12-reference/database/crm.md) | Customer organisations, contacts, inquiries, tenders, quotations, follow-ups, sales document library, R&D requests raised from CRM | Customer, BD |
| [sales](../12-reference/database/sales.md) | Sales orders, lines, delivery schedules, billing plan, amendments, proforma invoices. The module's own screens were retired; the tables remain because Projects, Production and Finance point at them | BD to Finance |
| [products](../12-reference/database/products.md) | Finished-product master, applications, specifications, price conditions | BD, Design |
| [rnd](../12-reference/database/rnd.md) | R&D requirements and revisions, R&D projects and tasks, technical offers, saved calculation results per calculator | R&D |
| [design](../12-reference/database/design.md) | Drawings and documents with revisions, design BOMs, change requests and notices, customer submissions, design requests | Design/EHP, BOM |
| [electrical](../12-reference/database/electrical.md), [hydraulic](../12-reference/database/hydraulic.md) | Electrical jobs, panels, cables, tests; hydraulic systems, circuits, components, tests, service records | Design/EHP, Service |
| [projects](../12-reference/database/projects.md) | Project Management projects (PEW series), elements, milestones, tasks, time logs, documents | BD to Commissioning |
| [store](../12-reference/database/store.md) | Item master, locations and bins, stock balances and ledger, issues, returns, transfers, adjustments, counts, serial numbers, batches, before-PO receipts, job work | Store/Purchase |
| [p2p](../12-reference/database/p2p.md) | Purchase requests and lines, RFQs and vendor quotations, purchase orders and amendments, goods receipts, vendor returns, landed cost, service entries | Store/Purchase |
| [production](../12-reference/database/production.md) | Production BOMs, work orders and operations, workstations, planned orders and MRP runs, cost estimates, vehicle builds and tests | Production |
| [quality](../12-reference/database/quality.md) | Inspection plans, lots and results, NCRs, CAPAs, customer complaints, gauges, approved vendors, standards | QC |
| [maintenance](../12-reference/database/maintenance.md) | Plant assets, maintenance requests, work orders, PM plans, spares, permits | Machine upkeep (inside the plant) |
| [erp](../12-reference/database/erp.md) | Machines sold (`erp_projects`), service requests, visits, service materials, service contracts, letters | Dispatch, Commissioning, Machine, Service |
| [accounts](../12-reference/database/accounts.md) | General ledger, vouchers, vendors, customer invoices (`ar_*`), payments, bank statements, fixed assets, controlling (`co_*`), fiscal number series | Finance |
| [hr](../12-reference/database/hr.md) | Employee profiles, assignments, leave, attendance, shifts, expenses, travel, safety incidents, visitors, assets | Support to all steps |

Cross-area coupling is described in [Relationships](relationships.md) and drawn in [ER diagrams](er-diagram.md).

## 4. Naming conventions
| Rule | Detail | Example |
|---|---|---|
| Table names are lower case, snake case, plural | One table per model class | `crm_inquiries`, `store_items` |
| Most tables carry the module as a prefix | `crm_`, `erp_`, `p2p_`, `store_`, `production_`, `quality_`, `design_`, `electrical_`, `hyd_`, `maintenance_`, `hr_`, `pm_`, `rnd_`, `sales_`, `accounts_` | `quality_ncrs` |
| Some masters and shared tables have no prefix | Identity and organisation tables, the vendor master, the finished-product master, and the finance ledger family (`gl_*`, `ar_*`, `co_*`, `bank_*`, `payment_*`, `journal_*`, `vendor_*`) | `users`, `branches`, `vendors`, `products`, `gl_accounts` |
| Foreign key columns are `<thing>_id` | The generated dictionary has a "References" column | `org_id`, `store_item_id` |
| Business number columns end in `_number`, `_no` or are named `code` | They are unique (see section 8) | `p2p_number`, `ncr_number`, `item_code` |
| Child tables repeat the parent name | Lines, attachments, events | `p2p_request_items`, `erp_service_request_attachments` |
| Model class names must not collide across modules | The finished-product master is `FinishedProduct` (table `products`) because CRM already owns a class called `Product` (table `crm_products`) | `backend/app/modules/products/models/product.py` |

The tables carry no SAP names or transaction codes in the business vocabulary shown to users. One internal table is still called `p2p_source_list` (approved vendors per item); the screen label is "approved vendors". Treat the table name as a code-level detail.

## 5. Primary and foreign keys
- Every normal table has `id INTEGER` as an auto-increment primary key.
- Link tables use a composite primary key of the two foreign keys (`user_roles`, `product_application_links`, `crm_library_favorites`).
- A foreign key is declared where the relationship is strong (parent and child in the same area, or a stable master). The dictionary shows exactly which columns are foreign keys.
- **Not every `*_id` column is a foreign key.** Several "who did it" columns (`created_by_id`, `performed_by_id`, `user_id` on logs, sessions and feedback) are plain integers. Records keep their meaning even if a user row changes. This is by design, not an omission, but it means the database does not stop an orphan value.
- **Polymorphic references have no foreign key**: `audit_logs.entity_type` and `entity_id`, `approval_requests.entity_type` and `entity_id`, `crm_documents` and `crm_stage_logs` (`related_module`, `related_id`), `rnd_requirements` (`source`, `record_id`). The application resolves them. See [Relationships](relationships.md).
- Delete rules are mixed. Many "who owns it" references use `ON DELETE SET NULL`; a few child tables use `ON DELETE CASCADE` (for example the vendor catalogue and document tables); everything else is "no action". Most business records are soft-deleted (section 7), so the database delete rule is rarely exercised.
- Lines that point at an item carry `store_item_id`, never an item name (by owner decision on 2026-10-11, recorded in the memory index). The dictionary confirms this on purchase request, RFQ, quotation, purchase order, goods receipt and vendor return lines.
- Page links never carry the raw id. The API returns a signed reference next to each id; see [API guide](../15-api/api-guide.md), section 10.

## 6. Timestamps and audit columns
| Column | Where | Meaning |
|---|---|---|
| `created_at`, `updated_at` | Tables that use `TimestampMixin` (`backend/app/db/mixins.py`) | Time zone aware. `created_at` has a database default `now()`. `updated_at` is refreshed on update by the ORM, not by a database trigger. Raw SQL updates do not change it. |
| `created_by_id`, `updated_by_id` | Many business tables | Plain user ids, see section 5. |
| `audit_logs` row | Per change, for audited records | Who, what, when, old value, new value, summary, module and tab key, IP address, user agent, session id, API source. Written by the ORM audit hook or by route helpers. See [Code documentation guide](../06-setup-and-development/code-documentation-guide.md), section 6. |
| `lock_changed_by_id` | The seven documents that use optimistic locking | Who last changed it. Used to produce the "changed by ..." message. |

Two audit mechanisms exist (verify per module which one it uses): the automatic ORM audit for registered models (`backend/app/core/audit_registry.py`, `register_audited`) and per-route `AuditLog` inserts for older modules. `audit_logs.retention_date` exists but no code sets it today (see Open points).

## 7. Soft delete
`SoftDeleteMixin` adds `is_deleted` (boolean, not null, default false) and `deleted_at`. Search the [dictionary](../12-reference/database/README.md) for `is_deleted` to see which tables use it.

Rules:
1. A "delete" in the application sets `is_deleted = true` and `deleted_at`. The row stays.
2. Every list and lookup must filter `is_deleted == False` (the code carries `# noqa: E712` for this).
3. Soft-deleted rows still count for uniqueness unless the index is partial. Examples that are partial: design documents and design BOMs, CRM library documents. Examples that are not: machine serial number and organisation GSTIN, which is why the application tells a user "it is in the Recycle Bin, restore it or use a different value".
4. CRM deletes cascade by code, not by the database: `backend/app/modules/crm/services/cascade.py` marks child rows deleted because polymorphic children have no foreign key.
5. The Recycle Bin screen (permission tab `recycle_bin` under the ERP module) lists soft-deleted machines and service requests and shows "10 days". **No scheduled job removes the rows after 10 days** (see [Data lifecycle and retention](data-lifecycle-and-retention.md)).
6. Some tables are hard-deleted by routes (`db.delete(...)` calls in many route files, mostly masters and child rows). The retention document lists which data types are treated which way.

## 8. Numbering series
Every business document has a unique, human-readable number. Uniqueness is enforced by a UNIQUE index (last line of defence) and generated inside the saving transaction under a Postgres advisory lock.

| Generator | Pattern | Used by (examples verified in code) |
|---|---|---|
| `next_sequential_id(db, prefix=..., column=...)` in `backend/app/core/sequential_id.py` | `{prefix}{NNNN}`, four digits, counts up per prefix | Inquiries `INQ-<yyyymmdd>-`, tenders `TND-<yyyymmdd>-`, R&D requirements `RDR-<year>-`, HR leave `LV-<year>-`, HR expense claims `EXP-<year>-`, and more |
| Module `_lock_number_series(db, prefix)` plus a local `next_*` function | `<CODE>-<year>-NNNN` | P2P requests `P2P-<year>-` (or `P2P-<category>-<year>-`), PO `PO-<year>-`, RFQ `RFQ-<year>-`, GRN `GRN-<year>-`, RTV `RTV-<year>-`, service entry `SES-<year>-` (`p2p/service.py`); production BOM `BOM-<year>-`, work order `WO-<year>-`; store `MI-`, `ST-`, `SA-`, `PC-`, `RES-`, `MR-`; quality `IP-`, `REJ-`, `INSP-<type>-`; design `ECN-<year>-` |
| `next_number(db, prefix, d)` in `backend/app/modules/accounts/services/fiscal.py` | `<PREFIX>/<financial year>/<NNNN>`, for example `JV/2026-27/0001`; counter kept in `accounts_number_series` | Finance vouchers |
| `next_pew_number(db)` in `backend/app/core/pew_numbers.py` | `PEW-<n>` (highest used + 1) | One series for machine serials, Project Management projects and vehicle builds. By owner decision on 2026-10-26 it continues the old register (the series does not restart each year). A typed number such as `PEW-64A` is allowed. |
| Service requests | `SR-<financial year>-` | `erp/routes/service_requests.py` |

Item codes in the store are a single global running number (owner decision 2026-10-30). `generate_item_code` in `backend/app/modules/store/service.py` uses the counter row `ITEM_CODE_SERIES = "STORE/ITEM"` in `accounts_number_series`, under an advisory lock and a row lock. The next number is the higher of the counter and the highest plain numeric code already used, written with at least two digits (01, 02 ... 99, 100).

Rules for a new series:
1. Generate the number in the same transaction that inserts the row; commit straight after.
2. Add a UNIQUE index on the number column.
3. Never invent a second series for projects.

## 9. Optimistic locking column
Seven document tables carry `lock_version INTEGER NOT NULL DEFAULT 1` and use it as SQLAlchemy `version_id_col`:

`journal_entries`, `vendor_invoices`, `p2p_purchase_orders`, `design_boms`, `production_boms`, `hr_employee_profiles`, `sales_orders`.

The API check that turns a stale save into a `409` applies to six of them. `sales_orders` has the column but is not in the path list in `backend/app/core/optimistic_lock.py` (`LOCKED_PATHS`), although the module docstring says sales orders are covered (see Open points). How the client sends the version is in the [API guide](../15-api/api-guide.md), section 8.

## 10. JSON columns
JSON columns (type `JSON` in the dictionary) are concentrated in `rnd` (saved calculation inputs and results), `main`, `organization`, `crm`, `accounts`, `store` and `production`. Typical uses are lists of ids (for example `users.assigned_apps`), permission grants (`roles.permissions`, `users.granular_permissions`), settings values and calculation snapshots.

Rules for developers (from `database-engineering` skill):
1. Assigning Python `None` to a SQLAlchemy `JSON` column stores JSON `null`, not SQL `NULL`. Filters with `IS NULL` then miss those rows. Prefer `nullable=False` with `default=list` or `default=dict`, and read with `x or []`.
2. In-place changes to a list or dict are not detected. Assign a new list or dict.
3. Tests run on SQLite, where `JSONB` is compiled to `JSON`. JSONB-only operators do not run in tests.
4. Do not add a free-form `custom_data` column. Every new field is a migration and a deploy, by owner decision (memory: no metadata customisation).

## 11. Money, quantity and rates
The Finance models use shared types from `backend/app/modules/accounts/models/_types.py`:

| Type | Definition | Use |
|---|---|---|
| `Money` | `NUMERIC(18,2)` | Amounts in a ledger |
| `Quantity`, `Rate` | `NUMERIC(18,4)` | Quantities and unit rates |
| `Percent` | `NUMERIC(7,3)` | Tax and discount percentages |

All use `asdecimal=False`, so Python receives a float. Services round to two decimals before writing. Do not use `Float` for money.

## 12. Files are not in the database
Uploaded files live in SharePoint. The tables keep a pointer (file name, content type, size, `sharepoint_path`, `sharepoint_url`) and sometimes the uploader and a private flag. Generated business documents are managed Word documents: `managed_documents` and `managed_document_events` hold the SharePoint item reference and the revision history. See [SharePoint](../05-integration/sharepoint.md) and [Data lifecycle and retention](data-lifecycle-and-retention.md).

## 13. Constraints the database enforces and the ones it does not
| Enforced by the database | Enforced only by the application |
|---|---|
| Primary keys, declared foreign keys, NOT NULL, unique business numbers, a few partial unique indexes (see [Indexes](indexes.md)) | Who may see or change a record (permission and data scope), approval state, stage order, status transitions, polymorphic references, duplicate vendor GSTIN (the model guard exists; there is no database unique index, by design of the current schema) |

## 14. Test database difference
Unit tests build the schema with `Base.metadata.create_all` on in-memory SQLite (`StaticPool`), compile `JSONB` to `JSON`, and skip Postgres-only behaviour (advisory locks, `with_for_update`). Partial indexes must therefore declare both `postgresql_where` and `sqlite_where`. A migration test on a fresh PostgreSQL runs in CI (`.github/workflows/ci.yml`, job "migrations").

## Open points
- verify: `audit_logs.retention_date` is never written by application code; decide whether to use it (see [Data lifecycle and retention](data-lifecycle-and-retention.md)).
- Code or docs gap: `backend/app/core/optimistic_lock.py` docstring lists sales orders as covered, but `LOCKED_PATHS` does not contain a sales order path.
- Decision needed: the Recycle Bin shows "10 days" but no job purges.
- verify: which modules use the automatic ORM audit and which use per-route audit rows (list is not generated).
- verify: whether the Sales order tables will be renamed or kept as is now that the module screens are retired.

## Related documents
- [ER diagrams](er-diagram.md) · [Relationships](relationships.md) · [Indexes](indexes.md) · [Migrations](migrations.md) · [Data lifecycle and retention](data-lifecycle-and-retention.md)
- [Database dictionary (generated)](../12-reference/database/README.md) · [Migration history (generated)](../12-reference/database/migrations-history.md)
- [Code documentation guide](../06-setup-and-development/code-documentation-guide.md) · [API guide](../15-api/api-guide.md)
