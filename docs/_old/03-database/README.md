---
doc_id: ERP-DB-007
title: Database documentation: index
category: Database
status: Draft
version: 1.0
owner: Vineet Sharma (Project Lead)
audience: Developers, database administrators
last_verified: 2026-11-26
review_cycle: Quarterly
---

# Database documentation

PostgreSQL, SQLAlchemy 2, Alembic. The column-level truth is generated every Friday: [Database dictionary](../12-reference/database/README.md). The documents here explain the design and the rules.

| Document | Id | Read it for |
|---|---|---|
| [Database design](schema.md) | ERP-DB-001 | Areas, naming, keys, audit and soft-delete columns, numbering series, locking column, JSON columns |
| [Data lifecycle and retention](data-lifecycle-and-retention.md) | ERP-DB-002 | Creation, change, deletion and retention by data type; backups; owner decisions needed |
| [ER diagrams](er-diagram.md) | ERP-DB-003 | One diagram per area with verified foreign keys |
| [Relationships](relationships.md) | ERP-DB-004 | Hub tables, direction of dependency, references with no foreign key |
| [Indexes](indexes.md) | ERP-DB-005 | Index policy, notable unique and partial indexes, known gaps |
| [Migrations](migrations.md) | ERP-DB-006 | Alembic policy: one head, linear chain, Python 3.12 versus local, import lists |

Generated companions: [Migration history](../12-reference/database/migrations-history.md) · [Permissions](../12-reference/permissions.md) · [Scheduled jobs](../12-reference/scheduled-jobs.md).

## Open points
- See the open points of each document.

## Related documents
- [API guide](../15-api/api-guide.md) · [Deployment](../07-deployment/README.md) · [Architecture](../01-architecture/architecture.md)
