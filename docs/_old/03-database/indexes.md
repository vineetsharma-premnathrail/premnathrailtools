---
doc_id: ERP-DB-005
title: Index policy and notable indexes
category: Database
status: Draft
version: 2.0
owner: Vineet Sharma (Project Lead)
audience: Developers, database administrators
last_verified: 2026-11-26
review_cycle: Quarterly
---

# Index policy and notable indexes

## 1. Purpose
This document states **how indexes are decided** and lists the **notable** ones. The complete, current list per table is in the generated dictionary: every table section ends with an "Indexes:" line ([Database dictionary](../12-reference/database/README.md)). The previous version of this file (2026-08-31, 56 tables) is replaced.

## 2. Policy
| Rule | Detail |
|---|---|
| Business numbers are unique | Every document number column (`p2p_number`, `po_number`, `ncr_number`, `wo_number`, `request_number`, and so on) has a UNIQUE index. It is the last line of defence behind the advisory-lock number generators (see [Database design](schema.md), section 8). The dictionary flag `U` marks them. |
| Partial unique index where rows can be cancelled or deleted | A plain UNIQUE would block re-creating a number after a delete or re-posting after a reversal. The index carries a `WHERE` predicate and declares both `postgresql_where` and `sqlite_where` so tests behave the same. |
| Index foreign keys used in filters | PostgreSQL does **not** create an index for a foreign key. Index columns used in joins, list filters and data scope (`created_by_id`, `branch_id`, assignee columns, parent ids). |
| No speculative indexes on tiny masters | Small lookup tables stay unindexed. |
| Declare inline | Most indexes are `index=True` or `unique=True` on the column; named composite and partial indexes use `Index(...)` or `UniqueConstraint(...)` in `__table_args__`. |
| Add in a migration | A new index goes into an Alembic migration with an inspector check (idempotent). Never edit an old migration. |
| Duplicates first | Before adding a unique index to a table that may hold duplicates, the migration detects them and stops with a message that lists them and says how to fix. A bare `IntegrityError` during deploy would keep production down (see [Migrations](migrations.md)). |
| Name stable | Explicit names use prefixes `ix_` (plain), `uq_` (unique), for example `uq_je_one_posting_per_document`. |

## 3. Notable unique and partial indexes
| Index or constraint | Table | What it guarantees | Source |
|---|---|---|---|
| `uq_je_one_posting_per_document` | `journal_entries` | One live original voucher per business document (`reference_document_type`, `reference_document_id`); reversals and cancelled rows excluded | `accounts/models/journal_entry.py`, migration `b7d3f1a9c2e4` |
| `uq_je_one_reversal_per_entry` | `journal_entries` | At most one live reversal per voucher | same |
| `uq_je_one_year_end_per_fy`, `uq_je_one_gst_setoff_per_period`, `uq_je_one_opening` | `journal_entries` | One year-end close per financial year, one tax set-off per period, one opening voucher | same |
| `uq_gl_balance_account_period` | `gl_balances` | One balance row per account and period | `accounts/models/gl_balance.py` |
| `uq_vendor_invoice_number` | `vendor_invoices` | A vendor's invoice number is not reused (key: `vendor_id`, `invoice_number`) | `accounts/models/vendor_invoice.py` |
| `uq_idempotency_user_key` | `idempotency_records` | One saved reply per user and Idempotency-Key | `main/models/idempotency_record.py` |
| `ix_user_sessions_token_hash` (unique) | `user_sessions` | A refresh token hash exists once | dictionary |
| `ix_system_error_logs_error_ref` (unique) | `system_error_logs` | The error reference shown to users is unique | dictionary |
| `uq_module_settings_global` (partial, `branch_id IS NULL`) | `module_settings` | One global value per module and key | `main/models/module_setting.py` |
| `uq_store_stock_balance_item_location` | `store_stock_balances` | One balance row per item and location | `store/models/stock_balance.py` |
| `uq_store_serial_item_serial` | `store_serial_numbers` | A serial number is unique per item | `store/models/serial_number.py` |
| `uq_store_item_plants_item_branch` | `store_item_plants` | One plant record per item and plant | `store/models/item_plant.py` |
| `uq_rfq_items_rfq_pr_item` | `rfq_items` | A request line appears once per RFQ | `p2p/models/rfq_item.py` |
| `uq_p2p_source_list_item_vendor` | `p2p_source_list` | One approved-vendor row per item and vendor | `p2p/models/source_list.py` |
| `uq_rnd_requirement_source_record` | `rnd_requirements` | One requirement per inquiry or tender | `rnd/models/requirement.py` |
| `uq_quality_plan_one_approved` (partial, `status = 'approved' AND is_deleted = false`) | `quality_inspection_plans` | One approved plan per item and inspection type | `quality/models/inspection_plan.py` |
| Partial unique on `is_deleted = false` | `design_documents`, `design_boms`, CRM library documents | A number can be reused after a soft delete | respective models |
| Partial unique on `rrv_build_id IS NOT NULL AND status <> 'cancelled'` | `sales_orders` | One live order per vehicle build | `sales/models/order.py` |
| `uq_hr_attendance_user_date`, `uq_hr_punch_user_time`, `uq_hr_shift_roster_user_date` | HR tables | One row per user and day (or timestamp) | `hr/models/*` |

