# Database dictionary: products

> **GENERATED FILE. Do not edit by hand.** Source: SQLAlchemy metadata (`app.db.base.Base`). Generated on 2026-12-07 from commit 3cdd5ead plus uncommitted changes in the working tree. Regenerate with `python docs/_tools/refresh.py`. To change this file, change the code or the generator.


4 tables. Type names are the SQLAlchemy types; `PK` primary key, `FK` foreign key, `NN` not null, `U` unique.

## `product_applications`

Model: `ProductApplication`. Where/what a finished product is used for (e.g. "OHE inspection",

| Column | Type | Flags | Default | References |
|---|---|---|---|---|
| `id` | INTEGER | PK NN |  |  |
| `code` | VARCHAR(30) | NN U |  |  |
| `name` | VARCHAR(200) | NN |  |  |
| `description` | TEXT |  |  |  |
| `is_active` | BOOLEAN | NN | True |  |
| `created_by_id` | INTEGER |  |  | users.id |
| `created_at` | DATETIME | NN | db: now() |  |
| `updated_at` | DATETIME | NN | db: now() |  |

Indexes: `ix_product_applications_code` (code) unique

## `product_price_conditions`

Model: `ProductPriceCondition`. 

| Column | Type | Flags | Default | References |
|---|---|---|---|---|
| `id` | INTEGER | PK NN |  |  |
| `condition_type` | VARCHAR(20) | NN |  |  |
| `item_kind` | VARCHAR(20) | NN |  |  |
| `product_id` | INTEGER |  |  | products.id |
| `store_item_id` | INTEGER |  |  | store_items.id |
| `service_code` | VARCHAR(30) |  |  |  |
| `customer_id` | INTEGER |  |  | crm_organizations.id |
| `country` | VARCHAR(50) |  |  |  |
| `amount` | NUMERIC(18, 4) |  |  |  |
| `percent` | NUMERIC(7, 3) |  |  |  |
| `freight_basis` | VARCHAR(20) |  |  |  |
| `min_price` | NUMERIC(18, 4) |  |  |  |
| `uom` | VARCHAR(20) |  |  |  |
| `currency` | VARCHAR(3) | NN | INR |  |
| `valid_from` | DATE | NN |  |  |
| `valid_to` | DATE |  |  |  |
| `is_active` | BOOLEAN | NN | True |  |
| `remarks` | TEXT |  |  |  |
| `created_by_id` | INTEGER |  |  | users.id |
| `created_at` | DATETIME | NN | db: now() |  |
| `updated_at` | DATETIME | NN | db: now() |  |

Indexes: `ix_product_price_conditions_condition_type` (condition_type); `ix_product_price_conditions_country` (country); `ix_product_price_conditions_customer_id` (customer_id); `ix_product_price_conditions_product_id` (product_id); `ix_product_price_conditions_service_code` (service_code); `ix_product_price_conditions_store_item_id` (store_item_id)

## `product_specifications`

Model: `ProductSpecification`. One technical parameter of a product (e.g. Max speed on rail = 40 km/h).

| Column | Type | Flags | Default | References |
|---|---|---|---|---|
| `id` | INTEGER | PK NN |  |  |
| `product_id` | INTEGER | NN |  | products.id |
| `sort_order` | INTEGER | NN | 0 |  |
| `parameter` | VARCHAR(150) | NN |  |  |
| `value` | VARCHAR(200) | NN |  |  |
| `unit` | VARCHAR(30) |  |  |  |

Indexes: `ix_product_specifications_product_id` (product_id)

## `products`

Model: `FinishedProduct`. Finished product the company manufactures and sells (e.g. RRB Sanding

| Column | Type | Flags | Default | References |
|---|---|---|---|---|
| `id` | INTEGER | PK NN |  |  |
| `code` | VARCHAR(30) | NN |  |  |
| `old_code` | VARCHAR(30) |  |  |  |
| `name` | VARCHAR(200) | NN |  |  |
| `product_type` | VARCHAR(30) | NN |  |  |
| `model_number` | VARCHAR(100) |  |  |  |
| `status` | VARCHAR(20) | NN | active |  |
| `short_description` | VARCHAR(300) |  |  |  |
| `description` | TEXT |  |  |  |
| `technical_specification` | TEXT |  |  |  |
| `hsn_code` | VARCHAR(20) |  |  |  |
| `uom` | VARCHAR(20) | NN | Nos |  |
| `warranty_months` | INTEGER |  |  |  |
| `store_item_id` | INTEGER |  |  | store_items.id |
| `created_by_id` | INTEGER |  |  | users.id |
| `created_at` | DATETIME | NN | db: now() |  |
| `updated_at` | DATETIME | NN | db: now() |  |

Indexes: `ix_products_code` (code); `ix_products_old_code` (old_code); `ix_products_store_item_id` (store_item_id)

