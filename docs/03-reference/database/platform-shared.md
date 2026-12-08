# Database dictionary: platform-shared

> **GENERATED FILE. Do not edit by hand.** Source: SQLAlchemy metadata (`app.db.base.Base`). Generated on 2026-12-08 from commit 9d964419 plus uncommitted changes in the working tree. Regenerate with `python docs/_tools/refresh.py`. To change this file, change the code or the generator.


2 tables. Type names are the SQLAlchemy types; `PK` primary key, `FK` foreign key, `NN` not null, `U` unique.

## `product_application_links`

Model: `(association or unmapped)`. 

| Column | Type | Flags | Default | References |
|---|---|---|---|---|
| `product_id` | INTEGER | PK NN |  | products.id |
| `application_id` | INTEGER | PK NN |  | product_applications.id |

## `user_roles`

Model: `(association or unmapped)`. 

| Column | Type | Flags | Default | References |
|---|---|---|---|---|
| `user_id` | INTEGER | PK NN |  | users.id |
| `role_id` | INTEGER | PK NN |  | roles.id |