Unique business keys that are **not** unique by design: vendor GSTIN (model guard only, no database index; same PAN allowed; by owner note 2026-11-14), `erp_project_attachment_shares` (the old `attachment_id + user_id` key was dropped in migration `a5d2f8c1e4b7` because a user may get the same attachment by name and by department).

## 4. Notable plain indexes
| Table | Indexed columns | Why |
|---|---|---|
| `notifications` | `user_id` | The bell feed is per user |
| `audit_logs` | `entity_type`, `module_key` | Audit screens filter by kind and module |
| `approval_requests` | `requester_id`, `status`, `workflow_key` | Inbox and "my requests" |
| `approval_request_steps` | `approver_id`, `decided_by_id`, `request_id` | Approver inbox |
| `managed_documents` | pair `(entity_type, entity_id)` | Find the Word document of a record |
| `permission_denials`, `system_error_logs` | time, user, path or permission key | Monitor screens and the 90-day clean-up |
| `store_stock_balances`, `store_stock_transactions` | `item_id`, `location_id` (separately) | Stock lookups |
| `store_material_issues` | `order_project_id`, `order_project_element_id`, `service_request_id` | Issues per project and per service request |
| `store_serial_numbers` | item, location, status, serial number and source ids | Serial tracking |
| Most `crm_*` parents | `org_id`, `created_by_id`, `inquiry_id`, `tender_id` | Parent-child lists |

## 5. Known gaps (facts, not defects)
The list below is what the generated dictionary and models show on 2026-11-26. Whether each matters depends on table size and query plans, which were not measured. `verify:` with `EXPLAIN` on production before adding anything.

1. `audit_logs` has no index on `(entity_type, entity_id)` or on `performed_at`; the per-record audit trail reads by entity pair.
2. Polymorphic CRM tables index `related_id` but not `related_module` and have no composite `(related_module, related_id)` (`crm_documents`, `crm_stage_logs`).
3. `store_stock_transactions` has single-column indexes on item and location but none on date or document reference.
4. Many `created_by_id`, `performed_by_id` and assignee columns have neither an index nor a foreign key. List endpoints filtered by data scope use `created_by_id` and assignee columns (`backend/app/core/data_scope.py`), so large tables with such a column are candidates.
5. Some child foreign keys are indexed and some are not (pattern differs by module). Check the dictionary "Indexes:" line before relying on a join.

## 6. How to add or review an index
1. Read the "Indexes:" line of the table in the dictionary.
2. Confirm the query (filter and sort) from the route and check `apply_scope` columns.
3. Add `index=True` or an `Index(...)` in the model and a migration with an inspector check. For partial unique indexes add both dialect predicates.
4. Re-run the dictionary generator and the one-head check.

## Open points
- verify: table sizes and query plans on production (not measured in this review).
- Decision needed: add the gap indexes in section 5 (items 1 to 3) after measuring.

## Related documents
- [Database design](schema.md) · [Relationships](relationships.md) · [Migrations](migrations.md)
- [Database dictionary (generated)](../12-reference/database/README.md) · [Migration history (generated)](../12-reference/database/migrations-history.md)
