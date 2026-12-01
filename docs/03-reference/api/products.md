# API reference: products

> **GENERATED FILE. Do not edit by hand.** Source: FastAPI route table (`app.main.app.routes`). Generated on 2026-11-28 from commit ff742397 plus uncommitted changes in the working tree. Regenerate with `python docs/_tools/refresh.py`. To change this file, change the code or the generator.


18 operations. **Access** shows the permission guards found on the route (module, tab, action taken from the guard); `login` means any signed-in user; `none declared` means the guard sits inside the handler.

| Method | Path | Handler | Summary | Access | Request body | Response |
|---|---|---|---|---|---|---|
| GET | `/api/v1/products` | `list_products` |  | require_tab_access(module=crm, subtab=products); login |  | list |
| POST | `/api/v1/products` | `create_product` |  | require_tab_access(module=crm, subtab=products); login; require_tab_action(module=crm, subtab=products, action=create) | ProductCreate | ProductResponse |
| GET | `/api/v1/products/applications` | `list_applications` |  | require_tab_access(module=crm, subtab=products); login |  | list |
| POST | `/api/v1/products/applications` | `create_application` |  | require_tab_access(module=crm, subtab=products); login; require_tab_action(module=crm, subtab=products, action=create) | ProductApplicationCreate | ProductApplicationResponse |
| PATCH | `/api/v1/products/applications/{application_id}` | `update_application` |  | require_tab_access(module=crm, subtab=products); login; require_tab_action(module=crm, subtab=products, action=edit) | ProductApplicationUpdate | ProductApplicationResponse |
| GET | `/api/v1/products/lookups/store-items` | `lookup_store_items` | Store items to link as a product's finished-good stock item. Lives here | require_tab_access(module=crm, subtab=products); login |  |  |
| GET | `/api/v1/products/meta` | `product_meta` | Every type / status with `allowed` = the user's roles offer it (never filtered: a saved | require_tab_access(module=crm, subtab=products); login |  |  |
| GET | `/api/v1/products/price-conditions` | `list_conditions` |  | require_feature_action(module=crm, tab=products, feature=pricing, action=view); login |  | list |
| POST | `/api/v1/products/price-conditions` | `create_condition` |  | require_feature_action(module=crm, tab=products, feature=pricing, action=create); login | ProductPriceConditionCreate | ProductPriceConditionResponse |
| GET | `/api/v1/products/price-conditions/convert` | `convert_price` | A price in every active currency at Finance's exchange rate in force on the | require_any_app_access(app_names=crm\|erp); login |  |  |
| GET | `/api/v1/products/price-conditions/lookups/items` | `lookup_items` | Pick-list for the condition form: products (master) or spares (Item | require_feature_action(module=crm, tab=products, feature=pricing, action=view); login |  |  |
| GET | `/api/v1/products/price-conditions/meta` | `meta` |  | require_feature_action(module=crm, tab=products, feature=pricing, action=view); login |  |  |
| GET | `/api/v1/products/price-conditions/resolve` | `resolve_price` | The price, discount and freight that apply to an item for a customer | require_feature_action(module=crm, tab=products, feature=pricing, action=view); login |  |  |
| DELETE | `/api/v1/products/price-conditions/{cid}` | `delete_condition` | Removes a record. Lines already priced from it keep their price — the | require_feature_action(module=crm, tab=products, feature=pricing, action=delete); login |  |  |
| PATCH | `/api/v1/products/price-conditions/{cid}` | `update_condition` | Rate, validity and status change; the key (type, item, customer) | require_feature_action(module=crm, tab=products, feature=pricing, action=edit); login | ProductPriceConditionUpdate | ProductPriceConditionResponse |
| DELETE | `/api/v1/products/{product_id}` | `delete_product` |  | require_tab_access(module=crm, subtab=products); login |  |  |
| GET | `/api/v1/products/{product_id}` | `get_product` |  | require_tab_access(module=crm, subtab=products); login |  | ProductResponse |
| PATCH | `/api/v1/products/{product_id}` | `update_product` |  | require_tab_access(module=crm, subtab=products); login; require_tab_action(module=crm, subtab=products, action=edit) | ProductUpdate | ProductResponse |
